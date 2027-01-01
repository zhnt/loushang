"""Session-only tool groups backed by Coding's admitted capability owners."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Protocol, runtime_checkable

from loushang.coding.composition.capability_metadata import (
    CODING_ARCH_EXACT_OWNER_TOOL_NAMES,
    CODING_LSP_EXACT_OWNER_TOOL_NAMES,
)

if TYPE_CHECKING:
    from .agent_session import AgentSession

_GROUPS = {"arch": CODING_ARCH_EXACT_OWNER_TOOL_NAMES, "lsp": CODING_LSP_EXACT_OWNER_TOOL_NAMES}


@runtime_checkable
class SessionPlugins(Protocol):
    def session_plugin_states(self) -> dict[str, str]: ...
    async def activate_session_plugin(self, key: str, check: Callable[[], None]) -> str: ...


def activation_target(args: str) -> str | None:
    return next((key for key in _GROUPS if args == f"activate {key}"), None)


def details() -> dict[str, str]:
    return {
        "arch": "Import graph · inspect_import_graph. Requires coding-architecture.",
        "lsp": "Code navigation · document_outline, inspect_symbol. Servers start on use.",
    }


def states(session: AgentSession) -> dict[str, str]:
    plan = session._session_startup_plan()
    owners = session._read_profile_capabilities()
    active = set(session.get_active_tool_names())
    allowed = session._composition.tool_controller.is_tool_allowed
    result = {}
    for key, names in _GROUPS.items():
        plugin_id = f"coding.{key}.default"
        owner = owners.tool_owner_for(plugin_id) if owners else None
        deferred = key == "lsp" and session._deferred_tool_slot is not None
        if plan and not any(req.plugin_id == plugin_id for req in plan.plugin_requests):
            result[key] = "excluded"
        elif not session.execution_available or session._plugin_startup_notice:
            result[key] = "unavailable"
        elif not deferred and (owner is None or not set(names) <= set(owner.admission.admitted_identities)):
            result[key] = "unavailable"
        elif not all(map(allowed, names)):
            result[key] = "unavailable"
        else:
            result[key] = "active" if active.issuperset(names) else "available"
    return result


async def activate(session: AgentSession, key: str, check: Callable[[], None]) -> str:
    admission = session.runtime.execution_admission
    reservation = admission.reserve("plugins.activate")

    def validate() -> str:
        admission.require_current()
        admission.check_execution(reservation)
        check()
        state = states(session).get(key)
        if state not in ("available", "active"):
            raise ValueError("Plugin unavailable")
        return state

    try:
        reservation.commit()
        with reservation.executing():
            state = validate()
            if state == "active":
                session._require_current_runtime_selection()
                return "already active"
            await session._activate_session_tools(list(_GROUPS[key]), validate)
            if validate() != "active":
                raise RuntimeError("Plugin tools unavailable after publication")
            return "activated"
    finally:
        reservation.begin_settling()
        reservation.release()
