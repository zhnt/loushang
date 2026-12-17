"""Session family membership and exact-owner retirement over existing authorities."""

from __future__ import annotations

import hashlib
import json
import secrets
from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from time import monotonic
from typing import TYPE_CHECKING, Generic, Protocol, Self, TypeVar

from loushang.harness.journal import JournalLockUnavailable, journal_file_lock
from loushang.harness.journal._lookup import _identity
from loushang.harness.package_product import _legacy_runtime
from loushang.harness.plugin_management import (
    PluginInstallationKeyV1,
    PluginInstanceLeaseFamilyReleaseV1,
    PluginInstanceLeaseFamilyV1,
    PluginPackageRevisionRefV1,
    PluginRetirementIntentLedger,
)
from loushang.harness.plugin_management.assembly import (
    _complete_settled_host_retirement,
    _LegacyPluginManagementLifecycle,
    _SettledHostRetirementPolicy,
)
from loushang.harness.plugin_management.instance_runtime import (
    PluginInstanceRuntimeInventorySnapshotV1,
    PluginInstanceRuntimeLedger,
    _FamilyAdmission,
)
from loushang.harness.plugin_management.retirement import PluginRetirementIntentV1
from loushang.harness.plugin_management.retirement_sets import _OutcomeBudget
from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt
from loushang.harness.session._plugin_retirement import (
    OwnerRetirementReportPolicy,
    report_exact_owner_retirement,
)

from ._owner_evidence import EventT, FamilyT, _OwnerGenerationEvidenceLedger
from ._owner_lease import (
    _acquire_session_owner_lease,
    _require_session_identifier,
    _SessionOwnerLease,
)

if TYPE_CHECKING:
    from loushang.harness.resources.plugins import PluginInstanceRevisionRef

Owners = tuple[tuple[str, tuple[str, ...]], ...]


def _drain_predecessor(
    instances: PluginInstanceRuntimeLedger, key: PluginInstallationKeyV1
) -> None:
    """Only the Session host may initiate the full compatibility transition."""
    pending = instances.drain_indexed_predecessor(key)
    if pending is not None:
        instances.begin_drain(pending)


def normalize_owner_contributions(
    values: Owners, *, product_label: str
) -> Owners:
    if not isinstance(values, tuple):
        raise TypeError(
            f"{product_label} owner contributions must be a tuple"
        )
    normalized: list[tuple[str, tuple[str, ...]]] = []
    for owner_reference, contribution_ids in values:
        owner = _require_session_identifier(owner_reference, name="Owner reference")
        if (
            not isinstance(contribution_ids, tuple)
            or not contribution_ids
            or any(
                not isinstance(item, str) or not item or item.strip() != item
                for item in contribution_ids
            )
        ):
            raise ValueError("Owner contribution ids must be non-empty strings")
        canonical_ids = tuple(sorted(set(contribution_ids)))
        normalized.append((owner, canonical_ids))
    canonical = tuple(sorted(normalized))
    if len({owner for owner, _items in canonical}) != len(canonical):
        raise ValueError(f"{product_label} owner references must be unique")
    return canonical


def encode_holder_reference(
    session_id: str,
    lease_attempt_id: str,
    owner_contributions: tuple[tuple[str, tuple[str, ...]], ...],
    startup_id: str,
    *,
    prefix: str,
) -> str:
    payload = {
        "leaseAttemptId": _require_session_identifier(lease_attempt_id, name="Lease attempt id"),
        "owners": [
            {
                "contributionIds": list(contribution_ids),
                "ownerReference": owner_reference,
            }
            for owner_reference, contribution_ids in owner_contributions
        ],
        "sessionId": _require_session_identifier(session_id, name="Session id"),
        "startupId": _require_session_identifier(startup_id, name="Startup id"),
    }
    return prefix + json.dumps(
        payload,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )


def decode_holder_evidence(
    holder_reference: str,
    *,
    prefix: str,
    product_label: str,
) -> tuple[str, Owners] | None:
    if not holder_reference.startswith(prefix):
        # V1 and foreign holder references contain no process epoch.  Preserve
        # them fail-closed because inactivity cannot be proven.
        return None
    payload = json.loads(
        holder_reference[len(prefix) :]
    )
    if not isinstance(payload, dict) or set(payload) != {
        "leaseAttemptId",
        "owners",
        "sessionId",
        "startupId",
    }:
        raise ValueError("invalid Session holder fields")
    _require_session_identifier(payload["leaseAttemptId"], name="Lease attempt id")
    _require_session_identifier(payload["sessionId"], name="Session id")
    startup_id = _require_session_identifier(payload["startupId"], name="Startup id")
    owners = payload["owners"]
    if not isinstance(owners, list):
        raise ValueError("owners must be an array")
    values = tuple(
        (
            item["ownerReference"],
            tuple(item["contributionIds"]),
        )
        for item in owners
        if isinstance(item, dict)
        and set(item) == {"contributionIds", "ownerReference"}
        and isinstance(item["contributionIds"], list)
    )
    if len(values) != len(owners):
        raise ValueError("invalid owner entry")
    return startup_id, normalize_owner_contributions(values, product_label=product_label)


class _LifecycleRoots(Protocol):
    @property
    def root(self) -> Path: ...
    @property
    def scope_id(self) -> str: ...
    @property
    def coordination_lock(self) -> Path: ...
    @property
    def retirement_intents(self) -> Path: ...


RootsT = TypeVar("RootsT", bound=_LifecycleRoots)
LeaseT = TypeVar("LeaseT", bound=_SessionOwnerLease)


@dataclass(frozen=True, slots=True)
class _MembershipPolicy:
    product_label: str
    identity_prefix: str
    error_code_prefix: str
    make_error: Callable[[str, str], RuntimeError]
    holder_prefix: str
    startup_namespace: bytes
    session_owner_namespace: bytes
    startup_policy: _legacy_runtime._LegacyStartupPolicy
    retirement_policy: OwnerRetirementReportPolicy

    def family_release(
        self, family: PluginInstanceLeaseFamilyV1
    ) -> PluginInstanceLeaseFamilyReleaseV1:
        identity = f"{self.identity_prefix}-plugin-release:{family.family_id}"
        return _family_release_record(family, identity, family.holder_reference)

    def release_for_process_exit(
        self, family: PluginInstanceLeaseFamilyV1, startup_id: str, reference: str
    ) -> PluginInstanceLeaseFamilyReleaseV1:
        identity = _identity_digest((family.family_id, startup_id))
        return _family_release_record(
            family, f"{self.identity_prefix}-plugin-orphan-release:{identity}", reference
        )

    def startup_path(self, roots: _LifecycleRoots, startup_id: str) -> Path:
        startup_id = _require_session_identifier(startup_id, name="Startup id")
        return _lease_path(
            roots.root / "process-startups", self.startup_namespace, startup_id
        )

    def owner_path(self, roots: _LifecycleRoots, session_id: str) -> Path:
        session_id = _require_session_identifier(session_id, name="Session id")
        return _lease_path(
            roots.root / "session-owners", self.session_owner_namespace, session_id
        )

    def holder_evidence(self, reference: str) -> tuple[str, Owners] | None:
        try:
            return decode_holder_evidence(
                reference, prefix=self.holder_prefix, product_label=self.product_label
            )
        except (TypeError, ValueError) as exc:
            raise self.make_error(
                f"{self.product_label} Session family owner evidence is invalid",
                f"{self.error_code_prefix}_session_owner_evidence_invalid",
            ) from exc


def _lease_path(directory: Path, namespace: bytes, identifier: str) -> Path:
    identity = hashlib.sha256(namespace + identifier.encode("utf-8")).hexdigest()
    return (directory / f"{identity}.lease").resolve()


def _identity_digest(fields: tuple[object, ...]) -> str:
    return hashlib.sha256(repr(fields).encode("utf-8")).hexdigest()


def _family_release_record(
    family: PluginInstanceLeaseFamilyV1, identity: str, reference: str
) -> PluginInstanceLeaseFamilyReleaseV1:
    return PluginInstanceLeaseFamilyReleaseV1(
        family_id=family.family_id,
        operation_id=identity,
        idempotency_key=identity,
        release_reference=reference,
    )


_LeaseLifecycleContra = TypeVar("_LeaseLifecycleContra", contravariant=True)
_OwnerLeaseContra = TypeVar("_OwnerLeaseContra", contravariant=True)
_SessionLeaseCo = TypeVar("_SessionLeaseCo", covariant=True)
_SessionLeaseT = TypeVar("_SessionLeaseT")


class _SessionLeaseFactory(Protocol[_LeaseLifecycleContra, _OwnerLeaseContra, _SessionLeaseCo]):
    def __call__(
        self,
        *,
        lifecycle: _LeaseLifecycleContra,
        installation_key: PluginInstallationKeyV1,
        family: PluginInstanceLeaseFamilyV1,
        package_revision: PluginPackageRevisionRefV1,
        instance_revision_ref: PluginInstanceRevisionRef,
        owner_contributions: Owners,
        _session_owner_lease: _OwnerLeaseContra,
    ) -> _SessionLeaseCo: ...


@dataclass(frozen=True, slots=True)
class SessionSweep:
    next_cursor: str | None
    examined: int
    released: int
    payload_bytes: int
    blocked: tuple[tuple[str, str], ...]
    busy: bool = False


class _PluginSessionLifecycle(
    _LegacyPluginManagementLifecycle[RootsT, _OwnerGenerationEvidenceLedger[EventT, FamilyT]],
    Generic[RootsT, EventT, FamilyT, LeaseT],
):
    """Bind Session membership to the same management ledgers and startup lease."""

    __slots__ = ()
    _membership_policy: _MembershipPolicy
    _owner_lease_type: type[LeaseT]
    _settled_host_policy: _SettledHostRetirementPolicy

    def installation_key(self, plugin_id: str) -> PluginInstallationKeyV1:
        return PluginInstallationKeyV1.workspace(
            self._legacy_management_policy.product_id,
            self.layout.scope_id,
            _require_session_identifier(plugin_id, name="Plugin id"),
        )

    def _complete_ready_retirement(self, intent: PluginRetirementIntentV1) -> None:
        _complete_settled_host_retirement(
            intent,
            instances=self.instances,
            packages=self.packages,
            retirement_sets=self.retirement_sets,
            scope_id=self.layout.scope_id,
            policy=self._settled_host_policy,
        )

    def release_owned_process_startup_lease(self) -> None:
        """Release a startup lease acquired specifically by this lifecycle.

        Durable Product state deliberately keeps its startup lease for the
        process lifetime. Disposable composition roots instead call this
        before removing their private state directory.
        """
        policy = self._membership_policy

        if not self._owns_process_startup_lease:
            return
        _legacy_runtime._release_process_startup_lease(
            policy.startup_path(self.layout, self.startup_id),
        )
        self._owns_process_startup_lease = False

    def complete_startup_recovery(self) -> None:
        """Seal Package recovery after the composition root reconciles Instances."""
        policy = self._membership_policy

        with journal_file_lock(self.layout.coordination_lock, "exclusive"):
            self._reconcile_retirements_unlocked()
            self.packages.complete_startup_recovery(
                operation_id=f"{policy.identity_prefix}-package-recovery:{self.startup_id}",
                idempotency_key=f"{policy.identity_prefix}-package-recovery:{self.startup_id}",
                recovery_reference=f"{policy.identity_prefix}-runtime:{self.startup_id}",
            )
            # Explicit recovery hosts retain their synchronous last-release
            # contract. Ordinary Sessions never take ownership of this work.
            self._owns_retirement_coordination = True

    def reconcile_retirements(self) -> None:
        """Project committed management cutovers into the Instance runtime."""

        with journal_file_lock(self.layout.coordination_lock, "exclusive"):
            self._reconcile_retirements_unlocked()

    def reconcile_retirement(
        self, intent: PluginRetirementIntentV1, *, budget: _OutcomeBudget | None = None,
    ) -> bool:
        """Explicit offline step. Return whether this graceful intent needs a revisit."""
        ref = intent.instance_revision_ref
        hint = self.instances.graceful_work_hint(ref)
        if hint != "inspect":
            return hint == "held"
        if budget is not None:
            budget.owner_path = self.owner_evidence.path
            budget.binding = self.owner_evidence.retirement_binding(ref)
            budget.dependencies = (self.security.path,)
            budget.observed = (_identity(self.security.path),)
            if budget.binding is not None:
                self.retirement_sets.resume_pending_outcomes(
                    intent, budget, partial(self.management.retirement_progress, serialize=True),
                )
        with ExitStack() as pins:
            inventory = pins.enter_context(self.retirement_sets.handoff_inventory())
            with journal_file_lock(
                self.layout.coordination_lock, "exclusive", blocking=False
            ):
                # The scheduling index is disposable. Only the authoritative
                # command and the usual settlement checks can drive a handoff.
                if intent not in self.management_retirement_intents():
                    raise ValueError("Unverified retirement intent")
                self.security.reconcile(self.instances)
                instance = self.instances.instance_snapshot(ref)
                if instance is not None and instance.state == "ACTIVE":
                    self.instances.begin_drain(intent)
                    instance = self.instances.instance_snapshot(ref)
                if instance is None or instance.state != "DRAINING":
                    return False
                if instance.retirement_intent != intent:
                    raise ValueError("Mismatched retirement intent")
                direct = instance.activation.direct_host_family.family_id
                if any(key != direct for key in instance.open_family_ids):
                    return True

            # DRAINING forbids new roots. With no remaining membership there is
            # no parent for a new child or owner publication. Record inert proof
            # outside the coordination lock, never a cleanup or lease release.
            prior = inventory.retirement_set(intent.retirement_id)
            complete = prior is not None and prior.state == "succeeded"
            if not complete:
                # A write invalidates the captured journal identities.
                pins.close()
            binding = (
                budget.binding if budget is not None
                else self.owner_evidence.retirement_binding(ref)
            )
            owners = binding[0] if binding else _identity(self.owner_evidence.path)
            report_exact_owner_retirement(
                intent,
                instance,
                retirement_sets=self.retirement_sets,
                owner_evidence=self.owner_evidence,
                policy=self._membership_policy.retirement_policy,
                plan_progress=self.management.retirement_progress,
                batch_progress=partial(self.management.retirement_progress, serialize=True),
                budget=budget,
                inventory=inventory,
            )
            if not complete:
                pins.enter_context(self.retirement_sets.handoff_inventory())
            with journal_file_lock(
                self.layout.coordination_lock, "exclusive", blocking=False
            ):
                # Another reconciler or security revocation may have won the gap.
                self.security.reconcile(self.instances)
                current = self.instances.instance_snapshot(ref)
                if current is None or current.state != "DRAINING":
                    return False
                if (
                    current.retirement_intent != intent
                    or current.activation != instance.activation
                ):
                    raise ValueError("Retirement subject changed before handoff")
                if owners != _identity(self.owner_evidence.path):
                    # A different revision can publish during the offline read.
                    # Only a verified append preserving this closed set is safe.
                    latest = self.owner_evidence.retirement_binding(ref)
                    if (
                        binding is None or latest is None
                        or latest[0][:2] != owners[:2]
                        or latest[0][2] <= owners[2]
                        or latest[1] != binding[1]
                    ):
                        raise RuntimeError("Owner evidence changed during handoff")
                self._complete_ready_retirement(intent)
                return self.instances.graceful_work_hint(ref) != "skip"

    def _reconcile_retirements_unlocked(self) -> None:
        """Reconcile while the Product-wide cross-journal lock is held."""

        self._recover_inactive_session_families()
        self.security.reconcile(self.instances)
        self._advance_retirements(self.management_retirement_intents())

    def _advance_retirements(
        self, intents: tuple[PluginRetirementIntentV1, ...]
    ) -> None:
        if not intents:
            return
        runtime = self.instances.snapshot()
        candidates = {
            item.instance_revision_ref: item
            for item in runtime.instances
            if item.state in {"ACTIVE", "DRAINING"}
        }
        # A live Session can still publish receipts. Use this observation only
        # to defer unsealed plans, never to authorize a handoff or deletion.
        held = {
            member.instance_revision_ref
            for family in runtime.open_families
            if family.lease_kind == "session_membership"
            for member in family.members
        }
        unsealed: dict[str, PluginRetirementIntentV1] | None = None
        for intent in intents:
            ref = intent.instance_revision_ref
            candidate = candidates.get(ref)
            if candidate is None:
                continue
            if (
                ref in held
                and candidate.state == "DRAINING"
                and candidate.retirement_intent == intent
            ):
                if unsealed is None:
                    unsealed = {
                        item.intent.retirement_id: item.intent
                        for item in self.retirement_sets.snapshot().sets
                        if item.plan is None
                    }
                if unsealed.get(intent.retirement_id) == intent:
                    continue
            instance = runtime.instance(intent.instance_revision_ref)
            if instance is None or instance.state in {"REVOKING", "RETIRED"}:
                continue
            if instance.state == "ACTIVE":
                self.instances.begin_drain(intent)
            runtime = self.instances.snapshot()
            self._ensure_owner_retirement_plan(intent, runtime)
            self._complete_ready_retirement(intent)
            runtime = self.instances.snapshot()

    def _recover_inactive_session_families(self) -> None:
        """Release only Session families whose process death is lock-proven."""
        self._recover_families(self.instances.snapshot().open_families)

    def maintain_sessions(self, *, after: str = "", limit: int = 64) -> str | None:
        """Run one explicit orphan sweep page. A null cursor ends this pass."""
        return self.sweep_sessions(after=after, limit=limit).next_cursor

    def sweep_sessions(
        self,
        *,
        after: str = "",
        through: str | None = None,
        limit: int = 64,
        budget_ms: int = 1000,
        budget_bytes: int = 1_048_576,
    ) -> SessionSweep:
        """Yield between roots. One locked recovery is indivisible, even if over budget."""
        if not 1 <= limit <= 1024 or budget_ms <= 0 or budget_bytes <= 0:
            raise ValueError("Invalid maintenance budget")
        deadline = monotonic() + budget_ms / 1000
        examined = released = payload_bytes = 0
        blocked: list[tuple[str, str]] = []
        cursor: str | None = after
        policy = self._membership_policy
        while examined < limit:
            try:
                with journal_file_lock(
                    self.layout.coordination_lock, "exclusive", blocking=False
                ):
                    page = self.instances.session_page(
                        after=after, limit=1, blocking=False
                    )
                    if not page or (
                        through is not None and page[0].family_id > through
                    ):
                        # This range may contain only formerly blocked roots
                        # that were released by a different process.
                        cursor = through
                        break
                    family = page[0]
                    payload_bytes += len(
                        json.dumps(family.to_dict(), ensure_ascii=False).encode()
                    )
                    try:
                        result = self._recover_root(family, blocking=False)
                    except RuntimeError as error:
                        code = getattr(error, "code", "")
                        if code not in {
                            f"{policy.error_code_prefix}_session_owner_evidence_invalid",
                            f"{policy.startup_policy.error_code_prefix}_startup_evidence_invalid",
                        }:
                            raise
                        result = code
            except JournalLockUnavailable:
                # Only a settled root advances the cursor. At the beginning of a
                # pass the empty string means retry, while None means exhausted.
                return SessionSweep(
                    cursor, examined, released, payload_bytes, tuple(blocked), busy=True
                )
            after = cursor = family.family_id
            examined += 1
            if result == "released":
                released += 1
            elif result != "live":
                blocked.append((after, result))
            if payload_bytes >= budget_bytes or monotonic() >= deadline:
                break
        return SessionSweep(cursor, examined, released, payload_bytes, tuple(blocked))

    def _recover_families(
        self, families: tuple[PluginInstanceLeaseFamilyV1, ...]
    ) -> None:
        for family in families:
            if family.lease_kind == "session_membership":
                self._recover_root(family)

    def _recover_root(
        self, family: PluginInstanceLeaseFamilyV1, *, blocking: bool = True
    ) -> str:
        policy = self._membership_policy
        evidence = policy.holder_evidence(family.holder_reference)
        if evidence is None:
            return "unknown_holder"
        startup_id, _ = evidence
        if (
            startup_id == self.startup_id
            or not _legacy_runtime._startup_lease_is_inactive(
                policy.startup_path(self.layout, startup_id),
                policy=policy.startup_policy,
            )
        ):
            return "live"
        exit_reference = (
            f"{policy.identity_prefix}-session-process-exit-confirmed:"
            f"{startup_id}:{family.family_id}"
        )
        result = self.instances.release_leaf(
            policy.release_for_process_exit(family, startup_id, exit_reference),
            before_release=partial(
                self._recover_owner, family, exit_reference, blocking=blocking
            ),
            blocking=blocking,
            defer_parent=True,
        )
        return "released" if result is not None else "open_child"

    def _session_active_after_recovery(
        self,
        ref: PluginInstanceRevisionRef,
        session_id: str,
    ) -> bool:
        """The caller already holds the Session owner lease across this handoff."""
        policy = self._membership_policy
        holder = (policy.holder_prefix, session_id)
        active, prior = self.instances.session_admission_hint(ref, holder=holder)
        if not prior:
            return active
        with journal_file_lock(self.layout.coordination_lock, "exclusive"):
            active, prior = self.instances.session_admission_hint(ref, holder=holder)
            for family in prior:
                evidence = policy.holder_evidence(family.holder_reference)
                if evidence is not None and evidence[0] == self.startup_id:
                    # Multiple selected plugins may share the same owner lease.
                    continue
                if self._recover_root(family) != "released":
                    raise policy.make_error(
                        "Prior Session generation is still protected",
                        f"{policy.error_code_prefix}_session_already_active",
                    )
            return active

    def _recover_owner(
        self,
        family: PluginInstanceLeaseFamilyV1,
        exit_reference: str,
        *,
        blocking: bool = True,
    ) -> None:
        [member] = family.members
        owner_evidence = self.owner_evidence.family(family.family_id, blocking=blocking)
        if owner_evidence is not None and not owner_evidence.retired:
            self.owner_evidence.retire(
                family_id=family.family_id,
                instance_revision_ref=member.instance_revision_ref,
                receipts=owner_evidence.receipts,
                outcome_reference=exit_reference,
                blocking=blocking,
            )

    def release_session_family_and_reconcile(
        self,
        family: PluginInstanceLeaseFamilyV1,
        *,
        local_cleanup_pending: Callable[[], bool] | None = None,
        _fresh_owner_source: tuple[str, tuple[int, ...]] | None = None,
    ) -> None:
        """Linearize the last Session release with cross-journal retirement."""
        policy = self._membership_policy

        if not isinstance(family, PluginInstanceLeaseFamilyV1):
            raise TypeError(
                f"{policy.product_label} Session release requires a Session family"
            )

        def require_settled_owner() -> None:
            # release_leaf runs this under the same gate as publication.
            # Local obligations are additional. A durable prepare through a
            # legacy port must still prevent release of the same family.
            if (
                local_cleanup_pending is not None and local_cleanup_pending()
            ) or self.owner_evidence.cleanup_pending(
                family.family_id, _fresh_owner_source=_fresh_owner_source
            ):
                raise policy.make_error(
                    f"{policy.product_label} Session owner generation cleanup remains pending",
                    f"{policy.error_code_prefix}_owner_generation_cleanup_pending",
                )

        with journal_file_lock(self.layout.coordination_lock, "exclusive"):
            self.instances.release_leaf(
                policy.family_release(family), before_release=require_settled_owner
            )
            # Cutover already committed the durable intent. A later maintenance
            # pass observes this release even if this process dies immediately.
            if self._owns_retirement_coordination:
                [member] = family.members
                self._advance_retirements(
                    tuple(
                        intent
                        for intent in self.management_retirement_intents()
                        if intent.instance_revision_ref == member.instance_revision_ref
                    )
                )

    def publish_session_owner_generations(
        self,
        family: PluginInstanceLeaseFamilyV1,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
    ) -> None:
        """Publish only owner generations with prior durable preparation."""
        policy = self._membership_policy

        if not isinstance(family, PluginInstanceLeaseFamilyV1):
            raise TypeError(
                f"{policy.product_label} owner publication requires a Session family"
            )
        [member] = family.members
        with self.instances.session_publication(family):
            self.owner_evidence.publish(
                family_id=family.family_id,
                instance_revision_ref=member.instance_revision_ref,
                receipts=receipts,
                publication_reference=f"{policy.identity_prefix}-session-publication:{family.family_id}",
            )

    def prepare_session_owner_generations(
        self,
        family: PluginInstanceLeaseFamilyV1,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
    ) -> None:
        """Write exact cleanup identities before owner publication can commit."""
        policy = self._membership_policy

        if not isinstance(family, PluginInstanceLeaseFamilyV1):
            raise TypeError(
                f"{policy.product_label} owner preparation requires a Session family"
            )
        [member] = family.members
        with self.instances.session_publication(family):
            self.owner_evidence.prepare(
                family_id=family.family_id,
                instance_revision_ref=member.instance_revision_ref,
                receipts=receipts,
                preparation_reference=f"{policy.identity_prefix}-session-preparation:{family.family_id}",
            )

    def retire_session_owner_generations(
        self,
        family: PluginInstanceLeaseFamilyV1,
        receipts: tuple[OwnerGenerationRetirementReceipt, ...],
    ) -> None:
        """Record success only after the exact owner runtimes fully disposed."""
        policy = self._membership_policy

        if not isinstance(family, PluginInstanceLeaseFamilyV1):
            raise TypeError(
                f"{policy.product_label} owner retirement requires a Session family"
            )
        [member] = family.members
        self.owner_evidence.retire(
            family_id=family.family_id,
            instance_revision_ref=member.instance_revision_ref,
            receipts=receipts,
            outcome_reference=f"{policy.identity_prefix}-session-disposed:{family.family_id}",
        )

    def _ensure_owner_retirement_plan(
        self,
        intent: PluginRetirementIntentV1,
        runtime: PluginInstanceRuntimeInventorySnapshotV1,
    ) -> None:
        policy = self._membership_policy
        with self.management.retirement_progress():
            report_exact_owner_retirement(
                intent,
                runtime,
                retirement_sets=self.retirement_sets,
                owner_evidence=self.owner_evidence,
                policy=policy.retirement_policy,
            )

    def management_retirement_intents(self) -> tuple[PluginRetirementIntentV1, ...]:
        return (
            PluginRetirementIntentLedger(self.layout.retirement_intents)
            .snapshot()
            .intents
        )

    def _open_session_membership(
        self,
        key: PluginInstallationKeyV1,
        *,
        session_id: str,
        lease_attempt_id: str,
        owner_contributions: Owners,
        session_owner_id: str | None,
        build_lease: _SessionLeaseFactory[Self, LeaseT, _SessionLeaseT],
    ) -> _SessionLeaseT:
        """Construct the returned lease within the original membership rollback scope."""
        with self._acquire_session_family(
            key, session_id=session_id, lease_attempt_id=lease_attempt_id,
            owner_contributions=owner_contributions, session_owner_id=session_owner_id,
        ) as (family, owners, owner_lease):
            [member] = family.members
            return build_lease(
                lifecycle=self, installation_key=key, family=family,
                package_revision=member.package_revision,
                instance_revision_ref=member.instance_revision_ref,
                owner_contributions=owners, _session_owner_lease=owner_lease,
            )

    @contextmanager
    def _acquire_session_family(
        self,
        key: PluginInstallationKeyV1,
        *,
        session_id: str,
        lease_attempt_id: str,
        owner_contributions: tuple[tuple[str, tuple[str, ...]], ...],
        session_owner_id: str | None = None,
    ) -> Iterator[tuple[PluginInstanceLeaseFamilyV1, Owners, LeaseT]]:
        policy = self._membership_policy
        resolved_owner_id = session_owner_id or secrets.token_hex(16)
        session_owner_lease = _acquire_session_owner_lease(
            policy.owner_path(self.layout, session_id),
            owner_id=resolved_owner_id,
            lease_type=self._owner_lease_type,
        )
        try:
            state = self.desired.session_selection((key,)).installation(key)
            ref = state.selection.instance_revision_ref
            if state.selection.desired_state != "installed_enabled" or ref is None:
                raise policy.make_error(
                    f"Plugin Installation is not selected for a new {policy.product_label} Session",
                    f"{policy.error_code_prefix}_not_enabled",
                )
            if not self._session_active_after_recovery(ref, session_id):
                # Only a new revision may need to drain the previous selection.
                if self.layout.retirement_intents.exists():
                    with journal_file_lock(self.layout.coordination_lock, "exclusive"):
                        _drain_predecessor(self.instances, key)
                activation_identity = _identity_digest((key, ref))
                active = self.instances.ensure_session_activation(
                    key,
                    expected_ref=ref,
                    operation_id=f"{policy.identity_prefix}-plugin-activate:{activation_identity}",
                    idempotency_key=f"{policy.identity_prefix}-plugin-activate:{activation_identity}",
                    direct_host_reference=(
                        f"{policy.identity_prefix}-plugin-host:"
                        f"{self.layout.scope_id}:{ref.instance_id}:{ref.revision}"
                    ),
                )
                if not active:
                    raise policy.make_error(
                        "Selected Plugin Instance is not ACTIVE",
                        f"{policy.error_code_prefix}_instance_not_active",
                    )
            owners = normalize_owner_contributions(
                owner_contributions, product_label=policy.product_label
            )
            identity = _identity_digest(
                (
                    key,
                    ref,
                    _require_session_identifier(session_id, name="Session id"),
                    _require_session_identifier(lease_attempt_id, name="Lease attempt id"),
                    owners,
                )
            )
            holder_reference = encode_holder_reference(
                session_id,
                lease_attempt_id,
                owners,
                self.startup_id,
                prefix=policy.holder_prefix,
            )
            # A durable publication must follow the corresponding instance
            # acquisition. Capture the old source *before* that boundary.
            admission = _FamilyAdmission(policy.family_release) if not owners else None
            source = self.owner_evidence.source_before_acquisition() if admission else None
            family = self.instances.acquire_current_family(
                (key,),
                expected_ref=ref,
                lease_kind="session_membership",
                operation_id=f"{policy.identity_prefix}-plugin-session:{identity}",
                idempotency_key=f"{policy.identity_prefix}-plugin-session:{identity}",
                holder_reference=holder_reference,
                _admission=admission,
            )
            if admission and admission.created == family.family_id and source is not None:
                session_owner_lease._fresh_owner_source = (family.family_id, source)
            [member] = family.members
            if member.instance_revision_ref != ref:
                release = policy.family_release(family)
                self.instances.release_family(release)
                raise policy.make_error(
                    "Session lease returned another Plugin Instance Revision",
                    f"{policy.error_code_prefix}_instance_revision_stale",
                )
            yield family, owners, session_owner_lease
        except BaseException:
            session_owner_lease.__exit__(None, None, None)
            raise
