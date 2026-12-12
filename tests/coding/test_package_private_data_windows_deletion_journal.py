"""Portable chain validation for native Windows deletion receipts."""

from __future__ import annotations

import json
import stat
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from loushang.harness.package_product._coding_posix_private_deletion_journal import (
    CodingArchPrivateDataDeletionEventV1,
)
from loushang.harness.package_product._coding_private_snapshot import (
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.package_product._coding_windows_private_confirmation import (
    CodingWindowsArchPrivateDataConfirmationOwner,
)
from loushang.harness.package_product._coding_windows_private_deletion_journal import (
    CodingWindowsArchPrivateDataDeletionTransaction,
    windows_arch_deletion_receipt_id,
)
from loushang.harness.plugin_management._private_data_deletion_windows import (
    decode_windows_deletion_event,
    validate_windows_deletion_sequence,
)
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionPlanV1,
    PluginPrivateDataDeletionReceiptV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)


def _events(*, present: bool) -> tuple[CodingArchPrivateDataDeletionEventV1, ...]:
    key = PluginInstallationKeyV1(
        product_id="coding",
        installation_scope="workspace",
        scope_id="workspace:" + "a" * 64,
        plugin_id="coding.arch.default",
    )
    target = CodingArchPrivateDataTargetSnapshotV1(
        root_path_digest="b" * 64,
        root_identity=(1, 2, stat.S_IFDIR | 0o700, 0, 3) if present else None,
        members=(),
    )
    plan = PluginPrivateDataDeletionPlanV1(
        key, "coding.arch.private-data:windows-v1", target.target_id
    )
    confirmation = PluginPrivateDataDeletionConfirmationV1(
        plan_fingerprint=plan.fingerprint,
        confirmation_id="arch-private-data:portable-deletion",
    )
    start = CodingArchPrivateDataDeletionEventV1(
        1, "started", plan, confirmation, target
    )
    receipt = PluginPrivateDataDeletionReceiptV1(
        installation_key=key,
        owner_id=plan.owner_id,
        target_id=plan.target_id,
        plan_fingerprint=plan.fingerprint,
        confirmation_id=confirmation.confirmation_id,
        receipt_id=windows_arch_deletion_receipt_id(plan, confirmation),
        disposition="deleted" if present else "already_absent",
    )
    if present:
        renamed = CodingArchPrivateDataDeletionEventV1(
            2, "renamed", plan, confirmation, target
        )
        completed = CodingArchPrivateDataDeletionEventV1(
            3, "completed", plan, confirmation, target, receipt
        )
        return start, renamed, completed
    completed = CodingArchPrivateDataDeletionEventV1(
        2, "completed", plan, confirmation, target, receipt
    )
    return start, completed


@pytest.mark.parametrize("present", [False, True])
def test_windows_deletion_event_chain_requires_exact_phases(present: bool) -> None:
    events = _events(present=present)
    validate_windows_deletion_sequence(
        events,
        owner_id="coding.arch.private-data:windows-v1",
        receipt_id=windows_arch_deletion_receipt_id,
        label="Windows Coding Arch",
    )
    for event in events:
        assert (
            decode_windows_deletion_event(
                canonical_json_bytes(event.to_dict()) + b"\n",
                CodingArchPrivateDataDeletionEventV1,
                label="Windows Coding Arch",
            )
            == event
        )
    with pytest.raises(ValueError, match="completion has no start"):
        validate_windows_deletion_sequence(
            (events[0], replace(events[-1], revision=2))
            if present
            else (replace(events[-1], revision=1),),
            owner_id="coding.arch.private-data:windows-v1",
            receipt_id=windows_arch_deletion_receipt_id,
            label="Windows Coding Arch",
        )
    with pytest.raises(ValueError, match="starts conflict"):
        validate_windows_deletion_sequence(
            (events[0], replace(events[0], revision=2)),
            owner_id="coding.arch.private-data:windows-v1",
            receipt_id=windows_arch_deletion_receipt_id,
            label="Windows Coding Arch",
        )
    with pytest.raises(ValueError, match="noncanonical"):
        decode_windows_deletion_event(
            json.dumps(events[0].to_dict(), indent=2).encode("utf-8"),
            CodingArchPrivateDataDeletionEventV1,
            label="Windows Coding Arch",
        )
    with pytest.raises(ValueError, match="invalid"):
        decode_windows_deletion_event(
            b'{"revision":1,"revision":1}',
            CodingArchPrivateDataDeletionEventV1,
            label="Windows Coding Arch",
        )


def test_windows_deletion_transaction_cannot_escape_offline_gate() -> None:
    transaction = CodingWindowsArchPrivateDataDeletionTransaction(
        Path("/unused-product-state"), -1
    )
    transaction._close()
    with pytest.raises(ValueError, match="transaction is closed"):
        transaction.events()


def test_windows_deletion_rechecks_absence_during_pending_replay(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    started, _completed = _events(present=False)
    key = started.plan.installation_key
    root = tmp_path / "installation"
    state_root = tmp_path / "product-state"
    package_root = tmp_path / "packages"
    confirmation_owner = object.__new__(CodingWindowsArchPrivateDataConfirmationOwner)
    object.__setattr__(confirmation_owner, "layout", SimpleNamespace(package_root=package_root))
    object.__setattr__(confirmation_owner, "product", SimpleNamespace(state_root=state_root))
    transaction = CodingWindowsArchPrivateDataDeletionTransaction(
        tmp_path / "transaction-state", -1, confirmation_owner
    )
    monkeypatch.setattr(
        type(confirmation_owner._targets.roots), "installation_root",
        lambda _roots, _layout, _key: root,
    )
    replies = iter((None, (1, 2)))

    def observe(_lineage, observed_key, observed_root, state, package, *, allow_pending):
        assert (observed_key, observed_root, state, package) == (
            key, root, state_root, package_root
        )
        assert allow_pending is True
        return SimpleNamespace(identity=next(replies))

    monkeypatch.setattr(type(transaction._root_lineage), "current_generation", observe)
    with pytest.raises(ValueError, match="Windows Coding Arch absent target changed"):
        transaction._capture_current(key, allow_pending=True)


def test_windows_present_deletion_completes_after_rename(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    started, renamed, completed = _events(present=True)
    confirmation_owner = object.__new__(CodingWindowsArchPrivateDataConfirmationOwner)
    object.__setattr__(confirmation_owner, "layout", object())
    object.__setattr__(confirmation_owner, "product", object())
    transaction = CodingWindowsArchPrivateDataDeletionTransaction(
        tmp_path,
        -1,
        confirmation_owner,
    )
    monkeypatch.setattr(
        transaction.__class__, "_scan", lambda _self: ((started, renamed), None)
    )
    monkeypatch.setattr(
        transaction.__class__,
        "_require_confirmation",
        lambda _self, _plan, _confirmation: None,
    )
    monkeypatch.setattr(
        transaction.__class__, "_append", lambda _self, _before, _staged, event: event
    )
    monkeypatch.setattr(
        type(confirmation_owner._targets.roots),
        "installation_root",
        lambda _roots, _layout, _key: tmp_path / "absent-root",
    )
    monkeypatch.setattr(
        transaction.__class__,
        "_require_tombstone",
        lambda _self, _started, *, present, domain=None: None,
    )
    assert completed.receipt is not None
    assert transaction.record_completion(started, completed.receipt) == completed
    monkeypatch.setattr(
        transaction.__class__,
        "_scan",
        lambda _self: ((started, renamed, completed), None),
    )
    assert transaction.record_completion(started, completed.receipt) == completed
