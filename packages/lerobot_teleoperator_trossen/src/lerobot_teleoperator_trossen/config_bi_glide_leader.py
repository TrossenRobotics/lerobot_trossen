from dataclasses import dataclass

from lerobot.teleoperators.config import TeleoperatorConfig

from lerobot_teleoperator_trossen.config_bi_trossen_leader import (
    BiTrossenLeaderRobotConfig,
)


@TeleoperatorConfig.register_subclass("bi_glide_leader_teleop")
@dataclass
class BiGlideLeaderRobotConfig(BiTrossenLeaderRobotConfig):
    # IP addresses and joint names are in BiTrossenLeaderRobotConfig

    # The effort (N) that each Glide trigger maintains against the finger.
    left_arm_trigger_effort: float = 0.0
    right_arm_trigger_effort: float = 0.0

    # The trigger is remapped linearly from its physical position to the range within
    # [trigger_remapping_min, trigger_remapping_max].
    trigger_remapping_min: float = 0.0
    trigger_remapping_max: float = 0.044  # Defaults to range of WidowX follower
