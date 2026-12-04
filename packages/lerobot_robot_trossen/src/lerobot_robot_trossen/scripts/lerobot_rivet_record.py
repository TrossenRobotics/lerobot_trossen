"""lerobot-record that also zeroes the Rivet odometry at the start of every episode.

Takes the same arguments as lerobot-record, e.g.
`uv run lerobot-rivet-record --robot.type=rivet_robot ...`

Add `--light_display` to stream the cameras to a browser at http://<robot>:8765.
"""

import sys

from lerobot.scripts import lerobot_record
from lerobot.utils.import_utils import register_third_party_plugins

from lerobot_robot_trossen.light_viewer import LightViewer
from lerobot_robot_trossen.rivet import RivetRobot

_record_loop = lerobot_record.record_loop
_light_display = False
_viewer = None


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


def record_loop(robot, *args, dataset=None, **kwargs):
    if _light_display and _viewer is None:
        _start_viewer(robot)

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
