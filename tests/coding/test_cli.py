from __future__ import annotations

import asyncio
import inspect
import json
import os
import subprocess
import sys
import zipfile
from datetime import UTC, datetime
from io import StringIO
from pathlib import Path
from types import SimpleNamespace

import pytest

from loushang.ai.model import Capabilities, Model
from loushang.harness.runtime import SessionOperationResult


def test_plain_prompt_runners_preserve_harness_work_keyword_contract() -> None:
    from loushang.coding.cli import application
    from loushang.harnesswork.integrations.session import SessionWorkPromptCommands

    for name in ("run_prompt_command", "run_prompt_plan_command"):
        bound = getattr(application, name)
        implementation = getattr(SessionWorkPromptCommands, name)
        assert bound.__func__ is implementation
        assert tuple(inspect.signature(bound).parameters.values()) == tuple(
            list(inspect.signature(implementation).parameters.values())[1:]
        )


def _model() -> Model:
    return Model(
        id="faux-model",
        name="Faux",
        provider="faux",
        endpoint="anthropic-messages",
        capabilities=Capabilities(
            reasoning=True,
            input=("text",),
            context_window=128000,
            max_tokens=4096,
        ),
    )


def _command_descriptor(item: dict[str, object]) -> SimpleNamespace:
    source_info = item.get("source_info")
    if isinstance(source_info, dict):
        path = source_info.get("path", "")
    else:
        path = item.get("path", "")
    return SimpleNamespace(
        name=item.get("name"),
        description=item.get("description"),
        source=item.get("source"),
        argument_hint=item.get("argument_hint"),
        source_info=SimpleNamespace(path=path),
    )


def _skill_status(
    *,
    name: str,
    path: Path,
    description: str,
    canonical_name: str | None = None,
    source_kind: str = "project_local",
    source_scope: str = "project",
    source: str = "filesystem",
    source_root: Path | None = None,
    declared_enabled: bool = True,
    declared_model_invocable: bool = True,
    effective: bool = True,
    primary: bool = True,
    status: str = "effective",
    status_reason: str = "source_precedence",
    diagnostics: tuple[object, ...] = (),
) -> SimpleNamespace:
    canonical = canonical_name or f"{name}/SKILL.md"
    return SimpleNamespace(
        name=name,
        id=canonical,
        canonical_name=canonical,
        description=description,
        source_path=path,
        source_kind=source_kind,
        source_scope=source_scope,
        source=source,
        source_root=source_root,
        declared_enabled=declared_enabled,
        declared_model_invocable=declared_model_invocable,
        effective=effective,
        primary=primary,
        model_invocable=effective and declared_model_invocable,
        status=status,
        status_reason=status_reason,
        diagnostics=diagnostics,
    )


class FakeSession:
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.session_name = session_id
        self.session_file = Path(f"/tmp/{session_id}.jsonl")
        self.set_model_calls = []
        self.set_thinking_calls = []
        self.set_session_name_calls: list[str | None] = []
        self.set_export_calls: list[str | None] = []
        self.set_jsonl_export_calls: list[str | None] = []
        self.get_available_models_calls = 0
        self.list_commands_calls = 0
        self.list_skill_statuses_calls = 0
        self.commands_payload = []
        self.skill_statuses_payload: tuple[object, ...] = ()
        self.diagnostics_payload = []
        self.execute_command_calls: list[tuple[str, str]] = []
        self.execute_command_result: object | None = None
        self.materialize_package_calls: list[str] = []
        self.install_package_calls: list[tuple[str, str]] = []
        self.update_package_calls: list[str] = []
        self.update_packages_calls = 0
        self.check_package_updates_calls = 0
        self.remove_package_calls: list[str] = []
        self.uninstall_package_calls: list[tuple[str, str]] = []
        self.packages_payload: list[dict[str, object]] = []
        self.resource_bundle = SimpleNamespace(skills=[])

    async def set_model(self, selection) -> None:
        self.set_model_calls.append(selection)

    def set_thinking_level(self, level) -> None:
        self.set_thinking_calls.append(level)

    def set_session_name(self, name: str | None) -> None:
        self.set_session_name_calls.append(name)
        self.session_name = name

    def export_to_html(self, output_path: str | None = None) -> str:
        self.set_export_calls.append(output_path)
        return (
            output_path
            if output_path is not None
            else str(self.session_file.with_suffix(".html"))
        )

    def export_to_jsonl(self, output_path: str | None = None) -> str:
        self.set_jsonl_export_calls.append(output_path)
        return (
            output_path
            if output_path is not None
            else str(self.session_file.with_name(f"{self.session_id}-export.jsonl"))
        )

    def get_available_models(self):
        self.get_available_models_calls += 1
        return []

    def list_commands(self):
        self.list_commands_calls += 1
        return self.commands_payload

    def list_skill_statuses(self) -> tuple[object, ...]:
        self.list_skill_statuses_calls += 1
        return self.skill_statuses_payload

    def get_last_diagnostics(self, limit: int = 50):
        return self.diagnostics_payload[-limit:]

    async def execute_command_async(self, invocation_name: str, args: str):
        self.execute_command_calls.append((invocation_name, args))
        return self.execute_command_result

    def set_commands(self, payload: list[dict[str, object]]) -> None:
        self.commands_payload = [_command_descriptor(item) for item in payload]

    def set_diagnostics(self, payload: list[object]) -> None:
        self.diagnostics_payload = list(payload)

    def set_execute_command_result(self, result: object | None) -> None:
        self.execute_command_result = result

    async def materialize_package(self, source: str) -> dict[str, object]:
        self.materialize_package_calls.append(source)
        return {
            "source": source,
            "name": "review-pack",
            "lifecycle": "installed",
            "targetPath": "/tmp/packages/review-pack",
        }

    def get_packages(self, *, catalog_path: str | None = None):
        del catalog_path
        return list(self.packages_payload)

    async def install_package(
        self, source: str, *, scope: str = "project"
    ) -> dict[str, object]:
        self.install_package_calls.append((source, scope))
        return {
            "source": source,
            "name": "review-pack",
            "lifecycle": "installed",
            "targetPath": "/tmp/packages/review-pack",
        }

    async def update_package(self, source: str) -> dict[str, object]:
        self.update_package_calls.append(source)
        return {
            "source": source,
            "name": "review-pack",
            "lifecycle": "installed",
            "targetPath": "/tmp/packages/review-pack",
        }

    async def update_packages(self) -> list[dict[str, object]]:
        self.update_packages_calls += 1
        return [
            {
                "source": "all",
                "name": "all",
                "lifecycle": "installed",
                "targetPath": "/tmp/packages",
            }
        ]

    async def check_package_updates(self) -> list[dict[str, object]]:
        self.check_package_updates_calls += 1
        return [
            {
                "source": "all",
                "name": "review-pack",
                "currentCommit": "a",
                "availableCommit": "b",
                "pinned": False,
            }
        ]

    def remove_package(self, source: str) -> dict[str, object]:
        self.remove_package_calls.append(source)
        return {
            "source": source,
            "name": "review-pack",
            "lifecycle": "remote_registered",
            "targetPath": "/tmp/packages/review-pack",
        }

    def uninstall_package(
        self, source: str, *, scope: str = "project"
    ) -> dict[str, object]:
        self.uninstall_package_calls.append((source, scope))
        return {
            "source": source,
            "name": "review-pack",
            "lifecycle": "remote_registered",
            "targetPath": "/tmp/packages/review-pack",
        }


class FakeRuntime:
    def __init__(
        self, session: FakeSession, records: list[object] | None = None
    ) -> None:
        self._current_session = session
        self.new_session_calls: list[str] = []
        self.restore_session_calls: list[str] = []
        self.fork_session_calls: list[str] = []
        self.list_sessions_calls: int = 0
        self.list_all_session_summaries_calls: int = 0
        self.find_session_summaries_calls: list[object] = []
        self.find_all_session_summaries_calls: list[object] = []
        self.refresh_session_index_calls = 0
        self.refresh_all_session_indexes_calls = 0
        self.list_indexed_session_summaries_calls = 0
        self.list_all_indexed_session_summaries_calls = 0
        self.find_indexed_session_summaries_calls: list[object] = []
        self.find_all_indexed_session_summaries_calls: list[object] = []
        self.session_records = list(records or [])

    def get_current_session(self) -> FakeSession:
        return self._current_session

    async def new_session(self, *, cwd: str) -> FakeSession:
        self.new_session_calls.append(cwd)
        return self._current_session

    async def restore_session(self, session_id: str) -> FakeSession:
        self.restore_session_calls.append(session_id)
        return self._current_session

    async def fork_session(self, entry_id: str) -> FakeSession:
        self.fork_session_calls.append(entry_id)
        return self._current_session

    async def new_session_operation(
        self,
        *,
        cwd: str | None = None,
        parent_session: str | None = None,
    ) -> SessionOperationResult[FakeSession, None]:
        del parent_session
        if cwd is None:
            raise ValueError("Fake runtime requires cwd")
        previous = self._current_session
        session = await self.new_session(cwd=cwd)
        return SessionOperationResult(
            previous=previous,
            current=session,
            payload=None,
            cancelled=False,
        )

    async def restore_session_operation(
        self,
        session_id: str,
    ) -> SessionOperationResult[FakeSession, None]:
        previous = self._current_session
        session = await self.restore_session(session_id)
        return SessionOperationResult(
            previous=previous,
            current=session,
            payload=None,
            cancelled=False,
        )

    async def fork_session_operation(
        self,
        entry_id: str | None,
        *,
        position: str = "at",
    ) -> SessionOperationResult[FakeSession, None]:
        del position
        if entry_id is None:
            raise ValueError("Fake runtime requires an explicit fork entry")
        previous = self._current_session
        session = await self.fork_session(entry_id)
        return SessionOperationResult(
            previous=previous,
            current=session,
            payload=None,
            cancelled=False,
        )

    def list_sessions(self) -> list[object]:
        self.list_sessions_calls += 1
        return self.session_records

    def list_all_session_summaries(self) -> list[object]:
        self.list_all_session_summaries_calls += 1
        return self.session_records

    def find_session_summaries(self, query) -> list[object]:
        self.find_session_summaries_calls.append(query)
        return self.session_records

    def find_all_session_summaries(self, query) -> list[object]:
        self.find_all_session_summaries_calls.append(query)
        return self.session_records

    def refresh_session_index(self) -> list[object]:
        self.refresh_session_index_calls += 1
        return self.session_records

    def refresh_all_session_indexes(self) -> list[object]:
        self.refresh_all_session_indexes_calls += 1
        return self.session_records

    def list_indexed_session_summaries(self) -> list[object]:
        self.list_indexed_session_summaries_calls += 1
        return self.session_records

    def list_all_indexed_session_summaries(self) -> list[object]:
        self.list_all_indexed_session_summaries_calls += 1
        return self.session_records

    def find_indexed_session_summaries(self, query) -> list[object]:
        self.find_indexed_session_summaries_calls.append(query)
        return self.session_records

    def find_all_indexed_session_summaries(self, query) -> list[object]:
        self.find_all_indexed_session_summaries_calls.append(query)
        return self.session_records


class FakeRunner:
    def __init__(self, *, exit_code: int = 0) -> None:
        self.calls: list[dict[str, object]] = []
        self.exit_code = exit_code

    async def __call__(self, **kwargs):
        self.calls.append(kwargs)
        return self.exit_code


class TtyStringIO(StringIO):
    def isatty(self) -> bool:
        return True


_WORK_LOG_INSPECT_COLUMNS = [
    "sequence",
    "kind",
    "run_id",
    "session_id",
    "delivery_hint",
    "method_id",
    "plan_id",
    "step_id",
    "step_index",
    "step_title",
]


def _append_work_log_marker(event_log: object) -> Path:
    from loushang.work import EventLogEntry

    path = getattr(event_log, "_path")
    event_log.append(
        EventLogEntry(
            entry_id="entry-1",
            entry_type="event",
            operation_id="op-1",
            event_id="event-1",
            run_id="run-1",
            session_id="session-1",
            sequence=1,
            payload={"kind": "WorkRunStarted"},
            created_at=datetime(2026, 6, 1, 10, 30, tzinfo=UTC),
        )
    )
    return path


def _append_work_log_inspect_entry(
    event_log: object,
    *,
    sequence: int,
    kind: str,
    run_id: str = "run-1",
    session_id: str = "session-1",
    entry_type: str = "event",
    delivery_hint: str | None = None,
    method_id: str | None = None,
    plan_id: str | None = None,
    step_id: str | None = None,
    step_index: int | None = None,
    step_title: str | None = None,
    deviation: dict[str, object] | None = None,
    planned_constraint: dict[str, object] | None = None,
    audit_policy: dict[str, object] | None = None,
    plan_facts: dict[str, object] | None = None,
    step_facts: dict[str, object] | None = None,
    extra_payload: dict[str, object] | None = None,
) -> None:
    from loushang.work import EventLogEntry

    payload: dict[str, object] = {"kind": kind}
    if delivery_hint is not None:
        payload["delivery_hint"] = delivery_hint
    nested_payload: dict[str, object] = {}
    if method_id is not None:
        nested_payload["method_id"] = method_id
    if plan_id is not None:
        nested_payload["plan_id"] = plan_id
    if step_id is not None:
        nested_payload["step_id"] = step_id
    if step_index is not None:
        nested_payload["step_index"] = step_index
    if step_title is not None:
        nested_payload["step_title"] = step_title
    if deviation is not None:
        nested_payload["deviation"] = deviation
    if planned_constraint is not None:
        nested_payload["planned_constraint"] = planned_constraint
    if audit_policy is not None:
        nested_payload["audit_policy"] = audit_policy
    if plan_facts is not None:
        nested_payload["plan_facts"] = plan_facts
    if step_facts is not None:
        nested_payload["step_facts"] = step_facts
    if extra_payload is not None:
        nested_payload.update(extra_payload)
    if nested_payload:
        payload["payload"] = nested_payload
    event_log.append(
        EventLogEntry(
            entry_id=f"entry-{sequence}",
            entry_type=entry_type,
            operation_id=f"operation-{run_id}",
            event_id=f"event-{sequence}" if entry_type == "event" else None,
            run_id=run_id,
            session_id=session_id,
            sequence=sequence,
            payload=payload,
            created_at=datetime(2026, 6, 1, 10, 30, sequence, tzinfo=UTC),
        )
    )


def _append_work_log_plan_step_entries(
    event_log: object,
    *,
    start_sequence: int,
    run_id: str,
    step_id: str,
    step_index: int,
    step_title: str,
    first: bool = False,
    last: bool = False,
    planned_constraint: dict[str, object] | None = None,
    audit_policy: dict[str, object] | None = None,
    plan_facts: dict[str, object] | None = None,
    step_facts: dict[str, object] | None = None,
) -> int:
    sequence = start_sequence
    _append_work_log_inspect_entry(
        event_log,
        sequence=sequence,
        kind="SubmitCodingTurn",
        run_id=run_id,
        entry_type="operation",
        method_id="method:task:review",
        plan_id="plan:method:task:review",
        step_id=step_id,
        step_index=step_index,
        step_title=step_title,
        planned_constraint=planned_constraint,
        audit_policy=audit_policy,
        plan_facts=plan_facts,
        step_facts=step_facts,
    )
    sequence += 1
    if first:
        _append_work_log_inspect_entry(
            event_log,
            sequence=sequence,
            kind="WorkPlanStarted",
            run_id=run_id,
            method_id="method:task:review",
            plan_id="plan:method:task:review",
            step_id=step_id,
            step_index=step_index,
            step_title=step_title,
            planned_constraint=planned_constraint,
            audit_policy=audit_policy,
            plan_facts=plan_facts,
            step_facts=step_facts,
        )
        sequence += 1
    _append_work_log_inspect_entry(
        event_log,
        sequence=sequence,
        kind="WorkStepStarted",
        run_id=run_id,
        method_id="method:task:review",
        plan_id="plan:method:task:review",
        step_id=step_id,
        step_index=step_index,
        step_title=step_title,
        planned_constraint=planned_constraint,
        audit_policy=audit_policy,
        plan_facts=plan_facts,
        step_facts=step_facts,
    )
    sequence += 1
    _append_work_log_inspect_entry(
        event_log,
        sequence=sequence,
        kind="WorkStepCompleted",
        run_id=run_id,
        method_id="method:task:review",
        plan_id="plan:method:task:review",
        step_id=step_id,
        step_index=step_index,
        step_title=step_title,
    )
    sequence += 1
    if last:
        _append_work_log_inspect_entry(
            event_log,
            sequence=sequence,
            kind="WorkPlanCompleted",
            run_id=run_id,
            method_id="method:task:review",
            plan_id="plan:method:task:review",
            step_id=step_id,
            step_index=step_index,
            step_title=step_title,
            planned_constraint=planned_constraint,
            audit_policy=audit_policy,
            plan_facts=plan_facts,
            step_facts=step_facts,
        )
        sequence += 1
    return sequence


def _fake_services(
    session_dir: str | None = None,
    package_roots: tuple[str, ...] = (),
    plugin_sources: tuple[str, ...] = (),
    disabled_plugins: tuple[str, ...] = (),
    method_settings: object | None = None,
):
    from loushang.ai.model import Endpoint, Model, Provider
    from loushang.ai.model.registry import ModelRegistry

    settings = SimpleNamespace(
        session_dir=session_dir,
        package_roots=package_roots,
        plugin_sources=plugin_sources,
        disabled_plugins=disabled_plugins,
        method=method_settings,
    )
    settings_manager = SimpleNamespace(get_settings=lambda: settings)
    endpoint = Endpoint(
        id="test-endpoint",
        provider="faux",
        api="test",
        models={
            model_id: Model(
                id=model_id,
                provider="faux",
                endpoint="test-endpoint",
            )
            for model_id in ("beta", "missing")
        },
    )
    model_registry = SimpleNamespace(
        ai_registry=ModelRegistry.from_providers(
            {
                "faux": Provider(
                    id="faux",
                    endpoints={endpoint.id: endpoint},
                )
            }
        )
    )
    return SimpleNamespace(
        settings_manager=settings_manager,
        diagnostics_service=object(),
        model_registry=model_registry,
    )


def _write_review_method(project_root: Path) -> None:
    method_dir = project_root / "methods" / "task" / "review"
    method_dir.mkdir(parents=True)
    (method_dir / "SKILL.md").write_text(
        "---\n"
        "name: review\n"
        "description: Review changes.\n"
        "type: task\n"
        "meta_role: VALIDATOR\n"
        "---\n\n"
        "Use concise review guidance.",
        encoding="utf-8",
    )


def _write_debug_method(project_root: Path) -> None:
    method_dir = project_root / "methods" / "task" / "debug"
    method_dir.mkdir(parents=True)
    (method_dir / "SKILL.md").write_text(
        "---\n"
        "name: debug\n"
        "description: Debug failures.\n"
        "type: task\n"
        "meta_role: VALIDATOR\n"
        "---\n\n"
        "Use focused debugging guidance.",
        encoding="utf-8",
    )


def _write_fixed_review_method(project_root: Path) -> None:
    method_dir = project_root / "methods" / "task" / "review"
    method_dir.mkdir(parents=True)
    (method_dir / "SKILL.md").write_text(
        "---\n"
        "name: review\n"
        "description: Review changes.\n"
        "type: task\n"
        "meta_role: VALIDATOR\n"
        "plan_mode: fixed\n"
        "steps:\n"
        "  - inspect\n"
        "  - verify\n"
        "step_titles:\n"
        "  inspect: Inspect current changes\n"
        "  verify: Run focused checks\n"
        "step_guidance:\n"
        "  inspect: Read changed files and summarize intent.\n"
        "  verify: Run focused tests or explain why they cannot run.\n"
        "step_constraints:\n"
        "  inspect:\n"
        "    level: reasoned\n"
        "    can_merge: true\n"
        "    requires_reason: true\n"
        "  verify:\n"
        "    level: evidence\n"
        "    can_skip: true\n"
        "    requires_evidence: true\n"
        "step_audit:\n"
        "  inspect:\n"
        "    record: [status, reason]\n"
        "  verify:\n"
        "    record: [status, reason, evidence]\n"
        "---\n\n"
        "Use concise review guidance.",
        encoding="utf-8",
    )


def test_parse_args_supports_modes_sessions_and_overrides() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(
        [
            "--mode",
            "json",
            "--session",
            "session-1",
            "--list-sessions",
            "--list-sessions-format",
            "json",
            "--session-index",
            "--refresh-session-index",
            "--fork",
            "entry-42",
            "--session-dir",
            "/tmp/sessions",
            "--provider",
            "faux",
            "--model",
            "alpha",
            "--tool",
            "bash",
            "--tool",
            "read",
            "--render-tool-events",
            "hello",
            "world",
        ]
    )

    assert args.mode == "json"
    assert args.session == "session-1"
    assert args.list_sessions is True
    assert args.list_sessions_format == "json"
    assert args.session_index is True
    assert args.refresh_session_index is True
    assert args.session_has_diagnostics is None
    assert args.fork == "entry-42"
    assert args.session_dir == "/tmp/sessions"
    assert args.provider == "faux"
    assert args.model == "alpha"
    assert args.tools == ("bash", "read")
    assert args.render_tool_events is True
    assert args.messages == ("hello", "world")


def test_parse_args_accepts_channel_mode() -> None:
    from loushang.coding.cli.args import parse_args

    assert parse_args(["--mode", "channel"]).mode == "channel"


def test_parse_args_accepts_tui_flag() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(["--tui"])

    assert args.tui is True


def test_parse_args_accepts_no_tui_flag() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(["--no-tui"])

    assert args.no_tui is True


def test_parse_args_accepts_work_log_flag() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(["--work-log", ".loushang/work/events.jsonl", "hello"])

    assert args.work_log == ".loushang/work/events.jsonl"
    assert args.messages == ("hello",)


def test_parse_args_accepts_work_log_inspect_flags() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(
        [
            "--work-log-inspect",
            ".loushang/work/events.jsonl",
            "--work-log-run",
            "run-1",
            "--work-log-inspect-format",
            "plans",
        ]
    )

    assert args.work_log_inspect == ".loushang/work/events.jsonl"
    assert args.work_log_run == "run-1"
    assert args.work_log_inspect_format == "plans"


def test_parse_args_accepts_method_visibility_flags_and_subcommands() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(["--list-methods", "--list-methods-format", "json"])

    assert args.list_methods is True
    assert args.list_methods_format == "json"

    show_args = parse_args(
        ["method", "show", "method:task:review", "--show-method-format", "json"]
    )

    assert show_args.show_method == "method:task:review"
    assert show_args.show_method_format == "json"

    plan_show_args = parse_args(
        ["method", "plan", "show", "review", "--format", "json"]
    )

    assert plan_show_args.show_method_plan == "review"
    assert plan_show_args.show_method_plan_format == "json"

    list_args = parse_args(["method", "list"])

    assert list_args.list_methods is True

    cwd_first_args = parse_args(["--cwd", "/tmp/project", "method", "list"])

    assert cwd_first_args.cwd == "/tmp/project"
    assert cwd_first_args.list_methods is True

    message_args = parse_args(["fix", "method", "list"])

    assert message_args.list_methods is False
    assert message_args.messages == ("fix", "method", "list")


def test_parse_args_accepts_observability_flags() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(
        [
            "--debug=tui,agent",
            "--debug-file",
            "/tmp/debug.log",
            "--trace=provider",
            "--trace-file",
            "/tmp/trace.jsonl",
        ]
    )

    assert args.debug == "tui,agent"
    assert args.debug_file == "/tmp/debug.log"
    assert args.trace == "provider"
    assert args.trace_file == "/tmp/trace.jsonl"


def test_parse_args_keeps_prompt_after_bare_observability_flags() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(["--debug", "--trace", "hello"])

    assert args.debug == ""
    assert args.trace == "all"
    assert args.messages == ("hello",)


def test_parse_args_splits_at_file_args_from_plain_messages() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(["@README.md", "summarize", "@images/screenshot.png"])

    assert args.file_args == ("README.md", "images/screenshot.png")
    assert args.messages == ("summarize",)


def test_parse_args_supports_explicit_message_prompts() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(["hello", "--message", "next", "--message", "final"])

    assert args.messages == ("hello",)
    assert args.message_prompts == ("next", "final")


def test_parse_args_supports_tooling_and_continuation_flags() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(
        [
            "--continue",
            "--list-models",
            "anthropic",
            "--list-models-format",
            "json",
            "--tools",
            "read,write, ls",
            "--tool",
            "grep",
            "--thinking",
            "high",
            "--no-tools",
            "--no-builtin-tools",
            "--no-context-files",
            "hello",
        ]
    )

    assert args.continue_ is True
    assert args.resume is False
    assert args.list_models == "anthropic"
    assert args.list_models_format == "json"
    assert args.tools == ("grep", "read", "write", "ls")
    assert args.thinking == "high"
    assert args.no_tools is True
    assert args.no_builtin_tools is True
    assert args.no_context_files is True
    assert args.messages == ("hello",)


def test_cli_help_explains_runtime_provenance_flags() -> None:
    from loushang.coding.cli.args import help_text

    output = help_text()

    assert (
        "show package version; combine with --verbose for runtime provenance" in output
    )
    assert "show executable, import, Git, and bundled component provenance" in output
    assert "with --version, show runtime provenance" in output
    assert "--resource-authority-mode" not in output
    for removed in (
        "--extension",
        "--no-extensions",
        "--skill",
        "--no-skills",
        "--prompt-template",
        "--no-prompt-templates",
        "--theme",
        "--no-themes",
    ):
        assert removed not in output


def test_parse_args_supports_resume_session_reference() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(["--resume", "abcd1234"])

    assert args.resume == "abcd1234"
    assert args.messages == ()


def test_parse_args_supports_pi_style_aliases_without_legacy_resource_fields() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(
        [
            "--help",
            "-v",
            "--models",
            "claude-3.5,gpt-4o",
            "--verbose",
            "--offline",
            "--system-prompt",
            "sys",
            "--append-system-prompt",
            "A",
            "--append-system-prompt",
            "B",
            "--export",
            "/tmp/out.html",
            "--export-format",
            "jsonl",
            "--export-result-format",
            "json",
            "--tool",
            "bash",
            "--tools",
            "read",
            "-p",
            "hi",
            "--no-context-files",
            "-nc",
            "-t",
            "write",
            "--no-tools",
            "hello",
        ]
    )

    assert args.help is True
    assert args.version is True
    assert args.models == ("claude-3.5", "gpt-4o")
    assert args.extensions == ()
    assert args.no_extensions is False
    assert args.skills == ()
    assert args.no_skills is False
    assert args.prompt_templates == ()
    assert args.no_prompt_templates is False
    assert args.themes == ()
    assert args.no_themes is False
    assert args.verbose is True
    assert args.offline is True
    assert args.system_prompt == "sys"
    assert args.append_system_prompt == ("A", "B")
    assert args.export == "/tmp/out.html"
    assert args.export_format == "jsonl"
    assert args.export_result_format == "json"
    assert args.tools == ("bash", "read", "write")
    assert args.prompt == "hi"
    assert args.no_context_files is True
    assert args.messages == ("hello",)


def test_parse_args_rejects_removed_api_key_flag() -> None:
    from loushang.coding.cli.args import parse_args

    with pytest.raises(SystemExit):
        parse_args(["--api-key", "top-secret"])


def test_parse_args_supports_prompt_alias_and_print_mode() -> None:
    from loushang.coding.cli.args import parse_args

    short = parse_args(["-p", "hello"])
    long = parse_args(["--prompt", "hello"])
    method = parse_args(["--method", "review", "-p", "hello"])
    no_method = parse_args(["--no-method", "-p", "hello"])
    print_mode = parse_args(["--mode", "print", "hello"])
    workflow = parse_args(["-ps", "scenarios/coding/bmi.workflow.yaml"])

    assert short.prompt == "hello"
    assert short.messages == ()
    assert long.prompt == "hello"
    assert long.messages == ()
    assert method.method == "review"
    assert method.no_method is False
    assert method.prompt == "hello"
    assert no_method.no_method is True
    assert no_method.prompt == "hello"
    assert print_mode.mode == "print"
    assert print_mode.messages == ("hello",)
    assert workflow.prompt_steps == "scenarios/coding/bmi.workflow.yaml"


def test_parse_args_rewrites_diag_export_subcommand() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(
        [
            "diag",
            "export",
            "--output",
            "/tmp/loushang-diag.zip",
            "--session-dir",
            "/tmp/sessions",
        ]
    )

    assert args.diag_export is True
    assert args.diag_output == "/tmp/loushang-diag.zip"
    assert args.session_dir == "/tmp/sessions"
    assert args.messages == ()


def test_default_runtime_builder_maps_tools_to_allowed_and_active_tools(
    tmp_path,
    monkeypatch,
) -> None:
    from loushang.coding.cli.__main__ import default_runtime_builder
    from loushang.coding.composition.bootstrap import create_services
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "user-home"))
    registry = ToolRegistry()
    runtime = default_runtime_builder(
        args=SimpleNamespace(no_tools=False, tools=("read", "grep"), no_session=True),
        cwd=tmp_path,
        session_dir=tmp_path / "sessions",
        services=create_services(),
        tool_registry=registry,
    )

    session = asyncio.run(runtime.create_session(cwd=str(tmp_path)))

    assert session.get_active_tool_names() == ["read", "grep"]
    assert {definition.name for definition in session.get_all_tools()} == {
        "read",
        "grep",
    }
    assert session.multiagent_runtime is not None
    assert session.multiagent_runtime.control.agent_type("explorer") is not None
    assert session.multiagent_runtime.control.agent_type("reviewer") is not None
    assert runtime.discovery_session_dirs == ()
    assert not {
        "spawn_agent",
        "send_message",
        "wait_agent",
        "list_agents",
        "interrupt_agent",
        "close_agent",
    }.intersection(session.get_active_tool_names())


def test_default_runtime_builder_uses_current_product_factory(tmp_path, monkeypatch) -> None:
    from loushang.coding.cli import application
    from loushang.coding.composition.bootstrap import create_services
    from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

    original = application.create_agent_session_runtime_with_product_policy
    received = []

    def build_runtime(**options):
        received.append(options["persist"])
        return original(**options)

    monkeypatch.setattr(application, "create_agent_session_runtime_with_product_policy", build_runtime)
    runtime = application.default_runtime_builder(
        args=SimpleNamespace(no_tools=False, tools=(), no_session=True),
        cwd=tmp_path,
        session_dir=tmp_path / "sessions",
        services=create_services(),
        tool_registry=WorkspaceToolRegistry(),
    )
    try:
        assert received == [False]
    finally:
        asyncio.run(runtime.dispose_session_runtime())


@pytest.mark.usefixtures("legacy_coding_route")
def test_default_runtime_builder_projects_internal_delegate_resource_profile(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.agent import ModelCallPreparation, synthetic_model_transport
    from loushang.ai.event_stream.stream import AssistantMessageEventStream
    from loushang.ai.types import AssistantMessage, TextPart, Usage
    from loushang.coding.cli.__main__ import default_runtime_builder
    from loushang.coding.cli.args import parse_args
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "user-home"))
    project_skill = tmp_path / "skills" / "project-marker" / "SKILL.md"
    project_skill.parent.mkdir(parents=True)
    project_skill.write_text(
        "---\nname: project-marker\ndescription: PROJECT_RESOURCE_MARKER\n---\n",
        encoding="utf-8",
    )
    user_root = tmp_path / "user-resources"
    user_skill = user_root / "skills" / "user-marker" / "SKILL.md"
    user_skill.parent.mkdir(parents=True)
    user_skill.write_text(
        "---\nname: user-marker\ndescription: USER_RESOURCE_MARKER\n---\n",
        encoding="utf-8",
    )
    services = create_services(
        settings_manager=SettingsManager(
            ControlConfig(capabilities={"coding.lsp": "always"})
        )
    )
    services.resource_loader.set_user_resource_roots(
        (user_root,),
        explicit_roots=(user_root,),
    )
    args = parse_args(
        [
            "--agent-invocation-profile",
            "read-only-v1",
            "--no-session",
            "--no-context-files",
            "--system-prompt",
            "DELEGATE_ROLE_MARKER",
            "--tools",
            "read,grep",
        ]
    )
    runtime = default_runtime_builder(
        args=args,
        cwd=tmp_path,
        session_dir=tmp_path / "sessions",
        services=services,
        tool_registry=WorkspaceToolRegistry(),
    )

    assert services.resource_loader._no_extensions is False
    assert services.resource_loader._no_skills is False
    assert services.resource_loader._no_prompt_templates is False
    assert services.resource_loader._no_themes is False
    assert services.resource_loader._no_context_files is True

    captured_model_inputs: list[ModelCallPreparation] = []

    @synthetic_model_transport
    async def stream_fn(model, context, options=None):  # type: ignore[no-untyped-def]
        del context, options
        message = AssistantMessage(
            endpoint=model.endpoint_id,
            role="assistant",
            content=[TextPart(type="text", text="review complete")],
            api=model.api or model.endpoint_id,
            provider=model.provider_id,
            model=model.id,
            response_id=None,
            usage=Usage(
                input=0,
                output=0,
                cache_read=0,
                cache_write=0,
                total_tokens=0,
                cost={},
            ),
            stop_reason="stop",
            error_message=None,
            timestamp=0.0,
        )
        stream = AssistantMessageEventStream()
        stream.push({"type": "done", "reason": "stop", "message": message})
        return stream

    async def scenario() -> None:
        session = await runtime.create_session(cwd=str(tmp_path))
        try:
            await session.prepare_model_call_runtime()
            prepare_model_call = session.agent.prepare_model_call
            assert prepare_model_call is not None

            def capture_model_input(preparation):  # type: ignore[no-untyped-def]
                captured_model_inputs.append(preparation)
                return prepare_model_call(preparation)

            session.agent.prepare_model_call = capture_model_input
            session.agent.stream_fn = stream_fn
            await session.prompt("review the workspace")

            assert session.get_active_tool_names() == ["read", "grep"]
            assert {item.name for item in session.get_all_tools()} == {
                "read",
                "grep",
            }
            assert session.resource_bundle is not None
            assert session.resource_bundle.extensions == []
            assert session.resource_bundle.prompts == []
            assert session.resource_bundle.skills == []
            assert session.resource_bundle.themes == []
            assembly = session._coding_base_plugin_assembly
            assert assembly is not None
            assert {
                item.contribution_id
                for item in assembly.plan_seed.plan.selected_contributions
            } == {assembly.tool_contribution_id}

            [model_input] = captured_model_inputs
            assert [item.name for item in model_input.context.tools] == [
                "read",
                "grep",
            ]
            system_prompt = model_input.context.system_prompt or ""
            assert "DELEGATE_ROLE_MARKER" in system_prompt
            assert "PROJECT_RESOURCE_MARKER" not in system_prompt
            assert "USER_RESOURCE_MARKER" not in system_prompt
            assert "selected standard Coding tool pack" not in system_prompt

            await session.refresh_resources()
            assert session.get_active_tool_names() == ["read", "grep"]
            assert session.resource_bundle is not None
            assert session.resource_bundle.extensions == []
            assert session.resource_bundle.prompts == []
            assert session.resource_bundle.skills == []
            assert session.resource_bundle.themes == []
        finally:
            await runtime.dispose_session_runtime()

    asyncio.run(scenario())


def test_default_runtime_builder_declares_global_cwd_and_home_session_sources(
    standalone_workspace,
    monkeypatch,
) -> None:
    from loushang.ai.types import UserMessage
    from loushang.coding.cli.__main__ import default_runtime_builder
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.continuity import ContinuityQuery
    from loushang.harness.session._coding_continuity_lifetime import (
        bind_coding_continuity,
        shutdown_coding_continuity,
    )
    from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry
    from loushang.harness.transcript import SessionQuery

    home = standalone_workspace / "user-home"
    project = standalone_workspace / "project"
    global_project = standalone_workspace / "global-project"
    project.mkdir()
    global_project.mkdir()
    monkeypatch.setenv("LOUSHANG_HOME", str(home))
    runtime = default_runtime_builder(
        args=SimpleNamespace(no_tools=True, tools=(), no_session=False),
        cwd=project,
        session_dir=home / "data" / "sessions",
        services=create_services(),
        tool_registry=WorkspaceToolRegistry(),
    )

    assert runtime.authority_session_source.source_id == "sessions.global"
    assert runtime.authority_session_source.origin == "global"
    assert [source.source_id for source in runtime.discovery_session_sources] == [
        "sessions.cwd_compatibility",
        "sessions.home_compatibility",
    ]
    assert [source.origin for source in runtime.discovery_session_sources] == [
        "cwd",
        "home",
    ]

    source_roots = {
        source.origin: source.root for source in runtime.discovery_session_sources
    }

    async def seed_and_restore() -> None:
        async def seed(root: Path, session_id: str, cwd: str) -> Path:
            manager = await SessionManager.new(
                session_dir=root,
                cwd=cwd,
                persist=True,
                session_id=session_id,
            )
            await manager.append_message(
                UserMessage(role="user", content=session_id, timestamp=1.0)
            )
            path = manager.get_session_file()
            assert path is not None
            await manager.dispose_runtime_profile()
            return path

        global_session = await runtime.create_session(cwd=str(global_project))
        await global_session.session_manager.append_message(
            UserMessage(role="user", content="global-session", timestamp=1.0)
        )
        global_session_id = global_session.session_manager.get_header().conversation_id
        cwd_file = await seed(
            source_roots["cwd"],
            "cwd-session",
            str(project),
        )
        await seed(source_roots["home"], "home-session", "/workspace/home")

        summaries = runtime.list_discovered_session_summaries()
        assert {
            summary.session_id: summary.discovery.origin
            for summary in summaries
            if summary.discovery is not None
        } == {
            global_session_id: "global",
            "cwd-session": "cwd",
            "home-session": "home",
        }
        assert [
            summary.session_id
            for summary in runtime.find_discovered_session_summaries(
                SessionQuery(cwd=str(project))
            )
        ] == ["cwd-session"]

        composition = bind_coding_continuity(runtime, all_sessions=True)
        page = await composition.hub.query(
            ContinuityQuery(
                page_size=10,
                required_actions=("activate",),
            )
        )
        assert {item.target.opaque_id for item in page.items} == {
            "cwd-session",
            "home-session",
        }

        legacy_bytes = cwd_file.read_bytes()
        authority_files = tuple(sorted(runtime.session_dir.glob("*.jsonl")))
        with pytest.raises(
            ValueError, match="no proven composition choice; create a new Session"
        ):
            await runtime.prepare_restore_session_operation("cwd-session")
        assert cwd_file.read_bytes() == legacy_bytes
        assert tuple(sorted(runtime.session_dir.glob("*.jsonl"))) == authority_files
        assert runtime.get_current_session() is global_session
        await shutdown_coding_continuity(runtime)
        await runtime.dispose_session_runtime()

    asyncio.run(seed_and_restore())


@pytest.mark.parametrize("disable_mode", ("all", "builtin"))
@pytest.mark.usefixtures("legacy_coding_route")
def test_default_runtime_builder_projects_catalog_disabled_tools_into_final_model_input(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
    disable_mode: str,
) -> None:
    from loushang.agent import ModelCallPreparation, synthetic_model_transport
    from loushang.ai.event_stream.stream import AssistantMessageEventStream
    from loushang.ai.types import AssistantMessage, TextPart, Usage
    from loushang.coding.cli.__main__ import default_runtime_builder
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.prompt import (
        CODING_KERNEL_SYSTEM_PROMPT,
        CODING_STANDARD_SYSTEM_PROMPT_FRAGMENT,
    )
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    registry = ToolRegistry()
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "missing-home"))
    services = create_services(
        settings_manager=SettingsManager(
            ControlConfig(
                capabilities={
                    "coding.arch": "disabled",
                    "coding.lsp": "disabled",
                }
            )
        )
    )
    captured_model_inputs: list[ModelCallPreparation] = []

    @synthetic_model_transport
    async def stream_fn(model, context, options=None):  # type: ignore[no-untyped-def]
        del context, options
        message = AssistantMessage(
            endpoint=model.endpoint_id,
            role="assistant",
            content=[TextPart(type="text", text="kernel-only")],
            api=model.api or model.endpoint_id,
            provider=model.provider_id,
            model=model.id,
            response_id=None,
            usage=Usage(
                input=0,
                output=0,
                cache_read=0,
                cache_write=0,
                total_tokens=0,
                cost={},
            ),
            stop_reason="stop",
            error_message=None,
            timestamp=0.0,
        )
        stream = AssistantMessageEventStream()
        stream.push({"type": "done", "reason": "stop", "message": message})
        return stream

    async def scenario() -> None:
        runtime = default_runtime_builder(
            args=SimpleNamespace(
                no_tools=disable_mode == "all",
                no_builtin_tools=disable_mode == "builtin",
                tools=(),
                no_session=True,
            ),
            cwd=tmp_path,
            session_dir=tmp_path / "sessions",
            services=services,
            tool_registry=registry,
        )
        session = await runtime.create_session(cwd=str(tmp_path))
        try:
            await session.prepare_model_call_runtime()
            prepare_model_call = session.agent.prepare_model_call
            assert prepare_model_call is not None

            def capture_model_input(preparation):  # type: ignore[no-untyped-def]
                captured_model_inputs.append(preparation)
                return prepare_model_call(preparation)

            session.agent.prepare_model_call = capture_model_input
            session.agent.stream_fn = stream_fn
            await session.prompt("verify kernel-only input")

            base_assembly = session._coding_base_plugin_assembly
            assert base_assembly is not None
            assert base_assembly.tool_contribution_id is None
            assert base_assembly.tool_names == ()
            assert session._coding_lsp_plugin_assembly is None
            inputs = session._capability_composition_inputs
            assert inputs is not None
            assert {
                (admission.contribution_kind, admission.contribution_id)
                for admission in inputs.product_composition.catalog_admissions
            } == {("command_pack", "coding.standard")}
            assert {
                (admission.contribution_kind, admission.contribution_id)
                for admission in inputs.product_composition.resource_admissions
            } == {("resource_item", "skill-standard")}
            assert len(session._capability_owner_generations) == 1
            assert (
                session._capability_owner_generations[0].admission.contribution_kind
                == "command_pack"
            )
            tool_inventory = session._composition.tool_controller.tool_registry.registration_inventory
            assert "tools.workspace" not in {
                owner.owner_id for owner, _identity, _state in tool_inventory
            }
            assert {
                "bash",
                "edit",
                "find",
                "grep",
                "ls",
                "read",
                "shell",
                "write",
            }.isdisjoint(
                identity.public_key for _owner, identity, _state in tool_inventory
            )
            command_registry = session._command_generation_registry
            assert command_registry is not None
            assert len(command_registry.registration_inventory) == 1
            assert session.resource_bundle is not None
            assert session.resource_bundle.prompts == []
            assert [skill.name for skill in session.resource_bundle.skills] == [
                "standard"
            ]
            assert session.get_active_tool_names() == []
            assert session.get_all_tools() == []
            assert "session" in {command.name for command in session.list_commands()}
            assert session.get_lsp_status().enabled is False
            assert session.multiagent_runtime is not None

            [model_input] = captured_model_inputs
            assert model_input.context.tools == []
            assert model_input.context.system_prompt is not None
            assert model_input.context.system_prompt.startswith(
                CODING_KERNEL_SYSTEM_PROMPT.rstrip()
            )
            if disable_mode == "all":
                assert "Available tools:\n(none)" in model_input.context.system_prompt
            else:
                assert "Available tools:" not in model_input.context.system_prompt
            assert (
                CODING_STANDARD_SYSTEM_PROMPT_FRAGMENT.rstrip()
                not in model_input.context.system_prompt
            )
        finally:
            await runtime.dispose_session_runtime()

    asyncio.run(scenario())


def test_default_runtime_builder_registers_delegate_only_when_explicitly_selected(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import default_runtime_builder
    from loushang.coding.composition.bootstrap import create_services
    from loushang.harness.tools.agent_delegate import AGENT_DELEGATE_TOOL_NAME
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    registry = ToolRegistry()
    runtime = default_runtime_builder(
        args=SimpleNamespace(
            no_tools=False,
            tools=(AGENT_DELEGATE_TOOL_NAME, "read"),
            no_builtin_tools=False,
            no_session=True,
        ),
        cwd=tmp_path,
        session_dir=tmp_path / "sessions",
        services=create_services(),
        tool_registry=registry,
    )

    session = asyncio.run(runtime.create_session(cwd=str(tmp_path)))

    assert session.get_active_tool_names() == [AGENT_DELEGATE_TOOL_NAME, "read"]
    assert {definition.name for definition in session.get_all_tools()} == {
        AGENT_DELEGATE_TOOL_NAME,
        "read",
    }


def test_default_runtime_builder_does_not_restore_delegate_when_builtins_disabled(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import default_runtime_builder
    from loushang.coding.composition.bootstrap import create_services
    from loushang.harness.tools.agent_delegate import AGENT_DELEGATE_TOOL_NAME
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    runtime = default_runtime_builder(
        args=SimpleNamespace(
            no_tools=False,
            tools=(),
            no_builtin_tools=True,
            no_session=True,
        ),
        cwd=tmp_path,
        session_dir=tmp_path / "sessions",
        services=create_services(),
        tool_registry=ToolRegistry(),
    )

    session = asyncio.run(runtime.create_session(cwd=str(tmp_path)))

    assert AGENT_DELEGATE_TOOL_NAME not in {
        definition.name for definition in session.get_all_tools()
    }


def test_default_runtime_builder_applies_prompt_options(tmp_path) -> None:
    from loushang.coding.cli.__main__ import default_runtime_builder
    from loushang.coding.composition.bootstrap import create_services
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    project_root = tmp_path / "project"
    project_root.mkdir()
    (project_root / "AGENTS.md").write_text("Project guidance", encoding="utf-8")
    system_file = tmp_path / "system.txt"
    system_file.write_text("System from file", encoding="utf-8")
    append_file = tmp_path / "append.txt"
    append_file.write_text("Append from file", encoding="utf-8")
    registry = ToolRegistry()
    runtime = default_runtime_builder(
        args=SimpleNamespace(
            no_tools=False,
            tools=(),
            no_session=True,
            no_context_files=True,
            system_prompt=str(system_file),
            append_system_prompt=(str(append_file), "Inline append"),
        ),
        cwd=project_root,
        session_dir=tmp_path / "sessions",
        services=create_services(),
        tool_registry=registry,
    )

    session = asyncio.run(runtime.create_session(cwd=str(project_root)))

    assert session.agent.system_prompt.startswith(
        "System from file\n\nAppend from file\n\nInline append"
    )
    assert "Project guidance" not in session.agent.system_prompt


def test_default_runtime_builder_rebuilds_project_bound_services_for_session_cwd(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import (
        build_default_services,
        default_runtime_builder,
    )
    from loushang.harness.tools.agent_delegate import AGENT_DELEGATE_TOOL_NAME
    from loushang.harness.tools.multiagent import MULTIAGENT_TOOL_NAMES
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    project_a = tmp_path / "project-a"
    project_b = tmp_path / "project-b"
    project_a.mkdir()
    project_b.mkdir()
    (project_b / "AGENTS.md").write_text("Project B guidance", encoding="utf-8")
    registry = ToolRegistry()
    services = build_default_services(project_a)

    runtime = default_runtime_builder(
        args=SimpleNamespace(no_tools=False, tools=(), no_session=True),
        cwd=project_a,
        session_dir=tmp_path / "sessions",
        services=services,
        tool_registry=registry,
    )

    async def scenario() -> None:
        try:
            first = await runtime.create_session(cwd=str(project_a))
            second = await runtime.create_session(cwd=str(project_b))

            assert first.settings_manager is not second.settings_manager
            assert first.resource_loader is not second.resource_loader
            assert second.cwd_bound_services_audit.ok is True
            assert "Project B guidance" in second.agent.system_prompt
            assert "## Multi-agent collaboration" in second.agent.system_prompt
            assert AGENT_DELEGATE_TOOL_NAME not in second.get_active_tool_names()
            assert set(MULTIAGENT_TOOL_NAMES).issubset(second.get_active_tool_names())
            assert not set(MULTIAGENT_TOOL_NAMES).intersection(
                definition.name for definition in registry.list_definitions()
            )
            assert AGENT_DELEGATE_TOOL_NAME not in {
                definition.name for definition in registry.list_definitions()
            }
            first_tools = {
                definition.name: definition for definition in first.get_all_tools()
            }
            second_tools = {
                definition.name: definition for definition in second.get_all_tools()
            }
            assert first_tools["spawn_agent"] is not second_tools["spawn_agent"]
        finally:
            await runtime.dispose_session_runtime()

    asyncio.run(scenario())


def test_cwd_bound_services_factory_uses_sdk_services_creation(
    tmp_path, monkeypatch
) -> None:
    import loushang.coding.cli.application as cli_main
    from loushang.coding.composition.bootstrap import create_services
    from loushang.harness.cli import cwd_bound_services_factory

    project_a = tmp_path / "project-a"
    project_b = tmp_path / "project-b"
    project_a.mkdir()
    project_b.mkdir()
    base_services = cli_main.build_default_services(project_a)
    created_services = create_services()
    calls: list[dict[str, object]] = []
    resource_loader_options = {
        "no_context_files": True,
        "additional_skill_paths": [str(tmp_path / "skills")],
    }

    def fake_create_agent_session_services(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(services=created_services)

    factory = cwd_bound_services_factory(
        base_services,
        resource_loader_options,
        create_services=fake_create_agent_session_services,
        create_services_options={"marker": "catalog-only"},
    )

    assert factory is not None
    assert factory(str(project_b)) is created_services
    assert calls == [
        {
            "cwd": str(project_b),
            "resource_loader_options": resource_loader_options,
            "marker": "catalog-only",
        }
    ]


def test_run_cli_sets_offline_environment_before_building_runtime(
    tmp_path, monkeypatch
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    monkeypatch.delenv("LOUSHANG_OFFLINE", raising=False)
    captured_args = []
    runtime = FakeRuntime(FakeSession("unused"))

    def runtime_builder(**kwargs):
        captured_args.append(kwargs["args"])
        assert os.environ["LOUSHANG_OFFLINE"] == "1"
        return runtime

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--offline",
                "--list-sessions",
            ],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0

    try:
        asyncio.run(scenario())
    finally:
        os.environ.pop("LOUSHANG_OFFLINE", None)

    assert captured_args
    assert captured_args[0].offline is True


@pytest.mark.usefixtures("legacy_coding_route")
def test_delegate_agent_command_reaches_real_cli_dispatch_without_legacy_flags(
    standalone_workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.ai.model import ModelSelection
    from loushang.coding.adapters.agent_invocation import (
        CodingCliAgentInvocationAdapter,
    )
    from loushang.coding.cli.__main__ import default_runtime_builder, run_cli
    from loushang.coding.composition.bootstrap import (
        create_agent_session_services,
        create_services,
    )
    from loushang.coding.control import SettingsManager
    from loushang.harness.tools.agent_delegate import AgentInvocationRequest

    workspace = standalone_workspace / "workspace"
    workspace.mkdir()
    (workspace / "AGENTS.md").write_text("Local review guidance.\n", encoding="utf-8")
    project_settings = workspace / ".loushang" / "settings.json"
    project_settings.parent.mkdir()
    project_settings.write_text(
        '{"capabilities": {"coding.lsp": "always"}}',
        encoding="utf-8",
    )
    extension_import_marker = standalone_workspace / "extension-imported"
    # Coding's current production profile intentionally retains its legacy
    # workspace Resource root until the later layout migration.
    extension_dir = workspace / "extensions"
    extension_dir.mkdir()
    (extension_dir / "side_effect.py").write_text(
        "\n".join(
            (
                "from pathlib import Path",
                f"Path({str(extension_import_marker)!r}).write_text('imported')",
                "def register(api):",
                "    api.register_flag('must-not-load', type='boolean', default=False)",
            )
        ),
        encoding="utf-8",
    )
    executable = standalone_workspace / "loushang"
    executable.write_text("#!/bin/sh\n", encoding="utf-8")
    executable.chmod(0o755)
    selection = ModelSelection("faux", "anthropic-messages", "faux-model")
    catalog_path = project_settings.parent / "models" / "faux.json"
    catalog_path.parent.mkdir()
    catalog_path.write_text(
        json.dumps({"providers": {"faux": {"endpoints": {
            "anthropic-messages": {
                "api": "anthropic-messages",
                "baseUrl": "https://models.example.invalid",
                "models": {"faux-model": {
                    "displayName": "Faux", "capabilities": {"input": ["text"], "stream": True},
                }},
            },
        }}}}),
        encoding="utf-8",
    )
    prepared = CodingCliAgentInvocationAdapter(
        workspace_root=workspace,
        parent_allowed_tools=("read", "grep"),
        executable=executable,
    ).prepare(
        AgentInvocationRequest(
            agent_type="reviewer",
            task="review the parser",
        ),
        default_cwd=str(workspace),
        model=selection,
    )
    monkeypatch.setenv("LOUSHANG_HOME", str(standalone_workspace / "user-home"))
    captured_args = []
    captured_sessions = []

    def runtime_builder(**kwargs):
        captured_args.append(kwargs["args"])
        return default_runtime_builder(**kwargs)

    async def print_runner(**kwargs):
        session = kwargs["session"]
        captured_sessions.append(session)
        await session.prepare_model_call_runtime()
        assert session.get_model_selection() == selection
        assert session.get_active_tool_names() == ["read", "grep"]
        assert {item.name for item in session.get_all_tools()} == {"read", "grep"}
        assert session.resource_bundle is not None
        assert session.resource_bundle.extensions == []
        assert session.resource_bundle.prompts == []
        assert session.resource_bundle.skills == []
        assert session.resource_bundle.themes == []
        assert session.extension_runner.get_flags() == []
        assert session._coding_lsp_plugin_assembly is None
        await session.refresh_resources()
        assert session.get_active_tool_names() == ["read", "grep"]
        assert {item.name for item in session.get_all_tools()} == {"read", "grep"}
        assert session.resource_bundle.extensions == []
        assert session.resource_bundle.prompts == []
        assert session.resource_bundle.skills == []
        assert session.resource_bundle.themes == []
        assert session._coding_lsp_plugin_assembly is None
        assert not extension_import_marker.exists()
        return 0

    async def scenario() -> None:
        stderr = StringIO()
        exit_code = await run_cli(
            list(prepared.exec_request.command[1:]),
            stdin=StringIO(prepared.exec_request.stdin or ""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=workspace,
            services=create_services(
                settings_manager=SettingsManager(
                    global_settings_path=standalone_workspace / "global" / "settings.json",
                    project_settings_path=project_settings,
                )
            ),
            runtime_builder=runtime_builder,
            print_runner=print_runner,
        )

        assert exit_code == 0, stderr.getvalue()
        assert stderr.getvalue() == ""

    asyncio.run(scenario())
    assert not extension_import_marker.exists()

    assert len(captured_args) == 1
    assert captured_args[0].agent_invocation_profile == "read-only-v1"
    assert captured_args[0].tools == ("read", "grep")
    assert len(captured_sessions) == 1

    standard_services = create_agent_session_services(
        cwd=workspace,
        global_settings_path=standalone_workspace / "global" / "settings.json",
        project_settings_path=project_settings,
    )
    assert [flag.name for flag in standard_services.extension_runner.get_flags()] == [
        "must-not-load"
    ]
    assert extension_import_marker.read_text(encoding="utf-8") == "imported"


def test_run_cli_shares_interactive_approval_resolver_with_tools_and_runtime(
    tmp_path,
    monkeypatch,
) -> None:
    from loushang.coding.cli import application as cli_main
    from loushang.harness.approval import InteractiveApprovalResolver
    from loushang.harness.tools.workspace.registry import (
        WorkspaceToolRegistry as ToolRegistry,
    )

    captured: dict[str, object] = {}
    runtime = FakeRuntime(FakeSession("unused"))

    def build_registry(**kwargs):
        captured["tool_resolver"] = kwargs["approval_resolver"]
        captured["tool_runtime_settings"] = kwargs["runtime_settings"]
        captured["settings_manager"] = kwargs["settings_manager"]
        return ToolRegistry()

    def runtime_builder(**kwargs):
        captured["runtime_resolver"] = kwargs["approval_resolver"]
        return runtime

    monkeypatch.setattr(cli_main, "build_builtin_tool_registry", build_registry)
    services = _fake_services()

    exit_code = asyncio.run(
        cli_main.run_cli(
            ["--list-sessions"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=services,
            runtime_builder=runtime_builder,
        )
    )

    assert exit_code == 0
    assert isinstance(captured["tool_resolver"], InteractiveApprovalResolver)
    assert captured["runtime_resolver"] is captured["tool_resolver"]
    assert captured["tool_runtime_settings"] is not None
    assert captured["settings_manager"] is services.settings_manager


def test_run_cli_keeps_legacy_fixed_runtime_builder_signature(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    captured: dict[str, object] = {}
    runtime = FakeRuntime(FakeSession("unused"))

    def runtime_builder(*, args, cwd, session_dir, services, tool_registry):
        captured.update(
            args=args,
            cwd=cwd,
            session_dir=session_dir,
            services=services,
            tool_registry=tool_registry,
        )
        return runtime

    exit_code = asyncio.run(
        run_cli(
            ["--list-sessions"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
        )
    )

    assert exit_code == 0
    assert captured["cwd"] == tmp_path.resolve()


def test_cli_base_tool_owner_uses_settings_without_direct_registry_publication(
    tmp_path,
    monkeypatch,
) -> None:
    import asyncio

    import loushang.harness.session.tool_owner_binding as tool_owner_binding
    from loushang.coding.cli import application as cli_main
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager, ToolSettings
    from loushang.coding.session.manager import SessionManager

    captured: dict[str, object] = {}
    create_definitions = tool_owner_binding.create_builtin_workspace_tool_definitions

    def capture_definitions(profile, *, options=None):
        captured["options"] = options
        return create_definitions(profile, options=options)

    monkeypatch.setattr(
        tool_owner_binding,
        "create_builtin_workspace_tool_definitions",
        capture_definitions,
    )
    manager = SettingsManager(
        ControlConfig(
            shell_path=r"C:\tools\pwsh.exe",
            shell_command_prefix="$ErrorActionPreference = 'Stop'",
            tools=ToolSettings(external_tool_policy="required"),
        )
    )

    registry = cli_main.build_builtin_tool_registry(settings_manager=manager)
    assert {item.name for item in registry.list_definitions()}.isdisjoint(
        {"bash", "edit", "find", "grep", "ls", "read", "write"}
    )

    async def scenario() -> None:
        session = create_agent_session(
            session_manager=await SessionManager.new(
                session_dir=tmp_path / "sessions",
                cwd=str(tmp_path),
                persist=False,
            ),
            model=_model(),
            services=create_services(settings_manager=manager),
            tool_registry=registry,
        )
        try:
            await session.prepare_model_call_runtime()
            options = captured["options"]
            assert getattr(options, "external_tool_policy") == "required"
            assert getattr(options, "shell_path") == r"C:\tools\pwsh.exe"
            assert (
                getattr(options, "command_prefix") == "$ErrorActionPreference = 'Stop'"
            )
        finally:
            await session.dispose()

    asyncio.run(scenario())


def test_cli_policy_settings_bind_to_an_explicit_execution_scope(
    tmp_path,
) -> None:
    from loushang.coding.cli import application as cli_main
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager, ToolSettings
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.approval import InteractiveApprovalResolver
    from loushang.harness.policy_engine import PolicyEngine
    from loushang.harness.tools.workspace.factory import (
        workspace_tool_runtime_settings,
    )

    async def build_session(manager: SettingsManager, suffix: str):
        runtime_settings = workspace_tool_runtime_settings(
            manager,
            policy_factory=PolicyEngine,
        )
        session = create_agent_session(
            session_manager=await SessionManager.new(
                session_dir=tmp_path / f"sessions-{suffix}",
                cwd=str(tmp_path),
                persist=False,
            ),
            model=_model(),
            services=create_services(settings_manager=manager),
            tool_registry=cli_main.build_builtin_tool_registry(
                settings_manager=manager
            ),
            active_tool_names=["write"],
            approval_resolver=InteractiveApprovalResolver(
                fallback=runtime_settings.approval_resolver
            ),
            tool_policy_evaluator=runtime_settings.policy_engine,
        )
        await session.prepare_model_call_runtime()
        tool = next(item for item in session.agent.tools if item.name == "write")
        return session, tool

    async def scenario() -> None:
        allow_manager = SettingsManager(
            ControlConfig(
                tools=ToolSettings(
                    ask_tools=("write",),
                    approval_mode="allow",
                )
            )
        )
        allow_session, allow_tool = await build_session(allow_manager, "allow")
        try:
            await allow_tool.execute(
                "call-allow", {"path": "allowed.txt", "content": "ok"}
            )
        finally:
            await allow_session.dispose()

        deny_manager = SettingsManager(
            ControlConfig(
                tools=ToolSettings(
                    ask_tools=("write",),
                    approval_mode="deny",
                    approval_reason="headless policy denied",
                )
            )
        )
        deny_session, deny_tool = await build_session(deny_manager, "deny")
        try:
            with pytest.raises(PermissionError, match="headless policy denied"):
                await deny_tool.execute(
                    "call-deny",
                    {"path": "denied.txt", "content": "blocked"},
                )
        finally:
            await deny_session.dispose()

        assert (tmp_path / "allowed.txt").read_text(encoding="utf-8") == "ok"
        assert not (tmp_path / "denied.txt").exists()

    asyncio.run(scenario())


def test_parse_args_supports_command_dispatch_flags() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(
        [
            "--source-info",
            "--source-info-format",
            "json",
            "--list-commands",
            "--list-commands-format",
            "json",
            "--list-diagnostics",
            "--list-diagnostics-format",
            "json",
            "--diagnostics-limit",
            "7",
            "--list-skills",
            "--list-skills-format",
            "json",
            "--enable-skill",
            "debug",
            "--disable-skill",
            "review",
            "--list-plugins",
            "--list-plugins-format",
            "json",
            "--list-packages",
            "--list-packages-format",
            "json",
            "--package-catalog",
            "catalog.json",
            "--add-plugin-source",
            "plugins/debug-pack",
            "--remove-plugin-source",
            "plugins/legacy-pack",
            "--enable-plugin",
            "debug-pack",
            "--disable-plugin",
            "legacy-pack",
            "--command",
            "deploy",
            "--command-args",
            "now",
            "--command-result-format",
            "json",
            "hello",
        ]
    )

    assert args.source_info is True
    assert args.source_info_format == "json"
    assert args.list_commands is True
    assert args.list_commands_format == "json"
    assert args.list_diagnostics is True
    assert args.list_diagnostics_format == "json"
    assert args.diagnostics_limit == 7
    assert args.list_skills is True
    assert args.list_skills_format == "json"
    assert args.enable_skills == ("debug",)
    assert args.disable_skills == ("review",)
    assert args.list_plugins is True
    assert args.list_plugins_format == "json"
    assert args.list_packages is True
    assert args.list_packages_format == "json"
    assert args.package_catalog == "catalog.json"
    assert args.add_plugin_sources == ("plugins/debug-pack",)
    assert args.remove_plugin_sources == ("plugins/legacy-pack",)
    assert args.enable_plugins == ("debug-pack",)
    assert args.disable_plugins == ("legacy-pack",)
    assert args.command == "deploy"
    assert args.command_args == "now"
    assert args.command_result_format == "json"
    assert args.messages == ("hello",)


def test_parse_args_rejects_removed_resource_authority_mode() -> None:
    from loushang.coding.cli.args import parse_args

    with pytest.raises(SystemExit):
        parse_args(["--resource-authority-mode", "legacy_explicit"])


@pytest.mark.parametrize(
    ("option", "value"),
    (
        ("--extension", "plugins/demo.py"),
        ("--skill", "debug"),
        ("--prompt-template", "prompts/demo.md"),
        ("--theme", "themes/dark"),
        ("--no-skills", None),
    ),
)
def test_parse_args_rejects_removed_legacy_resource_options(
    option: str,
    value: str | None,
) -> None:
    from loushang.coding.cli.args import parse_args

    argv = [option] if value is None else [option, value]
    with pytest.raises(SystemExit):
        parse_args(argv)


@pytest.mark.parametrize(
    ("argv", "expected_option"),
    (
        (("--skill", "debug"), "--skill"),
        (("--resource-authority-mode", "legacy_explicit"), "--resource-authority-mode"),
        (("--resource-authority-mode=legacy_explicit",), "--resource-authority-mode"),
        (("-edebug.py",), "-e"),
        (("lsp", "--skill", "debug"), "--skill"),
    ),
)
def test_run_cli_rejects_removed_resource_input_before_special_dispatch(
    tmp_path,
    argv: tuple[str, ...],
    expected_option: str,
) -> None:
    from io import StringIO

    from loushang.coding.cli.__main__ import run_cli

    runtime_built = False
    lsp_ran = False

    def build_runtime(**_kwargs: object) -> object:
        nonlocal runtime_built
        runtime_built = True
        raise AssertionError("removed Resource input must fail before runtime creation")

    async def run_lsp(*_args: object, **_kwargs: object) -> int:
        nonlocal lsp_ran
        lsp_ran = True
        raise AssertionError("removed Resource input must fail before LSP dispatch")

    stderr = StringIO()
    exit_code = asyncio.run(
        run_cli(
            list(argv),
            cwd=tmp_path,
            stderr=stderr,
            runtime_builder=build_runtime,
            lsp_runner=run_lsp,
        )
    )

    assert exit_code == 2
    assert runtime_built is False
    assert lsp_ran is False
    assert stderr.getvalue() == (
        f"Error: coding_legacy_resource_input_removed: {expected_option} is no longer "
        "supported; use native .loushang/resources roots or a verified Plugin "
        "with exact contribution declarations.\n"
    )


def test_parse_args_maps_pi_style_package_subcommands_to_package_manager_commands() -> (
    None
):
    from loushang.coding.cli.args import parse_args

    install = parse_args(["install", "plugins/debug-pack"])
    local_install = parse_args(["install", "-l", "plugins/debug-pack"])
    remove = parse_args(["remove", "plugins/debug-pack"])
    local_remove = parse_args(["remove", "--local", "plugins/debug-pack"])
    uninstall = parse_args(["uninstall", "plugins/debug-pack"])

    assert install.install_packages == ("plugins/debug-pack",)
    assert install.package_scope == "global"
    assert install.messages == ()
    assert local_install.install_packages == ("plugins/debug-pack",)
    assert local_install.package_scope == "project"
    assert remove.uninstall_packages == ("plugins/debug-pack",)
    assert remove.package_scope == "global"
    assert local_remove.uninstall_packages == ("plugins/debug-pack",)
    assert local_remove.package_scope == "project"
    assert remove.messages == ()
    assert uninstall.uninstall_packages == ("plugins/debug-pack",)
    assert uninstall.messages == ()


def test_parse_args_supports_explicit_package_lifecycle_flags() -> None:
    from loushang.coding.cli.args import parse_args

    args = parse_args(
        [
            "--materialize-package",
            "https://packages.example.invalid/review-pack.git",
            "--update-package",
            "https://packages.example.invalid/review-pack.git",
            "--remove-package",
            "https://packages.example.invalid/review-pack.git",
        ]
    )

    assert args.materialize_packages == (
        "https://packages.example.invalid/review-pack.git",
    )
    assert args.update_packages == ("https://packages.example.invalid/review-pack.git",)
    assert args.remove_packages == ("https://packages.example.invalid/review-pack.git",)


def test_parse_args_maps_pi_style_package_list_when_list_is_standalone() -> None:
    from loushang.coding.cli.args import parse_args

    package_list = parse_args(["list"])
    prompt = parse_args(["list", "files"])

    assert package_list.list_packages is True
    assert package_list.messages == ()
    assert prompt.list_packages is False
    assert prompt.messages == ("list", "files")


def test_run_cli_prints_help_and_exits_before_runtime(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    async def scenario() -> None:
        stdout = StringIO()
        stderr = StringIO()
        exit_code = await run_cli(
            ["--help"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
        )
        assert exit_code == 0
        assert "Usage:" in stdout.getvalue()
        assert "--list-models-format text|json" in stdout.getvalue()
        assert "--list-sessions-format tsv|json" in stdout.getvalue()
        assert "--list-commands-format tsv|json" in stdout.getvalue()
        assert "--command-result-format raw|json" in stdout.getvalue()
        assert "--export-format bundle|html|jsonl" in stdout.getvalue()
        assert "--export-result-format text|json" in stdout.getvalue()
        assert stderr.getvalue() == ""
        assert not (tmp_path / ".loushang" / "sessions").exists()

    asyncio.run(scenario())


def test_run_cli_storage_paths_exits_before_services_or_session(
    tmp_path,
    monkeypatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "global"))
    monkeypatch.setenv("LOUSHANG_RUNTIME_DIR", str(tmp_path / "runtime"))
    monkeypatch.setenv("LOUSHANG_TMPDIR", str(tmp_path / "scratch"))

    async def scenario() -> None:
        stdout = StringIO()
        stderr = StringIO()
        exit_code = await run_cli(
            ["storage", "paths", "--format", "json"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path / "project",
            services=object(),
            runtime_builder=lambda **_kwargs: (_ for _ in ()).throw(
                AssertionError("storage command must not construct a runtime")
            ),
        )

        assert exit_code == 0
        assert stderr.getvalue() == ""
        value = json.loads(stdout.getvalue())
        assert value["home"] == str((tmp_path / "global").resolve())
        assert any(
            resource["resourceId"] == "sessions.cwd_compatibility"
            for resource in value["resources"]
        )

    asyncio.run(scenario())


def test_run_cli_help_supports_builder_with_required_approval_resolver(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("help-session")
    session.extension_runner = SimpleNamespace(
        get_flags=lambda: [
            SimpleNamespace(
                name="review-mode",
                type="boolean",
                description="Require review",
                default=False,
            )
        ]
    )
    runtime = FakeRuntime(session)
    captured: list[object] = []

    def runtime_builder(
        *,
        args,
        cwd,
        session_dir,
        services,
        tool_registry,
        approval_resolver,
    ):
        del args, cwd, session_dir, services, tool_registry
        captured.append(approval_resolver)
        return runtime

    stdout = StringIO()
    exit_code = asyncio.run(
        run_cli(
            ["--help"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
        )
    )

    assert exit_code == 0
    assert captured == [None]
    assert "--review-mode [boolean]" in stdout.getvalue()


@pytest.mark.parametrize(
    "argv", (["--mode", "json", "--help"], ["--mode", "print", "--help"])
)
def test_run_cli_routes_non_interactive_help_to_stderr(argv, tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    async def scenario() -> None:
        stdout = StringIO()
        stderr = StringIO()
        exit_code = await run_cli(
            argv,
            stdin=StringIO(),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
        )
        assert exit_code == 0
        assert stdout.getvalue() == ""
        assert "Usage:" in stderr.getvalue()
        assert "--mode" in stderr.getvalue()
        assert not (tmp_path / ".loushang" / "sessions").exists()

    asyncio.run(scenario())


def test_run_cli_routes_non_interactive_help_startup_stdout_to_stderr(
    tmp_path, monkeypatch
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    leaked_stdout = StringIO()
    monkeypatch.setattr(sys, "stdout", leaked_stdout)

    def runtime_builder(**kwargs):
        print("startup chatter")
        return runtime

    async def scenario() -> None:
        stdout = StringIO()
        stderr = StringIO()
        exit_code = await run_cli(
            ["--mode", "json", "--help"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0
        assert stdout.getvalue() == ""
        assert leaked_stdout.getvalue() == ""
        assert "startup chatter" in stderr.getvalue()
        assert "Usage:" in stderr.getvalue()

    asyncio.run(scenario())


def test_run_cli_routes_machine_readable_command_startup_stdout_to_stderr(
    tmp_path, monkeypatch
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"), records=[])
    leaked_stdout = StringIO()
    monkeypatch.setattr(sys, "stdout", leaked_stdout)

    def runtime_builder(**kwargs):
        print("startup chatter")
        return runtime

    async def scenario() -> None:
        stdout = StringIO()
        stderr = StringIO()
        exit_code = await run_cli(
            ["--list-sessions", "--list-sessions-format", "json"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0
        assert json.loads(stdout.getvalue()) == []
        assert leaked_stdout.getvalue() == ""
        assert "startup chatter" in stderr.getvalue()

    asyncio.run(scenario())


def test_run_cli_routes_print_mode_runtime_stdout_chatter_to_stderr(
    tmp_path, monkeypatch
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    leaked_stdout = StringIO()
    monkeypatch.setattr(sys, "stdout", leaked_stdout)

    def runtime_builder(**kwargs):
        return runtime

    async def print_runner(**kwargs):
        print("mode chatter")
        kwargs["stdout"].write('{"type":"result"}\n')
        return 0

    async def scenario() -> None:
        stdout = StringIO()
        stderr = StringIO()
        exit_code = await run_cli(
            ["--mode", "json", "hello"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
            print_runner=print_runner,
        )
        assert exit_code == 0
        assert stdout.getvalue() == '{"type":"result"}\n'
        assert leaked_stdout.getvalue() == ""
        assert "mode chatter" in stderr.getvalue()

    asyncio.run(scenario())


def test_run_cli_routes_machine_readable_command_runtime_stdout_chatter_to_stderr(
    tmp_path, monkeypatch
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class ChatteringRuntime(FakeRuntime):
        def find_session_summaries(self, query) -> list[object]:
            print("list chatter")
            return super().find_session_summaries(query)

    runtime = ChatteringRuntime(FakeSession("session-1"), records=[])
    leaked_stdout = StringIO()
    monkeypatch.setattr(sys, "stdout", leaked_stdout)

    def runtime_builder(**kwargs):
        return runtime

    async def scenario() -> None:
        stdout = StringIO()
        stderr = StringIO()
        exit_code = await run_cli(
            ["--list-sessions", "--list-sessions-format", "json"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0
        assert json.loads(stdout.getvalue()) == []
        assert leaked_stdout.getvalue() == ""
        assert "list chatter" in stderr.getvalue()

    asyncio.run(scenario())


def test_run_cli_prints_version_and_exits_before_runtime(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    async def scenario() -> None:
        stdout = StringIO()
        exit_code = await run_cli(
            ["-v"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
        )
        assert exit_code == 0
        assert stdout.getvalue().strip() != ""

    asyncio.run(scenario())


def test_run_cli_prints_verbose_version_provenance_before_runtime(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    def runtime_builder(**kwargs):
        del kwargs
        raise AssertionError("verbose version should exit before runtime creation")

    async def scenario() -> None:
        stdout = StringIO()
        stderr = StringIO()
        exit_code = await run_cli(
            ["--version", "--verbose"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0
        output = stdout.getvalue()
        assert "loushang source info" in output
        assert "package_version:" in output
        assert "entrypoint:" in output
        assert "python_executable:" in output
        assert "module_file:" in output
        assert "launch_mode:" in output
        assert "source_git_commit:" in output
        assert "source_git_dirty:" in output
        assert "provenance_scope: installation" in output
        assert "components:" in output
        assert "  native-screen:" in output
        assert "    kind: renderer" in output
        assert "    availability: bundled" in output
        assert "    contract_version: 1" in output
        assert stderr.getvalue() == ""

    asyncio.run(scenario())


def test_run_cli_prints_source_info_and_exits_before_runtime(
    tmp_path, monkeypatch
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    bin_dir = tmp_path / "bin"
    shadow_dir = tmp_path / "shadow"
    bin_dir.mkdir()
    shadow_dir.mkdir()
    active = bin_dir / "loushang"
    shadowed = shadow_dir / "loushang"
    active.write_text("#!/bin/sh\n", encoding="utf-8")
    shadowed.write_text("#!/bin/sh\n", encoding="utf-8")
    active.chmod(0o755)
    shadowed.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{shadow_dir}")
    monkeypatch.setattr(sys, "argv", ["loushang", "--source-info"])

    def runtime_builder(**kwargs):
        del kwargs
        raise AssertionError("source-info should exit before runtime creation")

    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--source-info"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    output = stdout.getvalue()
    assert "loushang source info" in output
    assert "entrypoint:" in output
    assert "python_executable:" in output
    assert "module_file:" in output
    assert "package_root:" in output
    assert "source_project_root:" in output
    assert "source_git_branch:" in output
    assert "source_git_commit:" in output
    assert "source_git_dirty:" in output
    assert "project_root:" in output
    assert "git_branch:" in output
    assert "git_commit:" in output
    assert "git_dirty:" in output
    assert "cwd:" in output
    assert "virtual_env:" in output
    assert "sys_prefix:" in output
    assert "package_version:" in output
    assert "install_mode:" in output
    assert "launch_mode:" in output
    assert "provenance_schema_version: 1" in output
    assert "provenance_scope: installation" in output
    assert "components:" in output
    assert "  native-screen:" in output
    assert "    kind: renderer" in output
    assert "    availability: bundled" in output
    assert "    contract_version: 1" in output
    assert f"{active} [active]" in output
    assert f"{shadowed} [shadowed]" in output
    assert stderr.getvalue() == ""


def test_run_cli_prints_source_info_as_json(tmp_path, monkeypatch) -> None:
    from loushang.coding.cli.__main__ import run_cli

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    active = bin_dir / "loushang"
    active.write_text("#!/bin/sh\n", encoding="utf-8")
    active.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.setattr(
        sys, "argv", ["loushang", "--source-info", "--source-info-format", "json"]
    )

    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--source-info", "--source-info-format", "json"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    payload = json.loads(stdout.getvalue())
    assert payload["entrypoint"] == str(active)
    assert payload["cwd"] == str(tmp_path)
    assert isinstance(payload["python_executable"], str)
    assert payload["path_candidates"][0] == {
        "path": str(active),
        "status": "active",
        "active": True,
    }
    assert payload["provenance_schema_version"] == 1
    assert payload["provenance_scope"] == "installation"
    assert payload["components"]["native-screen"]["kind"] == "renderer"
    assert payload["components"]["native-screen"]["availability"] == "bundled"
    assert payload["components"]["native-screen"]["contract_version"] == 1
    assert stderr.getvalue() == ""


def test_run_cli_reports_parse_errors_to_provided_stderr(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "invalid"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
        )
        assert exit_code == 2

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "invalid choice" in stderr.getvalue()


def test_run_cli_rejects_conflicting_tui_flags(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    stderr = StringIO()

    exit_code = asyncio.run(
        run_cli(
            ["--tui", "--no-tui"],
            stdin=TtyStringIO(),
            stdout=TtyStringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: pytest.fail("runtime should not be built"),
        )
    )

    assert exit_code == 2
    assert "--tui and --no-tui cannot be used together" in stderr.getvalue()


def test_main_uses_process_argv_when_argv_is_omitted(monkeypatch) -> None:
    from loushang.coding.cli.__main__ import main

    stdout = StringIO()
    stderr = StringIO()
    monkeypatch.setattr(sys, "argv", ["loushang-coding", "--help"])
    monkeypatch.setattr(sys, "stdout", stdout)
    monkeypatch.setattr(sys, "stderr", stderr)

    assert main() == 0
    assert "Usage:" in stdout.getvalue()
    assert "prompt is required" not in stderr.getvalue()


def test_cli_package_exports_args_without_entrypoint_shims() -> None:
    from loushang.coding import cli

    assert set(cli.__all__) == {"CliArgs", "parse_args"}
    assert cli.parse_args
    assert not hasattr(cli, "main")
    assert not hasattr(cli, "run_cli")


def test_loushang_tui_entrypoint_forces_tui(monkeypatch) -> None:
    from loushang.coding.ui import cli as tui_cli

    calls = []

    async def fake_run_cli(argv):
        calls.append(tuple(argv))
        return 23

    monkeypatch.setattr(sys, "argv", ["loushang-tui", "--resume", "abcd1234"])
    monkeypatch.setattr(tui_cli, "run_cli", fake_run_cli)

    with pytest.raises(SystemExit) as error:
        tui_cli.main()

    assert error.value.code == 23
    assert calls == [("--tui", "--resume", "abcd1234")]


def test_cli_main_handles_keyboard_interrupt(monkeypatch, capsys) -> None:
    from loushang.coding.cli import __main__ as cli_main

    async def interrupted(argv):
        del argv
        raise KeyboardInterrupt

    monkeypatch.setattr(cli_main, "run_cli", interrupted)

    assert cli_main.main([]) == 130
    assert capsys.readouterr().err == "Interrupted.\n"


def test_python_module_help_has_no_runpy_warning(tmp_path) -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(Path.cwd() / "src")
    result = subprocess.run(
        [sys.executable, "-m", "loushang.coding.cli", "--help"],
        cwd=tmp_path,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    assert "Usage:" in result.stdout
    assert result.stderr == ""
    assert not (tmp_path / ".loushang" / "sessions").exists()


def test_run_cli_exports_session_and_exits_early(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    export_path = str(tmp_path / "export.html")

    async def scenario() -> None:
        stdout = StringIO()
        stderr = StringIO()
        exit_code = await run_cli(
            ["--export", export_path],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0
        assert runtime.get_current_session().set_export_calls == [export_path]
        assert f"Exported to: {export_path}" in stdout.getvalue()
        assert stderr.getvalue() == ""

    asyncio.run(scenario())


def test_run_cli_exports_session_and_lists_models(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class ModelSession(FakeSession):
        def get_available_models(self):
            self.get_available_models_calls += 1
            return [
                SimpleNamespace(
                    provider="anthropic",
                    endpoint_id="anthropic-messages",
                    model_id="claude-3-opus",
                )
            ]

    session = ModelSession("session-1")
    runtime = FakeRuntime(session)
    export_path = str(tmp_path / "export.html")
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        result = await run_cli(
            ["--list-models", "--export", export_path],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert result == 0

    asyncio.run(scenario())

    assert session.set_export_calls == [export_path]
    assert session.get_available_models_calls == 1
    assert stdout.getvalue() == (
        f"Exported to: {export_path}\nanthropic:anthropic-messages:claude-3-opus\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_lists_sessions_and_exports_session(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    runtime = FakeRuntime(
        session,
        records=[
            SimpleNamespace(
                session_id="session-1",
                cwd=str(tmp_path),
                session_file=Path("/tmp/session-1.jsonl"),
                parent_session=None,
                leaf_id=None,
                metadata=SimpleNamespace(
                    created_at="2026-05-20T10:00:00Z",
                    updated_at="2026-05-21T10:00:00Z",
                    name=None,
                ),
            )
        ],
    )
    export_path = str(tmp_path / "export.html")
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        result = await run_cli(
            ["--list-sessions", "--export", export_path],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert result == 0

    asyncio.run(scenario())

    assert len(runtime.find_session_summaries_calls) == 1
    assert session.set_export_calls == [export_path]
    assert stdout.getvalue() == (
        "session-1\t/tmp/session-1.jsonl\t"
        f"{tmp_path}\t2026-05-21T10:00:00Z\t\n"
        f"Exported to: {export_path}\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_exports_session_and_lists_plugins(tmp_path, monkeypatch) -> None:
    from loushang.coding.cli.__main__ import run_cli

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    plugin_root = tmp_path / "plugins" / "debug-pack"
    plugin_root.mkdir(parents=True)
    (plugin_root / "plugin.json").write_text(
        json.dumps({"name": "debug-pack", "version": "1.0.0"}),
        encoding="utf-8",
    )
    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    export_path = str(tmp_path / "export.html")
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        result = await run_cli(
            ["--export", export_path, "--list-plugins"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(plugin_sources=(str(plugin_root),)),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert result == 0

    asyncio.run(scenario())

    assert session.set_export_calls == [export_path]
    assert stdout.getvalue() == (
        f"Exported to: {export_path}\n"
        f"debug-pack\t1.0.0\t{plugin_root.resolve()}\tunknown\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_exports_session_and_lists_packages(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    session.packages_payload = [{"name": "review-pack", "version": "1.2.3"}]
    runtime = FakeRuntime(session)
    export_path = str(tmp_path / "export.html")
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        result = await run_cli(
            [
                "--export",
                export_path,
                "--list-packages",
                "--list-packages-format",
                "json",
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert result == 0

    asyncio.run(scenario())

    assert session.set_export_calls == [export_path]
    export_line, packages_line = stdout.getvalue().splitlines()
    assert export_line == f"Exported to: {export_path}"
    assert json.loads(packages_line) == session.packages_payload
    assert stderr.getvalue() == ""


def test_run_cli_diag_export_exits_before_runtime_creation(
    tmp_path,
    monkeypatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session_dir = tmp_path / "sessions"
    session_dir.mkdir()
    (session_dir / "latest.jsonl").write_text(
        '{"type":"user","text":"hello"}\n', encoding="utf-8"
    )
    debug_file = tmp_path / "debug.log"
    debug_file.write_text("debug line\n", encoding="utf-8")
    output = tmp_path / "diag.zip"
    stdout = StringIO()
    stderr = StringIO()
    runtime_dir = tmp_path / "runtime"
    monkeypatch.setenv("LOUSHANG_RUNTIME_DIR", str(runtime_dir))

    def runtime_builder(**kwargs):
        raise AssertionError("diag export should not create a runtime")

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "diag",
                "export",
                "--output",
                str(output),
                "--session-dir",
                str(session_dir),
                "--debug-file",
                str(debug_file),
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(session_dir=str(session_dir)),
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert output.exists()
    assert f"Exported diagnostics to: {output}" in stdout.getvalue()
    assert stderr.getvalue() == ""
    assert tuple((runtime_dir / "runs").iterdir()) == ()
    with zipfile.ZipFile(output) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        assert manifest["artifacts"][0]["kind"] == "debug-log"


def test_run_cli_exports_session_to_default_path_when_path_is_omitted(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--export"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert session.set_export_calls == [None]
    assert "session-1.html" in stdout.getvalue()
    assert stderr.getvalue() == ""


def test_run_cli_exports_session_to_jsonl_with_json_result(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    export_path = str(tmp_path / "export.jsonl")
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--export",
                export_path,
                "--export-format",
                "jsonl",
                "--export-result-format",
                "json",
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert session.set_export_calls == []
    assert session.set_jsonl_export_calls == [export_path]
    assert json.loads(stdout.getvalue()) == {"path": export_path, "format": "jsonl"}
    assert stderr.getvalue() == ""


def test_run_cli_reports_export_errors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenExportSession(FakeSession):
        def export_to_html(self, output_path: str | None = None) -> str:
            raise RuntimeError("export failed")

    runtime = FakeRuntime(BrokenExportSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--export"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "export failed" in stderr.getvalue()


def test_run_cli_reports_export_unexpected_errors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenExportSession(FakeSession):
        def export_to_html(self, output_path: str | None = None) -> str:
            raise TypeError("export type error")

    runtime = FakeRuntime(BrokenExportSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--export"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "export type error" in stderr.getvalue()


def test_run_cli_reports_export_method_not_available(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenExportSession(FakeSession):
        export_to_jsonl = None  # type: ignore[assignment]

    runtime = FakeRuntime(BrokenExportSession("session-1"))

    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--export", "--export-format", "jsonl"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "jsonl export is not available." in stderr.getvalue()


def test_run_cli_lists_sessions_without_creating_new_session(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    records = [
        SimpleNamespace(
            session_id="session-2",
            cwd="/tmp/project-b",
            session_file=Path("/tmp/session-2.jsonl"),
            parent_session="/tmp/session-1.jsonl",
            leaf_id="leaf-2",
            metadata=SimpleNamespace(
                created_at="2026-05-21T10:00:00Z",
                updated_at="2026-05-22T10:00:00Z",
                name="Second",
            ),
        ),
        SimpleNamespace(
            session_id="session-1",
            cwd="/tmp/project-a",
            session_file=Path("/tmp/session-1.jsonl"),
            parent_session=None,
            leaf_id=None,
            metadata=SimpleNamespace(
                created_at="2026-05-20T10:00:00Z",
                updated_at="2026-05-21T10:00:00Z",
                name=None,
            ),
        ),
    ]
    runtime = FakeRuntime(FakeSession("unused"), records=records)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-sessions"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    from loushang.harness.transcript import SessionQuery

    assert runtime.list_sessions_calls == 0
    assert runtime.find_session_summaries_calls == [
        SessionQuery(cwd=str(tmp_path.resolve()))
    ]
    assert runtime.new_session_calls == []
    assert stdout.getvalue() == (
        "session-2\t/tmp/session-2.jsonl\t/tmp/project-b\t2026-05-22T10:00:00Z\tSecond\n"
        "session-1\t/tmp/session-1.jsonl\t/tmp/project-a\t2026-05-21T10:00:00Z\t\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_lists_sessions_as_json_without_creating_new_session(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    records = [
        SimpleNamespace(
            session_id="session-2",
            cwd="/tmp/project-b",
            session_file=Path("/tmp/session-2.jsonl"),
            parent_session="/tmp/session-1.jsonl",
            leaf_id="leaf-2",
            metadata=SimpleNamespace(
                created_at="2026-05-21T10:00:00Z",
                updated_at="2026-05-22T10:00:00Z",
                name="Second",
            ),
            first_message="first prompt",
            all_messages_text="first prompt assistant answer",
        )
    ]
    runtime = FakeRuntime(FakeSession("unused"), records=records)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-sessions", "--list-sessions-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    from loushang.harness.transcript import SessionQuery

    assert runtime.list_sessions_calls == 0
    assert runtime.find_session_summaries_calls == [
        SessionQuery(cwd=str(tmp_path.resolve()))
    ]
    assert runtime.new_session_calls == []
    assert json.loads(stdout.getvalue()) == [
        {
            "session_id": "session-2",
            "cwd": "/tmp/project-b",
            "session_file": "/tmp/session-2.jsonl",
            "parent_session": "/tmp/session-1.jsonl",
            "leaf_id": "leaf-2",
            "metadata": {
                "created_at": "2026-05-21T10:00:00Z",
                "updated_at": "2026-05-22T10:00:00Z",
                "name": "Second",
            },
            "first_message": "first prompt",
            "all_messages_text": "first prompt assistant answer",
        }
    ]
    assert stderr.getvalue() == ""


def test_run_cli_lists_all_sessions_when_requested(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    records = [
        SimpleNamespace(
            session_id="session-global",
            cwd="/tmp/project-global",
            session_file=Path("/tmp/session-global.jsonl"),
            parent_session=None,
            leaf_id=None,
            created_at="2026-05-21T10:00:00Z",
            updated_at="2026-05-22T10:00:00Z",
            name="Global",
        )
    ]
    runtime = FakeRuntime(FakeSession("unused"), records=records)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-sessions", "--all-sessions", "--list-sessions-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.list_all_session_summaries_calls == 1
    assert runtime.list_sessions_calls == 0
    assert json.loads(stdout.getvalue())[0]["session_id"] == "session-global"
    assert stderr.getvalue() == ""


def test_run_cli_list_sessions_supports_query_filters(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.harness.transcript import SessionQuery

    records = [
        SimpleNamespace(
            session_id="session-filtered",
            cwd="/tmp/project-filtered",
            session_file=Path("/tmp/session-filtered.jsonl"),
            parent_session="/tmp/parent.jsonl",
            leaf_id=None,
            created_at="2026-05-21T10:00:00Z",
            updated_at="2026-05-22T10:00:00Z",
            name="Filtered",
        )
    ]
    runtime = FakeRuntime(FakeSession("unused"), records=records)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--list-sessions",
                "--session-cwd",
                "/tmp/project-filtered",
                "--session-name-filter",
                "filter",
                "--session-parent",
                "/tmp/parent.jsonl",
                "--session-query",
                "needle",
                "--session-has-diagnostics",
                "--session-limit",
                "1",
                "--list-sessions-format",
                "json",
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.find_session_summaries_calls == [
        SessionQuery(
            cwd="/tmp/project-filtered",
            name="filter",
            parent_session="/tmp/parent.jsonl",
            text="needle",
            has_diagnostics=True,
            limit=1,
        )
    ]
    assert runtime.list_sessions_calls == 0
    assert json.loads(stdout.getvalue())[0]["session_id"] == "session-filtered"
    assert stderr.getvalue() == ""


def test_run_cli_list_sessions_supports_no_diagnostics_filter(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.harness.transcript import SessionQuery

    runtime = FakeRuntime(FakeSession("unused"), records=[])
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-sessions", "--session-no-diagnostics"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.find_session_summaries_calls == [
        SessionQuery(cwd=str(tmp_path), has_diagnostics=False)
    ]
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == ""


def test_run_cli_list_sessions_supports_all_sessions_with_query_filters(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.harness.transcript import SessionQuery

    runtime = FakeRuntime(
        FakeSession("unused"),
        records=[
            SimpleNamespace(
                session_id="session-global-filtered",
                cwd="/tmp/project-global",
                session_file=Path("/tmp/session-global-filtered.jsonl"),
                parent_session=None,
                leaf_id=None,
                created_at="2026-05-21T10:00:00Z",
                updated_at="2026-05-22T10:00:00Z",
                name="Global",
            )
        ],
    )
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--list-sessions",
                "--all-sessions",
                "--session-query",
                "global",
                "--list-sessions-format",
                "json",
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.find_all_session_summaries_calls == [SessionQuery(text="global")]
    assert runtime.list_all_session_summaries_calls == 0
    assert json.loads(stdout.getvalue())[0]["session_id"] == "session-global-filtered"
    assert stderr.getvalue() == ""


def test_run_cli_list_sessions_can_use_session_index(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.harness.transcript import SessionQuery

    runtime = FakeRuntime(
        FakeSession("unused"),
        records=[
            SimpleNamespace(
                session_id="session-indexed",
                cwd="/tmp/project-indexed",
                session_file=Path("/tmp/session-indexed.jsonl"),
                parent_session=None,
                leaf_id=None,
                created_at="2026-05-21T10:00:00Z",
                updated_at="2026-05-22T10:00:00Z",
                name="Indexed",
            )
        ],
    )
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--list-sessions",
                "--session-index",
                "--session-query",
                "indexed",
                "--list-sessions-format",
                "json",
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.find_indexed_session_summaries_calls == [
        SessionQuery(cwd=str(tmp_path.resolve()), text="indexed")
    ]
    assert runtime.find_session_summaries_calls == []
    assert json.loads(stdout.getvalue())[0]["session_id"] == "session-indexed"
    assert stderr.getvalue() == ""


def test_run_cli_list_sessions_can_refresh_all_session_indexes(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.harness.transcript import SessionQuery

    runtime = FakeRuntime(FakeSession("unused"), records=[])
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--list-sessions",
                "--all-sessions",
                "--refresh-session-index",
                "--session-query",
                "global",
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.refresh_all_session_indexes_calls == 1
    assert runtime.find_all_indexed_session_summaries_calls == [
        SessionQuery(text="global")
    ]
    assert runtime.find_all_session_summaries_calls == []
    assert stderr.getvalue() == ""


def test_run_cli_list_sessions_rejects_invalid_session_limit(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("unused"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-sessions", "--session-limit", "-1"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "Session query limit must be non-negative" in stderr.getvalue()
    assert stdout.getvalue() == ""


def test_run_cli_prefers_session_summaries_for_listing(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.harness.transcript import SessionQuery

    class SummaryRuntime(FakeRuntime):
        def __init__(self, session: FakeSession, summaries: list[object]) -> None:
            super().__init__(session)
            self.session_summaries = list(summaries)
            self.find_session_summaries_calls = []

        def find_session_summaries(self, query) -> list[object]:
            self.find_session_summaries_calls.append(query)
            return self.session_summaries

    runtime = SummaryRuntime(
        FakeSession("unused"),
        summaries=[
            SimpleNamespace(
                session_id="session-2",
                cwd="/tmp/project-b",
                session_file=Path("/tmp/session-2.jsonl"),
                parent_session="/tmp/session-1.jsonl",
                leaf_id="leaf-2",
                created_at="2026-05-21T10:00:00Z",
                updated_at="2026-05-22T10:00:00Z",
                name="Second",
                message_count=3,
                entry_count=5,
                last_message_preview="latest assistant message",
                model={"provider": "faux", "model_id": "alpha"},
            )
        ],
    )
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-sessions", "--list-sessions-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.find_session_summaries_calls == [
        SessionQuery(cwd=str(tmp_path.resolve()))
    ]
    assert runtime.list_sessions_calls == 0
    assert json.loads(stdout.getvalue()) == [
        {
            "session_id": "session-2",
            "cwd": "/tmp/project-b",
            "session_file": "/tmp/session-2.jsonl",
            "parent_session": "/tmp/session-1.jsonl",
            "leaf_id": "leaf-2",
            "metadata": {
                "created_at": "2026-05-21T10:00:00Z",
                "updated_at": "2026-05-22T10:00:00Z",
                "name": "Second",
            },
            "message_count": 3,
            "entry_count": 5,
            "last_message_preview": "latest assistant message",
            "model": {"provider": "faux", "model_id": "alpha"},
        }
    ]
    assert stderr.getvalue() == ""


def test_run_cli_reports_list_sessions_errors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenListSessionsRuntime(FakeRuntime):
        def find_session_summaries(self, query) -> list[object]:
            del query
            raise RuntimeError("session listing failed")

    runtime = BrokenListSessionsRuntime(FakeSession("unused"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-sessions"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "session listing failed" in stderr.getvalue()


def test_run_cli_reports_list_sessions_unexpected_errors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenListSessionsRuntime(FakeRuntime):
        def find_session_summaries(self, query) -> list[object]:
            del query
            raise TypeError("session listing type error")

    runtime = BrokenListSessionsRuntime(FakeSession("unused"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-sessions"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "session listing type error" in stderr.getvalue()


def test_run_cli_reports_list_sessions_invalid_payload(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenListSessionsRuntime(FakeRuntime):
        def find_session_summaries(self, query):
            del query
            return {"sessions": []}

    runtime = BrokenListSessionsRuntime(FakeSession("unused"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-sessions"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "session listing returned an invalid response." in stderr.getvalue()


def test_run_cli_skips_session_records_that_fail_normalization(
    tmp_path, monkeypatch
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.harness.cli import host_operations

    valid_record = SimpleNamespace(
        session_id="session-1",
        cwd="/tmp/project-a",
        session_file=Path("/tmp/session-1.jsonl"),
        parent_session=None,
        leaf_id=None,
        metadata=SimpleNamespace(
            created_at="2026-05-20T10:00:00Z",
            updated_at="2026-05-21T10:00:00Z",
            name="First",
        ),
    )

    original = host_operations.try_project_session_record
    monkeypatch.setattr(
        host_operations,
        "try_project_session_record",
        lambda record: None if record == "broken" else original(record),
    )

    runtime = FakeRuntime(FakeSession("unused"), records=["broken", valid_record])
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-sessions", "--list-sessions-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "session_id": "session-1",
            "cwd": "/tmp/project-a",
            "session_file": "/tmp/session-1.jsonl",
            "parent_session": None,
            "leaf_id": None,
            "metadata": {
                "created_at": "2026-05-20T10:00:00Z",
                "updated_at": "2026-05-21T10:00:00Z",
                "name": "First",
            },
        }
    ]
    assert stderr.getvalue() == ""


def test_run_cli_reports_list_sessions_with_unprintable_fields(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class Unprintable:
        def __str__(self) -> str:
            raise RuntimeError("unprintable")

        def __repr__(self) -> str:
            return "/tmp/unprintable.jsonl"

    records = [
        SimpleNamespace(
            session_id="session-a",
            cwd=Unprintable(),
            session_file=Path("/tmp/session-a.jsonl"),
            parent_session=Unprintable(),
            leaf_id="leaf-a",
            metadata=SimpleNamespace(
                created_at=Unprintable(),
                updated_at=Unprintable(),
                name=Unprintable(),
            ),
        )
    ]
    runtime = FakeRuntime(FakeSession("unused"), records=records)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-sessions", "--list-sessions-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "session_id": "session-a",
            "cwd": "/tmp/unprintable.jsonl",
            "session_file": "/tmp/session-a.jsonl",
            "parent_session": "/tmp/unprintable.jsonl",
            "leaf_id": "leaf-a",
            "metadata": {
                "created_at": "/tmp/unprintable.jsonl",
                "updated_at": "/tmp/unprintable.jsonl",
                "name": "/tmp/unprintable.jsonl",
            },
        }
    ]
    assert stderr.getvalue() == ""


def test_run_cli_dispatches_print_mode_with_restored_session_and_model_override(
    tmp_path,
) -> None:
    from loushang.ai.model import ModelSelection
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    def runtime_builder(**kwargs):
        assert kwargs["session_dir"] == tmp_path / "sessions"
        return runtime

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--mode",
                "json",
                "--session",
                "session-1",
                "--provider",
                "faux",
                "--model",
                "beta",
                "hello",
                "world",
            ],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(str(tmp_path / "sessions")),
            runtime_builder=runtime_builder,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.restore_session_calls == ["session-1"]
    assert runtime.get_current_session().set_model_calls == [
        ModelSelection(endpoint_id="test-endpoint", provider="faux", model_id="beta")
    ]
    assert print_runner.calls[0]["user_input"] == "hello world"
    assert print_runner.calls[0]["follow_up_messages"] == ()
    assert print_runner.calls[0]["output_mode"] == "json"
    assert print_runner.calls[0]["session"] is runtime.get_current_session()


def test_run_cli_accepts_explicit_endpoint_model_override(tmp_path) -> None:
    from loushang.ai.model import ModelSelection
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--mode",
                "json",
                "--session",
                "session-1",
                "--model",
                "faux:responses:beta",
                "hello",
            ],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(str(tmp_path / "sessions")),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.get_current_session().set_model_calls == [
        ModelSelection(provider="faux", endpoint_id="responses", model_id="beta")
    ]


def test_run_cli_completes_unique_provider_model_shorthand(tmp_path) -> None:
    from loushang.ai.model import ModelSelection
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--mode",
                "json",
                "--session",
                "session-1",
                "--model",
                "faux:beta",
                "hello",
            ],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(str(tmp_path / "sessions")),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.get_current_session().set_model_calls == [
        ModelSelection(
            provider="faux",
            endpoint_id="test-endpoint",
            model_id="beta",
        )
    ]


def test_apply_model_override_persists_global_default_with_endpoint() -> None:
    from loushang.ai.model import ModelSelection, parse_model_selection_reference
    from loushang.coding.interaction.model_selection import apply_model_selection
    from loushang.harness.cli import configure_agent_cli_session

    session = FakeSession("session-1")
    settings_calls: list[tuple[ModelSelection | None, str]] = []
    settings_manager = SimpleNamespace(
        set_default_model=lambda selection, *, scope="session": settings_calls.append(
            (selection, scope)
        )
    )
    args = SimpleNamespace(provider=None, model="faux:responses:beta", thinking=None)
    stderr = StringIO()

    result = asyncio.run(
        configure_agent_cli_session(
            session,
            session_name=None,
            extension_flag_values={},
            model_selection=None,
            resolve_model_selection=lambda: parse_model_selection_reference(
                args.model,
                provider=args.provider,
            ),
            thinking_level=args.thinking,
            apply_model_selection=lambda current, selection: apply_model_selection(
                current,
                selection,
                settings_manager=settings_manager,
            ),
            model_result_warning=lambda _result: None,
            stderr=stderr,
        )
    )

    selection = ModelSelection(
        provider="faux",
        endpoint_id="responses",
        model_id="beta",
    )
    assert result is None
    assert stderr.getvalue() == ""
    assert session.set_model_calls == [selection]
    assert settings_calls == [(selection, "global")]


def test_run_cli_accepts_explicit_endpoint_model_override_with_colon_endpoint(
    tmp_path,
) -> None:
    from loushang.ai.model import ModelSelection
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--mode",
                "json",
                "--session",
                "session-1",
                "--model",
                "faux:responses:cn:beta",
                "hello",
            ],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(str(tmp_path / "sessions")),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.get_current_session().set_model_calls == [
        ModelSelection(provider="faux", endpoint_id="responses:cn", model_id="beta")
    ]


def test_run_cli_dash_p_dispatches_prompt_command(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    prompt_runner = FakeRunner()
    mode_runner = FakeRunner()
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["-p", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
            mode_runner=mode_runner,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert len(prompt_runner.calls) == 1
    assert prompt_runner.calls[0]["prompt"] == "hello"
    assert prompt_runner.calls[0]["session"] is runtime.get_current_session()
    assert mode_runner.calls == []
    assert print_runner.calls == []


def test_run_cli_dash_p_with_method_prepares_prompt_and_method_id(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    _write_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    prompt_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--method", "review", "-p", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    call = prompt_runner.calls[0]
    assert call["method_id"] == "method:task:review"
    assert "Use concise review guidance." in call["prompt"]
    assert call["prompt"].endswith("User request:\n\ncheck src/app.py")


def test_run_cli_dash_p_with_fixed_method_executes_each_step(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    _write_fixed_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    prompt_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--method", "review", "-p", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert len(prompt_runner.calls) == 2
    first_call = prompt_runner.calls[0]
    second_call = prompt_runner.calls[1]
    assert first_call["method_id"] == "method:task:review"
    assert first_call["plan_id"] == "plan:method:task:review"
    assert first_call["step_id"] == "inspect"
    assert first_call["step_index"] == 0
    assert first_call["step_title"] == "Inspect current changes"
    assert first_call["planned_constraint"] == {
        "level": "reasoned",
        "can_merge": True,
        "requires_reason": True,
    }
    assert first_call["audit_policy"] == {"record": ["status", "reason"]}
    assert first_call["plan_facts"]["plan_id"] == "plan:method:task:review"
    assert first_call["plan_facts"]["method_id"] == "method:task:review"
    assert first_call["plan_facts"]["mode"] == "fixed"
    assert first_call["step_facts"]["step_id"] == "inspect"
    assert first_call["step_facts"]["title"] == "Inspect current changes"
    assert first_call["step_facts"]["step_index"] == 0
    assert "Read changed files and summarize intent." in first_call["prompt"]
    assert first_call["prompt"].endswith("User request:\n\ncheck src/app.py")
    assert second_call["method_id"] == "method:task:review"
    assert second_call["plan_id"] == "plan:method:task:review"
    assert second_call["step_id"] == "verify"
    assert second_call["step_index"] == 1
    assert second_call["step_title"] == "Run focused checks"
    assert second_call["planned_constraint"] == {
        "level": "evidence",
        "can_skip": True,
        "requires_evidence": True,
    }
    assert second_call["audit_policy"] == {"record": ["status", "reason", "evidence"]}
    assert second_call["plan_facts"]["plan_id"] == "plan:method:task:review"
    assert second_call["step_facts"]["step_id"] == "verify"
    assert second_call["step_facts"]["title"] == "Run focused checks"
    assert second_call["step_facts"]["step_index"] == 1
    assert "Run focused tests or explain why they cannot run." in second_call["prompt"]
    assert second_call["prompt"].endswith("User request:\n\ncheck src/app.py")


def test_run_cli_dash_p_with_no_method_suppresses_method(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    _write_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    prompt_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--no-method", "-p", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    call = prompt_runner.calls[0]
    assert call["prompt"] == "check src/app.py"
    assert call["method_id"] is None


def test_run_cli_dash_p_uses_method_default_from_settings(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.control import MethodSettings

    _write_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    prompt_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["-p", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(
                method_settings=MethodSettings(
                    mode="explicit", selected_method="review"
                ),
            ),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    call = prompt_runner.calls[0]
    assert call["method_id"] == "method:task:review"
    assert "Use concise review guidance." in call["prompt"]
    assert call["prompt"].endswith("User request:\n\ncheck src/app.py")


def test_run_cli_dash_p_method_flag_overrides_method_default_from_settings(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.control import MethodSettings

    _write_review_method(tmp_path)
    _write_debug_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    prompt_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--method", "debug", "-p", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(
                method_settings=MethodSettings(
                    mode="explicit", selected_method="review"
                ),
            ),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    call = prompt_runner.calls[0]
    assert call["method_id"] == "method:task:debug"
    assert "Use focused debugging guidance." in call["prompt"]
    assert "Use concise review guidance." not in call["prompt"]


def test_run_cli_dash_p_no_method_overrides_method_default_from_settings(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.control import MethodSettings

    _write_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    prompt_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--no-method", "-p", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(
                method_settings=MethodSettings(
                    mode="explicit", selected_method="review"
                ),
            ),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    call = prompt_runner.calls[0]
    assert call["prompt"] == "check src/app.py"
    assert call["method_id"] is None


def test_run_cli_dash_p_method_off_default_suppresses_method(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.control import MethodSettings

    _write_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    prompt_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["-p", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(
                method_settings=MethodSettings(mode="off", selected_method="review"),
            ),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    call = prompt_runner.calls[0]
    assert call["prompt"] == "check src/app.py"
    assert call["method_id"] is None


def test_run_cli_rejects_method_and_no_method_conflict(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    stderr = StringIO()
    prompt_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--method", "review", "--no-method", "-p", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 2

    asyncio.run(scenario())

    assert prompt_runner.calls == []
    assert "--method cannot be used with --no-method" in stderr.getvalue()


def test_run_cli_dash_p_with_missing_method_reports_error(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    stderr = StringIO()
    prompt_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--method", "missing", "-p", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert prompt_runner.calls == []
    assert "method not found: missing" in stderr.getvalue()
    assert (
        "Run 'loushang method list' to inspect available methods." in stderr.getvalue()
    )


def test_run_cli_dash_p_with_missing_method_default_reports_error(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.control import MethodSettings

    runtime = FakeRuntime(FakeSession("session-1"))
    stderr = StringIO()
    prompt_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["-p", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(
                method_settings=MethodSettings(
                    mode="explicit", selected_method="missing"
                ),
            ),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert prompt_runner.calls == []
    assert "method not found: missing" in stderr.getvalue()
    assert (
        "Run 'loushang method list' to inspect available methods." in stderr.getvalue()
    )


def test_run_cli_dash_p_with_unsupported_method_default_mode_reports_error(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.control import MethodSettings

    runtime = FakeRuntime(FakeSession("session-1"))
    stderr = StringIO()
    prompt_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["-p", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(
                method_settings=MethodSettings(mode="auto", selected_method=None),
            ),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert prompt_runner.calls == []
    assert "unsupported method policy mode: auto" in stderr.getvalue()


def test_run_cli_dash_p_passes_work_log_backend_to_prompt_command(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    runtime = FakeRuntime(FakeSession("session-1"))
    prompt_runner = FakeRunner()
    work_log_path = tmp_path / "prompt-work.jsonl"

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log", str(work_log_path), "-p", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            prompt_runner=prompt_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    event_log = prompt_runner.calls[0]["work_event_log"]
    assert isinstance(event_log, JsonlEventLogBackend)
    assert _append_work_log_marker(event_log) == work_log_path
    assert work_log_path.exists()


def test_run_cli_dash_ps_dispatches_prompt_steps_workflow(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    workflow_file = tmp_path / "workflow.json"
    workflow_file.write_text('{"steps": [{"prompt": "hello"}]}', encoding="utf-8")
    runtime = FakeRuntime(FakeSession("session-1"))
    workflow_runner = FakeRunner()
    prompt_runner = FakeRunner()
    mode_runner = FakeRunner()
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "print", "-ps", str(workflow_file)],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            workflow_runner=workflow_runner,
            prompt_runner=prompt_runner,
            mode_runner=mode_runner,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert len(workflow_runner.calls) == 1
    assert workflow_runner.calls[0]["workflow_path"] == workflow_file
    assert workflow_runner.calls[0]["session"] is runtime.get_current_session()
    assert workflow_runner.calls[0]["cwd"] == tmp_path
    assert prompt_runner.calls == []
    assert mode_runner.calls == []
    assert print_runner.calls == []


def test_run_cli_dash_ps_runs_fake_workflow_backend(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    workflow_file = tmp_path / "workflow.yaml"
    workflow_file.write_text(
        """
name: fake cli
backend: fake
steps:
  - prompt: active task
    hold: true
  - abort: {}
  - prompt: 你好
  - expect:
      events:
        - event: assistant.message
          contains: 你好
""".lstrip(),
        encoding="utf-8",
    )
    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["-ps", str(workflow_file)],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert "workflow: fake cli\n" in stdout.getvalue()
    assert "PASS\n" in stdout.getvalue()
    assert stderr.getvalue() == ""


def test_run_cli_fake_prompt_steps_skips_runtime_bootstrap(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    workflow_file = tmp_path / "workflow.yaml"
    workflow_file.write_text(
        """
name: fake cli without runtime
backend: fake
steps:
  - prompt: 你好
  - expect:
      events:
        - event: assistant.message
          contains: 你好
""".lstrip(),
        encoding="utf-8",
    )
    stdout = StringIO()
    stderr = StringIO()

    def runtime_builder(**kwargs):
        raise AssertionError("fake workflow should not build a runtime")

    async def scenario() -> None:
        exit_code = await run_cli(
            ["-ps", str(workflow_file)],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert "workflow: fake cli without runtime\n" in stdout.getvalue()
    assert "PASS\n" in stdout.getvalue()
    assert stderr.getvalue() == ""


def test_run_cli_fake_prompt_steps_directory_skips_runtime_bootstrap(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    workflows_dir = tmp_path / "workflows"
    workflows_dir.mkdir()
    (workflows_dir / "01-one.workflow.yaml").write_text(
        """
name: one
backend: fake
steps:
  - prompt: 你好
""".lstrip(),
        encoding="utf-8",
    )
    (workflows_dir / "02-two.workflow.yaml").write_text(
        """
name: two
backend: fake
steps:
  - prompt: 再见
""".lstrip(),
        encoding="utf-8",
    )
    stdout = StringIO()
    stderr = StringIO()

    def runtime_builder(**kwargs):
        raise AssertionError("fake workflow directory should not build a runtime")

    async def scenario() -> None:
        exit_code = await run_cli(
            ["-ps", str(workflows_dir)],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert "workflow: one\n" in stdout.getvalue()
    assert "workflow: two\n" in stdout.getvalue()
    assert "workflow summary: 2 passed, 0 failed\n" in stdout.getvalue()
    assert stderr.getvalue() == ""


def test_run_cli_fake_prompt_steps_json_mode_outputs_json_without_runtime(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    workflows_dir = tmp_path / "workflows"
    workflows_dir.mkdir()
    (workflows_dir / "01-one.workflow.yaml").write_text(
        """
name: one
backend: fake
steps:
  - prompt: 你好
""".lstrip(),
        encoding="utf-8",
    )
    stdout = StringIO()
    stderr = StringIO()

    def runtime_builder(**kwargs):
        raise AssertionError("fake workflow json mode should not build a runtime")

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "json", "-ps", str(workflows_dir)],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    payload = json.loads(stdout.getvalue())
    assert payload["ok"] is True
    assert payload["workflows"][0]["name"] == "one"
    assert "workflow: one" not in stdout.getvalue()
    assert stderr.getvalue() == ""


def test_run_cli_mode_print_dispatches_print_adapter(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "print", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert len(print_runner.calls) == 1
    assert print_runner.calls[0]["user_input"] == "hello"
    assert print_runner.calls[0]["output_mode"] == "text"


def test_run_cli_mode_print_with_method_prepares_prompt_and_method_id(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    _write_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--method", "review", "--mode", "print", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    call = print_runner.calls[0]
    assert call["method_id"] == "method:task:review"
    assert "Use concise review guidance." in call["user_input"]
    assert call["user_input"].endswith("User request:\n\ncheck src/app.py")
    assert call["output_mode"] == "text"


def test_run_cli_mode_print_with_fixed_method_executes_each_step(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    _write_fixed_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--method", "review", "--mode", "print", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert len(print_runner.calls) == 2
    first_call = print_runner.calls[0]
    second_call = print_runner.calls[1]
    assert first_call["method_id"] == "method:task:review"
    assert first_call["plan_id"] == "plan:method:task:review"
    assert first_call["step_id"] == "inspect"
    assert first_call["step_index"] == 0
    assert first_call["step_title"] == "Inspect current changes"
    assert first_call["planned_constraint"] == {
        "level": "reasoned",
        "can_merge": True,
        "requires_reason": True,
    }
    assert first_call["audit_policy"] == {"record": ["status", "reason"]}
    assert first_call["plan_facts"]["plan_id"] == "plan:method:task:review"
    assert first_call["plan_facts"]["method_id"] == "method:task:review"
    assert first_call["plan_facts"]["mode"] == "fixed"
    assert first_call["step_facts"]["step_id"] == "inspect"
    assert first_call["step_facts"]["title"] == "Inspect current changes"
    assert first_call["step_facts"]["step_index"] == 0
    assert "Read changed files and summarize intent." in first_call["user_input"]
    assert first_call["user_input"].endswith("User request:\n\ncheck src/app.py")
    assert first_call["output_mode"] == "text"
    assert second_call["method_id"] == "method:task:review"
    assert second_call["plan_id"] == "plan:method:task:review"
    assert second_call["step_id"] == "verify"
    assert second_call["step_index"] == 1
    assert second_call["step_title"] == "Run focused checks"
    assert second_call["planned_constraint"] == {
        "level": "evidence",
        "can_skip": True,
        "requires_evidence": True,
    }
    assert second_call["audit_policy"] == {"record": ["status", "reason", "evidence"]}
    assert second_call["plan_facts"]["plan_id"] == "plan:method:task:review"
    assert second_call["step_facts"]["step_id"] == "verify"
    assert second_call["step_facts"]["title"] == "Run focused checks"
    assert second_call["step_facts"]["step_index"] == 1
    assert (
        "Run focused tests or explain why they cannot run." in second_call["user_input"]
    )
    assert second_call["user_input"].endswith("User request:\n\ncheck src/app.py")
    assert second_call["output_mode"] == "text"


def test_run_cli_mode_print_uses_method_default_from_settings(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.control import MethodSettings

    _write_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "print", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(
                method_settings=MethodSettings(
                    mode="explicit", selected_method="review"
                ),
            ),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    call = print_runner.calls[0]
    assert call["method_id"] == "method:task:review"
    assert "Use concise review guidance." in call["user_input"]
    assert call["user_input"].endswith("User request:\n\ncheck src/app.py")
    assert call["output_mode"] == "text"


def test_run_cli_mode_print_passes_work_log_backend_to_print_adapter(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()
    work_log_path = tmp_path / "logs" / "work-events.jsonl"

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "print", "--work-log", "logs/work-events.jsonl", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    event_log = print_runner.calls[0]["work_event_log"]
    assert isinstance(event_log, JsonlEventLogBackend)
    assert _append_work_log_marker(event_log) == work_log_path
    assert work_log_path.exists()


def test_run_cli_builds_initial_prompt_from_at_file_and_text(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    notes = tmp_path / "notes.txt"
    notes.write_text("important context", encoding="utf-8")
    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            [f"@{notes.name}", "summarize"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    user_input = print_runner.calls[0]["user_input"]
    assert isinstance(user_input, str)
    assert f'<file name="{notes.resolve()}">' in user_input
    assert "important context" in user_input
    assert user_input.endswith("summarize")
    assert print_runner.calls[0]["images"] is None


def test_run_cli_at_file_uses_read_path_normalization(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    real_name = "Screenshot 2026-05-09 at 1.23.45\u202fPM.txt"
    typed_name = "Screenshot 2026-05-09 at 1.23.45 PM.txt"
    notes = tmp_path / real_name
    notes.write_text("normalized path content", encoding="utf-8")
    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            [f"@{typed_name}", "summarize"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    user_input = print_runner.calls[0]["user_input"]
    assert isinstance(user_input, str)
    assert f'<file name="{notes.resolve()}">' in user_input
    assert "normalized path content" in user_input


def test_run_cli_passes_at_image_to_initial_prompt(tmp_path) -> None:
    import base64

    from loushang.coding.cli.__main__ import run_cli

    image_path = tmp_path / "pixel.png"
    image_bytes = (
        b"\x89PNG\r\n\x1a\n"
        b"\x00\x00\x00\rIHDR"
        b"\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x02\x00\x00\x00"
        b"\x90wS\xde"
    )
    image_path.write_bytes(image_bytes)
    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            [f"@{image_path.name}", "describe"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    images = print_runner.calls[0]["images"]
    assert len(images) == 1
    assert images[0].mime_type == "image/png"
    assert images[0].data == base64.b64encode(image_bytes).decode("ascii")
    assert (
        f'<file name="{image_path.resolve()}"></file>'
        in print_runner.calls[0]["user_input"]
    )


def test_run_cli_resizes_large_at_image_and_adds_dimension_note(tmp_path) -> None:
    import base64
    from io import BytesIO

    from PIL import Image

    from loushang.coding.cli.__main__ import run_cli

    image_path = tmp_path / "wide.png"
    image = Image.new("RGB", (2100, 10), color=(255, 0, 0))
    original_buffer = BytesIO()
    image.save(original_buffer, format="PNG")
    original_bytes = original_buffer.getvalue()
    image_path.write_bytes(original_bytes)
    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            [f"@{image_path.name}", "describe"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    images = print_runner.calls[0]["images"]
    assert len(images) == 1
    assert images[0].data != base64.b64encode(original_bytes).decode("ascii")
    user_input = print_runner.calls[0]["user_input"]
    assert isinstance(user_input, str)
    assert (
        f'<file name="{image_path.resolve()}">[Image: original 2100x10, displayed at '
        in user_input
    )
    assert "Multiply coordinates" in user_input


def test_run_cli_passes_explicit_message_prompts_as_follow_ups(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["hello", "--message", "next", "--message", "final"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert print_runner.calls[0]["user_input"] == "hello"
    assert print_runner.calls[0]["follow_up_messages"] == ("next", "final")


def test_run_cli_applies_session_name_override(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--session-name", "Demo Session", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert session.set_session_name_calls == ["Demo Session"]
    assert session.session_name == "Demo Session"
    assert print_runner.calls[0]["session"] is session


def test_run_cli_reports_incomplete_model_selection(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--model", "alpha", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "Model selection requires" in stderr.getvalue()


def test_run_cli_reports_model_apply_errors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenModelSession(FakeSession):
        async def set_model(self, selection) -> None:
            raise RuntimeError("model not available")

    runtime = FakeRuntime(BrokenModelSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--provider", "faux", "--model", "missing", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "model not available" in stderr.getvalue()


def test_run_cli_reports_second_pass_parse_errors_to_provided_stderr(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-commands-format", "xml", "--list-commands"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 2

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "invalid choice" in stderr.getvalue()


def test_run_cli_dispatches_continue_by_restoring_latest_session(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    latest = Path(tmp_path / ".loushang" / "sessions" / "latest.jsonl")
    latest.parent.mkdir(parents=True, exist_ok=True)
    latest.touch()
    runtime = FakeRuntime(
        FakeSession("session-1"),
        records=[SimpleNamespace(session_file=latest)],
    )
    print_runner = FakeRunner()

    def runtime_builder(**kwargs):
        return runtime

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--continue", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    from loushang.harness.transcript import SessionQuery

    assert runtime.list_sessions_calls == 0
    assert runtime.find_session_summaries_calls == [
        SessionQuery(cwd=str(tmp_path.resolve()), sort_by="recent")
    ]
    assert runtime.restore_session_calls == [str(latest)]
    assert print_runner.calls[0]["user_input"] == "hello"


def test_run_cli_rejects_bare_resume_without_interactive_tui(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    latest = Path(tmp_path / ".loushang" / "sessions" / "latest.jsonl")
    latest.parent.mkdir(parents=True, exist_ok=True)
    latest.touch()
    runtime = FakeRuntime(
        FakeSession("session-1"),
        records=[SimpleNamespace(session_file=latest)],
    )
    print_runner = FakeRunner()
    stderr = StringIO()

    def runtime_builder(**kwargs):
        return runtime

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--resume", "--message", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
            print_runner=print_runner,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert runtime.list_sessions_calls == 0
    assert runtime.restore_session_calls == []
    assert print_runner.calls == []
    assert "requires an interactive TUI" in stderr.getvalue()


def test_run_cli_dispatches_restore_by_resume_session_reference(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    def runtime_builder(**kwargs):
        return runtime

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--resume", "abcd1234", "--message", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.list_sessions_calls == 0
    assert runtime.restore_session_calls == ["abcd1234"]
    assert print_runner.calls[0]["user_input"] == "hello"


def test_run_cli_reports_continue_without_existing_sessions(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"), records=[])
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--continue", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "No existing session found" in stderr.getvalue()


def test_run_cli_reports_continue_errors_when_list_sessions_fails(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenListSessionsRuntime(FakeRuntime):
        def find_session_summaries(self, query):
            del query
            raise RuntimeError("session listing failed")

    runtime = BrokenListSessionsRuntime(FakeSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--continue", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "session listing failed" in stderr.getvalue()


def test_run_cli_reports_continue_invalid_list_sessions_payload(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenListSessionsRuntime(FakeRuntime):
        def find_session_summaries(self, query):
            del query
            return {"sessions": []}

    runtime = BrokenListSessionsRuntime(FakeSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--continue", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "session listing returned an invalid response." in stderr.getvalue()


def test_run_cli_reports_missing_session_restore(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class MissingSessionRuntime(FakeRuntime):
        async def restore_session(self, session_id: str) -> FakeSession:
            self.restore_session_calls.append(session_id)
            raise FileNotFoundError(2, "No such file or directory", session_id)

    runtime = MissingSessionRuntime(FakeSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--session", "missing-session", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert runtime.restore_session_calls == ["missing-session"]
    assert "No such file or directory" in stderr.getvalue()


def test_run_cli_reports_missing_cwd_from_runtime(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class MissingCwdRuntime(FakeRuntime):
        async def new_session(self, *, cwd: str) -> FakeSession:
            self.new_session_calls.append(cwd)
            raise FileNotFoundError(2, "No such file or directory", cwd)

    runtime = MissingCwdRuntime(FakeSession("session-1"))
    missing_cwd = tmp_path / "missing"
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=missing_cwd,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "No such file or directory" in stderr.getvalue()
    assert str(missing_cwd.resolve()) in stderr.getvalue()


def test_run_cli_dispatches_rpc_mode_and_creates_new_session(
    tmp_path,
    monkeypatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    rpc_runner = FakeRunner()

    platform_sessions = tmp_path / "user-home" / "data" / "sessions"
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "user-home"))

    def runtime_builder(**kwargs):
        assert kwargs["session_dir"] == platform_sessions
        return runtime

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "rpc"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
            rpc_runner=rpc_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.new_session_calls == [str(tmp_path.resolve())]
    assert rpc_runner.calls[0]["runtime"] is runtime


def test_run_cli_dispatches_standard_channel_mode(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    channel_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "channel"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            channel_runner=channel_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert len(channel_runner.calls) == 1
    assert channel_runner.calls[0]["runtime"] is runtime
    assert isinstance(channel_runner.calls[0]["stdin"], StringIO)
    assert isinstance(channel_runner.calls[0]["stdout"], StringIO)
    assert isinstance(channel_runner.calls[0]["stderr"], StringIO)


def test_run_cli_default_path_uses_unified_mode_runner(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    mode_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "json", "--render-tool-events", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            mode_runner=mode_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert mode_runner.calls[0]["config"].mode == "json"
    assert mode_runner.calls[0]["config"].render_tool_events is True
    assert mode_runner.calls[0]["runtime"] is runtime
    assert mode_runner.calls[0]["session"] is runtime.get_current_session()
    assert mode_runner.calls[0]["user_input"] == "hello"


def test_run_cli_default_path_with_method_prepares_prompt_and_method_id(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    _write_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    mode_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "json", "--method", "review", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            mode_runner=mode_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    call = mode_runner.calls[0]
    assert call["method_id"] == "method:task:review"
    assert "Use concise review guidance." in call["user_input"]
    assert call["user_input"].endswith("User request:\n\ncheck src/app.py")


def test_run_cli_default_path_with_fixed_method_executes_each_step(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    _write_fixed_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    mode_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "json", "--method", "review", "check src/app.py"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            mode_runner=mode_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert len(mode_runner.calls) == 2
    first_call = mode_runner.calls[0]
    second_call = mode_runner.calls[1]
    assert first_call["config"].mode == "json"
    assert first_call["method_id"] == "method:task:review"
    assert first_call["plan_id"] == "plan:method:task:review"
    assert first_call["step_id"] == "inspect"
    assert first_call["step_index"] == 0
    assert "Read changed files and summarize intent." in first_call["user_input"]
    assert first_call["user_input"].endswith("User request:\n\ncheck src/app.py")
    assert second_call["config"].mode == "json"
    assert second_call["method_id"] == "method:task:review"
    assert second_call["plan_id"] == "plan:method:task:review"
    assert second_call["step_id"] == "verify"
    assert second_call["step_index"] == 1
    assert (
        "Run focused tests or explain why they cannot run." in second_call["user_input"]
    )
    assert second_call["user_input"].endswith("User request:\n\ncheck src/app.py")


def test_run_cli_default_path_passes_work_log_backend_to_unified_mode_runner(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    runtime = FakeRuntime(FakeSession("session-1"))
    mode_runner = FakeRunner()
    work_log_path = tmp_path / "events.jsonl"

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "json", "--work-log", str(work_log_path), "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            mode_runner=mode_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    event_log = mode_runner.calls[0]["work_event_log"]
    assert isinstance(event_log, JsonlEventLogBackend)
    assert _append_work_log_marker(event_log) == work_log_path
    assert work_log_path.exists()


def test_run_cli_work_log_inspect_outputs_text_without_runtime(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    _append_work_log_inspect_entry(
        event_log,
        sequence=1,
        kind="SubmitCodingTurn",
        entry_type="operation",
    )
    _append_work_log_inspect_entry(
        event_log,
        sequence=2,
        kind="ContentDelta",
        delivery_hint="coalesce",
    )
    stdout = StringIO()
    stderr = StringIO()

    def runtime_builder(**kwargs):
        raise AssertionError("work log inspect should not build a runtime")

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log-inspect", str(log_path)],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert [line.split("\t") for line in stdout.getvalue().splitlines()] == [
        _WORK_LOG_INSPECT_COLUMNS,
        ["1", "SubmitCodingTurn", "run-1", "session-1", "", "", "", "", "", ""],
        ["2", "ContentDelta", "run-1", "session-1", "coalesce", "", "", "", "", ""],
    ]
    assert stderr.getvalue() == ""


def test_run_cli_work_log_inspect_text_includes_method_id(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    _append_work_log_inspect_entry(
        event_log,
        sequence=1,
        kind="SubmitCodingTurn",
        entry_type="operation",
        method_id="method:task:review",
    )
    _append_work_log_inspect_entry(
        event_log,
        sequence=2,
        kind="WorkRunStarted",
        delivery_hint="immediate",
        method_id="method:task:review",
    )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log-inspect", str(log_path)],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert [line.split("\t") for line in stdout.getvalue().splitlines()] == [
        _WORK_LOG_INSPECT_COLUMNS,
        [
            "1",
            "SubmitCodingTurn",
            "run-1",
            "session-1",
            "",
            "method:task:review",
            "",
            "",
            "",
            "",
        ],
        [
            "2",
            "WorkRunStarted",
            "run-1",
            "session-1",
            "immediate",
            "method:task:review",
            "",
            "",
            "",
            "",
        ],
    ]


def test_run_cli_work_log_inspect_text_includes_plan_step_metadata(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    _append_work_log_inspect_entry(
        event_log,
        sequence=1,
        kind="SubmitCodingTurn",
        entry_type="operation",
        method_id="method:task:review",
        plan_id="plan:method:task:review",
        step_id="inspect",
        step_index=0,
        step_title="Inspect current changes",
    )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log-inspect", str(log_path)],
            stdin=StringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert [line.split("\t") for line in stdout.getvalue().splitlines()] == [
        _WORK_LOG_INSPECT_COLUMNS,
        [
            "1",
            "SubmitCodingTurn",
            "run-1",
            "session-1",
            "",
            "method:task:review",
            "plan:method:task:review",
            "inspect",
            "0",
            "Inspect current changes",
        ],
    ]


def test_run_cli_work_log_inspect_plans_outputs_plan_summary_without_runtime(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    next_sequence = _append_work_log_plan_step_entries(
        event_log,
        start_sequence=1,
        run_id="run-inspect",
        step_id="inspect",
        step_index=0,
        step_title="Inspect current changes",
        first=True,
    )
    _append_work_log_plan_step_entries(
        event_log,
        start_sequence=next_sequence,
        run_id="run-verify",
        step_id="verify",
        step_index=1,
        step_title="Run focused checks",
        last=True,
    )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log-inspect", str(log_path), "--work-log-inspect-format", "plans"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert [line.split("\t") for line in stdout.getvalue().splitlines()] == [
        [
            "type",
            "index",
            "id",
            "status",
            "run_id",
            "method_id",
            "completed_steps",
            "failed_steps",
            "current_step",
            "title",
            "deviation",
        ],
        [
            "plan",
            "",
            "plan:method:task:review",
            "completed",
            "",
            "method:task:review",
            "2/2",
            "0",
            "verify",
            "",
            "",
        ],
        [
            "step",
            "1",
            "inspect",
            "completed",
            "run-inspect",
            "method:task:review",
            "",
            "",
            "",
            "Inspect current changes",
            "",
        ],
        [
            "step",
            "2",
            "verify",
            "completed",
            "run-verify",
            "method:task:review",
            "",
            "",
            "",
            "Run focused checks",
            "",
        ],
    ]


def test_run_cli_work_log_inspect_plans_respects_run_filter(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    _append_work_log_inspect_entry(
        event_log,
        sequence=1,
        kind="WorkStepCompleted",
        run_id="run-inspect",
        method_id="method:task:review",
        plan_id="plan:method:task:review",
        step_id="inspect",
        step_index=0,
        step_title="Inspect current changes",
    )
    _append_work_log_inspect_entry(
        event_log,
        sequence=2,
        kind="WorkStepFailed",
        run_id="run-verify",
        method_id="method:task:review",
        plan_id="plan:method:task:review",
        step_id="verify",
        step_index=1,
        step_title="Run focused checks",
    )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--work-log-inspect",
                str(log_path),
                "--work-log-run",
                "run-verify",
                "--work-log-inspect-format",
                "plans",
            ],
            stdin=StringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert [line.split("\t") for line in stdout.getvalue().splitlines()] == [
        [
            "type",
            "index",
            "id",
            "status",
            "run_id",
            "method_id",
            "completed_steps",
            "failed_steps",
            "current_step",
            "title",
            "deviation",
        ],
        [
            "plan",
            "",
            "plan:method:task:review",
            "running",
            "",
            "method:task:review",
            "0/1",
            "1",
            "verify",
            "",
            "",
        ],
        [
            "step",
            "2",
            "verify",
            "failed",
            "run-verify",
            "method:task:review",
            "",
            "",
            "",
            "Run focused checks",
            "",
        ],
    ]


def test_run_cli_work_log_inspect_plans_shows_step_deviation(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    _append_work_log_inspect_entry(
        event_log,
        sequence=1,
        kind="WorkStepCompleted",
        run_id="run-inspect",
        method_id="method:task:review",
        plan_id="plan:method:task:review",
        step_id="inspect",
        step_index=0,
        step_title="Inspect current changes",
        deviation={
            "deviation_type": "adapted",
            "reason": "Only documentation files changed.",
            "policy_level": "reasoned",
            "evidence_refs": ["git-diff"],
        },
    )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log-inspect", str(log_path), "--work-log-inspect-format", "plans"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert [line.split("\t") for line in stdout.getvalue().splitlines()] == [
        [
            "type",
            "index",
            "id",
            "status",
            "run_id",
            "method_id",
            "completed_steps",
            "failed_steps",
            "current_step",
            "title",
            "deviation",
        ],
        [
            "plan",
            "",
            "plan:method:task:review",
            "running",
            "",
            "method:task:review",
            "1/1",
            "0",
            "inspect",
            "",
            "",
        ],
        [
            "step",
            "1",
            "inspect",
            "completed",
            "run-inspect",
            "method:task:review",
            "",
            "",
            "",
            "Inspect current changes",
            "adapted: Only documentation files changed.",
        ],
    ]


def test_run_cli_work_log_inspect_plans_projects_full_log_not_tail_limit(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    next_sequence = _append_work_log_plan_step_entries(
        event_log,
        start_sequence=1,
        run_id="run-inspect",
        step_id="inspect",
        step_index=0,
        step_title="Inspect current changes",
        first=True,
        last=True,
    )
    for offset in range(20):
        _append_work_log_inspect_entry(
            event_log,
            sequence=next_sequence + offset,
            kind="ContentDelta",
            run_id=f"run-tail-{offset}",
        )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log-inspect", str(log_path), "--work-log-inspect-format", "plans"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert [line.split("\t") for line in stdout.getvalue().splitlines()][1:] == [
        [
            "plan",
            "",
            "plan:method:task:review",
            "completed",
            "",
            "method:task:review",
            "1/1",
            "0",
            "inspect",
            "",
            "",
        ],
        [
            "step",
            "1",
            "inspect",
            "completed",
            "run-inspect",
            "method:task:review",
            "",
            "",
            "",
            "Inspect current changes",
            "",
        ],
    ]


def test_run_cli_work_log_inspect_plans_json_outputs_plan_projection(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    plan_facts = {
        "plan_id": "plan:method:task:review",
        "method_id": "method:task:review",
        "mode": "fixed",
    }
    step_facts = {
        "step_id": "inspect",
        "title": "Inspect current changes",
        "step_index": 0,
        "step_count": 1,
    }
    _append_work_log_plan_step_entries(
        event_log,
        start_sequence=1,
        run_id="run-inspect",
        step_id="inspect",
        step_index=0,
        step_title="Inspect current changes",
        first=True,
        last=True,
        planned_constraint={"level": "reasoned", "requires_reason": True},
        audit_policy={"record": ["status", "reason"]},
        plan_facts=plan_facts,
        step_facts=step_facts,
    )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--work-log-inspect",
                str(log_path),
                "--work-log-inspect-format",
                "plans-json",
            ],
            stdin=StringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    payload = json.loads(stdout.getvalue())
    assert payload[0]["plan_id"] == "plan:method:task:review"
    assert payload[0]["status"] == "completed"
    assert payload[0]["method_id"] == "method:task:review"
    assert payload[0]["current_step_id"] == "inspect"
    assert payload[0]["step_count"] == 1
    assert payload[0]["completed_step_count"] == 1
    assert payload[0]["failed_step_count"] == 0
    assert payload[0]["steps"][0]["step_id"] == "inspect"
    assert payload[0]["steps"][0]["status"] == "completed"
    assert payload[0]["steps"][0]["title"] == "Inspect current changes"
    assert payload[0]["steps"][0]["metadata"]["step_index"] == 0
    assert payload[0]["steps"][0]["metadata"]["planned_constraint"] == {
        "level": "reasoned",
        "requires_reason": True,
    }
    assert payload[0]["steps"][0]["metadata"]["audit_policy"] == {
        "record": ["status", "reason"]
    }
    assert payload[0]["metadata"]["plan_facts"] == plan_facts
    assert payload[0]["steps"][0]["metadata"]["step_facts"] == step_facts


def test_run_cli_work_log_inspect_plans_json_includes_step_deviation(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    _append_work_log_inspect_entry(
        event_log,
        sequence=1,
        kind="WorkStepCompleted",
        run_id="run-inspect",
        method_id="method:task:review",
        plan_id="plan:method:task:review",
        step_id="inspect",
        step_index=0,
        step_title="Inspect current changes",
        deviation={
            "deviation_type": "adapted",
            "reason": "Only documentation files changed.",
            "policy_level": "reasoned",
            "evidence_refs": ["git-diff"],
        },
    )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--work-log-inspect",
                str(log_path),
                "--work-log-inspect-format",
                "plans-json",
            ],
            stdin=StringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    deviation = json.loads(stdout.getvalue())[0]["steps"][0]["deviation"]
    assert deviation == {
        "step_id": "inspect",
        "deviation_type": "adapted",
        "reason": "Only documentation files changed.",
        "policy_level": "reasoned",
        "evidence_refs": ["git-diff"],
        "approval_ref": None,
        "risk": None,
        "outcome": None,
        "metadata": {},
    }


def test_run_cli_work_log_inspect_outputs_json_without_runtime(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    _append_work_log_inspect_entry(
        event_log,
        sequence=3,
        kind="TurnCompleted",
        delivery_hint="immediate",
    )
    stdout = StringIO()

    def runtime_builder(**kwargs):
        raise AssertionError("work log inspect should not build a runtime")

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log-inspect", str(log_path), "--work-log-inspect-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=runtime_builder,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "entry_id": "entry-3",
            "entry_type": "event",
            "sequence": 3,
            "kind": "TurnCompleted",
            "run_id": "run-1",
            "session_id": "session-1",
            "operation_id": "operation-run-1",
            "event_id": "event-3",
            "delivery_hint": "immediate",
        }
    ]


def test_run_cli_work_log_inspect_json_includes_method_id_when_present(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    _append_work_log_inspect_entry(
        event_log,
        sequence=3,
        kind="WorkRunCompleted",
        delivery_hint="immediate",
        method_id="method:task:review",
    )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log-inspect", str(log_path), "--work-log-inspect-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue())[0]["method_id"] == "method:task:review"


def test_run_cli_work_log_inspect_json_includes_plan_step_metadata(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    _append_work_log_inspect_entry(
        event_log,
        sequence=3,
        kind="WorkRunStarted",
        delivery_hint="immediate",
        method_id="method:task:review",
        plan_id="plan:method:task:review",
        step_id="inspect",
        step_index=0,
        step_title="Inspect current changes",
    )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log-inspect", str(log_path), "--work-log-inspect-format", "json"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    summary = json.loads(stdout.getvalue())[0]
    assert summary["method_id"] == "method:task:review"
    assert summary["plan_id"] == "plan:method:task:review"
    assert summary["step_id"] == "inspect"
    assert summary["step_index"] == 0
    assert summary["step_title"] == "Inspect current changes"


def test_run_cli_work_log_inspect_json_includes_tool_approval_audit_metadata(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    _append_work_log_inspect_entry(
        event_log,
        sequence=3,
        kind="ToolApprovalResolved",
        delivery_hint="immediate",
        extra_payload={
            "tool_call_id": "tool-1",
            "tool_name": "write",
            "action_id": "approval-1",
            "approval_decision": "allow",
            "policy_code": "tool_requires_approval",
            "policy_reason": "Tool write requires approval",
            "argument_keys": ["content", "path"],
            "path": "/repo/approved.txt",
        },
    )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log-inspect", str(log_path), "--work-log-inspect-format", "json"],
            stdin=StringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    summary = json.loads(stdout.getvalue())[0]
    assert summary["tool_call_id"] == "tool-1"
    assert summary["tool_name"] == "write"
    assert summary["action_id"] == "approval-1"
    assert summary["approval_decision"] == "allow"
    assert summary["policy_code"] == "tool_requires_approval"
    assert summary["policy_reason"] == "Tool write requires approval"
    assert summary["argument_keys"] == ["content", "path"]
    assert summary["path"] == "/repo/approved.txt"


def test_run_cli_work_log_inspect_filters_by_run(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.work import JsonlEventLogBackend

    log_path = tmp_path / "events.jsonl"
    event_log = JsonlEventLogBackend(log_path)
    _append_work_log_inspect_entry(
        event_log, sequence=1, kind="ContentDelta", run_id="run-1"
    )
    _append_work_log_inspect_entry(
        event_log,
        sequence=2,
        kind="ApprovalRequested",
        run_id="run-2",
        delivery_hint="immediate",
    )
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--work-log-inspect", str(log_path), "--work-log-run", "run-2"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (_ for _ in ()).throw(
                AssertionError("runtime should not start")
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert [line.split("\t") for line in stdout.getvalue().splitlines()] == [
        _WORK_LOG_INSPECT_COLUMNS,
        [
            "2",
            "ApprovalRequested",
            "run-2",
            "session-1",
            "immediate",
            "",
            "",
            "",
            "",
            "",
        ],
    ]


def test_run_cli_default_rpc_path_uses_unified_mode_runner(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    mode_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "rpc"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            mode_runner=mode_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert mode_runner.calls[0]["config"].mode == "rpc"
    assert mode_runner.calls[0]["runtime"] is runtime
    assert mode_runner.calls[0]["session"] is runtime.get_current_session()
    assert mode_runner.calls[0]["user_input"] is None


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (
            ["--tui", "--work-log", "events.jsonl"],
            "--work-log is not supported in TUI mode",
        ),
        (
            ["--mode", "rpc", "--work-log", "events.jsonl"],
            "--work-log is not supported in RPC mode",
        ),
        (
            ["--mode", "channel", "--work-log", "events.jsonl"],
            "--work-log is not supported in Channel mode",
        ),
        (
            ["--work-log", "events.jsonl", "--prompt-steps", "workflow.json"],
            "--work-log is not supported with --prompt-steps",
        ),
    ],
)
def test_run_cli_rejects_work_log_on_unsupported_paths(tmp_path, argv, message) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            argv,
            stdin=TtyStringIO(""),
            stdout=TtyStringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            mode_runner=FakeRunner(),
            prompt_runner=FakeRunner(),
            rpc_runner=FakeRunner(),
            tui_runner=FakeRunner(),
        )
        assert exit_code == 2

    asyncio.run(scenario())

    assert message in stderr.getvalue()


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (
            ["--mode", "channel", "--tui"],
            "--tui is not supported in Channel mode",
        ),
        (
            ["--mode", "channel", "--prompt", "inspect"],
            "--prompt is not supported in Channel mode",
        ),
        (
            ["--mode", "channel", "--prompt-steps", "workflow.json"],
            "--prompt-steps is not supported in Channel mode",
        ),
        (
            ["--mode", "channel", "inspect"],
            "positional messages are not supported in Channel mode",
        ),
        (
            ["--mode", "channel", "@notes.txt"],
            "@file arguments are not supported in Channel mode",
        ),
        (
            ["--mode", "channel", "--render-tool-events"],
            "--render-tool-events is not supported in Channel mode",
        ),
    ],
)
def test_run_cli_rejects_non_protocol_channel_inputs(tmp_path, argv, message) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    stderr = StringIO()

    exit_code = asyncio.run(
        run_cli(
            argv,
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            channel_runner=FakeRunner(),
        )
    )

    assert exit_code == 2
    assert message in stderr.getvalue()


@pytest.mark.parametrize(
    ("argv", "stdin", "stdout"),
    [
        (["--method", "review", "--mode", "rpc"], StringIO(""), StringIO()),
        (["--method", "review", "--tui"], TtyStringIO(""), TtyStringIO()),
    ],
)
def test_run_cli_rejects_method_on_unsupported_interactive_paths(
    tmp_path, argv, stdin, stdout
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    _write_review_method(tmp_path)
    runtime = FakeRuntime(FakeSession("session-1"))
    stderr = StringIO()
    prompt_runner = FakeRunner()
    mode_runner = FakeRunner()
    rpc_runner = FakeRunner()
    tui_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            argv,
            stdin=stdin,
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            mode_runner=mode_runner,
            prompt_runner=prompt_runner,
            rpc_runner=rpc_runner,
            tui_runner=tui_runner,
        )
        assert exit_code == 2

    asyncio.run(scenario())

    assert "--method is not supported" in stderr.getvalue()
    assert prompt_runner.calls == []
    assert mode_runner.calls == []
    assert rpc_runner.calls == []
    assert tui_runner.calls == []


def test_run_cli_dispatches_tui_mode(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    tui_runner = FakeRunner()
    stdout = StringIO()
    stderr = StringIO()

    exit_code = asyncio.run(
        run_cli(
            ["--tui", "--verbose"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=tui_runner,
        )
    )

    assert exit_code == 0
    assert len(tui_runner.calls) == 1
    assert tui_runner.calls[0]["runtime"] is runtime
    assert tui_runner.calls[0]["session"] is runtime.get_current_session()
    assert tui_runner.calls[0]["stdout"] is stdout
    assert tui_runner.calls[0]["stderr"] is stderr
    assert tui_runner.calls[0]["verbose"] is True


def test_run_cli_defaults_to_tui_for_interactive_bare_startup(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    tui_runner = FakeRunner()
    print_runner = FakeRunner()
    stdout = TtyStringIO()
    stderr = StringIO()

    exit_code = asyncio.run(
        run_cli(
            [],
            stdin=TtyStringIO(),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=tui_runner,
            print_runner=print_runner,
        )
    )

    assert exit_code == 0
    assert len(tui_runner.calls) == 1
    assert tui_runner.calls[0]["runtime"] is runtime
    assert tui_runner.calls[0]["session"] is runtime.get_current_session()
    assert print_runner.calls == []
    assert "prompt is required" not in stderr.getvalue()


@pytest.mark.parametrize(
    ("argv", "expected_restore"),
    [
        (["--resume", "abcd1234"], "abcd1234"),
        (["--continue"], "/tmp/latest-session.jsonl"),
    ],
)
def test_run_cli_defaults_to_tui_for_interactive_resume_flows(
    tmp_path, argv, expected_restore
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    latest_session = SimpleNamespace(session_file=Path("/tmp/latest-session.jsonl"))
    runtime = FakeRuntime(FakeSession("session-1"), records=[latest_session])
    tui_runner = FakeRunner()
    print_runner = FakeRunner()

    exit_code = asyncio.run(
        run_cli(
            argv,
            stdin=TtyStringIO(),
            stdout=TtyStringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=tui_runner,
            print_runner=print_runner,
        )
    )

    assert exit_code == 0
    assert runtime.restore_session_calls == [expected_restore]
    assert len(tui_runner.calls) == 1
    assert print_runner.calls == []


def test_run_cli_bare_resume_cancels_before_creating_placeholder_session(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("placeholder"))
    tui_runner = FakeRunner()
    picker_calls: list[dict[str, object]] = []

    async def cancel_picker(**kwargs):
        picker_calls.append(kwargs)
        return None

    exit_code = asyncio.run(
        run_cli(
            ["--resume"],
            stdin=TtyStringIO(),
            stdout=TtyStringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=tui_runner,
            continuity_runner=cancel_picker,
        )
    )

    assert exit_code == 0
    assert len(picker_calls) == 1
    assert runtime.restore_session_calls == []
    assert tui_runner.calls == []


def test_run_cli_bare_resume_can_request_user_global_session_listing(
    tmp_path,
    monkeypatch,
) -> None:
    from loushang.coding.cli import application as cli_main

    runtime = FakeRuntime(FakeSession("placeholder"))
    bindings: list[dict[str, object]] = []

    class _Reference:
        def release(self) -> None:
            return None

    class _Hub:
        def reference(self):
            return _Reference()

    class _Composition:
        hub = _Hub()

        async def dispose(self) -> None:
            return None

    async def bind(_runtime, **kwargs):
        bindings.append(kwargs)
        return _Composition()

    async def cancel_picker(**_kwargs):
        return None

    monkeypatch.setattr(cli_main, "bind_coding_configured_continuity", bind)

    exit_code = asyncio.run(
        cli_main.run_cli(
            ["--resume", "--all-sessions"],
            stdin=TtyStringIO(),
            stdout=TtyStringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=FakeRunner(),
            continuity_runner=cancel_picker,
        )
    )

    assert exit_code == 0
    assert len(bindings) == 1
    assert bindings[0]["cwd"] == tmp_path.resolve()
    assert bindings[0]["all_sessions"] is True
    assert isinstance(bindings[0]["session_dir"], Path)


def test_run_cli_bare_resume_awaits_configured_continuity_composition(
    tmp_path,
    monkeypatch,
) -> None:
    from loushang.coding.cli import application as cli_main

    runtime = FakeRuntime(FakeSession("placeholder"))
    services = _fake_services(plugin_sources=("plugins/continuity",))
    bindings: list[dict[str, object]] = []

    class _Reference:
        def release(self) -> None:
            return None

    class _Hub:
        def reference(self):
            return _Reference()

    class _Composition:
        hub = _Hub()

        async def dispose(self) -> None:
            return None

    async def bind_configured(_runtime, **kwargs):
        bindings.append(kwargs)
        return _Composition()

    async def cancel_picker(**_kwargs):
        return None

    monkeypatch.setattr(
        cli_main,
        "bind_coding_configured_continuity",
        bind_configured,
    )
    exit_code = asyncio.run(
        cli_main.run_cli(
            ["--resume"],
            stdin=TtyStringIO(),
            stdout=TtyStringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=FakeRunner(),
            continuity_runner=cancel_picker,
        )
    )

    assert exit_code == 0
    assert len(bindings) == 1
    assert bindings[0]["settings_manager"] is services.settings_manager
    assert bindings[0]["cwd"] == tmp_path.resolve()
    assert bindings[0]["all_sessions"] is False
    assert bindings[0]["diagnostics_service"] is services.diagnostics_service
    assert isinstance(bindings[0]["session_dir"], Path)


def test_run_cli_bare_resume_retries_partial_continuity_cleanup_on_bind_failure(
    tmp_path,
    monkeypatch,
) -> None:
    from loushang.coding.cli import application as cli_main
    from loushang.coding.composition.continuity import (
        CodingContinuityBootstrapError,
    )

    runtime = FakeRuntime(FakeSession("placeholder"))
    cleanup_calls: list[object] = []

    async def fail_after_partial_bind(_runtime, **_kwargs):
        raise CodingContinuityBootstrapError(
            code="coding_continuity_binding_cleanup_retryable"
        )

    async def retry_cleanup(bound_runtime):
        cleanup_calls.append(bound_runtime)

    monkeypatch.setattr(
        cli_main,
        "bind_coding_configured_continuity",
        fail_after_partial_bind,
    )
    monkeypatch.setattr(cli_main, "shutdown_coding_continuity", retry_cleanup)
    stderr = StringIO()

    exit_code = asyncio.run(
        cli_main.run_cli(
            ["--resume"],
            stdin=TtyStringIO(),
            stdout=TtyStringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=FakeRunner(),
        )
    )

    assert exit_code == 1
    assert cleanup_calls == [runtime]
    assert runtime.restore_session_calls == []


def test_run_cli_bare_resume_activates_selection_before_starting_main_tui(
    tmp_path,
    monkeypatch,
) -> None:
    from loushang.coding.cli import application as cli_main
    from loushang.harness.continuity import (
        CallbackPreparedActivationLease,
        ContinuityTarget,
    )
    from loushang.harnesstui.continuity import ContinuityPickerSelection

    runtime = FakeRuntime(FakeSession("selected"))
    tui_runner = FakeRunner()
    target = ContinuityTarget(
        provider_id="coding.sessions",
        opaque_id="picked-session",
        revision="7",
    )

    class _Hub:
        async def prepare(self, selected_target):
            assert selected_target == target
            return CallbackPreparedActivationLease(
                target=target,
                disposition="in_place",
                consume=lambda: runtime.restore_session_operation("picked-session"),
            )

        def reference(self):
            hub = self

            class _Reference:
                async def prepare(self, selected_target):
                    return await hub.prepare(selected_target)

                def release(self) -> None:
                    return None

            return _Reference()

    class _Composition:
        hub = _Hub()

        async def dispose(self) -> None:
            return None

    async def select_and_activate(**kwargs):
        result = await kwargs["activate"](target)
        return ContinuityPickerSelection(target=target, activation_result=result)

    async def bind_configured(_runtime, **_kwargs):
        return _Composition()

    monkeypatch.setattr(
        cli_main,
        "bind_coding_configured_continuity",
        bind_configured,
    )

    exit_code = asyncio.run(
        cli_main.run_cli(
            ["--resume"],
            stdin=TtyStringIO(),
            stdout=TtyStringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=tui_runner,
            continuity_runner=select_and_activate,
        )
    )

    assert exit_code == 0
    assert runtime.restore_session_calls == ["picked-session"]
    assert len(tui_runner.calls) == 1
    assert tui_runner.calls[0]["session"] is runtime.get_current_session()


def test_run_cli_bare_resume_rejects_noninteractive_channel_before_resolution(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("unresolved"))
    stderr = StringIO()
    tui_runner = FakeRunner()

    exit_code = asyncio.run(
        run_cli(
            ["--resume"],
            stdin=StringIO(),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=tui_runner,
        )
    )

    assert exit_code == 1
    assert "requires an interactive TUI" in stderr.getvalue()
    assert runtime.restore_session_calls == []
    assert tui_runner.calls == []


def test_run_cli_no_tui_keeps_interactive_bare_startup_in_text_mode(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    stderr = StringIO()

    exit_code = asyncio.run(
        run_cli(
            ["--no-tui"],
            stdin=TtyStringIO(),
            stdout=TtyStringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
            tui_runner=FakeRunner(),
        )
    )

    assert exit_code == 2
    assert "prompt is required" in stderr.getvalue()


def test_run_cli_keeps_interactive_positional_prompt_out_of_default_tui(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    tui_runner = FakeRunner()
    print_runner = FakeRunner()

    exit_code = asyncio.run(
        run_cli(
            ["hello", "world"],
            stdin=TtyStringIO(),
            stdout=TtyStringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=tui_runner,
            print_runner=print_runner,
        )
    )

    assert exit_code == 0
    assert tui_runner.calls == []
    assert print_runner.calls[0]["user_input"] == "hello world"


def test_run_cli_keeps_piped_stdin_out_of_default_tui(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    tui_runner = FakeRunner()
    print_runner = FakeRunner()

    exit_code = asyncio.run(
        run_cli(
            [],
            stdin=StringIO("hello from pipe\n"),
            stdout=TtyStringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=tui_runner,
            print_runner=print_runner,
        )
    )

    assert exit_code == 0
    assert tui_runner.calls == []
    assert print_runner.calls[0]["user_input"] == "hello from pipe"


def test_run_cli_keeps_machine_readable_mode_out_of_default_tui(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    tui_runner = FakeRunner()
    print_runner = FakeRunner()

    exit_code = asyncio.run(
        run_cli(
            ["--mode", "json", "hello"],
            stdin=TtyStringIO(),
            stdout=TtyStringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=tui_runner,
            print_runner=print_runner,
        )
    )

    assert exit_code == 0
    assert tui_runner.calls == []
    assert print_runner.calls[0]["output_mode"] == "json"


def test_run_cli_keeps_list_commands_out_of_default_tui(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    session.set_commands([{"name": "review", "description": "Run review"}])
    runtime = FakeRuntime(session)
    tui_runner = FakeRunner()
    stdout = TtyStringIO()

    exit_code = asyncio.run(
        run_cli(
            ["--list-commands"],
            stdin=TtyStringIO(),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=tui_runner,
        )
    )

    assert exit_code == 0
    assert tui_runner.calls == []
    assert "review" in stdout.getvalue()


def test_run_cli_real_default_lists_owner_published_commands_on_first_start(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    stdout = StringIO()
    stderr = StringIO()

    exit_code = asyncio.run(
        run_cli(
            ["--list-commands", "--no-session"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=project,
        )
    )

    assert exit_code == 0
    command_names = {line.split("\t", 1)[0] for line in stdout.getvalue().splitlines()}
    assert {"branch", "session", "tools"}.issubset(command_names)
    assert "failed to prepare" not in stderr.getvalue().lower()


def test_run_cli_configures_observability_for_tui_debug_trace(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.foundation.observability import get_log
    from loushang.foundation.observability._router import reset_observability

    reset_observability()
    runtime = FakeRuntime(FakeSession("session-1"))
    debug_path = tmp_path / "debug.log"
    trace_path = tmp_path / "trace.jsonl"

    class EmittingRunner(FakeRunner):
        async def __call__(self, **kwargs):
            self.calls.append(kwargs)
            get_log("loushang.tests.cli").debug_event("tui", "cli.runner", ok=True)
            return self.exit_code

    tui_runner = EmittingRunner()

    exit_code = asyncio.run(
        run_cli(
            [
                "--tui",
                "--debug=tui",
                "--debug-file",
                str(debug_path),
                "--trace=tui",
                "--trace-file",
                str(trace_path),
            ],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            tui_runner=tui_runner,
        )
    )

    reset_observability()
    assert exit_code == 0
    assert "DEBUG_EVENT tui cli.runner" in debug_path.read_text(encoding="utf-8")

    record = json.loads(trace_path.read_text(encoding="utf-8").splitlines()[0])
    assert record["kind"] == "debug_event"
    assert record["scope"] == "tui"
    assert record["name"] == "cli.runner"
    assert record["session_id"] == "session-1"
    assert record["cwd"] == str(tmp_path.resolve())
    assert record["mode"] == "tui"
    assert record["data"] == {"ok": True}


def test_run_cli_rejects_at_file_args_in_rpc_mode(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    (tmp_path / "notes.txt").write_text("context", encoding="utf-8")
    runtime = FakeRuntime(FakeSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--mode", "rpc", "@notes.txt"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            rpc_runner=FakeRunner(),
        )
        assert exit_code == 2

    asyncio.run(scenario())

    assert "@file arguments are not supported in RPC mode" in stderr.getvalue()


def test_run_cli_uses_piped_stdin_when_prompt_is_missing(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            [],
            stdin=StringIO("prompt from stdin"),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert print_runner.calls[0]["user_input"] == "prompt from stdin"
    assert print_runner.calls[0]["output_mode"] == "text"


def test_run_cli_lists_models_and_returns_early(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class ModelSession(FakeSession):
        def get_available_models(self):
            self.get_available_models_calls += 1
            return [
                type(
                    "ModelSelection",
                    (),
                    {
                        "provider": "anthropic",
                        "endpoint_id": "anthropic-messages",
                        "model_id": "claude-3-opus",
                    },
                ),
                type(
                    "ModelSelection",
                    (),
                    {
                        "provider": "google",
                        "endpoint_id": "generate-content",
                        "model_id": "gemini-2.0",
                    },
                ),
                type(
                    "ModelSelection",
                    (),
                    {
                        "provider": "anthropic",
                        "endpoint_id": "anthropic-messages",
                        "model_id": "claude-3-haiku",
                    },
                ),
            ]

    runtime = FakeRuntime(ModelSession("session-1"))
    runtime_args = []
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-models", "anthropic"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (
                runtime_args.append(kwargs["args"]) or runtime
            ),
            print_runner=FakeRunner(),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime_args[0].no_session is True
    assert runtime.get_current_session().get_available_models_calls == 1
    assert stdout.getvalue() == (
        "anthropic:anthropic-messages:claude-3-haiku\n"
        "anthropic:anthropic-messages:claude-3-opus\n"
    )
    assert "prompt is required" not in stderr.getvalue()


def test_run_cli_lists_models_as_json(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class ModelSession(FakeSession):
        def get_available_models(self):
            self.get_available_models_calls += 1
            return [
                type(
                    "ModelSelection",
                    (),
                    {
                        "provider": "anthropic",
                        "endpoint_id": "anthropic-messages",
                        "model_id": "claude-3-opus",
                    },
                ),
                type(
                    "ModelSelection",
                    (),
                    {
                        "provider": "google",
                        "endpoint_id": "generate-content",
                        "model_id": "gemini-2.0",
                    },
                ),
                type(
                    "ModelSelection",
                    (),
                    {
                        "provider": "anthropic",
                        "endpoint_id": "anthropic-messages",
                        "model_id": "claude-3-haiku",
                    },
                ),
            ]

    runtime = FakeRuntime(ModelSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-models", "anthropic", "--list-models-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "provider": "anthropic",
            "endpoint_id": "anthropic-messages",
            "model_id": "claude-3-haiku",
            "id": "anthropic:anthropic-messages:claude-3-haiku",
        },
        {
            "provider": "anthropic",
            "endpoint_id": "anthropic-messages",
            "model_id": "claude-3-opus",
            "id": "anthropic:anthropic-messages:claude-3-opus",
        },
    ]
    assert stderr.getvalue() == ""


def test_run_cli_lists_model_metadata_when_session_exposes_details(tmp_path) -> None:
    from loushang.ai.model import Capabilities, Model
    from loushang.coding.cli.__main__ import run_cli

    class ModelSession(FakeSession):
        def get_available_model_details(self):
            return [
                Model(
                    id="claude-3-opus",
                    provider="anthropic",
                    endpoint="anthropic-messages",
                    capabilities=Capabilities(
                        reasoning=True,
                        input=("text", "image"),
                        context_window=200000,
                        max_tokens=8192,
                    ),
                ),
                Model(
                    id="gpt-5-mini",
                    provider="openai",
                    endpoint="responses",
                    capabilities=Capabilities(
                        reasoning=False,
                        input=("text",),
                        context_window=128000,
                        max_tokens=4096,
                    ),
                ),
            ]

    runtime = FakeRuntime(ModelSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-models", "opus"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == (
        "provider   endpoint            model          context  max-out  thinking  images\n"
        "anthropic  anthropic-messages  claude-3-opus  200K     8192     yes       yes\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_lists_model_metadata_as_json(tmp_path) -> None:
    from loushang.ai.model import Capabilities, Model
    from loushang.coding.cli.__main__ import run_cli

    class ModelSession(FakeSession):
        def get_available_model_details(self):
            return [
                Model(
                    id="kimi-k2.5",
                    provider="moonshot",
                    endpoint="anthropic-messages",
                    capabilities=Capabilities(
                        reasoning=True,
                        input=("text",),
                        context_window=256000,
                        max_tokens=16384,
                    ),
                )
            ]

    runtime = FakeRuntime(ModelSession("session-1"))
    stdout = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-models", "--list-models-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "provider": "moonshot",
            "endpoint_id": "anthropic-messages",
            "model_id": "kimi-k2.5",
            "id": "moonshot:anthropic-messages:kimi-k2.5",
            "context_window": 256000,
            "max_tokens": 16384,
            "supports_thinking": True,
            "supports_images": False,
        }
    ]


def test_run_cli_lists_models_deduplicates_provider_model_pairs(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class ModelSession(FakeSession):
        def get_available_models(self):
            self.get_available_models_calls += 1
            return [
                type(
                    "ModelSelection",
                    (),
                    {
                        "provider": "moonshot",
                        "endpoint_id": "anthropic-messages",
                        "model_id": "kimi-k2.5",
                    },
                ),
                type(
                    "ModelSelection",
                    (),
                    {
                        "provider": "moonshot",
                        "endpoint_id": "anthropic-messages",
                        "model_id": "kimi-k2.5",
                    },
                ),
                type(
                    "ModelSelection",
                    (),
                    {
                        "provider": "openai",
                        "endpoint_id": "responses",
                        "model_id": "gpt-5",
                    },
                ),
            ]

    runtime = FakeRuntime(ModelSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-models"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == (
        "moonshot:anthropic-messages:kimi-k2.5\nopenai:responses:gpt-5\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_reports_list_models_errors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenModelSession(FakeSession):
        def get_available_models(self):
            raise RuntimeError("model listing failed")

    runtime = FakeRuntime(BrokenModelSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-models"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "model listing failed" in stderr.getvalue()


def test_run_cli_reports_list_models_unexpected_errors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenModelSession(FakeSession):
        def get_available_models(self):
            raise TypeError("model listing type error")

    runtime = FakeRuntime(BrokenModelSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-models"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "model listing type error" in stderr.getvalue()


def test_run_cli_reports_list_models_invalid_payload(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class InvalidModelSession(FakeSession):
        def get_available_models(self):
            return {"providers": []}

    runtime = FakeRuntime(InvalidModelSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-models"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=FakeRunner(),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "model listing returned an invalid response." in stderr.getvalue()


def test_run_cli_list_models_query_ignores_invalid_model_entries(tmp_path) -> None:
    from types import SimpleNamespace

    from loushang.coding.cli.__main__ import run_cli

    class WeirdModelSession(FakeSession):
        def get_available_models(self):
            return [
                SimpleNamespace(provider=123, model_id="legacy"),
                SimpleNamespace(
                    provider="openai", endpoint_id="responses", model_id="gpt-5"
                ),
                SimpleNamespace(provider="moonshot", model_id=None),
            ]

    runtime = FakeRuntime(WeirdModelSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-models", "gpt"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == "openai:responses:gpt-5\n"
    assert stderr.getvalue() == ""


def test_run_cli_list_models_query_ignores_raising_model_attributes(tmp_path) -> None:
    from types import SimpleNamespace

    from loushang.coding.cli.__main__ import run_cli

    class BadProvider:
        @property
        def provider(self):
            raise RuntimeError("provider unavailable")

        @property
        def model_id(self):
            return "alpha"

    class RaisingModelSession(FakeSession):
        def get_available_models(self):
            return [
                BadProvider(),
                SimpleNamespace(
                    provider="openai", endpoint_id="responses", model_id="gpt-5"
                ),
            ]

    runtime = FakeRuntime(RaisingModelSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-models", "gpt"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == "openai:responses:gpt-5\n"
    assert stderr.getvalue() == ""


def test_run_cli_list_models_text_mode_uses_normalized_entries(tmp_path) -> None:
    from types import SimpleNamespace

    from loushang.coding.cli.__main__ import run_cli

    class FlakyModel:
        def __init__(self) -> None:
            self._provider_calls = 0

        @property
        def provider(self) -> str:
            self._provider_calls += 1
            if self._provider_calls >= 2:
                raise RuntimeError("provider unavailable on repeated access")
            return "openai"

        @property
        def model_id(self) -> str:
            return "gpt-5"

        @property
        def endpoint_id(self) -> str:
            return "responses"

    class MixedModelSession(FakeSession):
        def get_available_models(self):
            return [
                FlakyModel(),
                SimpleNamespace(
                    provider="anthropic",
                    endpoint_id="anthropic-messages",
                    model_id="claude-3-haiku",
                ),
            ]

    runtime = FakeRuntime(MixedModelSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-models"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == "anthropic:anthropic-messages:claude-3-haiku\n"
    assert stderr.getvalue() == ""


def test_run_cli_lists_commands_and_returns_early(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    runtime.get_current_session().set_commands(
        [
            {
                "name": "deploy",
                "description": "Deploy project",
                "source": "extension",
                "source_info": {"path": "/tmp/project/extensions/deploy.py"},
            },
            {
                "name": "plan",
                "description": "Run plan",
                "source": "prompt",
                "source_info": {"path": "/tmp/project/prompts/plan.md"},
            },
        ]
    )
    runtime_args = []
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-commands"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (
                runtime_args.append(kwargs["args"]) or runtime
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime_args[0].no_session is True
    assert runtime.get_current_session().list_commands_calls == 1
    assert stdout.getvalue() == (
        "deploy\textension\t/tmp/project/extensions/deploy.py\tDeploy project\n"
        "plan\tprompt\t/tmp/project/prompts/plan.md\tRun plan\n"
    )
    assert "prompt is required" not in stderr.getvalue()


def test_run_cli_lists_command_descriptors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    runtime.get_current_session().set_commands(
        [
            {
                "name": "deploy",
                "description": "Deploy project",
                "source": "extension",
                "source_info": {"path": "/tmp/project/extensions/deploy.py"},
            },
            {
                "name": "plan",
                "description": "Run plan",
                "source": "prompt",
                "source_info": {"path": "/tmp/project/prompts/plan.md"},
            },
            {
                "name": "legacy",
                "description": None,
                "source": "skill",
                "source_info": {"path": "/tmp/project/skills/legacy.md"},
            },
        ]
    )
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-commands"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == (
        "deploy\textension\t/tmp/project/extensions/deploy.py\tDeploy project\n"
        "plan\tprompt\t/tmp/project/prompts/plan.md\tRun plan\n"
        "legacy\tskill\t/tmp/project/skills/legacy.md\t\n"
    )
    assert "prompt is required" not in stderr.getvalue()


def test_run_cli_lists_commands_skips_items_raising_normalization(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BadCommand:
        @property
        def name(self):
            raise RuntimeError("bad command")

    runtime = FakeRuntime(FakeSession("session-1"))
    runtime.get_current_session().commands_payload = [
        SimpleNamespace(
            name="good",
            description="Keep",
            source="extension",
            source_info=SimpleNamespace(path="/tmp/project/extensions/good.py"),
        ),
        BadCommand(),
        123,
    ]
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-commands", "--list-commands-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "name": "good",
            "description": "Keep",
            "source": "extension",
            "source_info": {"path": "/tmp/project/extensions/good.py"},
        }
    ]
    assert stderr.getvalue() == ""


def test_run_cli_lists_commands_as_json(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    runtime.get_current_session().set_commands(
        [
            {
                "name": "deploy",
                "description": "Deploy project",
                "source": "extension",
                "source_info": {"path": "/tmp/project/extensions/deploy.py"},
            },
            {
                "name": "plan",
                "description": None,
                "source": "prompt",
                "argument_hint": "[topic]",
                "source_info": {"path": "/tmp/project/prompts/plan.md"},
            },
        ]
    )
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-commands", "--list-commands-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "name": "deploy",
            "description": "Deploy project",
            "source": "extension",
            "source_info": {"path": "/tmp/project/extensions/deploy.py"},
        },
        {
            "name": "plan",
            "description": "",
            "source": "prompt",
            "argument_hint": "[topic]",
            "source_info": {"path": "/tmp/project/prompts/plan.md"},
        },
    ]
    assert stderr.getvalue() == ""


def test_run_cli_lists_diagnostics_as_json(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.harness.diagnostics import DiagnosticRecord

    session = FakeSession("session-1")
    session.set_diagnostics(
        [
            DiagnosticRecord(
                type="warning",
                code="model_auth_unresolved",
                message="Provider demo has no configured API key.",
                phase="startup",
                source="model",
                timestamp="2026-05-01T00:00:00Z",
                session_id="session-1",
                source_path=Path("/tmp/project/.loushang/settings.json"),
                details={"provider": "demo"},
                fingerprint="fp-1",
                occurrence_count=2,
            )
        ]
    )
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-diagnostics", "--list-diagnostics-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "type": "warning",
            "code": "model_auth_unresolved",
            "message": "Provider demo has no configured API key.",
            "phase": "startup",
            "source": "model",
            "timestamp": "2026-05-01T00:00:00Z",
            "details": {"provider": "demo"},
            "occurrenceCount": 2,
            "sessionId": "session-1",
            "sourcePath": "/tmp/project/.loushang/settings.json",
            "fingerprint": "fp-1",
        }
    ]
    assert stderr.getvalue() == ""


def test_run_cli_lists_diagnostics_as_tsv_and_returns_early(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.harness.diagnostics import DiagnosticRecord

    session = FakeSession("session-1")
    session.set_diagnostics(
        [
            DiagnosticRecord(
                type="error",
                code="assistant_response_error",
                message="provider failed",
                phase="runtime",
                source="provider",
                timestamp="2026-05-01T00:00:00Z",
                occurrence_count=3,
            )
        ]
    )
    runtime = FakeRuntime(session)
    runtime_args = []
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-diagnostics"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: (
                runtime_args.append(kwargs["args"]) or runtime
            ),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime_args[0].no_session is True
    assert (
        stdout.getvalue()
        == "error\truntime\tprovider\tassistant_response_error\t3\tprovider failed\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_lists_skills_as_json(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    session.skill_statuses_payload = (
        _skill_status(
            name="debug",
            path=Path("/tmp/project/skills/debug/SKILL.md"),
            description="Debug failures by tracing the narrowest failing path.",
            declared_model_invocable=False,
            source_kind="project_local",
            source_scope="project",
            source="filesystem",
            canonical_name="debug/SKILL.md",
            source_root=Path("/tmp/project/skills"),
            diagnostics=(
                SimpleNamespace(
                    code="invalid_skill_description",
                    reason="Skill frontmatter description is required.",
                    source_id="project-standard",
                    details=(("field", "description"),),
                ),
            ),
        ),
    )
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-skills", "--list-skills-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0, (stdout.getvalue(), stderr.getvalue())

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "name": "debug",
            "id": "debug/SKILL.md",
            "canonical_name": "debug/SKILL.md",
            "description": "Debug failures by tracing the narrowest failing path.",
            "path": "/tmp/project/skills/debug/SKILL.md",
            "source_kind": "project_local",
            "source_scope": "project",
            "source": "filesystem",
            "source_root": "/tmp/project/skills",
            "disable_model_invocation": True,
            "enabled": True,
            "declared_enabled": True,
            "declared_model_invocable": False,
            "effective": True,
            "primary": True,
            "model_invocable": False,
            "status": "effective",
            "status_reason": "source_precedence",
            "diagnostics": [
                {
                    "code": "invalid_skill_description",
                    "reason": "Skill frontmatter description is required.",
                    "source_id": "project-standard",
                    "details": {"field": "description"},
                }
            ],
        }
    ]
    assert stderr.getvalue() == ""


def test_run_cli_lists_project_skill_provenance_as_json(standalone_workspace) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.resources.runtime import (
        CodingResourceLoader as DefaultResourceLoader,
    )

    skill_dir = standalone_workspace / "skills" / "debug"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\nname: debug\ndescription: Debug failures.\n---\n\nDebug body.",
        encoding="utf-8",
    )
    loader = DefaultResourceLoader()
    bundle = loader.discover_resources(standalone_workspace)
    session = FakeSession("session-1")
    skill = bundle.skills[0]
    session.skill_statuses_payload = (
        _skill_status(
            name=skill.name,
            path=skill.source_path,
            description=skill.description or "",
            canonical_name=skill.canonical_name,
            source_kind=skill.source_kind,
            source_scope=skill.source_scope,
            source=skill.source,
            source_root=skill.source_root,
        ),
    )
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-skills", "--list-skills-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=standalone_workspace,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "name": "debug",
            "id": "debug/SKILL.md",
            "canonical_name": "debug/SKILL.md",
            "description": "Debug failures.",
            "path": str(skill_dir / "SKILL.md"),
            "source_kind": "project_local",
            "source_scope": "project",
            "source": "filesystem",
            "source_root": str(standalone_workspace / "skills"),
            "disable_model_invocation": False,
            "enabled": True,
            "declared_enabled": True,
            "declared_model_invocable": True,
            "effective": True,
            "primary": True,
            "model_invocable": True,
            "status": "effective",
            "status_reason": "source_precedence",
            "diagnostics": [],
        }
    ]
    assert stderr.getvalue() == ""


@pytest.mark.parametrize("output_format", ["json", "report-json"])
def test_run_cli_lists_skills_from_real_catalog_session(
    standalone_workspace,
    output_format: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.ai.model import Endpoint, Model, ModelSelection, Provider
    from loushang.ai.model.registry import ModelRegistry
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import ControlConfig, SettingsManager

    skill_dir = standalone_workspace / ".agents" / "skills" / "review"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\nname: review\ndescription: Review through the real Catalog.\n---\n"
        "Review body.\n",
        encoding="utf-8",
    )
    endpoint = Endpoint(
        id="test-endpoint",
        provider="faux",
        api="test",
        models={
            "beta": Model(
                id="beta",
                provider="faux",
                endpoint="test-endpoint",
            )
        },
    )
    services = create_services(
        ai_model_registry=ModelRegistry.from_providers(
            {
                "faux": Provider(
                    id="faux",
                    endpoints={endpoint.id: endpoint},
                )
            }
        ),
        settings_manager=SettingsManager(
            ControlConfig(
                default_model=ModelSelection(
                    provider="faux",
                    endpoint_id="test-endpoint",
                    model_id="beta",
                )
            )
        ),
    )
    monkeypatch.setenv("LOUSHANG_HOME", str(standalone_workspace / "missing-home"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--no-session",
                "--list-skills",
                "--list-skills-format",
                output_format,
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=standalone_workspace,
            services=services,
        )
        assert exit_code == 0, stderr.getvalue()

    asyncio.run(scenario())

    result = json.loads(stdout.getvalue())
    if output_format == "report-json":
        assert result["discovery"]["complete"]
        result = result["skills"]
    skills = {item["name"]: item for item in result}
    assert "standard" in skills
    skill = skills["review"]
    assert (skill["name"], skill["status"], skill["effective"]) == (
        "review",
        "effective",
        True,
    )
    assert skill["description"] == "Review through the real Catalog."
    assert stderr.getvalue() == ""


def test_run_cli_lists_methods_as_json(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    method_dir = tmp_path / "methods" / "task" / "review"
    method_dir.mkdir(parents=True)
    (method_dir / "SKILL.md").write_text(
        "---\n"
        "name: review\n"
        "description: Review changes.\n"
        "type: task\n"
        "domain: coding\n"
        "domains:\n"
        "  - coding\n"
        "  - research\n"
        "task_types:\n"
        "  - reviewing\n"
        "contexts:\n"
        "  - oss-library\n"
        "artifact_types:\n"
        "  - code\n"
        "modalities:\n"
        "  - text\n"
        "toolchains:\n"
        "  - python\n"
        "lifecycle:\n"
        "  - maintenance\n"
        "capabilities:\n"
        "  - diff-review\n"
        "complexity: standard\n"
        "risk: medium\n"
        "tags:\n"
        "  method_family:\n"
        "    - review-first\n"
        "  domain_app: coding\n"
        "meta_role: VALIDATOR\n"
        "phase: VERIFY\n"
        "---\n\n"
        "Review the diff carefully.",
        encoding="utf-8",
    )
    (tmp_path / "methods" / "METHOD.md").write_text(
        "Future method manifest.", encoding="utf-8"
    )
    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["method", "list", "--list-methods-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "id": "method:task:review",
            "name": "review",
            "kind": "method_resource",
            "element_type": "task",
            "domain": "coding",
            "meta_role": "VALIDATOR",
            "phase": "VERIFY",
            "path": str(method_dir / "SKILL.md"),
            "applicability": {
                "domains": ["coding", "research"],
                "task_types": ["reviewing"],
                "contexts": ["oss-library"],
                "artifact_types": ["code"],
                "modalities": ["text"],
                "toolchains": ["python"],
                "lifecycle": ["maintenance"],
                "capabilities": ["diff-review"],
                "complexity": "standard",
                "risk": "medium",
                "tags": {
                    "method_family": ["review-first"],
                    "domain_app": ["coding"],
                },
            },
        }
    ]
    assert stderr.getvalue() == ""


def test_run_cli_shows_method_json_with_applicability(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    method_dir = tmp_path / "methods" / "task" / "review"
    method_dir.mkdir(parents=True)
    (method_dir / "SKILL.md").write_text(
        "---\n"
        "name: review\n"
        "description: Review changes.\n"
        "type: task\n"
        "domains: [coding, research]\n"
        "task_types: [reviewing]\n"
        "tags:\n"
        "  method_family: review-first\n"
        "---\n\n"
        "Review the diff carefully.",
        encoding="utf-8",
    )
    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["method", "show", "review", "--show-method-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    payload = json.loads(stdout.getvalue())
    assert payload["applicability"] == {
        "domains": ["coding", "research"],
        "task_types": ["reviewing"],
        "contexts": [],
        "artifact_types": [],
        "modalities": [],
        "toolchains": [],
        "lifecycle": [],
        "capabilities": [],
        "complexity": None,
        "risk": None,
        "tags": {"method_family": ["review-first"]},
    }
    assert payload["content"] == (
        "---\n"
        "name: review\n"
        "description: Review changes.\n"
        "type: task\n"
        "domains: [coding, research]\n"
        "task_types: [reviewing]\n"
        "tags:\n"
        "  method_family: review-first\n"
        "---\n\n"
        "Review the diff carefully."
    )
    assert stderr.getvalue() == ""


def test_run_cli_shows_method_as_text(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    method_dir = tmp_path / "methods" / "task" / "debug"
    method_dir.mkdir(parents=True)
    (method_dir / "SKILL.md").write_text(
        "---\n"
        "name: debug\n"
        "description: Debug failures.\n"
        "type: task\n"
        "domain: coding\n"
        "task_types: [debugging]\n"
        "risk: medium\n"
        "tags:\n"
        "  method_family: debug-first\n"
        "---\n\n"
        "Debug failures carefully.",
        encoding="utf-8",
    )
    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["method", "show", "debug"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    output = stdout.getvalue()
    assert "id: method:task:debug" in output
    assert "kind: method_resource" in output
    assert "element_type: task" in output
    assert "applicability:" in output
    assert "  domains: coding" in output
    assert "  task_types: debugging" in output
    assert "  risk: medium" in output
    assert "  tags.method_family: debug-first" in output
    assert "Debug failures carefully." in output
    assert stderr.getvalue() == ""


def test_run_cli_shows_fixed_method_plan_as_json(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    method_dir = tmp_path / "methods" / "task" / "review"
    method_dir.mkdir(parents=True)
    (method_dir / "SKILL.md").write_text(
        "---\n"
        "name: review\n"
        "description: Review changes.\n"
        "type: task\n"
        "domains: [coding, research]\n"
        "task_types: [reviewing]\n"
        "meta_role: VALIDATOR\n"
        "phase: VERIFY\n"
        "plan_mode: fixed\n"
        "steps:\n"
        "  - inspect\n"
        "  - verify\n"
        "step_titles:\n"
        "  inspect: Inspect current changes\n"
        "  verify: Run focused checks\n"
        "step_guidance:\n"
        "  inspect: Read changed files and summarize intent.\n"
        "  verify: Run focused tests or explain why they cannot run.\n"
        "step_constraints:\n"
        "  inspect:\n"
        "    level: reasoned\n"
        "    can_merge: true\n"
        "    requires_reason: true\n"
        "  verify:\n"
        "    level: evidence\n"
        "    can_skip: true\n"
        "    requires_evidence: true\n"
        "step_audit:\n"
        "  inspect:\n"
        "    record: [status, reason]\n"
        "  verify:\n"
        "    record: [status, reason, evidence]\n"
        "---\n\n"
        "Use concise review guidance.",
        encoding="utf-8",
    )
    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["method", "plan", "show", "review", "--format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    payload = json.loads(stdout.getvalue())
    assert payload["method"]["id"] == "method:task:review"
    assert payload["method"]["name"] == "review"
    assert payload["method"]["applicability"]["domains"] == ["coding", "research"]
    assert payload["plan"]["id"] == "plan:method:task:review"
    assert payload["plan"]["method_id"] == "method:task:review"
    assert payload["plan"]["mode"] == "fixed"
    assert payload["plan"]["metadata"]["step_count"] == 2
    assert [step["id"] for step in payload["steps"]] == ["inspect", "verify"]
    assert [step["title"] for step in payload["steps"]] == [
        "Inspect current changes",
        "Run focused checks",
    ]
    first_projection = payload["steps"][0]["projection"]
    second_projection = payload["steps"][1]["projection"]
    assert (
        first_projection["step_guidance"] == "Read changed files and summarize intent."
    )
    assert first_projection["step_index"] == 0
    assert first_projection["step_count"] == 2
    assert first_projection["meta_role"] == "VALIDATOR"
    assert "Step inspect - Inspect current changes" in first_projection["content"]
    assert (
        second_projection["step_guidance"]
        == "Run focused tests or explain why they cannot run."
    )
    assert second_projection["step_index"] == 1
    assert second_projection["step_count"] == 2
    assert "Step verify - Run focused checks" in second_projection["content"]
    assert payload["steps"][0]["constraint"] == {
        "level": "reasoned",
        "can_merge": True,
        "requires_reason": True,
    }
    assert payload["steps"][0]["audit"] == {"record": ["status", "reason"]}
    assert payload["steps"][1]["constraint"] == {
        "level": "evidence",
        "can_skip": True,
        "requires_evidence": True,
    }
    assert payload["steps"][1]["audit"] == {"record": ["status", "reason", "evidence"]}
    assert payload["steps"][0]["applicability"]["domains"] == ["coding", "research"]
    assert payload["steps"][0]["applicability"]["task_types"] == ["reviewing"]
    assert stderr.getvalue() == ""


def test_run_cli_shows_fixed_method_plan_as_text(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    method_dir = tmp_path / "methods" / "task" / "review"
    method_dir.mkdir(parents=True)
    (method_dir / "SKILL.md").write_text(
        "---\n"
        "name: review\n"
        "description: Review changes.\n"
        "type: task\n"
        "plan_mode: fixed\n"
        "steps:\n"
        "  - inspect\n"
        "  - verify\n"
        "step_titles:\n"
        "  inspect: Inspect current changes\n"
        "  verify: Run focused checks\n"
        "step_guidance:\n"
        "  inspect: Read changed files and summarize intent.\n"
        "  verify: Run focused tests or explain why they cannot run.\n"
        "step_constraints:\n"
        "  inspect:\n"
        "    level: reasoned\n"
        "    requires_reason: true\n"
        "step_audit:\n"
        "  inspect:\n"
        "    record: [status, reason]\n"
        "---\n\n"
        "Use concise review guidance.",
        encoding="utf-8",
    )
    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["method", "plan", "show", "review"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    output = stdout.getvalue()
    assert "method_id: method:task:review" in output
    assert "plan_id: plan:method:task:review" in output
    assert "mode: fixed" in output
    assert "steps:" in output
    assert "  1. inspect - Inspect current changes" in output
    assert "     guidance: Read changed files and summarize intent." in output
    assert '     constraint: {"level": "reasoned", "requires_reason": true}' in output
    assert '     audit: {"record": ["status", "reason"]}' in output
    assert "  2. verify - Run focused checks" in output
    assert "     guidance: Run focused tests or explain why they cannot run." in output
    assert stderr.getvalue() == ""


def test_run_cli_show_method_reports_missing_method(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["method", "show", "missing"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "Error: method not found: missing" in stderr.getvalue()


def test_run_cli_lists_plugins_as_tsv(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    plugin_root = tmp_path / "plugins" / "debug-pack"
    plugin_root.mkdir(parents=True)
    (plugin_root / "plugin.json").write_text(
        json.dumps({"name": "debug-pack", "version": "1.0.0"}),
        encoding="utf-8",
    )
    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-plugins"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(plugin_sources=(str(plugin_root),)),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == (
        f"debug-pack\t1.0.0\t{plugin_root.resolve()}\tunknown\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_lists_pending_plugin_operation_without_recovery(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.harness.journal import journal_file_lock
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.plugin_management import (
        PluginDesiredStateMutationV1,
        PluginInstallationKeyV1,
        PluginManagementCommandV1,
        PluginManagementOperationEventV1,
        PluginPackageRevisionRefV1,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    layout.root.mkdir(parents=True)
    package = PluginPackageRevisionRefV1(
        plugin_id="pending-pack",
        plugin_version="1",
        package_content_digest="1" * 64,
        dependency_lock_digest="2" * 64,
        package_source_identity="local:/plugins/pending-pack",
    )
    key = PluginInstallationKeyV1(
        product_id="coding",
        installation_scope="workspace",
        scope_id=layout.scope_id,
        plugin_id="pending-pack",
    )
    command = PluginManagementCommandV1(
        action="install",
        mutation=PluginDesiredStateMutationV1(
            operation_id="pending-install",
            idempotency_key="pending-install",
            expected_inventory_revision=0,
            installation_key=key,
            desired_state="installed_disabled",
            package_revision=package,
            actor_id="operator",
            policy_revision="test",
        ),
    )
    accepted = PluginManagementOperationEventV1.accepted(
        journal_revision=1, command=command
    )
    before = (
        json.dumps(accepted.to_dict(), ensure_ascii=False, sort_keys=True) + "\n"
    ).encode()
    with journal_file_lock(layout.management_operations, "exclusive"):
        layout.management_operations.write_bytes(before)
        layout.management_operations.chmod(0o600)
    lock_path = layout.management_operations.with_name(
        f"{layout.management_operations.name}.lock"
    )
    before_lock = lock_path.read_bytes()
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-plugins", "--list-plugins-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=workspace,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert exit_code == 0, stderr.getvalue()

    asyncio.run(scenario())

    assert layout.management_operations.read_bytes() == before
    assert lock_path.read_bytes() == before_lock
    assert not layout.desired_state.exists()
    assert stderr.getvalue() == ""
    [record] = json.loads(stdout.getvalue())
    assert record["management"]["operations"][0]["status"] == "accepted"


def test_run_cli_lists_disabled_plugins_as_tsv(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    plugin_root = tmp_path / "plugins" / "debug-pack"
    plugin_root.mkdir(parents=True)
    (plugin_root / "plugin.json").write_text(
        json.dumps({"name": "debug-pack"}), encoding="utf-8"
    )
    settings_path = tmp_path / ".loushang" / "settings.json"
    settings_path.parent.mkdir()
    settings_path.write_text(
        json.dumps(
            {
                "plugin_sources": [str(plugin_root)],
                "disabled_plugins": ["debug-pack"],
            }
        ),
        encoding="utf-8",
    )
    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()
    services = create_services(
        settings_manager=SettingsManager(project_settings_path=settings_path)
    )

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-plugins"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == f"debug-pack\t\t{plugin_root.resolve()}\tunknown\n"
    assert stderr.getvalue() == ""


def test_run_cli_lists_package_roots_and_plugin_packages_as_json(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    package_root = tmp_path / "packages" / "review-pack"
    (package_root / "prompts").mkdir(parents=True)
    (package_root / "skills" / "review").mkdir(parents=True)
    (package_root / "prompts" / "review.md").write_text(
        "Package prompt", encoding="utf-8"
    )
    (package_root / "skills" / "review" / "SKILL.md").write_text(
        "Package skill", encoding="utf-8"
    )
    plugin_root = tmp_path / "plugins" / "debug-pack"
    plugin_package_root = plugin_root / "resources"
    (plugin_package_root / "themes").mkdir(parents=True)
    (plugin_package_root / "themes" / "clean.json").write_text("{}", encoding="utf-8")
    (plugin_root / "plugin.json").write_text(
        json.dumps(
            {
                "name": "debug-pack",
                "version": "1.0.0",
                "packageRoot": "resources",
            }
        ),
        encoding="utf-8",
    )
    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-packages", "--list-packages-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(
                package_roots=(str(package_root),),
                plugin_sources=(str(plugin_root),),
            ),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == [
        {
            "name": "review-pack",
            "kind": "package_root",
            "packageKind": "local_package_root",
            "scope": "merged",
            "version": "",
            "source": str(package_root.resolve()),
            "path": str(package_root.resolve()),
            "enabled": True,
            "prompts": 1,
            "skills": 1,
            "extensions": 0,
            "themes": 0,
            "diagnostics": 0,
            "description": "",
        },
        {
            "name": "debug-pack",
            "kind": "plugin",
            "packageKind": "plugin_package",
            "scope": "merged",
            "version": "1.0.0",
            "source": str(plugin_root.resolve()),
            "path": str(plugin_package_root.resolve()),
            "enabled": True,
            "prompts": 0,
            "skills": 0,
            "extensions": 0,
            "themes": 1,
            "diagnostics": 0,
            "description": "",
        },
    ]
    assert stderr.getvalue() == ""


def test_run_cli_lists_package_scopes_from_settings_layers(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager

    global_package_root = tmp_path / "global" / "package"
    project_package_root = tmp_path / "project-package"
    global_plugin_root = tmp_path / "global" / "plugin"
    project_plugin_root = tmp_path / "project-plugin"
    for root in (
        global_package_root,
        project_package_root,
        global_plugin_root,
        project_plugin_root,
    ):
        root.mkdir(parents=True)
    (global_plugin_root / "plugin.json").write_text(
        json.dumps({"name": "global-plugin"}), encoding="utf-8"
    )
    (project_plugin_root / "plugin.json").write_text(
        json.dumps({"name": "project-plugin"}), encoding="utf-8"
    )
    global_settings_path = tmp_path / "global-settings.json"
    project_settings_path = tmp_path / ".loushang" / "settings.json"
    project_settings_path.parent.mkdir()
    global_settings_path.write_text(
        json.dumps(
            {
                "package_roots": [str(global_package_root)],
                "plugin_sources": [str(global_plugin_root)],
            }
        ),
        encoding="utf-8",
    )
    project_settings_path.write_text(
        json.dumps(
            {
                "package_roots": [str(project_package_root)],
                "plugin_sources": [str(project_plugin_root)],
            }
        ),
        encoding="utf-8",
    )
    services = create_services(
        settings_manager=SettingsManager(
            global_settings_path=global_settings_path,
            project_settings_path=project_settings_path,
        )
    )
    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-packages", "--list-packages-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    packages = json.loads(stdout.getvalue())
    assert [
        (package["name"], package["kind"], package["scope"]) for package in packages
    ] == [
        ("package", "package_root", "user"),
        ("project-package", "package_root", "project"),
        ("global-plugin", "plugin", "user"),
        ("project-plugin", "plugin", "project"),
    ]
    assert stderr.getvalue() == ""


def test_run_cli_reports_settings_load_warnings_for_package_listing(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager

    project_settings_path = tmp_path / ".loushang" / "settings.json"
    project_settings_path.parent.mkdir()
    project_settings_path.write_text("{not-json", encoding="utf-8")
    services = create_services(
        settings_manager=SettingsManager(project_settings_path=project_settings_path)
    )
    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-packages", "--list-packages-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == []
    assert "Warning (package command, project settings):" in stderr.getvalue()
    assert "Expecting property name" in stderr.getvalue()


def test_run_cli_fails_closed_after_settings_load_warning_for_plugin_toggles(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    project_settings_path = tmp_path / ".loushang" / "settings.json"
    project_settings_path.parent.mkdir()
    project_settings_path.write_text("{not-json", encoding="utf-8")
    services = create_services(
        settings_manager=SettingsManager(project_settings_path=project_settings_path)
    )
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--add-plugin-source", "plugins/debug-pack", "--disable-plugin", "legacy"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert stderr.getvalue().count("Warning (package command, project settings):") == 1
    assert "resource_toggle_failed:" in stderr.getvalue()
    assert "Expecting property name" in stderr.getvalue()
    assert "plugin_enablement_migration_required:" not in stderr.getvalue()
    assert project_settings_path.read_text(encoding="utf-8") == "{not-json"


def test_run_cli_reports_migration_in_progress_code(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.plugin_management import (
        PluginDesiredStateMutationV1,
        PluginEnablementMigrationRequestV1,
        PluginManagementCommandV1,
        PluginPackageRevisionRefV1,
        plugin_enablement_legacy_input_fingerprint,
    )
    from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
        build_coding_plugin_lifecycle,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    settings = SettingsManager(
        project_settings_path=tmp_path / ".loushang" / "settings.json"
    )
    services = create_services(settings_manager=settings)
    layout = resolve_coding_plugin_lifecycle_state_layout(tmp_path)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="cli-in-progress")
    key = lifecycle.installation_key("managed-pack")
    package = PluginPackageRevisionRefV1(
        plugin_id="managed-pack",
        plugin_version="1.0.0",
        package_content_digest="1" * 64,
        dependency_lock_digest="2" * 64,
        package_source_identity="test:managed-pack",
    )
    installed = lifecycle.management.submit(
        PluginManagementCommandV1(
            action="install",
            mutation=PluginDesiredStateMutationV1(
                operation_id="install-managed-pack",
                idempotency_key="install-managed-pack",
                expected_inventory_revision=0,
                installation_key=key,
                desired_state="installed_disabled",
                package_revision=package,
                actor_id="test",
                policy_revision="test",
            ),
        )
    )
    assert installed.result is not None
    fingerprint = plugin_enablement_legacy_input_fingerprint(
        key,
        legacy_disabled=True,
        manifest_enabled_default=True,
    )
    lifecycle.enablement_migrations.journal.accept(
        PluginEnablementMigrationRequestV1(
            installation_key=key,
            package_revision=package,
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=fingerprint,
        ),
        accepted_desired_inventory_revision=1,
        prior_desired_history_revision=1,
    )
    lifecycle.release_owned_process_startup_lease()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--disable-plugin", "managed-pack"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stderr.getvalue() == (
        "Error: plugin_enablement_migration_in_progress: "
        "plugin enablement migration is in progress: managed-pack\n"
    )


def test_run_cli_reports_compatibility_publish_failure_after_commit(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.plugin_management import (
        PluginPackageRevisionRefV1,
        plugin_enablement_legacy_input_fingerprint,
    )
    from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
        build_coding_plugin_lifecycle,
    )

    class FailingCompatibilitySettingsManager(SettingsManager):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.publication_count = 0

        def bind_plugin_enablement_legacy_mutation_guard(self, authority, guard):
            publish = super().bind_plugin_enablement_legacy_mutation_guard(
                authority,
                guard,
            )

            def fail_after_initial_repair(projection):
                self.publication_count += 1
                if self.publication_count > 1:
                    raise OSError("compatibility sink unavailable")
                publish(projection)

            return fail_after_initial_repair

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    settings_path = tmp_path / ".loushang" / "settings.json"
    settings = FailingCompatibilitySettingsManager(project_settings_path=settings_path)
    settings.set_disabled_plugins(("managed-pack",), scope="project")
    services = create_services(settings_manager=settings)
    layout = resolve_coding_plugin_lifecycle_state_layout(tmp_path)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="cli-publish-failure")
    key = lifecycle.installation_key("managed-pack")
    package = PluginPackageRevisionRefV1(
        plugin_id="managed-pack",
        plugin_version="1.0.0",
        package_content_digest="1" * 64,
        dependency_lock_digest="2" * 64,
        package_source_identity="test:managed-pack",
    )
    try:
        lifecycle.migrate_legacy_enablement(
            key,
            package,
            legacy_disabled=True,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key,
                legacy_disabled=True,
                manifest_enabled_default=True,
            ),
        )
    finally:
        lifecycle.release_owned_process_startup_lease()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--enable-plugin", "managed-pack"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stderr.getvalue() == (
        "Error: plugin_enablement_compatibility_publish_failed: "
        "plugin desired state committed but compatibility projection failed: "
        "managed-pack\n"
    )
    assert lifecycle.desired.snapshot().installation(key).selection.desired_state == (
        "installed_enabled"
    )


def test_run_cli_remove_missing_plugin_source_returns_stable_error(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager

    services = create_services(
        settings_manager=SettingsManager(
            project_settings_path=tmp_path / ".loushang" / "settings.json"
        )
    )
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--remove-plugin-source", "plugins/missing-pack"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert (
        stderr.getvalue()
        == "Error: resource_toggle_failed: no matching plugin source found: "
        "plugins/missing-pack\n"
    )


def test_run_cli_plugin_aliases_only_change_source_configuration(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    settings_path = tmp_path / ".loushang" / "settings.json"
    manager = SettingsManager(project_settings_path=settings_path)
    services = create_services(settings_manager=manager)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        added = await run_cli(
            ["--add-plugin", "plugins/debug-pack"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        removed = await run_cli(
            ["--remove-plugin", "plugins/debug-pack"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert (added, removed) == (0, 0)

    asyncio.run(scenario())

    layout = resolve_coding_plugin_lifecycle_state_layout(tmp_path)
    assert manager.get_settings().plugin_sources == ()
    assert not layout.desired_state.exists()
    assert not layout.management_operations.exists()
    assert stdout.getvalue() == (
        "added plugin source\tplugins/debug-pack\n"
        "removed plugin source\tplugins/debug-pack\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_add_duplicate_plugin_source_returns_stable_error(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager

    project_settings_path = tmp_path / ".loushang" / "settings.json"
    project_settings_path.parent.mkdir()
    project_settings_path.write_text(
        json.dumps({"plugin_sources": ["plugins/debug-pack"]}),
        encoding="utf-8",
    )
    services = create_services(
        settings_manager=SettingsManager(project_settings_path=project_settings_path)
    )
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--add-plugin-source", "plugins/debug-pack"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert (
        stderr.getvalue()
        == "Error: resource_toggle_failed: plugin source already exists: "
        "plugins/debug-pack\n"
    )


def test_run_cli_adds_https_remote_plugin_source_without_resolving_local_path(
    tmp_path,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager

    project_settings_path = tmp_path / ".loushang" / "settings.json"
    services = create_services(
        settings_manager=SettingsManager(project_settings_path=project_settings_path)
    )
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["install", "https://packages.example.invalid/review-pack.git"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == {
        "command": "install_package",
        "record": {
            "source": "https://packages.example.invalid/review-pack.git",
            "name": "review-pack",
            "lifecycle": "installed",
            "targetPath": "/tmp/packages/review-pack",
        },
    }
    assert stderr.getvalue() == ""


def test_run_cli_rejects_insecure_remote_plugin_source(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager

    services = create_services(
        settings_manager=SettingsManager(
            project_settings_path=tmp_path / ".loushang" / "settings.json"
        )
    )
    diagnostics = services.diagnostics_service
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["install", "http://packages.example.invalid/review-pack.git"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert stderr.getvalue() == (
        "Error: insecure remote package source requires HTTPS: http://packages.example.invalid/review-pack.git\n"
    )
    records = diagnostics.get_diagnostics(code="package_source_policy_denied")
    assert len(records) == 1
    assert records[0].source == "policy"
    assert records[0].details == {
        "plugin_source": "http://packages.example.invalid/review-pack.git",
        "policy": "package_security",
        "disposition": "deny",
    }


@pytest.mark.parametrize("legacy_settings", (False, True))
def test_run_cli_runs_explicit_package_lifecycle_commands(tmp_path, legacy_settings) -> None:
    from loushang.coding.cli.__main__ import run_cli

    source = "https://packages.example.invalid/review-pack.git"
    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()
    settings = tmp_path / ".loushang" / "settings.json"
    old_bytes = b'{"disabled_plugins":["coding.arch.default"]}'
    if legacy_settings:
        settings.parent.mkdir()
        settings.write_bytes(old_bytes)

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--materialize-package",
                source,
                "--update-package",
                source,
                "--remove-package",
                source,
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert session.materialize_package_calls == [source]
    assert session.update_package_calls == [source]
    assert session.remove_package_calls == [source]
    assert [json.loads(line) for line in stdout.getvalue().splitlines()] == [
        {
            "command": "materialize_package",
            "record": {
                "source": source,
                "name": "review-pack",
                "lifecycle": "installed",
                "targetPath": "/tmp/packages/review-pack",
            },
        },
        {
            "command": "update_package",
            "record": {
                "source": source,
                "name": "review-pack",
                "lifecycle": "installed",
                "targetPath": "/tmp/packages/review-pack",
            },
        },
        {
            "command": "remove_package",
            "record": {
                "source": source,
                "name": "review-pack",
                "lifecycle": "remote_registered",
                "targetPath": "/tmp/packages/review-pack",
            },
        },
    ]
    assert stderr.getvalue() == ""
    if legacy_settings:
        assert settings.read_bytes() == old_bytes


def test_run_cli_package_lifecycle_failed_record_returns_error(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    source = "https://packages.example.invalid/review-pack.git"
    session = FakeSession("session-1")

    async def failed_materialize(source_arg: str) -> dict[str, object]:
        session.materialize_package_calls.append(source_arg)
        return {
            "source": source_arg,
            "name": "review-pack",
            "lifecycle": "failed",
            "targetPath": "/tmp/packages/review-pack",
            "errorMessage": "clone failed",
        }

    session.materialize_package = failed_materialize  # type: ignore[method-assign]
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--materialize-package", source],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert session.materialize_package_calls == [source]
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == "Error: clone failed\n"


def test_run_cli_runs_high_level_package_manager_commands(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    source = "https://packages.example.invalid/review-pack.git"
    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--install-package",
                source,
                "--check-package-updates",
                "--update-packages",
                "--uninstall-package",
                source,
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert session.install_package_calls == [(source, "global")]
    assert session.check_package_updates_calls == 1
    assert session.update_packages_calls == 1
    assert session.uninstall_package_calls == [(source, "global")]
    assert [json.loads(line)["command"] for line in stdout.getvalue().splitlines()] == [
        "install_package",
        "check_package_updates",
        "update_packages",
        "uninstall_package",
    ]
    assert stderr.getvalue() == ""


def test_run_cli_pi_style_package_install_local_passes_project_scope(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    source = "https://packages.example.invalid/review-pack.git"
    session = FakeSession("session-1")
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["install", "--local", source],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert session.install_package_calls == [(source, "project")]
    assert json.loads(stdout.getvalue())["command"] == "install_package"
    assert stderr.getvalue() == ""


def test_run_cli_lists_disabled_plugin_package_as_text(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    plugin_root = tmp_path / "plugins" / "debug-pack"
    plugin_package_root = plugin_root / "resources"
    plugin_package_root.mkdir(parents=True)
    (plugin_root / "plugin.json").write_text(
        json.dumps({"name": "debug-pack", "packageRoot": "resources"}),
        encoding="utf-8",
    )
    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-packages"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(
                plugin_sources=(str(plugin_root),),
                disabled_plugins=("debug-pack",),
            ),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == (
        "Merged packages:\n"
        f"  debug-pack [plugin] disabled\n"
        f"    source: {plugin_root.resolve()}\n"
        f"    path: {plugin_package_root.resolve()}\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_groups_package_text_output_by_scope(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    session.packages_payload = [
        {
            "name": "user-pack",
            "kind": "remote_plugin",
            "scope": "user",
            "version": "1.0.0",
            "source": "https://packages.example.invalid/user-pack.git",
            "path": "/tmp/packages/user-pack",
            "enabled": True,
            "prompts": 1,
            "skills": 2,
            "extensions": 0,
            "themes": 0,
            "diagnostics": 0,
        },
        {
            "name": "project-pack",
            "kind": "package_root",
            "scope": "project",
            "version": "",
            "source": "packages/project-pack",
            "path": "/tmp/project/.loushang/packages/project-pack",
            "enabled": True,
            "prompts": 0,
            "skills": 1,
            "extensions": 0,
            "themes": 0,
            "diagnostics": 1,
            "filtered": True,
        },
    ]
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-packages"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == (
        "User packages:\n"
        "  user-pack 1.0.0 [remote_plugin]\n"
        "    source: https://packages.example.invalid/user-pack.git\n"
        "    path: /tmp/packages/user-pack\n"
        "    resources: prompts=1 skills=2\n"
        "\n"
        "Project packages:\n"
        "  project-pack [package_root] filtered\n"
        "    source: packages/project-pack\n"
        "    path: /tmp/project/.loushang/packages/project-pack\n"
        "    resources: skills=1 diagnostics=1\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_marks_package_version_conflicts_in_json(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    first_plugin = tmp_path / "plugins" / "debug-pack-a"
    second_plugin = tmp_path / "plugins" / "debug-pack-b"
    first_plugin.mkdir(parents=True)
    second_plugin.mkdir(parents=True)
    (first_plugin / "plugin.json").write_text(
        json.dumps({"name": "debug-pack", "version": "1.0.0"}), encoding="utf-8"
    )
    (second_plugin / "plugin.json").write_text(
        json.dumps({"name": "debug-pack", "version": "2.0.0"}), encoding="utf-8"
    )
    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-packages", "--list-packages-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(
                plugin_sources=(str(first_plugin), str(second_plugin))
            ),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    packages = json.loads(stdout.getvalue())
    assert [package["versionConflict"] for package in packages] == [True, True]
    assert packages[0]["conflictVersions"] == ["1.0.0", "2.0.0"]
    assert stderr.getvalue() == ""


def test_run_cli_lists_offline_package_catalog_entries(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    catalog_path = tmp_path / "catalog.json"
    catalog_path.write_text(
        json.dumps(
            {
                "packages": [
                    {
                        "name": "review-pack",
                        "version": "3.0.0",
                        "source": "https://example.invalid/review-pack",
                        "description": "Catalog entry",
                        "skills": 2,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--list-packages",
                "--list-packages-format",
                "json",
                "--package-catalog",
                str(catalog_path),
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    packages = json.loads(stdout.getvalue())
    assert packages == [
        {
            "name": "review-pack",
            "kind": "catalog",
            "packageKind": "catalog_package",
            "scope": "catalog",
            "version": "3.0.0",
            "source": "https://example.invalid/review-pack",
            "path": "",
            "enabled": False,
            "prompts": 0,
            "skills": 2,
            "extensions": 0,
            "themes": 0,
            "diagnostics": 0,
            "description": "Catalog entry",
        }
    ]
    assert stderr.getvalue() == ""


def test_run_cli_lists_packages_from_session_projection(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    session.packages_payload = [
        {
            "name": "review-pack",
            "kind": "remote_plugin",
            "packageKind": "remote_package",
            "scope": "project",
            "version": "1.2.3",
            "source": "https://packages.example.invalid/review-pack.git",
            "path": str(tmp_path / "packages" / "review-pack"),
            "enabled": True,
            "prompts": 1,
            "skills": 1,
            "extensions": 0,
            "themes": 0,
            "diagnostics": 0,
            "lifecycle": "installed",
            "installedCommit": "abc",
        }
    ]
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-packages", "--list-packages-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == session.packages_payload
    assert stderr.getvalue() == ""


def test_run_cli_lists_remote_plugin_source_lifecycle_state(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager

    project_settings_path = tmp_path / ".loushang" / "settings.json"
    project_settings_path.parent.mkdir()
    project_settings_path.write_text(
        json.dumps(
            {"plugin_sources": ["https://packages.example.invalid/review-pack.git"]}
        ),
        encoding="utf-8",
    )
    services = create_services(
        settings_manager=SettingsManager(project_settings_path=project_settings_path)
    )
    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-packages", "--list-packages-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    packages = json.loads(stdout.getvalue())
    assert packages == [
        {
            "name": "review-pack",
            "kind": "remote_plugin",
            "packageKind": "remote_package",
            "scope": "project",
            "version": "",
            "source": "https://packages.example.invalid/review-pack.git",
            "path": "",
            "enabled": False,
            "prompts": 0,
            "skills": 0,
            "extensions": 0,
            "themes": 0,
            "diagnostics": 0,
            "lifecycle": "remote_registered",
            "security": "allowed",
            "pinned": False,
            "requestedRef": "",
            "resolvedCommit": "",
            "installedCommit": "",
            "dirty": False,
            "lastUpdatedAt": "",
            "filtered": False,
            "description": "",
        }
    ]
    assert stderr.getvalue() == ""


def test_run_cli_persists_skill_and_plugin_toggles(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.coding.composition.bootstrap import create_services
    from loushang.coding.control import SettingsManager
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.plugin_management import (
        PluginPackageRevisionRefV1,
        plugin_enablement_legacy_input_fingerprint,
    )
    from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
        build_coding_plugin_lifecycle,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    project_settings_path = tmp_path / ".loushang" / "settings.json"
    project_settings_path.parent.mkdir()
    project_settings_path.write_text(
        json.dumps(
            {
                "plugin_sources": ["plugins/legacy-pack"],
                "disabled_plugins": ["debug-pack"],
            }
        ),
        encoding="utf-8",
    )
    services = create_services(
        settings_manager=SettingsManager(project_settings_path=project_settings_path),
    )
    layout = resolve_coding_plugin_lifecycle_state_layout(tmp_path)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id="cli-toggle-test")
    try:
        for plugin_id, legacy_disabled in (
            ("legacy-pack", False),
            ("debug-pack", True),
        ):
            key = lifecycle.installation_key(plugin_id)
            lifecycle.migrate_legacy_enablement(
                key,
                PluginPackageRevisionRefV1(
                    plugin_id=plugin_id,
                    plugin_version="1.0.0",
                    package_content_digest=("1" if plugin_id == "legacy-pack" else "3")
                    * 64,
                    dependency_lock_digest=("2" if plugin_id == "legacy-pack" else "4")
                    * 64,
                    package_source_identity=f"test:{plugin_id}",
                ),
                legacy_disabled=legacy_disabled,
                manifest_enabled_default=True,
                legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                    key,
                    legacy_disabled=legacy_disabled,
                    manifest_enabled_default=True,
                ),
            )
    finally:
        lifecycle.release_owned_process_startup_lease()
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--disable-skill",
                "review",
                "--enable-skill",
                "debug",
                "--remove-plugin-source",
                "plugins/legacy-pack",
                "--add-plugin-source",
                "plugins/debug-pack",
                "--disable-plugin",
                "legacy-pack",
                "--enable-plugin",
                "debug-pack",
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == (
        "disabled skill\treview\n"
        "enabled skill\tdebug\n"
        "removed plugin source\tplugins/legacy-pack\n"
        "added plugin source\tplugins/debug-pack\n"
        "plugin desired state committed\tdisabled\tlegacy-pack\n"
        "plugin desired state committed\tenabled\tdebug-pack\n"
    )
    assert stderr.getvalue() == ""
    reloaded = SettingsManager(project_settings_path=project_settings_path)
    assert reloaded.get_settings().plugin_sources == ("plugins/debug-pack",)
    assert reloaded.get_settings().disabled_skills == ("review",)
    assert reloaded.get_settings().disabled_plugins == ("legacy-pack",)


def test_run_cli_lists_commands_as_tsv(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    runtime.get_current_session().set_commands(
        [
            {
                "name": "deploy",
                "description": "Deploy project",
                "source": "extension",
                "source_info": {"path": "/tmp/project/extensions/deploy.py"},
            },
            {
                "name": "legacy",
                "description": None,
                "source": "prompt",
                "source_info": {"path": "/tmp/project/prompts/legacy.md"},
            },
        ]
    )
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-commands", "--list-commands-format", "tsv"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue() == (
        "deploy\textension\t/tmp/project/extensions/deploy.py\tDeploy project\n"
        "legacy\tprompt\t/tmp/project/prompts/legacy.md\t\n"
    )
    assert stderr.getvalue() == ""


def test_run_cli_reports_list_commands_errors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenCommandListSession(FakeSession):
        def list_commands(self):
            raise RuntimeError("command listing failed")

    runtime = FakeRuntime(BrokenCommandListSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-commands"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "command listing failed" in stderr.getvalue()


def test_run_cli_reports_list_commands_unexpected_errors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenCommandListSession(FakeSession):
        def list_commands(self):
            raise TypeError("command listing type error")

    runtime = FakeRuntime(BrokenCommandListSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-commands"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "command listing type error" in stderr.getvalue()


def test_run_cli_reports_list_commands_invalid_payload(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class InvalidCommandSession(FakeSession):
        def list_commands(self):
            return {"commands": ["/bad"]}

    runtime = FakeRuntime(InvalidCommandSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-commands"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "command registry returned an invalid response." in stderr.getvalue()


def test_run_cli_reports_list_diagnostics_errors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenDiagnosticsSession(FakeSession):
        def get_last_diagnostics(self, limit: int = 50):
            raise RuntimeError("diagnostics failed")

    runtime = FakeRuntime(BrokenDiagnosticsSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-diagnostics"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "diagnostics failed" in stderr.getvalue()


def test_run_cli_reports_list_diagnostics_invalid_limit(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--list-diagnostics", "--diagnostics-limit", "0"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert stdout.getvalue() == ""
    assert "diagnostics limit must be greater than zero." in stderr.getvalue()


def test_run_cli_bridges_startup_problem_to_diagnostics(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli
    from loushang.foundation.observability import get_log
    from loushang.foundation.observability._router import reset_observability
    from loushang.harness.diagnostics import DiagnosticsService

    class StartupProblemRuntime(FakeRuntime):
        async def new_session(self, *, cwd: str) -> FakeSession:
            del cwd
            get_log("loushang.tests.startup").problem(
                "model_selection_ambiguous",
                source="config",
                message="Ambiguous model selection: faux:alpha",
                recoverable=True,
                provider_id="faux",
                model_id="alpha",
            )
            raise ValueError("Ambiguous model selection: faux:alpha")

    services = _fake_services()
    services.diagnostics_service = DiagnosticsService()
    runtime = StartupProblemRuntime(FakeSession("session-1"))
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["hello"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=services,
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    reset_observability()
    try:
        asyncio.run(scenario())
    finally:
        reset_observability()

    records = services.diagnostics_service.get_last_diagnostics()
    assert len(records) == 1
    assert records[0].code == "model_selection_ambiguous"
    assert records[0].source == "model"
    assert records[0].phase == "startup"
    assert records[0].session_id is None
    assert records[0].details["problem_source"] == "config"
    assert "Ambiguous model selection" in stderr.getvalue()


def test_run_cli_executes_command_and_prints_output(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    session.set_execute_command_result(
        type("Execution", (), {"result": {"status": "ok"}})()
    )
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--command", "deploy", "--command-args", "now"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert session.execute_command_calls == [("deploy", "now")]
    assert stdout.getvalue() == '{"status": "ok"}\n'
    assert stderr.getvalue() == ""


def test_run_cli_executes_command_with_json_result_envelope(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    session.set_execute_command_result(
        type("Execution", (), {"result": {"status": "ok"}})()
    )
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [
                "--command",
                "deploy",
                "--command-args",
                "now",
                "--command-result-format",
                "json",
            ],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == {
        "command": "deploy",
        "args": "now",
        "result": {"status": "ok"},
    }
    assert stderr.getvalue() == ""


def test_run_cli_executes_void_command_with_json_result_envelope(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    session.set_execute_command_result(type("Execution", (), {"result": None})())
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--command", "deploy", "--command-result-format", "json"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert json.loads(stdout.getvalue()) == {
        "command": "deploy",
        "args": "",
        "result": None,
    }
    assert stderr.getvalue() == ""


def test_run_cli_executes_command_with_leading_slash_name(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    session.set_execute_command_result(type("Execution", (), {"result": "done"})())
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--command", "/deploy", "--command-args", "now"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert session.execute_command_calls == [("deploy", "now")]
    assert stdout.getvalue() == "done\n"
    assert stderr.getvalue() == ""


def test_run_cli_prints_non_jsonifiable_command_result(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    session.set_execute_command_result(type("Execution", (), {"result": {1, 2, 3}})())
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--command", "deploy"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert stdout.getvalue().strip().startswith("{")
    assert (
        "1" in stdout.getvalue()
        and "2" in stdout.getvalue()
        and "3" in stdout.getvalue()
    )
    assert "Error" not in stderr.getvalue()


def test_run_cli_executes_command_with_void_result_without_printing(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    session = FakeSession("session-1")
    session.set_execute_command_result(type("Execution", (), {"result": None})())
    runtime = FakeRuntime(session)
    stdout = StringIO()
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--command", "deploy"],
            stdin=StringIO(""),
            stdout=stdout,
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert session.execute_command_calls == [("deploy", "")]
    assert stdout.getvalue() == ""
    assert stderr.getvalue() == ""


def test_run_cli_reports_command_not_available(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenCommandSession(FakeSession):
        execute_command_async = None  # type: ignore[assignment]

    runtime = FakeRuntime(BrokenCommandSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--command", "deploy"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "command execution is not available." in stderr.getvalue()


def test_run_cli_reports_missing_command(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--command", "missing"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "command not found: missing" in stderr.getvalue()


def test_run_cli_reports_command_execution_errors(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenCommandSession(FakeSession):
        async def execute_command_async(self, invocation_name: str, args: str):
            raise RuntimeError("command failed")

    runtime = FakeRuntime(BrokenCommandSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--command", "deploy"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "command failed" in stderr.getvalue()


def test_run_cli_rejects_missing_prompt_outside_rpc(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            [],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert exit_code == 2

    asyncio.run(scenario())

    assert "prompt is required" in stderr.getvalue()


def test_run_cli_rejects_fork_without_restoring_a_session(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    stderr = StringIO()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--fork", "entry-1", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: FakeRuntime(FakeSession("session-1")),
        )
        assert exit_code == 2

    asyncio.run(scenario())

    assert "--fork requires --session" in stderr.getvalue()


@pytest.mark.parametrize("resume_flag", ["--session", "--continue"])
def test_run_cli_reports_fork_errors(tmp_path, resume_flag) -> None:
    from loushang.coding.cli.__main__ import run_cli

    class BrokenForkRuntime(FakeRuntime):
        async def fork_session(self, entry_id: str):
            raise RuntimeError(f"fork failed for {entry_id}")

    runtime = BrokenForkRuntime(FakeSession("session-1"))
    stderr = StringIO()

    async def scenario() -> None:
        args = ["--fork", "entry-1", "hello"]
        if resume_flag == "--session":
            args = ["--session", "session-1", *args]
        else:
            runtime.session_records = [
                SimpleNamespace(session_file=Path(f"/tmp/{resume_flag}-session.jsonl"))
            ]
            runtime.restore_session_calls = []
            args = [resume_flag, *args]

        exit_code = await run_cli(
            args,
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=stderr,
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
        )
        assert exit_code == 1

    asyncio.run(scenario())

    assert "fork failed" in stderr.getvalue()


def test_run_cli_applies_thinking_level_override(tmp_path) -> None:
    from loushang.coding.cli.__main__ import run_cli

    runtime = FakeRuntime(FakeSession("session-1"))
    print_runner = FakeRunner()

    async def scenario() -> None:
        exit_code = await run_cli(
            ["--thinking", "low", "hello"],
            stdin=StringIO(""),
            stdout=StringIO(),
            stderr=StringIO(),
            cwd=tmp_path,
            services=_fake_services(),
            runtime_builder=lambda **kwargs: runtime,
            print_runner=print_runner,
        )
        assert exit_code == 0

    asyncio.run(scenario())

    assert runtime.get_current_session().set_thinking_calls == ["low"]
