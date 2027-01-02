"""Opt-in checks of the Session contracts used by Coding and HarnessTUI."""

from __future__ import annotations

import asyncio
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from loushang.coding.composition.base_owners import (
    CodingBaseCommandOwner,
    CodingBaseOwnerError,
    CodingBaseToolOwner,
)
from loushang.coding.composition.bootstrap import create_agent_session, create_services
from loushang.coding.control import ControlConfig, SettingsManager
from loushang.coding.session.manager import SessionManager
from loushang.harness.session.resume_view import project_committed_resume_history
from loushang.harness.transcript._resume_continuation import (
    _ResumeContinuationTranscript,
)
from tests.coding.test_bootstrap import _model


def test_standard_families_keep_distinct_receipts_and_retry_disposal(tmp_path):
    async def scenario():
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(tmp_path), persist=False
        )
        session = create_agent_session(
            session_manager=manager,
            model=_model(),
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "disabled", "coding.arch": "disabled"})
                )
            ),
        )
        try:
            await session.prepare_model_call_runtime()
            by_kind = {
                item.binding.contribution_kind: item
                for item in session._capability_owner_generations
            }
            tool = by_kind["tool_pack"]
            command = by_kind["command_pack"]
            assert tool.value.family is CodingBaseToolOwner.spec.generation_family
            assert command.value.family is CodingBaseCommandOwner.spec.generation_family
            for current, other, kind in ((tool, command, "tool"), (command, tool, "command")):
                binding = current.binding
                original = binding.retirement_receipt(current.value)
                with pytest.raises(TypeError, match="foreign generation"):
                    await binding.dispose(other.value)
                with pytest.raises(TypeError, match="foreign generation"):
                    binding.retirement_receipt(other.value)

                await _retry_disposal(current, kind)
                assert binding.retirement_receipt(current.value) == original
        finally:
            await session.dispose()

    asyncio.run(scenario())


async def _retry_disposal(current, kind):
    binding = current.binding
    # Exercise the real binding with a separate, fallible scope. The
    # Session still owns both live generations until normal disposal.
    events = []

    async def dispose():
        events.append("dispose")
        return SimpleNamespace(has_failures=events.count("dispose") == 1)

    stage = replace(
        current.value,
        scope=SimpleNamespace(dispose=dispose),
        invalidate=lambda: events.append("invalidate"),
    )
    with pytest.raises(CodingBaseOwnerError) as caught:
        await binding.dispose(stage)
    assert caught.value.code == f"coding_base_{kind}_generation_disposal_failed"
    await binding.dispose(stage)
    assert events == ["invalidate", "dispose", "invalidate", "dispose"]


@pytest.mark.parametrize("change", ["none", "proof", "path", "session", "leaf", "ancestry", "query"])
def test_committed_view_checks_proof_and_branch_before_query(change):
    events = []

    @contextmanager
    def scope():
        events.append("enter")
        try:
            yield
        finally:
            events.append("exit")

    class Writer:
        _lifecycle_session = SimpleNamespace(sync_operation_scope=scope)
        _resume_recovery_error = RuntimeError
        _project_committed_resume_history_view = (
            _ResumeContinuationTranscript._project_committed_resume_history_view
        )
        session_file = Path("original")

        def _require_committed_resume_input(self, attempt, record):
            events.append("proof")
            assert (attempt, record) == ("attempt", "record")
            if change == "proof":
                raise ValueError("missing proof")
            return SimpleNamespace(session_id="s", original_leaf_id="l", ancestry_digest="a"), None

        def get_active_entries(self):
            events.append("entries")
            return ["original"]

    def changed():
        events.append("query")
        return change == "query"

    def project(entries):
        events.append("project")
        return tuple(entries)

    def read():
        return project_committed_resume_history(
            SimpleNamespace(
                session=SimpleNamespace(_resume_transcript=Writer()),
                attempt_id="attempt",
                input_record_id="record",
            ),
            target=Path("other" if change == "path" else "original"),
            history=SimpleNamespace(
                header_preview=SimpleNamespace(
                    header=SimpleNamespace(conversation_id="x" if change == "session" else "s")
                ),
                selected_leaf_id="x" if change == "leaf" else "l",
                selected_ancestry_digest="x" if change == "ancestry" else "a",
            ),
            input_changed=changed,
            project=project,
        )

    if change == "none":
        assert read() == ("original",)
    elif change == "proof":
        with pytest.raises(ValueError, match="missing proof"):
            read()
    else:
        with pytest.raises(RuntimeError, match="input.history_view_changed"):
            read()
    expected = ["enter", "proof"]
    if change in ("none", "query"):
        expected.append("query")
    if change == "none":
        expected.extend(("entries", "project"))
    assert events == [*expected, "exit"]
