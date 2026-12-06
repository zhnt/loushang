"""Portable checks for the native Windows backup-expiry candidate journal."""

from __future__ import annotations

import stat
from contextlib import contextmanager, nullcontext
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import pytest

import loushang.coding.package.private_data_windows_backup_expiry_journal as journal
import loushang.harness.plugin_management._private_data_expiry_windows as core
from loushang.coding.package.private_data_backup_expiry_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
)
from loushang.coding.package.private_data_deletion_preview import (
    CodingArchPrivateDataMemberV1,
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.coding.package.private_data_restore_records import (
    CodingArchPrivateDataRestorePlanV1,
)
from loushang.coding.package.private_data_windows_archive_snapshot import (
    CodingWindowsArchBackupArchiveSnapshotV1,
)
from loushang.harness.plugin_management._private_data_expiry import (
    validate_expiry_history,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)

_EXPECTED_EXPIRY_EVENT_BYTES = 16 * 1024 * 1024


@pytest.mark.parametrize("fail", (False, True))
def test_expiry_transaction_keeps_restore_scope_through_exit(monkeypatch, fail):
    journal_type = journal.CodingWindowsArchBackupExpiryJournal
    restore_journal = journal.CodingWindowsArchPrivateDataRestoreJournal
    layout, product, restore = object(), object(), object()
    events = []

    def admit(self):
        assert self.layout is layout and self.product is product
        events.append("admit")

    @contextmanager
    def borrow(self):
        assert self.layout is layout and self.product is product
        events.append("restore open")
        try:
            yield restore
        finally:
            events.append("restore close")

    monkeypatch.setattr(journal_type, "__post_init__", admit)
    monkeypatch.setattr(restore_journal, "__post_init__", lambda self: None)
    monkeypatch.setattr(restore_journal, "transaction", borrow)
    expected = pytest.raises(RuntimeError, match="expiry interrupted") if fail else nullcontext()
    with expected, journal_type(layout, product).transaction() as active:
        assert active.layout is layout and active.product is product
        assert active.restore is restore
        events.append("expiry in original scope")
        if fail:
            raise RuntimeError("expiry interrupted")
    assert events == ["admit", "restore open", "expiry in original scope", "restore close"]


def _candidate() -> tuple[
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingWindowsArchBackupArchiveSnapshotV1,
]:
    files = CodingArchPrivateDataTargetSnapshotV1(
        root_path_digest=sha256(b"archive/files").hexdigest(),
        root_identity=(1, 2, stat.S_IFDIR | 0o700, 0, 1),
        members=(),
    )
    archive = CodingWindowsArchBackupArchiveSnapshotV1(
        root_path_digest=sha256(b"archive").hexdigest(),
        root_identity=(1, 3, stat.S_IFDIR | 0o700, 0, 1),
        files=files,
        manifest=CodingArchPrivateDataMemberV1(
            "manifest.json",
            "file",
            (1, 4, stat.S_IFREG | 0o600, 1, 1),
            sha256(b"x").hexdigest(),
        ),
    )
    key = PluginInstallationKeyV1(
        product_id="coding",
        installation_scope="workspace",
        scope_id="workspace:" + "a" * 64,
        plugin_id="coding.arch.default",
    )
    plan = CodingArchPrivateDataBackupExpiryPlanV1(
        installation_key=key,
        backup_id="b" * 64,
        backup_receipt_id="arch-backup:" + "b" * 64,
        source_target_id="present:" + "c" * 64,
        confirmation_id="arch-restore-confirm:" + "d" * 64,
        restore_completion_digest="e" * 64,
        restored_target_id="present:" + "f" * 64,
        desired_inventory_revision=3,
        archive_root_identity=archive.root_identity,
        archive_target_id=archive.target_id,
    )
    return (
        plan,
        CodingArchPrivateDataBackupExpiryConfirmationV1.create(
            plan, actor_id="operator:test", policy_revision="test:1"
        ),
        archive,
    )


def _events() -> tuple[journal.CodingWindowsArchBackupExpiryEventV1, ...]:
    plan, confirmation, archive = _candidate()
    receipt = CodingArchPrivateDataBackupExpiryReceiptV1.create(plan, confirmation)
    return (
        journal.CodingWindowsArchBackupExpiryEventV1(
            1, "confirmed", plan, confirmation
        ),
        journal.CodingWindowsArchBackupExpiryEventV1(
            2, "started", plan, confirmation, archive
        ),
        journal.CodingWindowsArchBackupExpiryEventV1(
            3, "renamed", plan, confirmation, archive
        ),
        journal.CodingWindowsArchBackupExpiryEventV1(
            4, "completed", plan, confirmation, archive, receipt
        ),
    )


def test_windows_expiry_events_require_exact_sequence_and_archive() -> None:
    events = _events()
    _, _, archive = _candidate()
    validate_expiry_history(events, label="Windows Coding Arch")
    for event in events:
        assert (
            journal.CodingWindowsArchBackupExpiryEventV1.from_dict(event.to_dict())
            == event
        )
    with pytest.raises(ValueError, match="history changed"):
        validate_expiry_history(
            (events[0], replace(events[2], revision=2)), label="Windows Coding Arch"
        )
    with pytest.raises(ValueError, match="history overlaps"):
        validate_expiry_history(
            (events[0], replace(events[0], revision=2)), label="Windows Coding Arch"
        )
    with pytest.raises(ValueError, match="history changed"):
        validate_expiry_history(
            (events[0], events[1], replace(events[3], revision=3)),
            label="Windows Coding Arch",
        )
    with pytest.raises(ValueError, match="archive changed"):
        replace(
            events[1],
            archive=replace(archive, root_identity=(1, 5, stat.S_IFDIR | 0o700, 0, 1)),
        )
    with pytest.raises(ValueError, match="receipt changed"):
        replace(events[3], receipt=None)


@pytest.mark.parametrize("changed", [False, True])
def test_windows_expiry_recaptures_archive_from_admitted_parent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, changed: bool
) -> None:
    plan, _confirmation, archive = _candidate()
    cls = journal.CodingWindowsArchBackupExpiryTransaction
    layout = SimpleNamespace()
    txn = cls(layout, SimpleNamespace(), SimpleNamespace())
    calls = []
    acl = object()
    manifest, source = object(), object()
    observed = (
        replace(archive, root_identity=(1, 5, stat.S_IFDIR | 0o700, 0, 1))
        if changed else archive
    )

    def check_plan(self, submitted):
        assert self is txn and submitted is plan
        calls.append("plan")

    def read_manifest(fd, name, access):
        assert (fd, name, access) == (19, plan.backup_id, acl)
        calls.append("manifest")
        return manifest, source

    def capture(parent, name, key, tree, receipt, *, snapshot_type):
        assert (parent, key, name, tree, receipt) == (
            tmp_path, plan.installation_key, plan.backup_id, source, manifest
        )
        assert snapshot_type is type(archive)
        calls.append("capture")
        return observed

    monkeypatch.setattr(cls, "_require_current_plan", check_plan)
    monkeypatch.setattr(cls, "_archive_io", SimpleNamespace(
        read_manifest=read_manifest, capture_archive=capture
    ))
    if changed:
        with pytest.raises(ValueError, match="Windows Coding Arch backup archive changed"):
            txn._require_pre_effect_archive(plan, tmp_path, 19, acl)
    else:
        assert txn._require_pre_effect_archive(plan, tmp_path, 19, acl) is archive
    assert calls == ["plan", "manifest", "capture"]


def test_windows_expiry_confirm_and_start_are_replayable_under_product_gate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, confirmation, archive = _candidate()
    saved: dict[str, bytes] = {}
    monkeypatch.setattr(journal, "_bind_arch_private_data_product", lambda *_: None)
    layout = SimpleNamespace()
    product = SimpleNamespace(state_root=tmp_path)
    manifest = SimpleNamespace(
        receipt_id=plan.backup_receipt_id, source_target_id=plan.source_target_id
    )
    source = SimpleNamespace(target_id=plan.source_target_id)
    monkeypatch.setattr(
        journal.CodingWindowsArchBackupExpiryTransaction, "_archive_io",
        SimpleNamespace(
            read_expiry_manifest=lambda *args, **kwargs: (manifest, source),
            capture_archive=lambda *args, **kwargs: archive,
        ),
    )
    key = plan.installation_key
    deletion = SimpleNamespace(
        plan=SimpleNamespace(installation_key=key),
        phase="completed",
        target=source,
        receipt=SimpleNamespace(disposition="deleted", receipt_id="delete:accepted"),
    )
    installation = SimpleNamespace(
        latest_instance_revision_ref="installed",
        selection=SimpleNamespace(desired_state="absent"),
    )
    desired = SimpleNamespace(
        inventory_revision=plan.desired_inventory_revision, installation=lambda _: installation,
    )

    def verify_confirmation(restore_plan, confirmation_id):
        # The proof replays the original restore revision while the expiry plan
        # binds the current, newer inventory revision.
        assert restore_plan.desired_inventory_revision == 2
        assert restore_plan.deletion_receipt_id == deletion.receipt.receipt_id
        assert confirmation_id == plan.confirmation_id
        return SimpleNamespace(confirmation_id=confirmation_id)

    restore = SimpleNamespace(
        layout=layout,
        product=SimpleNamespace(state_root=tmp_path),
        state_fd=5,
        _require_active=lambda: None,
        _label="Windows Coding Arch",
        _desired_state=SimpleNamespace(snapshot=lambda: desired),
        _deletion_history=lambda: (deletion,),
        _backup_parent=lambda _: tmp_path,
        _plan_type=CodingArchPrivateDataRestorePlanV1,
        _confirmation_type=journal.CodingWindowsArchPrivateDataRestoreTransaction._confirmation_type,
        completed_plan_revision_for=lambda _: 2,
        verify_confirmation=verify_confirmation,
        _completed_restore=lambda _: (
            SimpleNamespace(record_digest=plan.restore_completion_digest),
            SimpleNamespace(target_id=plan.restored_target_id),
        ),
    )

    monkeypatch.setattr(core, "windows_listdir_at", lambda state_fd: tuple(saved))
    monkeypatch.setattr(
        type(journal.CodingWindowsArchBackupExpiryTransaction._receipt_io),
        "read_private_receipt",
        lambda self, path, maximum_bytes: saved.get(path.name),
    )

    def publish(path: Path, raw: bytes, *, maximum_bytes: int) -> None:
        assert len(raw) <= maximum_bytes == _EXPECTED_EXPIRY_EVENT_BYTES
        if path.name + ".stage" in saved and saved[path.name + ".stage"] != raw:
            raise ValueError("receipt stage conflicts")
        saved.pop(path.name + ".stage", None)
        if path.name in saved and saved[path.name] != raw:
            raise ValueError("receipt changed")
        saved[path.name] = raw

    monkeypatch.setattr(
        type(journal.CodingWindowsArchBackupExpiryTransaction._receipt_io),
        "write_private_receipt",
        lambda self, path, raw, **kwargs: publish(path, raw, **kwargs),
    )
    transaction = journal.CodingWindowsArchBackupExpiryTransaction(
        layout,  # type: ignore[arg-type]
        product,  # type: ignore[arg-type]
        restore,  # type: ignore[arg-type]
    )
    with pytest.raises(ValueError, match="backup expiry restore owner changed"):
        transaction.confirm(plan, actor_id="operator:test", policy_revision="test:1")
    assert not saved
    restore.product = product
    assert (
        transaction.confirm(plan, actor_id="operator:test", policy_revision="test:1")
        == confirmation
    )
    assert (
        transaction.confirm(plan, actor_id="operator:test", policy_revision="test:1")
        == confirmation
    )
    with pytest.raises(ValueError, match="unfinished"):
        transaction.confirm(plan, actor_id="operator:other", policy_revision="test:1")
    started = transaction.begin(plan, confirmation, archive)
    assert started.phase == "started"
    assert transaction.begin(plan, confirmation, archive) == started
    assert len(transaction.events()) == 2
    with pytest.raises(ValueError, match="out of order"):
        transaction.advance(started, "completed")
    saved["arch-backup-expiry-00000002.json"] = b'{"revision":2,"revision":2}\n'
    with pytest.raises(ValueError, match="event is invalid"):
        transaction.events()
    saved["arch-backup-expiry-00000002.json"] = (
        canonical_json_bytes(started.to_dict()) + b"\n"
    )
    saved["arch-backup-expiry-00000003.json.stage"] = b"incomplete"
    with pytest.raises(ValueError, match="needs recovery"):
        transaction.events()
    with pytest.raises(ValueError, match="stage conflicts"):
        transaction.advance(started, "renamed")
    saved["arch-backup-expiry-00000003.json.stage"] = (
        canonical_json_bytes(_events()[2].to_dict()) + b"\n"
    )
    renamed = transaction.advance(started, "renamed")
    assert renamed.phase == "renamed"
    assert transaction.advance(renamed, "renamed") == renamed
    completed = transaction.advance(renamed, "completed")
    assert completed.receipt == CodingArchPrivateDataBackupExpiryReceiptV1.create(
        plan, confirmation
    )
    assert transaction.events() == _events()
    with pytest.raises(ValueError, match="checkpoint changed"):
        transaction.advance(started, "renamed")


def test_windows_expiry_event_accepts_full_archive_with_long_nested_names() -> None:
    plan, confirmation, archive = _candidate()
    session = "a" * 64
    parent = f"sessions/{session}"
    device = 2**64 - 1
    sessions_identity = (device, 6, stat.S_IFDIR | 0o700, 0, 1)
    session_identity = (device, 7, stat.S_IFDIR | 0o700, 0, 1)
    file_identity = (
        device,
        0,
        stat.S_IFREG | 0o600,
        1,
        1790922727000000000,
    )
    members = (
        CodingArchPrivateDataMemberV1("sessions", "directory", sessions_identity),
        CodingArchPrivateDataMemberV1(parent, "directory", session_identity),
        *(
            CodingArchPrivateDataMemberV1(
                f"{parent}/{'页' * 251}{index:04d}",
                "file",
                (file_identity[0], 2**64 - 1 - index, *file_identity[2:]),
                sha256(b"x").hexdigest(),
            )
            for index in range(4094)
        ),
    )
    assert len(members) == 4096
    assert len(members[-1].relative_path.rsplit("/", 1)[-1]) == 255
    archive = replace(
        archive,
        root_identity=(device, 3, stat.S_IFDIR | 0o700, 0, 1),
        files=replace(
            archive.files,
            root_identity=(device, 2, stat.S_IFDIR | 0o700, 0, 1),
            members=members,
        ),
    )
    plan = replace(
        plan,
        archive_root_identity=archive.root_identity,
        archive_target_id=archive.target_id,
    )
    confirmation = CodingArchPrivateDataBackupExpiryConfirmationV1.create(
        plan, actor_id="operator:test", policy_revision="test:1"
    )
    event = journal.CodingWindowsArchBackupExpiryEventV1(
        2, "started", plan, confirmation, archive
    )
    payload = canonical_json_bytes(event.to_dict()) + b"\n"
    assert 4 * 1024 * 1024 < len(payload) <= _EXPECTED_EXPIRY_EVENT_BYTES
