"""Workspace-local directory references. Only an explicit edit writes state."""

from __future__ import annotations

import json
import os
import re
import stat
import tempfile
from collections.abc import Callable
from pathlib import Path

from loushang.foundation.json import _unique_json_object_hook

_FILE = "plugin-sources.json"
_LIMIT = 32768


def name(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch("[a-z][a-z0-9_-]{0,31}", value):
        raise ValueError("Invalid source name")
    return value


def operand(raw: str) -> Path:
    if (not isinstance(raw, str) or not raw or len(raw) > 2048 or not raw.isprintable()
            or raw.startswith(("-", "~", "//")) or ":" in raw or "\\" in raw or ".." in Path(raw).parts):
        raise ValueError("Invalid local path")
    return Path(raw)


def directory(path: Path) -> os.stat_result:
    observed = path.lstat()
    if not stat.S_ISDIR(observed.st_mode):
        raise ValueError("Expected directory")
    return observed


def read(workspace: Path) -> dict[str, Path]:
    root = workspace / ".loushang"
    path = root / _FILE
    try:
        directory(root)
        info = path.lstat()
    except FileNotFoundError:
        return {}
    if not stat.S_ISREG(info.st_mode) or info.st_size > _LIMIT:
        raise ValueError("Invalid registry")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Invalid file")
        data = stream.read(_LIMIT + 1)
    if len(data) > _LIMIT:
        raise ValueError("Oversize")
    doc = json.loads(data.decode(), object_pairs_hook=_unique_json_object_hook(lambda: "Duplicate"))
    if (not isinstance(doc, dict) or set(doc) != {"schemaVersion", "sources"}
            or type(doc["schemaVersion"]) is not int or doc["schemaVersion"] != 1
            or not isinstance(doc["sources"], dict) or len(doc["sources"]) > 8):
        raise ValueError("Unsupported registry")
    result = {name(key): operand(value) for key, value in doc["sources"].items()}
    if any(not path.is_absolute() for path in result.values()):
        raise ValueError("Relative source")
    return result


def edit(workspace: Path, key: str, path: Path | None, check: Callable[[], None]) -> None:
    import fcntl

    name(key)
    if path is not None:
        directory(operand(str(path)))
    root = workspace / ".loushang"
    check()
    if path is not None:
        root.mkdir(mode=0o700, exist_ok=True)
    directory(root)
    fd = os.open(root, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        sources = read(workspace)
        if path is None:
            del sources[key]
        elif key in sources or len(sources) >= 8:
            raise ValueError("Duplicate or full")
        else:
            sources[key] = path
        data = json.dumps({"schemaVersion": 1, "sources": {k: str(v) for k, v in sources.items()}}).encode()
        if len(data) > _LIMIT:
            raise ValueError("Oversize")
        with tempfile.NamedTemporaryFile(dir=root, delete=False) as stream:
            temp = Path(stream.name)
            try:
                stream.write(data)
                stream.close()
                check()
                temp.replace(root / _FILE)
            finally:
                temp.unlink(missing_ok=True)
    finally:
        os.close(fd)
