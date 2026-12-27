"""Strict compact JWS profile for a specific inert release."""

from __future__ import annotations

import base64
import re
from hashlib import sha256
from typing import TYPE_CHECKING

from loushang.plugin.artifacts.wheels.archive import require_author_wheel_identity
from loushang.plugin.protocol.strict_json import StrictPluginJsonCodec as Json

if TYPE_CHECKING:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

MAX_PROOF = 4096


class TrustError(ValueError):
    """A fixed, safe refusal reason for presentation to the operator."""


def publisher_id(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch("[a-z][a-z0-9_-]{0,31}", value):
        raise ValueError("Invalid publisher")
    return value


def hexadecimal(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch("[a-f0-9]{64}", value):
        raise ValueError("Invalid identifier")
    return value


def header(key: str) -> dict[str, str]:
    return {"alg": "Ed25519", "kid": hexadecimal(key), "typ": "loushang-plugin+jws"}


def statement(publisher: str, plugin: str, version: str, digest: str) -> bytes:
    require_author_wheel_identity(plugin, version, label="Release")
    return Json.encode(dict(schemaVersion=1, publisher=publisher_id(publisher),
                            pluginId=plugin, version=version, sha256=hexadecimal(digest)))


def sign(key: Ed25519PrivateKey, publisher: str, plugin: str, version: str, digest: str) -> str:
    from joserfc import jws
    from joserfc.jwk import OKPKey

    kid = sha256(key.public_key().public_bytes_raw()).hexdigest()
    return jws.serialize_compact(header(kid), statement(publisher, plugin, version, digest),
                                 OKPKey.import_key(key), algorithms=["Ed25519"])


def _segment(value: str) -> bytes:
    decoded = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    if base64.urlsafe_b64encode(decoded).rstrip(b"=").decode() != value:
        raise ValueError
    return decoded


def read_header(proof: str, expected: bytes) -> str:
    try:
        if not isinstance(proof, str) or not 0 < len(proof) <= MAX_PROOF:
            raise ValueError
        protected, payload, signature = map(_segment, proof.split("."))
        fields = Json.decode_bytes(protected)
        if not isinstance(fields, dict) or len(signature) != 64:
            raise ValueError
        kid = hexadecimal(fields.get("kid"))
        if protected != Json.encode(header(kid)):
            raise ValueError
    except (TypeError, ValueError) as exc:
        raise TrustError("invalid_proof") from exc
    if payload != expected:
        raise TrustError("release_identity_mismatch")
    return kid


def verify(proof: str, public: bytes, expected: bytes) -> None:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from joserfc import jws
    from joserfc.jwk import OKPKey

    try:
        key = OKPKey.import_key(Ed25519PublicKey.from_public_bytes(public))
        verified = jws.deserialize_compact(proof, key, algorithms=["Ed25519"])
        if verified.payload != expected:
            raise ValueError
    except Exception:
        raise TrustError("invalid_signature") from None
