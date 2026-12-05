from __future__ import annotations

from contextlib import nullcontext
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from loushang.coding.package import (
    product_worker_windows_stage_retirement as retirement,
)
from loushang.coding.package.product_worker_windows_launch_intent import (
    CodingWindowsWorkerLaunchIntentV1,
)
from loushang.coding.package.product_worker_windows_recovery_inventory import (
    CodingWindowsWorkerRecoveryAttemptV1,
)
from loushang.coding.package.product_worker_windows_reserved_review import (
    CodingWindowsWorkerReservedNoEffectReviewV1,
)
from loushang.coding.package.product_worker_windows_stage_retirement import (
    CodingWindowsWorkerStageRetirementReceiptV1,
)
from loushang.coding.package.product_worker_windows_stage_retirement import (
    _operations as _complete_stage_retirement,
)
from loushang.harness.package_product import _windows_worker_retirement as owner


def _history() -> tuple[
    CodingWindowsWorkerLaunchIntentV1,
    CodingWindowsWorkerReservedNoEffectReviewV1,
    CodingWindowsWorkerStageRetirementReceiptV1,
    CodingWindowsWorkerRecoveryAttemptV1,
]:
    intent = CodingWindowsWorkerLaunchIntentV1(
        attempt_id="a" * 32,
        stage_identity=(1, 10),
        receipt_fingerprint="b" * 64,
        request_fingerprint="c" * 64,
        identity_fingerprint="d" * 64,
        runtime_fingerprint="e" * 64,
        payload_digest="f" * 64,
        owner_id="owner-1",
        supervisor_epoch=1,
    )
    review = CodingWindowsWorkerReservedNoEffectReviewV1(
        attempt_id=intent.attempt_id,
        intent_fingerprint=intent.fingerprint,
        lease_owner_revision=3,
        native_revision=2,
        stage_identity=(1, 10, 1, 0, 100),
        directory_identities=(),
        marker_identity=(1, 11, 1, 200, 101),
        executable_identity=(1, 12, 1, 1024, 102),
        executable_digest=intent.payload_digest,
        entrypoint="worker.exe",
    )
    receipt = CodingWindowsWorkerStageRetirementReceiptV1(
        attempt_id=intent.attempt_id,
        review_fingerprint=review.fingerprint,
        stage_identity=intent.stage_identity,
    )
    attempt = CodingWindowsWorkerRecoveryAttemptV1(
        attempt_id=intent.attempt_id,
        payload_directory_identity=None,
        native_phase="settled",
        native_revision=2,
        native_phase_history=("reserved", "settled"),
        native_witness_present_history=(False, False),
        supervisor_phase=None,
        supervisor_revision=None,
        supervisor_process_settled=None,
        native_worker_request_fingerprint=intent.request_fingerprint,
        native_receipt_fingerprint=intent.receipt_fingerprint,
        launch_request_fingerprint=intent.request_fingerprint,
        launch_receipt_fingerprint=intent.receipt_fingerprint,
        launch_identity_fingerprint=intent.identity_fingerprint,
        launch_stage_identity=intent.stage_identity,
    )
    return intent, review, receipt, attempt


def test_unlaunched_retirement_inventory_keeps_partial_publications() -> None:
    attempt_id = "a" * 32
    assert _complete_stage_retirement.attempt_ids_from_names(
        (
            f"worker-unlaunched-stage-retire-{attempt_id}.json.stage",
            f"worker-unlaunched-stage-root-delete-{attempt_id}.json",
            f"worker-unlaunched-stage-retired-{attempt_id}.json",
        )
    ) == frozenset({attempt_id})


def test_completed_unlaunched_retirement_requires_exact_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    intent, review, receipt, attempt = _history()
    monkeypatch.setattr(type(retirement._UNLAUNCHED_STAGE.records), "read_start", lambda *_: review)
    monkeypatch.setattr(type(retirement._UNLAUNCHED_STAGE.records), "read_receipt", lambda *_: receipt)
    monkeypatch.setattr(
        type(retirement._UNLAUNCHED_STAGE.records), "read_root_intent", lambda *_: receipt
    )
    operations = retirement._UNLAUNCHED_STAGE
    monkeypatch.setattr(
        type(operations.reviews.histories.intent_records), "read_under_guard", lambda *_: intent
    )
    monkeypatch.setattr(
        type(retirement._UNLAUNCHED_STAGE), "other_artifact", lambda *_: False
    )
    operations.require_completed(
        None,
        attempt,  # type: ignore[arg-type]
    )
    for changed in (
        {"native_phase_history": ("profile_effect", "settled")},
        {"native_witness_present_history": (False, True)},
        {"native_revision": 3},
        {"supervisor_phase": "stopped"},
        {"native_receipt_fingerprint": "0" * 64},
        {"payload_directory_identity": intent.stage_identity},
    ):
        with pytest.raises(retirement.CodingWindowsWorkerUnlaunchedRetirementError):
            operations.require_completed(
                None,
                replace(attempt, **changed),  # type: ignore[arg-type]
            )
    monkeypatch.setattr(type(retirement._UNLAUNCHED_STAGE.records), "read_root_intent", lambda *_: None)
    with pytest.raises(retirement.CodingWindowsWorkerUnlaunchedRetirementError):
        operations.require_completed(
            None,
            attempt,  # type: ignore[arg-type]
        )


def test_unlaunched_retirement_replays_after_root_deletion(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    intent, review, receipt, attempt = _history()
    writes: list[Path] = []
    removals: list[bool] = []
    rechecks: list[bool] = []
    product = SimpleNamespace(
        state_root=tmp_path,
        assert_root_gc_authority_current=lambda: rechecks.append(True),
    )
    records = retirement._UNLAUNCHED_STAGE.records
    start_path = records.start_path(product, review.attempt_id)
    intent_path = records.root_intent_path(product, review.attempt_id)
    receipt_path = records.receipt_path(product, review.attempt_id)
    retained = {start_path: review.to_bytes(), intent_path: receipt.to_bytes()}

    def publish(path: Path, raw: bytes, *, maximum_bytes: int) -> None:
        assert len(raw) <= maximum_bytes
        retained[path] = raw
        writes.append(path)

    def read(
        path: Path, *, maximum_bytes: int, allow_unpublished_stage: bool
    ) -> bytes | None:
        assert allow_unpublished_stage
        raw = retained.get(path)
        assert raw is None or len(raw) <= maximum_bytes
        return raw

    intents = retirement._UNLAUNCHED_STAGE.reviews.histories.intent_records
    monkeypatch.setattr(type(intents), "read_under_guard", lambda *_: intent)
    operations = replace(
        retirement._UNLAUNCHED_STAGE,
        records=replace(
            records, io=SimpleNamespace(read_private_receipt=read, write_private_receipt=publish)
        ),
        reviews=replace(
            retirement._UNLAUNCHED_STAGE.reviews,
            histories=SimpleNamespace(
                inspect_inventory_under_guard=lambda _product: (attempt,),
                intent_records=intents,
            ),
        ),
        entry_product_id=None,
    )
    monkeypatch.setattr(
        owner, "_bound_retirement_root", lambda *_a, **_k: nullcontext((None, 1))
    )
    monkeypatch.setattr(owner, "windows_worker_stage_exists", lambda *_: False)
    monkeypatch.setattr(type(operations), "other_artifact", lambda *_: False)
    monkeypatch.setattr(
        type(operations), "remove_remaining", lambda *_: removals.append(True)
    )

    assert operations.retire(product, expected_review=review) == receipt
    assert operations.retire(product, expected_review=review) == receipt
    assert writes == [receipt_path]
    assert removals == [True]
    assert rechecks == [True]

    monkeypatch.setattr(type(intents), "read_under_guard", lambda *_: None)
    with pytest.raises(
        retirement.CodingWindowsWorkerUnlaunchedRetirementError, match="_intent_changed"
    ):
        operations.retire(product, expected_review=review)
