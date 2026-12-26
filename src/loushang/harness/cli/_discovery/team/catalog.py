"""An inert, complete team snapshot. The index is the publication point."""

from __future__ import annotations

import json
import os
import stat
from collections.abc import Callable
from pathlib import Path
from tempfile import NamedTemporaryFile

from loushang.foundation.json import _unique_json_object_hook
from loushang.harness.cli._plugin_diagnostics import InspectWheel, WheelCandidate
from loushang.harness.cli._plugin_selection import terminal_token
from loushang.plugin.artifacts.wheels.archive import (
    AUTHORED_DATA_WHEEL_FILENAME_LIMIT,
    AUTHORED_DATA_WHEEL_FILENAME_PATTERN,
    AUTHORED_DATA_WHEEL_MAX_BYTES,
    require_author_wheel_identity,
)
from loushang.plugin.artifacts.wheels.resources import authored_resource_wheel_filename

INDEX_LIMIT = 256 * 1024
WHEEL_LIMIT = AUTHORED_DATA_WHEEL_MAX_BYTES


def read_file(path: Path, limit: int, *, private: bool = False) -> bytes:
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError("Invalid input")
        if private and (info.st_uid != os.geteuid() or info.st_mode & 0o077 or info.st_nlink != 1):
            raise ValueError("Unsafe file")
        data = stream.read(limit + 1)
        if len(data) != info.st_size or not os.path.samestat(info, path.lstat()):
            raise ValueError("Changed input")
        return data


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


def parse(body: bytes) -> dict[str, WheelCandidate]:
    if len(body) > INDEX_LIMIT:
        raise ValueError("Oversized catalog")
    doc = decode(body)
    if (doc.keys() != {"schemaVersion", "releases"} or type(doc["schemaVersion"]) is not int
            or doc["schemaVersion"] != 1 or not isinstance(doc["releases"], list) or not 1 <= len(doc["releases"]) <= 32):
        raise ValueError("Invalid catalog")
    result: dict[str, WheelCandidate] = {}
    seen: set[str] = set()
    for row in doc["releases"]:
        item = _candidate(row)
        filename = authored_resource_wheel_filename(item.plugin_id, item.version)
        if len(filename) > AUTHORED_DATA_WHEEL_FILENAME_LIMIT or filename in result or item.digest in seen:
            raise ValueError("Invalid or ambiguous filename")
        result[filename] = item
        seen.add(item.digest)
    return result


def publish(target: Path, sources: list[Path], inspect: InspectWheel, check: Callable[[], None]) -> None:
    if not 1 <= len(sources) <= 32:
        raise ValueError("Invalid snapshot size")
    check()
    target.mkdir(mode=0o700)
    rows = []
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
    body = json.dumps(dict(schemaVersion=1, releases=rows), separators=(",", ":")).encode()
    parse(body)
    with NamedTemporaryFile(dir=target) as temp:
        temp.write(body)
        temp.flush()
        check()
        os.link(temp.name, target / "index.json")
