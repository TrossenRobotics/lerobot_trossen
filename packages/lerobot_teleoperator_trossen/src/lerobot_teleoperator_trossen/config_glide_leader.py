from dataclasses import dataclass

from lerobot.teleoperators.config import TeleoperatorConfig

from lerobot_teleoperator_trossen.config_trossen_leader import TrossenLeaderTeleopConfig


@dataclass
class GlideLeaderTeleopConfig(TrossenLeaderTeleopConfig):
    # IP address and joint names are in TrossenLeaderTeleopConfig

    # The effort (N) that the Glide trigger maintains against the finger.
    trigger_effort: float = 0.0

    # The trigger is remapped linearly from its physical position to the range within
    # [trigger_remapping_min, trigger_remapping_max].
    trigger_remapping_min: float = 0.0
    trigger_remapping_max: float = 0.044  # Defaults to range of WidowX follower


@TeleoperatorConfig.register_subclass("glideleft_leader_teleop")
@dataclass
class GlideLeftLeaderTeleopConfig(GlideLeaderTeleopConfig):
    # All other configuration is in GlideLeaderTeleopConfig
    pass


@TeleoperatorConfig.register_subclass("glideright_leader_teleop")
@dataclass
class GlideRightLeaderTeleopConfig(GlideLeaderTeleopConfig):
    # All other configuration is in GlideLeaderTeleopConfig
    pass
