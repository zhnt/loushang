"""Capability-owner facet policy for a selected read-only Worker attempt.

This owner policy grants calls, not Provider graph publication. The existing
in-process Provider binding spec cannot represent a local Worker.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from re import Pattern
from types import MappingProxyType

from loushang.harness.capabilities.contracts import (
    CapabilityContractRange,
    CapabilityDefinition,
    CapabilityRequirement,
)
from loushang.harness.capabilities.provider_admission import (
    CapabilityProviderOwnerAuthority,
    CapabilityProviderOwnerPolicy,
    CapabilityProviderOwnerSnapshot,
)
from loushang.harness.capabilities.providers import CapabilityBundleProvider
from loushang.harness.worker.contracts import WorkerOperationError

from .capability_query import (
    CapabilityWorkerAuthorityV1,
    CapabilityWorkerBindingV1,
    CapabilityWorkerFacetGrantV1,
)


class CapabilityWorkerFacetOwnerError(WorkerOperationError):
    pass


class CapabilityWorkerFacetOwnerPolicy:
    """Bind exact owner facets and decoders to one Worker authority generation."""

    def __init__(
        self,
        *,
        definition: CapabilityDefinition,
        provider_owner: CapabilityProviderOwnerAuthority,
        binding: CapabilityWorkerBindingV1,
        facet_decoders: Mapping[str, Callable[[object], object]],
        current_owner_snapshot: Callable[[], CapabilityProviderOwnerSnapshot],
    ) -> None:
        if (
            not isinstance(definition, CapabilityDefinition)
            or not isinstance(provider_owner, CapabilityProviderOwnerAuthority)
            or not isinstance(binding, CapabilityWorkerBindingV1)
            or not isinstance(facet_decoders, Mapping)
            or not callable(current_owner_snapshot)
        ):
            raise TypeError("Capability Worker facet owner inputs are invalid")
        policy = provider_owner.policy
        if (
            definition.capability_id != policy.capability_id
            or definition.owner_id != policy.owner_id
            or binding.owner_id != definition.owner_id
            or binding.allowed_capability_ids != (definition.capability_id,)
            or binding.authority.owner_policy_revision != policy.policy_revision
            or binding.authority.revocation_epoch != policy.revocation_epoch
            or "local-worker-candidate" not in policy.allowed_source_trust_classes
            or definition.scope != "session"
            or definition.refresh_boundary != "sealed"
            or definition.phase != "final"
            or definition.authority_ceiling
            or policy.authority_ceiling
        ):
            raise CapabilityWorkerFacetOwnerError("worker_facet_owner_policy_mismatch")
        decoders = dict(facet_decoders)
        if set(decoders) != set(definition.facets) or any(
            not callable(decoder) for decoder in decoders.values()
        ):
            raise CapabilityWorkerFacetOwnerError(
                "worker_facet_owner_decoder_policy_invalid"
            )
        snapshot = provider_owner.snapshot()
        if current_owner_snapshot() != snapshot:
            raise CapabilityWorkerFacetOwnerError("worker_facet_owner_stale")
        self._definition = definition
        self._binding = binding
        self._current_owner_snapshot = current_owner_snapshot
        self._decoders = MappingProxyType(decoders)

    @property
    def binding(self) -> CapabilityWorkerBindingV1:
        return self._binding

    def current_authority(self) -> CapabilityWorkerAuthorityV1:
        try:
            snapshot = self._current_owner_snapshot()
        except Exception as exc:
            raise CapabilityWorkerFacetOwnerError(
                "worker_facet_owner_unavailable"
            ) from exc
        if (
            not isinstance(snapshot, CapabilityProviderOwnerSnapshot)
            or snapshot.capability_id != self._definition.capability_id
            or snapshot.owner_id != self._definition.owner_id
        ):
            raise CapabilityWorkerFacetOwnerError("worker_facet_owner_unavailable")
        return replace(
            self._binding.authority,
            owner_policy_revision=snapshot.policy_revision,
            revocation_epoch=snapshot.revocation_epoch,
        )

    def issue_read_only_facet(
        self, *, capability_id: str, facet_id: str
    ) -> tuple[CapabilityWorkerFacetGrantV1, Callable[[object], object]]:
        if capability_id != self._definition.capability_id:
            raise CapabilityWorkerFacetOwnerError(
                "worker_facet_owner_capability_unapproved"
            )
        decoder = self._decoders.get(facet_id)
        if decoder is None:
            raise CapabilityWorkerFacetOwnerError("worker_facet_owner_facet_unapproved")
        current = self.current_authority()
        if current != self._binding.authority:
            raise CapabilityWorkerFacetOwnerError("worker_facet_owner_stale")
        return (
            CapabilityWorkerFacetGrantV1(
                capability_id=capability_id,
                facet_id=facet_id,
                binding_fingerprint=self._binding.fingerprint,
                authority_fingerprint=current.fingerprint,
                owner_policy_revision=current.owner_policy_revision,
            ),
            decoder,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WorkerSymbolQueryProfile:
    """One sealed read-only Worker facet with an exact Provider and owner policy."""

    definition: CapabilityDefinition
    facet_id: str
    provider_id: str
    policy_revision: str
    selection_rule: str
    label: str
    max_result_chars: int
    symbol_pattern: Pattern[str]
    implementation_version: int
    requirement: CapabilityRequirement = field(init=False)

    def __post_init__(self) -> None:
        definition = self.definition
        if definition.facets != (self.facet_id,):
            raise ValueError(f"{self.label} requires exactly one Worker query facet")
        object.__setattr__(
            self, "requirement", CapabilityRequirement(
                capability=definition.capability_id,
                facets=definition.facets,
                compatible_contract=CapabilityContractRange.exact(definition.contract_version),
            ),
        )

    def provider_source_id(self, plugin_id: str) -> str:
        if not isinstance(plugin_id, str) or not plugin_id:
            raise ValueError(f"{self.label} Provider Plugin ID is invalid")
        return f"plugin:{plugin_id}"

    def provider(
        self, plugin_id: str, *, implementation_version: int | None = None
    ) -> CapabilityBundleProvider:
        """Describe the Provider governed by this same query-owner policy."""
        return CapabilityBundleProvider.for_definition(
            self.definition, provider_id=self.provider_id,
            implementation_version=(
                self.implementation_version if implementation_version is None else implementation_version
            ),
            source_id=self.provider_source_id(plugin_id), selection_rule=self.selection_rule,
        )

    def owner_authority(self) -> CapabilityProviderOwnerAuthority:
        return CapabilityProviderOwnerAuthority(
            CapabilityProviderOwnerPolicy(
                capability_id=self.definition.capability_id,
                owner_id=self.definition.owner_id,
                policy_revision=self.policy_revision,
                revocation_epoch=0,
                allowed_provider_ids=(self.provider_id,),
                allowed_source_trust_classes=("local-worker-candidate",),
                authority_ceiling=(),
                allowed_execution_models=("local_worker",),
            )
        )

    def validate_symbol(self, symbol: object) -> str:
        if not isinstance(symbol, str) or self.symbol_pattern.fullmatch(symbol) is None:
            raise ValueError(f"{self.label} symbol is invalid")
        return symbol

    def decode_text(self, value: object) -> str:
        if type(value) is not dict or set(value) != {"text"}:
            raise ValueError(f"{self.label} result is invalid")
        result = value["text"]
        if not isinstance(result, str) or not result or len(result) > self.max_result_chars:
            raise ValueError(f"{self.label} text is invalid")
        return result

    def bind_owner(
        self,
        *,
        binding: CapabilityWorkerBindingV1,
        provider_owner: CapabilityProviderOwnerAuthority,
        current_owner_snapshot: Callable[[], CapabilityProviderOwnerSnapshot],
    ) -> CapabilityWorkerFacetOwnerPolicy:
        if provider_owner.policy != self.owner_authority().policy:
            raise ValueError(f"{self.label} owner policy is not approved")
        return CapabilityWorkerFacetOwnerPolicy(
            definition=self.definition,
            provider_owner=provider_owner,
            binding=binding,
            facet_decoders={self.facet_id: self.decode_text},
            current_owner_snapshot=current_owner_snapshot,
        )


__all__ = [
    "CapabilityWorkerFacetOwnerError",
    "CapabilityWorkerFacetOwnerPolicy",
    "WorkerSymbolQueryProfile",
]
