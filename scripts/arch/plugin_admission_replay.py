"""Manual admission cost observations, outside the CI test routes."""

import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context

import pytest

from loushang.harness.journal import _lookup, journal_file_lock
from loushang.harness.plugin_management.instance_runtime import (
    _INSTANCE_INDEX_SCHEMA,
    PluginInstanceRuntimeLedger,
)
from loushang.harness.plugin_management.ledger import (
    PluginDesiredStateLedger,
    desired_recovery_reads,
)
from loushang.harness.plugin_management.service import PluginManagementService
from loushang.harness.session.plugin_lifecycle import _admission, _coding_admission
from tests.coding.probe_session_lifecycle_cost import (
    _local_base_lease,
    _workspace_admission_fixture,
    build_coding_plugin_lifecycle,
    cycle,
)


@pytest.mark.parametrize(
    "fault",
    [
        "cold",
        "control",
        "partial",
        "warm",
        "stale",
        "replace",
        "desired",
        "migration",
        "security",
        "reservation",
        "origin",
        "source",
        "both",
    ],
)
def test_reopen(tmp_path, monkeypatch, fault):
    home, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    try:
        for n in range(2, 9):
            cycle(host, n)
        if fault == "security":
            from dataclasses import replace

            from loushang.harness.plugin_management.instance_records import (
                PluginInstanceRevocationV1,
            )
            from loushang.harness.plugin_management.instance_runtime import (
                plugin_instance_security_acceptance_journal_path,
            )

            key = host.installation_key("coding.base")
            ref = (
                host.desired.snapshot()
                .installation(key)
                .selection.instance_revision_ref
            )
            host.security._accept(
                (
                    PluginInstanceRevocationV1.create(
                        installation_key=key,
                        instance_revision_ref=replace(ref, revision=42),
                        operation_id="old",
                        idempotency_key="old",
                        authority_reference="security:admin",
                        reason_code="source_revoked",
                    ),
                )
            )
        elif fault == "reservation":
            from tests.coding.probe_session_lifecycle_cost import _gc_history

            _gc_history(host, 10)
        _admission.prepare_admission(host)
        if fault == "cold":
            (home / "state" / "session-admission-v1").rename(home / "prior")
        elif fault == "control":
            _lookup._index_location(layout.management_operations, b"", True, True)[
                0
            ].with_suffix(".stamp").unlink()
        elif fault == "partial":
            _lookup._index_location(
                layout.instance_runtime, _INSTANCE_INDEX_SCHEMA, True, True
            )[0].with_suffix(".stamp").unlink()
            assert not _admission.prepare_admission(host, 1)["complete"]
        elif fault == "stale":
            layout.management_operations.touch()
        elif fault == "replace":
            file = layout.management_operations
            old = file.stat()
            replacement = file.with_suffix(".copy")
            replacement.write_bytes(file.read_bytes())
            os.utime(replacement, ns=(old.st_atime_ns, old.st_mtime_ns))
            replacement.replace(file)
        elif fault == "desired":
            layout.desired_state.touch()
        elif fault == "security":
            plugin_instance_security_acceptance_journal_path(
                layout.instance_runtime
            ).touch()
        elif fault == "reservation":
            layout.package_gc_reservations.touch()
        elif fault == "migration":
            layout.enablement_migration.touch()
        elif fault in {"origin", "source", "both"}:
            with _lookup.journal_index(
                layout.desired_state, gate=host.desired.gc_gate, admission=True
            ) as index:
                assert index.current
                if fault != "source":
                    index.db.execute(
                        "DELETE FROM entries WHERE kind IN ('origin','origin-revision')"
                    )
                if fault != "origin":
                    index.db.execute("DELETE FROM entries WHERE kind LIKE 'source-%'")
                index.checkpoint(index.revision)
    finally:
        host.release_owned_process_startup_lease()
    counts = Counter()
    checkpoint = _lookup.JournalIndex.checkpoint

    def observe(index, *args, **kw):
        result = checkpoint(index, *args, **kw)
        if index.paths[0] == layout.desired_state:
            counts["desired_write"] += 1
        return result

    monkeypatch.setattr(_lookup.JournalIndex, "checkpoint", observe)

    def count(cls, name, label):
        fn = getattr(cls, name)

        def track(*a, **kw):
            counts[label] += 1
            return fn(*a, **kw)

        monkeypatch.setattr(cls, name, track)

    count(PluginInstanceRuntimeLedger, "prepare_session_index", "prepare")
    count(PluginInstanceRuntimeLedger, "_stage_page", "page")
    count(PluginInstanceRuntimeLedger, "_load_epoch_records_unlocked", "full")
    count(PluginManagementService, "_load_and_replay_unlocked", "management")
    count(PluginDesiredStateLedger, "_load_and_replay_unlocked", "desired")
    for i in range(3):
        counts.clear()
        try:
            with _lookup.admission_read_scope(interactive=True):
                assert not _coding_admission.coding_admission_pending(layout)
                assert _lookup.requires_prepared_journal(layout.instance_runtime)
                host = build_coding_plugin_lifecycle(layout)
                try:
                    if fault in {"origin", "source", "both"}:
                        host.desired.prepare_session_selection()
                    _, origin = host.desired.session_installation(
                        host.installation_key("coding.base")
                    )
                    assert origin is not None
                    lease = _local_base_lease(host, f"probe-{i}")
                    lease.close()
                finally:
                    host.release_owned_process_startup_lease()
        finally:
            print(fault, i, dict(counts))

        if i or fault == "warm":
            assert not counts
        else:
            assert counts["full"] == 0
            assert counts["page"] == int(fault in {"cold", "partial"})
            assert counts["desired_write"] == int(
                fault in {"cold", "desired", "source", "origin", "both"}
            )
            assert counts["desired"] == int(
                fault not in {"migration", "security", "reservation"}
            )
            assert counts["management"] <= 1


@pytest.mark.parametrize("race", ["busy", "completed", "fenced", "removed", "invalid"])
def test_maintenance_race(tmp_path, monkeypatch, race):
    home, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    (home / "state" / "session-admission-v1").rename(home / "prior")
    prepare = _coding_admission.recover_coding_admission

    def unexpected(*a, **kw):
        pytest.fail("second lifecycle should not be constructed")

    def intervene(*a, **kw):
        if race == "completed":
            assert prepare(layout)["complete"]
        elif race == "removed":
            layout.instance_runtime.unlink()
        elif race == "fenced":
            monkeypatch.setattr(
                _coding_admission, "coding_fenced_product_exists", lambda _: True
            )
        elif race == "invalid":
            layout.desired_state.write_bytes(b"bad record\n")
            return prepare(*a, **kw)
        monkeypatch.setattr(
            _coding_admission, "build_coding_plugin_lifecycle", unexpected
        )
        if race == "busy":
            with journal_file_lock(
                _coding_admission.coding_maintenance_lock_path(layout.instance_runtime),
                "exclusive",
            ):
                return prepare(*a, **kw)
        return prepare(*a, **kw)

    monkeypatch.setattr(_coding_admission, "recover_coding_admission", intervene)
    with _lookup.admission_read_scope(interactive=True):
        assert _coding_admission.coding_admission_pending(layout) == (
            race != "completed"
        )
        assert _lookup.requires_prepared_journal(layout.instance_runtime) == (
            race == "completed"
        )


def test_reuse_lifetime(tmp_path, monkeypatch):
    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    ledger = host.desired
    calls = []
    load = ledger._load_and_replay_unlocked

    def record(*a, **kw):
        calls.append(kw)
        return load(*a, **kw)

    monkeypatch.setattr(ledger, "_load_and_replay_unlocked", record)
    try:
        with (
            pytest.raises(RuntimeError, match="interrupted"),
            desired_recovery_reads(layout.desired_state),
        ):
            inherited = copy_context()
            first = ledger.capture()
            assert ledger.transitions() == first[1]
            assert ledger.snapshot() == first[0]
            assert len(calls) == 1
            with desired_recovery_reads(layout.desired_state):
                assert ledger.capture() == first
            with ThreadPoolExecutor(1) as pool:
                assert pool.submit(inherited.run, ledger.capture).result() == first
            assert ledger.capture_read_only() == first
            assert len(calls) == 4
            assert ledger.capture() == first and len(calls) == 4
            layout.desired_state.touch()
            assert ledger.capture() == first and len(calls) == 5
            assert ledger.capture() == first and len(calls) == 5
            raise RuntimeError("interrupted")
        for _ in range(2):
            assert inherited.run(ledger.capture) == first
        assert len(calls) == 7
    finally:
        host.release_owned_process_startup_lease()


def test_write_and_tail_repair_invalidate_reuse(tmp_path, monkeypatch):
    from tests.harness.plugin_management.test_desired_state_ledger import (
        _mutation,
        _package,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    path = tmp_path / "desired.jsonl"
    ledger = PluginDesiredStateLedger(path)
    ledger.commit(_mutation(revision=0, state="installed_disabled", package=_package()))
    calls = []
    load = ledger._load_and_replay_unlocked

    def record(*args, **kwargs):
        calls.append(kwargs)
        return load(*args, **kwargs)

    monkeypatch.setattr(ledger, "_load_and_replay_unlocked", record)
    with desired_recovery_reads(path):
        assert ledger.snapshot().inventory_revision == 1
        ledger.commit(_mutation(revision=1, state="installed_enabled"))
        assert len(calls) == 2
        latest = ledger.capture()
        assert latest[0].inventory_revision == 2 and len(calls) == 3
        assert ledger.capture() == latest and len(calls) == 3
        with path.open("ab") as stream:
            stream.write(b'{"partial":')
        assert ledger.capture() == latest and len(calls) == 4
        assert ledger.capture() == latest and len(calls) == 5
        assert ledger.capture() == latest and len(calls) == 5


def test_healthy_automatic_observation(tmp_path, monkeypatch):
    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    assert _coding_admission.recover_coding_admission(layout)["complete"]
    connections = []
    connect = _lookup.sqlite3.connect

    def record(database, *args, **kwargs):
        connections.append(str(database))
        return connect(database, *args, **kwargs)

    monkeypatch.setattr(_lookup.sqlite3, "connect", record)
    with _lookup.admission_read_scope(interactive=True):
        assert not _coding_admission.coding_admission_pending(layout)
    assert all(uri.endswith("?mode=ro") for uri in connections)
    print("healthy automatic observation", len(connections))
    assert len(connections) == 1


@pytest.mark.parametrize(
    "fault", ["alone", "management", "instance", "late", "late_seal"]
)
def test_missing_prior_migration(tmp_path, monkeypatch, fault):
    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    try:
        key = host.installation_key("coding.base")
        package = host.desired.snapshot().installation(key).selection.package_revision
        host.migrate_legacy_enablement(
            key,
            package,
            legacy_disabled=False,
            manifest_enabled_default=True,
            legacy_input_fingerprint="f" * 64,
        )
        assert _admission.prepare_admission(host)["complete"]
    finally:
        host.release_owned_process_startup_lease()
    path = layout.enablement_migration
    target = _lookup._index_location(path, b"", True, True)[0]
    seal = target.with_suffix(".stamp")
    original = target.read_bytes(), seal.read_bytes()
    assert path.stat().st_size
    inherited = []
    if fault.startswith("late"):

        def lose(*args, **kwargs):
            inherited.append(copy_context())
            path.unlink()
            if fault == "late_seal":
                seal.unlink()
            return build_coding_plugin_lifecycle(*args, **kwargs)

        monkeypatch.setattr(_coding_admission, "build_coding_plugin_lifecycle", lose)
    else:
        path.unlink()
    if fault == "instance":
        _lookup._index_location(
            layout.instance_runtime, _INSTANCE_INDEX_SCHEMA, True, True
        )[0].with_suffix(".stamp").unlink()
    elif fault != "alone":
        _lookup._index_location(layout.management_operations, b"", True, True)[
            0
        ].with_suffix(".stamp").unlink()
    with _lookup.admission_read_scope(interactive=True):
        if fault == "alone":
            assert not _coding_admission.coding_admission_pending(layout)
            with pytest.raises(_lookup.AdmissionCheckpointChanged):
                build_coding_plugin_lifecycle(layout)
        else:
            assert _coding_admission.coding_admission_pending(layout)
    assert not path.exists()
    assert target.read_bytes() == original[0]
    if fault == "late_seal":
        assert not seal.exists()
    else:
        assert seal.read_bytes() == original[1]
    if fault.startswith("late"):
        assert len(inherited) == 1
        assert not inherited[0].run(_lookup._guard_missing_source, path)
