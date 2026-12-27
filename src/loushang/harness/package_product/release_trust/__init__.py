"""One offline publisher policy observation at a Product decision boundary."""

from __future__ import annotations

import os
import re
import time
from collections.abc import Mapping
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from types import MappingProxyType

from loushang.plugin.protocol.strict_json import StrictPluginJsonCodec

from .files import read_file
from .statement import (
    TrustError,
    hexadecimal,
    publisher_id,
    read_header,
    statement,
    verify,
)


@dataclass(frozen=True, slots=True)
class Credential:
    publisher: str
    public: bytes
    start: int
    end: int
    revoked: bool


def _plugin(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch("[a-z][a-z0-9]{0,179}", value):
        raise ValueError
    return value


@dataclass(frozen=True, slots=True)
class Policy:
    publishers: Mapping[str, str]
    unsigned: frozenset[str] | None
    keys: Mapping[str, Credential]
    now: int
    invalid: bool = False

    def require(
        self, plugin: str, version: str, digest: str, proof: str | None,
        *, required: bool = False,
    ) -> str:
        if self.invalid:
            raise TrustError("invalid_policy")
        if proof is None:
            if required or (self.unsigned is not None and plugin not in self.unsigned):
                raise TrustError("signature_required")
            return "unsigned local compatibility"
        publisher = self.publishers.get(plugin)
        if publisher is None:
            raise TrustError("publisher_not_configured")
        expected = statement(publisher, plugin, version, digest)
        kid = read_header(proof, expected)
        key = self.keys.get(kid)
        if key is None or key.publisher != publisher:
            raise TrustError("untrusted_key")
        if key.revoked:
            raise TrustError("revoked_key")
        if self.now < key.start:
            raise TrustError("key_not_yet_valid")
        if self.now >= key.end:
            raise TrustError("expired_key")
        verify(proof, key.public, expected)
        return f"verified publisher {publisher} key {kid}"


def _parse(doc: object, now: int) -> Policy:
    if (not isinstance(doc, dict) or doc.keys() != {"schemaVersion", "plugins", "unsignedLocal", "keys"}
            or type(doc["schemaVersion"]) is not int or doc["schemaVersion"] != 1):
        raise ValueError
    plugins, local, rows = doc["plugins"], doc["unsignedLocal"], doc["keys"]
    if (not isinstance(plugins, dict) or len(plugins) > 128 or not isinstance(local, list) or len(local) > 128
            or not isinstance(rows, list) or len(rows) > 64):
        raise ValueError
    publishers = {_plugin(k): publisher_id(v) for k, v in plugins.items()}
    unsigned = frozenset(map(_plugin, local))
    if len(unsigned) != len(local) or not unsigned.isdisjoint(publishers):
        raise ValueError
    keys = {}
    for row in rows:
        if not isinstance(row, dict) or row.keys() != {"publisher", "publicKey", "notBefore", "expires", "revoked"}:
            raise ValueError
        public = bytes.fromhex(hexadecimal(row["publicKey"]))
        kid = sha256(public).hexdigest()
        start, end, revoked = row["notBefore"], row["expires"], row["revoked"]
        if (kid in keys or type(start) is not int or type(end) is not int
                or not 0 <= start < end or type(revoked) is not bool):
            raise ValueError
        keys[kid] = Credential(publisher_id(row["publisher"]), public, start, end, revoked)
    return Policy(MappingProxyType(publishers), unsigned, MappingProxyType(keys), now)


class PolicyReader:
    """Reuse only parsed data from byte-identical reads inside one Product reader."""

    def __init__(self) -> None:
        self._last: tuple[bytes, Policy] | None = None

    def parse(self, body: bytes) -> Policy:
        prior = self._last
        if prior is not None and prior[0] == body:
            return replace(prior[1], now=int(time.time()))
        policy = _parse(StrictPluginJsonCodec.decode_bytes(body), int(time.time()))
        self._last = body, policy
        return policy


def observe(reader: PolicyReader | None = None) -> Policy:
    now = int(time.time())
    if os.name != "posix":
        return Policy({}, None, {}, now)
    try:
        path = Path.home() / ".loushang-plugin-trust.json"
        try:
            path.lstat()
        except FileNotFoundError:
            return Policy({}, None, {}, now)
        return (reader or PolicyReader()).parse(read_file(path, 65536, private=True))
    except (ValueError, TypeError, OSError, RuntimeError):
        return Policy({}, frozenset(), {}, now, invalid=True)
