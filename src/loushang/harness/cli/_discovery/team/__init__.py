"""Request-scoped comparison and download with stable, private staging."""

from __future__ import annotations

import os
import re
import stat
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.harness.cli._discovery import query, registry
from loushang.harness.cli._discovery.team import catalog, transport
from loushang.harness.cli._plugin_diagnostics import InspectWheel
from loushang.harness.host.types import HostActionResult

if TYPE_CHECKING:
    from loushang.harness.cli._discovery.contracts import PinnedChange

_NOTICE = "Publisher identity and freshness unverified."
_UNCERTAIN = "Check /plugins list and operation status before retrying."


def _private(path: Path) -> None:
    path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("Unsafe staging")


def _pin(base: str, body: bytes) -> str:
    return sha256(base.encode() + b"\0" + body).hexdigest()


@contextmanager
def _stage(base: str, filename: str, data: bytes, check: Callable[[], None]) -> Iterator[Path]:
    import fcntl

    root = Path.home() / ".loushang-plugin-stage"
    check()
    _private(root)
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        check()
        directory = root / _pin(base, data)
        _private(directory)
        path = directory / filename
        try:
            output = os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb")
        except FileExistsError:
            if catalog.read_file(path, catalog.WHEEL_LIMIT, private=True) != data:
                raise ValueError("Unsafe leftover")
            output = None
        try:
            if output is not None:
                with output:
                    output.write(data)
            yield path
        finally:
            path.unlink()
            directory.rmdir()
    finally:
        os.close(fd)


def execute(
    args: list[str], workspace: Path, check: Callable[[], None], inspect: InspectWheel,
    change: PinnedChange, read: Callable[[], dict[str, object]],
) -> HostActionResult:
    failure = "Check /plugins help and private repository settings."
    result = None
    try:
        match args:
            case ["publish", target, *files]:
                failure = "Publication incomplete. Check inputs and use a new destination."
                catalog.publish(workspace / registry.operand(target),
                                [workspace / registry.operand(raw) for raw in files], inspect, check)
                return HostActionResult(status_message="Published static snapshot. Deploy the complete directory. " + _NOTICE)
            case ["remotes"]:
                return HostActionResult(status_message="\n".join(sorted(transport.endpoints())) or "No remotes")
            case ["remote", key]:
                selected = None
            case ["remote-apply", ("install" | "update") as action, key, pin, digest]:
                if not all(re.fullmatch("[a-f0-9]{64}", value) for value in (pin, digest)):
                    raise ValueError
                selected = action, pin, digest
            case _:
                raise ValueError
        endpoint = transport.endpoints()[registry.name(key)]
        check()
        body = transport.fetch(endpoint, "index.json", catalog.INDEX_LIMIT)
        failure = "Invalid repository index. Check the configured repository."
        rows = catalog.parse(body)
        current = _pin(endpoint.url, body)
        if selected is None:
            lines = [f"{key} = {endpoint.url} · Repository claims only. " + _NOTICE]
            choices = [(key, name, item) for name, item in rows.items()]
            check()
            guide = f"Select explicitly with /plugins remote-apply install|update {key} {current} SHA256"
            return HostActionResult(status_message=query.render(lines, choices, False, read, guide))
        action, pin, digest = selected
        failure = "Selection or artifact changed. Repeat /plugins remote before retrying."
        if current != pin:
            raise ValueError
        filename, = [name for name, row in rows.items() if row.digest == digest]
        check()
        data = transport.fetch(endpoint, filename, catalog.WHEEL_LIMIT)
        if sha256(data).hexdigest() != digest:
            raise ValueError
        with _stage(endpoint.url, filename, data, check) as source:
            if inspect(source) != rows[filename]:
                raise ValueError
            check()
            failure = _UNCERTAIN
            result = change(workspace, action, source, check, digest)
        if result.status_message:
            return replace(result, status_message=result.status_message + "\n" + _NOTICE)
        return result
    except transport.Denied:
        failure = "Repository access denied. Check authorization."
    except transport.Unavailable:
        failure = "Repository transfer unavailable or incomplete. Retry the query."
    except (OSError, KeyError, ValueError, RecursionError, TypeError):
        if result is not None:
            return replace(result, error_message=(result.error_message or "") + " Check private staging cleanup. " + _UNCERTAIN)
    return HostActionResult(error_message=failure)
