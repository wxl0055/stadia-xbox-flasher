from __future__ import annotations

import base64
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from core.device import DeviceInfo, FirmwareKind, MockBackend
from core.fuse_policy import FuseAction, evaluate_fuse
from core.manifest import ManifestError, find_entry, load_manifest, verify_manifest


def _public_b64(key: Ed25519PrivateKey) -> str:
    raw = key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return base64.b64encode(raw).decode("ascii")


class ManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.key = Ed25519PrivateKey.generate()
        self.pub = _public_b64(self.key)
        self.data = b"test-firmware-bytes"
        self.entry = {
            "version": "v1.0",
            "file": "v1-final.bin",
            "sha256": hashlib.sha256(self.data).hexdigest(),
            "size": len(self.data),
        }
        self.raw = json.dumps({"schema": 1, "firmware": [self.entry]}, indent=2).encode("utf-8")
        self.sig = base64.b64encode(self.key.sign(self.raw)).decode("ascii")

    def _sign(self, payload: bytes) -> str:
        return base64.b64encode(self.key.sign(payload)).decode("ascii")

    def test_valid_manifest(self) -> None:
        entries = verify_manifest(self.raw, self.sig, self.pub)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].version, "v1.0")
        self.assertEqual(entries[0].filename, "v1-final.bin")
        self.assertEqual(entries[0].size, len(self.data))

    def test_tampered_manifest_rejected(self) -> None:
        tampered = self.raw.replace(b"v1.0", b"v9.9")
        with self.assertRaises(ManifestError):
            verify_manifest(tampered, self.sig, self.pub)

    def test_path_traversal_rejected(self) -> None:
        bad = {"schema": 1, "firmware": [dict(self.entry, file="../evil.bin")]}
        payload = json.dumps(bad, indent=2).encode("utf-8")
        with self.assertRaises(ManifestError):
            verify_manifest(payload, self._sign(payload), self.pub)

    def test_duplicate_entry_rejected(self) -> None:
        payload = json.dumps({"schema": 1, "firmware": [self.entry, self.entry]}).encode("utf-8")
        with self.assertRaises(ManifestError):
            verify_manifest(payload, self._sign(payload), self.pub)

    def test_project_manifest_loads(self) -> None:
        entries = load_manifest()
        self.assertEqual({entry.version for entry in entries}, {"v1.0", "v2.0", "v2.3"})

    def test_match_entry(self) -> None:
        entries = verify_manifest(self.raw, self.sig, self.pub)
        self.assertEqual(find_entry(entries, self.data), entries[0])
        self.assertIsNone(find_entry(entries, b"other"))


def _info(*, connected: bool = True, fused: bool | None = False) -> DeviceInfo:
    return DeviceInfo(
        connected=connected,
        transport="USB",
        fused=fused,
        firmware_kind=FirmwareKind.THIRD_PARTY,
        version="v2.3",
        detail="test",
    )


class FusePolicyTests(unittest.TestCase):
    def test_not_connected(self) -> None:
        self.assertEqual(
            evaluate_fuse(_info(connected=False, fused=None), False).action,
            FuseAction.DISABLED_NOT_CONNECTED,
        )

    def test_already_fused(self) -> None:
        state = evaluate_fuse(_info(fused=True), True)
        self.assertEqual(state.action, FuseAction.DISABLED_ALREADY_FUSED)
        self.assertIn("无需", state.detail)

    def test_unknown_state(self) -> None:
        self.assertEqual(
            evaluate_fuse(_info(fused=None), True).action,
            FuseAction.DISABLED_UNKNOWN,
        )

    def test_unfused_requires_risk_acceptance(self) -> None:
        self.assertEqual(
            evaluate_fuse(_info(fused=False), False).action,
            FuseAction.DISABLED_NEEDS_RISK,
        )
        self.assertTrue(evaluate_fuse(_info(fused=False), False).needs_risk)

    def test_unfused_enabled_after_risk(self) -> None:
        state = evaluate_fuse(_info(fused=False), True)
        self.assertEqual(state.action, FuseAction.ENABLED)
        self.assertTrue(state.enabled)


class MockBackendTests(unittest.TestCase):
    def test_flash_and_fuse_flow(self) -> None:
        backend = MockBackend()
        data = b"test-firmware"
        digest = hashlib.sha256(data).hexdigest()
        self.assertTrue(backend.probe().connected)
        self.assertFalse(backend.probe().fused)
        self.assertIn("模拟刷入完成", backend.flash(data, digest, "v1.0"))
        self.assertEqual(backend.probe().version, "v1.0")
        self.assertIn("模拟熔断完成", backend.burn_fuse())
        self.assertTrue(backend.probe().fused)
        with self.assertRaises(RuntimeError):
            backend.burn_fuse()

    def test_wrong_hash_rejected(self) -> None:
        backend = MockBackend()
        with self.assertRaises(RuntimeError):
            backend.flash(b"test-firmware", "0" * 64, "v1.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
