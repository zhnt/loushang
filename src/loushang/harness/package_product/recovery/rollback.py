"""Observe retained Product commits and validate a single explicit rollback."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.harness.package_product import release_trust
from loushang.harness.package_product.release_trust.bindings import ReleaseBindings
from loushang.harness.package_product.release_trust.statement import TrustError
from loushang.harness.plugin_management.package_gc_binding import (
    PluginPackageGcBindingV1,
)
from loushang.harness.plugin_management.package_product import _project_committed_record
from loushang.harness.plugin_management.records import (
    PluginDesiredStateMutationV1,
    PluginDesiredStateTransitionV1,
    PluginInstallationKeyV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.plugin_management.updates import (
    PluginDesiredStateUpdateTransitionV2,
    PluginManagementUpdateCommandV2,
)
from loushang.harness.resources.packages.plugin_lifecycle.committed_sets import (
    PackageCommittedSetJournal,
    PackageCommittedSetRecordV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_materialization import (
    PosixPackagePluginRootReadOnlyStore as PosixPackagePluginRootReadOnlyStore,
)
from loushang.harness.resources.packages.plugin_lifecycle.store_settlements import (
    PackageStoreGcTombstoneV1,
    PackageStoreSettlementJournal,
    PackageStoreSettlementRecordV1,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    LOCAL_DATA_WHEEL_TRUST_CLASS,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from ..execution.local_wheel import PosixLocalWheelProductSessionOwner

_LIMIT = 32


@dataclass(frozen=True, slots=True)
class RetainedRevision:
    revision: PluginPackageRevisionRefV1
    token: str | None
    reason: str | None

    @property
    def wheel_filename(self) -> str:
        return Path(self.revision.package_source_identity).name

    @property
    def plugin_id(self) -> str:
        return self.revision.plugin_id

    @property
    def artifact_digest(self) -> str:
        return self.revision.package_content_digest

    @property
    def version(self) -> str:
        return self.revision.plugin_version or "unknown"


@dataclass(frozen=True, slots=True)
class RecoveryReport:
    current: PluginPackageRevisionRefV1
    desired: str
    inventory_revision: int
    entries: tuple[RetainedRevision, ...]
    omitted: int
    current_trust: str


def _check_tree(
    owner: PosixLocalWheelProductSessionOwner, journal: PackageStoreSettlementJournal,
    settlement: PackageStoreSettlementRecordV1,
) -> None:
    manifest = settlement.manifest
    if len(manifest.entries) > 64 or manifest.total_byte_count > 16 * 1024 * 1024:
        raise ValueError("Retained root exceeds read budget")
    store = PosixPackagePluginRootReadOnlyStore(
        owner.plugin_store_root, store_identity=owner.root_store_identity, settlement_journal=journal,
    )
    store.read_root_files(settlement, tuple((item.logical_path, item.byte_count) for item in manifest.entries))


def _release(ref: PluginPackageRevisionRefV1) -> tuple[str, str | None, str, str]:
    """Group display rows only. Admission still uses the complete revision."""
    return ref.plugin_id, ref.plugin_version, ref.package_content_digest, ref.package_source_identity


def observe(
    owner: PosixLocalWheelProductSessionOwner, plugin_id: str, token: str | None,
) -> RecoveryReport:
    policy = owner.policy
    key = PluginInstallationKeyV1.workspace(policy.product_id, policy.project_scope_id, plugin_id)
    owner.epoch_runtime.assert_current()
    with owner.gc_gate.read_guard() as reserved:
        snapshot, history = owner.desired_state.capture_read_only()
        selection = snapshot.installation(key).selection
        current = selection.package_revision
        if current is None or selection.desired_state == "absent":
            raise ValueError("No current selection")
        by_revision: dict[int, list[PluginPackageGcBindingV1]] = defaultdict(list)
        blocked = set()
        for binding in owner.gc_bindings.read_records():
            if binding.package_revision in reserved:
                blocked.add(binding.request.root_ref.ref_id)
            if binding.request.plugin_id == plugin_id:
                by_revision[binding.desired_transition_revision].append(binding)
        commits = {}
        removed = set()
        for event in PackageCommittedSetJournal(owner.state_root / "committed-sets.jsonl").read_events():
            if isinstance(event, PackageCommittedSetRecordV1):
                commits[event.operation_id] = event
            else:
                removed.add(event.root_ref_id)
        journal = PackageStoreSettlementJournal(owner.state_root / "root-settlements.jsonl")
        roots: dict[str, list[PackageStoreSettlementRecordV1]] = defaultdict(list)
        for record in journal.read_events():
            if isinstance(record, PackageStoreGcTombstoneV1):
                removed.add(record.stable_ref_id)
            else:
                roots[record.receipt.operation_id].append(record)
        bindings = ReleaseBindings(policy.bindings)
        sources = bindings.sources
        decisions = release_trust.observe()
        current_binding = sources.get(current.package_source_identity)
        current_trust = "unavailable"
        if (current_binding and current_binding.plugin_id == plugin_id
                and current_binding.artifact_digest == current.package_content_digest):
            try:
                current_trust = bindings.require(current_binding, decisions)
            except TrustError as error:
                current_trust = str(error)
        entries: list[RetainedRevision] = []
        seen = {_release(current)}
        for transition in reversed(history):
            state = transition.committed_state
            ref = state.selection.package_revision
            if state.installation_key != key or ref is None or _release(ref) in seen:
                continue
            command: PluginDesiredStateMutationV1 | PluginManagementUpdateCommandV2
            if isinstance(transition, PluginDesiredStateTransitionV1) and transition.transition_kind == "install":
                command = transition.mutation
            elif isinstance(transition, PluginDesiredStateUpdateTransitionV2):
                command = transition.mutation.command
            else:
                continue
            seen.add(_release(ref))
            if len(entries) == _LIMIT:
                continue
            matches = by_revision.get(transition.inventory_revision, [])
            if len(matches) != 1:
                entries.append(RetainedRevision(ref, None, "missing or ambiguous Product binding"))
                continue
            binding = matches[0]
            request = binding.request
            root = request.root_ref
            commit = commits.get(request.operation_id)
            settled = roots.get(request.operation_id, [])
            source = sources.get(ref.package_source_identity)
            reason = None
            if (binding.package_revision != ref or request.product_id != key.product_id
                    or request.scope_id != key.scope_id or request.command_id != command.operation_id
                    or request.desired_request_id != command.idempotency_key):
                reason = "commit identity mismatch"
            elif root.ref_id in removed:
                reason = "cleaned"
            elif root.ref_id in blocked or ref in reserved:
                reason = "reserved for cleanup"
            elif (commit is None or len(settled) != 1 or settled[0].receipt.stable_ref != root
                  or settled[0].store_identity != owner.root_store_identity
                  or _project_committed_record(request, commit, root_tombstoned=False) != ref):
                reason = "unverified retained root"
            elif (source is None or source.plugin_id != plugin_id or source.artifact_digest != ref.package_content_digest
                  or source.source_trust_class != LOCAL_DATA_WHEEL_TRUST_CLASS or len(commit.closure_lock.nodes) != 1):
                reason = "unsupported or unavailable under current policy"
            else:
                try:
                    bindings.require(source, decisions)
                except TrustError as error:
                    reason = str(error)
            choice = f"{snapshot.inventory_revision}.{binding.binding_id}" if reason is None else None
            if token is not None and choice == token:
                _check_tree(owner, journal, settled[0])
            entries.append(RetainedRevision(ref, choice, reason))
        owner.epoch_runtime.assert_current()
        return RecoveryReport(current, selection.desired_state, snapshot.inventory_revision,
                              tuple(entries), len(seen) - 1 - len(entries), current_trust)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._recovery"
)
