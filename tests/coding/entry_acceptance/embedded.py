"""Exercise the embedded Coding session with its own approval presenter."""

import asyncio
from dataclasses import replace

from loushang.ai.api_registry import get_default_api_registry
from loushang.coding.composition.bootstrap import create_agent_session
from loushang.coding.session.manager import SessionManager
from loushang.harness.approval import DenyApprovalResolver, InteractiveApprovalResolver
from loushang.harness.policy.engine import PolicyEngine

from ..test_current_session_goal import _model
from ..test_hosted_interactive_goal import _HostedTaskAdapter
from .sample import PROMPTS, Sample


async def embedded(root, approve):
    workspace = root / "workspace"
    workspace.mkdir()
    sample = Sample(workspace, approve)
    adapter = _HostedTaskAdapter(workspace)
    adapter.invoke_prepared_raw = sample.model
    registry = get_default_api_registry()
    resolver = InteractiveApprovalResolver(fallback=DenyApprovalResolver())

    async def respond(request):
        assert len(resolver.pending_permissions()) == 1
        sample.check_request(request["action"], request["risk"], request["arguments"])
        assert await resolver.handle_result(request["action_id"], approved=approve)

    resolver.set_request_presenter(respond)
    registry.register_api_adapter(adapter, source_id=adapter.api)
    try:
        manager = await SessionManager.new(
            session_dir=root / "sessions", cwd=str(workspace), persist=True
        )
        session = create_agent_session(
            session_manager=manager,
            model=replace(_model(), api=adapter.api),
            approval_resolver=resolver,
            tool_policy_evaluator=PolicyEngine(ask_tools=("bash",)),
        )
        try:
            sample.mark("open")

            def observe(event):
                sample.observe()
                sample.counts["events"] += 1

            remove = session.subscribe(observe)
            try:
                await asyncio.sleep(0.5)
                sample.mark("idle")
                sample.start_turn = True
                for index, text in enumerate(PROMPTS):
                    await session.prompt(text)
                    sample.mark(index)
                sample.verify(session)
            finally:
                remove()
        finally:
            await session.dispose()
            sample.mark("released")
    finally:
        registry.unregister_api_adapters(adapter.api)
    return sample
