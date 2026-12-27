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
            key = Ed25519PrivateKey.generate()
            _create(args.key, key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                serialization.NoEncryption()))
            public = key.public_key().public_bytes_raw()
            print(f"publicKey {public.hex()}\nkid {sha256(public).hexdigest()}")
        else:
            loaded = serialization.load_pem_private_key(read_file(args.key, 16384, private=True), password=None)
            facts = inspect_coding_data_wheel(args.wheel)
            if not isinstance(loaded, Ed25519PrivateKey) or not isinstance(facts, DataWheelFacts):
                raise ValueError
            item = facts.identity
            proof = sign(loaded, args.publisher, item.plugin_id, item.version, item.digest)
            _create(sidecar(args.wheel), proof.encode("ascii"))
            print(f"Signed {item.plugin_id} {item.version} SHA256 {item.digest}")
        return 0
    except Exception:
        print("Signing refused. Check POSIX, the private key, publisher, Wheel and new destination.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
