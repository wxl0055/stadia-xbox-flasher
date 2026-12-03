"""Signed firmware manifest verification (metadata only).

The tool ships no firmware. manifest.json lists allowed version, filename,
size and SHA-256; the user selects a .bin, the tool hashes it and accepts only
entries present in the signed manifest.
"""
from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from core.trust import PUBLIC_KEY_B64

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_DIR = ROOT / "manifest"


class ManifestError(Exception):
    """The manifest failed verification."""


@dataclass(frozen=True)
class FirmwareEntry:
    version: str
    filename: str
    sha256: str
    size: int


def _decode_b64(value: str, what: str) -> bytes:
    try:
        return base64.b64decode(value.strip(), validate=True)
    except Exception as exc:  # noqa: BLE001 - report a manifest error to the UI
        raise ManifestError(f"{what}不是有效的 Base64") from exc


def verify_manifest(
    manifest_bytes: bytes,
    signature_b64: str,
    public_key_b64: str,
) -> list[FirmwareEntry]:
    """Verify the signature and parse the allowed firmware list."""
    public_raw = _decode_b64(public_key_b64, "公钥")
    if len(public_raw) != 32:
        raise ManifestError("公钥长度不是 32 字节")
    signature = _decode_b64(signature_b64, "签名")
    if len(signature) != 64:
        raise ManifestError("签名长度不是 64 字节")

    try:
        Ed25519PublicKey.from_public_bytes(public_raw).verify(signature, manifest_bytes)
    except InvalidSignature as exc:
        raise ManifestError("固件清单无效：不是本项目认可的清单") from exc

    try:
        data = json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ManifestError("固件清单不是有效的 UTF-8 JSON") from exc
    if not isinstance(data, dict) or data.get("schema") != 1:
        raise ManifestError("固件清单版本不支持")
    items = data.get("firmware")
    if not isinstance(items, list) or not items:
        raise ManifestError("固件清单没有条目")

    entries: list[FirmwareEntry] = []
    seen_versions: set[str] = set()
    seen_files: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            raise ManifestError("固件条目格式错误")
        version = item.get("version")
        filename = item.get("file")
        expected_sha = item.get("sha256")
        expected_size = item.get("size")
        if not isinstance(version, str) or not version.strip():
            raise ManifestError("固件条目缺少版本")
        if not isinstance(filename, str) or not filename or Path(filename).name != filename:
            raise ManifestError(f"{version}: 文件名不合法")
        if not isinstance(expected_sha, str) or len(expected_sha) != 64:
            raise ManifestError(f"{version}: SHA-256 格式错误")
        if not isinstance(expected_size, int) or isinstance(expected_size, bool) or expected_size <= 0:
            raise ManifestError(f"{version}: 文件大小错误")
        if version in seen_versions or filename in seen_files:
            raise ManifestError(f"{version}: 条目重复")
        seen_versions.add(version)
        seen_files.add(filename)
        entries.append(
            FirmwareEntry(
                version=version,
                filename=filename,
                sha256=expected_sha.lower(),
                size=expected_size,
            )
        )
    return entries


def load_manifest(public_key_b64: str = PUBLIC_KEY_B64) -> list[FirmwareEntry]:
    """Load manifest/manifest.json and manifest/manifest.sig from the tool."""
    manifest_path = MANIFEST_DIR / "manifest.json"
    signature_path = MANIFEST_DIR / "manifest.sig"
    if not manifest_path.is_file():
        raise ManifestError("找不到 manifest/manifest.json")
    if not signature_path.is_file():
        raise ManifestError("找不到 manifest/manifest.sig")
    return verify_manifest(
        manifest_path.read_bytes(),
        signature_path.read_text(encoding="ascii"),
        public_key_b64,
    )


def find_entry(entries: list[FirmwareEntry], data: bytes) -> FirmwareEntry | None:
    """Return the manifest entry matching this exact firmware content, if any."""
    digest = hashlib.sha256(data).hexdigest()
    for entry in entries:
        if entry.size == len(data) and entry.sha256 == digest:
            return entry
    return None
