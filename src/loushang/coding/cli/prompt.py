from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import partial
from typing import Any, TextIO

from loushang.coding.adapters.harnesswork import create_coding_work_runtime
from loushang.coding.interaction.model_selection import ensure_usable_session_model
from loushang.harnesstui.conversation.agent_binding import (
    run_agent_plain_prompt,
    run_agent_plain_prompt_plan,
)
from loushang.harnesstui.conversation.plain_prompt_host import session_identity
from loushang.harnesswork import EventLogBackend
from loushang.harnesswork.integrations.session import (
    SessionWorkHostPort,
    SessionWorkRuntime,
    SessionWorkTurn,
)


async def run_prompt_command(
    *,
    runtime: Any,
    session: Any,
    prompt: str,
    stdout: TextIO,
    stderr: TextIO,
    images: list[object] | None = None,
    follow_up_messages: Sequence[str] = (),
    verbose: bool = False,
    work_event_log: EventLogBackend | None = None,
    work_runtime: SessionWorkRuntime | None = None,
    method_id: str | None = None,
    plan_id: str | None = None,
    step_id: str | None = None,
    step_index: int | None = None,
    step_title: str | None = None,
    planned_constraint: Mapping[str, object] | None = None,
    audit_policy: Mapping[str, object] | None = None,
    plan_facts: Mapping[str, object] | None = None,
    step_facts: Mapping[str, object] | None = None,
    dispose: bool = True,
) -> int:
    """Run one product prompt and render the stable coding transcript."""

    from loushang.coding.presentation.tui.plain import PlainCodingUiRenderer

    renderer = PlainCodingUiRenderer(stdout=stdout, stderr=stderr)
    first_turn = SessionWorkTurn(
        text=prompt,
        images=images,
        method_id=method_id,
        plan_id=plan_id,
        step_id=step_id,
        step_index=step_index,
        step_title=step_title,
        planned_constraint=planned_constraint,
        audit_policy=audit_policy,
        plan_facts=plan_facts,
        step_facts=step_facts,
    )

    return await SessionWorkHostPort.run_prompt(
        partial(
            run_agent_plain_prompt, runtime=runtime, renderer=renderer,
            prepare=lambda: ensure_usable_session_model(session), stderr=stderr,
            verbose=verbose, dispose=dispose,
        ),
        session=session, first_turn=first_turn, follow_up_messages=follow_up_messages,
        session_id=partial(session_identity, session), event_log=work_event_log,
        work_runtime=work_runtime, open_work=create_coding_work_runtime,
    )


async def run_prompt_plan_command(
    *,
    runtime: Any,
    session: Any,
    turns: Sequence[SessionWorkTurn],
    stdout: TextIO,
    stderr: TextIO,
    work_event_log: EventLogBackend,
    work_runtime: SessionWorkRuntime | None = None,
    verbose: bool = False,
    dispose: bool = True,
) -> int:
    """Render and execute a fixed MethodPlan as one Work-owned run."""

    from loushang.coding.presentation.tui.plain import PlainCodingUiRenderer

    renderer = PlainCodingUiRenderer(stdout=stdout, stderr=stderr)
    return await SessionWorkHostPort.run_prompt_plan(
        partial(
            run_agent_plain_prompt_plan, runtime=runtime, renderer=renderer,
            prepare=lambda: ensure_usable_session_model(session), stderr=stderr,
            verbose=verbose, dispose=dispose,
        ),
        session=session, turns=turns, session_id=partial(session_identity, session),
        event_log=work_event_log, work_runtime=work_runtime,
        open_work=create_coding_work_runtime,
    )


__all__ = ["run_prompt_command", "run_prompt_plan_command"]
