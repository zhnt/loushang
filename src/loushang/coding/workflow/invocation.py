"""One opt-in, one captured matrix and one ordinary runtime."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from contextlib import AbstractContextManager, ExitStack
from pathlib import Path
from typing import Any

from loushang.coding.composition.bootstrap import build_extended_runtime
from loushang.coding.runtime.agent_session_runtime import AgentSessionRuntime
from loushang.harness.capabilities.component_host import CapabilityComponentHost
from loushang.harness.e2etesting.protocols import WorkflowAdapter
from loushang.harness.e2etesting.schema import Workflow
from loushang.harness.runtime import await_owned_task
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityCompositionInputs,
)

from .composition import join
from .consumer import WorkflowConsumer
from .policy import PINS, approve


class WorkflowInvocation:
    def __init__(self, args: tuple[str, ...]) -> None:
        name = args[0].partition("=")[2]
        if (
            name not in PINS
            or len(args) not in (3, 5)
            or args[1] != "--prompt-steps"
            or not args[2]
            or args[2].startswith("-")
            or args[3:] not in ((), ("--mode", "json"))
        ):
            raise ValueError(
                "Expected --workflow-provider=echo|upper --prompt-steps PATH [--mode json]"
            )
        self._name = name
        self._path = Path(args[2])
        self._root: Path | None = None
        self._workflows: tuple[Workflow, ...] = ()
        self._custody = ExitStack()
        self._runtime: AgentSessionRuntime | None = None
        self._consumer: WorkflowConsumer | None = None
        self._claimed = False

    async def retire(self, runtime: object) -> None:
        if self._runtime is None or runtime is not self._runtime:
            raise ValueError("Unexpected workflow runtime")
        await self._runtime.dispose_session_runtime()
        self._runtime = None

    async def finish(self) -> None:
        # The ordinary host calls retire. A failed handoff or shutdown leaves
        # the same runtime here for another attempt before storage release.
        if self._runtime is not None:
            await self.retire(self._runtime)
        self._custody.close()

    async def run(self, entry: Awaitable[int]) -> int:
        try:
            return await entry
        finally:
            try:
                await await_owned_task(asyncio.create_task(self.finish()))
            except Exception as error:
                raise WorkflowRetirementPending(self) from error

    def capture(self, root: Path, path: Path, workflows: tuple[Workflow, ...]) -> None:
        if path != self._path or self._root is not None:
            raise ValueError("Unexpected workflow capture")
        self._root = root
        self._workflows = workflows

    def builder(
        self, cwd: Path, path: str | None
    ) -> Callable[..., AgentSessionRuntime]:
        if (
            not self._workflows
            or cwd.resolve() != self._root
            or path is None
            or Path(path) != self._path
        ):
            raise ValueError("Missing captured workflow plan")

        def build(**options: Any) -> AgentSessionRuntime:
            if self._runtime is not None:
                raise RuntimeError("Workflow runtime already constructed")
            self._runtime = build_extended_runtime(self._extend, **options)
            return self._runtime

        return build

    def _extend(
        self, inputs: SessionCapabilityCompositionInputs
    ) -> tuple[SessionCapabilityCompositionInputs, CapabilityComponentHost]:
        if not self._workflows or self._claimed or inputs.product_id != "coding":
            raise ValueError("Invalid workflow composition")
        self._claimed = True
        approved = approve(
            self._name, inputs.product_composition.authority_context, self._custody
        )
        return join(inputs, approved)

    async def dispatch(
        self, root: Path, path: Path, session: object
    ) -> tuple[Workflow, ...]:
        if (
            not self._workflows
            or not self._claimed
            or root != self._root
            or path != self._path
            or self._runtime is None
            or session is not self._runtime.session
        ):
            raise ValueError("Inactive workflow plan")
        workflows, self._workflows = self._workflows, ()
        current = self._runtime.session
        await current.prepare_model_call_runtime()
        self._consumer = WorkflowConsumer(current)
        return workflows

    def borrow(self) -> AbstractContextManager[WorkflowAdapter]:
        if self._consumer is None:
            raise ValueError("Inactive workflow consumer")
        return self._consumer.borrow()

    def release(self) -> None:
        self._consumer = None


class WorkflowRetirementPending(RuntimeError):
    """Keep the original owner and its journals reachable on repeated failure."""

    def __init__(self, owner: WorkflowInvocation) -> None:
        super().__init__("Workflow runtime retirement is pending")
        self.retry = owner.finish
