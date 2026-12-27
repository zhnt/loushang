"""Explicit terminal distribution requests."""

from __future__ import annotations

import os
import re
import shlex
from collections.abc import Callable
from pathlib import Path

from loushang.harness.cli._discovery import registry
from loushang.harness.cli._discovery.contracts import BindProject, PinnedChange
from loushang.harness.cli._discovery.query import browse
from loushang.harness.cli._plugin_diagnostics import InspectWheel
from loushang.harness.host.types import HostActionResult

_TEAM = {"verify", "publish", "remote", "remotes", "remote-apply"}
ACTIONS = _TEAM | {"project", "browse", "browse-source", "sources", "source-add", "source-remove", "check-updates", "apply"}
HELP = (
    "/plugins browse DIR | browse-source NAME | check-updates\n"
    "/plugins sources | source-add NAME DIR | source-remove NAME\n"
    "/plugins apply install|update PATH.whl SHA256\n"
    "/plugins verify WHEEL | publish NEW_DIR WHEEL... | remotes | remote NAME\n"
    "/plugins remote-apply install|update NAME PIN SHA256"
)


def execute(
    text: str, workspace: Path, check: Callable[[], None],
    inspect: InspectWheel | None, change: PinnedChange | None, read: Callable[[], dict[str, object]],
    bind_project: BindProject | None = None,
) -> HostActionResult:
    if os.name != "posix" or inspect is None or change is None:
        return HostActionResult(error_message="Local distribution unavailable.")
    try:
        if not text.isprintable() or "\\" in text:
            raise ValueError("Unsafe command")
        args = shlex.split(text)[1:]
        if args and args[0] == "project" and bind_project:
            from loushang.harness.cli._discovery import project

            return project.execute(args[1:], workspace, check, inspect, bind_project)
        if args and args[0] in _TEAM:
            from loushang.harness.cli._discovery import team

            return team.execute(args, workspace, check, inspect, change, read)
        match args:
            case ["browse", path]:
                sources = {"directory": registry.operand(str(workspace / registry.operand(path)))}
            case ["sources"]:
                listing = registry.read(workspace)
                return HostActionResult(status_message="\n".join(f"{k} = {v}" for k, v in listing.items()) or "No sources")
            case ["source-add", key, path]:
                registry.edit(workspace, key, workspace / registry.operand(path), check)
                return HostActionResult(status_message=f"Added source {key}")
            case ["source-remove", key]:
                registry.edit(workspace, key, None, check)
                return HostActionResult(status_message=f"Removed source {key}")
            case ["browse-source", key]:
                sources = {registry.name(key): registry.read(workspace)[key]}
            case ["check-updates"]:
                sources = registry.read(workspace)
            case ["apply", ("install" | "update") as action, raw, digest]:
                source = registry.operand(raw)
                if not raw.endswith(".whl") or not re.fullmatch("[0-9a-f]{64}", digest):
                    raise ValueError("Invalid choice")
                return change(workspace, action, workspace / source, check, digest)
            case _:
                return HostActionResult(error_message=HELP)
    except (OSError, KeyError, ValueError, RecursionError):
        return HostActionResult(error_message="Check arguments, directory and /plugins sources before retrying.\n" + HELP)
    return HostActionResult(status_message=browse(sources, inspect, read))
