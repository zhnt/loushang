"""Explicit offline rehearsal of the managed Session journal bridge."""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from contextlib import ExitStack, closing, contextmanager
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from _session_archive import _identity, journal_sources

from loushang.foundation.platform_paths import resolve_platform_paths
from loushang.harness.journal import (
    DURABLE_LOCKED_JOURNAL,
    JournalLockUnavailable,
    journal_file_lock,
    journal_file_lock_at,
)
from loushang.harness.journal._lookup import decode_index_record, journal_index
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists,
    resolve_coding_lifecycle_pre_b_members,
    resolve_coding_package_epoch_layout,
    resolve_coding_package_pre_b_store_members,
)
from loushang.harness.plugin_management.instance_runtime import (
    _event_operation_identity,
    _holder_key,
    _indexed_operation,
    _snapshot_inventory,
)
from loushang.harness.plugin_management.retirement import PluginRetirementIntentLedger
from loushang.harness.plugin_management.retirement_sets import (
    PluginOwnerRetirementTargetV1,
)
from loushang.harness.resources.packages.plugin_lifecycle import (
    posix_snapshot_io as snapshot_io,
)
from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
    PackageEpochFenceJournal,
)
from loushang.harness.resources.packages.plugin_lifecycle.posix_pre_fence_registration import (
    PackagePosixPreFenceRegistrationOwner,
)
from loushang.harness.session.plugin_lifecycle._admission import (
    prepare_admission as prepare_admission,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    build_coding_plugin_lifecycle,
)
from loushang.harness.session.plugin_lifecycle._owner_evidence import _receipt_identity


def _lock(path):
    return journal_file_lock(
        path, "exclusive", lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix
    )


def _count(index, kind):
    return index.db.execute(
        "SELECT count(*) FROM entries WHERE kind=?", (kind,)
    ).fetchone()[0]


class _ExpectedRows:
    """Check exact keys and payloads, then reject any unaccounted-for rows."""

    def __init__(self, index, *kinds):
        self.index = index
        self.counts = dict.fromkeys(kinds, 0)

    def expect(self, kind, key, payload="", revision=0):
        row = self.index.db.execute(
            "SELECT payload FROM entries WHERE kind=? AND key=? AND rev=?",
            (kind, key, revision),
        ).fetchone()
        actual = row[0] if row is not None else None
        if isinstance(payload, dict) and actual is not None:
            actual = json.dumps(decode_index_record(actual), sort_keys=True)
            payload = json.dumps(payload, sort_keys=True)
        if actual != payload:
            raise RuntimeError(f"Migration {kind} lookup differs from replay")
        self.counts[kind] += 1

    def finish(self):
        for kind, expected in self.counts.items():
            if _count(self.index, kind) != expected:
                raise RuntimeError(f"Unexpected migration index count for {kind}")


def _key(value):
    return json.dumps(value.to_dict(), sort_keys=True)


def _instance_lookups(index, state, sources):
    expected = _ExpectedRows(
        index,
        "active",
        "activated",
        "activation-id",
        "active-installation",
        "draining",
        "predecessor",
        "family",
        "released",
        "child",
        "member",
        "holder",
        "admission",
    )
    for ref, instance in state.instances.items():
        expected.expect("activated", _key(ref))
        expected.expect("activation-id", instance.activation.activation_id)
        if instance.state == "ACTIVE":
            expected.expect(
                "active-installation",
                _key(instance.activation.installation_key),
                _key(ref),
            )
            expected.expect("active", _key(ref), instance.activation.to_dict())
        elif instance.state == "DRAINING":
            expected.expect("draining", _key(ref))
    for intent in sources.retirement_intents.intents:
        instance = state.instances.get(intent.instance_revision_ref)
        if instance is not None and instance.state == "ACTIVE":
            expected.expect(
                "predecessor",
                _key(instance.activation.installation_key),
                intent.to_dict(),
            )

    admissions = set()
    for event in state.events:
        family = (
            event.activation.direct_host_family if event.activation else event.family
        )
        if family is None:
            continue
        key = family.family_id
        if family.lease_kind not in {"direct_host", "agent_membership"}:
            for member in family.members:
                admissions.add(
                    (member.instance_revision_ref, family.source_inventory_revision)
                )
        if state.families[key].release is not None:
            expected.expect("released", key)
            continue
        rev = event.journal_revision
        expected.expect("family", key, family.to_dict(), rev)
        if family.lease_kind == "direct_host":
            continue
        for member in family.members:
            expected.expect("member", _key(member.instance_revision_ref), key, rev)
        if family.parent_family_id is not None:
            expected.expect("child", family.parent_family_id, key, rev)
        if family.lease_kind == "session_membership":
            holder = _holder_key(family)
            if holder is not None:
                expected.expect("holder", holder, key, rev)
    for ref, revision in admissions:
        expected.expect("admission", _key(ref), revision=revision)
    expected.finish()


def _management_lookups(lifecycle):
    desired = lifecycle.desired
    snapshot, transitions = desired.capture()
    desired.session_selection(())
    with (
        _lock(desired.path),
        journal_index(
            desired.path.resolve(), gate=desired.gc_gate, admission=True
        ) as index,
    ):
        if (
            index is None
            or not index.current
            or index.revision != snapshot.inventory_revision
        ):
            raise RuntimeError("Selection checkpoint changed or unavailable")
        expected = _ExpectedRows(
            index, "selection", "source-owner", "source-conflict", "source-revision"
        )
        expected.expect("source-revision", "", str(snapshot.inventory_revision))
        owners = {}
        conflicts = set()
        for change in transitions:
            for state in (change.previous_state, change.committed_state):
                package = state.selection.package_revision
                if package is None:
                    continue
                key = state.installation_key
                scope = (key.product_id, key.scope_id)
                identity = (*scope, package.package_source_identity)
                if owners.setdefault(identity, key) != key:
                    conflicts.add(scope)
        for identity, key in owners.items():
            expected.expect("source-owner", json.dumps(identity), key.to_dict())
        for scope in conflicts:
            expected.expect("source-conflict", json.dumps(scope))
        for installation in snapshot.installations:
            expected.expect(
                "selection", _key(installation.installation_key), installation.to_dict()
            )
        expected.finish()

    ledger = PluginRetirementIntentLedger(lifecycle.layout.retirement_intents)
    intents = ledger.snapshot()
    ledger.prepare_intent_index()
    with _lock(ledger.path), journal_index(ledger.path.resolve()) as index:
        if (
            index is None
            or not index.current
            or index.revision != intents.journal_revision
        ):
            raise RuntimeError("Retirement checkpoint changed or unavailable")
        expected = _ExpectedRows(index, "intent")
        for intent in intents.intents:
            expected.expect("intent", intent.retirement_id, intent.to_dict())
        expected.finish()
    return snapshot.inventory_revision, intents.journal_revision


def _verify_prefix_digest(path, expected):
    # A legacy repair can leave the digest unavailable, forcing a full
    # rebuild after a later append. Only a stored digest authorizes reuse.
    if expected is None:
        return
    digest = bytes(32)
    with path.open("rb") as stream:
        for line in stream:
            digest = sha256(digest + line).digest()
    if digest != expected:
        raise RuntimeError("Journal prefix digest differs from replay")


def _instances(runtime):
    revision = runtime.prepare_session_index()
    with _lock(runtime._operation_path):
        sources = runtime._load_sources()
        with _lock(runtime.path), runtime._session_index() as index:
            state = runtime._load_and_replay_unlocked()
            runtime._validate_sources(state, sources)
            if (
                index is None
                or not index.current
                or index.revision != revision
                or state.revision != revision
            ):
                raise RuntimeError("Instance checkpoint changed or unavailable")
            digest = index.committed_digest
            _instance_lookups(index, state, sources)
            keys = 0
            for event in state.events:
                pair = _event_operation_identity(event)
                if pair is None:
                    continue
                keys += len(set(pair))
                if _indexed_operation(index, *pair, runtime.path) != event:
                    raise RuntimeError("Instance retry evidence differs from replay")
            if _count(index, "identity") != keys:
                raise RuntimeError("Unexpected instance retry keys")
            roots = {
                key
                for key, row in state.families.items()
                if row.release is None and row.family.lease_kind == "session_membership"
            }
            if _count(index, "open") != len(roots) or any(
                not index.contains("open", key) for key in roots
            ):
                raise RuntimeError("Session membership differs from replay")
    _verify_prefix_digest(runtime.path, digest)
    if runtime.snapshot() != _snapshot_inventory(state):
        raise RuntimeError("Instance inventory differs from replay")
    return state, len(roots), sources.retirement_sets


def _retirement_proofs(inventory, policy, state, families):
    """Validate sealed targets against the replay, without advancing any set."""
    sealed = {}
    for item in inventory.sets:
        if item.plan is None:
            continue
        ref = item.intent.instance_revision_ref
        if ref in sealed:
            raise RuntimeError("Multiple sealed retirement plans for one instance")
        sealed[ref] = {}
    for row in state.families.values():
        if (
            row.release is None
            and row.family.lease_kind == "session_membership"
            and any(m.instance_revision_ref in sealed for m in row.family.members)
        ):
            raise RuntimeError("Retirement plan sealed with open membership")
    for evidence in families.values():
        targets = sealed.get(evidence.instance_revision_ref)
        if targets is None:
            continue
        if not evidence.retired or not evidence.retirement_outcome_reference:
            raise RuntimeError("Retirement plan sealed with unsettled owner")
        for receipt in evidence.receipts:
            target = PluginOwnerRetirementTargetV1.create(
                owner_reference=receipt.owner_reference,
                owner_generation_reference=receipt.owner_generation_reference,
                retirement_handle=receipt.retirement_handle,
                contribution_ids=receipt.contribution_ids,
            )
            if target.target_id in targets:
                raise RuntimeError("Duplicate retirement target")
            targets[target.target_id] = evidence.retirement_outcome_reference
    successes = 0
    for item in inventory.sets:
        plan = item.plan
        if plan is None:
            continue
        expected = sealed[item.intent.instance_revision_ref]
        ids = tuple(target.target_id for target in plan.targets)
        if len(ids) != len(expected) or any(key not in expected for key in ids):
            raise RuntimeError("Retirement plan differs from owner receipts")
        digest = sha256(repr(ids).encode()).hexdigest()
        if plan.owner_closure_reference != f"{policy.closure_namespace}:{digest}":
            raise RuntimeError("Retirement closure differs from owner receipts")
        for outcome in item.latest_outcomes:
            if outcome.disposition != "succeeded":
                continue
            if outcome.owner_outcome_reference != expected[outcome.target_id]:
                raise RuntimeError("Retirement outcome differs from owner evidence")
            successes += 1
    return dict(
        retirement_revision=inventory.journal_revision,
        sealed_plans=len(sealed),
        retirement_targets=sum(map(len, sealed.values())),
        successful_targets=successes,
        unfinished_sets=sum(item.state != "succeeded" for item in inventory.sets),
    )


def _owners(owner, state, inventory, policy):
    revision = owner.prepare_session_index()
    with _lock(owner.path), journal_index(owner.path) as index:
        records = owner._load_unlocked()
        if (
            index is None
            or not index.current
            or index.revision != revision
            or len(records) != revision
        ):
            raise RuntimeError("Owner checkpoint changed or unavailable")
        digest = index.committed_digest
        families = owner._replay(records)
        expected = _ExpectedRows(index, "instance")
        pending = receipts = 0
        for key, evidence in families.items():
            row = state.families.get(key)
            if row is None or not any(
                member.instance_revision_ref == evidence.instance_revision_ref
                for member in row.family.members
            ):
                raise RuntimeError("Owner evidence has no matching instance membership")
            if not evidence.retired:
                pending += 1
                if row.release is not None:
                    raise RuntimeError(
                        "Released family still has pending owner evidence"
                    )
            if index.contains("pending-owner", key) == evidence.retired:
                raise RuntimeError("Owner settlement differs from replay")
            events = owner._indexed_records(index, key)
            if owner._replay(events).get(key) != evidence or any(
                event != records[event.journal_revision - 1] for event in events
            ):
                raise RuntimeError("Owner events differ from replay")
            expected.expect(
                "instance",
                _key(evidence.instance_revision_ref),
                key,
                events[0].journal_revision,
            )
            for receipt in evidence.receipts:
                receipts += 1
                if not index.contains(
                    "receipt", json.dumps(_receipt_identity(receipt))
                ):
                    raise RuntimeError("Missing receipt identity")
        expected.finish()
        for kind, size in (
            ("receipt", receipts),
            ("pending-owner", pending),
            ("family", revision),
        ):
            if _count(index, kind) != size:
                raise RuntimeError(f"Unexpected owner index count for {kind}")
    _verify_prefix_digest(owner.path, digest)
    proofs = _retirement_proofs(inventory, policy, state, families)
    return revision, pending, receipts, proofs


def _package_protection(lifecycle, expected_links):
    # Keep these checks read-only with respect to lifecycle decisions. Never
    # complete startup recovery, establish a reservation or authorize deletion.
    packages = lifecycle.packages.snapshot()
    from loushang.harness.plugin_management.package_gc_reservation import (
        _SESSION_SCHEMA,
    )

    gate = lifecycle._gc_reservations
    reservations = gate.snapshot()
    if gate.path.exists():
        with gate._session_guard():
            pass
        with (
            _lock(gate.path),
            journal_index(gate.path, schema=_SESSION_SCHEMA, admission=True) as index,
        ):
            if (
                index is None
                or not index.current
                or index.revision != reservations.journal_revision
            ):
                raise RuntimeError("GC reservation checkpoint changed or unavailable")
            expected = _ExpectedRows(index, "reserved")
            for row in reservations.active:
                if row.candidate is None:
                    raise RuntimeError("GC reservation lacks a candidate")
                expected.expect("reserved", _key(row.candidate.package_revision))
            expected.finish()
    links = {
        (package.package_revision, family)
        for package in packages.packages
        for family in package.open_runtime_family_ids
    }
    if links != expected_links:
        raise RuntimeError("Package runtime references differ from replay")
    retained = {
        package.package_revision
        for package in packages.packages
        if package.desired_installations
        or package.nonretired_instances
        or package.open_runtime_family_ids
        or package.open_pin_ids
        or package.open_cleanup_ids
    }
    for reservation in reservations.active:
        if (
            reservation.candidate is None
            or reservation.candidate.package_revision in retained
        ):
            raise RuntimeError("Package GC reservation conflicts with retention")
    return dict(
        package_revision=packages.journal_revision,
        package_links=len(links),
        open_pins=len(packages.open_pins),
        open_cleanup_tasks=sum(task.lease_open for task in packages.cleanup_tasks),
        reservation_revision=reservations.journal_revision,
        active_reservations=len(reservations.active),
    )


def verify_migration(lifecycle):
    """Compare one stable input set. The result cannot authorize cutover or GC."""
    paths = journal_sources(lifecycle)
    before = tuple(_identity(path) for path in paths)
    if before[0] is None:
        raise FileNotFoundError(paths[0])
    operations = lifecycle.management.operations()
    enablement = lifecycle.enablement_migrations.journal.management_snapshot()
    inventory, intents = _management_lookups(lifecycle)
    state, roots, retirement_sets = _instances(lifecycle.instances)
    revision, pending, receipts, proofs = _owners(
        lifecycle.owner_evidence,
        state,
        retirement_sets,
        lifecycle._membership_policy.retirement_policy,
    )
    security = lifecycle.security
    revoked = set(security.accepted_instance_revision_refs())
    security_revision = len(security.records())
    if security.prepare_acceptance_index() != security_revision:
        raise RuntimeError("Security revision differs from replay")
    if security.path.exists():
        with (
            _lock(security.path),
            journal_index(security.path, admission=True) as index,
        ):
            if (
                index is None
                or not index.current
                or index.revision != security_revision
            ):
                raise RuntimeError("Security checkpoint changed or unavailable")
            expected = _ExpectedRows(index, "revoked")
            for ref in revoked:
                expected.expect("revoked", _key(ref))
            expected.finish()
    for ref in revoked.union(state.instances):
        if security.blocks_acquisition((ref,)) != (ref in revoked):
            raise RuntimeError("Security acceptance differs from replay")
    instance_revision = state.revision
    non_session_holders = sum(
        row.release is None
        and row.family.lease_kind not in {"session_membership", "direct_host"}
        for row in state.families.values()
    )
    links = {
        (member.package_revision, row.family.family_id)
        for row in state.families.values()
        if row.release is None
        for member in row.family.members
    }
    # Package snapshot validates its own sources and loads Instance history.
    # Release the prior full replay before entering that independent reader.
    del state, retirement_sets
    protection = _package_protection(lifecycle, links)
    if tuple(_identity(path) for path in paths) != before:
        raise RuntimeError(
            "Lifecycle sources changed during verification. Retry offline."
        )
    return dict(
        authority="legacy-jsonl",
        cutover=False,
        inventory_revision=inventory,
        intent_revision=intents,
        security_revision=security_revision,
        management_operations=len(operations),
        unsettled_operations=sum(row.status != "terminal" for row in operations),
        enablement_revision=enablement.journal_revision,
        instance_revision=instance_revision,
        **protection,
        **proofs,
        owner_revision=revision,
        open_sessions=roots,
        open_non_session_holders=non_session_holders,
        pending_owners=pending,
        receipts=receipts,
        revoked_instances=len(revoked),
    )


def _lease_roots(layout):
    stamps = {}
    for name in ("process-startups", "session-owners"):
        directory = layout.root / name
        try:
            status = directory.lstat()
        except FileNotFoundError:
            continue
        if (
            not stat.S_ISDIR(status.st_mode)
            or status.st_uid != os.geteuid()
            or status.st_mode & 0o077
        ):
            raise PermissionError(directory)
        stamps[directory] = (status.st_dev, status.st_ino, status.st_ctime_ns)
    return stamps


def _probe_legacy_leases(roots):
    """Offline diagnostic for holders missing from the registration registry.

    Do this before the shared launch barrier. These probes cannot prevent
    an unregistered program from opening a lease after the observation.
    """
    busy = 0
    for directory, stamp in roots.items():
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino, info.st_ctime_ns) != stamp:
                raise RuntimeError("Lease directory changed during rehearsal")
            with os.scandir(fd) as entries:
                for entry in entries:
                    if not re.fullmatch(r"[a-f0-9]{64}\.lease", entry.name):
                        raise ValueError("Unknown legacy lease member")
                    lease = journal_file_lock_at(
                        fd, entry.name, "exclusive", blocking=False
                    )
                    try:
                        with lease as handle:
                            if os.fstat(handle.fileno()).st_nlink != 1:
                                raise ValueError("Invalid legacy lease identity")
                    except JournalLockUnavailable:
                        busy += 1
        finally:
            os.close(fd)
    return busy


def _drain_sources(layout, epoch, journals):
    """Identify the physical roots and every source used by the rehearsal."""
    if coding_fenced_product_exists(layout):
        raise RuntimeError("Product fence present, legacy rehearsal refused")
    roots = (
        epoch.authority_root,
        epoch.control_root,
        layout.root,
        layout.package_root,
    )
    directories = []
    for root in roots:
        info = root.lstat()
        if (
            not stat.S_ISDIR(info.st_mode)
            or info.st_uid != os.geteuid()
            or info.st_mode & 0o077
        ):
            raise PermissionError(root)
        directories.append((info.st_dev, info.st_ino))
    return (
        tuple(directories),
        _lease_roots(layout),
        tuple(_identity(path) for path in (*journals, layout.package_lockfile)),
    )


@contextmanager
def _drained_sources(layout, epoch, registrations, journals, baseline):
    """Exercise the legacy launch barrier and pin the journal lock files.

    No application callbacks or journal readers run inside this scope. All
    acquisitions are nonblocking, including the separate migration lock.
    """
    with registrations.exclusive_quiescence(store_id=epoch.store_id) as snapshot:
        if snapshot.active_registration_ids:
            raise RuntimeError("Legacy runtime registrations are still active")
        with ExitStack() as stack:
            if _drain_sources(layout, epoch, journals) != baseline:
                raise RuntimeError("Sources changed before writer drain")
            locks = {}
            paths = (
                layout.coordination_lock,
                layout.enablement_migration.with_name(
                    layout.enablement_migration.name + ".migration"
                ),
                *journals,
                layout.package_lockfile,
                epoch.control_root / "epoch.jsonl",
            )
            parents = {}
            for path in paths:
                if path.parent not in parents:
                    fd = os.open(
                        path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                    )
                    stack.callback(os.close, fd)
                    parents[path.parent] = fd
                name = path.name + DURABLE_LOCKED_JOURNAL.lock_suffix
                target = path.parent / name
                existing = _identity(target)
                handle = stack.enter_context(
                    journal_file_lock_at(
                        parents[path.parent],
                        name,
                        "exclusive",
                        blocking=False,
                        create=existing is None,
                    )
                )
                locks[target] = handle

            def recheck():
                if _drain_sources(layout, epoch, journals) != baseline:
                    raise RuntimeError("Sources changed during writer drain")
                for target, handle in locks.items():
                    info = os.fstat(handle.fileno())
                    if info.st_nlink != 1 or not os.path.samestat(info, target.lstat()):
                        raise RuntimeError("Journal lock changed during writer drain")
                resolve_coding_lifecycle_pre_b_members(layout)
                resolve_coding_package_pre_b_store_members(layout)

            recheck()
            yield len(locks)
            recheck()


def _inspect(root, members=None):
    inspection = snapshot_io._inspect_tree(
        root.descriptor,
        maximum_entries=snapshot_io.DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_ENTRIES,
        maximum_bytes=snapshot_io.DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_BYTES,
        maximum_depth=snapshot_io.DEFAULT_PACKAGE_POSIX_OFFLINE_RESTORE_MAX_DEPTH,
        top_level_names=members,
    )
    root.assert_visible()
    return inspection


def _physical_tree(root, tree):
    # Content equality alone cannot distinguish an inode replacement or
    # a write followed by a restore of the original bytes and mtime.
    digest = sha256()
    for entry in tree.entries:
        parts = tuple(entry.logical_path.split("/"))
        parent = snapshot_io._open_relative_directory(root.descriptor, parts[:-1])
        try:
            info = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
        finally:
            os.close(parent)
        if snapshot_io._native_identity(info) != tree.identities[parts]:
            raise RuntimeError("Snapshot member changed during metadata check")
        digest.update(
            json.dumps(snapshot_io._stable_file_metadata(info)).encode("ascii")
        )
    root.assert_visible()
    return digest.digest()


def _package_members(layout):
    members = resolve_coding_package_pre_b_store_members(layout)
    return frozenset((*members.store_bytes, *members.binding_history))


def _check_dormant_writers(staged, report):
    """Observe all staged source files together, outside the launch barrier."""
    descriptors = []
    with ExitStack() as files:
        for name, (source, tree, *_) in staged.items():
            start = len(descriptors)
            for entry in tree.entries:
                if entry.kind == "directory":
                    continue
                parts = tuple(entry.logical_path.split("/"))
                parent = snapshot_io._open_relative_directory(
                    source.descriptor, parts[:-1]
                )
                try:
                    fd = os.open(
                        parts[-1],
                        os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
                        dir_fd=parent,
                    )
                    files.callback(os.close, fd)
                finally:
                    os.close(parent)
                info = os.fstat(fd)
                if (
                    fd < 3
                    or not stat.S_ISREG(info.st_mode)
                    or info.st_nlink != 1
                    or snapshot_io._native_identity(info) != tree.identities[parts]
                ):
                    raise RuntimeError(f"{name} file changed before lease check")
                descriptors.append(fd)
            report[name.lower()]["lease_checks"] = len(descriptors) - start

        _probe_read_leases(descriptors)


def _probe_read_leases(descriptors):
    # The helper inherits only the pinned read descriptors. A separate
    # interpreter keeps Linux SIGIO delivery out of the maintenance host.
    try:
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-S",
                str(Path(__file__).with_name("_session_read_leases.py")),
            ],
            pass_fds=tuple(descriptors),
            input="".join(f"{fd}\n" for fd in descriptors),
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Source read lease check timed out") from exc
    if result.returncode == 75:
        raise RuntimeError("Source has a writable handle or a pending writer")
    if result.returncode or result.stdout.strip() != str(len(descriptors)):
        raise RuntimeError(f"Source read lease check failed: {result.stderr.strip()}")


@contextmanager
def _settings_snapshot(layout, workspace, *, probe=False):
    """Observe both CLI settings layers without creating configuration or locks."""
    if workspace is None:
        # Only the disposable Session layout lacks deployed settings.
        if (
            layout.root
            != layout.private_state_base / "plugin-state" / layout._session_namespace
            or layout.package_root
            != layout.private_data_base / "plugin-packages" / layout._session_namespace
        ):
            raise ValueError("Coding settings workspace is required")
        yield None, None
        return
    from loushang.coding.control.settings_store import coding_workspace_settings_paths
    from loushang.harness.package_product._coding_package_layout import (
        matches_coding_workspace_layout,
    )
    from loushang.harness.package_product._coding_source_snapshot import (
        _source_projection as projection,
    )

    if not matches_coding_workspace_layout(workspace, layout):
        raise ValueError("Unexpected Coding settings workspace")
    paths = dict(
        zip(
            ("global", "project"),
            coding_workspace_settings_paths(workspace),
            strict=True,
        )
    )
    if len(set(paths.values())) != 2:
        raise ValueError("Overlapping settings layers")

    with ExitStack() as stack:
        root = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
        stack.callback(os.close, root)
        snapshots = {}
        layers = {}
        descriptors = []

        def observe(path):
            projection.require_path(path, name="settings")
            try:
                parent = snapshot_io._open_relative_directory(
                    root, path.parent.parts[1:]
                )
            except FileNotFoundError:
                return None, (None, None, None)
            stack.callback(os.close, parent)
            # Keep all leaf reads relative to the directory admitted above.
            leaf = Path("/proc/self/fd") / str(parent) / path.name
            if not os.path.samestat(leaf.parent.stat(), os.fstat(parent)):
                raise RuntimeError("Coding settings changed during admission")
            return parent, (
                snapshot_io._native_identity(os.fstat(parent)),
                _identity(leaf),
                _identity(leaf.with_name(path.name + ".config.lock")),
            )

        for scope, path in sorted(paths.items(), key=lambda item: str(item[1])):
            parent, stamp = observe(path)
            if stamp[2] is not None:
                handle = stack.enter_context(
                    journal_file_lock_at(
                        parent, path.name + ".config.lock", "shared", blocking=False
                    )
                )
                if (
                    snapshot_io._native_identity(os.fstat(handle.fileno()))
                    != stamp[2][:2]
                ):
                    raise RuntimeError("Coding settings changed before lock")
            if parent is None:
                present, digest, patch = False, None, {}
            else:
                leaf = Path("/proc/self/fd") / str(parent) / path.name
                present, digest, patch = projection.read_patch(leaf)
                if present and probe:
                    fd = os.open(
                        path.name,
                        os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                        dir_fd=parent,
                    )
                    stack.callback(os.close, fd)
                    if fd < 3 or snapshot_io._stable_file_metadata(
                        os.fstat(fd)
                    ) != snapshot_io._stable_file_metadata(leaf.lstat()):
                        raise RuntimeError("Coding settings changed before lease check")
                    descriptors.append(fd)
            if present != (stamp[1] is not None) or observe(path)[1] != stamp:
                raise RuntimeError("Coding settings changed during read")
            if any(
                projection.looks_like_source_key(k) and k not in projection.source_keys
                for k in patch
            ):
                raise ValueError("Coding settings contain an unmapped source key")
            layers[scope] = dict(
                present=present,
                rawSha256=digest,
                settingsPath=str(path),
                sourcePatch={
                    key: patch[key] for key in projection.source_keys & patch.keys()
                },
            )
            snapshots[path] = stamp, digest

        disabled, configured = projection.classify(
            dict(productId=projection.product_id, projectionVersion=1, scopes=layers)
        )
        if descriptors:
            _probe_read_leases(descriptors)
        yield (
            snapshots,
            dict(
                present={scope: layer["present"] for scope, layer in layers.items()},
                disabled_entries=len(disabled),
                configured_keys=len(configured),
                lease_checks=len(descriptors),
            ),
        )
        for path, (expected, _) in snapshots.items():
            if observe(path)[1] != expected:
                raise RuntimeError("Coding settings changed during writer drain")


@contextmanager
def _stage_handoff(layout, journals):
    """Verify disjoint copies around a rehearsal, without publishing them."""
    cache = resolve_platform_paths().cache.resolve(strict=True)
    if any(cache.is_relative_to(root) for root in (layout.package_root, layout.root)):
        raise ValueError("Staging directory overlaps legacy sources")
    sources = {
        "Package": (layout.package_root, _package_members(layout)),
        "Journal": (layout.root, frozenset(p.name for p in journals if _identity(p))),
    }
    with (
        tempfile.TemporaryDirectory(prefix="drain-", dir=cache) as work,
        ExitStack() as pins,
    ):
        staged = {}
        report = {}
        for name, (path, members) in sources.items():
            source = pins.enter_context(closing(snapshot_io._PinnedRoot.open(path)))
            tree = _inspect(source, members)
            stamp = _physical_tree(source, tree)
            directory = Path(work) / name
            directory.mkdir(mode=0o700)
            target = pins.enter_context(
                closing(snapshot_io._PinnedRoot.open(directory))
            )
            snapshot_io._copy_tree(source.descriptor, target.descriptor, tree)
            snapshot_io._fsync_tree(target.descriptor, tree.entries)
            source.assert_visible()
            target.assert_visible()
            replica = _inspect(target)
            if replica.tree_digest != tree.tree_digest or any(
                replica.identities[key] == identity
                for key, identity in tree.identities.items()
            ):
                raise RuntimeError(f"{name} staging copy changed or aliases its source")
            staged[name] = (
                source,
                tree,
                stamp,
                target,
                replica,
                _physical_tree(target, replica),
            )
            report[name.lower()] = dict(
                entries=tree.entry_count, bytes=tree.byte_count, sha256=tree.tree_digest
            )

        yield report

        # Check the private copies and current sources after releasing the
        # shared launch barrier. A failure discards the entire rehearsal.
        for name, (source, tree, stamp, target, replica, copy_stamp) in staged.items():
            target.assert_visible()
            if (
                _inspect(target) != replica
                or _physical_tree(target, replica) != copy_stamp
            ):
                raise RuntimeError(f"{name} staging copy changed during rehearsal")
            members = sources[name][1]
            if name == "Package" and _package_members(layout) != members:
                raise RuntimeError("Package source changed during rehearsal")
            if (
                _inspect(source, members) != tree
                or _physical_tree(source, tree) != stamp
            ):
                raise RuntimeError(f"{name} source changed during rehearsal")

        _check_dormant_writers(staged, report)
        for name, (source, tree, stamp, *_) in staged.items():
            if _physical_tree(source, tree) != stamp or (
                name == "Package" and _package_members(layout) != sources[name][1]
            ):
                raise RuntimeError(f"{name} source changed during lease check")


def rehearse_writer_drain(layout, *, workspace=None):
    """Exercise a Linux offline handoff without publishing an authority."""
    if not sys.platform.startswith("linux"):
        raise OSError("The legacy writer drain rehearsal requires Linux")
    if coding_fenced_product_exists(layout):
        raise RuntimeError("Product fence present, legacy rehearsal refused")
    with _settings_snapshot(layout, workspace) as (settings, _):
        epoch = resolve_coding_package_epoch_layout(layout)
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id=uuid4().hex)
    try:
        registrations = PackagePosixPreFenceRegistrationOwner(
            epoch.authority_root,
            store_id=epoch.store_id,
            fences=PackageEpochFenceJournal(
                epoch.control_root / "epoch.jsonl", read_only=True
            ),
        )
        journals = journal_sources(lifecycle)
        baseline = _drain_sources(layout, epoch, journals)
        with _stage_handoff(layout, journals) as staged:
            report = verify_migration(lifecycle)
            lifecycle.release_owned_process_startup_lease()
            busy = _probe_legacy_leases(baseline[1])
            with _settings_snapshot(layout, workspace) as (locked, _):
                if settings != locked:
                    raise RuntimeError("Coding settings changed before writer drain")
                count = _check_writer_drain(
                    layout, epoch, registrations, journals, baseline, report, busy
                )
        # Readers can register again during copy verification. Reusing a
        # lease file leaves its parent directory identity unchanged.
        if _probe_legacy_leases(baseline[1]):
            raise RuntimeError("Legacy holders after writer drain (active_os_leases)")
        with _settings_snapshot(layout, workspace, probe=True) as (final, summary):
            if settings != final:
                raise RuntimeError("Coding settings changed after writer drain")
        resolve_coding_lifecycle_pre_b_members(layout)
        if _drain_sources(layout, epoch, journals) != baseline:
            raise RuntimeError("Sources changed after writer drain")
    finally:
        lifecycle.release_owned_process_startup_lease()
    return dict(
        report,
        drained_journals=len(journals),
        locked_paths=count,
        verified_staging=staged,
        settings=summary,
        permanent_exclusion=False,
        launch_barrier_released=True,
    )


def _check_writer_drain(layout, epoch, registrations, journals, baseline, report, busy):
    with _drained_sources(layout, epoch, registrations, journals, baseline) as count:
        unsettled = [
            key
            for key in (
                "open_sessions",
                "open_non_session_holders",
                "pending_owners",
                "unsettled_operations",
                "active_reservations",
                "open_cleanup_tasks",
                "open_pins",
                "unfinished_sets",
            )
            if report[key]
        ]
        if busy:
            unsettled.append("active_os_leases")
        if unsettled:
            raise RuntimeError("Unsettled legacy state: " + ", ".join(unsettled))
    return count
