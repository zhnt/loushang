"""Explicit author-only signing of an existing verified document release."""

from __future__ import annotations

import argparse
import os
import sys
from hashlib import sha256
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from loushang.harness.package_product.release_trust.files import read_file, sidecar
from loushang.harness.package_product.release_trust.statement import sign
from loushang.plugin.artifacts.wheels.validation import DataWheelFacts
from loushang.plugin.authoring.coding.validation import inspect_coding_data_wheel


def _create(path: Path, body: bytes) -> None:
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
        stream.write(body)


def generate_key(path: Path) -> tuple[str, str]:
    key = Ed25519PrivateKey.generate()
    _create(path, key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                   serialization.NoEncryption()))
    public = key.public_key().public_bytes_raw()
    return public.hex(), sha256(public).hexdigest()


def sign_release(key: Path, publisher: str, wheel: Path, plugin_id: str, version: str, digest: str) -> None:
    loaded = serialization.load_pem_private_key(read_file(key, 16384, private=True), password=None)
    if not isinstance(loaded, Ed25519PrivateKey):
        raise ValueError
    proof = sign(loaded, publisher, plugin_id, version, digest)
    _create(sidecar(wheel), proof.encode("ascii"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="action")
    commands.add_parser("keygen").add_argument("key", type=Path)
    release = commands.add_parser("sign")
    release.add_argument("key", type=Path)
    release.add_argument("publisher")
    release.add_argument("wheel", type=Path)
    args = parser.parse_args()
    try:
        if os.name != "posix":
            raise ValueError
        if args.action == "keygen":
            public, kid = generate_key(args.key)
            print(f"publicKey {public}\nkid {kid}")
        else:
            facts = inspect_coding_data_wheel(args.wheel)
            if not isinstance(facts, DataWheelFacts):
                raise ValueError
            item = facts.identity
            sign_release(args.key, args.publisher, args.wheel, item.plugin_id, item.version, item.digest)
            print(f"Signed {item.plugin_id} {item.version} SHA256 {item.digest}")
        return 0
    except Exception:
        print("Signing refused. Check POSIX, the private key, publisher, Wheel and new destination.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
