"""Manual admission cost observations, outside the CI test routes."""
from collections import Counter

import pytest

from loushang.harness.journal import _lookup
from loushang.harness.plugin_management.instance_runtime import PluginInstanceRuntimeLedger, _INSTANCE_INDEX_SCHEMA
from loushang.harness.plugin_management.ledger import PluginDesiredStateLedger
from loushang.harness.plugin_management.service import PluginManagementService
from loushang.harness.session.plugin_lifecycle import _admission, _coding_admission
from tests.coding.probe_session_lifecycle_cost import _workspace_admission_fixture, _local_base_lease, build_coding_plugin_lifecycle, cycle


@pytest.mark.parametrize("fault", ["cold", "control", "partial", "warm", "stale"])
def test_reopen(tmp_path,monkeypatch,fault):
    home,_,layout = _workspace_admission_fixture(tmp_path,monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    try:
        for n in range(2,9):
            cycle(host,n)
        _admission.prepare_admission(host)
        if fault=="cold":
            (home/"state"/"session-admission-v1").rename(home/"prior")
        elif fault=="control":
            _lookup._index_location(layout.management_operations,b"",True,True)[0].with_suffix(".stamp").unlink()
        elif fault=="partial":
            _lookup._index_location(layout.instance_runtime,_INSTANCE_INDEX_SCHEMA,True,True)[0].with_suffix(".stamp").unlink()
            assert not _admission.prepare_admission(host,1)["complete"]
        elif fault=="stale":
            layout.management_operations.touch()
    finally:
        host.release_owned_process_startup_lease()
    counts = Counter()
    checkpoint = _lookup.JournalIndex.checkpoint
    def observe(index,*args,**kw):
        if index.paths[0] == layout.desired_state:
            counts["desired_write"] += 1
        return checkpoint(index,*args,**kw)
    monkeypatch.setattr(_lookup.JournalIndex,"checkpoint",observe)
    def count(cls,name,label):
        fn=getattr(cls,name)
        def track(*a,**kw):
            counts[label]+=1
            return fn(*a,**kw)
        monkeypatch.setattr(cls,name,track)
    count(PluginInstanceRuntimeLedger,"prepare_session_index","prepare")
    count(PluginInstanceRuntimeLedger,"_stage_page","page")
    count(PluginInstanceRuntimeLedger,"_load_epoch_records_unlocked","full")
    count(PluginManagementService,"_load_and_replay_unlocked","management")
    count(PluginDesiredStateLedger,"_load_and_replay_unlocked","desired")
    for i in range(3):
        counts.clear()
        try:
            with _lookup.admission_read_scope(interactive=True):
                if _admission.legacy_admission_pending(layout):
                    with _lookup.admission_read_scope(interactive=False):
                        assert _coding_admission.recover_coding_admission(layout)["complete"]
                    assert not _admission.legacy_admission_pending(layout)
                host=build_coding_plugin_lifecycle(layout)
                try:
                    host.desired.session_installation(host.installation_key("coding.base"))
                    lease=_local_base_lease(host,f"probe-{i}")
                    lease.close()
                finally:
                    host.release_owned_process_startup_lease()
        finally:
            print(fault,i,dict(counts))
