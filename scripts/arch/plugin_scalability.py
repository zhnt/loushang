"""Manual admission work counts on a real legacy journal, outside PR routes."""

import sqlite3
from collections import Counter

import pytest

from loushang.harness.journal import _lookup
from loushang.harness.plugin_management import instance_runtime
from loushang.harness.session.plugin_lifecycle import _admission, _coding_admission
from tests.coding.probe_session_lifecycle_cost import (
    _local_base_lease,
    _toggle,
    _workspace_admission_fixture,
    build_coding_plugin_lifecycle,
    cycle,
)


@pytest.mark.parametrize("changes,history", [(0, 4), (0, 32), (4, 32)])
def test_instance_pages(tmp_path, monkeypatch, changes, history):
    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    try:
        key = host.installation_key("coding.base")
        for n in range(changes):
            _toggle(host, key, "disable")
            _toggle(host, key, "enable")
            cycle(host, n + 2)
        for n in range(history):
            cycle(host, n + 100)
        assert _admission.prepare_admission(host)["complete"]
        with host.instances._session_index() as idx:
            idx.seal.unlink()
    finally:
        host.release_owned_process_startup_lease()
    counts = Counter()
    page = _lookup.JournalIndex.source_page

    def single(index, budget, **kw):
        if index.paths[0] == layout.instance_runtime:
            counts["pages"] += 1
            budget = 1
        return page(index, budget, **kw)

    lookup = instance_runtime._desired_selection_at

    def select(*args, **kwargs):
        counts["selection"] += 1
        return lookup(*args, **kwargs)

    class ObservedFamilies(dict):
        def items(self):
            counts["cleanup_walk"] += len(self)
            return super().items()

    empty = instance_runtime._empty_replay

    def observed():
        state = empty()
        state.families = ObservedFamilies()
        return state

    monkeypatch.setattr(instance_runtime, "_empty_replay", observed)
    monkeypatch.setattr(_lookup.JournalIndex, "source_page", single)
    monkeypatch.setattr(instance_runtime, "_desired_selection_at", select)
    for run in range(2):
        counts.clear()
        with _lookup.admission_read_scope(interactive=True):
            assert not _coding_admission.coding_admission_pending(layout)
            host = build_coding_plugin_lifecycle(layout)
            try:
                lease = _local_base_lease(host, f"probe-{run}")
                lease.close()
            finally:
                host.release_owned_process_startup_lease()
        print(changes, history, run, dict(counts))
        if run:
            assert not counts

        else:
            assert counts["pages"] == 3 + history * 2 + changes * 4
            assert counts["selection"] <= counts["pages"] + changes + 1
            assert counts["cleanup_walk"] == 0


@pytest.mark.parametrize("failure", ["commit", "seal", "exception"])
def test_failed_page_detaches_mutable_controls(tmp_path, monkeypatch, failure):
    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    try:
        ledger = host.instances
        expected = ledger.snapshot()
        with ledger._session_index() as index:
            index.seal.unlink()
        batch = instance_runtime._InstanceImport()
        page = ledger._index_projection.prepare_index_page
        assert page(1, batch) == (False, 1)
        assert batch.controls is not None
        commit = _lookup.JournalIndex._commit_and_seal
        calls = []

        def fail(index):
            if index.paths[0] != ledger.path:
                return commit(index)
            calls.append(index.offset)
            if failure == "exception":
                raise RuntimeError("interrupted")
            if failure == "seal":
                index.db.commit()
                raise OSError("seal not published")
            raise sqlite3.OperationalError("commit failed")

        with monkeypatch.context() as patch:
            patch.setattr(_lookup.JournalIndex, "_commit_and_seal", fail)
            exception = (
                RuntimeError if failure == "exception" else _lookup.JournalIndexRequired
            )
            with pytest.raises(exception):
                page(1, batch)
        assert len(calls) == 1 and calls[0] > 0
        assert batch.controls is batch.position is None
        done, revision = page(1, batch)
        assert not done and revision == (1 if failure == "seal" else 2)
        assert page(1024 * 1024, batch) == (True, expected.journal_revision)
        assert ledger.snapshot() == expected
        _local_base_lease(host, "after-retry").close()
    finally:
        host.release_owned_process_startup_lease()
