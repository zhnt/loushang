"""Start-gate writes retain checkpointed bytes and retired attempt IDs."""

from __future__ import annotations

import pytest
from loushang.coding.package.product_worker_history_checkpoint import (
    CodingWorkerHistoryCheckpointV1,
)
from loushang.coding.package.product_worker_history_stream_snapshot import (
    CODING_WORKER_HISTORY_STREAM_STEMS,
    CodingWorkerHistoryStreamSnapshotV1,
)
from loushang.coding.package.product_worker_start_gate_journal import (
    CodingWorkerStartGateJournalError,
)

from loushang.harness.worker._segmented_history import (
    CodingWorkerSegmentedHistoryV1,
)
from loushang.harness.worker.history._checkpoint_history import (
    _CODING_CHECKPOINT_HISTORY as _CHECKPOINT_HISTORY,
)
from loushang.harness.worker.history._start_gate_store import (
    assert_checkpoint_attempt_available,
)


def test_start_gate_checkpoint_refuses_rewritten_source_and_retired_attempt() -> None:
    original = b'{"journalRevision":1}\n'
    appended = b'{"journalRevision":2}\n'
    snapshots = tuple(
        CodingWorkerHistoryStreamSnapshotV1.capture(
            stem=stem,
            active_generation=0,
            last_sealed_revision=0,
            segments=(original if stem == "worker-start-gates" else b"",),
        )
        for stem in CODING_WORKER_HISTORY_STREAM_STEMS
    )
    checkpoint = CodingWorkerHistoryCheckpointV1.create(
        journal_revision=1,
        scope_id="scope",
        store_id="store",
        attempt_id="a" * 32,
        receipt_fingerprint="b" * 64,
        previous_digest="",
        gc_reservation_revision=0,
        backup_topology_revision="coding-product-backup-types:" + "c" * 64,
        stream_snapshots=snapshots,
        new_opt_in_operation_ids=(),
        new_attempt_ids=("a" * 32,),
        new_receipt_fingerprints=("b" * 64,),
        opt_in_generation_high_water=(),
        supervisor_epoch_high_water=(),
    )
    history = CodingWorkerSegmentedHistoryV1(
        manifest=None, segments=(original + appended,)
    )
    assert (
        _CHECKPOINT_HISTORY.verify_source_revision(
            (checkpoint,),
            history,
            stream_index=3,
            error_type=CodingWorkerStartGateJournalError,
            code="coding_worker_start_gate_checkpoint_source_changed",
        )
        == 1
    )

    rewritten = CodingWorkerSegmentedHistoryV1(
        manifest=None, segments=(b'{"journalRevision":9}\n' + appended,)
    )
    with pytest.raises(CodingWorkerStartGateJournalError) as changed:
        _CHECKPOINT_HISTORY.verify_source_revision(
            (checkpoint,),
            rewritten,
            stream_index=3,
            error_type=CodingWorkerStartGateJournalError,
            code="coding_worker_start_gate_checkpoint_source_changed",
        )
    assert changed.value.code == "coding_worker_start_gate_checkpoint_source_changed"

    with pytest.raises(CodingWorkerStartGateJournalError) as retired:
        assert_checkpoint_attempt_available(
            (checkpoint,), "a" * 32, error_type=CodingWorkerStartGateJournalError
        )
    assert retired.value.code == "coding_worker_start_gate_attempt_retired"
