"""Fresh-process Product Worker crash entry points for native recovery tests."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

from loushang.agent import synthetic_model_transport
from loushang.ai.event_stream.stream import AssistantMessageEventStream
from loushang.ai.model import Capabilities, Model
from loushang.ai.types import AssistantMessage, TextPart, ToolCall, Usage
from loushang.coding.composition.bootstrap import create_agent_session, create_services
from loushang.coding.package.worker_tool_identity import CODING_WORKER_QUERY_TOOL_NAME
from loushang.coding.session.manager import SessionManager
from loushang.harness.config.agent import SettingsManager

WORKER_PLUGIN_ID = "reviewworker"


def _run_independent_ordinary_worker_turn_crash(
    workspace_path: str,
    transcript_dir_path: str,
    platform_home_path: str | None = None,
) -> None:
    """Crash a real Coding turn after its Product Worker Tool has answered."""

    from loushang.coding.package import product_runtime as package_product_runtime

    def report_stage(stage: str) -> None:
        print(f"independent-worker-crash:{stage}", flush=True)

    report_stage("imports-ready")
    workspace = Path(workspace_path)
    package_product_runtime.version = lambda _distribution: "2.0.0"
    platform_home = (
        workspace.parent / "private-home"
        if platform_home_path is None
        else Path(platform_home_path)
    )
    os.environ["LOUSHANG_HOME"] = str(platform_home)
    settings = SettingsManager(
        global_settings_path=workspace.parent / "global-settings.json",
        project_settings_path=workspace / ".loushang" / "settings.json",
    )
    manager = asyncio.run(
        SessionManager.new_with_composition(
            session_dir=Path(transcript_dir_path),
            cwd=str(workspace),
            session_id="worker-independent-ordinary-crash",
            defer_materialization=False,
        )
    )
    assert manager.get_session_file() is not None
    report_stage("transcript-ready")
    model = Model(
        id="independent-ordinary-worker",
        name="Independent Ordinary Worker",
        provider="test",
        endpoint="test",
        capabilities=Capabilities(
            input=("text",), context_window=128_000, max_tokens=4_096
        ),
    )
    calls = 0

    @synthetic_model_transport
    async def worker_turn_stream(model, context, options=None):
        del model, options
        nonlocal calls
        calls += 1
        if calls == 2:
            answered = any(
                getattr(message, "role", None) == "toolResult"
                and any(
                    isinstance(part, TextPart) and part.text == "Review symbol"
                    for part in message.content
                )
                for message in context.messages
            )
            report_stage("tool-result-observed" if answered else "tool-result-missing")
            os._exit(0 if answered else 92)
        message = AssistantMessage(
            endpoint="test",
            role="assistant",
            content=[
                ToolCall(
                    type="toolCall",
                    id="worker-independent-ordinary-query",
                    name=CODING_WORKER_QUERY_TOOL_NAME,
                    arguments={"symbol": "review"},
                )
            ],
            api="test",
            provider="test",
            model="independent-ordinary-worker",
            response_id=None,
            usage=Usage(
                input=0,
                output=0,
                cache_read=0,
                cache_write=0,
                total_tokens=0,
                cost={},
            ),
            stop_reason="toolUse",
            error_message=None,
            timestamp=0.0,
        )
        stream = AssistantMessageEventStream()
        stream.push({"type": "done", "reason": "toolUse", "message": message})
        return stream

    session = create_agent_session(
        session_manager=manager,
        model=model,
        stream_fn=worker_turn_stream,
        services=create_services(settings_manager=settings),
        worker_candidate_plugin_id=WORKER_PLUGIN_ID,
        worker_query_turn_tool=True,
    )
    report_stage("session-created")

    async def run_turn() -> None:
        await session.prepare_model_call_runtime()
        report_stage("runtime-prepared")
        await session.prompt("Query review before independent crash")

    asyncio.run(run_turn())
    raise AssertionError("Independent ordinary Worker turn did not crash")


def _run_independent_registered_worker_crash(
    workspace_path: str, transcript_dir_path: str
) -> None:
    """Exit after the Product has committed C5 registration, before effect."""

    from loushang.harness.package_product._worker_history_access import (
        CodingProductWorkerActivationStateStore,
    )

    original = CodingProductWorkerActivationStateStore.compare_and_swap

    def crash_after_register(self, *, expected_revision, document):
        committed = original(
            self, expected_revision=expected_revision, document=document
        )
        if committed and any(
            isinstance(item, dict) and item.get("phase") == "registered"
            for item in document["attempts"].values()
        ):
            os._exit(0)
        return committed

    CodingProductWorkerActivationStateStore.compare_and_swap = crash_after_register
    _run_independent_ordinary_worker_turn_crash(workspace_path, transcript_dir_path)
