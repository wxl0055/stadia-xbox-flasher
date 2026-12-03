"""UI-independent fuse-button gating rules."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from core.device import DeviceInfo


class FuseAction(str, Enum):
    DISABLED_NOT_CONNECTED = "disabled_not_connected"
    DISABLED_ALREADY_FUSED = "disabled_already_fused"
    DISABLED_UNKNOWN = "disabled_unknown"
    DISABLED_NEEDS_RISK = "disabled_needs_risk"
    ENABLED = "enabled"


@dataclass(frozen=True)
class FuseState:
    action: FuseAction
    label: str
    detail: str

    @property
    def enabled(self) -> bool:
        return self.action is FuseAction.ENABLED

    @property
    def needs_risk(self) -> bool:
        return self.action is FuseAction.DISABLED_NEEDS_RISK


def evaluate_fuse(info: DeviceInfo, risk_accepted: bool) -> FuseState:
    """Decide whether the fuse button may run.

    - not connected: disabled
    - already fused: disabled, explain no action is needed
    - fused state unknown: disabled
    - unfused but risk not accepted: disabled until the user accepts the risk
    - unfused and risk accepted: enabled
    """
    if not info.connected:
        return FuseState(
            FuseAction.DISABLED_NOT_CONNECTED,
            "熔断（未连接）",
            "连接设备并检测状态后才能熔断",
        )
    if info.fused is True:
        return FuseState(
            FuseAction.DISABLED_ALREADY_FUSED,
            "已熔断",
            "设备已经熔断，无需再次操作",
        )
    if info.fused is None:
        return FuseState(
            FuseAction.DISABLED_UNKNOWN,
            "熔断（状态未知）",
            "无法确认设备是否已熔断，已禁用",
        )
    if not risk_accepted:
        return FuseState(
            FuseAction.DISABLED_NEEDS_RISK,
            "熔断（需先确认风险）",
            "请先阅读并确认风险声明",
        )
    return FuseState(
        FuseAction.ENABLED,
        "执行熔断",
        "设备未熔断，已确认风险",
    )
