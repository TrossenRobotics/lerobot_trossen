"""lerobot-record that also zeroes the Rivet odometry at the start of every episode.

Takes the same arguments as lerobot-record, e.g.
`uv run lerobot-rivet-record --robot.type=rivet_robot ...`

Add `--light_display` to stream the cameras to a browser at http://<robot>:8765.

Left Glide buttons: right = next, left = re-record, hold top = stop.
"""

import logging
import sys
import time

import trossen_arm
from lerobot.scripts import lerobot_record
from lerobot.utils.import_utils import register_third_party_plugins
from lerobot.utils.keyboard_input import apply_recording_control

from lerobot_robot_trossen.light_viewer import LightViewer
from lerobot_robot_trossen.rivet import RivetRobot

logger = logging.getLogger(__name__)

# (arm, report field) -> recording control
_BUTTON_CONTROLS = {
    ("left", "button_right_pressed"): "right",
    ("left", "button_left_pressed"): "left",
}
_STOP_BUTTON = ("left", "button_top_pressed")
_STOP_HOLD_S = 1.0

_record_loop = lerobot_record.record_loop
_light_display = False
_viewer = None
_buttons_hooked = False


def _start_viewer(robot):
    global _viewer
    cams = {k: v for k, v in robot.observation_features.items() if isinstance(v, tuple) and v[-1] == 3}
    _viewer = LightViewer(cams)
    get_observation = robot.get_observation

    def get_observation_and_push():
        obs = get_observation()
        _viewer.push(obs)
        return obs

    robot.get_observation = get_observation_and_push


def _hook_glide_buttons(teleop, events):
    """Apply Glide button presses to events after each get_action. False if no Glides."""
    try:
        drivers = {"left": teleop.left_arm.driver, "right": teleop.right_arm.driver}
        reports = {arm: d.get_glide_handle_io_report() for arm, d in drivers.items()}
    except (AttributeError, trossen_arm.LogicError):  # not bimanual / not a Glide
        return False

    def is_pressed(button):
        arm, field = button
        return bool(getattr(reports[arm], field))

    # seed from current state so a held button isn't a press
    was_pressed = {b: is_pressed(b) for b in _BUTTON_CONTROLS}
    stop_since = None
    stop_sent = False
    get_action = teleop.get_action

    def get_action_and_check_buttons():
        nonlocal stop_since, stop_sent
        action = get_action()
        for arm, d in drivers.items():
            reports[arm] = d.get_glide_handle_io_report()

        for button, control in _BUTTON_CONTROLS.items():
            pressed = is_pressed(button)
            if pressed and not was_pressed[button]:
                logger.info(f"Glide {button[0]} {button[1]}")
                apply_recording_control(control, events)
            was_pressed[button] = pressed

        if is_pressed(_STOP_BUTTON):
            now = time.perf_counter()
            stop_since = stop_since or now
            if not stop_sent and now - stop_since >= _STOP_HOLD_S:
                apply_recording_control("esc", events)
                stop_sent = True
        else:
            stop_since = None
            stop_sent = False
        return action

    teleop.get_action = get_action_and_check_buttons
    return True


def record_loop(robot, *args, dataset=None, **kwargs):
    global _buttons_hooked
    if _light_display and _viewer is None:
        _start_viewer(robot)

    # events is the same dict every call, so hook once
    teleop = kwargs.get("teleop")
    if not _buttons_hooked and teleop is not None and kwargs.get("events") is not None:
        _buttons_hooked = True
        if _hook_glide_buttons(teleop, kwargs["events"]):
            logger.info("Glide session buttons enabled")

    # record() runs this loop once per episode with a dataset, then again without one while the
    # environment is reset, so only zero the odometry when an episode starts
    if dataset is not None and isinstance(robot, RivetRobot):
        robot.reset_odometry(blocking=True)
    return _record_loop(robot, *args, dataset=dataset, **kwargs)


def main():
    global _light_display
    # our own flag: take it off argv so lerobot-record's parser doesn't reject it
    if "--light_display" in sys.argv:
        sys.argv.remove("--light_display")
        _light_display = True
    # record() looks up record_loop from its module when called, so this swaps in the wrapper
    lerobot_record.record_loop = record_loop
    register_third_party_plugins()
    try:
        lerobot_record.record()
    finally:
        if _viewer is not None:
            _viewer.close()


if __name__ == "__main__":
    main()
