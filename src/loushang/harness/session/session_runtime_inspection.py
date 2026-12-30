"""Read-only runtime inspection and Capability explanation for AgentProductSession."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal, cast

from loushang.foundation.json import JSONValue
from loushang.harness.capabilities import (
    CapabilityFacetSet,
    CapabilityGraphExplanation,
    EffectiveRuntimeDiff,
    EffectiveRuntimeView,
    RegistrationExplanation,
    RegistrationInventoryEntry,
    RuntimeProfileSlotExplanation,
)
from loushang.harness.capabilities.contracts import CapabilityRequirement
from loushang.harness.runtime import ResolvedRuntimeProfile
from loushang.harness.session.capability_composition_inputs import (
    SessionCapabilityCompositionInputs,
)

if TYPE_CHECKING:
    from loushang.harness.session.agent_product import AgentProductSession


class SessionRuntimeInspection:
    """Read-only projections over the Session's pinned Capability graph and registrations."""

    def __init__(self, session: AgentProductSession) -> None:
        self._session = session

    def capability_profile(self) -> ResolvedRuntimeProfile:
        """Return the final resolved Session capability profile."""
        provider = self._session._capability_profile_provider
        if provider is None:
            raise RuntimeError("Session capability profile has been disposed.")
        return provider()

    def capture_host_product_consumer(
        self, requirement: CapabilityRequirement
    ) -> CapabilityFacetSet:
        """Capture a Product-owned Consumer declared in this Session input.

        The selected external Provider and its exact facet requirement must
        have been pinned before graph preparation. A caller cannot invent a
        new root or gain additional facets after publication.
        """
        if not isinstance(requirement, CapabilityRequirement):
            raise TypeError("Product Consumer requirement is invalid")
        session = self._session
        inputs = session._capability_composition_inputs
        if inputs is None or requirement not in inputs.host_consumer_requirements:
            raise ValueError("Product Consumer requirement was not selected")
        return session._capability_graph_runtime.capture(requirement)

    def get_effective_runtime_view(
        self,
        *,
        model_input_snapshot_id: str | None = None,
    ) -> EffectiveRuntimeView:
        """Compose current runtime facts without claiming one atomic clock."""
        return self._session._model_call_runtime.effective_view(
            self.capability_profile().snapshot(),
            model_input_snapshot_id=model_input_snapshot_id,
        )

    def explain_runtime_capability(
        self,
        capability_id: str,
        *,
        model_input_snapshot_id: str | None = None,
    ) -> CapabilityGraphExplanation:
        return self._session._model_call_runtime.explain_capability(
            self.capability_profile().snapshot(),
            capability_id,
            model_input_snapshot_id=model_input_snapshot_id,
        )

    def explain_runtime_profile_slot(
        self,
        slot: str,
        *,
        model_input_snapshot_id: str | None = None,
    ) -> RuntimeProfileSlotExplanation:
        return self._session._model_call_runtime.explain_profile_slot(
            self.capability_profile().snapshot(),
            slot,
            model_input_snapshot_id=model_input_snapshot_id,
        )

    def explain_runtime_registration(
        self,
        registration_id: str,
        *,
        model_input_snapshot_id: str | None = None,
    ) -> RegistrationExplanation:
        return self._session._model_call_runtime.explain_registration(
            self.capability_profile().snapshot(),
            registration_id,
            model_input_snapshot_id=model_input_snapshot_id,
        )

    def diff_effective_runtime(
        self,
        before: EffectiveRuntimeView,
        after: EffectiveRuntimeView,
    ) -> EffectiveRuntimeDiff:
        return self._session._model_call_runtime.diff(before, after)

    def effective_runtime_to_json(
        self,
        value: EffectiveRuntimeView
        | EffectiveRuntimeDiff
        | CapabilityGraphExplanation
        | RuntimeProfileSlotExplanation
        | RegistrationExplanation,
    ) -> dict[str, JSONValue]:
        return self._session._model_call_runtime.to_json(value)

    def effective_registration_entries(
        self,
    ) -> tuple[RegistrationInventoryEntry, ...]:
        return effective_registration_entries(self._session)

    def evaluate_capability_composition_change(
        self,
        candidate: SessionCapabilityCompositionInputs | None,
    ) -> Literal["no_change", "restart_required"]:
        """A live sealed Session never hot-swaps its pinned plugin graph."""
        current = self._session._capability_composition_inputs
        if current is None or candidate is None:
            return "no_change" if current is candidate else "restart_required"
        return current.compare(candidate)


def effective_registration_entries(
    session: AgentProductSession,
) -> tuple[RegistrationInventoryEntry, ...]:
    """Read current registrations and pending retirement facts in attachment order."""
    tool_registry = session._tool_registry
    if tool_registry is None:
        tool_registry = session._composition.tool_controller.tool_registry
    raw = [
        (*item, "effective")
        for item in (
            tool_registry.registration_inventory
            if tool_registry is not None
            else ()
        )
    ]
    command_generations = getattr(
        session,
        "_command_generation_registry",
        None,
    )
    raw.extend(
        (*item, "effective")
        for item in (
            command_generations.registration_inventory
            if command_generations is not None
            else ()
        )
    )
    raw.extend(
        (*item, "effective")
        for item in getattr(
            session._extension_runner,
            "registration_inventory",
            (),
        )
    )
    raw.extend(
        (*item, "pending_retirement")
        for item in getattr(
            session._extension_runner,
            "retired_registration_inventory",
            (),
        )
    )
    entries: dict[str, RegistrationInventoryEntry] = {}
    for owner, identity, state, attachment in raw:
        if state == "disposed":
            continue
        entry = RegistrationInventoryEntry(
            registration_id=identity.registration_id,
            surface=identity.surface,
            public_key=identity.public_key,
            owner_kind=owner.owner_kind,
            owner_id=owner.owner_id,
            runtime_id=owner.runtime_id,
            owner_generation=owner.generation,
            attachment=cast(Literal["effective", "pending_retirement"], attachment),
            state=state,
        )
        existing = entries.get(entry.registration_id)
        if existing is not None and not _same_registration_identity(
            existing, entry
        ):
            raise RuntimeError(
                "registration id maps to conflicting Session inventory entries"
            )
        entries[entry.registration_id] = entry
    return tuple(entries.values())


def _same_registration_identity(
    left: RegistrationInventoryEntry,
    right: RegistrationInventoryEntry,
) -> bool:
    return (
        left.registration_id,
        left.surface,
        left.public_key,
        left.owner_kind,
        left.owner_id,
        left.runtime_id,
        left.owner_generation,
    ) == (
        right.registration_id,
        right.surface,
        right.public_key,
        right.owner_kind,
        right.owner_id,
        right.runtime_id,
        right.owner_generation,
    )
