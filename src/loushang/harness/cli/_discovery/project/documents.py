"""Bounded versioned project inputs. Neither document contains local authority."""

from __future__ import annotations

import json
import os
import stat
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from loushang.harness.cli._discovery import registry
from loushang.harness.cli._discovery.team import catalog
from loushang.harness.cli._plugin_diagnostics import InspectWheel, WheelCandidate
from loushang.harness.package_product import release_trust
from loushang.harness.package_product.release_trust.files import read_proof
from loushang.harness.package_product.release_trust.statement import publisher_id
from loushang.plugin.artifacts.wheels.resources import authored_resource_wheel_filename

_FILES = ("plugins.toml", "plugins.lock")
_LIMIT = 65536
Pair = tuple[bytes, bytes]


@dataclass(frozen=True, slots=True)
class Target:
    item: WheelCandidate
    source: str
    name: str
    enabled: bool
    publisher: str | None

    @property
    def filename(self) -> str:
        return authored_resource_wheel_filename(self.item.plugin_id, self.item.version)


def _read(fd: int, name: str) -> bytes | None:
    try:
        member = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    except FileNotFoundError:
        return None
    with os.fdopen(member, "rb") as stream:
        before = os.fstat(member)
        if not stat.S_ISREG(before.st_mode) or before.st_size > _LIMIT:
            raise ValueError
        data = stream.read(_LIMIT + 1)
        after = os.stat(name, dir_fd=fd, follow_symlinks=False)
        if (len(data) != before.st_size or not os.path.samestat(before, after)
                or before.st_ctime_ns != after.st_ctime_ns):
            raise ValueError
        return data


def read(workspace: Path) -> Pair | None:
    try:
        fd = os.open(workspace / ".loushang", os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    except FileNotFoundError:
        return None
    try:
        config, lock = (_read(fd, name) for name in _FILES)
        if config is None and lock is None:
            return None
        if config is None or lock is None:
            raise ValueError
        return config, lock
    finally:
        os.close(fd)


def _rows(doc: dict, key: str, fields: set[str]) -> dict[str, dict]:
    if doc.keys() != {"schemaVersion", key} or type(doc["schemaVersion"]) is not int or doc["schemaVersion"] != 1:
        raise ValueError
    rows = doc[key]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 8:
        raise ValueError
    result: dict[str, dict] = {}
    for row in rows:
        if not isinstance(row, dict) or row.keys() != fields or not isinstance(row["id"], str) or row["id"] in result:
            raise ValueError
        result[row["id"]] = row
    return result


def decode(pair: Pair) -> tuple[Target, ...]:
    config = _rows(tomllib.loads(pair[0].decode()), "plugins", {"id", "source", "name", "enabled"})
    lock = _rows(catalog.decode(pair[1]), "releases", {"id", "version", "sha256", "publisher", "resources"})
    if config.keys() != lock.keys():
        raise ValueError
    targets = []
    commands: set[tuple[str, str]] = set()
    for key in sorted(config):
        entry, release = config[key], lock[key]
        source = entry["source"]
        if source not in ("local", "remote") or type(entry["enabled"]) is not bool:
            raise ValueError
        publisher = release.pop("publisher")
        if publisher is not None or source == "remote":
            publisher = publisher_id(publisher)
        release["pluginId"] = release.pop("id")
        item = catalog.candidate(release)
        for kind, _, label in release["resources"]:
            if (kind, label) in commands:
                raise ValueError
            commands.add((kind, label))
        target = Target(item, source, registry.name(entry["name"]), entry["enabled"], publisher)
        if len(target.filename) > catalog.AUTHORED_DATA_WHEEL_FILENAME_LIMIT:
            raise ValueError
        targets.append(target)
    return tuple(targets)


def export(
    workspace: Path, source: str, name: str, files: list[str], inspect: InspectWheel, check: Callable[[], None],
) -> None:
    import fcntl

    registry.name(name)
    if not 1 <= len(files) <= 8:
        raise ValueError
    config = ["schemaVersion = 1"]
    releases = []
    policy = release_trust.observe()
    paths = [workspace / registry.operand(raw) for raw in files]
    if len(set(paths)) != len(paths):
        raise ValueError
    for path in paths:
        check()
        item = inspect(path)
        if item is None or authored_resource_wheel_filename(item.plugin_id, item.version) != path.name:
            raise ValueError
        proof = read_proof(path)
        policy.require(item.plugin_id, item.version, item.digest, proof, required=source == "remote")
        config.extend(("", "[[plugins]]", f'id = "{item.plugin_id}"', f'source = "{source}"',
                       f'name = "{name}"', "enabled = true"))
        releases.append(dict(id=item.plugin_id, version=item.version, sha256=item.digest,
                             publisher=policy.publishers[item.plugin_id] if proof else None,
                             resources=item.resources or ((item.kind, item.contribution_id, item.label),)))
    pair = ("\n".join(config) + "\n").encode(), (json.dumps(dict(schemaVersion=1, releases=releases), indent=2) + "\n").encode()
    if max(map(len, pair)) > _LIMIT:
        raise ValueError
    decode(pair)
    check()
    root = workspace / ".loushang"
    root.mkdir(mode=0o700, exist_ok=True)
    fd = os.open(root, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if read(workspace) is not None:
            raise FileExistsError
        for filename, data in zip(_FILES, pair, strict=True):
            check()
            with os.fdopen(os.open(filename, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=fd), "wb") as out:
                out.write(data)
                out.flush()
                os.fsync(out.fileno())
        os.fsync(fd)
    finally:
        os.close(fd)
