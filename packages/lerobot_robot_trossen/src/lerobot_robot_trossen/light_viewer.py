"""Lightweight camera preview that stays out of the control loop.

push() copies the latest RGB frames into shared memory at most `fps` times a second. A separate,
niced process JPEG-encodes them and serves an MJPEG stream at http://<robot>:<port>.

Try it without a robot: `python -m lerobot_robot_trossen.light_viewer`
"""

import multiprocessing as mp
import os
import signal
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from multiprocessing import shared_memory

import numpy as np


class LightViewer:
    def __init__(self, shapes: dict[str, tuple], port=8765, fps=10, scale=0.5):
        """shapes: observation key -> (H, W, 3) uint8 RGB frame shape."""
        self.shms = {k: shared_memory.SharedMemory(create=True, size=int(np.prod(s))) for k, s in shapes.items()}
        self.arrs = {k: np.ndarray(s, np.uint8, self.shms[k].buf) for k, s in shapes.items()}
        self.period, self.last = 1 / fps, 0.0
        spec = {k: (shm.name, shapes[k]) for k, shm in self.shms.items()}
        # spawn, not fork: the cameras and arm drivers already have threads running
        mp.get_context("spawn").Process(target=_serve, args=(spec, port, fps, scale), daemon=True).start()
        print(f"Light viewer at http://<this machine>:{port}")

    def push(self, obs: dict):
        now = time.perf_counter()
        if now - self.last < self.period:
            return
        self.last = now
        for k, arr in self.arrs.items():
            np.copyto(arr, obs[k])  # no lock: a torn frame is fine for a preview

    def close(self):
        for shm in self.shms.values():
            shm.close()
            shm.unlink()


def _serve(spec, port, fps, scale):
    import cv2

    os.nice(15)
    signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl-C is for the parent, which stops us
    shms = {k: shared_memory.SharedMemory(name=name) for k, (name, _) in spec.items()}
    arrs = [np.ndarray(shape, np.uint8, shms[k].buf) for k, (_, shape) in spec.items()]

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f")
            self.end_headers()
            try:
                while True:
                    img = np.hstack([cv2.resize(a, None, fx=scale, fy=scale) for a in arrs])
                    jpg = cv2.imencode(".jpg", cv2.cvtColor(img, cv2.COLOR_RGB2BGR))[1].tobytes()
                    self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n")
                    time.sleep(1 / fps)
            except (BrokenPipeError, ConnectionResetError):
                pass

    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    viewer = LightViewer({"cam": (480, 640, 3)})
    img = np.zeros((480, 640, 3), np.uint8)
    try:
        for i in range(10**9):
            img[:] = 0
            img[:, (i * 5) % 600 : (i * 5) % 600 + 40, 0] = 255  # moving red bar
            viewer.push({"cam": img})
            time.sleep(1 / 30)
    except KeyboardInterrupt:
        pass
    finally:
        viewer.close()
