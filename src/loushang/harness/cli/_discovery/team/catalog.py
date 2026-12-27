"""An inert, complete team snapshot. The index is the publication point."""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from loushang.foundation.json import _unique_json_object_hook
from loushang.harness.cli._plugin_diagnostics import InspectWheel, WheelCandidate
from loushang.harness.cli._plugin_selection import terminal_token
from loushang.harness.package_product import release_trust
from loushang.harness.package_product.release_trust.files import read_file as read_file
from loushang.harness.package_product.release_trust.files import read_proof, sidecar
from loushang.harness.package_product.release_trust.statement import MAX_PROOF
from loushang.plugin.artifacts.wheels.archive import (
    AUTHORED_DATA_WHEEL_FILENAME_LIMIT,
    AUTHORED_DATA_WHEEL_FILENAME_PATTERN,
    AUTHORED_DATA_WHEEL_MAX_BYTES,
    require_author_wheel_identity,
)
from loushang.plugin.artifacts.wheels.resources import authored_resource_wheel_filename

INDEX_LIMIT = 256 * 1024
WHEEL_LIMIT = AUTHORED_DATA_WHEEL_MAX_BYTES


def decode(data: bytes) -> dict:
    value = json.loads(data.decode(), object_pairs_hook=_unique_json_object_hook(lambda: "Duplicate"))
    if not isinstance(value, dict):
        raise ValueError("Invalid document")
    return value


def _token(value: object) -> str:
    token = terminal_token(value)
    if len(token) > 128:
        raise ValueError("Token too long")
    return token


def _candidate(row: object) -> WheelCandidate:
    if not isinstance(row, dict) or row.keys() != {"pluginId", "version", "sha256", "resources"}:
        raise ValueError("Invalid release")
    key, version, digest = map(_token, (row["pluginId"], row["version"], row["sha256"]))
    require_author_wheel_identity(key, version, label="Team")
    items = row["resources"]
    if not isinstance(items, list) or not 1 <= len(items) <= 8:
        raise ValueError("Invalid resource count")
    facts: list[tuple[str, str, str]] = []
    for item in items:
        if not isinstance(item, list) or len(item) != 3:
            raise ValueError("Invalid declaration")
        kind, identity, name = map(_token, item)
        if any(prev == identity or (k, n) == (kind, name) for k, prev, n in facts):
            raise ValueError("Ambiguous resource")
        facts.append((kind, identity, name))
    if len(facts) == 1:
        return WheelCandidate(key, version, digest, *facts[0])
    return WheelCandidate(key, version, digest, "bundle", "", "", tuple(facts))


@dataclass(frozen=True, slots=True)
class Snapshot:
    rows: dict[str, WheelCandidate]
    proofs: dict[str, str]


def parse(body: bytes) -> Snapshot:
    if len(body) > INDEX_LIMIT:
        raise ValueError("Oversized catalog")
    doc = decode(body)
    if (doc.keys() != {"schemaVersion", "releases"} or type(doc["schemaVersion"]) is not int
            or doc["schemaVersion"] not in (1, 2) or not isinstance(doc["releases"], list) or not 1 <= len(doc["releases"]) <= 32):
        raise ValueError("Invalid catalog")
    result: dict[str, WheelCandidate] = {}
    seen: set[str] = set()
    proofs = {}
    for row in doc["releases"]:
        if not isinstance(row, dict):
            raise ValueError("Invalid row")
        if doc["schemaVersion"] == 2:
            proof = row.pop("proof", None)
            if not isinstance(proof, str) or not proof.isascii() or not 0 < len(proof) <= MAX_PROOF:
                raise ValueError("Missing proof")
        item = _candidate(row)
        if doc["schemaVersion"] == 2:
            proofs[item.digest] = proof
        filename = authored_resource_wheel_filename(item.plugin_id, item.version)
        if len(filename) > AUTHORED_DATA_WHEEL_FILENAME_LIMIT or filename in result or item.digest in seen:
            raise ValueError("Invalid or ambiguous filename")
        result[filename] = item
        seen.add(item.digest)
    return Snapshot(result, proofs)


def publish(
    target: Path, sources: list[Path], inspect: InspectWheel, check: Callable[[], None], *, signed_author: bool = False,
) -> bool:
    if not 1 <= len(sources) <= 32:
        raise ValueError("Invalid snapshot size")
    check()
    target.mkdir(mode=0o700)
    rows: list[dict[str, object]] = []
    policy = release_trust.observe()
    for source in sources:
        if not AUTHORED_DATA_WHEEL_FILENAME_PATTERN.fullmatch(source.name):
            raise ValueError("Invalid filename")
        check()
        copy = target / source.name
        with copy.open("xb") as output:
            output.write(read_file(source, WHEEL_LIMIT))
        item = inspect(copy)
        if item is None or authored_resource_wheel_filename(item.plugin_id, item.version) != source.name:
            raise ValueError("Invalid release")
        rows.append(dict(pluginId=item.plugin_id, version=item.version, sha256=item.digest,
                         resources=item.resources or ((item.kind, item.contribution_id, item.label),)))
        proof = read_proof(source)
        if proof is None and signed_author:
            raise ValueError("Signed publication requires proof")
        if proof is not None:
            policy.require(item.plugin_id, item.version, item.digest, proof)
            if signed_author:
                with sidecar(copy).open("xb") as out:
                    out.write(proof.encode("ascii"))
            rows[-1]["proof"] = proof
    signed = "proof" in rows[0]
    if any(("proof" in row) != signed for row in rows):
        raise ValueError("Mixed snapshot")
    body = json.dumps(dict(schemaVersion=2 if signed else 1, releases=rows), separators=(",", ":")).encode()
    parse(body)
    with NamedTemporaryFile(dir=target) as temp:
        temp.write(body)
        temp.flush()
        check()
        os.link(temp.name, target / "index.json")
    return signed
