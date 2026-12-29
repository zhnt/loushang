"""Manual admission work counts on a real legacy journal, outside PR routes."""

import sqlite3
from collections import Counter

import pytest

from loushang.harness.journal import _lookup
from loushang.harness.plugin_management import instance_runtime
from loushang.harness.plugin_management._instance import history as instance_history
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

    lookup = instance_history._desired_selection_at

    def select(*args, **kwargs):
        counts["selection"] += 1
        return lookup(*args, **kwargs)

    class ObservedFamilies(dict):
        def items(self):
            counts["cleanup_walk"] += len(self)
            return super().items()

    empty = instance_history._empty_replay

    def observed():
        state = empty()
        state.families = ObservedFamilies()
        return state

    monkeypatch.setattr(instance_history, "_empty_replay", observed)
    monkeypatch.setattr(_lookup.JournalIndex, "source_page", single)
    monkeypatch.setattr(instance_history, "_desired_selection_at", select)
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


@pytest.mark.parametrize(
    "fault", ["healthy", "direct", "accepted", "changed", "reserved", "stale"]
)
def test_omission_rechecks_admission(tmp_path, monkeypatch, fault):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )
    from tests.coding.probe_session_lifecycle_cost import _gc_history

    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    try:
        key = host.installation_key("coding.base")
        selection = host.desired.snapshot().installation(key).selection
        ref, package = selection.instance_revision_ref, selection.package_revision
        if fault in {"direct", "accepted"}:
            revocation = PluginInstanceRevocationV1.create(
                installation_key=key,
                instance_revision_ref=ref,
                operation_id="old-writer",
                idempotency_key="old-retry",
                authority_reference="security:admin",
                reason_code="source_revoked",
            )
            if fault == "direct":
                host.instances.begin_revoke(revocation)
            else:
                host.security._accept((revocation,))
        elif fault == "reserved":
            _gc_history(host, 3, blocked=True)
        elif fault == "changed":
            _toggle(host, key, "disable")
        assert _admission.prepare_admission(host)["complete"]
        with _lookup.admission_read_scope(interactive=True):
            assert not _coding_admission.coding_admission_pending(layout)
            if fault == "stale":
                layout.instance_runtime.touch()

            def forbidden(*a, **kw):
                pytest.fail("omission triggered historical replay")

            monkeypatch.setattr(host.instances, "_load_sources", forbidden)
            monkeypatch.setattr(host.desired, "_load_and_replay_unlocked", forbidden)
            monkeypatch.setattr(host.security, "_load_unlocked", forbidden)
            monkeypatch.setattr(host._gc_reservations, "_replay_unlocked", forbidden)
            before = layout.instance_runtime.read_bytes()
            try:
                allowed = host.instances.confirms_missing_revision(key, ref, package)
            except (
                instance_runtime.PluginInstanceRuntimeError,
                _lookup.AdmissionCheckpointChanged,
            ):
                assert fault in {"changed", "accepted", "direct", "stale"}
                allowed = False
            assert allowed == (fault == "healthy")
            assert layout.instance_runtime.read_bytes() == before
    finally:
        host.release_owned_process_startup_lease()


@pytest.mark.parametrize(
    "fault", ["leaf", "parent", "link", "permission", "child", "replaced", "portable"]
)
def test_only_confirmed_missing_root_is_distinct(tmp_path, monkeypatch, fault):
    from loushang.harness.resources.plugins import revisions
    from loushang.harness.resources.plugins.types import PluginSource

    store = revisions.PluginRevisionStore(tmp_path)
    root = store.revision_root / ("a" * 64)
    if fault != "parent":
        store.revision_root.mkdir()
    if fault == "link":
        root.symlink_to(tmp_path / "absent")
    elif fault == "permission":

        def fail(path):
            raise PermissionError(path)

        monkeypatch.setattr(revisions, "_open_directory", fail)
    elif fault == "child":
        root.mkdir()

        def fail_child(fd):
            raise FileNotFoundError(2, "missing", str(root / "file"))

        monkeypatch.setattr(revisions, "_capture_tree", fail_child)
    elif fault == "replaced":
        original = revisions._open_directory

        def replace(path):
            path.parent.rename(tmp_path / "old")
            path.parent.mkdir()
            return original(path)

        monkeypatch.setattr(revisions, "_open_directory", replace)
    elif fault == "portable":
        monkeypatch.setattr(
            revisions, "_supports_descriptor_relative_revision_io", lambda: False
        )
    with pytest.raises(revisions.PluginRevisionError) as raised:
        store.reopen(root.name, source=PluginSource(path=tmp_path))
    error = raised.value
    assert error.code == "plugin_revision_unavailable"
    assert isinstance(error, revisions._MissingPublishedRevision) == (fault == "leaf")
    if fault == "leaf":
        assert isinstance(error.__cause__, FileNotFoundError)


def test_omission_checks_binding_and_eligibility(tmp_path):
    from types import SimpleNamespace as NS

    from loushang.harness.plugin_management.assembly import _OptionalRevisions
    from loushang.harness.resources.plugins.revisions import _MissingPublishedRevision

    calls = []
    eligible = "optional"
    policy = _OptionalRevisions(frozenset({eligible}), calls.append)
    key = NS(plugin_id=eligible)
    package = NS(
        plugin_id=eligible,
        package_source_identity="source",
        package_content_digest="content",
        dependency_lock_digest="lock",
    )
    error = _MissingPublishedRevision(
        "missing", code="plugin_revision_unavailable", path=tmp_path / "content"
    )

    def check(*args):
        calls.append("verified")
        return True

    host = NS(instances=NS(confirms_missing_revision=check))
    fields = dict(
        plugin_id=eligible,
        source_identity="source",
        content_digest="content",
        dependency_lock=NS(digest="lock"),
    )
    for field in fields:
        other = NS(digest="other") if field == "dependency_lock" else "other"
        assert not policy.omit(
            host, key, None, package, NS(**(fields | {field: other})), error
        )
    assert not _OptionalRevisions(frozenset(), calls.append).omit(
        host, key, None, package, NS(**fields), error
    )
    assert not calls
    assert policy.omit(host, key, None, package, NS(**fields), error)
    assert calls == ["verified", eligible]


def test_no_survivors_does_not_hide_cleanup_failure(tmp_path):
    from loushang.coding.composition.capability_plugins import (
        _CAPABILITY_WORKSPACE as policy,
    )
    from loushang.coding.composition.capability_plugins import (
        CodingCapabilityPluginCleanupCustodian as Custody,
    )
    from loushang.coding.composition.capability_plugins import (
        CodingCapabilityPluginCompositionError as Error,
    )
    from loushang.harness.resources.plugins.authority import PluginRuntimeResolution

    error = Error("none", code=policy._management_disabled_code)

    def disabled():
        return policy.is_management_disabled(
            error, error_type=Error, cleanup_custodian=Custody
        )

    assert disabled()
    attempts = []

    def cleanup():
        attempts.append(True)
        if len(attempts) == 1:
            raise OSError("busy")

    with pytest.raises(Error):
        Custody.prepare_managed_group(
            tmp_path,
            resolve=lambda: (PluginRuntimeResolution((), (), ()), {}, {}),
            compile_selected=lambda *a: pytest.fail("empty group published"),
            no_selection=lambda: error,
            cleanup_note_prefix="cleanup",
            management_state_cleanup=None,
            state_cleanup=cleanup,
            private_state_cleanup=None,
        )
    assert not disabled()
    Custody.retained_on(error).close()
    assert len(attempts) == 2


@pytest.mark.parametrize("interactive", [True, False])
def test_migration_retry_after_install(tmp_path, monkeypatch, interactive):
    from loushang.harness.plugin_management.assembly import (
        _migrate_managed_plugin_enablement,
    )
    from loushang.harness.plugin_management.ledger import _recovery
    from tests.coding.probe_session_lifecycle_cost import package_revision_ref

    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    key = host.installation_key("coding.lsp.default")
    package = package_revision_ref(
        plugin_id=key.plugin_id,
        plugin_version="1.0.0",
        package_content_digest="c" * 64,
        dependency_lock_digest="d" * 64,
        package_source_identity="embedded:coding.lsp.default",
    )
    scopes = []
    submit = host.enablement_migrations._submit

    def interrupt(*args, **kwargs):
        scopes.append(_recovery.get())
        if kwargs["action"] == "enable":
            raise RuntimeError("interrupted before enable")
        return submit(*args, **kwargs)

    def migrate():
        _migrate_managed_plugin_enablement(
            host, key, package, legacy_disabled=False, manifest_enabled_default=True
        )

    def history():
        return tuple(
            row
            for row in host.desired.transitions()
            if row.committed_state.installation_key == key
        )

    try:
        with _lookup.admission_read_scope(interactive=interactive):
            assert not history()
            with monkeypatch.context() as patch:
                patch.setattr(host.enablement_migrations, "_submit", interrupt)
                with pytest.raises(RuntimeError, match="interrupted before enable"):
                    migrate()
            assert _recovery.get() is None
            assert len(scopes) == 2 and scopes[0] is scopes[1]
            if interactive:
                assert (
                    not scopes[0].active and scopes[0].owner is scopes[0].view is None
                )
            else:
                assert scopes == [None, None]
            [installed] = history()
            assert (
                installed.committed_state.selection.desired_state
                == "installed_disabled"
            )
            migrate()
            assert _recovery.get() is None
            before, enabled = history()
            assert before == installed
            assert (
                enabled.committed_state.selection.desired_state == "installed_enabled"
            )
            assert host.enablement_migrations.journal.has_session_receipt(key)
    finally:
        host.release_owned_process_startup_lease()
