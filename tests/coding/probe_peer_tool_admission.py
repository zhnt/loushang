"""Local Session probe for side-effect-free peer Tool admission."""

from __future__ import annotations

import asyncio

import pytest

from loushang.harness.tools.authoring import direct_tool


def test_peer_tool_admission_preflights_batch_and_extension_registration(tmp_path) -> None:
    from loushang.agent import Agent
    from loushang.coding import SessionManager
    from loushang.coding.package.product_worker_session_composition import (
        _ORDINARY_WORKER,
    )
    from loushang.coding.session import AgentSession
    from loushang.harness.runtime.registration import RegistrationOwner
    from loushang.harness.tools.core import tool
    from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

    @tool()
    async def peer_tool() -> str:
        return "peer"

    registry = WorkspaceToolRegistry()
    session = AgentSession(
        agent=Agent(initial_state={"system_prompt": "Base prompt.", "tools": []}),
        session_manager=asyncio.run(
            SessionManager.new(session_dir=tmp_path, cwd=str(tmp_path), persist=False)
        ),
        tool_registry=registry,
        active_tool_names=[],
    )
    allowed = direct_tool(peer_tool)
    reserved = _ORDINARY_WORKER.make_query_tool("testworker").definition()
    with pytest.raises(ValueError, match="reserved for the Product owner"):
        session.register_runtime_tools(iter((allowed, reserved)), activate=True)
    assert registry.list_definitions() == []
    assert session.get_active_tool_names() == []

    owner = RegistrationOwner(
        owner_kind="extension", owner_id="test", runtime_id="session", generation=0
    )
    with pytest.raises(ValueError, match="reserved for the Product owner"):
        session._register_extension_runtime_tool(reserved)
    for register in (
        session._bind_extension_runtime_tool,
        session._adopt_extension_runtime_tool,
        session._stage_extension_runtime_tool,
    ):
        with pytest.raises(ValueError, match="reserved for the Product owner"):
            register(reserved, owner)
    assert registry.list_definitions() == []

    assert session.register_runtime_tools([allowed], activate=True) == (allowed,)
    assert session.get_active_tool_names() == [allowed.name]
