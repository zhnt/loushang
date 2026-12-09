"""Coordinate the Full Linux package's Web listener with its AppHost commands."""

from __future__ import annotations

import asyncio
import json
import sqlite3
import sys
from collections.abc import Awaitable, Callable
from contextlib import closing
from pathlib import Path

from loushang.foundation.platform_paths import resolve_platform_home

HostControl = Callable[[str, str | None], Awaitable[dict[str, object]]]


def executable() -> Path | None:
    if sys.platform != "linux":
        return None
    # Installed runtime and both frontends are siblings in the Full payload.
    path = Path(sys.executable).parent.parent.parent / "bin/loushang-web"
    return path if path.is_file() else None


async def _web(binary: Path, action: str) -> dict[str, object]:
    try:
        child = await asyncio.create_subprocess_exec(
            str(binary), f"--managed-{action}", stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            output, _ = await asyncio.wait_for(child.communicate(), 14)
        finally:
            if child.returncode is None:
                child.kill()
                await child.wait()
        if child.returncode == 0:
            result = json.loads(output)
            if isinstance(result, dict):
                return result
    except (OSError, TimeoutError, ValueError):
        pass
    return {"state": "unknown", "errorCode": f"web_{action}_failed"}


async def control(host: HostControl, binary: Path, operation: str, expected: str | None,
                  *, instance_changed: type[RuntimeError]) -> dict[str, object]:
    if operation == "status":
        return {**await host(operation, expected), "web": await _web(binary, "status")}

    state = resolve_platform_home() / "state"
    state.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    state.mkdir(mode=0o700, exist_ok=True)
    with closing(sqlite3.connect(state / "frontend-service.sqlite3", timeout=1)) as lease:
        try:
            lease.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                raise
            raise instance_changed("service_busy") from error
        return await _transition(host, binary, operation, expected, instance_changed)


async def _transition(host: HostControl, binary: Path, operation: str, expected: str | None,
                      error: type[RuntimeError]) -> dict[str, object]:
    web: dict[str, object] = {}
    if operation in {"stop", "restart"}:
        current = await host("status", None)
        instance = current.get("instanceId")
        if (expected is not None and expected != instance) or (
            operation == "restart" and not isinstance(instance, str)
        ):
            raise error("instance_changed")
        if isinstance(instance, str):
            expected = instance
        web = await _web(binary, "stop")
    reply = await host(operation, expected)
    if operation in {"start", "restart"} and reply.get("state") == "running":
        web = await _web(binary, "start") if "errorCode" not in web else web
    return {**reply, "web": web}
