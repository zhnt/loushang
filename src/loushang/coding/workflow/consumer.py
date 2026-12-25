"""Borrow one leased workflow factory without exposing the Session."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol, cast

from loushang.harness.capabilities.contracts import CapabilityRequirement
from loushang.harness.capabilities.graph_runtime import CapabilityFacetSet
from loushang.harness.e2etesting.protocols import WorkflowAdapter

from .policy import REQUIREMENT


class WorkflowSession(Protocol):
    async def prepare_model_call_runtime(self) -> None: ...
    def require_current_capability_component_activations(self) -> None: ...
    def capture_host_product_consumer(
        self, requirement: CapabilityRequirement
    ) -> CapabilityFacetSet: ...


class OwnedAdapter(WorkflowAdapter, Protocol):
    def close(self) -> None: ...


class Factory(Protocol):
    def __call__(self) -> OwnedAdapter: ...


def _check_call(value: object, *args: object, asynchronous: bool = False) -> None:
    if not callable(value) or inspect.iscoroutinefunction(value) != asynchronous:
        raise TypeError("Invalid workflow provider operation")
    inspect.signature(value).bind(*args)


class _Prompt:
    def __init__(self, owner: WorkflowConsumer, adapter: OwnedAdapter) -> None:
        self.owner = owner
        self.adapter: OwnedAdapter | None = adapter

    async def run_prompt(self, prompt: str) -> str:
        if self.adapter is None:
            raise RuntimeError("Closed workflow adapter")
        self.owner.require_factory()
        text = await self.adapter.run_prompt(prompt)
        task = asyncio.current_task()
        if task is not None and task.cancelling():
            raise asyncio.CancelledError
        self.owner.require_factory()
        if not isinstance(text, str):
            raise TypeError("Expected workflow response text")
        return text


class WorkflowConsumer:
    def __init__(self, session: WorkflowSession) -> None:
        self.session = session
        session.require_current_capability_component_activations()
        self.lease = session.capture_host_product_consumer(REQUIREMENT)
        self._seen: list[OwnedAdapter] = []
        _check_call(self.require_factory())

    def require_factory(self) -> Factory:
        self.session.require_current_capability_component_activations()
        return cast(Factory, self.lease.require("factory"))

    @contextmanager
    def borrow(self) -> Iterator[WorkflowAdapter]:
        adapter = self.require_factory()()
        if any(adapter is item for item in self._seen):
            raise RuntimeError("Reused workflow adapter")
        self._seen.append(adapter)
        wrapper = _Prompt(self, adapter)
        try:
            close = adapter.close
            _check_call(close)
        except Exception as error:
            if inspect.iscoroutine(adapter):
                adapter.close()
            raise RuntimeError("Workflow adapter has no valid close") from error
        try:
            _check_call(adapter.run_prompt, "", asynchronous=True)
            yield wrapper
        finally:
            wrapper.adapter = None
            result = close()
            if result is not None:
                if inspect.iscoroutine(result):
                    result.close()
                raise TypeError("Expected synchronous workflow close")
