"""Device backend contract.

The real USB/SDP backend is intentionally not implemented yet: G0 is not
passed and device access requires separate authorization. The GUI can run
against MockBackend in demo mode; UnavailableBackend makes the real path
refuse safely instead of pretending success.
"""
from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class FirmwareKind(str, Enum):
    STOCK = "stock"
    THIRD_PARTY = "third_party"
    UNKNOWN = "unknown"

    @property
    def label(self) -> str:
        return {
            FirmwareKind.STOCK: "原厂固件",
            FirmwareKind.THIRD_PARTY: "三方固件",
            FirmwareKind.UNKNOWN: "未知",
        }[self]


@dataclass(frozen=True)
class DeviceInfo:
    connected: bool
    transport: str
    fused: bool | None
    firmware_kind: FirmwareKind
    version: str
    detail: str

    @property
    def fused_label(self) -> str:
        if self.fused is True:
            return "已熔断"
        if self.fused is False:
            return "未熔断"
        return "未知"


class DeviceBackend(ABC):
    """All methods must be safe to call from the GUI thread."""

    @abstractmethod
    def probe(self) -> DeviceInfo:
        ...

    @abstractmethod
    def flash(self, data: bytes, expected_sha256: str, version: str) -> str:
        ...

    @abstractmethod
    def burn_fuse(self) -> str:
        ...


class UnavailableBackend(DeviceBackend):
    def probe(self) -> DeviceInfo:
        return DeviceInfo(
            connected=False,
            transport="-",
            fused=None,
            firmware_kind=FirmwareKind.UNKNOWN,
            version="-",
            detail="真实设备后端未启用：G0 未通过，需单独授权",
        )

    def flash(self, data: bytes, expected_sha256: str, version: str) -> str:
        raise RuntimeError("真实刷机后端未启用：G0 未通过，需单独授权")

    def burn_fuse(self) -> str:
        raise RuntimeError("真实熔断后端未启用：G0 未通过，需单独授权")


class MockBackend(DeviceBackend):
    """Demo backend for UI review and automated tests."""

    def __init__(
        self,
        *,
        connected: bool = True,
        fused: bool = False,
        firmware_kind: FirmwareKind = FirmwareKind.THIRD_PARTY,
        version: str = "v2.3",
    ) -> None:
        self.connected = connected
        self.fused = fused
        self.firmware_kind = firmware_kind
        self.version = version

    def probe(self) -> DeviceInfo:
        if not self.connected:
            return DeviceInfo(
                connected=False,
                transport="-",
                fused=None,
                firmware_kind=FirmwareKind.UNKNOWN,
                version="-",
                detail="模拟设备未连接",
            )
        return DeviceInfo(
            connected=True,
            transport="USB（模拟）",
            fused=self.fused,
            firmware_kind=self.firmware_kind,
            version=self.version,
            detail="演示模式：模拟设备，未执行真实刷机或熔断",
        )

    def flash(self, data: bytes, expected_sha256: str, version: str) -> str:
        if not self.connected:
            raise RuntimeError("模拟设备未连接")
        actual = hashlib.sha256(data).hexdigest()
        if actual.lower() != expected_sha256.lower():
            raise RuntimeError("固件 SHA-256 不符，拒绝刷入")
        self.version = version
        self.firmware_kind = FirmwareKind.THIRD_PARTY
        return "模拟刷入完成"

    def burn_fuse(self) -> str:
        if not self.connected:
            raise RuntimeError("模拟设备未连接")
        if self.fused:
            raise RuntimeError("设备已经熔断")
        self.fused = True
        return "模拟熔断完成：设备状态已变为已熔断"
