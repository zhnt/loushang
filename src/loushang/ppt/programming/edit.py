"""One edit at a time in a host-admitted, exclusive PPT workspace."""

import asyncio
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import cast

from loushang.harness.capabilities.contracts import (
    CapabilityContractRange,
    CapabilityRequirement,
)
from loushang.harness.capabilities.graph_runtime import CapabilityFacetSet
from loushang.harness.capabilities.workspace_contracts import WORKSPACE_EDIT_FACET
from loushang.harness.workspace.operations import EditOperations, resolve_operation
from loushang.ppt.document import Outline, parse_outline

EDIT = CapabilityRequirement(
    capability="harness.workspace",
    facets=(WORKSPACE_EDIT_FACET,),
    compatible_contract=CapabilityContractRange.exact(1),
)


def _port(lease: CapabilityFacetSet) -> EditOperations:
    if lease.requirement != EDIT:
        raise ValueError("Expected a workspace edit lease")
    return cast(EditOperations, lease.require(WORKSPACE_EDIT_FACET))


class Outcome(Enum):
    UNCHANGED = "unchanged"
    UNKNOWN = "unknown"
    COMMITTED = "committed"


@dataclass(slots=True, frozen=True)
class Revision:
    path: Path
    original: str = field(repr=False)
    candidate: str = field(repr=False)

    outline: Outline = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if (
            self.path.name != "outline.txt"
            or not self.path.is_absolute()
            or ".." in self.path.parts
        ):
            raise ValueError("Expected the admitted outline.txt")
        parse_outline(self.original)
        object.__setattr__(self, "outline", parse_outline(self.candidate))
        if self.original == self.candidate:
            raise ValueError("Edit must change the document")

    @classmethod
    def replace(cls, root: Path, original: str, old: str, new: str) -> "Revision":
        position = original.find(old)
        if not old or position < 0 or original.find(old, position + 1) >= 0:
            raise ValueError("Expected one literal match")
        return cls(
            root / "outline.txt",
            original,
            original[:position] + new + original[position + len(old) :],
        )


class EditAttempt:
    def __init__(self, revision: Revision) -> None:
        self.revision = revision
        self.outcome = Outcome.UNCHANGED
        self._started = False
        self._settled = False
        self._lease: CapabilityFacetSet | None = None

    async def _write(self, lease: CapabilityFacetSet) -> None:
        revision = self.revision
        port = _port(lease)
        self.outcome = Outcome.UNKNOWN
        await resolve_operation(
            port.write_text(revision.path, revision.candidate, newline="")
        )
        self.outcome = Outcome.COMMITTED

    async def commit(self, lease: CapabilityFacetSet) -> Outline:
        if self._started:
            raise RuntimeError("Edit attempt already used")
        self._started = True
        self._lease = lease
        try:
            rev = self.revision
            if (
                await resolve_operation(_port(lease).read_text(rev.path, newline=""))
                != rev.original
            ):
                raise ValueError("Outline changed before edit")
            task = asyncio.create_task(self._write(lease))
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                # The provider may commit even after the caller cancels.
                settled = asyncio.gather(task, return_exceptions=True)
                while not settled.done():
                    try:
                        await asyncio.shield(settled)
                    except asyncio.CancelledError:
                        continue
                raise
            return rev.outline
        finally:
            self._settled = True

    async def reconcile(self, lease: CapabilityFacetSet) -> Outcome:
        if (
            not self._settled
            or self.outcome is not Outcome.UNKNOWN
            or lease is self._lease
        ):
            raise RuntimeError(
                "Reconciliation needs a settled unknown edit and a fresh lease"
            )
        rev = self.revision
        actual = await resolve_operation(_port(lease).read_text(rev.path, newline=""))
        if actual == rev.candidate:
            self.outcome = Outcome.COMMITTED
        elif actual == rev.original:
            self.outcome = Outcome.UNCHANGED
        return self.outcome
