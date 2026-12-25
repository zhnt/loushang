"""Manual admission work counts on a real legacy journal, outside PR routes."""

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
    home, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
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
