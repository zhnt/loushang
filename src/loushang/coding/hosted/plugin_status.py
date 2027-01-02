"""Bounded observations over the current Coding Session, without management I/O."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from loushang.coding.composition.capability_metadata import (
    CODING_ARCH_EXACT_OWNER_TOOL_NAMES,
    CODING_LSP_EXACT_OWNER_TOOL_NAMES,
)
from loushang.coding.session.plugin_activation import SessionPlugins, details
from loushang.harness.session.plugin_lifecycle.selection import SessionPluginSelection

_LIMIT = 24
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,95}")


class _Skill(Protocol):
    @property
    def name(self) -> str: ...
    @property
    def effective(self) -> bool: ...
    @property
    def model_invocable(self) -> bool: ...


class _SessionFacts(Protocol):
    def list_skill_statuses(self) -> Sequence[_Skill]: ...
    def get_active_tool_names(self) -> Sequence[str]: ...
    def get_tool_definition(self, name: str) -> object | None: ...


class _LspStatus(Protocol):
    @property
    def enabled(self) -> bool: ...


@runtime_checkable
class _LspObservation(Protocol):
    def get_lsp_status(self) -> _LspStatus: ...


def _held_packages(session: object) -> dict[str, object]:
    pins = (
        session.observe_plugin_selection()
        if isinstance(session, SessionPluginSelection)
        else None
    )
    if pins is None:
        return {"coverage": "unknown"}
    rows: list[dict[str, object]] = []
    omitted = False
    for ref in pins.revisions:
        if len(rows) >= _LIMIT or not _TOKEN.fullmatch(ref.plugin_id):
            omitted = True
            continue
        version = ref.plugin_version
        if version is not None and not _TOKEN.fullmatch(version):
            version = None
            omitted = True
        rows.append({"id": ref.plugin_id, "version": version})
    return {
        "coverage": "complete" if pins.complete and not pins.excluded_ids else "partial",
        "count": len(pins.revisions),
        "items": rows,
        "omitted": omitted,
    }


def _skills(session: _SessionFacts) -> dict[str, object]:
    try:
        statuses = session.list_skill_statuses()
    except RuntimeError:
        # No exact catalog capture yet. Do not fall back to bundle discovery.
        return {"coverage": "unknown"}
    rows: list[dict[str, object]] = []
    count = 0
    for skill in statuses:
        if skill.effective:
            count += 1
            if len(rows) < _LIMIT and _TOKEN.fullmatch(skill.name):
                rows.append({"name": skill.name, "modelInvocable": skill.model_invocable})
    return {"effectiveCount": count, "items": rows, "omitted": len(rows) != count}


def plugin_status(session: _SessionFacts) -> dict[str, object]:
    """Expose only Session facts. Neither selection nor access implies permission."""
    active = session.get_active_tool_names()

    def tools(names: tuple[str, ...]) -> dict[str, object]:
        return {
            name: {
                "visible": session.get_tool_definition(name) is not None,
                "active": name in active,
            }
            for name in names
        }

    return {
        "command": "plugins",
        "source": "builtin",
        "status": "ok",
        "message": (
            "Session snapshot. /plugins activate arch | lsp. Check local /plugins for workspace settings. "
            "LSP status and tool visibility do not establish configuration, "
            "running servers or permission to execute."
        ),
        "workspaceInstallation": "unknown",
        "workspaceEnablement": "unknown",
        "heldPlugins": _held_packages(session),
        "skills": _skills(session),
        "sessionPluginDetails": details(),
        "sessionPlugins": session.session_plugin_states() if isinstance(session, SessionPlugins) else {},
        "archTools": tools(CODING_ARCH_EXACT_OWNER_TOOL_NAMES),
        "lspTools": tools(CODING_LSP_EXACT_OWNER_TOOL_NAMES),
        "lspSessionEnabled": (
            session.get_lsp_status().enabled if isinstance(session, _LspObservation) else None
        ),
    }
