"""Opt-in checks for the Product snapshot's read scope and settlement conflicts."""

from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace as Row
from unittest.mock import Mock

import pytest

from loushang.harness.package_product.gc import projection
from loushang.harness.package_product.gc.custody import hold_offline_product_gc_guard
from loushang.harness.package_product.product_gc_executor import (
    PackageProductRootGcExecutor,
    PackageProductRootGcReadModel,
)


def attempt(reservation, settlement):
    return Row(
        reservation_id=reservation,
        settlement_id=settlement,
        deletion_start_operation_id="start",
        disposition="retryable_failure",
        error_code="retry",
    )


@pytest.mark.parametrize("count", [0, 1, 3])
@pytest.mark.parametrize("started", [False, True])
def test_status_reads_one_ordered_history_under_guard(count, started, monkeypatch):
    active = tuple(
        Row(kind="reserved", reservation_id=key, candidate=Row(package_revision=key))
        for key in ("first", "second", "third")[:count]
    )
    events = []

    class Records(tuple):
        def __iter__(self):
            events.append("pass")
            return super().__iter__()

    latest = attempt("first", "first")
    records = Records(
        (
            attempt("first", "first"),
            attempt("inactive", "second"),
            latest,
            attempt("third", "third"),
            attempt("inactive", "third"),
        )
    )

    @contextmanager
    def guard():
        events.append("guard")
        yield
        events.append("exit")

    def start(key):
        events.append(key)
        if started:
            return Row(operation_id="start", target_settlement_ids=(key,))
        return None

    monkeypatch.setattr(
        projection,
        "resolve_plugin_package_gc_root_target",
        lambda revision, **_: Row(settlement_id=revision),
    )
    results = Mock()
    results.records.return_value = records
    gate = Row(guard=guard, snapshot=lambda: Row(active=active), deletion_start=start)
    executor = PackageProductRootGcExecutor(
        gate, Mock(), Mock(), Mock(), Mock(), Mock(), results
    )
    rows = PackageProductRootGcReadModel(executor).snapshot()
    results.records.assert_called_once_with()
    assert events[0] == "guard" and events[-1] == "exit"
    assert [e for e in events if e in ("first", "second", "third")] == [
        reservation.reservation_id for reservation in active
    ]
    assert len(rows) == count
    if count == 0:
        assert "pass" not in events
        return
    if count > 1:
        assert events.count("pass") == 1
    assert rows[0].latest_attempt is latest
    assert rows[0].state == ("retryable_failure" if started else "evidence_conflict")
    for row in rows[1:]:
        assert row.state == "evidence_conflict"
        assert row.reason_code == "plugin_package_gc_result_conflict"
    executor.root_store.delete_settlement.assert_not_called()


@pytest.mark.parametrize("active, fail", [(True, False), (False, True), (False, False)])
def test_offline_guard_preserves_original_lock_order_and_exit(active, fail):
    trace = []

    @contextmanager
    def quiesce(*, store_id):
        trace.append(store_id)
        try:
            yield Row(active_runtime_lease_ids=("live",) if active else ())
        finally:
            trace.append("release")

    @contextmanager
    def guard(*, require_write):
        trace.append(("gate", require_write))
        try:
            yield
        finally:
            trace.append("unlock")

    product = Row(
        epoch_runtime=Row(
            registry=Row(store_id="store", exclusive_runtime_quiescence=quiesce)
        ),
        gc_gate=Row(guard=guard),
        assert_root_gc_authority_current=lambda: trace.append("current"),
    )
    scope = hold_offline_product_gc_guard(
        product, active_error=ValueError, require_write=False
    )
    if active:
        with pytest.raises(ValueError), scope:
            pytest.fail("active runtime entered GC")
        assert trace == ["store", "release"]
        return
    if fail:
        with pytest.raises(OSError), scope:
            raise OSError
    else:
        with scope:
            pass
    assert trace == [
        "store",
        "current",
        ("gate", False),
        "unlock",
        *([] if fail else ["current"]),
        "release",
    ]
