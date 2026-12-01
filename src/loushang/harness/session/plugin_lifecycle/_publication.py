"""Ephemeral exact-owner publication at the original Session graph boundary."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Generic, Protocol, TypeVar

from loushang.harness.capabilities import StagedResourceCompositionCandidate
from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt
from loushang.harness.session.capability_composition_inputs import (
    StagedSessionCapabilityOwnerGeneration,
    capture_owner_generation_receipts,
)

from ._owner_evidence import _receipt_identity

OwnerReceipts = tuple[OwnerGenerationRetirementReceipt, ...]
OwnerReceiptGroups = Mapping[str, OwnerReceipts]
OwnerGenerations = tuple[StagedSessionCapabilityOwnerGeneration, ...]
OwnerContributions = tuple[tuple[str, tuple[str, ...]], ...]
ReceiptT = TypeVar("ReceiptT")
ReceiptContraT = TypeVar("ReceiptContraT", contravariant=True)
MountedResource = Callable[[], StagedResourceCompositionCandidate | None]
OwnerCapture = Callable[[OwnerGenerations, MountedResource, bool], ReceiptT]


class _OwnerEvidenceTarget(Protocol[ReceiptContraT]):
    def prepare_owner_generations(self, receipts: ReceiptContraT) -> None: ...

    def publish_owner_generations(self, receipts: ReceiptContraT) -> None: ...

    def retire_owner_generations(self, receipts: ReceiptContraT) -> None: ...


class _ResourceEvidenceTarget(_OwnerEvidenceTarget[OwnerReceipts], Protocol):
    @property
    def owner_contributions(self) -> OwnerContributions: ...


class _BaseOwnerEvidence(Protocol):
    @property
    def management_lease(self) -> _ResourceEvidenceTarget | None: ...


class _CapabilityOwnerEvidence(Protocol):
    @property
    def management_leases(self) -> Mapping[str, _OwnerEvidenceTarget[OwnerReceipts]]: ...


class _OwnerPublicationHooks(Protocol):
    def prepare_from(
        self,
        generations: OwnerGenerations,
        candidate: StagedResourceCompositionCandidate | None,
    ) -> None: ...

    def commit_after_graph(self) -> None: ...

    def require_published(
        self,
        read_generations: Callable[[], OwnerGenerations],
        read_resource: MountedResource,
    ) -> None: ...


class _OwnerLeaseSet:
    """The original ordered fanout, shared with existing assembly facades."""

    def __init__(
        self, leases: Mapping[str, _OwnerEvidenceTarget[OwnerReceipts]]
    ) -> None:
        self._leases = leases

    def has_targets(self) -> bool:
        return bool(self._leases)

    def prepare_owner_generations(self, receipts: OwnerReceiptGroups) -> None:
        for plugin_id, lease in self._leases.items():
            lease.prepare_owner_generations(receipts.get(plugin_id, ()))

    def publish_owner_generations(self, receipts: OwnerReceiptGroups) -> None:
        for plugin_id, lease in self._leases.items():
            lease.publish_owner_generations(receipts.get(plugin_id, ()))

    def retire_owner_generations(self, receipts: OwnerReceiptGroups) -> None:
        for plugin_id, lease in self._leases.items():
            lease.retire_owner_generations(receipts.get(plugin_id, ()))


class _OwnerPublication(Generic[ReceiptT]):
    """One receipt value, flags and one pending publication error.

    This owns no journal or Graph. The original callers retain stage/commit
    order and the actual graph-retirement qualification for each group.
    """

    def __init__(
        self,
        target: _OwnerEvidenceTarget[ReceiptT],
        capture: OwnerCapture[ReceiptT],
        empty_receipts: ReceiptT,
        has_targets: Callable[[], bool] | None = None,
    ) -> None:
        self._target = target
        self._capture = capture
        self._receipts = empty_receipts
        self._has_targets = has_targets
        self._prepared = False
        self._published = False
        self._retired = False
        self._error: BaseException | None = None

    @property
    def receipts(self) -> ReceiptT:
        return self._receipts

    @property
    def prepared(self) -> bool:
        return self._prepared

    @property
    def published(self) -> bool:
        return self._published

    @property
    def retired(self) -> bool:
        return self._retired

    @property
    def publication_error(self) -> BaseException | None:
        return self._error

    def prepare_from(
        self,
        generations: OwnerGenerations,
        candidate: StagedResourceCompositionCandidate | None,
    ) -> None:
        # A present empty lease set still captures and becomes prepared.
        # Repeated stage does not reset previously successful flags.
        self._receipts = self._capture(generations, lambda: candidate, True)
        self._target.prepare_owner_generations(self._receipts)
        self._prepared = True

    def commit_after_graph(self) -> None:
        if self._receipts and not self._published:
            try:
                self._target.publish_owner_generations(self._receipts)
            except BaseException as error:
                self._error = error
            else:
                self._published = True

    def require_published(
        self,
        read_generations: Callable[[], OwnerGenerations],
        read_resource: MountedResource,
    ) -> None:
        if self._has_targets is not None and not self._has_targets():
            return
        error = self._error
        if error is not None:
            self._error = None
            raise error
        if not self._receipts:
            self._receipts = self._capture(read_generations(), read_resource, False)
        if not self._prepared:
            self._target.prepare_owner_generations(self._receipts)
            self._prepared = True
        if not self._published:
            self._target.publish_owner_generations(self._receipts)
            self._published = True

    def retire_after_graph(self) -> None:
        """Called at the original group's qualified retirement point only."""
        if not self._receipts or self._retired:
            return
        if not self._prepared:
            self._target.prepare_owner_generations(self._receipts)
            self._prepared = True
        self._target.retire_owner_generations(self._receipts)
        self._retired = True


def _single_owner_publication(
    read_base: Callable[[], _BaseOwnerEvidence | None],
    *,
    plugin_id: str,
    missing_candidate_message: str,
) -> _OwnerPublication[OwnerReceipts] | None:
    """Pin the original base lease while reading current mounted Resources."""
    assembly = read_base()
    if assembly is None or assembly.management_lease is None:
        return None

    def capture(
        generations: OwnerGenerations,
        read_resource: MountedResource,
        prepared: bool,
    ) -> OwnerReceipts:
        candidate = read_resource()
        receipts = capture_owner_generation_receipts(
            generations, plugin_id, prepared=prepared
        )
        base = read_base()
        if base is None or base.management_lease is None:
            return ()
        resource_ids = tuple(
            sorted(
                {
                    contribution_id
                    for owner_reference, contribution_ids in base.management_lease.owner_contributions
                    if owner_reference.startswith("resources.")
                    for contribution_id in contribution_ids
                }
            )
        )
        if resource_ids:
            if candidate is None:
                raise RuntimeError(missing_candidate_message)
            receipts.append(
                candidate.resource_owner_generation_retirement_receipt(
                    contribution_ids=resource_ids,
                )
            )
        return tuple(sorted(receipts, key=_receipt_identity))

    return _OwnerPublication(assembly.management_lease, capture, ())


def _owner_set_publication(
    read_capabilities: Callable[[], _CapabilityOwnerEvidence | None],
) -> _OwnerPublication[OwnerReceiptGroups] | None:
    """Pin the original Capability leases and capture current participating IDs."""
    capabilities = read_capabilities()
    if capabilities is None:
        return None

    def capture(
        generations: OwnerGenerations,
        _read_resource: MountedResource,
        prepared: bool,
    ) -> OwnerReceiptGroups:
        assembly = read_capabilities()
        plugin_ids = () if assembly is None else assembly.management_leases
        return {
            plugin_id: tuple(
                sorted(
                    capture_owner_generation_receipts(
                        generations, plugin_id, prepared=prepared
                    ),
                    key=_receipt_identity,
                )
            )
            for plugin_id in plugin_ids
        }

    target = _OwnerLeaseSet(capabilities.management_leases)
    return _OwnerPublication(target, capture, {}, target.has_targets)
