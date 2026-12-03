#!/usr/bin/env python3
"""Sign manifest/manifest.json with the offline Ed25519 private key."""
from __future__ import annotations

import base64
from pathlib import Path

from cryptography.hazmat.primitives import serialization

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "manifest" / "manifest.json"
SIGNATURE = ROOT / "manifest" / "manifest.sig"
PRIVATE_KEY = ROOT / "keys" / "private.pem"


def main() -> None:
    private_key = serialization.load_pem_private_key(PRIVATE_KEY.read_bytes(), password=None)
    payload = MANIFEST.read_bytes()
    signature = private_key.sign(payload)
    SIGNATURE.write_text(base64.b64encode(signature).decode("ascii") + "\n", encoding="ascii")
    print(f"signed {len(payload)} bytes -> {SIGNATURE}")


if __name__ == "__main__":
    main()
