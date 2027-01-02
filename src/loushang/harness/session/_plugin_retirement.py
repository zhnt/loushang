"""Report exact Session owner retirement through the existing ledger ports."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Protocol

from loushang.harness.plugin_management.instance_runtime import (
    PluginInstanceRuntimeSnapshotV1,
)
from loushang.harness.plugin_management.retirement_sets import (
    PluginOwnerRetirementOutcomeV1,
    PluginOwnerRetirementPlanV1,
    PluginOwnerRetirementTargetV1,
)

if TYPE_CHECKING:
    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeInventorySnapshotV1,
    )
    from loushang.harness.plugin_management.retirement import PluginRetirementIntentV1
    from loushang.harness.plugin_management.retirement_sets import (
        PluginRetirementSetInventorySnapshotV1,
        PluginRetirementSetLedger,
        _OutcomeBudget,
    )
    from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
    from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt


OwnerRetirementUnavailableReason = Literal[
    "set_unavailable", "plan_unavailable", "outcome_unavailable",
]


class RetiredOwnerFamilyView(Protocol):
    @property
    def receipts(self) -> tuple[OwnerGenerationRetirementReceipt, ...]: ...

    @property
    def retirement_outcome_reference(self) -> str | None: ...


class OwnerRetirementEvidenceSource(Protocol):
    def retired_families_for_instance(
        self,
        instance_revision_ref: PluginInstanceRevisionRef,
    ) -> tuple[RetiredOwnerFamilyView, ...]: ...


@dataclass(frozen=True, slots=True)
class OwnerRetirementReportPolicy:
    closure_namespace: str
    outcome_namespace: str
    success_result_code: str
    unavailable_error: Callable[[OwnerRetirementUnavailableReason], Exception]


def report_exact_owner_retirement(
    intent: PluginRetirementIntentV1,
    runtime_snapshot: PluginInstanceRuntimeInventorySnapshotV1 | PluginInstanceRuntimeSnapshotV1,
    *,
    retirement_sets: PluginRetirementSetLedger,
    owner_evidence: OwnerRetirementEvidenceSource,
    policy: OwnerRetirementReportPolicy,
    plan_progress: Callable[[], AbstractContextManager[None]] = nullcontext,
    batch_progress: Callable[[], AbstractContextManager[None]] | None = None,
    budget: _OutcomeBudget | None = None,
    inventory: PluginRetirementSetInventorySnapshotV1 | None = None,
) -> None:
    """Report or wait; callers retain locking, cleanup and family release.

    The evidence source retains its original loading and repair behavior.
    Returning None does not certify that any runtime or lease has retired.
    """

    source = inventory if inventory is not None else retirement_sets.snapshot()
    retirement_set = source.retirement_set(intent.retirement_id)
    if retirement_set is None or retirement_set.intent != intent:
        raise policy.unavailable_error("set_unavailable")
    if isinstance(runtime_snapshot, PluginInstanceRuntimeSnapshotV1):
        if (
            runtime_snapshot.instance_revision_ref != intent.instance_revision_ref
            or runtime_snapshot.state != "DRAINING"
            or runtime_snapshot.retirement_intent != intent
        ):
            raise ValueError("Retirement requires the matching draining instance")
        direct = runtime_snapshot.activation.direct_host_family.family_id
        if any(key != direct for key in runtime_snapshot.open_family_ids):
            return
    elif retirement_set.plan is None and any(
        family.lease_kind == "session_membership"
        and any(
            member.instance_revision_ref == intent.instance_revision_ref
            for member in family.members
        )
        for family in runtime_snapshot.open_families
    ):
        # A family that acquired before cutover may still publish its exact
        # owner generations. Seal only after all Session families retire their
        # receipts or close without publishing.
        return
    families = owner_evidence.retired_families_for_instance(
        intent.instance_revision_ref
    )
    # A completed inventory is pinned through settlement. Decoding it already
    # verified the canonical target IDs, order, uniqueness, plan ID and state.
    # Match every source field below without building a second plan.
    verified_plan = (
        retirement_set.plan
        if inventory is not None and retirement_set.state == "succeeded"
        else None
    )
    if verified_plan is not None:
        canonical_targets = verified_plan.targets
    else:
        targets = (
            PluginOwnerRetirementTargetV1.create(
                owner_reference=receipt.owner_reference,
                owner_generation_reference=receipt.owner_generation_reference,
                retirement_handle=receipt.retirement_handle,
                contribution_ids=receipt.contribution_ids,
            )
            for family in families
            for receipt in family.receipts
        )
        canonical_targets = tuple(sorted(targets, key=lambda item: item.target_id))
    closure_digest = hashlib.sha256(
        repr(tuple(item.target_id for item in canonical_targets)).encode("utf-8")
    ).hexdigest()
    closure = f"{policy.closure_namespace}:{closure_digest}"
    if verified_plan is not None:
        if verified_plan.owner_closure_reference != closure:
            raise policy.unavailable_error("plan_unavailable")
        committed = retirement_set
    else:
        plan = PluginOwnerRetirementPlanV1.create(
            retirement_id=intent.retirement_id,
            owner_closure_reference=closure,
            targets=canonical_targets,
        )
        with plan_progress():
            committed = (
                retirement_sets.commit_plan(plan)
                if budget is None
                else retirement_sets.commit_plan(plan, budget=budget)
            )
    if committed.plan is None:
        raise policy.unavailable_error("plan_unavailable")
    outcome_references = {
        (
            receipt.owner_reference,
            receipt.owner_generation_reference,
            receipt.retirement_handle,
            receipt.contribution_ids,
        ): family.retirement_outcome_reference
        for family in families
        for receipt in family.receipts
    }
    # Equal cardinality also rejects duplicate receipts hidden by the map.
    if (
        len(outcome_references) != len(committed.plan.targets)
        or len(outcome_references) != sum(len(family.receipts) for family in families)
    ):
        raise policy.unavailable_error("plan_unavailable")
    outcomes = []
    for position, target in enumerate(committed.plan.targets):
        key = (
            target.owner_reference,
            target.owner_generation_reference,
            target.retirement_handle,
            target.contribution_ids,
        )
        if key not in outcome_references:
            raise policy.unavailable_error("plan_unavailable")
        outcome_reference = outcome_references.pop(key)
        if outcome_reference is None:
            raise policy.unavailable_error("outcome_unavailable")
        identity = hashlib.sha256(
            repr((intent.retirement_id, target.target_id)).encode("utf-8")
        ).hexdigest()
        expected = PluginOwnerRetirementOutcomeV1(
            retirement_id=intent.retirement_id,
            target_id=target.target_id,
            operation_id=f"{policy.outcome_namespace}:{identity}",
            idempotency_key=f"{policy.outcome_namespace}:{identity}",
            attempt=1,
            disposition="succeeded",
            result_code=policy.success_result_code,
            owner_outcome_reference=outcome_reference,
        )
        if verified_plan is not None:
            if committed.latest_outcomes[position] != expected:
                raise policy.unavailable_error("outcome_unavailable")
        else:
            outcomes.append(expected)
    if outcomes:
        retirement_sets.record_outcomes(
            tuple(outcomes), batch_progress=batch_progress, budget=budget,
        )
