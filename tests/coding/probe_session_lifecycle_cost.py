"""Opt-in local regression probes for the managed Session path."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from loushang.harness.journal import _lookup
from loushang.harness.package_product._coding_package_layout import (
    resolve_ephemeral_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    build_coding_plugin_lifecycle,
    package_revision_ref,
)
from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
    CodingOwnerGenerationEvidenceError,
)
from tests.harness.resources.packages.test_plc9b_lease_registry import (
    registry as _epoch_registry_fixture,
)


@pytest.fixture
def managed(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    layout = resolve_ephemeral_coding_plugin_lifecycle_state_layout(
        tmp_path / "state",
        cwd=tmp_path / "workspace",
    )
    lifecycle = build_coding_plugin_lifecycle(layout)
    key = lifecycle.installation_key("coding.base")
    lifecycle.bootstrap_first_party_default(
        key,
        package_revision_ref(
            plugin_id="coding.base",
            plugin_version="1.0.0",
            package_content_digest="a" * 64,
            dependency_lock_digest="b" * 64,
            package_source_identity="embedded:coding.base",
        ),
    )
    try:
        yield lifecycle
    finally:
        lifecycle.release_owned_process_startup_lease()


def acquire(lifecycle, i: int):
    return lifecycle.acquire_session(
        lifecycle.installation_key("coding.base"),
        session_id=f"session-{i}",
        lease_attempt_id=f"attempt-{i}",
        owner_contributions=(("commands.session", ("coding.standard",)),),
    )


def receipts(i: int | str):
    return (
        OwnerGenerationRetirementReceipt(
            owner_reference="commands.session",
            owner_generation_reference=f"generation:{i}",
            retirement_handle=f"retirement:{i}",
            contribution_ids=("coding.standard",),
        ),
    )


def cycle(lifecycle, i: int):
    lease = acquire(lifecycle, i)
    lease.prepare_owner_generations(receipts(i))
    lease.publish_owner_generations(receipts(i))
    lease.retire_owner_generations(receipts(i))
    lease.close()


def test_new_lifecycle_uses_only_target_rows(managed, monkeypatch):
    for i in range(5):
        cycle(managed, i)
    live = [acquire(managed, i) for i in range(5, 9)]
    other = build_coding_plugin_lifecycle(managed.layout)

    def forbidden(*args, **kwargs):
        pytest.fail("ordinary Session replayed history or ran workspace recovery")

    try:
        with monkeypatch.context() as patch:
            patch.setattr(other.instances, "_load_epoch_records_unlocked", forbidden)
            patch.setattr(other.instances, "_stage_page", forbidden)
            patch.setattr(other.owner_evidence, "_stage_page", forbidden)
            patch.setattr(other.instances, "snapshot", forbidden)
            patch.setattr(other.owner_evidence, "_load_unlocked", forbidden)
            patch.setattr(type(other), "_recover_inactive_session_families", forbidden)
            cycle(other, 10)
        assert other.instances.snapshot().journal_revision == 17
        assert len(other.instances.session_page(after="", limit=2)) == 2
        assert other.maintain_sessions(limit=2)
        assert len(other.instances.session_page(after="", limit=10)) == 4
    finally:
        other.release_owned_process_startup_lease()
        for lease in live:
            lease.close()


def test_checkpoint_failure_and_old_writer(managed, monkeypatch):
    cycle(managed, 1)

    def disk_full(*args, **kwargs):
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "checkpoint", disk_full)
        cycle(managed, 2)
    cycle(managed, 3)
    assert managed.instances.snapshot().journal_revision == 7
    with monkeypatch.context() as patch:
        patch.setattr(_lookup.sqlite3, "connect", disk_full)
        cycle(managed, 4)
    cycle(managed, 5)
    assert managed.instances.snapshot().journal_revision == 11
    lease = acquire(managed, 6)
    with pytest.raises(CodingOwnerGenerationEvidenceError):
        lease.prepare_owner_generations(receipts(4))
    lease.close()


def test_same_size_source_change_is_not_hidden(managed):
    cycle(managed, 1)
    path = managed.layout.owner_generation_evidence
    raw = path.read_text()
    first = json.loads(raw.splitlines()[0])
    path.write_text(raw.replace(first["eventId"], "a" * 64, 1))
    with pytest.raises(CodingOwnerGenerationEvidenceError):
        managed.owner_evidence.family(first["familyId"])


def test_index_loss_and_partial_legacy_append(managed, tmp_path):
    cycle(managed, 1)
    for stamp in (tmp_path / "home" / "cache").rglob("*.stamp"):
        stamp.unlink()
    cycle(managed, 2)
    path = managed.layout.owner_generation_evidence
    with path.open("ab") as stream:
        stream.write(b'{"eventId":')
    cycle(managed, 3)
    assert len(path.read_bytes().splitlines()) == 9
    assert len(managed.instances.events()) == 7


def test_session_publication_rejects_late_result(managed):
    lease = acquire(managed, 1)
    lease.prepare_owner_generations(receipts(1))
    lease.retire_owner_generations(receipts(1))
    lease.close()
    with pytest.raises(RuntimeError, match="no longer open"):
        managed.publish_session_owner_generations(lease.family, receipts(1))


def test_independent_pages_visit_each_open_root_once(managed):
    live = [acquire(managed, i) for i in range(7)]
    try:
        cursor = ""
        seen = []
        while True:
            batch = managed.instances.session_page(after=cursor, limit=3)
            seen.extend(item.family_id for item in batch)
            if len(batch) < 3:
                break
            cursor = batch[-1].family_id
        assert seen == sorted(lease.family.family_id for lease in live)
    finally:
        for lease in live:
            lease.close()


def test_orphan_sweep_keeps_parent_until_child_closes(managed, monkeypatch):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceLeaseFamilyReleaseV1,
    )

    lease = acquire(managed, 1)
    lease.prepare_owner_generations(receipts(1))
    runtime = managed.instances
    with monkeypatch.context() as patch:

        def forbidden(*args, **kwargs):
            pytest.fail("child acquisition replayed unrelated history")

        patch.setattr(runtime, "_load_epoch_records_unlocked", forbidden)
        child = runtime.derive_agent_membership(
            lease.family.family_id,
            operation_id="derive",
            idempotency_key="derived",
            holder_reference="agent",
        )
    lease._session_owner_lease.__exit__(None, None, None)
    managed.release_owned_process_startup_lease()
    other = build_coding_plugin_lifecycle(managed.layout, startup_id="recovery")
    try:
        other.maintain_sessions()
        assert not other.owner_evidence.family(lease.family.family_id).retired
        other.instances.release_family(
            PluginInstanceLeaseFamilyReleaseV1(
                family_id=child.family_id,
                operation_id="release",
                idempotency_key="released",
                release_reference="agent:closed",
            )
        )
        other.maintain_sessions()
        assert other.owner_evidence.family(lease.family.family_id).retired
        assert other.instances.session_page(after="", limit=1) == ()
    finally:
        other.release_owned_process_startup_lease()


def test_index_row_loss_cannot_allow_receipt_reuse(managed):
    cycle(managed, 1)
    with _lookup.journal_index(managed.layout.owner_generation_evidence) as index:
        assert index is not None and index.current
        assert (
            index.db.execute("DELETE FROM entries WHERE kind='receipt'").rowcount == 1
        )
        index.db.commit()
    lease = acquire(managed, 2)
    try:
        with pytest.raises(CodingOwnerGenerationEvidenceError):
            lease.prepare_owner_generations(receipts(1))
    finally:
        lease.close()


def test_legacy_import_survives_interruption_and_new_writer(managed, monkeypatch):
    def unavailable(*args, **kwargs):
        raise OSError("cache storage unavailable")

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.sqlite3, "connect", unavailable)
        cycle(managed, 1)
    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "checkpoint", unavailable)
        with pytest.raises(OSError, match="checkpoint unavailable"):
            managed.instances.prepare_session_index()
        with pytest.raises(OSError, match="checkpoint unavailable"):
            managed.owner_evidence.prepare_session_index()
    with monkeypatch.context() as patch:
        patch.setattr(_lookup.sqlite3, "connect", unavailable)
        cycle(managed, 2)
    assert managed.instances.prepare_session_index() == 5
    assert managed.owner_evidence.prepare_session_index() == 6
    assert managed.instances.snapshot().journal_revision == 5
    lease = acquire(managed, 3)
    try:
        with pytest.raises(CodingOwnerGenerationEvidenceError):
            lease.prepare_owner_generations(receipts(2))
    finally:
        lease.close()


def test_durable_revocation_blocks_cached_retry_child_and_publication(managed):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )
    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeError,
    )

    lease = acquire(managed, 1)
    lease.prepare_owner_generations(receipts(1))
    family = lease.family
    key = managed.installation_key("coding.base")
    revoke = PluginInstanceRevocationV1.create(
        installation_key=key,
        instance_revision_ref=lease.instance_revision_ref,
        operation_id="revoke",
        idempotency_key="revoke-request",
        authority_reference="security:admin",
        reason_code="source_revoked",
    )
    # Simulate the durable acceptance cut before REVOKING is applied.
    managed.security._accept((revoke,))
    assert managed.instances.session_instance_active(lease.instance_revision_ref)
    with pytest.raises(PluginInstanceRuntimeError, match="security acceptance"):
        managed.instances.acquire_current_family(
            (key,),
            lease_kind=family.lease_kind,
            operation_id=family.operation_id,
            idempotency_key=family.idempotency_key,
            holder_reference=family.holder_reference,
        )
    with pytest.raises(PluginInstanceRuntimeError, match="security acceptance"):
        managed.instances.derive_agent_membership(
            family.family_id,
            operation_id="agent",
            idempotency_key="agent-request",
            holder_reference="agent",
        )
    with pytest.raises(PluginInstanceRuntimeError, match="security acceptance"):
        lease.publish_owner_generations(receipts(1))
    lease.retire_owner_generations(receipts(1))
    lease.close()


def test_million_unrelated_index_rows_do_not_increase_query_work(tmp_path, monkeypatch):
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    with _lookup.journal_index(tmp_path / "journal") as index:
        assert index is not None
        index.put("family", "target", "owner")
        index.put("open", "root", "")
        index.put("family", "root", "session", 7)

        def probe():
            steps = 0

            def tick():
                nonlocal steps
                steps += 1
                return 0

            index.db.set_progress_handler(tick, 1)
            try:
                assert index.get("family", "target") == ["owner"]
                assert not index.contains("receipt", "new")
                assert index.db.execute(
                    "SELECT (SELECT payload FROM entries WHERE kind='family' AND key=roots.key) "
                    "FROM entries AS roots WHERE kind='open' AND key>? ORDER BY key LIMIT ?",
                    ("", 1),
                ).fetchall() == [("session",)]
            finally:
                index.db.set_progress_handler(None, 0)
            return steps

        initial = probe()
        index.db.execute(
            "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<1000000) "
            "INSERT INTO entries SELECT 'receipt',printf('%07d',i),0,'retired' FROM n"
        )
        assert probe() <= initial + 12


def test_live_and_killed_writer_with_independent_maintenance(tmp_path, monkeypatch):
    import os
    import subprocess
    import sys

    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )

    workspace = tmp_path / "workspace"
    workspace.mkdir()
    home = tmp_path / "home"
    home.mkdir(mode=0o700)
    monkeypatch.setenv("LOUSHANG_HOME", str(home))
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    layout.package_root.mkdir(mode=0o700, parents=True, exist_ok=True)
    layout.package_lockfile.write_text(
        '{"version":4,"packages":[],"pluginBindings":[],"pluginBindingHeads":[]}'
    )
    local = build_coding_plugin_lifecycle(layout)
    local.bootstrap_first_party_default(
        local.installation_key("coding.base"),
        package_revision_ref(
            plugin_id="coding.base",
            plugin_version="1.0.0",
            package_content_digest="a" * 64,
            dependency_lock_digest="b" * 64,
            package_source_identity="embedded:coding.base",
        ),
    )
    root = Path(__file__).resolve().parents[2]
    env = dict(os.environ, PYTHONPATH=str(root / "src"))
    child = subprocess.Popen(
        [
            sys.executable,
            "-c",
            """
import sys
from loushang.harness.package_product._coding_package_layout import resolve_coding_plugin_lifecycle_state_layout
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import build_coding_plugin_lifecycle
from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt
lifecycle = build_coding_plugin_lifecycle(resolve_coding_plugin_lifecycle_state_layout(sys.argv[1]))
lease = lifecycle.acquire_session(
    lifecycle.installation_key("coding.base"), session_id="session-20",
    lease_attempt_id="child", owner_contributions=(("commands.session", ("coding.standard",)),),
)
lease.prepare_owner_generations((OwnerGenerationRetirementReceipt(
    owner_reference="commands.session", owner_generation_reference="generation:20",
    retirement_handle="retirement:20", contribution_ids=("coding.standard",),
),))
print(lease.family.family_id, flush=True)
sys.stdin.readline()
""",
            str(workspace),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        env=env,
        text=True,
    )

    def maintenance(*flags):
        return json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    str(root / "scripts/dev/maintain_session_lifecycle.py"),
                    "--workspace",
                    str(workspace),
                    *flags,
                ],
                env=env,
                text=True,
                timeout=90,
            )
        )

    try:
        family_id = child.stdout.readline().strip()
        assert family_id
        cycle(local, 21)
        indexed = maintenance("--index")
        assert indexed["owner_revision"] == 4
        assert indexed["security_revision"] == 0
        report = maintenance("--verify-migration")
        assert report["pending_owners"] == report["open_sessions"] == 1
        assert report["receipts"] == 2 and not report["cutover"]
        assert maintenance("--continue-sweep", "--limit", "1")["next"] == family_id
        assert maintenance("--status")["next"] == family_id
        assert not local.owner_evidence.family(family_id).retired
        child.kill()
        child.wait(timeout=10)
        cycle(local, 22)
        assert not local.owner_evidence.family(family_id).retired
        # Death behind a durable cursor waits until the next pass.
        assert maintenance("--continue-sweep")["next"] is None
        assert not local.owner_evidence.family(family_id).retired
        assert maintenance("--continue-sweep")["released"] == 1
        assert maintenance("--status")["blocked_by_reason"] == {}
        assert local.owner_evidence.family(family_id).retired
        assert not local.instances.session_page(after="", limit=1)
        assert maintenance("--reconcile")["reconciled"]
        assert maintenance("--index-page")["complete"]
        _toggle(local, local.installation_key("coding.base"), "disable")
        assert maintenance("--index")["intent_revision"] == 1
        [intent] = maintenance("--retirements")["intents"]
        flags = ("--retirement-page", intent["retirement_id"], "--limit", "2")
        portion = maintenance("--verify-retirements", "--limit", "2")
        assert portion["processed"] == 2 and not portion["reconciled"]
        assert maintenance("--status")["retirement_proofs"]["observed_pending"] == {
            "partial": 1
        }
        final = maintenance(*flags)
        assert final["complete"] and final["processed"] == 1 and final["verified"] == 3
        assert not final["reconciled"]
        assert maintenance("--verify-retirements")["processed"] == 0
        assert maintenance("--status")["retirement_proofs"]["observed_pending"] == {}
        assert local.retirement_sets.snapshot().sets[0].plan is None
        pause = maintenance("--reconcile-page", "--budget-bytes", "1")
        assert pause["stopped"] == "bytes" and pause["required_bytes"] > 1
        backlog = maintenance("--status")["retirement_pass"]
        assert backlog["waiting"] == 1 and backlog["waiting_by_reason"] == {"bytes": 1}
        assert backlog["max_required_bytes"] == pause["required_bytes"]
        assert backlog["oldest_wait_seconds"] >= 0
        page = maintenance("--reconcile-page")
        assert page["completed_passes"] == 1 and page["examined"] == 1
        assert page["waiting"] == 0 and not page["reconciled"]
        cleared = maintenance("--status")["retirement_pass"]
        assert cleared["completed_passes"] == 1 and cleared["waiting_by_reason"] == {}
        assert cleared["oldest_wait_seconds"] is cleared["max_required_bytes"] is None
        assert local.retirement_sets.snapshot().sets[0].state == "succeeded"
        assert maintenance("--reconcile-page")["completed_passes"] == 2
        from zipfile import ZipFile

        archive = tmp_path / "evidence.zip"
        assert maintenance("--archive", str(archive))["journals"] >= 2
        with ZipFile(archive) as saved:
            for source in (layout.instance_runtime, layout.owner_generation_evidence):
                assert saved.read(source.name) == source.read_bytes()
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()
        child.stdin.close()
        child.stdout.close()
        local.release_owned_process_startup_lease()


def test_resume_recovers_only_target_generation(managed, monkeypatch):
    import loushang.harness.package_product.migration.runtime as _legacy_runtime

    old = [acquire(managed, i) for i in range(2)]
    for i, lease in enumerate(old):
        lease.prepare_owner_generations(receipts(i))
        lease._session_owner_lease.__exit__(None, None, None)
    managed.release_owned_process_startup_lease()
    other = build_coding_plugin_lifecycle(managed.layout, startup_id="resumer")
    probes = []
    original = _legacy_runtime._startup_lease_is_inactive

    def inspect(path, **kwargs):
        probes.append(path)
        return original(path, **kwargs)

    def forbidden(*args, **kwargs):
        pytest.fail("resume scanned unrelated families")

    try:
        with monkeypatch.context() as patch:
            patch.setattr(_legacy_runtime, "_startup_lease_is_inactive", inspect)
            patch.setattr(other.instances, "session_page", forbidden)
            patch.setattr(other.instances, "_load_epoch_records_unlocked", forbidden)
            patch.setattr(other.instances, "_stage_page", forbidden)
            patch.setattr(other.owner_evidence, "_stage_page", forbidden)
            patch.setattr(other.owner_evidence, "_load_unlocked", forbidden)
            cycle(other, 5)
            assert not probes
            current = other.acquire_session(
                other.installation_key("coding.base"),
                session_id="session-0",
                lease_attempt_id="new-attempt",
                owner_contributions=(("commands.session", ("coding.standard",)),),
            )
            assert len(probes) == 1
            assert other.owner_evidence.family(old[0].family.family_id).retired
            assert not other.owner_evidence.family(old[1].family.family_id).retired
            current.close()
        assert other.sweep_sessions().released == 1
    finally:
        other.release_owned_process_startup_lease()


def test_sweep_yields_and_reports_missing_lease_without_losing_progress(
    managed, monkeypatch
):
    from loushang.harness.session.plugin_lifecycle import _membership

    owners = [
        build_coding_plugin_lifecycle(managed.layout, startup_id=f"old-{i}")
        for i in range(3)
    ]
    roots = [(acquire(owner, i), owner) for i, owner in enumerate(owners)]
    roots.sort(key=lambda row: row[0].family.family_id)
    for lease, owner in roots:
        lease._session_owner_lease.__exit__(None, None, None)
        owner.release_owned_process_startup_lease()
    bad = roots[0][1]
    path = bad._membership_policy.startup_path(bad.layout, bad.startup_id)
    path.unlink()
    with monkeypatch.context() as patch:
        ticks = iter((0.0, 2.0))
        patch.setattr(_membership, "monotonic", lambda: next(ticks))
        first = managed.sweep_sessions(budget_ms=10)
    assert first.examined == 1 and not first.released
    assert first.next_cursor == roots[0][0].family.family_id
    assert first.blocked == (
        (first.next_cursor, "coding_plugin_startup_evidence_invalid"),
    )
    second = managed.sweep_sessions(after=first.next_cursor, budget_bytes=1)
    assert second.examined == second.released == 1 and second.payload_bytes > 1
    assert second.next_cursor == roots[1][0].family.family_id
    third = managed.sweep_sessions(after=second.next_cursor)
    assert third.next_cursor is None and third.released == 1
    assert managed.instances.session_page(after="", limit=10) == (roots[0][0].family,)


def test_owner_import_reopens_at_exact_prefix_and_revalidates_on_append(
    managed, monkeypatch
):
    def legacy(*args, **kwargs):
        raise OSError("no cache")

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.sqlite3, "connect", legacy)
        cycle(managed, 1)
        cycle(managed, 2)
    owner = managed.owner_evidence
    assert owner.prepare_index_page(budget_bytes=1) == (False, 1)
    with _lookup.journal_index(owner.path) as index:
        assert not index.current and index.offset > 0
        assert index.offset == len(owner.path.read_bytes().splitlines(keepends=True)[0])
    assert owner.prepare_index_page(budget_bytes=1) == (False, 2)
    with monkeypatch.context() as patch:
        patch.setattr(_lookup.sqlite3, "connect", legacy)
        cycle(managed, 3)
    # Re-hash the two staged lines, then continue decoding at revision 3.
    assert owner.prepare_index_page(budget_bytes=1) == (False, 0)
    assert owner.prepare_index_page(budget_bytes=1) == (False, 2)
    assert owner.prepare_index_page(budget_bytes=1) == (False, 3)

    def forbidden():
        pytest.fail("paged import discarded its cursor or reloaded the entire journal")

    monkeypatch.setattr(owner, "_load_unlocked", forbidden)
    assert owner.prepare_session_index() == 9
    lease = acquire(managed, 4)
    try:
        families = owner.retired_families_for_instance(lease.instance_revision_ref)
        assert len(families) == 3
        with pytest.raises(CodingOwnerGenerationEvidenceError):
            lease.prepare_owner_generations(receipts(3))
    finally:
        lease.close()


def test_corrupt_suffix_cannot_publish_a_staged_prefix(managed, monkeypatch):
    def legacy(*args, **kwargs):
        raise OSError("no cache")

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.sqlite3, "connect", legacy)
        cycle(managed, 1)
    owner = managed.owner_evidence
    with owner.path.open("ab") as stream:
        stream.write(b"{}\n")
    assert owner.prepare_index_page(budget_bytes=1) == (False, 1)
    with pytest.raises(CodingOwnerGenerationEvidenceError):
        owner.prepare_session_index()
    with _lookup.journal_index(owner.path) as index:
        assert not index.current
    with pytest.raises(CodingOwnerGenerationEvidenceError):
        owner.family("absent")


def test_instance_pages_retain_open_parents_and_check_closed_identities(
    managed, monkeypatch
):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceLeaseFamilyReleaseV1,
    )

    def legacy(*args, **kwargs):
        raise OSError("no cache")

    runtime = managed.instances
    with monkeypatch.context() as patch:
        patch.setattr(_lookup.sqlite3, "connect", legacy)
        cycle(managed, 1)
        live = acquire(managed, 2)
        child = runtime.derive_agent_membership(
            live.family.family_id,
            operation_id="derive",
            idempotency_key="derived",
            holder_reference="agent",
        )
    for i in range(1, 6):
        assert runtime.prepare_index_page(budget_bytes=1) == (i == 5, i)
    with pytest.raises(RuntimeError, match="open child"):
        live.close()
    runtime.release_family(
        PluginInstanceLeaseFamilyReleaseV1(
            family_id=child.family_id,
            operation_id="release",
            idempotency_key="released",
            release_reference="agent:closed",
        )
    )
    live.close()
    assert runtime.prepare_session_index() == 7
    assert runtime.session_page(after="", limit=1) == ()
    with pytest.raises(RuntimeError, match="already released"):
        acquire(managed, 1)


def test_instance_prefix_is_revalidated_after_legacy_append(managed, monkeypatch):
    def legacy(*args, **kwargs):
        raise OSError("no cache")

    runtime = managed.instances
    with monkeypatch.context() as patch:
        patch.setattr(_lookup.sqlite3, "connect", legacy)
        cycle(managed, 1)
    assert runtime.prepare_index_page(budget_bytes=1) == (False, 1)
    with monkeypatch.context() as patch:
        patch.setattr(_lookup.sqlite3, "connect", legacy)
        cycle(managed, 2)
    assert runtime.prepare_index_page(budget_bytes=1) == (False, 1)
    assert runtime.prepare_index_page(budget_bytes=1) == (False, 2)
    cycle(managed, 3)
    assert runtime.prepare_session_index() == 7
    assert runtime.snapshot().journal_revision == 7


def test_indexed_source_ranges_cover_unicode_blank_lines_and_repair(managed):
    owner = managed.owner_evidence
    lease = acquire(managed, 71)
    receipt = receipts("中文\u2028姓名")
    lease.prepare_owner_generations(receipt)
    lease.publish_owner_generations(receipt)
    lease.retire_owner_generations(receipt)
    lease.close()
    family_id = lease.family.family_id
    expected = owner.family(family_id)
    assert expected.retired
    # Read real appended rows and an imported prefix with byte/character
    # offsets that disagree. CRLF must retain physical byte positions.
    for separator in (b"\n", b"\n \t\n", b"\r\n"):
        data = owner.path.read_bytes()
        lines = [line for line in data.split(b"\n") if line.strip()]
        owner.path.write_bytes(separator.join(lines) + separator)
        while not owner.prepare_index_page(budget_bytes=1)[0]:
            pass
        assert owner.family(family_id) == expected
        with _lookup.journal_index(owner.path) as index:
            assert index.current
            sizes = index.db.execute(
                "SELECT length(payload) FROM entries WHERE kind='family'"
            ).fetchall()
            assert sizes == [(48,)] * 3
            with owner.path.open("r+b") as stream:
                stream.write(b"!")
            with pytest.raises(ValueError, match="changed during indexed read"):
                index.get("family", family_id)
            owner.path.write_bytes(separator.join(lines) + separator)


def _toggle(managed, key, action):
    from loushang.harness.plugin_management import (
        PluginDesiredStateMutationV1,
        PluginManagementCommandV1,
    )

    revision = managed.desired.snapshot().inventory_revision
    tag = f"toggle-{revision}"
    event = managed.management.submit(
        PluginManagementCommandV1(
            action=action,
            mutation=PluginDesiredStateMutationV1(
                operation_id=tag,
                idempotency_key=tag,
                expected_inventory_revision=revision,
                installation_key=key,
                desired_state={
                    "enable": "installed_enabled",
                    "disable": "installed_disabled",
                    "remove": "absent",
                }[action],
                package_revision=None,
                actor_id="fixture",
                policy_revision="probe",
                approval_reference="fixture",
            ),
        )
    )
    assert event.result.disposition == "succeeded"


def test_switch_and_drain_use_only_target_holders(managed, monkeypatch):
    cycle(managed, 1)
    first = acquire(managed, 2)
    key = managed.installation_key("coding.base")
    runtime = managed.instances
    old = first.instance_revision_ref

    def forbidden(*args, **kwargs):
        pytest.fail("management switch walked unrelated Session or intent history")

    with monkeypatch.context() as patch:
        patch.setattr(runtime, "_stage_page", forbidden)
        patch.setattr(runtime, "_load_epoch_records_unlocked", forbidden)
        patch.setattr(runtime, "snapshot", forbidden)
        patch.setattr(type(managed), "management_retirement_intents", forbidden)
        _toggle(managed, key, "disable")
        _toggle(managed, key, "enable")
        intent = runtime.pending_predecessor(key)
        assert intent.instance_revision_ref == old
        other = managed.installation_key("coding.lsp.default")
        assert runtime.pending_predecessor(other) is None
        second = acquire(managed, 3)
        assert second.instance_revision_ref != old
        assert runtime.pending_predecessor(key) is None
        draining = runtime.begin_drain(intent)
        assert set(draining.open_family_ids) == {
            first.family.family_id,
            draining.activation.direct_host_family.family_id,
        }
        first.close()
        assert runtime.begin_drain(intent).open_lease_count == 1
        second.close()
        with pytest.raises(RuntimeError, match="already released"):
            acquire(managed, 3)
    observed = runtime.snapshot()
    assert observed.instance(old).state == "DRAINING"
    assert observed.journal_revision == len(runtime.events())
    managed.reconcile_retirements()
    assert runtime.snapshot().instance(old).state == "RETIRED"
    assert runtime.snapshot().instance(second.instance_revision_ref).state == "ACTIVE"


def test_revalidation_retains_released_family_source_requirements(managed, monkeypatch):
    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeError,
    )

    cycle(managed, 1)
    runtime = managed.instances
    original = managed.desired.path.read_bytes()
    managed.bootstrap_first_party_default(
        managed.installation_key("coding.lsp.default"),
        package_revision_ref(
            plugin_id="coding.lsp.default",
            plugin_version="1.0.0",
            package_content_digest="c" * 64,
            dependency_lock_digest="d" * 64,
            package_source_identity="embedded:coding.lsp.default",
        ),
    )

    def forbidden(*args, **kwargs):
        pytest.fail("revalidated by replaying session history")

    monkeypatch.setattr(runtime, "_stage_page", forbidden)
    monkeypatch.setattr(runtime, "_load_epoch_records_unlocked", forbidden)
    cycle(managed, 2)
    valid = managed.desired.path.read_bytes()
    managed.desired.path.write_bytes(original)
    with pytest.raises(PluginInstanceRuntimeError, match="source revision"):
        runtime.prepare_session_index()
    managed.desired.path.write_bytes(valid)
    assert runtime.prepare_session_index() == 5


def test_close_uses_verified_pending_set_and_retains_retirement_proof(
    managed, monkeypatch
):
    lease = acquire(managed, 7)
    family_id = lease.family.family_id
    owner = managed.owner_evidence
    lease.prepare_owner_generations(receipts(7))
    with pytest.raises(RuntimeError, match="cleanup remains pending"):
        lease.close()
    lease.publish_owner_generations(receipts(7))
    with _lookup.journal_index(owner.path) as index:
        assert index.current and index.contains("pending-owner", family_id)
        index.remove("pending-owner", family_id, 0)
        index.db.commit()
    with pytest.raises(RuntimeError, match="cleanup remains pending"):
        lease.close()
    with monkeypatch.context() as patch:

        def unavailable(*args, **kwargs):
            raise OSError("cache unavailable")

        patch.setattr(_lookup.sqlite3, "connect", unavailable)
        with pytest.raises(RuntimeError, match="cleanup remains pending"):
            lease.close()
    lease.retire_owner_generations(receipts(7))
    with monkeypatch.context() as patch:

        def forbidden(*args, **kwargs):
            pytest.fail("close reread retired evidence")

        patch.setattr(owner, "_indexed_records", forbidden)
        patch.setattr(owner, "_load_unlocked", forbidden)
        lease.close()
    assert owner.family(family_id).retired
    assert owner.retired_receipts_for_instance(lease.instance_revision_ref) == receipts(
        7
    )


def test_retirement_pages_verify_exact_targets_and_resume(managed, monkeypatch):
    from loushang.harness.session.plugin_lifecycle import _owner_evidence

    owner = managed.owner_evidence
    lease = acquire(managed, 1)
    ref = lease.instance_revision_ref
    group = receipts(1) + receipts(2) + receipts(3)
    lease.prepare_owner_generations(group)
    lease.publish_owner_generations(group)
    blocked = owner.stage_retirement_page(ref)
    assert not blocked.complete and blocked.blocked_family == lease.family.family_id
    lease.retire_owner_generations(group)
    lease.close()
    cycle(managed, 4)
    expected = owner.retired_families_for_instance(ref)
    first = owner.stage_retirement_page(ref, limit=1)
    assert first.receipt_offset == first.verified == 1 and not first.complete
    second = owner.stage_retirement_page(ref, budget_bytes=1)
    assert second.verified == 2 and second.payload_bytes > 1
    with monkeypatch.context() as patch:
        ticks = iter([0.0, 1.0, 1.0])
        patch.setattr(_owner_evidence, "monotonic", lambda: next(ticks))
        third = owner.stage_retirement_page(ref, budget_ms=1)
    assert third.processed == 1 and third.receipt_offset == 0 and not third.complete
    assert owner.retired_families_for_instance(ref) == expected
    restarted = build_coding_plugin_lifecycle(managed.layout)
    try:
        original = _lookup.JournalIndex.get

        def checked_get(index, kind, key):
            if kind == "family" and key == lease.family.family_id:
                pytest.fail("reread a confirmed owner family")
            return original(index, kind, key)

        with monkeypatch.context() as patch:
            patch.setattr(_lookup.JournalIndex, "get", checked_get)
            finished = restarted.owner_evidence.stage_retirement_page(ref)
            assert (
                finished.processed == 1 and finished.complete and finished.verified == 4
            )
            assert (
                restarted.owner_evidence.retired_families_for_instance(ref) == expected
            )
            retry = restarted.owner_evidence.stage_retirement_page(ref)
            assert retry.processed == 0 and retry.digest == finished.digest
        # A late publication cannot be hidden by an earlier complete cursor.
        late = acquire(managed, 5)
        late.prepare_owner_generations(receipts(5))
        with pytest.raises(CodingOwnerGenerationEvidenceError, match="remain live"):
            owner.retired_families_for_instance(ref)
        assert owner.stage_retirement_page(ref).blocked_family == late.family.family_id
        late.retire_owner_generations(receipts(5))
        late.close()
        page = owner.stage_retirement_page(ref)
        assert page.processed == 1 and page.verified == 5 and page.complete
        assert page.digest != retry.digest
        _toggle(managed, lease.installation_key, "disable")
        managed.reconcile_retirements()
        [intent] = managed.management_retirement_intents()
        result = managed.retirement_sets.snapshot().retirement_set(intent.retirement_id)
        assert result.state == "succeeded"
        assert {target.retirement_handle for target in result.plan.targets} == {
            f"retirement:{i}" for i in range(1, 6)
        }
        assert len(result.latest_outcomes) == 5
    finally:
        restarted.release_owned_process_startup_lease()


def test_retirement_page_does_not_accept_invalidated_or_missing_checkpoint(
    managed, monkeypatch
):
    cycle(managed, 1)
    cycle(managed, 2)
    owner = managed.owner_evidence
    ref = (
        managed.desired.snapshot()
        .installation(managed.installation_key("coding.base"))
        .selection.instance_revision_ref
    )
    assert owner.stage_retirement_page(ref, limit=1).verified == 1
    with _lookup.journal_index(owner.path) as index:
        index.db.execute("DELETE FROM entries WHERE kind='proof-retired'")
        index.db.commit()

    def forbidden(*args, **kwargs):
        pytest.fail("bounded proof page performed an unbounded import")

    with monkeypatch.context() as patch:
        patch.setattr(owner, "_stage_page", forbidden)
        with pytest.raises(OSError, match="checkpoint unavailable"):
            owner.stage_retirement_page(ref)
    assert owner.prepare_session_index() == 6
    assert owner.stage_retirement_page(ref, limit=1).verified == 1
    with monkeypatch.context() as patch:

        def unavailable(*args, **kwargs):
            raise OSError("disk full")

        patch.setattr(_lookup.JournalIndex, "checkpoint", unavailable)
        with pytest.raises(OSError, match="disk full"):
            owner.stage_retirement_page(ref)
    page = owner.stage_retirement_page(ref)
    assert page.complete and page.processed == 1 and page.verified == 2
    with monkeypatch.context() as patch:
        patch.setattr(_lookup.sqlite3, "connect", unavailable)
        cycle(managed, 3)
    with pytest.raises(OSError, match="checkpoint unavailable"):
        owner.stage_retirement_page(ref)
    assert owner.prepare_session_index() == 9
    # A verified byte-identical prefix retains its committed proof. Compare
    # both the digest and exact retired families with an independent rebuild.
    page = owner.stage_retirement_page(ref)
    assert page.complete and page.processed == 1 and page.verified == 3
    caught_up = owner.retired_families_for_instance(ref)
    assert len(caught_up) == 3
    with _lookup.journal_index(owner.path) as index:
        index.seal.unlink()
    assert owner.prepare_session_index() == 9
    rebuilt = owner.stage_retirement_page(ref, budget_ms=5000)
    assert rebuilt.complete and rebuilt.processed == rebuilt.verified == 3
    assert rebuilt.digest == page.digest
    assert owner.retired_families_for_instance(ref) == caught_up


def test_proof_rechecks_prefix_after_unlock_and_never_overwrites_other_progress(
    managed, monkeypatch
):
    from loushang.harness.session.plugin_lifecycle import _owner_evidence

    owner = managed.owner_evidence
    for i in range(3):
        cycle(managed, i)
    key = managed.installation_key("coding.base")
    ref = managed.desired.snapshot().installation(key).selection.instance_revision_ref
    original = _owner_evidence.read_captured_record

    # Force a second verifier to win between capture and compare-and-set.
    def race(path, payload):
        monkeypatch.setattr(_owner_evidence, "read_captured_record", original)
        assert owner.stage_retirement_page(ref, limit=2).verified == 2
        return original(path, payload)

    monkeypatch.setattr(_owner_evidence, "read_captured_record", race)
    with pytest.raises(CodingOwnerGenerationEvidenceError, match="prefix changed"):
        owner.stage_retirement_page(ref, limit=1)
    final = owner.stage_retirement_page(ref)
    assert final.complete and final.processed == 1 and final.verified == 3

    # The result is only a verified prefix. An append made outside the
    # proof lock must prevent an incorrect claim of completeness.
    cycle(managed, 3)

    def append(path, payload):
        monkeypatch.setattr(_owner_evidence, "read_captured_record", original)
        cycle(managed, 4)
        return original(path, payload)

    monkeypatch.setattr(_owner_evidence, "read_captured_record", append)
    portion = owner.stage_retirement_page(ref)
    assert portion.verified == 4 and not portion.complete
    assert owner.stage_retirement_page(ref).verified == 5
    assert len(owner.retired_families_for_instance(ref)) == 5


def test_retirement_intent_cursor_keeps_pages_indexed_and_rejects_stale_source(
    managed, monkeypatch
):
    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )

    key = managed.installation_key("coding.base")
    ledger = PluginRetirementIntentLedger(managed.layout.retirement_intents)
    for _ in range(4):
        _toggle(managed, key, "disable")
        _toggle(managed, key, "enable")
    assert ledger.prepare_intent_index() == 4
    managed.desired.session_selection((key,))
    expected = sorted(ledger.snapshot().intents, key=lambda item: item.retirement_id)

    def forbidden(*args, **kwargs):
        pytest.fail("intent page or point query reloaded handoff history")

    with monkeypatch.context() as patch:
        patch.setattr(ledger, "_load_and_replay_unlocked", forbidden)
        after = ""
        for item in expected:
            assert ledger.intent_page(after=after, limit=1) == (item,)
            assert ledger.indexed_intent(item.retirement_id) == item
            after = item.retirement_id
        assert not ledger.intent_page(after=after)
        _toggle(managed, key, "disable")
        patch.setattr(managed.desired, "_load_and_replay_unlocked", forbidden)
        assert ledger.indexed_intent(after) == expected[-1]
        latest = ledger.intent_page()
        assert len(latest) == 5
        assert all(item in latest for item in expected)
        selection = managed.desired.session_selection((key,))
        assert (
            selection.installation(key).selection.desired_state == "installed_disabled"
        )
        # A source replacement outside the writer protocol must still invalidate.
        replacement = ledger.path.with_suffix(".replacement")
        replacement.write_bytes(ledger.path.read_bytes())
        replacement.replace(ledger.path)
        with pytest.raises(OSError, match="index unavailable"):
            ledger.indexed_intent(after)
    assert ledger.prepare_intent_index() == 5


def test_proof_sweep_is_fair_across_blocked_and_partial_intents(
    managed, tmp_path, monkeypatch
):
    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from _session_proof_sweep import proof_status, sweep_proofs

    key = managed.installation_key("coding.base")
    first = acquire(managed, 1)
    first.prepare_owner_generations(receipts(1))
    _toggle(managed, key, "disable")
    _toggle(managed, key, "enable")
    for i in (2, 3, 4):
        cycle(managed, i)
    _toggle(managed, key, "disable")
    ledger = PluginRetirementIntentLedger(managed.layout.retirement_intents)
    assert ledger.prepare_intent_index() == 2
    state = tmp_path / "state.sqlite"

    def step():
        return sweep_proofs(
            managed, state, limit=1, budget_ms=5000, budget_bytes=1048576
        )

    total = 0
    for n in range(3):
        one = step()
        two = step()
        assert one["visits"] == two["visits"] == 1
        assert one["next"] and two["next"] is None
        assert two["completed_passes"] == n + 1
        total += one["processed"] + two["processed"]
        assert total == n + 1
    observed = proof_status(state)
    assert observed["observed_pending"] == {"owner_pending": 1}
    assert observed["oldest_pending_seconds"] >= 0
    first.retire_owner_generations(receipts(1))
    first.close()
    assert step()["processed"] + step()["processed"] == 1
    assert proof_status(state)["observed_pending"] == {}
    assert all(item.plan is None for item in managed.retirement_sets.snapshot().sets)


def test_busy_proof_scheduler_respects_deadline_and_progress(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    import _session_proof_sweep as scheduler

    clock = [100.0]

    def advance(seconds):
        clock[0] += seconds

    monkeypatch.setattr(scheduler, "monotonic", lambda: clock[0])
    monkeypatch.setattr(scheduler, "sleep", advance)
    path = tmp_path / "source"
    pacer = scheduler.ProofPacer(path)
    assert pacer.allow(101)
    path.write_bytes(b"new")
    assert not pacer.allow(100.25)
    assert clock[0] == 100
    assert pacer.allow(101)
    assert clock[0] == 100.5 and pacer.busy
    path.write_bytes(b"more")
    assert pacer.allow(102)
    assert clock[0] == 101 and pacer.busy
    assert not pacer.allow(101.25)
    advance(0.5)
    assert pacer.allow(102) and not pacer.busy
    assert clock[0] == 101.5

    written = path.stat().st_mtime_ns / 1e9
    monkeypatch.setattr(scheduler, "time", lambda: written + 0.1)
    fresh = scheduler.ProofPacer(path)
    assert fresh.allow(101.51) and fresh.busy
    assert clock[0] == 101.5
    monkeypatch.setattr(scheduler, "time", lambda: written + 1)
    idle = scheduler.ProofPacer(path)
    assert idle.allow(101.51) and not idle.busy


@pytest.mark.parametrize("interrupt", ["before", "partial", "paused"])
def test_offline_gc_never_deletes_recreated_root(tmp_path, monkeypatch, interrupt):
    """Exercise the real wheel upgrade and offline executor on a replaced root."""
    import shutil
    import sys
    from unittest.mock import patch

    if not sys.platform.startswith("linux"):
        pytest.skip("Linux rooted GC")
    monkeypatch.syspath_prepend(str(Path(__file__).parent))
    import test_package_root_gc_runtime as scenario

    from loushang.harness.package_product.product_root_gc_runtime import (
        LocalWheelProductRootGcOwner,
    )
    from loushang.harness.plugin_management.package_lifecycle import (
        PluginPackageLifecycleError,
    )

    class LostExecutor(Exception):
        pass

    class Verified(Exception):
        pass

    execute = LocalWheelProductRootGcOwner.execute

    def intercept(gc, command):
        executor = gc.application.executor
        store = type(executor.root_store)
        delete = store.delete_settlement
        original = tmp_path / "moved"
        calls = []
        expected = {}

        def contents(path):
            return {
                p.relative_to(path): p.read_bytes()
                for p in path.rglob("*")
                if p.is_file()
            }

        def replace(root):
            root.rename(original)
            shutil.copytree(original, root)
            expected.update(contents(root))
            assert expected and root.stat().st_ino != original.stat().st_ino

        def injected(owner, settlement):
            root = gc.product.plugin_store_root / settlement.final_name
            calls.append(root)
            if interrupt == "paused":
                # The old executor resumes after an external path replacement.
                replace(root)
                return delete(owner, settlement)
            if interrupt == "partial":
                victim = root / settlement.file_identities[0].logical_path
                victim.parent.chmod(0o700)
                victim.unlink()
            raise LostExecutor

        def reject_pin():
            with pytest.raises(PluginPackageLifecycleError) as denied:
                executor.lifecycle.acquire_pin(
                    command.candidate.package_revision,
                    pin_kind="forensic_retention",
                    operation_id="b3-pin",
                    idempotency_key="b3-pin-request",
                    holder_reference="forensic:b3",
                )
            assert denied.value.code == "plugin_package_gc_reserved"

        with patch.object(store, "delete_settlement", injected):
            if interrupt == "paused":
                outcome = execute(gc, command)
            else:
                with pytest.raises(LostExecutor):
                    execute(gc, command)
        (root,) = calls
        (reserved,) = executor.gate.snapshot().active
        start = executor.gate.deletion_start(reserved.reservation_id)
        assert start is not None
        reject_pin()
        if interrupt != "paused":
            assert not executor.results.attempts(start)
            replace(root)
            outcome = gc.retry_started(
                reserved.reservation_id,
                operation_id="b3-recover",
                idempotency_key="b3-recover-request",
            )
        assert outcome.disposition == "terminal_failure"
        reject_pin()
        with patch.object(
            store, "delete_settlement", side_effect=AssertionError("blind retry")
        ):
            assert (
                gc.retry_started(
                    reserved.reservation_id,
                    operation_id="b3-repeat",
                    idempotency_key="b3-repeat-request",
                )
                == outcome
            )
        assert contents(root) == expected
        assert executor.results.attempts(start) == (outcome,)
        raise Verified

    monkeypatch.setattr(LocalWheelProductRootGcOwner, "execute", intercept)
    with pytest.raises(Verified):
        scenario.test_product_gc_reclaims_old_revision_after_update_without_touching_selected_root(
            tmp_path, monkeypatch
        )


def test_complete_checkpoint_catches_up_legacy_suffix(managed, monkeypatch):
    def legacy(*args, **kwargs):
        raise OSError("old writer")

    runtime, owner = managed.instances, managed.owner_evidence
    cycle(managed, 1)
    live = acquire(managed, 2)
    live.prepare_owner_generations(receipts(2))
    live.publish_owner_generations(receipts(2))
    sizes = {p: p.stat().st_size for p in (owner.path, managed.layout.instance_runtime)}
    with monkeypatch.context() as patch:
        patch.setattr(_lookup.sqlite3, "connect", legacy)
        live.retire_owner_generations(receipts(2))
        live.close()
        cycle(managed, 3)

    read = _lookup.JournalIndex.source_page
    offsets = {}

    def observe(index, budget, **kwargs):
        offsets.setdefault(index.paths[0], index.offset)
        return read(index, budget, **kwargs)

    monkeypatch.setattr(_lookup.JournalIndex, "source_page", observe)
    for ledger, revision in ((runtime, 4), (owner, 5)):
        for i in range(revision):
            assert ledger.prepare_index_page(budget_bytes=1) == (
                False,
                revision if i + 1 == revision else 0,
            )
            assert ledger.path not in offsets
        assert ledger.prepare_index_page(budget_bytes=1) == (False, revision + 1)
    assert offsets == sizes
    assert runtime.prepare_session_index() == 7
    assert owner.prepare_session_index() == 9
    assert runtime.session_page(after="", limit=1) == ()
    with runtime._session_index() as index:
        assert index.current and len(index.get("control", "")) == 1
    with pytest.raises(RuntimeError, match="already released"):
        acquire(managed, 3)
    lease = acquire(managed, 4)
    try:
        with pytest.raises(CodingOwnerGenerationEvidenceError):
            lease.prepare_owner_generations(receipts(3))
    finally:
        lease.close()


@pytest.mark.parametrize("journal", ["owner", "instance"])
def test_growth_does_not_hide_prefix_corruption(managed, journal):
    cycle(managed, 1)
    ledger = managed.owner_evidence if journal == "owner" else managed.instances
    path = ledger.path
    with path.open("r+b") as stream:
        stream.write(b"!")
        stream.seek(0, 2)
        stream.write(b" \n")
    with pytest.raises(RuntimeError, match="corrupt|invalid|decode"):
        ledger.prepare_session_index()


def test_failed_checkpoint_after_append_replays_only_new_record(managed, monkeypatch):
    cycle(managed, 1)
    runtime = managed.instances
    owner = managed.owner_evidence
    offsets = {p: p.stat().st_size for p in (owner.path, runtime.path)}
    original = _lookup.JournalIndex.checkpoint

    def fail(index, *args, **kwargs):
        if index.paths[0] in offsets:
            raise OSError("disk full")
        return original(index, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "checkpoint", fail)
        lease = acquire(managed, 2)
        lease.prepare_owner_generations(receipts(2))

    for ledger in (runtime, owner):
        assert ledger.prepare_index_page() == (False, 3)
        assert ledger.prepare_index_page(budget_bytes=1) == (True, 4)
    lease.retire_owner_generations(receipts(2))
    lease.close()
    assert runtime.prepare_session_index() == 5
    assert owner.prepare_session_index() == 5


@pytest.mark.parametrize("change", ["replacement", "dependency", "seal_loss"])
def test_growth_with_untrusted_source_restarts_validation(managed, change):
    cycle(managed, 1)
    runtime = managed.instances
    path = runtime.path
    if change == "replacement":
        new = path.with_suffix(".replacement")
        new.write_bytes(path.read_bytes())
        new.replace(path)
    elif change == "dependency":
        managed.desired.path.touch()
    else:
        with runtime._session_index() as index:
            assert index.current
            index.seal.unlink()
    with path.open("ab") as stream:
        stream.write(b" \n")
    assert runtime.prepare_index_page(budget_bytes=1) == (False, 1)
    assert runtime.prepare_session_index() == 3
    assert runtime.session_page(after="", limit=10) == ()


def test_legacy_suffix_preserves_old_drain_and_new_admission(managed, monkeypatch):
    key = managed.installation_key("coding.base")
    old = acquire(managed, 1)
    runtime = managed.instances
    _toggle(managed, key, "disable")
    _toggle(managed, key, "enable")
    current = acquire(managed, 2)
    assert old.instance_revision_ref != current.instance_revision_ref
    with monkeypatch.context() as patch:

        def legacy(*args, **kwargs):
            raise OSError("no index")

        patch.setattr(_lookup.sqlite3, "connect", legacy)
        old.close()
    assert not runtime.prepare_index_page()[0]
    assert runtime.prepare_index_page(budget_bytes=1)[0]
    assert runtime.session_instance_active(current.instance_revision_ref)
    assert not runtime.session_instance_active(old.instance_revision_ref)
    assert runtime.session_page(after="", limit=10) == (current.family,)
    current.close()
    managed.reconcile_retirements()
    assert runtime.snapshot().instance(old.instance_revision_ref).state == "RETIRED"


def test_owner_preparation_winning_release_race_retains_family(managed, monkeypatch):
    """Interleave a preparation immediately before release takes the operation lock."""
    lease = acquire(managed, 23)
    runtime = managed.instances
    release = runtime.release_leaf

    def prepare_first(*args, **kwargs):
        lease.prepare_owner_generations(receipts(23))
        return release(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(runtime, "release_leaf", prepare_first)
        with pytest.raises(RuntimeError, match="cleanup remains pending"):
            lease.close()
    assert runtime.session_page(after="", limit=1) == (lease.family,)
    assert managed.owner_evidence.cleanup_pending(lease.family.family_id)
    lease.retire_owner_generations(receipts(23))
    lease.close()
    assert runtime.session_page(after="", limit=1) == ()
    with pytest.raises(RuntimeError, match="no longer open"):
        managed.prepare_session_owner_generations(lease.family, receipts(23))


def test_instance_identity_namespaces_match_original_replay(managed):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceLeaseFamilyReleaseV1,
    )

    parent = acquire(managed, 10)
    runtime = managed.instances

    def derive(op, retry):
        return runtime.derive_agent_membership(
            parent.family.family_id,
            operation_id=op,
            idempotency_key=retry,
            holder_reference="child-" + op,
        )

    shared = derive("shared", "shared")
    left = derive("left", "right")
    right = derive("right", "left")
    for rebuild in (False, True):
        if rebuild:
            with runtime._session_index() as index:
                index.seal.unlink()
            assert runtime.prepare_session_index() == 5
        with runtime._session_index() as index:
            assert index.db.execute(
                "SELECT count(*) FROM entries WHERE kind='identity' AND key='shared'"
            ).fetchone() == (1,)
        assert derive("shared", "shared") == shared
        assert derive("left", "right") == left
        assert derive("right", "left") == right
        for op, retry in (
            ("shared", "fresh"),
            ("fresh", "shared"),
            ("left", "fresh"),
            ("fresh", "right"),
        ):
            with pytest.raises(RuntimeError, match="partially reused"):
                derive(op, retry)
        for op, retry in (("shared", "left"), ("right", "right")):
            with pytest.raises(RuntimeError, match="diverge"):
                derive(op, retry)
        assert len(runtime.events()) == 5

    for child in (shared, left, right):
        release = PluginInstanceLeaseFamilyReleaseV1(
            family_id=child.family_id,
            operation_id="close-" + child.operation_id,
            idempotency_key="close-" + child.operation_id,
            release_reference="agent:closed",
        )
        assert (
            runtime.release_family(release)
            == runtime.release_family(release)
            == release
        )
    parent.close()


@pytest.fixture
def session_projection(tmp_path, monkeypatch):
    from loushang.harness.package_product import _coding_plugin_enablement as coding
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.plugin_management.enablement_migration import (
        plugin_enablement_legacy_input_fingerprint,
    )
    from loushang.harness.plugin_management.execution import capture as capture

    if not capture._supports_descriptor_relative_private_state_io():
        pytest.skip("POSIX indexed compatibility capture")
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir(mode=0o700)
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout)
    key = lifecycle.installation_key("coding.base")

    def read():
        with capture._session_compatibility_projection(
            layout,
            product_id="coding",
            installation_scope="workspace",
            error_factory=coding._private_state_read_error,
        ) as result:
            return result

    try:
        lifecycle.migrate_legacy_enablement(
            key,
            package_revision_ref(
                plugin_id=key.plugin_id,
                plugin_version="1.0.0",
                package_content_digest="a" * 64,
                dependency_lock_digest="b" * 64,
                package_source_identity="embedded:coding.base",
            ),
            legacy_disabled=False,
            manifest_enabled_default=True,
            legacy_input_fingerprint=plugin_enablement_legacy_input_fingerprint(
                key, legacy_disabled=False, manifest_enabled_default=True
            ),
        )
        lifecycle.enablement_migrations.journal.assert_runtime_compatible(
            supported_migration_epoch=1, session_start=True
        )
        lifecycle.desired.session_selection((key,))
        yield lifecycle, key, read, coding, capture
    finally:
        lifecycle.release_owned_process_startup_lease()


def test_session_projection_reuses_only_matching_captures(
    session_projection, monkeypatch
):
    lifecycle, key, read, coding, capture = session_projection

    def check():
        expected = coding.project_coding_plugin_enablement_compatibility(
            lifecycle.layout
        )

        def forbidden(*args, **kwargs):
            pytest.fail("Warm session decoded a full compatibility journal")

        with monkeypatch.context() as patch:
            patch.setattr(capture, "decode_plugin_desired_state_snapshot", forbidden)
            patch.setattr(
                capture, "decode_plugin_enablement_migration_snapshots", forbidden
            )
            assert read() == expected
        return expected

    enabled, migrated = check()
    assert not enabled.disabled_plugin_ids and migrated == {key.plugin_id}
    _toggle(lifecycle, key, "disable")
    # Stale Desired cache must fall back to the locked, admitted handles.
    assert read() == coding.project_coding_plugin_enablement_compatibility(
        lifecycle.layout
    )
    lifecycle.desired.session_selection((key,))
    disabled, migrated = check()
    assert disabled.disabled_plugin_ids == (key.plugin_id,)
    assert migrated == {key.plugin_id}
    lifecycle.layout.enablement_migration.write_bytes(b"")
    assert read() == coding.project_coding_plugin_enablement_compatibility(
        lifecycle.layout
    )
    assert read()[1] == frozenset()


@pytest.mark.parametrize("field", ["desired_state", "enablement_migration"])
def test_session_projection_checks_private_handles_on_hit(session_projection, field):
    lifecycle, _, read, coding, _ = session_projection
    path = getattr(lifecycle.layout, field)
    path.chmod(0o644)
    with pytest.raises(coding.CodingPluginLifecycleError, match="not private"):
        read()
    path.chmod(0o600)
    moved = path.with_suffix(".moved")
    path.rename(moved)
    path.symlink_to(moved)
    with pytest.raises(OSError):
        read()


def test_session_projection_does_not_follow_replaced_source(
    session_projection, monkeypatch
):
    lifecycle, _, read, coding, capture = session_projection
    layout = lifecycle.layout
    expected = coding.project_coding_plugin_enablement_compatibility(layout)
    original = capture._indexed_compatibility

    def swap(*args):
        layout.desired_state.rename(layout.root / "old-desired")
        layout.desired_state.write_bytes(b"")
        layout.desired_state.chmod(0o600)
        assert original(*args) is None
        return None

    with monkeypatch.context() as patch:
        patch.setattr(capture, "_indexed_compatibility", swap)
        assert read() == expected
    assert read() != expected


@pytest.mark.parametrize("journal", ["owner", "instance"])
def test_damaged_cache_can_resume_bounded_import(managed, monkeypatch, journal):
    cycle(managed, 1)
    ledger = managed.owner_evidence if journal == "owner" else managed.instances
    before = ledger.path.read_bytes()
    with (
        _lookup.journal_index(ledger.path)
        if journal == "owner"
        else ledger._session_index()
    ) as index:
        target = index.target
    target.write_bytes(b"invalid sqlite header" * 32)
    assert ledger.prepare_index_page(budget_bytes=1) == (False, 1)
    assert ledger.prepare_index_page(budget_bytes=1) == (False, 2)
    assert ledger.prepare_session_index() == 3
    assert ledger.path.read_bytes() == before
    monkeypatch.setattr(
        _lookup.JournalIndex,
        "source_page",
        lambda *a, **kw: pytest.fail("unexpected rebuild"),
    )
    cycle(managed, 2)


def test_damaged_cache_with_sidecar_is_left_for_offline_recovery(managed):
    cycle(managed, 1)
    with _lookup.journal_index(managed.owner_evidence.path) as index:
        target = index.target
    damaged = b"broken header" * 32
    target.write_bytes(damaged)
    sidecar = Path(str(target) + "-shm")
    sidecar.write_bytes(b"pending")
    with _lookup.journal_index(managed.owner_evidence.path) as index:
        assert index is None
    assert target.read_bytes() == damaged
    assert sidecar.read_bytes() == b"pending"


_OLD_SETUP = """
import sys
from pathlib import Path
root = Path.cwd()
sys.path.insert(0, str(root / 'old' / 'src'))
from loushang.harness.session.plugin_lifecycle import _coding_lifecycle as coding
from loushang.harness.package_product._coding_package_layout import resolve_ephemeral_coding_plugin_lifecycle_state_layout
from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt
from loushang.harness.plugin_management.instance_records import PluginInstanceRevocationV1
assert Path(coding.__file__).is_relative_to(root / 'old')
layout = resolve_ephemeral_coding_plugin_lifecycle_state_layout(root / 'state', cwd=root / 'workspace')
"""

_OLD_WRITER = (
    _OLD_SETUP
    + """
host = coding.build_coding_plugin_lifecycle(layout)
assert not hasattr(host.instances, 'prepare_index_page')
key = host.installation_key('coding.base')
def acquire(i):
    lease = host.acquire_session(key, session_id=f'session-{i}', lease_attempt_id=f'attempt-{i}',
                                 owner_contributions=(('commands.session', ('coding.standard',)),))
    receipt = (OwnerGenerationRetirementReceipt(owner_reference='commands.session',
        owner_generation_reference=f'generation:{i}', retirement_handle=f'retirement:{i}',
        contribution_ids=('coding.standard',)),)
    lease.prepare_owner_generations(receipt)
    return lease, receipt

if sys.argv[1] == 'audit':
    snapshot = host.instances.snapshot()
    assert snapshot.journal_revision == 11
    assert [f.lease_kind for f in snapshot.open_families] == ['direct_host']
    assert [r.operation_id for r in host.security.accepted_revocations()] == ['old-revoke']
    for i, family_id in enumerate(sys.argv[2:], 1):
        settled = host.owner_evidence.family(family_id)
        assert settled.retired
        assert settled.receipts[0].owner_generation_reference == f'generation:{i}'
    host.release_owned_process_startup_lease()
    sys.exit(0)
if sys.argv[1] == 'restart':
    snapshot = host.instances.snapshot()
    assert snapshot.journal_revision == int(sys.argv[2])
    assert sorted(f.lease_kind for f in snapshot.open_families) == ["direct_host", "session_membership"]
    assert snapshot.family(sys.argv[3]).lease_kind == "session_membership"
    assert host.owner_evidence.family(sys.argv[3]).receipts[0].owner_generation_reference == 'generation:4'
    new, _ = acquire(5)
    host.security._accept((PluginInstanceRevocationV1.create(
        installation_key=key, instance_revision_ref=new.instance_revision_ref,
        operation_id='old-revoke', idempotency_key='old-revoke-request',
        authority_reference='security:admin', reason_code='source_revoked'),))
    # Death after durable acceptance, before the instance projection.
    import os
    print(new.family.family_id, flush=True)
    os._exit(17)
first, proof = acquire(1)
first.publish_owner_generations(proof)
print(first.family.family_id, flush=True)
assert input() == 'advance'
first.retire_owner_generations(proof)
first.close()
second, proof = acquire(2)
second.publish_owner_generations(proof)
print(second.family.family_id, flush=True)
assert input() == 'close'
second.retire_owner_generations(proof)
second.close()
host.release_owned_process_startup_lease()
"""
)


def _extract_old_writer(tmp_path):
    import subprocess
    import tarfile

    base = "48edf6870d5df12d77dd6ed7ef23d61ba3371f4a"
    archive = tmp_path / "base.tar"
    subprocess.run(
        ["git", "archive", "--format=tar", f"--output={archive}", base, "src"],
        check=True,
        cwd=Path(__file__).resolve().parents[2],
    )
    with tarfile.open(archive) as sources:
        sources.extractall(tmp_path / "old", filter="data")


def test_real_legacy_writer_during_import_and_restart(managed, tmp_path, monkeypatch):
    """Run the last pre-index source revision in another interpreter."""
    import subprocess
    import sys

    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeError,
    )

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from _session_migration import verify_migration

    _extract_old_writer(tmp_path)
    command = [sys.executable, "-I", "-B", "-c", _OLD_WRITER]
    runtime, owner = managed.instances, managed.owner_evidence
    with subprocess.Popen(
        [*command, "start"],
        cwd=tmp_path,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as old:
        try:
            first = old.stdout.readline().strip()
            assert first
            for ledger in (runtime, owner):
                assert ledger.prepare_index_page(budget_bytes=1) == (False, 1)
            old.stdin.write("advance\n")
            old.stdin.flush()
            second = old.stdout.readline().strip()
            assert second and second != first
            assert runtime.prepare_session_index() == 4
            assert owner.prepare_session_index() == 5
            assert owner.family(first).retired
            assert not owner.family(second).retired
            assert managed.sweep_sessions().released == 0
            cycle(managed, 3)
            old.stdin.write("close\n")
            old.stdin.flush()
            assert old.wait(timeout=30) == 0
        finally:
            if old.poll() is None:
                old.kill()
    assert runtime.prepare_session_index() == 7
    assert owner.prepare_session_index() == 9
    assert owner.family(second).retired
    current = acquire(managed, 4)
    current.prepare_owner_generations(receipts(4))
    try:
        for ledger in (runtime, owner):
            with (
                runtime._session_index()
                if ledger is runtime
                else _lookup.journal_index(owner.path)
            ) as index:
                index.seal.unlink()
            assert ledger.prepare_index_page(budget_bytes=1) == (False, 1)
        crashed = subprocess.run(
            [*command, "restart", "8", current.family.family_id],
            cwd=tmp_path,
            stdout=subprocess.PIPE,
            text=True,
            timeout=30,
        )
        assert crashed.returncode == 17
        fifth = crashed.stdout.strip()
        assert runtime.prepare_session_index() == 9
        assert owner.prepare_session_index() == 11
        before = verify_migration(managed)
        assert before["pending_owners"] == before["open_sessions"] == 2
        assert before["revoked_instances"] == 1
        assert runtime.session_instance_active(current.instance_revision_ref)
        with pytest.raises(PluginInstanceRuntimeError, match="security acceptance"):
            current.publish_owner_generations(receipts(4))
        with pytest.raises(PluginInstanceRuntimeError, match="security acceptance"):
            acquire(managed, 6)
        assert managed.sweep_sessions().released == 1
        assert runtime.session_page(after="", limit=10) == (current.family,)
    finally:
        current.retire_owner_generations(receipts(4))
        current.close()
    assert [f.lease_kind for f in runtime.snapshot().open_families] == ["direct_host"]
    after = verify_migration(managed)
    assert after["pending_owners"] == after["open_sessions"] == 0
    assert after["revoked_instances"] == 1
    assert before["receipts"] == after["receipts"] == 5
    # The old reader must agree even on the cleanup written after its crash.
    families = [
        record["family"]["familyId"]
        for record in map(json.loads, runtime.path.read_text().splitlines())
        if record["eventKind"] == "family_acquired"
    ]
    assert len(families) == 5
    assert families[:2] == [first, second]
    assert families[3:] == [current.family.family_id, fifth]
    subprocess.run([*command, "audit", *families], cwd=tmp_path, check=True, timeout=30)


def test_migration_rejects_changed_source_and_inconsistent_index(managed, monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from _session_migration import verify_migration

    cycle(managed, 1)
    owner = managed.owner_evidence
    assert verify_migration(managed)["receipts"] == 1
    with monkeypatch.context() as patch:
        original = managed.security.accepted_instance_revision_refs

        def advance():
            cycle(managed, 2)
            return original()

        patch.setattr(managed.security, "accepted_instance_revision_refs", advance)
        with pytest.raises(RuntimeError, match="sources changed"):
            verify_migration(managed)
    assert verify_migration(managed)["receipts"] == 2
    with _lookup.journal_index(owner.path) as index:
        index.db.execute("DELETE FROM entries WHERE kind='receipt'")
        index.checkpoint(index.revision)
    with pytest.raises(RuntimeError, match="Missing receipt"):
        verify_migration(managed)


def test_failed_management_checkpoint_never_certifies_missing_handoff(
    managed, monkeypatch
):
    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )

    key = managed.installation_key("coding.base")
    ledger = PluginRetirementIntentLedger(managed.layout.retirement_intents)
    assert ledger.prepare_intent_index() == 0
    managed.desired.session_selection((key,))
    original = _lookup.JournalIndex.checkpoint
    failures = []

    def full(index, *args, **kwargs):
        if index.paths[0] in (ledger.path.resolve(), managed.desired.path.resolve()):
            failures.append(index.paths[0])
            raise OSError("disk full after authority append")
        original(index, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "checkpoint", full)
        _toggle(managed, key, "disable")
    assert failures == [managed.desired.path.resolve(), ledger.path.resolve()]
    assert managed.desired.session_selection((key,)) == managed.desired.snapshot()
    _toggle(managed, key, "enable")
    _toggle(managed, key, "disable")
    with pytest.raises(OSError, match="index unavailable"):
        ledger.intent_page()
    assert ledger.prepare_intent_index() == 2
    assert ledger.intent_page() == tuple(
        sorted(ledger.snapshot().intents, key=lambda item: item.retirement_id)
    )


def test_staged_projection_preserves_revisions_tombstones_and_replacement(
    tmp_path, monkeypatch
):
    import asyncio
    import os
    import sys

    from loushang.harness.conversation import (
        ConversationKey,
        ConversationLocator,
        FunctionalProjectionCodec,
        IndexedProjection,
        JsonConversationIndex,
    )
    from loushang.harness.journal._rooted_io import RootedFile, RootedFileIO

    if sys.platform != "linux":
        pytest.skip("Requires retained-root transcript IO")
    path = tmp_path / "cache"
    index = JsonConversationIndex(
        path,
        version=1,
        staged_updates=True,
        codec=FunctionalProjectionCodec(
            encoder=lambda value: {"text": value}, decoder=lambda data: data["text"]
        ),
        query_items=lambda _, items: tuple(items),
    )
    key = ConversationLocator("local", ConversationKey("root", "session"))

    def item(i):
        return IndexedProjection(key, i, str(i))

    base = asyncio.run(index.upsert_with_receipt(item(1)))[1]
    delta = path.with_name("cache.updates")
    descriptor = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        io = RootedFileIO(tmp_path, descriptor)

        def publish(i):
            with io.bind(path) as target:
                assert index.stage_rooted(item(i), target)
            assert not io.cleanup_pending

        read = RootedFile.read_bytes

        def bounded(self, **kwargs):
            assert self._name == delta.name and kwargs.get("prefix_bytes") == 256
            return read(self, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(RootedFile, "read_bytes", bounded)
            publish(3)
            publish(2)
        assert asyncio.run(index.get(key)) == item(3)
        assert not asyncio.run(index.invalidate_if_current(base))
        receipt = asyncio.run(index.observe_publication())
        publish(3)
        assert not asyncio.run(index.invalidate_if_current(receipt))
        saved = delta.read_bytes()
        assert asyncio.run(index.delete(key, through_revision=3))
        assert not delta.exists()
        delta.write_bytes(saved)
        delta.chmod(0o600)
        assert asyncio.run(index.get(key)) is None
        publish(3)
        assert asyncio.run(index.get(key)) is None
        publish(4)
        assert asyncio.run(index.get(key)) == item(4)
        with delta.open("ab") as stream:
            stream.write(b"{")
        assert asyncio.run(index.query_snapshot(None)).index_state == "stale"
        assert asyncio.run(index.replace((item(3),))) == ()
        assert not delta.exists()
        other = tmp_path / "unrelated"
        other.write_bytes(b"keep")
        delta.symlink_to(other)
        with pytest.raises(OSError):
            publish(5)
        assert other.read_bytes() == b"keep"
    finally:
        os.close(descriptor)


def test_owned_summaries_coalesce_on_repair_without_masking_newer_sources():
    import asyncio
    import sys
    import tempfile

    from loushang.ai.types import UserMessage
    from loushang.harness.transcript import ProductTranscriptSession
    from loushang.harness.transcript.session_catalog import (
        AgentTranscriptSessionCatalog,
        SessionQuery,
    )
    from tests.harness.transcript.test_owned_session_factory import factory, new

    if sys.platform != "linux":
        pytest.skip("Requires retained-root transcript IO")

    async def exercise(tmp_path):
        root = tmp_path / "data" / "sessions"
        selected = factory(store_state_root=tmp_path / "state")
        first = await new(selected, root, "first")
        second = await new(selected, root, "second")
        try:
            left, right = (
                ProductTranscriptSession(lifecycle_session=owner)
                for owner in (first, second)
            )
            await left.append_message(
                UserMessage(role="user", content="prior", timestamp=1)
            )
            catalog = AgentTranscriptSessionCatalog(root)
            catalog.refresh_index()
            base = catalog.index_path.read_bytes()
            await left.append_message(
                UserMessage(role="user", content="left", timestamp=2)
            )
            await left.publish_index_summary()
            await right.append_message(
                UserMessage(role="user", content="right", timestamp=3)
            )
            await right.publish_index_summary()
            assert catalog.index_path.read_bytes() == base
            assert {item.last_message_preview for item in catalog.load_index()} == {
                "left",
                "right",
            }
            assert (
                catalog.try_query_index_snapshot(SessionQuery(limit=1)).index_state
                == "fresh"
            )
            await left.append_message(
                UserMessage(role="user", content="unpublished", timestamp=4)
            )
            assert (
                catalog.try_query_index_snapshot(SessionQuery(text="right")).index_state
                == "stale"
            )
            await left.publish_index_summary()
            assert catalog.try_query_index_snapshot().index_state == "fresh"
            assert {item.last_message_preview for item in catalog.repair_index()} == {
                "unpublished",
                "right",
            }
            assert not catalog.index_path.with_name(
                ".session-index.json.updates"
            ).exists()
            assert catalog.try_query_index_snapshot().index_state == "fresh"
        finally:
            await second.dispose()
            await first.dispose()
            await selected.close()

    with tempfile.TemporaryDirectory(
        dir=Path.home(), prefix=".ls-owned-probe-"
    ) as directory:
        asyncio.run(exercise(Path(directory)))


def test_compatibility_close_stages_only_current_transcript(tmp_path, monkeypatch):
    import asyncio

    from loushang.ai.types import UserMessage
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.conversation import JsonConversationIndex
    from loushang.harness.transcript.session_catalog import (
        AgentTranscriptSessionCatalog,
    )

    async def exercise():
        manager = await SessionManager.new(
            session_dir=tmp_path, cwd="/project", persist=True
        )
        assert manager._lifecycle_session.transcript_file_io is None
        await manager.append_message(
            UserMessage(role="user", content="prior", timestamp=1)
        )
        catalog = AgentTranscriptSessionCatalog(tmp_path)
        catalog.refresh_index()
        base = catalog.index_path.read_bytes()
        await manager.append_message(
            UserMessage(role="user", content="current", timestamp=2)
        )

        def forbidden(*args, **kwargs):
            pytest.fail(
                "compatibility close scanned unrelated transcripts or the base index"
            )

        with monkeypatch.context() as patch:
            patch.setattr(
                AgentTranscriptSessionCatalog,
                "_validated_unique_authority_snapshot",
                forbidden,
            )
            patch.setattr(JsonConversationIndex, "_decode_state", forbidden)
            patch.setattr(JsonConversationIndex, "_write_state", forbidden)
            await manager.dispose_runtime_profile()
        assert catalog.index_path.read_bytes() == base
        snapshot = catalog.try_query_index_snapshot()
        assert snapshot.index_state == "fresh"
        assert [item.projection.last_message_preview for item in snapshot.items] == [
            "current"
        ]

    asyncio.run(exercise())


def test_compatibility_summary_rejects_replaced_file_and_conflicting_paths(
    tmp_path, monkeypatch
):
    import asyncio

    from loushang.ai.types import UserMessage
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.conversation import JsonConversationIndex
    from loushang.harness.transcript.session_catalog import (
        AgentTranscriptSessionCatalog,
    )

    async def exercise():
        manager = await SessionManager.new(
            session_dir=tmp_path, cwd="/project", persist=True
        )
        try:
            await manager.append_message(
                UserMessage(role="user", content="original", timestamp=1)
            )
            catalog = AgentTranscriptSessionCatalog(tmp_path)
            catalog.refresh_index()
            primary = catalog.index_path.read_bytes()
            source = manager.session_file
            updates = catalog.index_path.with_name(".session-index.json.updates")

            def publish(path):
                return catalog.stage_local_summary(
                    source_path=path,
                    header=manager.header,
                    records=tuple(manager.entries),
                    leaf_id=manager.leaf_id,
                )

            original = JsonConversationIndex.stage_local

            def replace_before_commit(index, item, **kwargs):
                replacement = tmp_path / "replacement"
                replacement.write_bytes(source.read_bytes())
                replacement.replace(source)
                return original(index, item, **kwargs)

            with monkeypatch.context() as patch:
                patch.setattr(
                    JsonConversationIndex, "stage_local", replace_before_commit
                )
                assert not publish(source)
            assert not updates.exists()
            assert publish(source)
            assert catalog.try_query_index_snapshot().index_state == "fresh"
            duplicate = tmp_path / "second.jsonl"
            duplicate.write_bytes(source.read_bytes())
            assert publish(duplicate)
            assert catalog.try_query_index_snapshot().index_state == "stale"
            assert catalog.index_path.read_bytes() == primary
            with pytest.raises(RuntimeError, match="duplicate identities"):
                catalog.repair_index()
        finally:
            await manager.dispose_runtime_profile()

    asyncio.run(exercise())


def _concurrent_session_writer(root, number, channel):
    # Spawn a fresh interpreter so no open locks or warm caches are inherited.
    layout = resolve_ephemeral_coding_plugin_lifecycle_state_layout(
        root / "state", cwd=root / "workspace"
    )
    with channel:
        channel.send("ready")
        assert channel.recv() == "open"
        host = build_coding_plugin_lifecycle(layout)
        try:
            hint = host.instances.session_admission_hint

            def synchronize(*args, **kwargs):
                result = hint(*args, **kwargs)
                assert result == (False, ())
                channel.send("inactive")
                assert channel.recv() == "activate"
                return result

            def reject_scan(*args):
                pytest.fail("concurrent Session activated through control replay")

            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(host.instances, "session_admission_hint", synchronize)
                patch.setattr(host.instances, "_controls", reject_scan)
                lease = acquire(host, number)
            group = receipts("shared")
            try:
                lease.prepare_owner_generations(group)
                won = True
            except CodingOwnerGenerationEvidenceError:
                won = False
                group = receipts(number)
                lease.prepare_owner_generations(group)
            channel.send((lease.family.family_id, won, host.startup_id))
            assert channel.recv() == "publish"
            lease.publish_owner_generations(group)
            channel.send("published")
            assert channel.recv() == "close"
            lease.retire_owner_generations(group)
            lease.close()
        finally:
            host.release_owned_process_startup_lease()


def test_concurrent_startup_switch_death_and_release(managed, tmp_path, monkeypatch):
    import multiprocessing

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))
    context = multiprocessing.get_context("spawn")
    workers = []

    def receive(conn):
        assert conn.poll(60), "Session writer did not reach the synchronization point"
        return conn.recv()

    try:
        for number in range(3):
            parent, child = context.Pipe()
            process = context.Process(
                target=_concurrent_session_writer, args=(tmp_path, number, child)
            )
            process.start()
            child.close()
            workers.append((process, parent))
        for _, conn in workers:
            assert receive(conn) == "ready"
        for _, conn in workers:
            conn.send("open")
        for _, conn in workers:
            assert receive(conn) == "inactive"
        for _, conn in workers:
            conn.send("activate")
        responses = [receive(conn) for _, conn in workers]
        assert sum(won for _, won, _ in responses) == 1
        assert len({startup for _, _, startup in responses}) == 3
        runtime = managed.instances
        roots = runtime.session_page(after="", limit=10)
        assert {root.family_id for root in roots} == {fid for fid, _, _ in responses}
        assert runtime.snapshot().journal_revision == 4
        assert managed.sweep_sessions().released == 0
        old = roots[0].members[0].instance_revision_ref
        assert all(root.members[0].instance_revision_ref == old for root in roots)
        key = managed.installation_key("coding.base")
        _toggle(managed, key, "disable")
        _toggle(managed, key, "enable")
        new = acquire(managed, 4)
        try:
            assert new.instance_revision_ref != old
            assert runtime.snapshot().instance(old).state == "DRAINING"
            for _, conn in workers:
                conn.send("publish")
            for _, conn in workers:
                assert receive(conn) == "published"
            killed = workers[0][0]
            killed.kill()
            killed.join(15)
            assert killed.exitcode not in (0, None)
            assert managed.sweep_sessions().released == 1
            for i, (fid, _, _) in enumerate(responses):
                assert managed.owner_evidence.family(fid).retired == (i == 0)
            for _, conn in workers[1:]:
                conn.send("close")
            for process, _ in workers[1:]:
                process.join(30)
                assert process.exitcode == 0
            assert runtime.session_page(after="", limit=10) == (new.family,)
            assert all(
                managed.owner_evidence.family(fid).retired for fid, _, _ in responses
            )
            managed.reconcile_retirements()
            assert runtime.snapshot().instance(old).state == "RETIRED"
            assert runtime.session_instance_active(new.instance_revision_ref)
        finally:
            new.close()
        assert not runtime.session_page(after="", limit=10)
    finally:
        for process, conn in workers:
            conn.close()
            if process.is_alive():
                process.kill()
            process.join(15)


@pytest.mark.parametrize("busy_at", ["coordination", "management", "instance", "owner"])
def test_sweep_yields_busy_journal_and_retries_same_dead_root(managed, busy_at):
    from concurrent.futures import ThreadPoolExecutor

    from loushang.harness.journal import DURABLE_LOCKED_JOURNAL, journal_file_lock

    owner = build_coding_plugin_lifecycle(managed.layout, startup_id="departed")
    lease = acquire(owner, 40)
    lease.prepare_owner_generations(receipts(40))
    lease._session_owner_lease.__exit__(None, None, None)
    owner.release_owned_process_startup_lease()
    runtime = managed.instances
    paths = {
        "coordination": managed.layout.coordination_lock,
        "management": runtime._operation_path,
        "instance": runtime._path,
        "owner": managed.owner_evidence.path,
    }
    suffix = (
        ".lock" if busy_at == "coordination" else DURABLE_LOCKED_JOURNAL.lock_suffix
    )
    with ThreadPoolExecutor(max_workers=1) as executor:
        with journal_file_lock(paths[busy_at], "exclusive", lock_suffix=suffix):
            result = executor.submit(managed.sweep_sessions, budget_ms=10).result(
                timeout=5
            )
    assert result.busy and result.next_cursor == ""
    assert result.examined == result.released == 0 and not result.blocked
    assert runtime.session_page(after="", limit=1) == (lease.family,)
    assert not managed.owner_evidence.family(lease.family.family_id).retired
    retry = managed.sweep_sessions(after=result.next_cursor)
    assert not retry.busy and retry.next_cursor is None
    assert retry.examined == retry.released == 1
    assert managed.owner_evidence.family(lease.family.family_id).retired


def test_busy_sweep_never_settles_unvisited_blocked_rows(
    managed, monkeypatch, tmp_path
):
    import argparse

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    import maintain_session_lifecycle as maintenance

    from loushang.harness.session.plugin_lifecycle._membership import SessionSweep

    state = tmp_path / "status.sqlite"
    args = argparse.Namespace(status=False, limit=3, budget_ms=10, budget_bytes=1024)
    pages = iter(
        (
            SessionSweep(None, 1, 0, 100, (("b", "unknown_holder"),)),
            SessionSweep("", 0, 0, 0, (), busy=True),
            SessionSweep("a", 1, 0, 100, (), busy=True),
            SessionSweep(None, 1, 1, 100, ()),
        )
    )
    seen = []

    def sweep(self, *, after, **kwargs):
        seen.append(after)
        return next(pages)

    monkeypatch.setattr(type(managed), "sweep_sessions", sweep)

    def run(status=False):
        args.status = status
        return maintenance.continuing_sweep(state, args, managed.layout)

    assert run()["next"] is None
    for cursor in ("", "a"):
        page = run()
        assert page["busy"] and page["next"] == cursor
        status = run(True)
        assert status["busy"] and status["blocked_by_reason"] == {"unknown_holder": 1}
    assert run()["next"] is None
    assert not run(True)["blocked_by_reason"]
    assert seen == ["", "", "", "a"]


@pytest.mark.parametrize("journal", ["instance", "owner"])
def test_orphan_sweep_requires_current_checkpoint_before_recovery(
    managed, monkeypatch, journal
):
    owner = build_coding_plugin_lifecycle(managed.layout, startup_id="orphan")
    lease = acquire(owner, 81)
    lease.prepare_owner_generations(receipts(81))
    lease._session_owner_lease.__exit__(None, None, None)
    owner.release_owned_process_startup_lease()
    runtime = managed.instances
    evidence = managed.owner_evidence
    path = runtime._path if journal == "instance" else evidence.path
    replacement = path.with_suffix(".replacement")
    replacement.write_bytes(path.read_bytes())
    replacement.chmod(0o600)
    replacement.replace(path)

    def no_import(*args, **kwargs):
        pytest.fail("indexed sweep attempted a cold import")

    with monkeypatch.context() as patch:
        patch.setattr(runtime, "_load_sources", no_import)
        patch.setattr(evidence, "_stage_page", no_import)
        patch.setattr(evidence, "_load_unlocked", no_import)
        with pytest.raises(_lookup.JournalIndexRequired, match="--index-page"):
            managed.sweep_sessions()
    ledger = runtime if journal == "instance" else evidence
    for _ in range(4):
        if ledger.prepare_index_page(budget_bytes=512)[0]:
            break
    else:
        pytest.fail("checkpoint made no progress")
    assert not evidence.family(lease.family.family_id).retired
    assert runtime.session_page(after="", limit=1) == (lease.family,)
    assert managed.sweep_sessions().released == 1


@pytest.mark.parametrize("stage", ["intent", "owner", "publish"])
def test_proof_sweep_retries_busy_snapshot_or_commit(
    managed, tmp_path, monkeypatch, stage
):
    from concurrent.futures import ThreadPoolExecutor
    from contextlib import ExitStack

    from loushang.harness.journal import DURABLE_LOCKED_JOURNAL, journal_file_lock
    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )
    from loushang.harness.session.plugin_lifecycle import _owner_evidence

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from _session_proof_sweep import proof_status, sweep_proofs

    cycle(managed, 50)
    _toggle(managed, managed.installation_key("coding.base"), "disable")
    intent = managed.layout.retirement_intents
    assert PluginRetirementIntentLedger(intent).prepare_intent_index() == 1
    state = tmp_path / "proofs.sqlite"

    def step():
        return sweep_proofs(
            managed, state, limit=1, budget_ms=1000, budget_bytes=1048576
        )

    with ThreadPoolExecutor(max_workers=1) as executor, ExitStack() as locks:

        def hold(path):
            locks.enter_context(
                journal_file_lock(
                    path, "exclusive", lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix
                )
            )

        with monkeypatch.context() as patch:
            if stage == "publish":
                original = _owner_evidence.read_captured_record

                def read_then_hold(*args):
                    raw = original(*args)
                    hold(managed.owner_evidence.path)
                    return raw

                patch.setattr(_owner_evidence, "read_captured_record", read_then_hold)
            else:
                hold(intent if stage == "intent" else managed.owner_evidence.path)
            result = executor.submit(step).result(timeout=5)
    assert result["stopped"] == ("intent_busy" if stage == "intent" else "owner_busy")
    assert result["visits"] == result["processed"] == 0
    assert proof_status(state)["completed_passes"] == 0
    retry = step()
    assert retry["processed"] == retry["visits"] == retry["completed_passes"] == 1
    assert step()["processed"] == 0


@pytest.mark.parametrize("journal", ["owner", "instance"])
def test_growth_verification_resumes_exactly_and_restarts_after_change(
    managed, journal, monkeypatch
):
    cycle(managed, 1)
    cycle(managed, 2)
    ledger = managed.owner_evidence if journal == "owner" else managed.instances
    path = ledger.path
    lines = path.read_bytes().splitlines(keepends=True)
    with path.open("ab") as stream:
        stream.write(b" \n")
    reads = []
    original = _lookup.sha256

    def observe(data=b""):
        if data[32:] in lines:
            reads.append(data[32:])
        return original(data)

    monkeypatch.setattr(_lookup, "sha256", observe)
    for i in range(2):
        assert ledger.prepare_index_page(budget_bytes=1) == (False, 0)
        assert reads == lines[: i + 1]
    # Even a valid further append invalidates the saved verification hash.
    with path.open("ab") as stream:
        stream.write(b" \n")
    reads.clear()
    assert ledger.prepare_index_page(budget_bytes=1) == (False, 0)
    assert reads == lines[:1]
    # A mutation behind the cursor must not be hidden by an old digest.
    with path.open("r+b") as stream:
        stream.write(b"!")
    with pytest.raises(RuntimeError, match="corrupt|invalid|decode"):
        ledger.prepare_session_index()


@pytest.mark.parametrize("journal", ["owner", "instance"])
def test_foreground_never_publishes_partially_hashed_prefix(managed, journal):
    cycle(managed, 1)
    ledger = managed.owner_evidence if journal == "owner" else managed.instances
    with ledger.path.open("ab") as stream:
        stream.write(b" \n")
    assert ledger.prepare_index_page(budget_bytes=1) == (False, 0)
    with (
        _lookup.journal_index(ledger.path)
        if journal == "owner"
        else ledger._session_index()
    ) as index:
        assert not index.current and not index.offset
        assert index.contains("growth-check", "")
    cycle(managed, 2)
    assert ledger.prepare_index_page(budget_bytes=1) == (
        True,
        6 if journal == "owner" else 5,
    )


def test_instance_growth_pages_skip_management_replay_and_survive_lost_seal(
    managed, monkeypatch
):
    cycle(managed, 1)
    runtime = managed.instances

    def forbidden():
        pytest.fail("verification revisited management history")

    with runtime.path.open("ab") as stream:
        stream.write(b" \n")
    with monkeypatch.context() as patch:
        patch.setattr(runtime, "_load_sources", forbidden)
        assert runtime.prepare_index_page(budget_bytes=1) == (False, 0)
        assert runtime.prepare_index_page(budget_bytes=1) == (False, 0)
        with runtime._session_index() as index:
            assert not index.current and index.contains("growth-check", "")
            index.seal.unlink()
    assert runtime.prepare_index_page(budget_bytes=1) == (False, 1)
    assert runtime.prepare_session_index() == 3
    with monkeypatch.context() as patch:
        patch.setattr(runtime, "_load_sources", forbidden)
        assert runtime.prepare_index_page(budget_bytes=1) == (True, 3)


def test_import_reads_only_referenced_open_families(managed, monkeypatch):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceLeaseFamilyReleaseV1,
    )

    runtime = managed.instances
    leases = [acquire(managed, i) for i in range(32)]
    parent = leases.pop()
    child = runtime.derive_agent_membership(
        parent.family.family_id,
        operation_id="import-child",
        idempotency_key="import-child",
        holder_reference="agent",
    )
    runtime.release_family(
        PluginInstanceLeaseFamilyReleaseV1(
            family_id=child.family_id,
            operation_id="close-child",
            idempotency_key="close-child",
            release_reference="agent:closed",
        )
    )
    parent.close()
    with runtime._session_index() as index:
        index.seal.unlink()

    read = _lookup.JournalIndex.get
    requested = []

    def observe(index, kind, key):
        if index.paths[0] == runtime.path:
            assert kind not in {"stage", "open", "member"}
            if kind == "family":
                requested.append(key)
        return read(index, kind, key)

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "get", observe)
        for revision in range(1, 37):
            assert runtime.prepare_index_page(budget_bytes=1) == (
                revision == 36,
                revision,
            )
    assert requested == [
        parent.family.family_id,
        child.family_id,
        parent.family.family_id,
    ]
    assert len(runtime.session_page(after="", limit=64)) == len(leases)
    for lease in leases:
        lease.close()


@pytest.mark.parametrize("violation", ["live_child", "live_member"])
def test_import_rejects_early_release_or_completion_across_pages(managed, violation):
    from dataclasses import replace

    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceLeaseFamilyReleaseV1,
    )

    runtime = managed.instances
    root = acquire(managed, 1)
    if violation == "live_child":
        child = runtime.derive_agent_membership(
            root.family.family_id,
            operation_id="child",
            idempotency_key="child",
            holder_reference="agent",
        )
        runtime.release_family(
            PluginInstanceLeaseFamilyReleaseV1(
                family_id=child.family_id,
                operation_id="end",
                idempotency_key="end",
                release_reference="agent:closed",
            )
        )
        remove = child.family_id
        expected = "parent released before child"
    else:
        remove = root.family.family_id
        expected = "completion transition is invalid"
    root.close()
    if violation == "live_member":
        _toggle(managed, managed.installation_key("coding.base"), "disable")
        managed.reconcile_retirements()
        assert (
            runtime.snapshot().instance(root.instance_revision_ref).state == "RETIRED"
        )
    events = [
        event
        for event in runtime.events()
        if event.release is None or event.release.family_id != remove
    ]
    runtime.path.write_text(
        "".join(
            json.dumps(replace(event, journal_revision=i).to_dict()) + "\n"
            for i, event in enumerate(events, 1)
        )
    )
    for i in range(1, len(events)):
        assert runtime.prepare_index_page(budget_bytes=1) == (False, i)
    with pytest.raises(RuntimeError, match=expected):
        runtime.prepare_index_page(budget_bytes=1)
    with runtime._session_index() as index:
        assert not index.current


def test_cancel_before_skill_writer_starts_closes_unclaimed_stdin(
    tmp_path, monkeypatch
):
    import asyncio
    import sys

    from loushang.harness.workspace.process.host import _HostedProcess

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "harness/tools")
    )
    import test_skill_actions as actions

    observed = []
    original_terminate = _HostedProcess.terminate
    create = asyncio.create_task

    async def check_termination(handle):
        observed.append(handle._stdin_closed)
        # Avoid leaving a real child waiting for input if this assertion regresses.
        if not handle._stdin_closed:
            await handle.close_stdin()
        return await original_terminate(handle)

    def cancel_writer(coro, *args, **kwargs):
        task = create(coro, *args, **kwargs)
        if kwargs.get("name") == "managed-skill-action-stdin":
            task.cancel()
        return task

    monkeypatch.setattr(_HostedProcess, "terminate", check_termination)
    monkeypatch.setattr(asyncio, "create_task", cancel_writer)

    async def exercise():
        workspace = tmp_path / "workspace"
        workspace.mkdir()
        action = await actions._catalog_action(b"pass\n", root=tmp_path)
        sandbox, launcher = actions._launcher(
            resolver=actions._ApprovalResolver(), root=tmp_path
        )
        try:
            with pytest.raises(asyncio.CancelledError):
                await actions.execute_managed_skill_action(
                    actions.ManagedSkillActionBinding.bind(action),
                    runtime=actions.SkillRuntimeBinding.capture(
                        runtime="python", executable=sys.executable
                    ),
                    launcher=launcher,
                    workspace_root=workspace,
                    correlation_id="cancel-before-writer",
                )
            assert not sandbox._process_host._registrations
        finally:
            await sandbox.close()

    asyncio.run(exercise())
    assert observed and all(observed)


@pytest.mark.parametrize("journal", ["owner", "instance"])
def test_continuous_growth_releases_lock_and_resumes_from_last_commit(
    managed, monkeypatch, journal
):
    from loushang.harness.journal import DURABLE_LOCKED_JOURNAL, journal_file_lock

    for i in range(4):
        cycle(managed, i)
    ledger = managed.owner_evidence if journal == "owner" else managed.instances
    lines = ledger.path.read_bytes().splitlines(keepends=True)
    with ledger.path.open("ab") as stream:
        stream.write(b" \n")

    budget = sum(map(len, lines[:2]))
    monkeypatch.setattr(_lookup, "_GROWTH_CHECKPOINT_BYTES", budget)
    original = _lookup._hash_page
    reads = []

    def observe(stream, start, *args):
        paths = [ledger.path]
        if journal == "instance":
            paths.append(ledger._operation_path)
        for path in paths:
            with journal_file_lock(
                path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                blocking=False,
            ):
                pass
        reads.append((stream, start))
        result = original(stream, start, *args)
        if len(reads) == 2:
            raise InterruptedError("lost before commit")
        return result

    monkeypatch.setattr(_lookup, "_hash_page", observe)
    with pytest.raises(InterruptedError, match="lost before commit"):
        ledger.prepare_session_index()
    assert [start for _, start in reads] == [0, budget]
    assert all(stream.closed for stream, _ in reads)
    assert ledger.prepare_session_index() == len(lines)
    assert reads[2][1] == budget
    assert all(stream.closed for stream, _ in reads)


@pytest.mark.parametrize("journal", ["owner", "instance"])
@pytest.mark.parametrize("change", ["append", "corrupt", "other_import"])
def test_continuous_growth_rechecks_unlocked_result(
    managed, monkeypatch, journal, change
):
    cycle(managed, 1)
    ledger = managed.owner_evidence if journal == "owner" else managed.instances
    lines = ledger.path.read_bytes().splitlines(keepends=True)
    with ledger.path.open("ab") as stream:
        stream.write(b" \n")
    original = _lookup._hash_page
    offsets = []

    def interleave(stream, start, digest, size, budget):
        result = original(stream, start, digest, size, budget)
        if budget == 1:
            return result
        offsets.append(start)
        if len(offsets) == 1:
            if change == "append":
                with ledger.path.open("ab") as out:
                    out.write(b" \n")
            elif change == "corrupt":
                with ledger.path.open("r+b") as out:
                    out.write(b"!")
            else:
                assert ledger.prepare_index_page(budget_bytes=1) == (False, 0)
        return result

    monkeypatch.setattr(_lookup, "_hash_page", interleave)
    if change == "corrupt":
        with pytest.raises(RuntimeError, match="corrupt|invalid|decode"):
            ledger.prepare_session_index()
    else:
        assert ledger.prepare_session_index() == len(lines)
    assert offsets == [0, len(lines[0]) if change == "other_import" else 0]


@pytest.mark.parametrize("journal", ["owner", "instance"])
def test_changed_old_line_boundary_forces_one_reimport(managed, monkeypatch, journal):
    cycle(managed, 1)
    ledger = managed.owner_evidence if journal == "owner" else managed.instances
    with ledger.path.open("r+b") as stream:
        stream.seek(-1, 2)
        stream.write(b" \n")
    original = _lookup._hash_page
    attempts = []

    def verify(*args):
        assert not attempts, "repeated verification of the same invalid prefix"
        attempts.append(True)
        return original(*args)

    monkeypatch.setattr(_lookup, "_hash_page", verify)
    assert ledger.prepare_session_index() == 3
    assert attempts
    assert ledger.prepare_index_page() == (True, 3)


def test_security_acceptance_updates_admission_without_replaying_history(
    managed, monkeypatch
):
    from dataclasses import replace

    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )

    lease = acquire(managed, 52)
    current = lease.instance_revision_ref
    key = managed.installation_key("coding.base")
    security = managed.security

    def revoke(n):
        return PluginInstanceRevocationV1.create(
            installation_key=key,
            instance_revision_ref=replace(current, revision=n),
            operation_id=f"revoke-{n}",
            idempotency_key=f"revoke-request-{n}",
            authority_reference="security:admin",
            reason_code="source_revoked",
        )

    def forbidden(*args, **kwargs):
        pytest.fail("admission replayed previous security acceptances")

    def check(*revisions):
        with monkeypatch.context() as patch:
            patch.setattr(type(security), "_load_unlocked", forbidden)
            for revision in revisions:
                assert security.blocks_acquisition(
                    (replace(current, revision=revision),)
                )
            assert not security.blocks_acquisition((replace(current, revision=999),))

    security._accept((revoke(2), revoke(3)))
    check(2, 3)
    security._accept((revoke(4),))
    check(2, 3, 4)
    with monkeypatch.context() as patch:
        patch.setattr(type(security), "_load_unlocked", forbidden)
        cycle(managed, 54)
    original = _lookup.JournalIndex.checkpoint

    def full(index, *args, **kwargs):
        if index.paths[0] == security.path:
            raise OSError("disk full")
        return original(index, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "checkpoint", full)
        security._accept((revoke(5),))
        with pytest.raises(OSError, match="checkpoint unavailable"):
            security.prepare_acceptance_index()
    # A later acceptance must rebuild all missed revocations before it seals.
    security._accept((revoke(6),))
    check(2, 3, 4, 5, 6)
    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "checkpoint", full)
        security._accept((revoke(current.revision),))
    with pytest.raises(RuntimeError, match="security acceptance"):
        acquire(managed, 53)
    check(current.revision, 2, 3, 4, 5, 6)
    with _lookup.journal_index(security.path) as index:
        index.seal.unlink()
    assert security.prepare_acceptance_index() == 5
    check(current.revision, 2, 3, 4, 5, 6)
    lease.close()


@pytest.mark.parametrize(
    "kind",
    [
        "selection",
        "source-owner",
        "intent",
        "active",
        "draining",
        "predecessor",
        "admission",
        "member",
        "holder",
        "family",
        "child",
        "released",
        "instance",
        "revoked",
    ],
)
def test_migration_checks_admission_release_and_retirement_edges(
    managed, monkeypatch, kind
):
    from dataclasses import replace

    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceLeaseFamilyReleaseV1,
        PluginInstanceRevocationV1,
    )

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from _session_migration import verify_migration

    key = managed.installation_key("coding.base")
    cycle(managed, 61)
    parent = acquire(managed, 62)
    runtime = managed.instances
    child = runtime.derive_agent_membership(
        parent.family.family_id,
        operation_id="derive",
        idempotency_key="derived",
        holder_reference="agent",
    )
    _toggle(managed, key, "disable")
    _toggle(managed, key, "enable")
    new = acquire(managed, 63) if kind != "predecessor" else None
    managed.security._accept(
        (
            PluginInstanceRevocationV1.create(
                installation_key=key,
                instance_revision_ref=replace(
                    parent.instance_revision_ref, revision=999
                ),
                operation_id="revoke-999",
                idempotency_key="idem-999",
                authority_reference="security:admin",
                reason_code="source_revoked",
            ),
        )
    )
    try:
        result = verify_migration(managed)
        assert not result["cutover"]
        assert result["security_revision"] == result["intent_revision"] == 1
        assert (
            result["inventory_revision"]
            == managed.desired.snapshot().inventory_revision
        )
        if kind == "instance":
            context = _lookup.journal_index(managed.owner_evidence.path)
        elif kind in {"selection", "source-owner"}:
            context = _lookup.journal_index(
                managed.desired.path.resolve(), gate=managed.desired.gc_gate
            )
        elif kind == "intent":
            context = _lookup.journal_index(managed.layout.retirement_intents.resolve())
        elif kind == "revoked":
            context = _lookup.journal_index(managed.security.path)
        else:
            context = runtime._session_index()
        with context as index:
            assert index.current
            # Keep row counts intact. A seal alone cannot prove the writer
            # put a valid key in its proper namespace.
            assert (
                index.db.execute(
                    "UPDATE entries SET key='wrong-' || key WHERE kind=?", (kind,)
                ).rowcount
                > 0
            )
            index.checkpoint(index.revision)
            seal = index.seal
        try:
            with pytest.raises(RuntimeError, match=f"Migration {kind} lookup"):
                verify_migration(managed)
        finally:
            seal.unlink()
    finally:
        runtime.release_family(
            PluginInstanceLeaseFamilyReleaseV1(
                family_id=child.family_id,
                operation_id="close-child",
                idempotency_key="closed-child",
                release_reference="agent:closed",
            )
        )
        parent.close()
        if new is not None:
            new.close()


def test_migration_keeps_package_references_and_never_opens_gc(managed, monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from _session_migration import verify_migration

    lease = acquire(managed, 70)
    try:
        package = lease.family.members[0].package_revision
        pin = managed.packages.acquire_pin(
            package,
            pin_kind="cold_resume",
            operation_id="retain",
            idempotency_key="retain",
            holder_reference="resume:70",
        )
        before = managed.packages.snapshot()
        assert not before.startup_recovered
        report = verify_migration(managed)
        assert not report["cutover"]
        assert report["package_links"] == 2
        assert report["open_pins"] == report["package_revision"] == 1
        assert report["open_cleanup_tasks"] == report["active_reservations"] == 0
        assert report["management_operations"] == 2
        assert report["unsettled_operations"] == 0
        after = managed.packages.snapshot()
        assert after == before and after.open_pins == (pin,)
        assert not after.startup_recovered
    finally:
        lease.close()


def test_migration_preserves_existing_gc_reservation(managed, monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from _session_migration import verify_migration

    from loushang.harness.plugin_management.package_lifecycle import (
        PluginPackageLifecycleError,
    )

    cycle(managed, 80)
    key = managed.installation_key("coding.base")
    _toggle(managed, key, "disable")
    managed.reconcile_retirements()
    _toggle(managed, key, "remove")
    managed.complete_startup_recovery()
    managed.prepare_gc_writer_epoch()
    [candidate] = managed.packages.gc_candidates()
    gate = managed._gc_reservations
    reservation = gate.reserve(
        candidate,
        lifecycle=managed.packages,
        operation_id="reserve",
        idempotency_key="reservation",
    )
    report = verify_migration(managed)
    assert report["reservation_revision"] == report["active_reservations"] == 1
    assert not report["package_links"] and not report["cutover"]
    assert gate.snapshot().active == (reservation,)
    with pytest.raises(PluginPackageLifecycleError, match="reserved for GC"):
        managed.packages.acquire_pin(
            candidate.package_revision,
            pin_kind="cold_resume",
            operation_id="blocked",
            idempotency_key="blocked",
            holder_reference="resume:80",
        )


@pytest.mark.parametrize(
    "handoff", ["ensure_session_activation", "acquire_current_family"]
)
def test_switch_after_selection_never_commits_a_stale_session_request(
    managed, monkeypatch, handoff
):
    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeError,
    )

    runtime = managed.instances
    key = managed.installation_key("coding.base")
    if handoff == "acquire_current_family":
        cycle(managed, 75)
    original = getattr(runtime, handoff)
    before = None

    def switch(*args, **kwargs):
        nonlocal before
        monkeypatch.setattr(runtime, handoff, original)
        _toggle(managed, key, "disable")
        _toggle(managed, key, "enable")
        if handoff == "acquire_current_family":
            cycle(managed, 76)
        before = runtime.events()
        return original(*args, **kwargs)

    monkeypatch.setattr(runtime, handoff, switch)
    with pytest.raises(RuntimeError) as stale:
        acquire(managed, 77)
    assert before is not None and runtime.events() == before
    assert isinstance(stale.value, PluginInstanceRuntimeError)
    assert "selection changed" in str(stale.value)
    # The failed attempt must have released the Session owner lease.
    current = acquire(managed, 77)
    assert (
        current.instance_revision_ref
        == managed.desired.snapshot().installation(key).selection.instance_revision_ref
    )
    current.close()


@pytest.mark.parametrize("fault", ["missing", "closure", "outcome", "partial"])
def test_migration_verifies_sealed_owner_proofs(managed, monkeypatch, fault):
    from hashlib import sha256

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from _session_migration import verify_migration

    from loushang.harness.plugin_management.retirement_sets import (
        PluginOwnerRetirementOutcomeV1,
        PluginOwnerRetirementPlanV1,
        PluginOwnerRetirementTargetV1,
    )

    cycle(managed, 81)
    _toggle(managed, managed.installation_key("coding.base"), "disable")
    [intent] = managed.management_retirement_intents()
    ledger = managed.retirement_sets
    ledger.open_set(intent)
    [receipt] = receipts(81)
    target = PluginOwnerRetirementTargetV1.create(
        owner_reference=receipt.owner_reference,
        owner_generation_reference=receipt.owner_generation_reference,
        retirement_handle=receipt.retirement_handle,
        contribution_ids=receipt.contribution_ids,
    )
    targets = () if fault == "missing" else (target,)
    digest = sha256(repr(tuple(t.target_id for t in targets)).encode()).hexdigest()
    ledger.commit_plan(
        PluginOwnerRetirementPlanV1.create(
            retirement_id=intent.retirement_id,
            owner_closure_reference=(
                "bad:closure"
                if fault == "closure"
                else f"coding-owner-closure:{digest}"
            ),
            targets=targets,
        )
    )
    if fault == "outcome":
        ledger.record_outcome(
            PluginOwnerRetirementOutcomeV1(
                retirement_id=intent.retirement_id,
                target_id=target.target_id,
                operation_id="operation:81",
                idempotency_key="retry:81",
                attempt=1,
                disposition="succeeded",
                result_code="coding.owner.exact_retired",
                owner_outcome_reference="different:owner",
            )
        )
    before = ledger.snapshot()
    if fault == "partial":
        report = verify_migration(managed)
        assert report["unfinished_sets"] == report["retirement_targets"] == 1
        assert report["successful_targets"] == 0
        assert ledger.snapshot() == before
        managed.reconcile_retirements()
        report = verify_migration(managed)
        assert report["successful_targets"] == 1 and report["unfinished_sets"] == 0
    else:
        with pytest.raises(RuntimeError, match="Retirement .* differs"):
            verify_migration(managed)
        assert ledger.snapshot() == before


@pytest.fixture
def cost_directory(tmp_path):
    from loushang.harness.conversation import ConversationHeader
    from loushang.harness.transcript import (
        AgentTranscriptDirectoryRuntime,
        write_agent_transcript_export,
    )

    for i in range(8):
        write_agent_transcript_export(
            tmp_path / f"row-{i}.jsonl",
            ConversationHeader(
                conversation_id=f"row-{i}",
                version=1,
                created_at="2026-07-19T00:00:00Z",
                metadata={"cwd": "/workspace"},
            ),
            [],
        )
    runtime = AgentTranscriptDirectoryRuntime(session_dir=tmp_path)
    runtime.refresh_session_index()
    return runtime


def test_directory_continuation_does_not_reload_index(cost_directory, monkeypatch):
    first = cost_directory.try_query_session_index_page(limit=2)
    assert first.index_state == "fresh" and first.has_more
    monkeypatch.setattr(
        type(cost_directory.session_catalog),
        "try_query_index_snapshot",
        lambda *a, **kw: pytest.fail("full snapshot on continuation"),
    )
    seen = [item.item.projection.session_id for item in first.items]
    page = first
    while page.has_more:
        page = cost_directory.try_query_session_index_page(
            cursor=page.items[-1].after_cursor, limit=2
        )
        assert page.index_state == "fresh" and not page.restart_required
        seen.extend(item.item.projection.session_id for item in page.items)
    assert len(set(seen)) == len(seen) == 8


def test_directory_first_page_keeps_bounded_preview(cost_directory, monkeypatch):
    import loushang.harness.transcript.directory as directory

    budget = directory.SessionDiscoveryReadBudget(remaining_candidates=3)
    monkeypatch.setattr(directory, "SessionDiscoveryReadBudget", lambda: budget)
    first = cost_directory.try_query_session_index_page(limit=2)
    assert first.bounded_fallback and first.index_state == "stale"
    assert budget.remaining_candidates == 0 and budget.truncated
    assert len(first.items) == 2 and first.has_more
    assert any(issue.code == "discovery_truncated" for issue in first.discovery_issues)


@pytest.mark.parametrize("change", ["receipt", "missing", "overwrite"])
def test_directory_continuation_checks_target(cost_directory, change):
    first = cost_directory.try_query_session_index_page(limit=2)
    target = first.items[1].item.projection
    if change == "receipt":
        path = cost_directory.session_catalog.tombstone_path(target.session_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"broken")
    elif change == "missing":
        target.session_file.unlink()
    else:
        target.session_file.write_bytes(b"corrupt")
    page = cost_directory.try_query_session_index_page(
        cursor=first.items[0].after_cursor, limit=1
    )
    assert page.restart_required and not page.items
    if change == "receipt":
        assert any(issue.code == "invalid_tombstone" for issue in page.discovery_issues)


def test_directory_stale_preview_reuses_charged_scan(cost_directory, monkeypatch):
    import loushang.harness.transcript.directory as directory

    budget = directory.SessionDiscoveryReadBudget(remaining_candidates=8)
    monkeypatch.setattr(directory, "SessionDiscoveryReadBudget", lambda: budget)
    root = cost_directory.session_catalog.session_dir
    (root / "extra.jsonl").write_bytes(b"bad")
    first = cost_directory.try_query_session_index_page(limit=2)
    assert first.bounded_fallback and first.index_state == "stale"
    assert budget.remaining_candidates == 0 and budget.truncated
    assert len(first.items) == 2 and first.has_more


@pytest.mark.parametrize("cwd", [None, "/workspace", "/no-match"])
def test_directory_latest_refuses_truncated_discovery(cost_directory, monkeypatch, cwd):
    import loushang.harness.transcript.directory as directory
    from loushang.harness.cli.session_resolution import resolve_latest_session_file

    budget = directory.SessionDiscoveryReadBudget(remaining_candidates=3)
    monkeypatch.setattr(directory, "SessionDiscoveryReadBudget", lambda: budget)
    from loushang.harness.transcript import session_catalog

    monkeypatch.setattr(
        session_catalog,
        "load_agent_transcript_header",
        lambda *a, **kw: pytest.fail("known truncated selection read a header"),
    )
    with pytest.raises(RuntimeError, match="discovery was truncated"):
        resolve_latest_session_file(cost_directory, cwd=cwd, discovered=cwd is None)
    assert budget.truncated


def _reference_runtime(root):
    from loushang.harness.session.transcript_lifecycle import (
        AgentTranscriptSessionRuntime,
    )

    return AgentTranscriptSessionRuntime(session_dir=root, lifecycle=None)


@pytest.mark.parametrize("reference", ["row-7", "row-?", "row-[0]", "row-*"])
def test_directory_reference_never_authorizes_suffix_alone(cost_directory, reference):
    root = cost_directory.session_dir
    (root / "row-0.jsonl").rename(root / "older_row-7.jsonl")
    runtime = _reference_runtime(root)
    if reference == "row-7":
        assert (
            runtime.resolve_discovered_session_file(reference) == root / "row-7.jsonl"
        )
    else:
        with pytest.raises(FileNotFoundError):
            runtime.resolve_discovered_session_source(reference)


@pytest.mark.parametrize("reference", ["row-0", "stamp_row-0.jsonl"])
def test_directory_reference_cannot_restore_hidden_identity(cost_directory, reference):
    root = cost_directory.session_dir
    (root / "row-0.jsonl").rename(root / "stamp_row-0.jsonl")
    runtime = _reference_runtime(root)
    receipt = runtime.session_catalog.tombstone_path("row-0")
    receipt.parent.mkdir(exist_ok=True, parents=True)
    receipt.write_bytes(b"broken")
    with pytest.raises(FileNotFoundError):
        runtime.resolve_discovered_session_source(reference)
    assert any(
        issue.code == "invalid_tombstone" for issue in runtime.session_discovery_issues
    )


def test_directory_reference_reads_no_body_or_second_listing(
    cost_directory, monkeypatch
):
    from loushang.harness.transcript import session_catalog

    def forbidden(*args, **kwargs):
        pytest.fail("reference selection read a body or enumerated twice")

    root = cost_directory.session_dir
    runtime = _reference_runtime(root)
    monkeypatch.setattr(session_catalog, "load_agent_transcript_file", forbidden)
    monkeypatch.setattr(Path, "glob", forbidden)
    assert runtime.resolve_discovered_session_file("row-1") == root / "row-1.jsonl"


@pytest.mark.skipif(os.name != "posix", reason="POSIX change times")
def test_directory_reference_keeps_only_verified_exclusions(
    cost_directory, monkeypatch
):
    from loushang.harness.transcript import session_catalog

    root = cost_directory.session_dir
    runtime = _reference_runtime(root)
    original = session_catalog.load_agent_transcript_header
    opened = []

    def tracked(path, **kwargs):
        opened.append(path)
        return original(path, **kwargs)

    monkeypatch.setattr(session_catalog, "load_agent_transcript_header", tracked)
    assert runtime.resolve_discovered_session_file("row-1") == root / "row-1.jsonl"
    assert len(opened) == 8
    opened.clear()
    assert runtime.resolve_discovered_session_file("row-3") == root / "row-3.jsonl"
    assert opened == [root / "row-3.jsonl"]
    changed = root / "row-0.jsonl"
    before = changed.stat()
    payload = (
        changed.read_bytes()
        .replace(b"row-0", b"row-3")
        .replace(b"/workspace", b"/different")
    )
    assert len(payload) == before.st_size
    changed.write_bytes(payload)
    os.utime(changed, ns=(before.st_atime_ns, before.st_mtime_ns))
    opened.clear()
    with pytest.raises(ValueError, match="Ambiguous session"):
        runtime.resolve_discovered_session_file("row-3")
    assert set(opened) == {changed, root / "row-3.jsonl"}


def test_directory_reference_rejects_replacement_before_open(
    cost_directory, monkeypatch
):
    from loushang.harness.transcript import session_catalog

    root = cost_directory.session_dir
    runtime = _reference_runtime(root)
    original = session_catalog.load_agent_transcript_header

    def replace_while_opening(path, **kwargs):
        if path == root / "row-3.jsonl":
            path.write_bytes((root / "row-1.jsonl").read_bytes())
        return original(path, **kwargs)

    monkeypatch.setattr(
        session_catalog, "load_agent_transcript_header", replace_while_opening
    )
    with pytest.raises(RuntimeError, match="Cannot verify transcript identity"):
        runtime.resolve_discovered_session_file("row-3")


def test_automatic_import_does_not_revalidate_previous_holders(managed, monkeypatch):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceLeaseFamilyReleaseV1,
    )

    runtime = managed.instances
    roots = [acquire(managed, i) for i in range(18)]
    parent = roots.pop()
    child = runtime.derive_agent_membership(
        parent.family.family_id,
        operation_id="automatic-import-child",
        idempotency_key="automatic-import-retry",
        holder_reference="agent",
    )
    runtime.release_family(
        PluginInstanceLeaseFamilyReleaseV1(
            family_id=child.family_id,
            operation_id="automatic-end-child",
            idempotency_key="automatic-end-retry",
            release_reference="agent:closed",
        )
    )
    parent.close()
    expected = runtime.snapshot()
    with runtime._session_index() as index:
        index.seal.unlink()

    sizes = []
    validate = runtime._validate_sources
    page = _lookup.JournalIndex.source_page

    def observed(state, sources):
        sizes.append(
            sum(r.family.lease_kind != "direct_host" for r in state.families.values())
        )
        return validate(state, sources)

    def single(index, budget, **kwargs):
        return page(index, 1 if index.paths[0] == runtime.path else budget, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(runtime, "_validate_sources", observed)
        patch.setattr(_lookup.JournalIndex, "source_page", single)
        assert runtime.session_page(after="", limit=64) == tuple(
            sorted((root.family for root in roots), key=lambda family: family.family_id)
        )
    assert len(sizes) == expected.journal_revision
    assert max(sizes) <= 2 and sum(sizes) == 22
    assert runtime.snapshot() == expected
    for root in roots:
        root.close()


def test_installed_continuity_admits_only_selected_instance(tmp_path, monkeypatch):
    import asyncio

    monkeypatch.syspath_prepend(str(Path(__file__).parent))
    import test_continuity_bootstrap as fixture

    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )
    from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
        CodingPluginLifecycle,
    )

    layout = fixture._test_layout(tmp_path / "state", tmp_path / "workspace")
    settings = fixture._settings(fixture._write_continuity_plugin(tmp_path / "plugin"))
    marker = tmp_path / "plugin.log"
    monkeypatch.setenv("LOUSHANG_CONTINUITY_PLUGIN_MARKER", str(marker))

    async def open_provider(number):
        runtime = fixture._Runtime(tmp_path / "sessions")
        result = await fixture.bind_coding_configured_continuity(
            runtime,
            settings_manager=settings,
            session_dir=runtime.session_dir,
            cwd=tmp_path / "workspace",
            state_layout=layout,
            runtime_id=f"coding-process:cost-{number}",
            clock=lambda: 150 + number,
        )
        assert result.plugin_publication is not None
        await fixture.shutdown_coding_continuity(runtime)

    def forbidden(*args, **kwargs):
        pytest.fail("Continuity started workspace maintenance or read all holders")

    asyncio.run(open_provider(1))
    desired, _, _, security = fixture._lifecycle_sources(layout)
    [state] = desired.snapshot().installations
    ref = state.selection.instance_revision_ref
    monkeypatch.setattr(CodingPluginLifecycle, "reconcile_retirements", forbidden)
    monkeypatch.setattr(CodingPluginLifecycle, "complete_startup_recovery", forbidden)
    monkeypatch.setattr(fixture.PluginInstanceRuntimeLedger, "snapshot", forbidden)
    monkeypatch.setattr(fixture.PluginInstanceRuntimeLedger, "events", forbidden)
    monkeypatch.setattr(type(security), "reconcile", forbidden)
    # The initial install changed management inputs after the empty checkpoint.
    # Validate that change once before testing unchanged Desired reads.
    asyncio.run(open_provider(2))
    monkeypatch.setattr(type(desired), "transitions", forbidden)
    monkeypatch.setattr(type(desired), "snapshot", forbidden)
    asyncio.run(open_provider(3))
    events = marker.read_bytes()
    security._accept(
        (
            PluginInstanceRevocationV1.create(
                installation_key=state.installation_key,
                instance_revision_ref=ref,
                operation_id="continuity-revoke",
                idempotency_key="continuity-revoke-once",
                authority_reference="security:admin",
                reason_code="source_revoked",
            ),
        )
    )
    with pytest.raises(fixture.CodingContinuityBootstrapError):
        asyncio.run(open_provider(4))
    assert marker.read_bytes() == events


def test_continuity_source_alias_upgrade_removal_and_conflict(managed, monkeypatch):
    desired = managed.desired
    key = managed.installation_key("coding.base")
    name = "embedded:coding.base"

    def lookup(source=name, scope=key.scope_id):
        return desired.session_sources(key.product_id, scope, (source,))

    assert lookup()[name].installation_key == key
    # A pre-alias cache can still be fresh for ordinary installation selection.
    with _lookup.journal_index(desired.path.resolve(), gate=desired.gc_gate) as index:
        index.db.execute("DELETE FROM entries WHERE kind LIKE 'source-%'")
        index.checkpoint(index.revision)
    assert lookup()[name].selection.desired_state == "installed_enabled"
    _toggle(managed, key, "disable")
    _toggle(managed, key, "remove")

    def forbidden(*args, **kwargs):
        pytest.fail("Warm source query replayed management history")

    with monkeypatch.context() as patch:
        patch.setattr(desired, "_load_and_replay_unlocked", forbidden)
        assert lookup()[name].selection.desired_state == "absent"
        assert lookup("unknown") == {}
    managed.bootstrap_first_party_default(
        managed.installation_key("coding.lsp.default"),
        package_revision_ref(
            plugin_id="coding.lsp.default",
            plugin_version="1.0.0",
            package_content_digest="c" * 64,
            dependency_lock_digest="d" * 64,
            package_source_identity=name,
        ),
    )
    with monkeypatch.context() as patch:
        patch.setattr(desired, "_load_and_replay_unlocked", forbidden)
        assert lookup() is None
        assert lookup("unknown") is None
        assert lookup(scope="separate") == {}
    with _lookup.journal_index(desired.path.resolve(), gate=desired.gc_gate) as index:
        index.seal.unlink()
    assert lookup() is None


def test_sweep_settles_closed_blockers_before_reporting_exhaustion(
    managed, monkeypatch, tmp_path
):
    import argparse
    import sqlite3
    from contextlib import closing

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    import maintain_session_lifecycle as maintenance

    state = tmp_path / "sweep.sqlite"
    args = argparse.Namespace(status=True, limit=2, budget_ms=1000, budget_bytes=4096)

    def run(status):
        args.status = status
        return maintenance.continuing_sweep(state, args, managed.layout)

    assert run(True)["blocked_by_reason"] == {}
    with closing(sqlite3.connect(state)) as db, db:
        db.executemany(
            "INSERT INTO blocked VALUES(?, 'unknown_holder', 1)",
            [(f"{i:064x}",) for i in range(5)],
        )
    lease = acquire(managed, 912)
    try:
        assert lease.family.family_id > f"{4:064x}"
        for end, left in ((1, 3), (3, 1)):
            page = run(False)
            assert page["next"] == f"{end:064x}"
            assert page["examined"] == 0
            assert run(True)["blocked_by_reason"] == {"unknown_holder": left}
        page = run(False)
        assert page["next"] is None and page["examined"] == 1
        assert run(True)["blocked_by_reason"] == {}
    finally:
        lease.close()


def test_import_digest_checks_ascii_depth_and_unicode_without_changing_bytes(
    monkeypatch,
):
    from collections import UserDict

    from loushang.foundation.json import JsonValueError, require_json_mapping
    from loushang.harness.resources.plugins import _strict_json as codec

    encode = codec.StrictPluginJsonCodec.encode
    visits = []
    validate = codec._validate_json_tree

    def observe(value, *, max_depth):
        visits.append(max_depth)
        return validate(value, max_depth=max_depth)

    monkeypatch.setattr(codec, "_validate_json_tree", observe)
    source = {"key": "alpha", "members": [{"id": "one"}]}
    document = require_json_mapping(source)
    source["members"][0]["id"] = "changed"
    assert encode(document, max_depth=3) == b'{"key":"alpha","members":[{"id":"one"}]}'
    assert visits == []
    with pytest.raises(codec.PluginJsonCodecError) as depth:
        encode(document, max_depth=2)
    assert depth.value.code == "plugin_declaration_json_depth_exceeded"
    assert encode(UserDict({"label": ("中",)})) == b'{"label":["\\u4e2d"]}'
    for payload in ({"name": "\ud800"}, {"\ud800": "name"}):
        with pytest.raises(codec.PluginJsonCodecError) as invalid:
            encode(payload)
        assert invalid.value.code == "plugin_declaration_field_value_mismatch"
        with pytest.raises(JsonValueError):
            require_json_mapping(payload)
    # Normalization errors still take precedence over tree validation.
    with pytest.raises(codec.PluginJsonCodecError) as mixed:
        encode({"invalid": "\ud800", "other": object()})
    assert mixed.value.code == "plugin_declaration_field_type_mismatch"


@pytest.mark.parametrize("changed", [False, True])
def test_continuous_instance_import_rechecks_management_sources(
    managed, monkeypatch, changed
):
    runtime = managed.instances
    for n in range(4):
        cycle(managed, n)
    expected = runtime.snapshot()
    with runtime._session_index() as index:
        index.seal.unlink()
    loaded = 0
    pages = []
    original = runtime._load_sources
    read_page = _lookup.JournalIndex.source_page
    prepare = runtime._index_projection.prepare_index_page

    def load():
        nonlocal loaded
        loaded += 1
        return original()

    def tiny(index, budget, **kwargs):
        if index.paths[0] == runtime.path:
            pages.append(index.offset)
            budget = 1
        return read_page(index, budget, **kwargs)

    def step(budget, progress):
        result = prepare(budget, progress)
        if changed and len(pages) == 2:
            # Replace a dependency between lock acquisitions. Identical
            # contents still have a different source identity.
            path = managed.desired.path
            replacement = path.with_suffix(".replacement")
            replacement.write_bytes(path.read_bytes())
            replacement.replace(path)
        return result

    with monkeypatch.context() as patch:
        patch.setattr(runtime, "_load_sources", load)
        patch.setattr(runtime._index_projection, "prepare_index_page", step)
        patch.setattr(_lookup.JournalIndex, "source_page", tiny)
        assert runtime.prepare_session_index() == expected.journal_revision
    assert pages.count(0) == (2 if changed else 1)
    assert loaded == (2 if changed else 1)
    assert runtime.snapshot() == expected


@pytest.mark.parametrize("journal", ["instance", "desired", "owner"])
def test_import_never_certifies_sources_replaced_during_page(
    managed, monkeypatch, journal
):
    cycle(managed, 1)
    ledger = managed.owner_evidence if journal == "owner" else managed.instances
    path = managed.desired.path if journal == "desired" else ledger.path
    ledger.path.touch()
    page = _lookup.JournalIndex.source_page
    replaced = False

    def replace_after_read(index, budget, **kwargs):
        nonlocal replaced
        result = page(index, budget, **kwargs)
        if not replaced and index.paths[0] == ledger.path:
            replaced = True
            replacement = path.with_suffix(".replacement")
            replacement.write_bytes(path.read_bytes())
            replacement.replace(path)
        return result

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "source_page", replace_after_read)
        with pytest.raises(OSError, match="checkpoint unavailable"):
            ledger.prepare_session_index()
    assert replaced
    assert ledger.prepare_session_index() == 3


def test_digest_follows_committed_prefix_without_extra_history_writes(
    managed, monkeypatch
):
    from hashlib import sha256

    changes = []
    put = _lookup.JournalIndex.put
    remove = _lookup.JournalIndex.remove

    def track_put(index, kind, *args, **kwargs):
        changes.append(kind)
        return put(index, kind, *args, **kwargs)

    def track_remove(index, kind, *args, **kwargs):
        changes.append(kind)
        return remove(index, kind, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "put", track_put)
        patch.setattr(_lookup.JournalIndex, "remove", track_remove)
        cycle(managed, 9)
    assert {"stage", "prefix-v1"}.isdisjoint(changes)
    for ledger in (managed.instances, managed.owner_evidence):

        def lookup(ledger=ledger):
            if ledger is managed.instances:
                return ledger._session_index()
            return _lookup.journal_index(ledger.path)

        with lookup() as index:
            assert index.current
            assert not index.get("stage", "")
            assert not index.get("prefix-v1", "")
            index.seal.unlink()
        digest = bytes(32)
        lines = ledger.path.read_bytes().splitlines(keepends=True)
        for i, line in enumerate(lines, 1):
            digest = sha256(digest + line).digest()
            assert ledger.prepare_index_page(budget_bytes=1) == (i == len(lines), i)
            with lookup() as index:
                assert index.db.execute("SELECT digest FROM checkpoint").fetchall() == [
                    (digest,)
                ]
                assert index.current == (i == len(lines))


@pytest.mark.parametrize("journal", ["instance", "owner"])
def test_migration_checks_the_committed_prefix_digest(managed, monkeypatch, journal):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from _session_migration import verify_migration

    cycle(managed, 12)
    assert verify_migration(managed)["receipts"] == 1
    context = (
        managed.instances._session_index()
        if journal == "instance"
        else _lookup.journal_index(managed.owner_evidence.path)
    )
    with context as index:
        assert index.current
        index.db.execute("UPDATE checkpoint SET digest=zeroblob(32)")
        index._commit_and_seal()
    with pytest.raises(RuntimeError, match="prefix digest"):
        verify_migration(managed)


def test_latest_session_does_not_pick_a_conflicting_identity(cost_directory):
    from loushang.harness.cli.session_resolution import resolve_latest_session_file

    root = cost_directory.session_dir
    target = root / "row-7.jsonl"
    other = root / "duplicate.jsonl"
    other.write_bytes(target.read_bytes().replace(b"2026-07-19", b"2026-07-18"))
    with pytest.raises(RuntimeError, match="conflict"):
        resolve_latest_session_file(cost_directory, cwd="/workspace")
    other.write_bytes(target.read_bytes())
    assert resolve_latest_session_file(cost_directory, cwd="/workspace") in {
        str(target),
        str(other),
    }


def test_latest_session_does_not_rank_a_header_preview_as_exact(
    cost_directory, monkeypatch
):
    from loushang.harness.cli.session_resolution import resolve_latest_session_file
    from loushang.harness.transcript import session_catalog

    root = cost_directory.session_dir
    largest = root / "row-0.jsonl"
    original = largest.read_bytes()
    monkeypatch.setattr(session_catalog, "_MAX_PATH_SUMMARY_FILE_BYTES", len(original))
    largest.write_bytes(original + b"\n")
    with pytest.raises(RuntimeError, match="latest session"):
        resolve_latest_session_file(cost_directory, cwd="/workspace")
    assert _reference_runtime(root).resolve_discovered_session_file("row-0") == largest


@pytest.mark.skipif(os.name != "posix", reason="POSIX change times")
def test_complete_discovery_reuses_checked_id_exclusions(cost_directory, monkeypatch):
    from loushang.harness.cli.session_resolution import resolve_latest_session_file
    from loushang.harness.transcript import session_catalog

    root = cost_directory.session_dir
    runtime = _reference_runtime(root)
    assert resolve_latest_session_file(runtime, cwd="/workspace")
    original = session_catalog.load_agent_transcript_header
    opened = []

    def tracked(path, **kwargs):
        opened.append(path)
        return original(path, **kwargs)

    monkeypatch.setattr(session_catalog, "load_agent_transcript_header", tracked)
    assert runtime.resolve_discovered_session_file("row-0") == root / "row-0.jsonl"
    assert opened == [root / "row-0.jsonl"]


def test_latest_session_ignores_an_older_conflict_outside_first_place(cost_directory):
    from loushang.harness.cli.session_resolution import resolve_latest_session_file

    root = cost_directory.session_dir
    other = root / "zz-other.jsonl"
    data = (root / "row-0.jsonl").read_bytes()
    other.write_bytes(data.replace(b"2026-07-19", b"2026-07-18"))
    assert resolve_latest_session_file(cost_directory, cwd="/workspace") == str(
        root / "row-7.jsonl"
    )
    other.write_bytes(data.replace(b"2026-07-19", b"2026-07-20"))
    with pytest.raises(RuntimeError, match="conflict"):
        resolve_latest_session_file(cost_directory, cwd="/workspace")
    other.write_bytes(other.read_bytes().replace(b"/workspace", b"/different"))
    assert resolve_latest_session_file(cost_directory, cwd="/workspace") == str(
        root / "row-7.jsonl"
    )


@pytest.mark.skipif(os.name == "nt", reason="POSIX file identity")
def test_directory_sparse_query_revalidates_once(cost_directory, monkeypatch):
    import loushang.harness.transcript.session_catalog as catalog

    calls = []
    original = catalog._bounded_candidate

    def checked(path, **kwargs):
        calls.append(path)
        assert kwargs.get("status") is not None
        return original(path, **kwargs)

    monkeypatch.setattr(catalog, "_bounded_candidate", checked)
    page = cost_directory.try_query_session_index_page
    first = page(catalog.SessionQuery(text="row-0"), limit=1)
    assert first.index_state == "fresh" and len(first.items) == 1
    assert len(calls) == len(set(calls)) == 8
    calls.clear()
    monkeypatch.setattr(
        catalog, "_decode_summary_index_item", lambda *a: pytest.fail("redecoded index")
    )
    second = page(catalog.SessionQuery(text="row-7"), limit=1)
    assert second.index_state == "fresh"
    assert second.items[0].item.projection.session_id == "row-7"
    assert len(calls) == len(set(calls)) == 8
    monkeypatch.setattr(catalog, "_bounded_candidate", original)
    first.items[0].item.projection.session_file.write_bytes(b"broken")
    changed = page(limit=8)
    assert changed.bounded_fallback
    assert "row-0" not in {row.item.projection.session_id for row in changed.items}


@pytest.mark.parametrize("source", ["base", "updates", "receipt"])
def test_directory_sparse_query_observes_replacement(cost_directory, source):
    page = cost_directory.try_query_session_index_page
    assert page(limit=2).index_state == "fresh"
    catalog = cost_directory.session_catalog
    if source == "receipt":
        path = catalog.tombstone_path("row-7")
        path.parent.mkdir(parents=True, exist_ok=True)
    else:
        path = catalog.index_path
        if source == "updates":
            path = path.with_name(path.name + ".updates")
    path.write_bytes(b"broken")
    second = page(limit=8)
    if source == "receipt":
        assert "row-7" not in {row.item.projection.session_id for row in second.items}
        assert any(
            issue.code == "invalid_tombstone" for issue in second.discovery_issues
        )
    else:
        assert second.bounded_fallback


def test_latest_session_small_transcripts_use_one_stable_read(
    cost_directory, monkeypatch
):
    from loushang.harness.cli.session_resolution import resolve_latest_session_file
    from loushang.harness.transcript import session_catalog

    monkeypatch.setattr(
        session_catalog,
        "load_agent_transcript_header",
        lambda *a, **kw: pytest.fail("redundant header read"),
    )
    assert resolve_latest_session_file(cost_directory, cwd="/workspace")


@pytest.mark.parametrize("stage", ["metadata", "body"])
def test_latest_session_refuses_incomplete_observation(
    cost_directory, monkeypatch, stage
):
    from loushang.harness.cli.session_resolution import resolve_latest_session_file
    from loushang.harness.transcript import session_catalog

    name = "_bounded_candidate" if stage == "metadata" else "load_agent_transcript_file"
    original = getattr(session_catalog, name)

    def changed(path, **kwargs):
        if path.name == "row-7.jsonl":
            if stage == "metadata":
                raise OSError("disappeared")
            path.write_bytes(path.read_bytes().replace(b"2026-07-19", b"2026-07-20"))
        return original(path, **kwargs)

    monkeypatch.setattr(session_catalog, name, changed)
    with pytest.raises(RuntimeError, match="truncated|Cannot verify"):
        resolve_latest_session_file(cost_directory, cwd="/workspace")


def test_directory_sparse_query_rechecks_ignore_scope(cost_directory):
    page = cost_directory.try_query_session_index_page
    active = cost_directory.session_dir / "row-1.jsonl"
    assert page(limit=1, ignore_authority=active).index_state == "fresh"
    active.write_bytes(b"broken")
    assert page(limit=1, ignore_authority=active).index_state == "fresh"
    assert page(limit=1).bounded_fallback


def test_latest_session_refuses_failed_discovery_stat(cost_directory, monkeypatch):
    from loushang.harness.cli.session_resolution import resolve_latest_session_file

    original = Path.lstat

    def inaccessible(path):
        if path.name == "row-7.jsonl":
            raise PermissionError("unreadable candidate")
        return original(path)

    monkeypatch.setattr(Path, "lstat", inaccessible)
    with pytest.raises(RuntimeError, match="truncated"):
        resolve_latest_session_file(cost_directory, cwd="/workspace")


@pytest.fixture
def indexed_home_directory(cost_directory):

    root = Path(os.environ["LOUSHANG_HOME"]) / "data" / "sessions"
    root.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    root.parent.parent.chmod(0o700)
    root.mkdir(mode=0o700)
    for path in cost_directory.session_dir.glob("*.jsonl"):
        (root / path.name).write_bytes(path.read_bytes())
    _reference_runtime(root).refresh_session_index()
    return root


@pytest.mark.skipif(os.name != "posix", reason="POSIX change times")
def test_directory_cold_id_rechecks_changed_bucket(indexed_home_directory, monkeypatch):
    from loushang.harness.transcript import session_catalog

    root = indexed_home_directory
    opened = []
    original = session_catalog.load_agent_transcript_header

    def track(path, **kwargs):
        opened.append(path)
        return original(path, **kwargs)

    monkeypatch.setattr(session_catalog, "load_agent_transcript_header", track)
    target = root / "row-7.jsonl"
    assert _reference_runtime(root).resolve_discovered_session_file("row-7") == target
    assert opened == [target]
    opened.clear()
    with pytest.raises(ValueError, match="Ambiguous"):
        _reference_runtime(root).resolve_discovered_session_file("row-")
    assert len(opened) == 8
    changed = root / "row-0.jsonl"
    before = changed.stat()
    changed.write_bytes(target.read_bytes().replace(b"/workspace", b"/different"))
    os.utime(changed, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert changed.stat().st_size == before.st_size
    with pytest.raises(ValueError, match="Ambiguous"):
        _reference_runtime(root).resolve_discovered_session_file("row-7")


@pytest.mark.skipif(os.name != "posix", reason="POSIX change times")
@pytest.mark.parametrize("damage", ["shorter", "key", "unsafe", "link", "missing"])
def test_directory_cold_id_falls_back_on_bad_hint(
    indexed_home_directory, monkeypatch, damage
):
    from loushang.harness.transcript import _id_lookup, session_catalog

    root = indexed_home_directory
    hint = _id_lookup._target(root, create=False)
    data = hint.read_bytes()
    if damage == "shorter":
        hint.write_bytes(data[: -_id_lookup._ROW])
    elif damage == "key":
        hint.write_bytes(data[: -_id_lookup._ROW] + bytes(_id_lookup._ROW))
    elif damage == "unsafe":
        hint.chmod(0o644)
    elif damage == "link":
        saved = hint.with_suffix(".saved")
        hint.rename(saved)
        hint.symlink_to(saved)
    else:
        hint.unlink()
    opened = []
    original = session_catalog.load_agent_transcript_header

    def track(path, **kwargs):
        opened.append(path)
        return original(path, **kwargs)

    monkeypatch.setattr(session_catalog, "load_agent_transcript_header", track)
    assert (
        _reference_runtime(root).resolve_discovered_session_file("row-7")
        == root / "row-7.jsonl"
    )
    assert len(opened) == 8
    assert hint.exists() == (damage != "missing")


@pytest.mark.skipif(os.name != "posix", reason="POSIX change times")
def test_directory_cold_id_reads_new_alias_and_checks_receipt(indexed_home_directory):
    root = indexed_home_directory
    original = root / "row-4.jsonl"
    alias = root / "new-name.jsonl"
    alias.write_bytes(original.read_bytes().replace(b"/workspace", b"/different"))
    with pytest.raises(ValueError, match="Ambiguous"):
        _reference_runtime(root).resolve_discovered_session_file("row-4")
    alias.unlink()
    runtime = _reference_runtime(root)
    receipt = runtime.session_catalog.tombstone_path("row-4")
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_bytes(b"broken")
    with pytest.raises(FileNotFoundError):
        runtime.resolve_discovered_session_file("row-4")


def _managed_registration_base(tmp_path, session_id):
    from test_plugin_lifecycle import _lifecycle, _managed_base, _materializer

    return _managed_base(
        tmp_path,
        session_id=session_id,
        materializer=_materializer(tmp_path),
        lifecycle=_lifecycle(tmp_path),
    )


def test_base_registration_lifetime_is_local(tmp_path):
    assembly = _managed_registration_base(tmp_path, "local")
    lease = assembly.management_lease
    lifecycle = lease.lifecycle
    path = lifecycle.layout.owner_generation_evidence
    assert not path.exists()
    assert "coding.standard" not in lease.family.holder_reference
    assert ("commands.session", ("coding.standard",)) in lease.owner_contributions
    with pytest.raises(RuntimeError):
        lease.publish_owner_generations(receipts(1))
    lease.prepare_owner_generations(receipts(1))
    lease.prepare_owner_generations(receipts(1))
    with pytest.raises(RuntimeError):
        lease.publish_owner_generations(receipts(2))
    lease.publish_owner_generations(receipts(1))
    lease.publish_owner_generations(receipts(1))
    with pytest.raises(RuntimeError, match="cleanup remains pending"):
        lease.close()
    with pytest.raises(RuntimeError):
        lease.retire_owner_generations(receipts(2))
    lease.retire_owner_generations(receipts(1))
    lease.retire_owner_generations(receipts(1))
    with pytest.raises(RuntimeError):
        lease.publish_owner_generations(receipts(1))
    assembly.close()
    assert not path.exists()
    assert not lifecycle.instances.session_page(after="", limit=1)


def test_base_registration_revocation_before_publish(tmp_path):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )
    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeError,
    )

    assembly = _managed_registration_base(tmp_path, "local")
    lease = assembly.management_lease
    lease.prepare_owner_generations(receipts(1))
    lease.lifecycle.security._accept(
        (
            PluginInstanceRevocationV1.create(
                installation_key=lease.installation_key,
                instance_revision_ref=lease.instance_revision_ref,
                operation_id="revoke",
                idempotency_key="revoke-request",
                authority_reference="security:admin",
                reason_code="source_revoked",
            ),
        )
    )
    with pytest.raises(PluginInstanceRuntimeError, match="security acceptance"):
        lease.publish_owner_generations(receipts(1))
    lease.retire_owner_generations(receipts(1))
    assembly.close()
    assert not lease.lifecycle.layout.owner_generation_evidence.exists()


def test_base_registration_mixed_retirement_keeps_durable_proof(tmp_path):
    from test_plugin_lifecycle import _disable_or_remove

    assembly = _managed_registration_base(tmp_path, "local")
    lease = assembly.management_lease
    lifecycle = lease.lifecycle
    durable = acquire(lifecycle, 2)
    durable.prepare_owner_generations(receipts(2))
    durable.publish_owner_generations(receipts(2))
    lease.prepare_owner_generations(receipts(1))
    lease.publish_owner_generations(receipts(1))
    _disable_or_remove(lifecycle, action="disable")
    lifecycle.reconcile_retirements()
    durable.retire_owner_generations(receipts(2))
    durable.close()
    [intent] = lifecycle.management_retirement_intents()

    def retirement():
        return lifecycle.retirement_sets.snapshot().retirement_set(intent.retirement_id)

    assert retirement().plan is None
    assert lifecycle.instances.snapshot().family(lease.family.family_id) is not None
    with pytest.raises(RuntimeError, match="cleanup remains pending"):
        lease.close()
    source = lifecycle.layout.owner_generation_evidence
    before = source.read_bytes()
    lease.retire_owner_generations(receipts(1))
    assembly.close()
    lifecycle.reconcile_retirements()
    assert source.read_bytes() == before
    assert retirement().state == "succeeded"
    [target] = retirement().plan.targets
    assert target.retirement_handle == receipts(2)[0].retirement_handle


def test_base_registration_process_death_releases_only_dead_family(tmp_path):
    import subprocess
    import sys

    from test_plugin_lifecycle import _lifecycle

    child = subprocess.Popen(
        [
            sys.executable,
            "-c",
            """
import sys
from pathlib import Path
from probe_session_lifecycle_cost import _managed_registration_base, receipts
assembly = _managed_registration_base(Path(sys.argv[1]), "child")
lease = assembly.management_lease
lease.prepare_owner_generations(receipts(1))
lease.publish_owner_generations(receipts(1))
print(lease.family.family_id, flush=True)
sys.stdin.readline()
""",
            str(tmp_path),
        ],
        cwd=Path(__file__).parent,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        family_id = child.stdout.readline().strip()
        assert family_id
        lifecycle = _lifecycle(tmp_path)
        assert lifecycle.instances.snapshot().family(family_id) is not None
        assert not lifecycle.layout.owner_generation_evidence.exists()
    finally:
        child.kill()
        child.wait(timeout=15)
    lifecycle.reconcile_retirements()
    assert lifecycle.instances.snapshot().family(family_id) is None
    assert not lifecycle.layout.owner_generation_evidence.exists()


def test_base_registration_does_not_bypass_durable_cleanup(tmp_path):
    assembly = _managed_registration_base(tmp_path, "durable")
    lease = assembly.management_lease
    lifecycle = lease.lifecycle
    lifecycle.prepare_session_owner_generations(lease.family, receipts(9))
    with pytest.raises(RuntimeError, match="cleanup remains pending"):
        lease.close()
    lifecycle.retire_session_owner_generations(lease.family, receipts(9))
    assembly.close()


def test_base_registration_racing_close_keeps_pin(tmp_path, monkeypatch):
    assembly = _managed_registration_base(tmp_path, "local")
    lease = assembly.management_lease
    instances = lease.lifecycle.instances
    release = instances.release_leaf

    def prepare_first(*args, **kwargs):
        lease.prepare_owner_generations(receipts(1))
        return release(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(instances, "release_leaf", prepare_first)
        with pytest.raises(RuntimeError, match="cleanup remains pending"):
            lease.close()
    assert instances.session_page(after="", limit=1) == (lease.family,)
    lease.retire_owner_generations(receipts(1))
    assembly.close()


def test_empty_owner_observations_do_not_create_a_database(managed, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Opened an owner database without any durable owner")

    owner = managed.owner_evidence
    assert not owner.path.exists()
    key = managed.installation_key("coding.base")
    ref = managed.desired.snapshot().installation(key).selection.instance_revision_ref
    monkeypatch.setattr(_lookup.sqlite3, "connect", forbidden)
    assert owner.family("new") is None
    assert not owner.cleanup_pending("new")
    assert owner.retired_families_for_instance(ref) == ()


@pytest.fixture
def resume_adapter():
    from test_agent_session_model_input import _CodingPreparedAdapter, _model

    from loushang.ai.api_registry import get_default_api_registry

    requests = []

    class Capture(_CodingPreparedAdapter):
        async def invoke_prepared_raw(self, request, prepared):
            payload = prepared.payload_for_transport()
            requests.append(
                (
                    set(payload["tools"]),
                    payload["system"] or "",
                    repr(payload["messages"]),
                )
            )
            async for event in super().invoke_prepared_raw(request, prepared):
                yield event

    adapter = Capture()
    registry = get_default_api_registry()
    source = "resume-offline-model"
    registry.register_api_adapter(adapter, source_id=source)
    try:
        yield _model(api=adapter.api), requests
    finally:
        registry.unregister_api_adapters(source)


@pytest.mark.parametrize("action", ("disable", "remove"))
@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux Product route")
def test_resume_current_without_disabled_or_removed_base(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    action: str,
    resume_adapter,
) -> None:
    import asyncio
    from importlib.metadata import version

    from test_plugin_lifecycle import (
        resolve_coding_plugin_lifecycle_state_layout,
    )

    from loushang.ai.types import TextPart, UserMessage
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.control import ControlConfig, SettingsManager
    from loushang.coding.package.product_runtime import (
        CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
        open_coding_fenced_product_application_owner,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.plugin_management import (
        PluginDesiredStateMutationV1,
        PluginManagementCommandV1,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "loushang-home"))
    model, requests = resume_adapter
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    session_dir = tmp_path / "sessions"
    settings = SettingsManager(ControlConfig(capabilities={"coding.lsp": "disabled"}))

    async def scenario() -> None:
        first_manager = await SessionManager.new_with_composition(
            session_dir=session_dir,
            cwd=str(workspace),
            persist=True,
        )
        active = create_agent_session(
            session_manager=first_manager,
            model=model,
            services=create_services(settings_manager=settings),
        )
        await active.prepare_model_call_runtime()
        assert active._coding_base_product_compilation is not None
        before_tools = tuple(active.get_active_tool_names())
        assert {"bash", "read", "write"}.issubset(before_tools)

        owner = open_coding_fenced_product_application_owner(
            resolve_coding_plugin_lifecycle_state_layout(workspace),
            workspace=workspace,
            runtime_version=version("loushang"),
            runtime_protocol_epoch=CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
        )
        try:
            message = UserMessage(
                role="user",
                content=[TextPart(type="text", text="saved before retirement")],
                timestamp=1.0,
            )
            await first_manager.append_message(message)
            path = first_manager.get_session_file()
            conversation = first_manager.get_header().conversation_id
            await active.dispose()
            product = owner.runtime_owner.product_owner
            inventory = product.desired_state.snapshot()
            base = next(
                item
                for item in inventory.installations
                if item.installation_key.plugin_id == "coding.base"
            )
            changed = product.management.submit(
                PluginManagementCommandV1(
                    action=action,
                    mutation=PluginDesiredStateMutationV1(
                        operation_id=f"operator:{action}-base",
                        idempotency_key=f"operator:{action}-base",
                        expected_inventory_revision=inventory.inventory_revision,
                        installation_key=base.installation_key,
                        desired_state=(
                            "installed_disabled" if action == "disable" else "absent"
                        ),
                        package_revision=None,
                        actor_id="operator",
                        policy_revision=product.desired_policy_revision,
                    ),
                )
            )
            assert changed.result is not None
            assert changed.result.disposition == "succeeded"
            second_manager = await SessionManager.load(path)
            assert second_manager.get_header().conversation_id == conversation
            assert (
                second_manager.build_session_context().messages[0].content[0].text
                == "saved before retirement"
            )
            replacement = create_agent_session(
                session_manager=second_manager,
                model=model,
                services=create_services(settings_manager=settings),
            )
            try:
                assert replacement._coding_base_product_compilation is None
                await replacement.prompt("Continue with the available tools.")
                [request] = requests
                offered, _, messages = request
                assert "saved before retirement" in messages
                assert offered == set(replacement.get_active_tool_names())
                assert offered.isdisjoint(before_tools)
                assert {"bash", "read", "write"}.isdisjoint(
                    replacement.get_active_tool_names()
                )
                selected = product.desired_state.snapshot().installation(
                    base.installation_key
                )
                assert selected.selection.desired_state == (
                    "installed_disabled" if action == "disable" else "absent"
                )
            finally:
                await replacement.dispose()
        finally:
            await active.dispose()
            owner.close()

    asyncio.run(scenario())


@pytest.mark.skipif(os.name != "posix", reason="POSIX Product Source")
def test_resume_current_skill_after_upgrade(tmp_path, monkeypatch, resume_adapter):
    import asyncio

    from test_package_external_data_wheel import (
        _p2_cli,
        _p2_preflight,
        _p2_wheel_source,
        _p2_workspace,
    )

    from loushang.ai.types import TextPart, UserMessage
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.session.manager import SessionManager

    model, requests = resume_adapter
    workspace, _, settings = _p2_workspace(tmp_path, monkeypatch)

    def command(*args):
        code, _, stderr = _p2_cli(workspace, *args)
        assert code == 0, stderr

    def open_session(manager):
        return create_agent_session(
            session_manager=manager,
            model=model,
            services=create_services(settings_manager=settings),
            composition_set="coding-standard",
        )

    original = _p2_wheel_source(tmp_path, plugin_id="reviewpack", skill_name="review")
    command("--install-package", str(original), "--package-scope", "project")
    command("--enable-plugin", "reviewpack")
    manager = asyncio.run(
        SessionManager.new_with_composition(
            session_dir=tmp_path / "sessions",
            cwd=str(workspace),
            persist=True,
        )
    )
    first = open_session(manager)
    try:
        [old] = _p2_preflight(first, "review").loaded_skills
        assert "# Review v1" in old.content
        asyncio.run(
            manager.append_message(
                UserMessage(
                    role="user",
                    content=[
                        TextPart(
                            type="text",
                            text="old conversation <skill name=manual>user example</skill>",
                        )
                    ],
                    timestamp=1.0,
                )
            )
        )
        asyncio.run(first.prompt("/skill:review original review arguments"))
        [(_, system, messages)] = requests
        assert "# Review v1" in system + messages
        requests.clear()
        path = manager.get_session_file()
    finally:
        asyncio.run(first.dispose())

    def continue_history():
        session = open_session(asyncio.run(SessionManager.load(path)))
        try:
            requests.clear()
            asyncio.run(session.prompt("Continue the previous conversation."))
            [(_, system, messages)] = requests
            assert "original review arguments" in messages
            assert "<skill name=manual>user example</skill>" in messages
            return system + messages
        finally:
            asyncio.run(session.dispose())

    assert "# Review v1" in continue_history()
    requests.clear()
    updated = _p2_wheel_source(
        tmp_path,
        plugin_id="reviewpack",
        skill_name="review",
        version_id="2",
    )
    command("--update-package", str(updated), "--package-scope", "project")
    plain = continue_history()
    assert "# Review v1" not in plain
    assert "# Review v2" not in plain
    requests.clear()
    loaded = asyncio.run(SessionManager.load(path))
    assert loaded.get_header().conversation_id == manager.get_header().conversation_id
    resumed = open_session(loaded)
    try:
        [current] = _p2_preflight(resumed, "review").loaded_skills
        assert current.summary.revision_ref != old.summary.revision_ref
        assert "# Review v2" in current.content
        assert "# Review v1" not in current.content
        assert all(
            item.revision_ref != old.summary.revision_ref
            for item in resumed._effective_skill_summaries()
        )
        asyncio.run(resumed.prompt("/skill:review"))
        [(offered, system, messages)] = requests
        assert offered == set(resumed.get_active_tool_names())
        assert "old conversation" in messages
        assert "# Review v1" not in system
        assert "# Review v2" in system + messages
        assert "# Review v1" not in messages
        assert "original review arguments" in messages
        assert "# Review v1" in repr(loaded.build_session_context().messages)
    finally:
        asyncio.run(resumed.dispose())

    command("--disable-plugin", "reviewpack")
    after_disable = continue_history()
    assert "# Review v1" not in after_disable
    assert "# Review v2" not in after_disable


def test_management_append_keeps_unrelated_session_on_point_reads(managed, monkeypatch):
    from loushang.harness.plugin_management.service import PluginManagementService

    cycle(managed, 1)
    live = acquire(managed, 2)
    key = managed.installation_key("coding.lsp.default")
    managed.management.recover(session_start=True)
    managed.bootstrap_first_party_default(
        key,
        package_revision_ref(
            plugin_id="coding.lsp.default",
            plugin_version="1.0.0",
            package_content_digest="c" * 64,
            dependency_lock_digest="d" * 64,
            package_source_identity="embedded:coding.lsp.default",
        ),
    )
    _toggle(managed, key, "disable")
    _toggle(managed, key, "enable")

    def forbidden(*args, **kwargs):
        pytest.fail("Session replayed unrelated management or instance history")

    with monkeypatch.context() as patch:
        patch.setattr(PluginManagementService, "_load_and_replay_unlocked", forbidden)
        patch.setattr(type(managed.instances), "_load_sources", forbidden)
        patch.setattr(type(managed.instances), "_controls", forbidden)
        patch.setattr(type(managed.desired), "_load_and_replay_unlocked", forbidden)
        fresh = build_coding_plugin_lifecycle(managed.layout)
        try:
            cycle(fresh, 3)
            live.close()
        finally:
            fresh.release_owned_process_startup_lease()
    assert managed.instances.snapshot().journal_revision == 7


@pytest.mark.parametrize("fault", ["before", "during", "seal", "unavailable"])
def test_management_append_does_not_certify_unobserved_changes(
    managed, monkeypatch, fault
):
    lease = acquire(managed, 1)
    key = managed.installation_key("coding.base")
    service = managed.management
    service.recover(session_start=True)
    runtime = managed.instances
    source = managed.desired.path
    original = service._advance_session_views
    seal = _lookup.JournalIndex.checkpoint
    failed = []

    def replace_source():
        replacement = source.with_name("replacement")
        replacement.write_bytes(source.read_bytes())
        replacement.replace(source)

    def advance(*args):
        if fault == "during":
            replace_source()
        original(*args)

    def persist(index, *args, **kwargs):
        if index.paths[0] in (service.operation_journal_path, runtime.path):
            failed.append(index.paths[0])
            raise OSError("injected disk full")
        return seal(index, *args, **kwargs)

    with monkeypatch.context() as patch:
        if fault == "before":
            replace_source()
        elif fault == "seal":
            patch.setattr(_lookup.JournalIndex, "checkpoint", persist)
        elif fault == "unavailable":

            def unavailable(*args, **kwargs):
                raise OSError("no cache")

            patch.setattr(_lookup.sqlite3, "connect", unavailable)
        patch.setattr(service, "_advance_session_views", advance)
        _toggle(managed, key, "disable")
    if fault == "seal":
        assert failed == [service.operation_journal_path, runtime.path]
    with runtime._session_index() as index:
        assert not index.current
    with _lookup.journal_index(
        service.operation_journal_path.resolve(),
        source,
        managed.layout.retirement_intents,
        managed.layout.retirement_sets,
        gate=service.gc_gate,
    ) as index:
        assert not index.current
    assert service.recover(session_start=True) == ()
    assert (
        runtime.pending_predecessor(key).instance_revision_ref
        == lease.instance_revision_ref
    )
    lease.close()


def test_management_append_interrupted_before_set_cannot_skip_recovery(
    managed, monkeypatch
):
    lease = acquire(managed, 1)
    key = managed.installation_key("coding.base")
    service = managed.management
    service.recover(session_start=True)

    def fail(*args):
        raise OSError("interrupted before opening")

    with monkeypatch.context() as patch:
        patch.setattr(managed.retirement_sets, "open_set", fail)
        with pytest.raises(OSError, match="interrupted before opening"):
            _toggle(managed, key, "disable")
    [recovered] = service.recover(session_start=True)
    assert recovered.result.disposition == "succeeded"
    assert service.recover(session_start=True) == ()
    [pending] = managed.retirement_sets.snapshot().sets
    assert pending.intent.instance_revision_ref == lease.instance_revision_ref
    assert managed.instances.pending_predecessor(key) == pending.intent
    lease.close()


def test_management_append_never_hides_an_older_pending_command(managed, monkeypatch):
    first = acquire(managed, 1)
    base = managed.installation_key("coding.base")
    other = managed.installation_key("coding.lsp.default")
    managed.bootstrap_first_party_default(
        other,
        package_revision_ref(
            plugin_id="coding.lsp.default",
            plugin_version="1.0.0",
            package_content_digest="c" * 64,
            dependency_lock_digest="d" * 64,
            package_source_identity="embedded:coding.lsp.default",
        ),
    )
    service = managed.management
    service.recover(session_start=True)
    managed.instances.prepare_session_index()

    def fail(*args):
        raise OSError("before intent")

    with monkeypatch.context() as patch:
        patch.setattr(service, "_handoff_retirement", fail)
        with pytest.raises(OSError, match="before intent"):
            _toggle(managed, base, "disable")
    _toggle(managed, other, "disable")
    [terminal] = service.recover(session_start=True)
    assert terminal.result.transition.mutation.installation_key == base
    assert (
        managed.instances.pending_predecessor(base).instance_revision_ref
        == first.instance_revision_ref
    )
    first.close()


def test_management_append_source_changes_just_before_seal(managed, monkeypatch):
    first = acquire(managed, 1)
    service = managed.management
    service.recover(session_start=True)
    path = managed.layout.retirement_sets
    original = _lookup.JournalIndex.checkpoint
    raced = []

    def replace(index, *args, **kwargs):
        if index.paths[0] == service.operation_journal_path:
            raced.append(True)
            other = path.with_name("replacement")
            other.write_bytes(path.read_bytes())
            other.replace(path)
        return original(index, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "checkpoint", replace)
        _toggle(managed, managed.installation_key("coding.base"), "disable")
    assert raced == [True]
    with managed.instances._session_index() as index:
        assert not index.current
    with _lookup.journal_index(
        service.operation_journal_path.resolve(),
        managed.desired.path,
        managed.layout.retirement_intents,
        path,
        gate=service.gc_gate,
    ) as index:
        assert not index.current
    assert service.recover(session_start=True) == ()
    first.close()


@pytest.mark.parametrize("count", [0, 129])
def test_retirement_progress_leaves_first_new_session_indexed(
    managed, monkeypatch, count
):
    old = acquire(managed, 1)
    if count:
        group = tuple(receipts(i)[0] for i in range(count))
        old.prepare_owner_generations(group)
        old.publish_owner_generations(group)
        old.retire_owner_generations(group)
    old.close()
    managed.management.recover(session_start=True)
    _toggle(managed, old.installation_key, "disable")
    _toggle(managed, old.installation_key, "enable")
    live = acquire(managed, 2)
    assert live.instance_revision_ref != old.instance_revision_ref
    managed.reconcile_retirements()
    [finished] = managed.retirement_sets.snapshot().sets
    assert finished.state == "succeeded"
    assert len(finished.latest_outcomes) == count
    assert (
        managed.instances.snapshot().instance(old.instance_revision_ref).state
        == "RETIRED"
    )

    def forbidden(*args, **kwargs):
        pytest.fail("retirement triggered replay in first subsequent Session")

    with monkeypatch.context() as patch:
        patch.setattr(type(managed.management), "_load_and_replay_unlocked", forbidden)
        patch.setattr(type(managed.instances), "_load_sources", forbidden)
        patch.setattr(
            type(managed.retirement_sets), "_load_and_replay_unlocked", forbidden
        )
        patch.setattr(type(managed.owner_evidence), "_load_unlocked", forbidden)
        fresh = build_coding_plugin_lifecycle(managed.layout)
        try:
            cycle(fresh, 500)
            live.close()
        finally:
            fresh.release_owned_process_startup_lease()


def test_first_session_after_switch_avoids_control_and_holder_scans(
    managed, monkeypatch
):
    leases = [acquire(managed, i) for i in range(12)]
    key = leases[0].installation_key
    _toggle(managed, key, "disable")
    _toggle(managed, key, "enable")
    runtime = managed.instances
    read = _lookup.JournalIndex.get

    def point(index, kind, name):
        if kind in {"member", "control"}:
            pytest.fail("new activation enumerated holders or control history")
        return read(index, kind, name)

    def forbidden(*args):
        pytest.fail("new activation loaded global management evidence")

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "get", point)
        patch.setattr(runtime, "_load_sources", forbidden)
        patch.setattr(runtime, "_controls", forbidden)
        patch.setattr(runtime, "_load_epoch_records_unlocked", forbidden)
        current = acquire(managed, 20)
        current.close()
    before = runtime.snapshot()
    old = before.instance(leases[0].instance_revision_ref)
    assert old.state == "DRAINING" and old.open_lease_count == 13
    assert before.instance(current.instance_revision_ref).state == "ACTIVE"
    for lease in leases:
        lease.close()
    managed.reconcile_retirements()
    assert runtime.snapshot().instance(old.instance_revision_ref).state == "RETIRED"


def test_retirement_progress_interrupted_after_first_batch(managed, monkeypatch):
    from loushang.harness.plugin_management.state import retirement_sets

    lease = acquire(managed, 1)
    group = tuple(receipts(i)[0] for i in range(129))
    lease.prepare_owner_generations(group)
    lease.publish_owner_generations(group)
    lease.retire_owner_generations(group)
    lease.close()
    managed.management.recover(session_start=True)
    _toggle(managed, lease.installation_key, "disable")
    original = retirement_sets.append_jsonl_records
    writes = []

    def interrupt(path, records, **kwargs):
        writes.append(len(records))
        if len(writes) == 2:
            raise OSError("interrupted second batch")
        return original(path, records, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(retirement_sets, "append_jsonl_records", interrupt)
        with pytest.raises(OSError, match="interrupted second batch"):
            managed.reconcile_retirements()
    assert writes == [128, 1]
    [partial] = managed.retirement_sets.snapshot().sets
    assert partial.state == "retiring" and len(partial.latest_outcomes) == 128
    assert (
        managed.instances.snapshot().instance(lease.instance_revision_ref).state
        == "DRAINING"
    )
    replay = managed.management._load_and_replay_unlocked
    observed = []

    def check():
        observed.append(True)
        return replay()

    with monkeypatch.context() as patch:
        patch.setattr(managed.management, "_load_and_replay_unlocked", check)
        managed.management.recover(session_start=True)
    assert observed == [True]
    fresh = build_coding_plugin_lifecycle(managed.layout)
    try:
        with monkeypatch.context() as patch:
            patch.setattr(retirement_sets, "append_jsonl_records", interrupt)
            fresh.reconcile_retirements()
            fresh.reconcile_retirements()
        assert writes == [128, 1, 1]
        [complete] = fresh.retirement_sets.snapshot().sets
        assert complete.state == "succeeded" and len(complete.latest_outcomes) == 129
        assert (
            fresh.instances.snapshot().instance(lease.instance_revision_ref).state
            == "RETIRED"
        )
    finally:
        fresh.release_owned_process_startup_lease()


def test_first_session_after_switch_needs_exact_opened_set(managed):
    old = acquire(managed, 1)
    _toggle(managed, old.installation_key, "disable")
    _toggle(managed, old.installation_key, "enable")
    path = managed.layout.retirement_sets
    original = path.read_bytes()
    prior = managed.instances.path.read_bytes()
    path.write_bytes(b"")
    with pytest.raises(RuntimeError, match="ACTIVE revision"):
        acquire(managed, 2)
    assert managed.instances.path.read_bytes() == prior
    path.write_bytes(original)
    current = acquire(managed, 2)
    assert current.instance_revision_ref != old.instance_revision_ref
    current.close()
    old.close()


@pytest.mark.parametrize("kind", ["activated", "activation-id", "active-installation"])
def test_migration_rejects_missing_activation_rows(managed, monkeypatch, kind):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from _session_migration import verify_migration

    cycle(managed, 1)
    with managed.instances._session_index() as index:
        assert (
            index.db.execute("DELETE FROM entries WHERE kind=?", (kind,)).rowcount == 1
        )
        index.checkpoint(index.revision)
    with pytest.raises(RuntimeError, match=kind):
        verify_migration(managed)


def test_concurrent_first_activation_does_not_read_the_winners_holders(
    managed, monkeypatch
):
    from loushang.harness.journal import _lookup

    previous = acquire(managed, 1)
    _toggle(managed, previous.installation_key, "disable")
    _toggle(managed, previous.installation_key, "enable")
    runtime = managed.instances
    original = runtime.session_admission_hint
    winners = []
    read = _lookup.JournalIndex.get

    def stale_hint(*args, **kwargs):
        result = original(*args, **kwargs)
        assert result == (False, ())
        monkeypatch.setattr(runtime, "session_admission_hint", original)
        winners.extend(acquire(managed, i) for i in range(2, 14))
        return result

    def point(index, kind, name):
        if kind in {"member", "control"}:
            pytest.fail("concurrent activation read holder or control history")
        return read(index, kind, name)

    with monkeypatch.context() as patch:
        patch.setattr(runtime, "session_admission_hint", stale_hint)
        patch.setattr(_lookup.JournalIndex, "get", point)
        last = acquire(managed, 14)
    ref = last.instance_revision_ref
    assert len(winners) == 12 and all(
        item.instance_revision_ref == ref for item in winners
    )
    assert ref != previous.instance_revision_ref
    assert runtime.snapshot().instance(ref).open_lease_count == 14
    for lease in [previous, last, *winners]:
        lease.close()


def test_maintenance_defers_many_live_generations_in_one_pass(managed, monkeypatch):
    live = [acquire(managed, 1)]
    key = live[0].installation_key
    for i in range(2, 8):
        _toggle(managed, key, "disable")
        _toggle(managed, key, "enable")
        live.append(acquire(managed, i))
    runtime = managed.instances
    reads = {"runtime": 0, "sets": 0}

    def count(obj, name):
        snapshot = obj.snapshot

        def observed():
            reads[name] += 1
            return snapshot()

        patch.setattr(obj, "snapshot", observed)

    with monkeypatch.context() as patch:
        count(runtime, "runtime")
        count(managed.retirement_sets, "sets")
        managed.reconcile_retirements()
    assert reads["runtime"] <= 2 and reads["sets"] <= 3, reads
    assert all(item.plan is None for item in managed.retirement_sets.snapshot().sets)
    released = live.pop(2)
    released.close()
    managed.reconcile_retirements()
    inventory = runtime.snapshot()
    assert inventory.instance(released.instance_revision_ref).state == "RETIRED"
    assert all(
        inventory.instance(item.instance_revision_ref).state == "DRAINING"
        for item in live[:-1]
    )
    assert inventory.instance(live[-1].instance_revision_ref).state == "ACTIVE"
    for lease in live:
        lease.close()


def test_offline_retirement_page_resumes_after_handoff(managed, monkeypatch, tmp_path):
    import argparse

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from maintain_session_lifecycle import continuing_sweep, reconcile_page

    from loushang.harness.journal import journal_file_lock
    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )

    state = tmp_path / "maintenance.sqlite"
    key = managed.installation_key("coding.base")
    leases = {}
    for i in range(4):
        lease = acquire(managed, i)
        leases[lease.instance_revision_ref] = lease
        _toggle(managed, key, "disable")
        _toggle(managed, key, "enable")
    newest = acquire(managed, 5)
    ledger = PluginRetirementIntentLedger(managed.layout.retirement_intents)
    assert ledger.prepare_intent_index() == 4
    first, second, third, fourth = ledger.intent_page()
    for intent in (first, third, fourth):
        leases[intent.instance_revision_ref].close()

    def run(limit=1):
        return reconcile_page(managed, state, limit=limit, budget_ms=60000)

    def status():
        return continuing_sweep(state, argparse.Namespace(status=True), managed.layout)[
            "retirement_pass"
        ]

    with journal_file_lock(managed.layout.coordination_lock, "exclusive"):
        assert run()["stopped"] == "busy"
    assert status()["next"] is None
    advance = type(managed).reconcile_retirement

    def interrupt(self, intent, **kwargs):
        result = advance(self, intent, **kwargs)
        if intent == third:
            raise OSError("handoff before cursor")
        return result

    with monkeypatch.context() as patch:
        patch.setattr(type(managed), "reconcile_retirement", interrupt)
        with pytest.raises(OSError, match="handoff before cursor"):
            run(4)
    assert status()["next"] == second.retirement_id
    assert status()["waiting"] == 1
    assert status()["waiting_by_reason"] == {"held": 1}
    prior = managed.instances.snapshot()
    for intent in (first, third):
        assert prior.instance(intent.instance_revision_ref).state == "RETIRED"
    assert prior.instance(fourth.instance_revision_ref).state == "DRAINING"

    def forbidden(*args):
        pytest.fail("completed or held intent read a full snapshot")

    with monkeypatch.context() as patch:
        patch.setattr(managed.instances, "snapshot", forbidden)
        assert run()["next"] == third.retirement_id
    assert managed.instances.snapshot() == prior
    assert run()["stopped"] == "pass_complete"
    assert status()["completed_passes"] == 1
    with monkeypatch.context() as patch:
        patch.setattr(managed.instances, "snapshot", forbidden)
        assert run(4)["waiting"] == 1
    leases[second.instance_revision_ref].close()
    assert run(4)["waiting"] == 0
    assert status()["completed_passes"] == 3
    assert status()["oldest_wait_seconds"] is None
    final = managed.instances.snapshot()
    assert all(final.instance(ref).state == "RETIRED" for ref in leases)
    assert final.instance(newest.instance_revision_ref).state == "ACTIVE"
    newest.close()


def test_retirement_page_honors_accepted_revoke_of_held_revision(managed):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )

    held = acquire(managed, 1)
    key = held.installation_key
    _toggle(managed, key, "disable")
    _toggle(managed, key, "enable")
    current = acquire(managed, 2)
    [intent] = managed.management_retirement_intents()
    assert managed.reconcile_retirement(intent)
    managed.security._accept(
        (
            PluginInstanceRevocationV1.create(
                installation_key=key,
                instance_revision_ref=held.instance_revision_ref,
                operation_id="revoke",
                idempotency_key="revoke-request",
                authority_reference="security:admin",
                reason_code="source_revoked",
            ),
        )
    )
    assert not managed.reconcile_retirement(intent)
    runtime = managed.instances.snapshot()
    assert runtime.instance(held.instance_revision_ref).state == "REVOKING"
    assert runtime.instance(current.instance_revision_ref).state == "ACTIVE"
    assert managed.retirement_sets.snapshot().sets[0].plan is None
    held.close()
    current.close()


def test_retirement_page_rejects_mismatched_cursor_key(managed):
    from loushang.harness.journal._lookup import journal_index
    from loushang.harness.plugin_management.retirement import (
        PluginRetirementError,
        PluginRetirementIntentLedger,
    )

    _toggle(managed, managed.installation_key("coding.base"), "disable")
    ledger = PluginRetirementIntentLedger(managed.layout.retirement_intents)
    assert ledger.prepare_intent_index() == 1
    with journal_index(ledger.path.resolve()) as index:
        index.db.execute("UPDATE entries SET key='wrong' WHERE kind='intent'")
        index.checkpoint(index.revision)
    with pytest.raises(PluginRetirementError, match="Inconsistent retirement intent"):
        ledger.intent_page()


def test_offline_retirement_budget_skips_unused_revisions(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    import maintain_session_lifecycle as maintenance
    from _session_pending import pending_fixture

    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )

    layout = pending_fixture(tmp_path, 1000)
    lifecycle = build_coding_plugin_lifecycle(layout)
    try:
        ledger = PluginRetirementIntentLedger(layout.retirement_intents)
        assert ledger.prepare_intent_index() == 1000
        expected = ledger.intent_page(limit=9)
        state = tmp_path / "maintenance.sqlite"
        visited = []
        original = type(lifecycle).reconcile_retirement

        def observe(self, intent, **kwargs):
            visited.append(intent)
            return original(self, intent, **kwargs)

        def forbidden(*args):
            pytest.fail("unused revisions triggered a full replay or handoff")

        monkeypatch.setattr(type(lifecycle), "reconcile_retirement", observe)
        monkeypatch.setattr(lifecycle.instances, "snapshot", forbidden)
        monkeypatch.setattr(lifecycle.instances, "_load_sources", forbidden)
        monkeypatch.setattr(PluginRetirementIntentLedger, "snapshot", forbidden)
        monkeypatch.setattr(lifecycle.retirement_sets, "snapshot", forbidden)
        monkeypatch.setattr(maintenance, "monotonic", lambda: len(visited))
        first = maintenance.reconcile_page(lifecycle, state, limit=64, budget_ms=3000)
        assert first["stopped"] == "deadline"
        assert first["examined"] == 3 and first["next"] == expected[2].retirement_id
        second = maintenance.reconcile_page(lifecycle, state, limit=6, budget_ms=60000)
        assert second["stopped"] == "limit"
        assert second["examined"] == 6 and second["next"] == expected[8].retirement_id
        assert second["waiting"] == 0 and tuple(visited) == expected
    finally:
        lifecycle.release_owned_process_startup_lease()


@pytest.mark.parametrize(
    "action", ["foreground", "replace", "replace_intent", "revoke", "interrupt", "busy"]
)
def test_offline_retirement_yields_between_exact_batches(managed, monkeypatch, action):
    from contextlib import ExitStack, contextmanager

    from loushang.harness.journal import (
        DURABLE_LOCKED_JOURNAL,
        JournalLockUnavailable,
        journal_file_lock,
    )
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )
    from loushang.harness.plugin_management.state import retirement_sets

    old = acquire(managed, 1)
    group = tuple(receipts(i)[0] for i in range(257))
    old.prepare_owner_generations(group)
    old.publish_owner_generations(group)
    old.retire_owner_generations(group)
    old.close()
    _toggle(managed, old.installation_key, "disable")
    _toggle(managed, old.installation_key, "enable")
    new = acquire(managed, 2)
    [intent] = managed.management_retirement_intents()
    managed.management.recover(session_start=True)
    advance = managed.management.retirement_progress
    append = retirement_sets.append_jsonl_records
    batches = []
    yielded = []
    path = managed.retirement_sets.path
    contender = ExitStack()

    if action == "foreground":
        load = managed.retirement_sets._load_and_replay_unlocked

        def outside_coordination():
            with journal_file_lock(
                managed.layout.coordination_lock, "exclusive", blocking=False
            ):
                pass
            return load()

        monkeypatch.setattr(
            managed.retirement_sets, "_load_and_replay_unlocked", outside_coordination
        )

    def observe(path, records, **kwargs):
        batches.append(len(records))
        return append(path, records, **kwargs)

    @contextmanager
    def between(*args, **kwargs):
        with advance(*args, **kwargs):
            yield
        if not batches or len(yielded) == len(batches):
            return
        with (
            journal_file_lock(
                managed.layout.coordination_lock, "exclusive", blocking=False
            ),
            journal_file_lock(
                path,
                "exclusive",
                blocking=False,
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            ),
        ):
            yielded.append(batches[-1])
        if action == "foreground":

            def forbidden(*args):
                pytest.fail("foreground Session replayed retirement history")

            with monkeypatch.context() as patch:
                patch.setattr(managed.instances, "_load_sources", forbidden)
                patch.setattr(
                    managed.management, "_load_and_replay_unlocked", forbidden
                )
                managed.management.recover(session_start=True)
                cycle(managed, 400 + len(yielded))
        elif len(yielded) == 1:
            if action == "interrupt":
                raise OSError("stop after first checkpoint")
            if action == "busy":
                contender.enter_context(
                    journal_file_lock(
                        managed.management.operation_journal_path,
                        "exclusive",
                        blocking=False,
                        lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                    )
                )
            if action.startswith("replace"):
                source = (
                    path if action == "replace" else managed.layout.retirement_intents
                )
                replacement = source.with_suffix(".replacement")
                replacement.write_bytes(source.read_bytes())
                replacement.replace(source)
            if action == "revoke":
                managed.security._accept(
                    (
                        PluginInstanceRevocationV1.create(
                            installation_key=old.installation_key,
                            instance_revision_ref=old.instance_revision_ref,
                            operation_id="revoke",
                            idempotency_key="revoke-request",
                            authority_reference="security:admin",
                            reason_code="source_revoked",
                        ),
                    )
                )

    monkeypatch.setattr(retirement_sets, "append_jsonl_records", observe)
    monkeypatch.setattr(managed.management, "retirement_progress", between)
    if action in {"replace", "replace_intent", "interrupt", "busy"}:
        error = {"interrupt": OSError, "busy": JournalLockUnavailable}.get(
            action, retirement_sets.PluginRetirementSetError
        )
        with (
            contender,
            pytest.raises(
                error,
                match="changed between batches|first checkpoint|lock is unavailable",
            ),
        ):
            managed.reconcile_retirement(intent)
        assert batches == [128]
        assert (
            managed.instances.snapshot().instance(old.instance_revision_ref).state
            == "DRAINING"
        )
        managed.instances.prepare_session_index()
    assert not managed.reconcile_retirement(intent)
    assert batches == yielded == [128, 128, 1]
    final = managed.instances.snapshot()
    target = final.instance(old.instance_revision_ref)
    if action == "revoke":
        assert target.state == "REVOKING"
        assert target.open_family_ids == (
            target.activation.direct_host_family.family_id,
        )
    else:
        assert target.state == "RETIRED"
    assert final.instance(new.instance_revision_ref).state == "ACTIVE"
    assert len(managed.retirement_sets.snapshot().sets[0].latest_outcomes) == 257
    new.close()


@pytest.mark.parametrize("journal", ["retirement_sets", "retirement_intents"])
def test_handoff_rejects_changed_inventory_before_release(
    managed, monkeypatch, journal
):
    from loushang.harness.plugin_management.retirement_sets import (
        PluginRetirementSetError,
    )

    old = acquire(managed, 1)
    old.close()
    _toggle(managed, old.installation_key, "disable")
    [intent] = managed.management_retirement_intents()
    original = type(managed)._complete_ready_retirement

    def replace(self, intent):
        path = getattr(managed.layout, journal)
        other = path.with_suffix(".new")
        other.write_bytes(path.read_bytes())
        other.replace(path)
        original(self, intent)

    with monkeypatch.context() as patch:
        patch.setattr(type(managed), "_complete_ready_retirement", replace)
        with pytest.raises(PluginRetirementSetError, match="changed during handoff"):
            managed.reconcile_retirement(intent)
    subject = managed.instances.snapshot().instance(old.instance_revision_ref)
    assert subject.state == "DRAINING"
    assert subject.open_family_ids == (subject.activation.direct_host_family.family_id,)
    assert not managed.reconcile_retirement(intent)
    assert (
        managed.instances.snapshot().instance(old.instance_revision_ref).state
        == "RETIRED"
    )


def test_directory_known_truncation_skips_base_and_updates(cost_directory, monkeypatch):
    from loushang.harness.conversation.indexes.json_file import JsonConversationIndex
    from loushang.harness.transcript import directory

    budget = directory.SessionDiscoveryReadBudget(remaining_candidates=3)
    monkeypatch.setattr(directory, "SessionDiscoveryReadBudget", lambda: budget)

    def forbidden(*args, **kwargs):
        pytest.fail("known truncated discovery read the complete projection cache")

    monkeypatch.setattr(JsonConversationIndex, "_read_state", forbidden)
    first = cost_directory.try_query_session_index_page(limit=2)
    assert first.bounded_fallback and first.index_state == "stale"
    assert budget.truncated and budget.remaining_candidates == 0
    assert len(first.items) == 2 and first.has_more
    assert any(issue.code == "discovery_truncated" for issue in first.discovery_issues)


def test_directory_rejects_index_change_during_preflight(cost_directory, monkeypatch):
    from loushang.harness.transcript import session_catalog

    original = session_catalog.AgentTranscriptSessionCatalog._scan_local_authority

    def replace(catalog, budget):
        rows = original(catalog, budget)
        path = catalog.index_path
        other = path.with_suffix(".replacement")
        other.write_bytes(path.read_bytes())
        other.replace(path)
        return rows

    monkeypatch.setattr(
        session_catalog.AgentTranscriptSessionCatalog, "_scan_local_authority", replace
    )
    page = cost_directory.try_query_session_index_page(limit=2)
    assert page.bounded_fallback and page.index_state == "stale"
    assert len(page.items) == 2


def test_oversize_fold_preserves_readable_index_and_updates(tmp_path, monkeypatch):
    import asyncio

    from loushang.harness.conversation import (
        ConversationKey,
        ConversationLocator,
        FunctionalProjectionCodec,
        IndexedProjection,
        JsonConversationIndex,
    )
    from loushang.harness.conversation.indexes import json_file

    path = tmp_path / "base"
    source = tmp_path / "session.jsonl"
    source.write_bytes(b"session")
    index = JsonConversationIndex(
        path,
        version=1,
        staged_updates=True,
        codec=FunctionalProjectionCodec(
            encoder=lambda value: {"text": value}, decoder=lambda data: data["text"]
        ),
        query_items=lambda _, items: tuple(items),
    )
    locator = ConversationLocator("local", ConversationKey("root", "session"))
    first = IndexedProjection(locator, 1, "a")
    second = IndexedProjection(locator, 2, "消息" * 100)
    asyncio.run(index.replace((first,)))
    assert index.stage_local(
        second,
        source=source,
        fingerprint=json_file.file_status_fingerprint(source.stat()),
    )
    base = path.read_bytes()
    updates = index._updates_path.read_bytes()
    monkeypatch.setattr(
        json_file, "_MAX_CONVERSATION_INDEX_BYTES", max(len(base), len(updates))
    )
    with pytest.raises(ValueError, match="bounded cache size"):
        asyncio.run(index.replace((second,)))
    assert path.read_bytes() == base and index._updates_path.read_bytes() == updates
    assert asyncio.run(index.get(locator)) == second


@pytest.fixture
def large_id_directory(indexed_home_directory, monkeypatch):
    from loushang.harness.transcript import _id_lookup, jsonl_file

    monkeypatch.setattr(jsonl_file, "_MAX_DISCOVERY_CANDIDATES", 4)
    monkeypatch.setattr(_id_lookup, "_MAX", 4)
    root = indexed_home_directory
    runtime = _reference_runtime(root)
    with pytest.raises(ValueError, match="discovery was truncated"):
        runtime.resolve_discovered_session_file("row-7")
    assert runtime.session_catalog.rebuild_large_id_index() == 8
    return root


@pytest.mark.skipif(os.name != "posix", reason="Private POSIX ID hints")
def test_directory_large_id_conflicts_and_tombstones(large_id_directory, monkeypatch):
    from loushang.harness.transcript import session_catalog

    root = large_id_directory
    target = root / "row-7.jsonl"
    original = session_catalog.load_agent_transcript_header
    opened = []

    def track(path, **kwargs):
        opened.append(path)
        return original(path, **kwargs)

    monkeypatch.setattr(session_catalog, "load_agent_transcript_header", track)
    runtime = _reference_runtime(root)
    assert runtime.resolve_discovered_session_file("row-7") == target
    assert opened == [target]
    with pytest.raises(ValueError, match="discovery was truncated"):
        runtime.resolve_discovered_session_file("row-")
    assert opened == [target]
    changed = root / "row-1.jsonl"
    before = changed.stat()
    changed.write_bytes(target.read_bytes().replace(b"/workspace", b"/different"))
    os.utime(changed, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert changed.stat().st_size == before.st_size
    with pytest.raises(ValueError, match="Ambiguous"):
        runtime.resolve_discovered_session_file("row-7")
    alias = root / "new-name.jsonl"
    changed.rename(alias)
    with pytest.raises(ValueError, match="Ambiguous"):
        _reference_runtime(root).resolve_discovered_session_file("row-7")
    alias.unlink()
    moved = root / "arbitrary.jsonl"
    target.rename(moved)
    assert runtime.resolve_discovered_session_file("row-7") == moved
    receipt = runtime.session_catalog.tombstone_path("row-7")
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_bytes(b"broken")
    with pytest.raises(FileNotFoundError):
        runtime.resolve_discovered_session_file("row-7")


@pytest.mark.skipif(os.name != "posix", reason="Private POSIX ID hints")
@pytest.mark.parametrize("failure", ["row", "vector", "unsafe", "overrun", "mutation"])
def test_directory_large_id_refuses_incomplete_verification(
    large_id_directory, monkeypatch, failure
):
    from loushang.harness.transcript import _id_lookup, session_catalog

    root = large_id_directory
    hint = _id_lookup._target(root, create=False).with_suffix(".large")
    if failure in ("vector", "row"):
        data = bytearray(hint.read_bytes())
        data[_id_lookup._HEADER if failure == "vector" else -1] ^= 1
        hint.write_bytes(data)
    elif failure == "unsafe":
        hint.chmod(0o644)
    elif failure == "overrun":
        monkeypatch.setattr(_id_lookup, "_MAX_ENTRIES", 8)
        (root / "new.jsonl").touch()
    else:
        original = _id_lookup._token

        def change(path, fingerprint):
            (root / "new.jsonl").touch()
            return original(path, fingerprint)

        monkeypatch.setattr(_id_lookup, "_token", change)
    monkeypatch.setattr(
        session_catalog,
        "load_agent_transcript_header",
        lambda *a, **kw: pytest.fail("read from incomplete set"),
    )
    with pytest.raises(ValueError, match="discovery was truncated"):
        _reference_runtime(root).resolve_discovered_session_file("row-7")


@pytest.mark.skipif(os.name != "posix", reason="Private POSIX ID hints")
def test_directory_large_id_invalid_header_preserves_generation(large_id_directory):
    from loushang.harness.transcript import _id_lookup

    root = large_id_directory
    hint = _id_lookup._target(root, create=False).with_suffix(".large")
    before = hint.read_bytes()
    (root / "row-1.jsonl").write_bytes(b"broken")
    runtime = _reference_runtime(root)
    with pytest.raises(ValueError):
        runtime.session_catalog.rebuild_large_id_index()
    assert hint.read_bytes() == before
    assert runtime.resolve_discovered_session_file("row-7") == root / "row-7.jsonl"


@pytest.mark.parametrize("journal", ["instance", "owner"])
@pytest.mark.parametrize("ending", [b"\n", b"\r\n"])
def test_checkpoint_import_partial_suffix_keeps_validated_pages(
    managed, monkeypatch, journal, ending
):
    cycle(managed, 1)
    cycle(managed, 2)
    ledger = managed.owner_evidence if journal == "owner" else managed.instances
    path = ledger.path
    expected = path.read_bytes().replace(b"\n", ending)
    path.write_bytes(expected + b'{"unfinished":')
    count = expected.count(b"\n")
    full_reader = (
        "_load_unlocked" if journal == "owner" else "_load_epoch_records_unlocked"
    )
    with monkeypatch.context() as patch:
        patch.setattr(
            ledger, full_reader, lambda: pytest.fail("replayed the committed prefix")
        )
        for _ in range(count * 3 + 4):
            done, revision = ledger.prepare_index_page(budget_bytes=1)
            if done:
                break
        assert done and revision == count
        assert path.read_bytes() == expected
        with (
            _lookup.journal_index(path)
            if journal == "owner"
            else ledger._session_index()
        ) as index:
            assert index.current
            with path.open("rb") as stream:
                assert _lookup._hash_page(
                    stream, 0, bytes(32), len(expected), None
                ) == (
                    len(expected),
                    index.committed_digest,
                )
        with path.open("ab") as stream:
            stream.write(b" \r\n")
        assert ledger.prepare_session_index() == count
    cycle(managed, 3)
    assert managed.instances.snapshot().journal_revision == 7
    assert len(managed.owner_evidence._load_unlocked()) == 9


@pytest.mark.parametrize("journal", ["owner", "instance"])
@pytest.mark.parametrize("fault", ["strict", "corrupt", "fsync", "replace", "after"])
def test_checkpoint_import_repair_failure_preserves_authority(
    managed, monkeypatch, journal, fault
):
    from dataclasses import replace

    cycle(managed, 1)
    ledger = managed.owner_evidence if journal == "owner" else managed.instances
    path = ledger.path
    valid = path.read_bytes()
    torn = valid + b'{"pending":'
    if fault == "corrupt":
        torn = b"!" + torn[1:]
    path.write_bytes(torn)
    expected = torn
    with monkeypatch.context() as patch:
        if fault == "strict":
            patch.setattr(
                ledger,
                "_load_policy",
                replace(ledger._load_policy, partial_tail="raise"),
            )
        if fault in ("fsync", "replace"):
            synced = os.fsync
            interrupted = False

            def interrupt(fd):
                nonlocal interrupted
                if not interrupted and os.fstat(fd).st_size == len(valid):
                    interrupted = True
                    if fault == "fsync":
                        raise OSError("disk full")
                    fresh = path.with_suffix(".new")
                    fresh.write_bytes(valid)
                    fresh.replace(path)
                return synced(fd)

            patch.setattr(os, "fsync", interrupt)
            if fault == "replace":
                expected = valid
        if fault == "after":

            def interrupt_publication(*args):
                raise OSError("directory sync failed")

            patch.setattr(_lookup, "_sync_parent_directory", interrupt_publication)
            expected = valid
        with pytest.raises((RuntimeError, OSError)):
            ledger.prepare_session_index()
        if fault in ("fsync", "replace"):
            assert interrupted
    assert path.read_bytes() == expected
    with (
        _lookup.journal_index(path) if journal == "owner" else ledger._session_index()
    ) as index:
        assert not index.current
    if fault != "corrupt":
        assert ledger.prepare_session_index() == 3
        assert path.read_bytes() == valid


@pytest.fixture
def drain_bridge(monkeypatch):
    if not sys.platform.startswith("linux"):
        pytest.skip("Linux legacy admission")
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    import _session_migration

    return _session_migration


def test_writer_drain_rehearsal_cannot_outlive_window(managed, drain_bridge):
    cycle(managed, 1)
    layout = managed.layout
    with pytest.raises(RuntimeError, match="registrations are still active"):
        drain_bridge.rehearse_writer_drain(layout)
    managed.release_owned_process_startup_lease()
    report = drain_bridge.rehearse_writer_drain(layout)
    assert report["authority"] == "legacy-jsonl"
    assert report["launch_barrier_released"]
    assert not report["cutover"] and not report["permanent_exclusion"]
    assert report["drained_journals"] == 10
    assert report["locked_paths"] == 14
    other = build_coding_plugin_lifecycle(layout, startup_id="resumed")
    try:
        cycle(other, 2)
    finally:
        other.release_owned_process_startup_lease()
    assert drain_bridge.rehearse_writer_drain(layout)["owner_revision"] == 6


def test_writer_drain_preindex_binary_restarts(
    managed, tmp_path, monkeypatch, drain_bridge
):
    import subprocess
    from contextlib import contextmanager

    from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
        PackageEpochFenceRequestV1,
    )

    _extract_old_writer(tmp_path)
    cycle(managed, 1)
    layout = managed.layout
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )

    key = managed.installation_key("coding.base")
    ref = managed.desired.snapshot().installation(key).selection.instance_revision_ref
    revocation = PluginInstanceRevocationV1.create(
        installation_key=key,
        instance_revision_ref=ref,
        operation_id="legacy-test",
        idempotency_key="legacy-test-request",
        authority_reference="security:admin",
        reason_code="source_revoked",
    )
    journals = drain_bridge.journal_sources(managed)
    managed.release_owned_process_startup_lease()
    script = (
        _OLD_SETUP
        + """
try:
    host = coding.build_coding_plugin_lifecycle(layout)
except RuntimeError as exc:
    print(exc.code, flush=True)
else:
    assert not hasattr(host.instances, 'prepare_index_page')
    print('active', flush=True)
    if sys.argv[1] == 'wait':
        assert input() == 'exit'
    host.release_owned_process_startup_lease()
"""
    )
    command = [sys.executable, "-I", "-B", "-c", script]

    def admission():
        return subprocess.run(
            [*command, "launch"],
            cwd=tmp_path,
            check=True,
            timeout=90,
            text=True,
            capture_output=True,
        ).stdout.strip()

    with subprocess.Popen(
        [*command, "wait"],
        cwd=tmp_path,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as legacy:
        try:
            assert legacy.stdout.readline().strip() == "active"
            with pytest.raises(RuntimeError, match="registrations are still active"):
                drain_bridge.rehearse_writer_drain(layout)
            legacy.communicate("exit\n", timeout=60)
            assert legacy.returncode == 0
        finally:
            if legacy.poll() is None:
                legacy.kill()

    before = [drain_bridge._identity(path) for path in journals]
    drain = drain_bridge._drained_sources

    @contextmanager
    def launch_during_drain(*args):
        with drain(*args) as count:
            assert admission() == "package_pre_fence_launch_busy"
            yield count

    with monkeypatch.context() as patch:
        patch.setattr(drain_bridge, "_drained_sources", launch_during_drain)
        assert not drain_bridge.rehearse_writer_drain(layout)["cutover"]
    assert admission() == "active"

    # A synthetic Product fence in a disposable store tests the old admission
    # check in isolation. No migration tool ever publishes this fixture.
    epoch = drain_bridge.resolve_coding_package_epoch_layout(layout)
    fence = drain_bridge.PackageEpochFenceJournal(epoch.control_root / "epoch.jsonl")
    fence.publish(
        PackageEpochFenceRequestV1.create(
            store_id=epoch.store_id,
            prior_fence=None,
            legacy_root_identity="1" * 64,
            fenced_root_identity="2" * 64,
            namespace_id="3" * 64,
            minimum_runtime_version="1.0.0",
            minimum_runtime_protocol_epoch=1,
            quiescence_receipt_id="4" * 64,
            snapshot_receipt_id="5" * 64,
            root_switch_receipt_id="6" * 64,
        )
    )
    assert admission() == "package_runtime_epoch_unsupported"
    with pytest.raises(RuntimeError, match="Product fence present"):
        drain_bridge.rehearse_writer_drain(layout)
    assert [drain_bridge._identity(path) for path in journals] == before

    # Negative control: a low-level old ledger has no startup registration.
    # The Product epoch alone must never be reported as global exclusion.
    direct = (
        _OLD_SETUP
        + """
import json
from loushang.harness.plugin_management.security_acceptance import PluginInstanceSecurityRetirementJournal
ledger = PluginInstanceSecurityRetirementJournal.for_instance_runtime(layout.instance_runtime)
ledger._accept((PluginInstanceRevocationV1.from_dict(json.loads(sys.argv[1])),))
"""
    )
    subprocess.run(
        [sys.executable, "-I", "-B", "-c", direct, json.dumps(revocation.to_dict())],
        cwd=tmp_path,
        check=True,
        timeout=90,
    )
    assert managed.security.blocks_acquisition((ref,))


@pytest.mark.parametrize(
    "fault", ["source", "lock", "busy", "unknown", "fence", "owner"]
)
def test_writer_drain_refuses_unstable_handoff(
    managed, monkeypatch, drain_bridge, fault
):
    from contextlib import contextmanager, nullcontext

    from loushang.harness.journal import JournalLockUnavailable, journal_file_lock

    cycle(managed, 1)
    layout = managed.layout
    if fault == "owner":
        lease = acquire(managed, 2)
        lease.prepare_owner_generations(receipts(2))
    managed.release_owned_process_startup_lease()
    drain = drain_bridge._drained_sources
    path = layout.owner_generation_evidence

    @contextmanager
    def inject(*args):
        if fault == "source":
            with path.open("ab") as stream:
                stream.write(b" \n")
        lock = (
            journal_file_lock(path, "exclusive") if fault == "busy" else nullcontext()
        )
        with lock, drain(*args) as count:
            if fault == "lock":
                replacement = path.with_suffix(".new")
                replacement.write_bytes(b"x")
                replacement.replace(path.with_suffix(".jsonl.lock"))
            elif fault == "unknown":
                (layout.root / "unknown-journal.jsonl").touch()
            elif fault == "fence":
                (args[1].control_root / "epoch.jsonl").touch()
            yield count

    monkeypatch.setattr(drain_bridge, "_drained_sources", inject)
    with pytest.raises((RuntimeError, ValueError, JournalLockUnavailable)) as caught:
        drain_bridge.rehearse_writer_drain(layout)
    if fault == "busy":
        assert isinstance(caught.value, JournalLockUnavailable)
    elif fault != "unknown":
        assert {
            "source": "Sources changed",
            "lock": "lock changed",
            "owner": "open_sessions",
            "fence": "Product fence present",
        }[fault] in str(caught.value)


@pytest.mark.parametrize("kind", ["independent", "owner_generation"])
def test_writer_drain_preserves_non_session_holders(managed, drain_bridge, kind):
    cycle(managed, 1)
    family = managed.instances.acquire_current_family(
        (managed.installation_key("coding.base"),),
        lease_kind=kind,
        operation_id="independent-holder",
        idempotency_key="independent-holder-request",
        holder_reference="retained:external",
    )
    managed.release_owned_process_startup_lease()
    with pytest.raises(RuntimeError, match="open_non_session_holders"):
        drain_bridge.rehearse_writer_drain(managed.layout)
    assert family in managed.instances.snapshot().open_families


def test_writer_drain_cli(tmp_path, monkeypatch, capsys, drain_bridge):
    import maintain_session_lifecycle as maintenance

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "project"
    workspace.mkdir()
    layout = maintenance.resolve_coding_plugin_lifecycle_state_layout(workspace)
    lifecycle = build_coding_plugin_lifecycle(layout)
    try:
        lifecycle.bootstrap_first_party_default(
            lifecycle.installation_key("coding.base"),
            package_revision_ref(
                plugin_id="coding.base",
                plugin_version="1.0.0",
                package_content_digest="a" * 64,
                dependency_lock_digest="b" * 64,
                package_source_identity="embedded:coding.base",
            ),
        )
        cycle(lifecycle, 1)
    finally:
        lifecycle.release_owned_process_startup_lease()

    monkeypatch.setattr(
        sys, "argv", ["maintain", "--workspace", str(workspace), "--rehearse-drain"]
    )
    maintenance.main()
    report = json.loads(capsys.readouterr().out)
    assert not report["cutover"] and report["locked_paths"] == 14
    control = drain_bridge.resolve_coding_package_epoch_layout(layout).control_root
    fence = control / "epoch.jsonl"
    assert not fence.exists()
    fence.write_bytes(b"unfinished")
    monkeypatch.setattr(
        maintenance,
        "build_coding_plugin_lifecycle",
        lambda *a: pytest.fail("opened legacy owner"),
    )
    for mode in ("--rehearse-drain", "--verify-migration", "--index", "--reconcile"):
        monkeypatch.setattr(
            sys, "argv", ["maintain", "--workspace", str(workspace), mode]
        )
        with pytest.raises(SystemExit):
            maintenance.main()
        assert "Product fence present" in capsys.readouterr().err
        assert fence.read_bytes() == b"unfinished"


def _exchange_drain_fixture(root, marker, tmp_path):
    import subprocess

    assert root.parent == marker.parent
    assert root.parent.resolve(strict=True).is_relative_to(
        tmp_path.resolve(strict=True)
    )
    exchange = """
import ctypes, os, sys
fd = os.open(sys.argv[1], os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
func = ctypes.CDLL(None, use_errno=True).renameat2
func.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
RENAME_EXCHANGE = 2
if func(fd, os.fsencode(sys.argv[2]), fd, os.fsencode(sys.argv[3]), RENAME_EXCHANGE):
    raise OSError(ctypes.get_errno(), "test exchange failed")
os.fsync(fd)
os._exit(17)
"""

    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            exchange,
            str(root.parent),
            root.name,
            marker.name,
        ],
        cwd=tmp_path,
        timeout=30,
    )
    assert result.returncode == 17


def test_writer_drain_isolates_old_path_after_interrupted_exchange(
    managed, tmp_path, drain_bridge
):
    """Linux-only experiment, restricted to the disposable fixture."""
    import subprocess

    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )

    _extract_old_writer(tmp_path)
    cycle(managed, 1)
    layout = managed.layout
    key = managed.installation_key("coding.base")
    ref = managed.desired.snapshot().installation(key).selection.instance_revision_ref
    revocation = PluginInstanceRevocationV1.create(
        installation_key=key,
        instance_revision_ref=ref,
        operation_id="test-isolation",
        idempotency_key="test-isolation-request",
        authority_reference="security:admin",
        reason_code="source_revoked",
    )
    managed.release_owned_process_startup_lease()
    assert not drain_bridge.rehearse_writer_drain(layout)["cutover"]
    root = layout.root
    assert root.resolve(strict=True).is_relative_to(tmp_path.resolve(strict=True))
    marker = root.with_name("detached-test-store")
    marker.write_bytes(b"offline fixture")
    sources = drain_bridge.journal_sources(managed)
    before = [drain_bridge._identity(path) for path in sources]

    def swap():
        _exchange_drain_fixture(root, marker, tmp_path)

    script = (
        _OLD_SETUP
        + """
import json
from loushang.harness.plugin_management.security_acceptance import PluginInstanceSecurityRetirementJournal
ledger = PluginInstanceSecurityRetirementJournal.for_instance_runtime(layout.instance_runtime)
revocation = PluginInstanceRevocationV1.from_dict(json.loads(sys.argv[1]))
if sys.argv[2] == 'hold':
    print('ready', flush=True)
    assert input() == 'proceed'
try:
    ledger._accept((revocation,))
except NotADirectoryError:
    print('isolated', flush=True)
else:
    print('written', flush=True)
"""
    )
    command = [
        sys.executable,
        "-I",
        "-B",
        "-c",
        script,
        json.dumps(revocation.to_dict()),
    ]
    with subprocess.Popen(
        [*command, "hold"],
        cwd=tmp_path,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as old:
        try:
            assert old.stdout.readline().strip() == "ready"
            swap()
            assert root.read_bytes() == b"offline fixture"
            output, _ = old.communicate("proceed\n", timeout=90)
            assert old.returncode == 0 and output.strip() == "isolated"
        finally:
            if old.poll() is None:
                old.kill()

    def restart():
        return subprocess.run(
            [*command, "restart"],
            cwd=tmp_path,
            check=True,
            capture_output=True,
            text=True,
            timeout=90,
        ).stdout.strip()

    assert restart() == "isolated"
    assert [drain_bridge._identity(marker / p.name) for p in sources] == before
    # Reversible only until publication. There is no new authority in this fixture.
    swap()
    assert [drain_bridge._identity(p) for p in sources] == before
    assert restart() == "written"
    assert drain_bridge.rehearse_writer_drain(layout)["revoked_instances"] == 1


@pytest.mark.parametrize("directory", ["process-startups", "session-owners"])
def test_writer_drain_unregistered_os_lease(managed, drain_bridge, directory):
    from loushang.harness.journal import journal_file_lock

    cycle(managed, 1)
    layout = managed.layout
    managed.release_owned_process_startup_lease()
    lease = layout.root / directory / ("a" * 64 + ".lease")
    with journal_file_lock(lease, "exclusive", lock_suffix=""):
        with pytest.raises(RuntimeError, match="active_os_leases"):
            drain_bridge.rehearse_writer_drain(layout)
    assert drain_bridge.rehearse_writer_drain(layout)["open_sessions"] == 0


@pytest.mark.parametrize("change", ["rewrite", "replace", "add", "restore", "journal"])
def test_writer_drain_detects_late_file_descriptor(
    managed, change, drain_bridge, monkeypatch
):
    from contextlib import contextmanager

    cycle(managed, 1)
    layout = managed.layout
    managed.release_owned_process_startup_lease()
    package = layout.plugin_revision_root / "revision" / "nested"
    package.mkdir(parents=True)
    artifact = package / "source.txt"
    artifact.write_bytes(b"snapshot")
    target = layout.instance_runtime if change == "journal" else artifact
    old = target.stat()
    drain = drain_bridge._drained_sources
    with target.open("r+b", buffering=0) as descriptor:

        @contextmanager
        def late_write(*args):
            with drain(*args) as count:
                if change == "replace":
                    new = artifact.with_suffix(".new")
                    new.write_bytes(artifact.read_bytes())
                    new.replace(artifact)
                elif change == "add":
                    (package / "late").write_bytes(b"later")
                elif change == "journal":
                    descriptor.seek(0, os.SEEK_END)
                    descriptor.write(b" \n")
                else:
                    descriptor.write(b"modified")
                    if change == "restore":
                        descriptor.seek(0)
                        descriptor.write(b"snapshot")
                    os.utime(descriptor.fileno(), ns=(old.st_atime_ns, old.st_mtime_ns))
                yield count

        monkeypatch.setattr(drain_bridge, "_drained_sources", late_write)
        with pytest.raises(
            RuntimeError, match="Sources changed|Package source changed"
        ):
            drain_bridge.rehearse_writer_drain(layout)


@pytest.mark.parametrize("tree", ["Journal", "Package"])
def test_writer_drain_pinned_descriptor_survives_exchange(
    managed, tmp_path, drain_bridge, monkeypatch, tree
):
    import subprocess
    from contextlib import contextmanager

    cycle(managed, 1)
    layout = managed.layout
    managed.release_owned_process_startup_lease()
    layout.package_install_root.mkdir(exist_ok=True)
    package = layout.package_install_root / "stored"
    package.write_bytes(b"package")
    if tree == "Package":
        root, target = layout.package_root, package
    else:
        root, target = layout.root, layout.owner_generation_evidence
    initial = target.read_bytes()
    marker = root.with_name("detached-" + tree)
    marker.write_bytes(b"reserved")
    cache = drain_bridge.resolve_platform_paths().cache
    drain = drain_bridge._drained_sources
    writer = """
import os, sys
with open(sys.argv[1], 'ab', buffering=0) as f:
    print('ready', flush=True)
    assert input() == 'commit'
    f.write(b' \\n')
    os.fsync(f.fileno())
"""
    with subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", writer, str(target)],
        cwd=tmp_path,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as old:
        try:
            assert old.stdout.readline().strip() == "ready"

            @contextmanager
            def pause(*args):
                with drain(*args) as count:
                    [work] = cache.glob("drain-*")
                    copy = work / tree / target.relative_to(root)
                    assert not copy.samefile(target)
                    _exchange_drain_fixture(root, marker, tmp_path)
                    try:
                        assert not target.exists()
                        old.communicate("commit\n", timeout=30)
                        assert old.returncode == 0
                        detached = marker / target.relative_to(root)
                        assert detached.read_bytes() == initial + b" \n"
                        assert copy.read_bytes() == initial
                    finally:
                        _exchange_drain_fixture(root, marker, tmp_path)
                    yield count

            monkeypatch.setattr(drain_bridge, "_drained_sources", pause)
            with pytest.raises(
                RuntimeError, match="Sources changed|Package source changed"
            ):
                drain_bridge.rehearse_writer_drain(layout)
        finally:
            if old.poll() is None:
                old.kill()
    assert not list(cache.glob("drain-*"))
    assert target.read_bytes() == initial + b" \n"
    monkeypatch.setattr(drain_bridge, "_drained_sources", drain)
    result = drain_bridge.rehearse_writer_drain(layout)
    assert result["verified_staging"]["package"]["bytes"] == package.stat().st_size
    assert not result["cutover"]


@pytest.mark.parametrize(
    "fault", ["symlink", "alias", "fifo", "disk", "staging", "staged-replacement"]
)
def test_writer_drain_refuses_unsafe_package(managed, drain_bridge, monkeypatch, fault):
    from contextlib import contextmanager

    cycle(managed, 1)
    layout = managed.layout
    managed.release_owned_process_startup_lease()
    root = layout.plugin_revision_root / "version"
    root.mkdir(parents=True)
    source = root / "content"
    source.write_bytes(b"original")
    cache = drain_bridge.resolve_platform_paths().cache
    bad = root / "bad"
    if fault == "symlink":
        bad.symlink_to(layout.instance_runtime)
    elif fault == "alias":
        os.link(source, bad)
    elif fault == "fifo":
        os.mkfifo(bad)
    elif fault == "disk":

        def no_space(*args):
            raise OSError("no space")

        monkeypatch.setattr(drain_bridge.snapshot_io, "_fsync_tree", no_space)
    else:
        drain = drain_bridge._drained_sources

        @contextmanager
        def corrupt(*args):
            with drain(*args) as count:
                [work] = cache.glob("drain-*")
                staged = work / "Package" / source.relative_to(layout.package_root)
                if fault == "staged-replacement":
                    replacement = work / "replacement"
                    replacement.write_bytes(staged.read_bytes())
                    replacement.replace(staged)
                else:
                    staged.write_bytes(b"tampered")
                yield count

        monkeypatch.setattr(drain_bridge, "_drained_sources", corrupt)
    with pytest.raises((OSError, RuntimeError), match="aliased|no space|staging copy"):
        drain_bridge.rehearse_writer_drain(layout)
    assert source.read_bytes() == b"original"
    assert not list(cache.glob("drain-*"))


@pytest.mark.parametrize("bound", ["deadline", "bytes", "outcomes", "before_handoff"])
def test_offline_retirement_page_limits_one_large_plan(
    managed, monkeypatch, tmp_path, bound
):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    import maintain_session_lifecycle as maintenance

    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )
    from loushang.harness.plugin_management.state import retirement_sets

    old = acquire(managed, 1)
    group = tuple(receipts(i)[0] for i in range(257))
    old.prepare_owner_generations(group)
    old.publish_owner_generations(group)
    old.retire_owner_generations(group)
    old.close()
    _toggle(managed, old.installation_key, "disable")
    _toggle(managed, old.installation_key, "enable")
    new = acquire(managed, 2)
    ledger = PluginRetirementIntentLedger(managed.layout.retirement_intents)
    assert ledger.prepare_intent_index() == 1
    state = tmp_path / "maintenance.sqlite"
    sizes = []
    append = retirement_sets.append_jsonl_records

    def observe(path, rows, **kwargs):
        before = path.stat().st_size
        result = append(path, rows, **kwargs)
        sizes.append((len(rows), path.stat().st_size - before))
        return result

    monkeypatch.setattr(retirement_sets, "append_jsonl_records", observe)
    monkeypatch.setattr(maintenance, "monotonic", lambda: len(sizes))

    def page(**kwargs):
        return maintenance.reconcile_page(
            managed,
            state,
            limit=1,
            budget_ms={"deadline": 1000, "before_handoff": 3000}.get(bound, 60000),
            **kwargs,
        )

    if bound == "bytes":
        empty = page(budget_bytes=1)
        assert empty["stopped"] == "bytes" and not sizes
        assert empty["required_bytes"] > 1
        assert empty["waiting"] == 1
        first = page(budget_bytes=empty["required_bytes"])
        assert sizes[0] == (1, empty["required_bytes"])
    else:
        first = page(max_outcomes=130) if bound == "outcomes" else page()
    assert first["stopped"] == ("deadline" if bound == "before_handoff" else bound)
    assert first["examined"] == first["completed_passes"] == 0
    assert first["waiting"] == 1
    assert (
        first["next"] is None
        and first["partial_intent"] == ledger.intent_page()[0].retirement_id
    )
    assert (
        first["outcomes"]
        == {"deadline": 128, "bytes": 1, "outcomes": 130, "before_handoff": 257}[bound]
    )
    assert first["outcome_bytes"] == sum(n for _, n in sizes)
    assert (
        managed.instances.snapshot().instance(old.instance_revision_ref).state
        == "DRAINING"
    )
    cycle(managed, 700)
    other = build_coding_plugin_lifecycle(managed.layout)
    try:
        last = maintenance.reconcile_page(other, state, limit=1, budget_ms=60000)
        assert last["stopped"] == "pass_complete" and last["examined"] == 1
        assert first["outcomes"] + last["outcomes"] == sum(n for n, _ in sizes) == 257
        assert first["outcome_bytes"] + last["outcome_bytes"] == sum(
            n for _, n in sizes
        )
        assert (
            other.instances.snapshot().instance(old.instance_revision_ref).state
            == "RETIRED"
        )
        assert len(other.retirement_sets.snapshot().sets[0].latest_outcomes) == 257
    finally:
        other.release_owned_process_startup_lease()
        new.close()


@pytest.mark.parametrize(
    "fault",
    ["none", "cache", "sets", "owners", "security", "late_owner", "crash", "child"],
)
def test_retirement_reopens_only_pending_outcomes(
    managed, tmp_path, monkeypatch, fault
):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from maintain_session_lifecycle import reconcile_page

    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )
    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )

    old = acquire(managed, 1)
    group = tuple(receipts(i)[0] for i in range(257))
    old.prepare_owner_generations(group)
    old.publish_owner_generations(group)
    old.retire_owner_generations(group)
    old.close()
    _toggle(managed, old.installation_key, "disable")
    _toggle(managed, old.installation_key, "enable")
    new = acquire(managed, 2)
    ledger = PluginRetirementIntentLedger(managed.layout.retirement_intents)
    assert ledger.prepare_intent_index() == 1
    state = tmp_path / "maintenance.sqlite"

    def run(runtime, count):
        return reconcile_page(
            runtime, state, limit=1, budget_ms=60000, max_outcomes=count
        )

    first = run(managed, 50)
    assert first["outcomes"] == 50 and first["stopped"] == "outcomes"
    cycle(managed, 700)
    if fault in ("sets", "owners"):
        path = (
            managed.retirement_sets.path
            if fault == "sets"
            else managed.owner_evidence.path
        )
        replacement = path.with_suffix(".replacement")
        replacement.write_bytes(path.read_bytes())
        replacement.replace(path)
        managed.instances.prepare_session_index()
    if fault == "security":
        managed.security._accept(
            (
                PluginInstanceRevocationV1.create(
                    installation_key=old.installation_key,
                    instance_revision_ref=old.instance_revision_ref,
                    operation_id="revoke",
                    idempotency_key="revoke-request",
                    authority_reference="security:admin",
                    reason_code="source_revoked",
                ),
            )
        )
    other = build_coding_plugin_lifecycle(managed.layout)
    try:
        if fault == "late_owner":
            other.owner_evidence.prepare(
                family_id="late-family",
                instance_revision_ref=old.instance_revision_ref,
                receipts=receipts(900),
                preparation_reference="late-prepare",
            )
            with pytest.raises(RuntimeError, match="remain live"):
                run(other, 130)
            assert len(other.retirement_sets.snapshot().sets[0].latest_outcomes) == 50
            return
        if fault in ("child", "crash"):
            import subprocess

            script = """
import json, os, sys
from pathlib import Path
root = Path.cwd()
repo = Path(sys.argv[1])
sys.path[:0] = [str(repo / "src"), str(repo / "scripts/dev")]
from maintain_session_lifecycle import reconcile_page
from loushang.harness.journal._lookup import JournalIndex
from loushang.harness.package_product._coding_package_layout import resolve_ephemeral_coding_plugin_lifecycle_state_layout
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import build_coding_plugin_lifecycle

layout = resolve_ephemeral_coding_plugin_lifecycle_state_layout(root / "state", cwd=root / "workspace")
lifecycle = build_coding_plugin_lifecycle(layout)
checkpoint = JournalIndex.checkpoint
def interrupt(index, revision, **kwargs):
    if index.paths[0] == lifecycle.retirement_sets.path:
        os._exit(17)
    return checkpoint(index, revision, **kwargs)
if sys.argv[2] == "crash":
    JournalIndex.checkpoint = interrupt
def forbidden(*args):
    raise AssertionError("continuation replayed sealed targets")
lifecycle.retirement_sets._load_and_replay_unlocked = forbidden
lifecycle.owner_evidence.retired_families_for_instance = forbidden
try:
    result = reconcile_page(lifecycle, root / "maintenance.sqlite", limit=1, budget_ms=60000, max_outcomes=20)
    print(json.dumps(result))
finally:
    lifecycle.release_owned_process_startup_lease()
"""
            child = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-c",
                    script,
                    str(Path(__file__).resolve().parents[2]),
                    fault,
                ],
                cwd=tmp_path,
                capture_output=True,
                timeout=60,
            )
            assert child.returncode == (17 if fault == "crash" else 0), child.stderr
            if fault == "child":
                assert json.loads(child.stdout)["resumed_outcomes"] == 20
            assert len(other.retirement_sets.snapshot().sets[0].latest_outcomes) == 70
        if fault == "cache":
            import sqlite3
            from contextlib import closing

            from loushang.harness.journal._lookup import journal_index

            with journal_index(
                other.retirement_sets.path,
                schema=b"pending-outcomes-v1",
                existing_only=True,
            ) as index:
                assert index is not None
                target = index.target
            with closing(sqlite3.connect(target)) as db, db:
                assert (
                    db.execute("DELETE FROM entries WHERE kind='pending'").rowcount
                    == 207
                )
        with monkeypatch.context() as patch:

            def forbidden(*args):
                pytest.fail("a bounded continuation replayed the entire retired prefix")

            if fault == "none":
                patch.setattr(
                    other.retirement_sets, "_load_and_replay_unlocked", forbidden
                )
                patch.setattr(
                    other.owner_evidence, "retired_families_for_instance", forbidden
                )
            second = run(other, 130)
        assert second["resumed_outcomes"] == (130 if fault in ("none", "child") else 0)
        if fault == "security":
            assert second["outcomes"] == 0
            assert (
                other.instances.snapshot().instance(old.instance_revision_ref).state
                == "REVOKING"
            )
            return
        assert second["outcomes"] == 130 and second["stopped"] == "outcomes"
        assert (
            other.instances.snapshot().instance(old.instance_revision_ref).state
            == "DRAINING"
        )
        end = run(other, 128)
        assert end["outcomes"] == (57 if fault in ("crash", "child") else 77)
        assert end["stopped"] == "pass_complete"
        if fault == "none":
            assert end["resumed_outcomes"] == 77
        assert (
            other.instances.snapshot().instance(old.instance_revision_ref).state
            == "RETIRED"
        )
        assert len(other.retirement_sets.snapshot().sets[0].latest_outcomes) == 257
    finally:
        other.release_owned_process_startup_lease()
        new.close()


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "sets",
        "intents",
        "owner",
        "outcome",
        "plan",
        "late_owner",
        "unrelated",
        "duplicate",
        "contribution",
    ],
)
def test_retirement_complete_handoff_reads_once_and_rechecks_proof(
    managed, monkeypatch, tmp_path, fault
):
    from dataclasses import replace
    from unittest.mock import patch

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    import maintain_session_lifecycle as maintenance

    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )

    lease = acquire(managed, 1)
    group = tuple(receipts(i)[0] for i in range(3))
    lease.prepare_owner_generations(group)
    lease.publish_owner_generations(group)
    lease.retire_owner_generations(group)
    lease.close()
    _toggle(managed, lease.installation_key, "disable")
    if fault == "unrelated":
        _toggle(managed, lease.installation_key, "enable")
        cycle(managed, 100)
    ledger = PluginRetirementIntentLedger(managed.layout.retirement_intents)
    assert ledger.prepare_intent_index() == 1
    [intent] = ledger.intent_page()
    sets = managed.retirement_sets
    owners = managed.owner_evidence
    with monkeypatch.context() as clock:
        ticks = iter([0, 0, 0, 1])
        clock.setattr(maintenance, "monotonic", lambda: next(ticks, 1))
        result = maintenance.reconcile_page(
            managed, tmp_path / "page.sqlite", limit=1, budget_ms=1000
        )
    assert result["stopped"] == "deadline" and result["outcomes"] == 3
    assert sets.snapshot().sets[0].state == "succeeded"
    original = owners.retired_families_for_instance

    def observe(ref):
        [item] = original(ref)
        if fault in {"sets", "intents", "owner"}:
            path = {"sets": sets.path, "intents": ledger.path, "owner": owners.path}[
                fault
            ]
            replacement = path.with_suffix(".replacement")
            replacement.write_bytes(path.read_bytes())
            replacement.replace(path)
        if fault == "unrelated":
            cycle(managed, 101)
        if fault == "late_owner":
            owners.prepare(
                family_id="late-after-final-read",
                instance_revision_ref=ref,
                receipts=receipts(800),
                preparation_reference="late-prepare",
            )
        if fault == "outcome":
            item = replace(item, retirement_outcome_reference="other-result")
        if fault == "plan":
            item = replace(item, receipts=receipts(999))
        if fault == "duplicate":
            item = replace(item, receipts=(*group, group[0]))
        if fault == "contribution":
            changed = replace(group[0], contribution_ids=("coding.changed",))
            item = replace(item, receipts=(changed, *group[1:]))
        return (item,)

    with (
        patch.object(
            sets, "_load_and_replay_unlocked", wraps=sets._load_and_replay_unlocked
        ) as reads,
        patch.object(
            owners, "retired_families_for_instance", side_effect=observe
        ) as proofs,
    ):
        if fault in {"none", "unrelated"}:
            assert not managed.reconcile_retirement(intent)
            assert reads.call_count == proofs.call_count == 1
        else:
            with pytest.raises(RuntimeError):
                managed.reconcile_retirement(intent)
    subject = managed.instances.snapshot().instance(lease.instance_revision_ref)
    if fault in {"none", "unrelated"}:
        assert subject.state == "RETIRED"
    else:
        assert subject.state == "DRAINING"
        assert subject.open_family_ids == (
            subject.activation.direct_host_family.family_id,
        )


@pytest.mark.parametrize("replacement", [None, "sets", "intents"])
def test_retirement_first_batch_uses_only_just_committed_plan(
    managed, monkeypatch, tmp_path, replacement
):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "scripts/dev")
    )
    from maintain_session_lifecycle import reconcile_page

    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )
    from loushang.harness.plugin_management.retirement_sets import (
        PluginRetirementSetError,
    )

    old = acquire(managed, 1)
    group = tuple(receipts(i)[0] for i in range(3))
    old.prepare_owner_generations(group)
    old.publish_owner_generations(group)
    old.retire_owner_generations(group)
    old.close()
    _toggle(managed, old.installation_key, "disable")
    ledger = PluginRetirementIntentLedger(managed.layout.retirement_intents)
    assert ledger.prepare_intent_index() == 1
    sets = managed.retirement_sets
    commit = sets.commit_plan

    def forbidden():
        pytest.fail("first outcome batch read back its own just-sealed plan")

    def seal(*args, **kwargs):
        result = commit(*args, **kwargs)
        if replacement:
            path = sets.path if replacement == "sets" else ledger.path
            other = path.with_suffix(".replacement")
            other.write_bytes(path.read_bytes())
            other.replace(path)
        patches.setattr(sets, "_load_and_replay_unlocked", forbidden)
        return result

    def page():
        return reconcile_page(
            managed, tmp_path / "page.sqlite", limit=1, budget_ms=60000, max_outcomes=1
        )

    with monkeypatch.context() as patches:
        patches.setattr(sets, "commit_plan", seal)
        if replacement:
            with pytest.raises(PluginRetirementSetError, match="changed"):
                page()
        else:
            assert page()["outcomes"] == 1
    assert len(sets.snapshot().sets[0].latest_outcomes) == (0 if replacement else 1)


@pytest.mark.skipif(os.name != "posix", reason="Private POSIX ID hints")
def test_directory_large_id_streams_membership(large_id_directory, monkeypatch):
    from loushang.harness.transcript import _id_lookup

    root = large_id_directory
    target = root / "row-7.jsonl"
    reads = []
    original = os.fdopen

    class Checked:
        def __init__(self, stream):
            self.stream = stream

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.stream.close()

        def __getattr__(self, key):
            return getattr(self.stream, key)

        def read(self, size=-1):
            offset = self.stream.tell()
            if _id_lookup._HEADER <= offset < _id_lookup._HEADER + 8 * _id_lookup._HASH:
                reads.append(size)
                assert 0 < size <= 2 * _id_lookup._HASH
            return self.stream.read(size)

    def observe(*args, **kwargs):
        stream = original(*args, **kwargs)
        if os.fstat(stream.fileno()).st_ino == inode:
            return Checked(stream)
        return stream

    inode = _id_lookup._target(root, create=False).with_suffix(".large").stat().st_ino
    monkeypatch.setattr(_id_lookup, "_VECTOR_BATCH", 2)
    monkeypatch.setattr(os, "fdopen", observe)
    assert _reference_runtime(root).resolve_discovered_session_file("row-7") == target
    assert reads == [64] * 4


@pytest.mark.skipif(os.name != "posix", reason="Private POSIX ID hints")
@pytest.mark.parametrize("capacity", [1, 128])
def test_directory_large_id_unordered_membership(
    large_id_directory, monkeypatch, capacity
):
    import random

    from loushang.harness.transcript import _id_lookup

    root = large_id_directory
    target = root / "row-7.jsonl"
    changed = root / "row-2.jsonl"
    changed.write_bytes(target.read_bytes())
    (root / "row-4.jsonl").unlink()
    moved = root / "renamed.jsonl"
    (root / "row-5.jsonl").rename(moved)
    alias = root / "additional.jsonl"
    alias.write_bytes(target.read_bytes())
    (root / "ignored-export.jsonl").write_bytes(target.read_bytes())
    (root / ".jsonl").write_bytes(target.read_bytes())
    (root / "not-regular.jsonl").symlink_to(target)
    monkeypatch.setattr(_id_lookup, "_MAX_DISPLACED", capacity)
    monkeypatch.setattr(_id_lookup, "_VECTOR_BATCH", 2)
    original = _id_lookup._entries
    runtime = _reference_runtime(root)
    accept = runtime.session_catalog._layout._accept_candidate_name
    order = list(original(root, accept))
    assert len(order) == 8

    def entries(*args):
        yield from order

    monkeypatch.setattr(_id_lookup, "_entries", entries)
    rng = random.Random(43)
    for _ in range(24):
        rng.shuffle(order)
        for prefix, expected in (
            ("row-7", {target, changed, moved, alias}),
            ("row-3.jsonl", {root / "row-3.jsonl", changed, moved, alias}),
            ("missing", {changed, moved, alias}),
        ):
            candidates = _id_lookup.large_candidates(
                root, prefix, accept, len(expected)
            )
            assert candidates is not None and set(candidates) == expected
            assert (
                _id_lookup.large_candidates(root, prefix, accept, len(expected) - 1)
                is None
            )
    assert runtime.resolve_discovered_session_file("row-7") in {target, changed, alias}
    changed.write_bytes(target.read_bytes().replace(b"/workspace", b"/different"))
    order[:] = list(original(root, accept))
    rng.shuffle(order)
    with pytest.raises(ValueError, match="Ambiguous"):
        runtime.resolve_discovered_session_file("row-7")


@pytest.mark.skipif(os.name != "posix", reason="Private POSIX ID hints")
def test_directory_large_id_verifies_deleted_tail(large_id_directory, monkeypatch):
    from loushang.harness.transcript import _id_lookup

    root = large_id_directory
    target = root / "row-7.jsonl"
    for path in root.glob("*.jsonl"):
        if path != target:
            path.unlink()
    monkeypatch.setattr(_id_lookup, "_VECTOR_BATCH", 2)
    accept = _reference_runtime(root).session_catalog._layout._accept_candidate_name
    assert set(_id_lookup.large_candidates(root, "row-7", accept, 1)) == {target}
    index = _id_lookup._target(root, create=False).with_suffix(".large")
    data = bytearray(index.read_bytes())
    data[_id_lookup._HEADER + 8 * _id_lookup._HASH - 1] ^= 1
    index.write_bytes(data)
    assert _id_lookup.large_candidates(root, "row-7", accept, 1) is None


def test_resume_current_tool_parameters(tmp_path, monkeypatch, resume_adapter):
    """A saved tool call must not restore its schema or invoke its replacement."""
    import asyncio

    from test_agent_session_model_input import _CodingPreparedAdapter

    from loushang.agent.types import AgentToolResult
    from loushang.ai.types import TextPart
    from loushang.coding.composition.bootstrap import (
        create_agent_session,
        create_services,
    )
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.tools.execution import direct_execution
    from loushang.harness.tools.workspace import ToolDefinition
    from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    model, requests = resume_adapter
    schemas = []
    executions = []
    prepare = _CodingPreparedAdapter.prepare_request

    def capture(adapter, request):
        adapter.tool_first = True
        schemas.append(
            [tool for tool in request.context.tools or () if tool.name == "echo"]
        )
        return prepare(adapter, request)

    monkeypatch.setattr(_CodingPreparedAdapter, "prepare_request", capture)

    invoke = _CodingPreparedAdapter.invoke_prepared_raw
    scripted_calls = []

    async def invoke_echo(adapter, request, prepared):
        if not scripted_calls:
            async for event in invoke(adapter, request, prepared):
                yield event
            return
        field = scripted_calls.pop()
        yield {"type": "response_start", "response_id": f"echo-{field}"}
        yield {"type": "tool_call_start", "id": f"call-{field}", "name": "echo"}
        yield {"type": "tool_call_args_delta", "delta": json.dumps({field: "new"})}
        yield {"type": "tool_call_done"}
        yield {"type": "response_done"}

    monkeypatch.setattr(_CodingPreparedAdapter, "invoke_prepared_raw", invoke_echo)

    def open_session(manager, field):
        async def execute(tool_call_id, params, signal=None, on_update=None):
            executions.append((field, params))
            return AgentToolResult(
                content=[TextPart(type="text", text="saved echo result")], details={}
            )

        registry = WorkspaceToolRegistry()
        registry.register_tool(
            ToolDefinition(
                name="echo",
                label="Echo",
                description=f"Echo with {field}",
                parameters={
                    "type": "object",
                    "properties": {field: {"type": "string"}},
                    "required": [field],
                    "additionalProperties": False,
                },
                execution=direct_execution(execute),
            ),
            source_info={"plugin_id": "echo-provider"},
        )
        return create_agent_session(
            session_manager=manager,
            model=model,
            services=create_services(),
            tool_registry=registry,
        )

    async def scenario():
        manager = await SessionManager.new_with_composition(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            persist=True,
        )
        first = open_session(manager, "value")
        try:
            await first.prompt("Use echo")
            path = manager.get_session_file()
            assert executions == [("value", {"value": "hello"})]
            assert len(schemas) == 2
            assert all(tool.parameters["required"] == ["value"] for [tool] in schemas)
        finally:
            await first.dispose()

        requests.clear()
        schemas.clear()
        resumed = open_session(await SessionManager.load(path), "replacement")
        try:
            await resumed.prompt("Continue")
            [(offered, system, messages)] = requests
            assert "saved echo result" in messages
            assert "echo" in offered
            [[tool]] = schemas
            assert tool.description == "Echo with replacement"
            assert tool.parameters["required"] == ["replacement"]
            assert set(tool.parameters["properties"]) == {"replacement"}
            assert "Echo with value" not in system
            assert executions == [("value", {"value": "hello"})]

            # A model can copy an old invocation from the preserved conversation.
            # Only a request valid under the replacement schema may execute.
            scripted_calls.append("value")
            await resumed.prompt("Try echo with its former arguments")
            assert not scripted_calls
            assert executions == [("value", {"value": "hello"})]
            scripted_calls.append("replacement")
            await resumed.prompt("Now use the current arguments")
            assert not scripted_calls
            assert executions == [
                ("value", {"value": "hello"}),
                ("replacement", {"replacement": "new"}),
            ]
            assert all(
                tool.parameters["required"] == ["replacement"] for [tool] in schemas
            )
        finally:
            await resumed.dispose()

        requests.clear()
        schemas.clear()
        removed = create_agent_session(
            session_manager=await SessionManager.load(path),
            model=model,
            services=create_services(),
            tool_registry=WorkspaceToolRegistry(),
        )
        try:
            await removed.prompt("Continue without echo")
            [(offered, _, messages)] = requests
            assert "saved echo result" in messages
            assert "echo" not in offered
            assert schemas == [[]]
            assert len(executions) == 2
        finally:
            await removed.dispose()

    asyncio.run(scenario())


@pytest.mark.skipif(os.name != "posix", reason="Private POSIX ID hints")
@pytest.mark.parametrize("damage", ["none", "row", "vector", "missing"])
def test_directory_large_id_incremental_refresh(
    large_id_directory, monkeypatch, damage
):
    from loushang.harness.transcript import _id_lookup, session_catalog

    root = large_id_directory
    catalog = _reference_runtime(root).session_catalog
    hint = _id_lookup._target(root, create=False).with_suffix(".large")
    opened = []
    original = session_catalog.load_agent_transcript_header

    def track(path, **kwargs):
        opened.append(path)
        return original(path, **kwargs)

    monkeypatch.setattr(session_catalog, "load_agent_transcript_header", track)
    generation = hint.stat()
    assert catalog.rebuild_large_id_index(incremental=True) == 8
    assert hint.stat().st_ino == generation.st_ino
    assert not opened
    if damage == "missing":
        hint.unlink()
    elif damage != "none":
        data = bytearray(hint.read_bytes())
        data[_id_lookup._HEADER if damage == "vector" else -1] ^= 1
        hint.write_bytes(data)

    target = root / "row-7.jsonl"
    changed = root / "row-1.jsonl"
    before = changed.stat()
    changed.write_bytes(target.read_bytes().replace(b"/workspace", b"/different"))
    os.utime(changed, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert changed.stat().st_size == before.st_size
    moved = (root / "row-2.jsonl").rename(root / "other.jsonl")
    (root / "row-3.jsonl").unlink()
    new = root / "new.jsonl"
    new.write_bytes(target.read_bytes().replace(b"row-7", b"row-9"))
    assert catalog.rebuild_large_id_index(incremental=True) == 8
    assert set(opened) == (
        {changed, moved, new} if damage == "none" else set(root.glob("*.jsonl"))
    )
    runtime = _reference_runtime(root)
    with pytest.raises(ValueError, match="Ambiguous"):
        runtime.resolve_discovered_session_file("row-7")
    assert runtime.resolve_discovered_session_file("row-2") == moved
    assert runtime.resolve_discovered_session_file("row-9") == new
    with pytest.raises(FileNotFoundError):
        runtime.resolve_discovered_session_file("row-3")
    saved = hint.read_bytes()
    changed.write_bytes(b"broken")
    with pytest.raises(ValueError):
        catalog.rebuild_large_id_index(incremental=True)
    assert hint.read_bytes() == saved


@pytest.mark.parametrize("platform", ["posix", "windows"])
def test_package_backup_client_loaded_on_demand(tmp_path, platform):
    """Inspect CLI composition in an interpreter untouched by test collection."""
    import subprocess

    source = Path(__file__).resolve().parents[2] / "src"
    script = """
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, sys.argv[1])
from loushang.coding.cli import application
from loushang.coding.package import product_runtime as product

prefix = "loushang.harness.package_product._coding_"
posix = prefix + "posix_private_sdk"
windows = prefix + "windows_private_sdk"
assert not {posix, windows}.intersection(sys.modules)
workspace = Path.cwd()
bootstrap = product._FRESH_BOOTSTRAP
if sys.argv[2] == "windows":
    layout = object()
    with patch(windows + ".CodingWindowsArchBackupCandidateClientV1.open_workspace") as opener:
        client = product.open_coding_windows_arch_backup_candidate_client(
            workspace, layout=layout, runtime_version="2.1.0", runtime_protocol_epoch=7
        )
        opener.assert_called_once_with(
            workspace, layout=layout, runtime_version="2.1.0", runtime_protocol_epoch=7,
            installed_version=bootstrap.read_installed_version,
            resolve_layout=bootstrap.resolve_layout,
            source_catalogs=bootstrap.source_catalogs,
            open_application=bootstrap.open_application,
        )
    assert posix not in sys.modules
else:
    with patch(posix + ".CodingArchPrivateDataBackupClientV1.open_workspace") as opener:
        client = product.open_coding_arch_private_data_backup_client(workspace)
        opener.assert_called_once_with(
            workspace, open_application=bootstrap.open_installed_application,
            resolve_layout=bootstrap.resolve_layout,
        )
    assert windows not in sys.modules
assert client is opener.return_value
"""
    subprocess.run(
        [sys.executable, "-I", "-B", "-c", script, str(source), platform],
        cwd=tmp_path,
        env={**os.environ, "LOUSHANG_HOME": str(tmp_path / "home")},
        check=True,
        timeout=120,
    )


def test_startup_identity_skips_worktree_scans(tmp_path, monkeypatch):
    from loushang.coding.composition.bootstrap import _CODING_AGENT_PRODUCT_CONSTRUCTION
    from loushang.coding.diagnostics.profile import coding_runtime_identity
    from loushang.foundation.observability import identity

    source = tmp_path / "source"
    workspace = tmp_path / "project"
    source.mkdir()
    workspace.mkdir()
    scans = []

    def revision(path, *args):
        assert path in (source, workspace)
        return {
            ("rev-parse", "--show-toplevel"): str(path),
            ("rev-parse", "--abbrev-ref", "HEAD"): "main",
            ("rev-parse", "HEAD"): f"{path.name}-revision",
        }[args]

    def status(path):
        scans.append(path)
        return path == workspace

    monkeypatch.setattr(identity, "_run_git", revision)
    monkeypatch.setattr(identity, "_git_worktree_dirty", status)
    monkeypatch.setattr(
        identity, "module_file_path", lambda module: str(source / "__init__.py")
    )
    check = _CODING_AGENT_PRODUCT_CONSTRUCTION.source_identity_check(str(workspace))
    assert check.ok
    assert scans == []
    assert check.details["git_dirty"] is None
    assert check.details["source_git_dirty"] is None
    assert check.details["git_commit"] == "project-revision"
    assert check.details["source_git_commit"] == "source-revision"
    report = coding_runtime_identity(cwd=workspace)
    assert scans == [workspace, source]
    assert report["git_dirty"] is True
    assert report["source_git_dirty"] is False


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux rooted GC")
@pytest.mark.parametrize("role", ["root", "dependency"])
def test_gc_preserves_replaced_empty_root(tmp_path, monkeypatch, role):
    """An old executor must not remove a replacement after flushing the old tree."""
    monkeypatch.syspath_prepend(
        str(Path(__file__).parents[1] / "harness/resources/packages")
    )
    import test_plc9b_posix_materialization as fixture

    dep_request, dep_candidate, request, candidate, _, _ = (
        fixture._requests_and_candidates()
    )
    root = tmp_path / "store"
    root.mkdir(mode=0o700)
    journal = fixture.PackageStoreSettlementJournal(tmp_path / "settlements.jsonl")
    if role == "root":
        store = fixture.PosixPackagePluginRootMaterializationStore(
            root,
            store_identity="plugin-revision-store",
            settlement_journal=journal,
        )
        store.stage_root(request, candidate)
    else:
        store = fixture.PosixPackageDependencyMaterializationStore(
            root,
            store_identity="dependency-store",
            settlement_journal=journal,
        )
        store.stage_dependency(dep_request, dep_candidate)
    (settlement,) = journal.records()
    path = root / settlement.final_name
    original = path.stat()
    fsync = os.fsync
    replacements = []

    def replace_at_flush(fd):
        fsync(fd)
        if os.path.samestat(os.fstat(fd), original):
            assert not list(path.iterdir())
            path.rename(tmp_path / "old-empty")
            path.mkdir(mode=0o700)
            replacements.append(path.stat())

    with monkeypatch.context() as swap:
        swap.setattr(os, "fsync", replace_at_flush)
        with pytest.raises(fixture.PackagePhysicalStagingError) as error:
            store.delete_settlement(settlement)
    assert error.value.code == "package_publication_collision"
    (replacement,) = replacements
    assert os.path.samestat(path.stat(), replacement)
    with pytest.raises(fixture.PackagePhysicalStagingError):
        store.delete_settlement(settlement)
    assert os.path.samestat(path.stat(), replacement)


def _gc_suspended_executor(workspace, stage, channel):
    """Open a new Product and stop inside the actual Store or before recording."""
    from importlib.metadata import version
    from unittest.mock import patch

    from loushang.coding.package.product_runtime import (
        open_coding_fenced_product_application_owner,
    )
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.package_product.product_gc_executor import (
        PackageProductRootGcCommandV1,
    )
    from loushang.harness.package_product.product_root_gc_runtime import (
        open_posix_local_wheel_product_root_gc,
    )

    owner = open_coding_fenced_product_application_owner(
        resolve_coding_plugin_lifecycle_state_layout(workspace),
        workspace=workspace,
        runtime_version=version("loushang"),
        runtime_protocol_epoch=2,
    )
    try:
        product = owner.runtime_owner.product_owner
        gc = open_posix_local_wheel_product_root_gc(product)
        candidate = next(
            item
            for item in gc.candidates()
            if item.package_revision.plugin_id == "reviewpack"
            and item.package_revision.plugin_version == "1"
        )
        executor = gc.application.executor
        store = type(executor.root_store)
        delete = store.delete_settlement

        def controlled(instance, settlement):
            tree = product.plugin_store_root / settlement.final_name
            unlink = os.unlink
            fsync = os.fsync
            original = tree.stat()

            def pause():
                channel.send((stage, str(tree), len(settlement.file_identities)))
                assert channel.recv() == "resume"

            def unlink_first(path, *, dir_fd):
                unlink(path, dir_fd=dir_fd)
                pause()

            def flush_tree(fd):
                fsync(fd)
                if os.path.samestat(original, os.fstat(fd)):
                    pause()

            if stage == "before":
                pause()
                return delete(instance, settlement)
            if stage == "partial":
                with patch.object(os, "unlink", unlink_first):
                    return delete(instance, settlement)
            if stage == "flush":
                with patch.object(os, "fsync", flush_tree):
                    return delete(instance, settlement)
            assert stage == "absent"
            result = delete(instance, settlement)
            pause()
            return result

        with patch.object(store, "delete_settlement", controlled):
            result = gc.execute(
                PackageProductRootGcCommandV1(
                    candidate=candidate,
                    reservation_operation_id="probe:reserve-v1",
                    reservation_idempotency_key="probe:reserve-v1",
                    attempt_operation_id="probe:delete-v1",
                    attempt_idempotency_key="probe:delete-v1",
                )
            )
        channel.send((result.disposition, result.error_code))
    finally:
        owner.close()
        channel.close()


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux rooted GC")
@pytest.mark.parametrize(
    "stage,replace_tree",
    [
        ("before", True),
        ("partial", False),
        ("partial", True),
        ("absent", False),
        ("flush", True),
    ],
)
def test_gc_executor_process_interrupted(tmp_path, monkeypatch, stage, replace_tree):
    import multiprocessing
    import signal
    from unittest.mock import patch

    monkeypatch.syspath_prepend(str(Path(__file__).parent))
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))
    import test_package_root_gc_runtime as scenario

    from loushang.harness.package_product.product_root_gc_runtime import (
        LocalWheelProductRootGcOwner,
    )
    from loushang.harness.plugin_management.package_lifecycle import (
        PluginPackageLifecycleError,
    )

    class Prepared(Exception):
        pass

    # Use the real install, enable, update and GC preparation fixture. Close
    # its Product before spawning so the child owns every execution lock.
    with patch.object(LocalWheelProductRootGcOwner, "execute", side_effect=Prepared):
        with pytest.raises(Prepared):
            scenario.test_product_gc_reclaims_old_revision_after_update_without_touching_selected_root(
                tmp_path, monkeypatch
            )

    workspace = tmp_path / "workspace"
    ctx = multiprocessing.get_context("spawn")
    parent, child = ctx.Pipe()
    worker = ctx.Process(target=_gc_suspended_executor, args=(workspace, stage, child))
    worker.start()
    child.close()
    try:
        assert parent.poll(180)
        observed_stage, name, total = parent.recv()
        tree = Path(name)
        assert tree.is_relative_to(tmp_path)
        assert observed_stage == stage
        if stage == "absent":
            assert not tree.exists()
        elif stage == "before":
            assert (
                total > 0 and sum(item.is_file() for item in tree.rglob("*")) == total
            )
        elif stage == "partial":
            assert tree.is_dir()
            assert sum(item.is_file() for item in tree.rglob("*")) == total - 1
        else:
            assert tree.is_dir() and not list(tree.iterdir())
        if stage != "flush":
            worker.kill()
            worker.join(30)
            assert worker.exitcode == -signal.SIGKILL
        if replace_tree:
            tree.rename(tmp_path / "displaced")
            tree.mkdir(mode=0o700)
            replacement = tree.stat()
        if stage == "flush":
            parent.send("resume")
            assert parent.poll(60)
            assert parent.recv() == (
                "terminal_failure",
                "package_publication_collision",
            )
            worker.join(60)
            assert worker.exitcode == 0
    finally:
        if worker.is_alive():
            worker.kill()
            worker.join(30)
        parent.close()

    owner = scenario.open_coding_fenced_product_application_owner(
        scenario.resolve_coding_plugin_lifecycle_state_layout(workspace),
        workspace=workspace,
        runtime_version=scenario.version("loushang"),
        runtime_protocol_epoch=2,
    )
    try:
        product = owner.runtime_owner.product_owner
        gc = scenario.open_posix_local_wheel_product_root_gc(product)
        (status,) = gc.statuses()
        assert status.deletion_start is not None
        if stage == "flush":
            assert status.state == "terminal_failure"
        else:
            assert status.state == "deletion_started" and status.latest_attempt is None
        executor = gc.application.executor
        old = status.reservation.candidate.package_revision
        assert old.plugin_version == "1"
        with pytest.raises(PluginPackageLifecycleError) as denied:
            executor.lifecycle.acquire_pin(
                old,
                pin_kind="forensic_retention",
                operation_id="probe:late-pin",
                idempotency_key="probe:late-pin",
                holder_reference="forensic:b3",
            )
        assert denied.value.code == "plugin_package_gc_reserved"

        def retry(key):
            return gc.retry_started(
                status.reservation.reservation_id,
                operation_id=key,
                idempotency_key=key,
            )

        outcome = retry("probe:recover")
        if replace_tree:
            assert outcome.disposition == "terminal_failure"
            assert outcome.error_code == "package_publication_collision"
            assert os.path.samestat(tree.stat(), replacement)
        else:
            assert outcome.disposition == "succeeded"
            assert outcome.store_result.disposition == (
                "deleted" if stage == "partial" else "already_absent"
            )
            assert not tree.exists()
        with patch.object(
            type(executor.root_store),
            "delete_settlement",
            side_effect=AssertionError("repeated physical deletion"),
        ):
            assert retry("probe:repeat") == outcome
        assert executor.results.attempts(status.deletion_start) == (outcome,)
        runtime = product.factory_for_session(
            session_id="after-gc", cwd=workspace, runtime_id="after-gc"
        ).create(
            scenario.PackageProductRuntimeRequestV1(
                product_id="coding",
                session_id="after-gc",
                cwd=str(workspace),
            )
        )
        try:
            runtime.activate()
            selected = runtime.capture_selected_plugin_manifest_for(
                "reviewpack", max_files=16, max_total_bytes=2 * 1024 * 1024
            )
            assert selected.manifest.version == "2"
        finally:
            runtime.dispose_runtime()
    finally:
        owner.close()


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux rooted Store")
def test_gc_abort_preserves_replaced_staging_directory(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).parents[1] / "harness/resources/packages")
    )
    import test_plc9b_posix_materialization as fixture

    root = tmp_path / "store"
    root.mkdir(mode=0o700)
    request, candidate, *_ = fixture._requests_and_candidates()
    rmdir = os.rmdir
    replacements = []

    def abort():
        (tree,) = root.iterdir()

        def remove_child(name, *, dir_fd):
            rmdir(name, dir_fd=dir_fd)
            if not replacements and not list(tree.iterdir()):
                tree.rename(tmp_path / "displaced")
                tree.mkdir(mode=0o700)
                replacements.append((tree, tree.stat()))

        monkeypatch.setattr(os, "rmdir", remove_child)
        raise OSError("interrupt publication")

    store = fixture.PosixPackageDependencyMaterializationStore(
        root,
        store_identity="dependency-store",
        settlement_journal=fixture.PackageStoreSettlementJournal(
            tmp_path / "settlements.jsonl"
        ),
        commit_probe=abort,
    )
    with pytest.raises(fixture.PackagePhysicalStagingError):
        store.stage_dependency(request, candidate)
    ((tree, replacement),) = replacements
    assert os.path.samestat(tree.stat(), replacement)


def _race_package_reference(host, candidate, operation):
    if operation == "pin":
        return host.packages.acquire_pin(
            candidate.package_revision,
            pin_kind="cold_resume",
            operation_id="probe:resume",
            idempotency_key="probe:resume",
            holder_reference="resume:gc-race",
        )
    assert operation == "reserve"
    return host._gc_reservations.reserve(
        candidate,
        lifecycle=host.packages,
        operation_id="probe:reserve",
        idempotency_key="probe:reserve",
    )


def _gc_reference_contender(root, operation, channel):
    from loushang.harness.journal import (
        DURABLE_LOCKED_JOURNAL,
        JournalLockUnavailable,
        journal_file_lock,
    )
    from loushang.harness.plugin_management.package_lifecycle import (
        PluginPackageLifecycleError,
    )

    layout = resolve_ephemeral_coding_plugin_lifecycle_state_layout(
        root / "state",
        cwd=root / "workspace",
    )
    host = build_coding_plugin_lifecycle(layout)
    try:
        host.complete_startup_recovery()
        (candidate,) = host.packages.gc_candidates()
        channel.send(candidate.package_revision.to_dict())
        assert channel.recv() == "commit"
        with pytest.raises(JournalLockUnavailable):
            with journal_file_lock(
                host._gc_reservations.path,
                "exclusive",
                blocking=False,
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            ):
                pytest.fail("competing writer reached an unprotected commit")
        channel.send("locked")
        with pytest.raises(PluginPackageLifecycleError) as rejected:
            _race_package_reference(host, candidate, operation)
        channel.send(rejected.value.code)
    finally:
        host.release_owned_process_startup_lease()
        channel.close()


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux journal locks")
@pytest.mark.parametrize("winner", ["pin", "reserve"])
def test_gc_pin_reservation_commit_race(managed, tmp_path, monkeypatch, winner):
    import multiprocessing

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))
    cycle(managed, 81)
    key = managed.installation_key("coding.base")
    _toggle(managed, key, "disable")
    managed.reconcile_retirements()
    _toggle(managed, key, "remove")
    managed.complete_startup_recovery()
    managed.prepare_gc_writer_epoch()
    gate = managed._gc_reservations
    if winner == "pin":
        ledger, method = managed.packages, "_append_and_apply_unlocked"
        other, code = "reserve", "invalid_plugin_package_lifecycle_transition"
    else:
        ledger, method = gate, "_append_unlocked"
        other, code = "pin", "plugin_package_gc_reserved"
    context = multiprocessing.get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(
        target=_gc_reference_contender, args=(tmp_path, other, child)
    )
    process.start()
    child.close()

    def receive():
        assert parent.poll(60)
        try:
            return parent.recv()
        except EOFError:
            process.join(10)
            raise

    append = getattr(ledger, method)

    def at_commit(*args, **kwargs):
        parent.send("commit")
        assert receive() == "locked"
        return append(*args, **kwargs)

    try:
        revision = receive()
        (candidate,) = managed.packages.gc_candidates()
        assert revision == candidate.package_revision.to_dict()
        with monkeypatch.context() as patch:
            patch.setattr(ledger, method, at_commit)
            result = _race_package_reference(managed, candidate, winner)
        assert receive() == code
        process.join(30)
        assert process.exitcode == 0
        assert gate.snapshot().active == ((result,) if winner == "reserve" else ())
        assert managed.packages.snapshot().open_pins == (
            (result,) if winner == "pin" else ()
        )
    finally:
        if process.is_alive():
            process.kill()
            process.join(30)
        parent.close()


def test_first_session_after_switch_without_instance_index(managed):
    from contextlib import nullcontext
    from unittest.mock import patch

    older = acquire(managed, 1)
    key = older.installation_key
    _toggle(managed, key, "disable")
    _toggle(managed, key, "enable")
    runtime = managed.instances
    pending = runtime.pending_predecessor(key)
    assert pending.instance_revision_ref == older.instance_revision_ref
    with (
        patch.object(
            runtime, "_session_index", side_effect=lambda **kw: nullcontext(None)
        ),
        patch.object(runtime, "begin_drain", wraps=runtime.begin_drain) as transition,
    ):
        newer = acquire(managed, 2)
        transition.assert_called_once_with(pending)
        newer.close()
    view = runtime.snapshot()
    assert view.instance(older.instance_revision_ref).state == "DRAINING"
    assert view.instance(newer.instance_revision_ref).state == "ACTIVE"
    older.close()
    managed.reconcile_retirements()
    assert runtime.snapshot().instance(older.instance_revision_ref).state == "RETIRED"


@pytest.mark.parametrize(
    ("journal", "change"),
    [
        (kind, change)
        for kind in ("owner", "instance")
        for change in ("append", "prefix", "suffix", "replace")
    ]
    + [("instance", "dependencies")],
)
def test_staged_import_rebinds_only_verified_bytes(
    managed, monkeypatch, journal, change
):
    ledger = managed.owner_evidence if journal == "owner" else managed.instances
    path = ledger.path
    for i in range(3):
        cycle(managed, i)
    # Force a fresh paged import and stop with a nonterminal prefix.
    initial = path.with_suffix(".initial")
    initial.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    initial.chmod(0o600)
    initial.replace(path)
    lines = path.read_bytes().splitlines(keepends=True)
    for revision in range(1, 4):
        assert ledger.prepare_index_page(budget_bytes=1) == (False, revision)
    offset = sum(map(len, lines[:3]))
    if change == "replace":
        replacement = path.with_suffix(".replacement")
        replacement.write_bytes(path.read_bytes())
        replacement.chmod(0o600)
        replacement.replace(path)
    if change == "dependencies":
        with ledger._desired_state.path.open("ab") as stream:
            stream.write(b" \n")
    if change in ("prefix", "suffix"):
        with path.open("r+b") as stream:
            stream.seek(0 if change == "prefix" else offset)
            stream.write(b"!")
    with path.open("ab") as stream:
        stream.write(b" \n")

    pages = []
    original = _lookup.JournalIndex.source_page

    def trace(index, *args, **kwargs):
        if index.paths[0] == path:
            pages.append(index.offset)
        return original(index, *args, **kwargs)

    monkeypatch.setattr(_lookup.JournalIndex, "source_page", trace)
    if change in ("prefix", "suffix"):
        with pytest.raises(RuntimeError, match="corrupt|invalid|decode"):
            ledger.prepare_session_index()
        assert pages == [0 if change == "prefix" else offset]
        return
    assert ledger.prepare_session_index() == len(lines)
    assert pages == [offset if change == "append" else 0]
    with (
        _lookup.journal_index(path) if journal == "owner" else ledger._session_index()
    ) as index:
        assert index.current
        with path.open("rb") as stream:
            size = path.stat().st_size
            assert _lookup._hash_page(stream, 0, bytes(32), size, None) == (
                size,
                index.committed_digest,
            )
    cycle(managed, 10)


@pytest.mark.parametrize("window", ["before-hash", "before-checkpoint"])
def test_growth_cannot_certify_changed_dependencies(managed, monkeypatch, window):
    ledger = managed.instances
    cycle(managed, 31)
    with ledger.path.open("ab") as stream:
        stream.write(b" \n")
    changed = False

    def change_source():
        nonlocal changed
        changed = True
        with ledger._desired_state.path.open("ab") as stream:
            stream.write(b" \n")

    method = "resume_growth" if window == "before-hash" else "checkpoint"
    original = getattr(_lookup.JournalIndex, method)

    def interleave(index, *args, **kwargs):
        if not changed and index.paths[0] == ledger.path:
            change_source()
        return original(index, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, method, interleave)
        with pytest.raises(OSError, match="changed"):
            ledger.prepare_index_page(budget_bytes=1048576)
    assert changed
    with ledger._session_index() as index:
        assert not index.current and not index.offset
    # Both the primary and a secondary changed. Rebuild under fresh evidence.
    assert ledger.prepare_index_page(budget_bytes=1) == (False, 1)
    assert ledger.prepare_session_index() == 3


def test_writer_drain_dormant_preindex_handles(managed, tmp_path, drain_bridge):
    """An idle descriptor can write after all metadata comparisons succeed."""
    import subprocess

    _extract_old_writer(tmp_path)
    cycle(managed, 1)
    layout = managed.layout
    managed.release_owned_process_startup_lease()
    layout.package_install_root.mkdir(exist_ok=True)
    package = layout.package_install_root / "stored"
    package.write_bytes(b"package")
    script = (
        _OLD_SETUP
        + """
for path in (layout.owner_generation_evidence, layout.package_install_root / 'stored'):
    with path.open("r+b", buffering=0):
        print("writable", flush=True)
        assert input() == "next"
    with path.open("rb"):
        print("reader", flush=True)
        assert input() == "next"
"""
    )
    with subprocess.Popen(
        [sys.executable, "-I", "-B", "-c", script],
        cwd=tmp_path,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as old:
        try:
            for path in (layout.owner_generation_evidence, package):
                before = path.stat()
                assert old.stdout.readline().strip() == "writable"
                with pytest.raises(RuntimeError, match="writable handle"):
                    drain_bridge.rehearse_writer_drain(layout)
                assert path.stat().st_ctime_ns == before.st_ctime_ns
                print("next", file=old.stdin, flush=True)
                assert old.stdout.readline().strip() == "reader"
                report = drain_bridge.rehearse_writer_drain(layout)
                assert not report["cutover"] and not report["permanent_exclusion"]
                assert report["verified_staging"]["package"]["lease_checks"] >= 1
                assert report["verified_staging"]["journal"]["lease_checks"] >= 2
                print("next", file=old.stdin, flush=True)
            assert old.wait(timeout=30) == 0
        finally:
            if old.poll() is None:
                old.kill()
    assert package.read_bytes() == b"package"
    assert not list(drain_bridge.resolve_platform_paths().cache.glob("drain-*"))


@pytest.mark.parametrize(
    "fault", ["timeout", "killed", "unsupported", "partial", "late"]
)
def test_writer_drain_lease_probe_failure_is_closed(
    managed, drain_bridge, monkeypatch, fault
):
    import subprocess

    cycle(managed, 1)
    layout = managed.layout
    managed.release_owned_process_startup_lease()
    layout.package_install_root.mkdir(exist_ok=True)
    package = layout.package_install_root / "stored"
    package.write_bytes(b"package")
    cache = drain_bridge.resolve_platform_paths().cache
    original = subprocess.run
    observed = []

    def inject(cmd, **kwargs):
        if "_session_read_leases.py" not in str(cmd):
            return original(cmd, **kwargs)
        observed.extend(kwargs["pass_fds"])
        if fault == "timeout":
            raise subprocess.TimeoutExpired(cmd, 30)
        if fault == "late":
            result = original(cmd, **kwargs)
            package.write_bytes(b"changed")
            return result
        codes = {"killed": -9, "unsupported": 1, "partial": 0}
        return subprocess.CompletedProcess(cmd, codes[fault], "0", "incomplete")

    with monkeypatch.context() as patch:
        patch.setattr(subprocess, "run", inject)
        with pytest.raises(RuntimeError, match="lease check"):
            drain_bridge.rehearse_writer_drain(layout)
    assert observed
    for fd in observed:
        with pytest.raises(OSError):
            os.fstat(fd)
    assert not list(cache.glob("drain-*"))
    with package.open("r+b"):
        pass
    assert not drain_bridge.rehearse_writer_drain(layout)["cutover"]


def test_writer_drain_lease_break_releases_source(tmp_path, drain_bridge):
    import subprocess

    # Interrupt the helper with a real conflicting nonblocking open between
    # acquisition and verification. Keep SIGIO isolated from the test runner.
    path = tmp_path / "data"
    path.write_bytes(b"before")
    script = """
import fcntl, os, sys
sys.path.insert(0, sys.argv[1])
from _session_read_leases import check

original = fcntl.fcntl
path = sys.argv[2]
breaks = []
def interrupt(fd, op, *args):
    if op == fcntl.F_GETLEASE:
        try:
            writable = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
        except BlockingIOError:
            breaks.append(fd)
        else:
            os.close(writable)
            raise AssertionError("Writer bypassed read lease")
    return original(fd, op, *args)

fcntl.fcntl = interrupt
with open(path, 'rb') as source:
    try:
        check([source.fileno()])
    except BlockingIOError:
        assert breaks == [source.fileno()]
    else:
        raise AssertionError("Did not detect pending writer")
    assert original(source.fileno(), fcntl.F_GETLEASE) == fcntl.F_UNLCK
    os.close(os.open(path, os.O_WRONLY | os.O_NONBLOCK))
"""
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-B",
            "-c",
            script,
            str(Path(drain_bridge.__file__).parent),
            str(path),
        ],
        check=True,
        timeout=30,
    )
    assert path.read_bytes() == b"before"


@pytest.mark.parametrize("late", ["unknown", "existing_lease"])
def test_writer_drain_rechecks_after_lease_probe(
    managed, drain_bridge, monkeypatch, late
):
    from contextlib import ExitStack

    from loushang.harness.journal import journal_file_lock

    cycle(managed, 1)
    layout = managed.layout
    managed.release_owned_process_startup_lease()
    probe = drain_bridge._check_dormant_writers
    lease = next((layout.root / "session-owners").glob("*.lease"))
    with ExitStack() as stack:

        def after_probe(*args):
            probe(*args)
            if late == "unknown":
                (layout.root / "unknown-journal.jsonl").touch()
            else:
                stack.enter_context(
                    journal_file_lock(lease, "exclusive", lock_suffix="")
                )

        monkeypatch.setattr(drain_bridge, "_check_dormant_writers", after_probe)
        error = "unmapped members" if late == "unknown" else "active_os_leases"
        with pytest.raises((ValueError, RuntimeError), match=error):
            drain_bridge.rehearse_writer_drain(layout)


@pytest.fixture
def drain_settings(tmp_path, monkeypatch, drain_bridge):
    from loushang.coding.control.settings_store import coding_workspace_settings_paths
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "project"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    host = build_coding_plugin_lifecycle(layout)
    try:
        host.bootstrap_first_party_default(
            host.installation_key("coding.base"),
            package_revision_ref(
                plugin_id="coding.base",
                plugin_version="1.0.0",
                package_content_digest="a" * 64,
                dependency_lock_digest="b" * 64,
                package_source_identity="embedded:coding.base",
            ),
        )
        cycle(host, 1)
    finally:
        host.release_owned_process_startup_lease()
    paths = coding_workspace_settings_paths(workspace)
    assert all(path.is_relative_to(tmp_path) for path in paths)
    return layout, workspace, paths


def test_writer_drain_cli_settings_sources(drain_settings, monkeypatch, capsys):
    import maintain_session_lifecycle as maintenance

    _, workspace, (user, project) = drain_settings
    monkeypatch.setattr(
        sys, "argv", ["maintain", "--workspace", str(workspace), "--rehearse-drain"]
    )
    maintenance.main()
    result = json.loads(capsys.readouterr().out)
    assert not user.exists() and not project.parent.exists()
    assert result["settings"]["present"] == {"global": False, "project": False}
    user.parent.mkdir(exist_ok=True, parents=True)
    project.parent.mkdir()
    user.write_text('{"disabled_plugins":["private-id"],"unrelated":"secret"}')
    project.write_text('{"plugin_sources":["private-source"]}')
    maintenance.main()
    text = capsys.readouterr().out
    assert all(
        token not in text for token in ("private-id", "private-source", "secret")
    )
    summary = json.loads(text)["settings"]
    assert summary["present"] == {"global": True, "project": True}
    assert summary["disabled_entries"] == summary["configured_keys"] == 1
    assert summary["lease_checks"] == 2
    assert not list(project.parent.glob("*.lock"))


@pytest.mark.parametrize("scope", [0, 1])
@pytest.mark.parametrize("change", ["create", "replace", "restore", "lock", "idle"])
def test_writer_drain_settings_race(
    drain_settings, drain_bridge, monkeypatch, scope, change
):
    from contextlib import ExitStack, contextmanager

    from loushang.harness.journal import JournalLockUnavailable, journal_file_lock

    layout, workspace, paths = drain_settings
    path = paths[scope]
    path.parent.mkdir(exist_ok=True, parents=True)
    if change != "create":
        path.write_text('{"disabled_plugins":["coding.base"]}')
    drain = drain_bridge._drained_sources

    @contextmanager
    def race(*args):
        with drain(*args) as count:
            if change == "create":
                path.write_text("{}")
            if change == "replace":
                other = path.with_suffix(".new")
                other.write_bytes(path.read_bytes())
                other.replace(path)
            if change == "restore":
                old = path.stat()
                data = path.read_bytes()
                path.write_text("{}")
                path.write_bytes(data)
                os.utime(path, ns=(old.st_atime_ns, old.st_mtime_ns))
            yield count

    with ExitStack() as stack:
        if change == "lock":
            stack.enter_context(
                journal_file_lock(path, "exclusive", lock_suffix=".config.lock")
            )
        if change == "idle":
            stack.enter_context(path.open("r+b"))
        monkeypatch.setattr(drain_bridge, "_drained_sources", race)
        with pytest.raises(
            (RuntimeError, JournalLockUnavailable),
            match="settings changed|writable handle|unavailable",
        ):
            drain_bridge.rehearse_writer_drain(layout, workspace=workspace)
    monkeypatch.setattr(drain_bridge, "_drained_sources", drain)
    assert not drain_bridge.rehearse_writer_drain(layout, workspace=workspace)[
        "cutover"
    ]


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate",
        "unknown",
        "type",
        "limit",
        "symlink",
        "parent",
        "alias",
        "fifo",
        "mismatch",
        "missing",
    ],
)
def test_writer_drain_refuses_unsafe_settings(
    drain_settings, drain_bridge, fault, monkeypatch
):
    layout, workspace, (_, path) = drain_settings
    other = workspace / "real"
    other.mkdir()
    secret = other / "settings.json"
    secret.write_text('{"unrelated":"sensitive"}')
    if fault == "parent":
        path.parent.symlink_to(other, target_is_directory=True)
    else:
        path.parent.mkdir()
    if fault == "duplicate":
        path.write_text('{"disabled_plugins":[],"disabled_plugins":[]}')
    elif fault == "unknown":
        path.write_text('{"unsupported_plugin_key":[]}')
    elif fault == "type":
        path.write_text('{"plugin_sources":"sensitive"}')
    elif fault == "limit":
        with path.open("wb") as stream:
            stream.truncate(4 * 1024 * 1024 + 1)
    elif fault == "symlink":
        path.symlink_to(secret)
    elif fault == "alias":
        os.link(secret, path)
    elif fault == "fifo":
        os.mkfifo(path)
    elif fault == "mismatch":
        workspace = other
    elif fault == "missing":
        workspace = None

    monkeypatch.setattr(
        drain_bridge,
        "build_coding_plugin_lifecycle",
        lambda *a, **kw: pytest.fail("admitted invalid settings"),
    )
    with pytest.raises((OSError, ValueError)) as caught:
        drain_bridge.rehearse_writer_drain(layout, workspace=workspace)
    assert "sensitive" not in str(caught.value)


def test_writer_drain_settings_existing_lock_is_held(
    drain_settings, drain_bridge, monkeypatch
):
    from contextlib import contextmanager

    from loushang.harness.journal import JournalLockUnavailable, journal_file_lock

    layout, workspace, paths = drain_settings
    for path in paths:
        with journal_file_lock(path, "exclusive", lock_suffix=".config.lock"):
            path.write_text("{}")
    drain = drain_bridge._drained_sources

    @contextmanager
    def check(*args):
        with drain(*args) as count:
            for path in paths:
                with pytest.raises(JournalLockUnavailable):
                    with journal_file_lock(
                        path,
                        "exclusive",
                        blocking=False,
                        create=False,
                        lock_suffix=".config.lock",
                    ):
                        pytest.fail("write lock was available during observation")
            yield count

    monkeypatch.setattr(drain_bridge, "_drained_sources", check)
    assert (
        drain_bridge.rehearse_writer_drain(layout, workspace=workspace)["settings"][
            "lease_checks"
        ]
        == 2
    )


def _stale_request(managed, *, update=False, operation="stale"):
    from loushang.harness.plugin_management import (
        PluginManagementCommandV1,
        PluginManagementUpdateCommandV2,
    )

    key = managed.installation_key("coding.base")
    options = dict(
        operation_id=operation,
        expected_inventory_revision=0,
        installation_key=key,
        actor_id="operator",
        policy_revision="policy",
    )
    if not update:
        return PluginManagementCommandV1.for_desired_action("disable", **options)
    current = managed.desired.snapshot().installation(key).selection.package_revision
    return PluginManagementUpdateCommandV2(
        **options,
        idempotency_key="stale-update",
        expected_package_revision=current,
        staged_package_revision=package_revision_ref(
            plugin_id="coding.base",
            plugin_version="2.0.0",
            package_content_digest="e" * 64,
            dependency_lock_digest="d" * 64,
            package_source_identity="embedded:coding.base",
        ),
    )


@pytest.mark.parametrize("update", [False, True])
def test_management_rejection_preserves_session_checkpoint(
    managed, monkeypatch, update
):
    from loushang.harness.plugin_management.service import PluginManagementService

    cycle(managed, 1)
    service = managed.management
    assert service.recover(session_start=True) == ()
    command = _stale_request(managed, update=update)
    failed = service.submit(command)
    assert failed.result.error_code == "plugin_inventory_revision_conflict"
    assert service.submit(command) == failed

    def forbidden(*args, **kwargs):
        pytest.fail("Session replayed management history after a terminal rejection")

    with monkeypatch.context() as patch:
        patch.setattr(PluginManagementService, "_load_and_replay_unlocked", forbidden)
        patch.setattr(type(managed.instances), "_load_sources", forbidden)
        patch.setattr(type(managed.instances), "_controls", forbidden)
        patch.setattr(type(managed.desired), "_load_and_replay_unlocked", forbidden)
        fresh = build_coding_plugin_lifecycle(managed.layout)
        try:
            assert fresh.management.recover(session_start=True) == ()
            cycle(fresh, 2)
        finally:
            fresh.release_owned_process_startup_lease()


@pytest.mark.parametrize(
    "source",
    ["desired_state", "retirement_intents", "retirement_sets", "management_operations"],
)
def test_management_replay_cannot_stamp_replaced_source(managed, monkeypatch, source):
    service = managed.management
    path = getattr(managed.layout, source)
    changed = []
    with _lookup.journal_index(
        service.operation_journal_path.resolve(),
        managed.layout.desired_state,
        managed.layout.retirement_intents,
        managed.layout.retirement_sets,
        gate=service.gc_gate,
    ) as index:
        index.seal.unlink(missing_ok=True)
    save = _lookup.JournalIndex.checkpoint

    def race(index, *args, **kwargs):
        if index.paths[0] == service.operation_journal_path:
            changed.append(True)
            replacement = path.with_name("replacement")
            replacement.write_bytes(path.read_bytes() if path.exists() else b"")
            replacement.replace(path)
        return save(index, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "checkpoint", race)
        assert service.recover(session_start=True) == ()
    assert changed
    with _lookup.journal_index(
        service.operation_journal_path.resolve(),
        managed.layout.desired_state,
        managed.layout.retirement_intents,
        managed.layout.retirement_sets,
        gate=service.gc_gate,
    ) as index:
        assert not index.current
    assert service.recover(session_start=True) == ()


def test_management_rejection_cannot_hide_prior_desired_operation(managed):
    from dataclasses import replace

    from loushang.harness.plugin_management.service import PluginManagementError

    service = managed.management
    rejected = _stale_request(managed, operation="prior-desired")
    managed.desired.commit(
        replace(
            rejected.mutation,
            expected_inventory_revision=managed.desired.snapshot().inventory_revision,
            idempotency_key="prior-desired-only",
        )
    )
    assert service.recover(session_start=True) == ()
    assert (
        service.submit(rejected).result.error_code
        == "plugin_management_operation_conflict"
    )
    with pytest.raises(PluginManagementError, match="failure conflicts with desired"):
        service.recover(session_start=True)


@pytest.mark.parametrize("fault", ["pending", "replaced", "lost-append", "seal"])
def test_management_rejection_requires_exact_previous_checkpoint(
    managed, monkeypatch, fault
):
    service = managed.management
    cycle(managed, 1)
    assert service.recover(session_start=True) == ()
    rejected = _stale_request(managed)
    if fault == "pending":
        other = managed.installation_key("coding.lsp.default")
        managed.bootstrap_first_party_default(
            other,
            package_revision_ref(
                plugin_id="coding.lsp.default",
                plugin_version="1.0.0",
                package_content_digest="c" * 64,
                dependency_lock_digest="d" * 64,
                package_source_identity="embedded:coding.lsp.default",
            ),
        )

        def interrupt(*args):
            raise OSError("incomplete retirement")

        with monkeypatch.context() as patch:
            patch.setattr(service, "_handoff_retirement", interrupt)
            with pytest.raises(OSError, match="incomplete retirement"):
                _toggle(managed, other, "disable")

    advance = service._advance_session_views

    def interfere(batch, *args):
        if fault == "lost-append":
            batch.counts[service.operation_journal_path] -= 1
        if fault == "replaced":
            source = managed.desired.path
            other = source.with_suffix(".new")
            other.write_bytes(source.read_bytes())
            other.replace(source)
        advance(batch, *args)

    def lost_checkpoint(*args, **kwargs):
        raise OSError("lost seal")

    with monkeypatch.context() as patch:
        patch.setattr(service, "_advance_session_views", interfere)
        if fault == "seal":
            patch.setattr(_lookup.JournalIndex, "checkpoint", lost_checkpoint)
        assert (
            service.submit(rejected).result.error_code
            == "plugin_inventory_revision_conflict"
        )

    with _lookup.journal_index(
        service.operation_journal_path.resolve(),
        managed.layout.desired_state,
        managed.layout.retirement_intents,
        managed.layout.retirement_sets,
        gate=service.gc_gate,
    ) as index:
        assert not index.current
    recovered = service.recover(session_start=True)
    if fault == "pending":
        [terminal] = recovered
        assert terminal.result.transition.mutation.installation_key == other
    else:
        assert not recovered
    assert service.recover(session_start=True) == ()
    cycle(managed, 2)


def _gc_history(managed, count, *, blocked=False):
    from loushang.harness.plugin_management.gc import reservation as gc
    from loushang.harness.plugin_management.package_lifecycle import (
        PluginPackageGcCandidateV1,
    )

    package = (
        managed.desired.snapshot()
        .installation(managed.installation_key("coding.base"))
        .selection.package_revision
    )
    candidate = PluginPackageGcCandidateV1.create(
        package_revision=package,
        desired_inventory_revision=3,
        instance_runtime_revision=2,
        package_journal_revision=1,
        recovery_barrier_id="c" * 64,
    )
    with managed._gc_reservations.path.open("w") as stream:
        for i in range(count):
            key = f"reserve-{i}"
            reservation = gc._reservation_id(candidate, key, key)
            event = gc.PluginPackageGcReservationEventV1(
                2 * i + 1, "reserved", reservation, candidate, key, key
            )
            print(json.dumps(event.to_dict()), file=stream)
            if blocked and i == count - 1:
                break
            cancel = f"cancel-{i}"
            event = gc.PluginPackageGcReservationEventV1(
                2 * i + 2, "cancelled", reservation, None, cancel, cancel, "test"
            )
            print(json.dumps(event.to_dict()), file=stream)
    return package


@pytest.mark.parametrize("blocked", [False, True])
def test_session_gc_history_uses_exact_package_key(managed, monkeypatch, blocked):
    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeError,
    )

    cycle(managed, 1)
    _gc_history(managed, 100 if blocked else 10_000, blocked=blocked)
    managed.management.recover(session_start=True)
    gate = managed._gc_reservations

    def forbidden(*args, **kwargs):
        pytest.fail("Session replayed Package GC history")

    with monkeypatch.context() as patch:
        patch.setattr(type(gate), "_replay_unlocked", forbidden)
        other = build_coding_plugin_lifecycle(managed.layout)
        try:
            if blocked:
                with pytest.raises(PluginInstanceRuntimeError, match="reserved for GC"):
                    acquire(other, 2)
            else:
                cycle(other, 2)
        finally:
            other.release_owned_process_startup_lease()


def test_session_gc_index_advances_without_reopening_delete(managed, monkeypatch):
    cycle(managed, 71)
    key = managed.installation_key("coding.base")
    _toggle(managed, key, "disable")
    managed.reconcile_retirements()
    _toggle(managed, key, "remove")
    managed.complete_startup_recovery()
    managed.prepare_gc_writer_epoch()
    [candidate] = managed.packages.gc_candidates()
    gate = managed._gc_reservations
    first = _race_package_reference(managed, candidate, "reserve")
    with gate._session_guard() as view:
        assert candidate.package_revision in view

    def check(expected):
        with monkeypatch.context() as patch:
            patch.setattr(
                gate, "_replay_unlocked", lambda **kw: pytest.fail("GC replay")
            )
            with gate._session_guard() as current:
                assert (candidate.package_revision in current) == expected

    gate.cancel(
        first.reservation_id,
        operation_id="cancel",
        idempotency_key="cancel",
        reason_code="probe",
    )
    check(False)
    second = gate.reserve(
        candidate,
        lifecycle=managed.packages,
        operation_id="again",
        idempotency_key="again",
    )
    check(True)
    gate.begin_delete(
        second.reservation_id,
        lifecycle=managed.packages,
        target_settlement_ids=("f" * 64,),
        operation_id="start",
        idempotency_key="start",
    )
    check(True)
    assert gate.snapshot().active == (second,)


@pytest.mark.parametrize(
    "fault",
    ["corrupt", "seal", "old-writer", "missing-row", "extra-row", "unavailable"],
)
def test_session_gc_index_requires_current_journal(managed, monkeypatch, fault):
    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeError,
    )
    from loushang.harness.plugin_management.package_gc_reservation import (
        _SESSION_SCHEMA,
        PluginPackageGcReservationError,
    )

    cycle(managed, 1)
    gate = managed._gc_reservations
    blocked = fault in {"seal", "missing-row", "unavailable"}
    package = _gc_history(managed, 4, blocked=blocked)
    with gate._session_guard() as initial:
        assert (package in initial) == blocked
    if fault == "corrupt":
        with gate.path.open("ab") as stream:
            stream.write(b'{"invalid":1}\n')
        with pytest.raises(PluginPackageGcReservationError):
            acquire(managed, 2)
        return
    if fault == "old-writer":
        _gc_history(managed, 5, blocked=True)
    elif fault == "unavailable":

        def fail(*args, **kwargs):
            raise OSError("cache unavailable")

        monkeypatch.setattr(_lookup.sqlite3, "connect", fail)
    else:
        with _lookup.journal_index(gate.path, schema=_SESSION_SCHEMA) as index:
            if fault == "seal":
                index.seal.unlink()
            else:
                if fault == "missing-row":
                    index.db.execute("DELETE FROM entries WHERE kind='reserved'")
                else:
                    index.put("reserved", "extra", "")
                index._commit_and_seal()
        if fault != "seal":
            monkeypatch.syspath_prepend(
                str(Path(__file__).resolve().parents[2] / "scripts/dev")
            )
            from _session_migration import verify_migration

            with pytest.raises(RuntimeError, match="reserved"):
                verify_migration(managed)
            return
    with pytest.raises(PluginInstanceRuntimeError, match="reserved for GC"):
        acquire(managed, 2)


def test_session_gc_replaced_during_replay(managed, monkeypatch):
    from loushang.harness.plugin_management.package_gc_reservation import (
        PluginPackageGcReservationError,
    )

    cycle(managed, 1)
    package = _gc_history(managed, 3)
    gate = managed._gc_reservations
    replay = type(gate)._replay_unlocked

    def change(self):
        result = replay(self)
        _gc_history(managed, 4, blocked=True)
        return result

    with monkeypatch.context() as patch:
        patch.setattr(type(gate), "_replay_unlocked", change)
        with pytest.raises(PluginPackageGcReservationError, match="changed during replay"):
            with gate._session_guard():
                pytest.fail("admitted obsolete GC state")
    with gate._session_guard() as current:
        assert package in current


def test_import_scalar_validation_keeps_exact_wire_contract():
    from loushang.foundation.json import JsonValueError, require_json_mapping
    from loushang.harness.plugin_management.records import _require_digest
    from loushang.harness.resources.plugins._strict_json import StrictPluginJsonCodec

    class CustomInt(int):
        pass

    class CustomString(str):
        pass

    source = {"n": None, "flag": False, "revision": -(2**63), "upper": 2**64}
    copy = require_json_mapping(source)
    assert copy == source and copy is not source
    with pytest.raises(JsonValueError) as invalid:
        require_json_mapping({"child": {"revision": CustomInt(1)}})
    assert invalid.value.path == "value.child.revision"
    with pytest.raises(JsonValueError):
        require_json_mapping({"\ud800": None})
    for digest in ("0" * 64, "f" * 64, CustomString("d" * 64)):
        _require_digest(digest, name="digest")
    for bad in ("f" * 63, "0" * 64 + "\n", "１" * 64, "A" * 64, b"0" * 64):
        with pytest.raises(ValueError, match="lowercase SHA-256"):
            _require_digest(bad, name="digest")
    payload = {"status": "ok", "nested": [{"label": "中文", "id": "ab"}]}
    assert StrictPluginJsonCodec.encode(payload) == json.dumps(
        payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode()


def _local_base_lease(managed, tag):
    lease = managed.acquire_session(
        managed.installation_key("coding.base"),
        session_id=tag,
        lease_attempt_id=tag,
        owner_contributions=(),
        session_owner_id=tag,
    )
    lease._bind_local_registrations((("commands.session", ("coding.standard",)),))
    return lease


def test_local_close_does_not_import_historical_owners(tmp_path, monkeypatch):
    from test_plugin_lifecycle import _lifecycle, _managed_base, _materializer

    host = _lifecycle(tmp_path)
    materializer = _materializer(tmp_path)
    _managed_base(
        tmp_path, session_id="seed", materializer=materializer, lifecycle=host
    ).close()
    cycle(host, 9)
    owner = host.owner_evidence
    with owner._read_owner_index() as (_, index):
        index.seal.unlink()

    def unexpected(*args, **kwargs):
        pytest.fail("opened historical owner index on a fresh local registration")

    from loushang.harness.session.plugin_lifecycle import _owner_evidence

    with monkeypatch.context() as patch:
        patch.setattr(_owner_evidence, "journal_index", unexpected)
        assembly = _managed_base(
            tmp_path, session_id="local", materializer=materializer, lifecycle=host
        )
        assembly.close()


def test_local_close_retried_acquisition_requires_existing_owner(managed):
    first = _local_base_lease(managed, "same")
    managed.prepare_session_owner_generations(first.family, receipts(42))
    retry = _local_base_lease(managed, "same")
    assert retry.family == first.family
    with pytest.raises(RuntimeError, match="cleanup remains pending"):
        retry.close()
    managed.retire_session_owner_generations(first.family, receipts(42))
    retry.close()
    first.close()


def test_local_close_rejects_disappearing_owner_evidence(managed):
    cycle(managed, 1)
    local = _local_base_lease(managed, "lost")
    managed.prepare_session_owner_generations(local.family, receipts(42))
    path = managed.owner_evidence.path
    moved = path.with_suffix(".moved")
    path.rename(moved)
    try:
        with pytest.raises(RuntimeError, match="missing"):
            local.close()
        assert managed.instances.session_page(after="", limit=1) == (local.family,)
    finally:
        moved.rename(path)
    managed.retire_session_owner_generations(local.family, receipts(42))
    local.close()


@pytest.mark.parametrize("timing", ["acquire", "release"])
def test_local_close_durable_writer_wins_handoff(managed, monkeypatch, timing):
    cycle(managed, 1)
    runtime = managed.instances
    acquire_family = runtime.acquire_current_family
    release = runtime.release_leaf

    def publish(family):
        managed.prepare_session_owner_generations(family, receipts(54))
        with managed.owner_evidence._read_owner_index() as (_, index):
            index.seal.unlink()

    def race_acquire(*args, **kwargs):
        family = acquire_family(*args, **kwargs)
        publish(family)
        return family

    def race_release(*args, **kwargs):
        publish(local.family)
        return release(*args, **kwargs)

    with monkeypatch.context() as patch:
        if timing == "acquire":
            patch.setattr(runtime, "acquire_current_family", race_acquire)
        local = _local_base_lease(managed, timing)
        if timing == "release":
            patch.setattr(runtime, "release_leaf", race_release)
        with pytest.raises(RuntimeError, match="cleanup remains pending"):
            local.close()
    assert runtime.session_page(after="", limit=1) == (local.family,)
    managed.retire_session_owner_generations(local.family, receipts(54))
    local.close()
    assert runtime.session_page(after="", limit=1) == ()


def test_local_close_changed_corrupt_source_fails_closed(managed):
    from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
        CodingOwnerGenerationEvidenceError,
    )

    cycle(managed, 1)
    local = _local_base_lease(managed, "damaged")
    path = managed.owner_evidence.path
    before = path.read_bytes()
    path.write_bytes(before + b'{"unrecognized":true}\n')
    try:
        with pytest.raises(CodingOwnerGenerationEvidenceError, match="corrupt"):
            local.close()
        assert managed.instances.session_page(after="", limit=1) == (local.family,)
    finally:
        path.write_bytes(before)
    local.close()


def test_import_does_not_materialize_closed_page_memberships(managed, monkeypatch):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceLeaseFamilyReleaseV1,
    )

    runtime = managed.instances
    parent = acquire(managed, 21)
    child = runtime.derive_agent_membership(
        parent.family.family_id,
        operation_id="child-op",
        idempotency_key="child-key",
        holder_reference="child",
    )
    retained = acquire(managed, 22)
    runtime.release_family(
        PluginInstanceLeaseFamilyReleaseV1(
            family_id=child.family_id,
            operation_id="end-child",
            idempotency_key="end-child-key",
            release_reference="closed",
        )
    )
    parent.close()
    cycle(managed, 23)

    def rows():
        with runtime._session_index() as index:
            assert index.current
            result = index.db.execute(
                "SELECT * FROM entries ORDER BY kind, key, rev"
            ).fetchall()
            index.seal.unlink()
            return result

    # Establish a reference where each acquisition crosses a checkpoint.
    rows()
    while not runtime.prepare_index_page(budget_bytes=1)[0]:
        pass
    expected = rows()
    edges = []
    put = _lookup.JournalIndex.put

    def observe(index, kind, key, value, rev=0):
        if index.paths[0] == runtime.path and kind in {
            "member",
            "open",
            "holder",
            "child",
        }:
            edges.append((kind, key if kind == "open" else value))
        return put(index, kind, key, value, rev)

    with monkeypatch.context() as patch:
        patch.setattr(_lookup.JournalIndex, "put", observe)
        assert runtime.prepare_index_page(budget_bytes=1024 * 1024)[0]
    assert rows() == expected
    assert edges == [
        (kind, retained.family.family_id) for kind in ("member", "open", "holder")
    ]
    assert runtime.prepare_session_index() == 8
    assert runtime.session_page(after="", limit=4) == (retained.family,)
    with pytest.raises(RuntimeError, match="already released"):
        acquire(managed, 21)
    retained.close()


def test_import_copies_instance_event_once_and_checks_nested_records(
    managed, monkeypatch
):
    from copy import deepcopy

    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRuntimeEventV1,
        PluginInstanceRuntimeRecordCodecError,
    )
    from loushang.harness.plugin_management.model import records

    cycle(managed, 1)
    _, opened, closed = managed.instances.events()
    original = records.require_json_mapping
    copies = []

    def copy(value, *, name):
        copies.append(name)
        return original(value, name=name)

    with monkeypatch.context() as patch:
        patch.setattr(records, "require_json_mapping", copy)
        for event in (opened, closed):
            payload = event.to_dict()
            before = deepcopy(payload)
            assert PluginInstanceRuntimeEventV1.from_dict(payload) == event
            assert payload == before
        assert copies == ["Plugin Instance runtime event"] * 2

    for steps, bad in (
        (("family", "members", 0, "memberVersion"), True),
        (("family", "members", 0, "packageRevision", "dependencyLockDigest"), "A" * 64),
        (("family", "members", 0, "installationKey", "scopeId"), "\ud800"),
        (("family", "members", 0, "installationKey", "scopeId"), "foreign"),
        (("family", "members", 0, "installationKey", "schemaVersion"), 1.0),
        (("family", "members", 0, "leaseId"), "a" * 64),
        (("family", "members", 0), []),
        (("family", "familyVersion"), False),
        (("family", "junk"), 42),
        (("family",), 0),
        (("release", "releaseVersion"), True),
        (("release", "familyId"), "z" * 64),
    ):
        payload = (closed if steps[0] == "release" else opened).to_dict()
        target = payload
        for key in steps[:-1]:
            target = target[key]
        target[steps[-1]] = bad
        with pytest.raises(PluginInstanceRuntimeRecordCodecError):
            PluginInstanceRuntimeEventV1.from_dict(payload)


def test_import_closed_page_still_rejects_parent_before_child(managed):
    from dataclasses import replace

    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceLeaseFamilyReleaseV1,
    )

    runtime = managed.instances
    parent = acquire(managed, 1)
    child = runtime.derive_agent_membership(
        parent.family.family_id,
        operation_id="derive",
        idempotency_key="derive",
        holder_reference="agent",
    )
    runtime.release_family(
        PluginInstanceLeaseFamilyReleaseV1(
            family_id=child.family_id,
            operation_id="dispose",
            idempotency_key="dispose",
            release_reference="closed",
        )
    )
    parent.close()
    records = list(runtime.events())
    records[-1], records[-2] = records[-2], records[-1]
    runtime.path.write_text(
        "".join(
            json.dumps(replace(record, journal_revision=i).to_dict()) + "\n"
            for i, record in enumerate(records, 1)
        )
    )
    with pytest.raises(RuntimeError, match="parent released before child"):
        runtime.prepare_index_page(budget_bytes=1024 * 1024)
    with runtime._session_index() as index:
        assert not index.current


@pytest.mark.parametrize("interleave", ["none", "revoke", "replace", "compete"])
def test_foreground_import_yields_between_instance_pages(
    managed, monkeypatch, interleave
):
    from contextlib import contextmanager

    from loushang.harness.journal import DURABLE_LOCKED_JOURNAL
    from loushang.harness.plugin_management._instance import (
        projection as projection_module,
    )
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )

    for i in range(4):
        cycle(managed, i)
    runtime = managed.instances
    key = managed.installation_key("coding.base")
    ref = managed.desired.snapshot().installation(key).selection.instance_revision_ref
    with runtime._session_index() as index:
        index.seal.unlink()
    source_page = _lookup.JournalIndex.source_page
    lock = projection_module.journal_file_lock
    positions = []
    spans = []
    competing = []

    def tiny(index, budget, **kwargs):
        if index.paths[0] == runtime.path:
            positions.append(index.offset)
            budget = 1
        return source_page(index, budget, **kwargs)

    @contextmanager
    def observed(path, *args, **kwargs):
        start = len(positions)
        with lock(path, *args, **kwargs):
            yield
        if path != runtime._operation_path or len(positions) == start:
            return
        spans.append(len(positions) - start)
        if len(spans) != 1:
            return
        for released in (runtime._operation_path, runtime.path):
            with lock(
                released,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                blocking=False,
            ):
                pass
        if interleave == "revoke":
            managed.security._accept(
                (
                    PluginInstanceRevocationV1.create(
                        installation_key=key,
                        instance_revision_ref=ref,
                        operation_id="revoke-during-index",
                        idempotency_key="revoke-during-index",
                        authority_reference="security:admin",
                        reason_code="source_revoked",
                    ),
                )
            )
        elif interleave == "replace":
            path = managed.desired.path
            replacement = path.with_suffix(".other")
            replacement.write_bytes(path.read_bytes())
            replacement.replace(path)
        elif interleave == "compete":
            competing.append(acquire(managed, 23))

    with monkeypatch.context() as patch:
        patch.setattr(projection_module, "journal_file_lock", observed)
        patch.setattr(_lookup.JournalIndex, "source_page", tiny)
        if interleave == "revoke":
            with pytest.raises(RuntimeError, match="security acceptance"):
                acquire(managed, 24)
        else:
            lease = acquire(managed, 24)
            lease.close()
    assert spans and set(spans) == {1}
    assert positions.count(0) == (2 if interleave == "replace" else 1)
    assert len(positions) == (10 if interleave == "replace" else 9)
    assert runtime.session_page(after="", limit=3) == tuple(x.family for x in competing)
    for lease in competing:
        lease.close()
    assert (
        runtime.snapshot().journal_revision
        == {"none": 11, "revoke": 9, "replace": 11, "compete": 13}[interleave]
    )


def test_foreground_import_hashes_legacy_growth_outside_locks(managed, monkeypatch):
    from loushang.harness.journal import DURABLE_LOCKED_JOURNAL, journal_file_lock

    cycle(managed, 1)
    runtime = managed.instances
    with runtime.path.open("ab") as stream:
        stream.write(b" \n")
    reads = []
    original = _lookup._hash_page

    def observed(stream, start, *args):
        for path in (runtime._operation_path, runtime.path):
            with journal_file_lock(
                path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                blocking=False,
            ):
                pass
        reads.append(start)
        return original(stream, start, *args)

    monkeypatch.setattr(_lookup, "_hash_page", observed)
    fresh = _local_base_lease(managed, "hash")
    fresh.close()
    assert reads == [0]


@pytest.mark.parametrize("race", ["steady", "advance", "lost-seal", "switch"])
def test_foreground_import_controls_follow_sealed_cursor(managed, monkeypatch, race):
    cycle(managed, 1)
    key = managed.installation_key("coding.base")
    runtime = managed.instances
    with runtime._session_index() as index:
        index.seal.unlink()
    calls = []
    resumes = []
    step = runtime._index_projection.prepare_index_page
    controls = runtime._controls

    def restore(index):
        resumes.append(index.revision)
        return controls(index)

    def intervene(budget, progress):
        done, revision = step(1, progress)
        calls.append(revision)
        if len(calls) == 1:
            if race == "advance":
                assert step(1, None) == (False, 2)
            elif race == "lost-seal":
                with runtime._session_index() as index:
                    index.seal.unlink()
        if done and race == "switch":
            _toggle(managed, key, "disable")
        return done, revision

    with monkeypatch.context() as patch:
        patch.setattr(runtime, "_controls", restore)
        patch.setattr(runtime._index_projection, "prepare_index_page", intervene)
        if race == "switch":
            with pytest.raises(RuntimeError, match="selection changed|not ACTIVE"):
                acquire(managed, 2)
        else:
            cycle(managed, 2)
    if race == "advance":
        assert calls == [1, 3]
        assert resumes == [1, 2]
    elif race == "lost-seal":
        assert calls == [1, 1, 2, 3]
        assert resumes == []
    elif race == "steady":
        assert calls == [1, 2, 3]
        assert resumes == []
    assert runtime.session_page(after="", limit=1) == ()


@pytest.mark.parametrize("failure", ["sqlite", "space"])
def test_foreground_growth_unavailable_cache_revalidates_authority(
    managed, monkeypatch, failure
):
    import errno
    import sqlite3

    cycle(managed, 1)
    runtime = managed.instances
    with runtime.path.open("ab") as source:
        source.write(b" \n")
    seal = _lookup.JournalIndex._commit_and_seal
    failed = []

    def fail_once(index):
        if index.paths[0] == runtime.path and not failed:
            failed.append(True)
            if failure == "sqlite":
                raise sqlite3.OperationalError("simulated checkpoint failure")
            raise OSError(errno.ENOSPC, "simulated disk full")
        seal(index)

    monkeypatch.setattr(_lookup.JournalIndex, "_commit_and_seal", fail_once)
    cycle(managed, 2)
    assert failed
    assert runtime.prepare_session_index() == 5
    assert runtime.snapshot().journal_revision == 5


def test_foreground_growth_lost_checkpoint_rejects_corrupt_suffix(managed, monkeypatch):
    import errno

    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeError,
    )

    cycle(managed, 1)
    runtime = managed.instances
    with runtime.path.open("ab") as source:
        source.write(b'{"invalid":true}\n')
    seal = _lookup.JournalIndex._commit_and_seal
    failed = []

    def fail_once(index):
        if index.paths[0] == runtime.path and not failed:
            failed.append(True)
            raise OSError(errno.ENOSPC, "simulated disk full")
        seal(index)

    monkeypatch.setattr(_lookup.JournalIndex, "_commit_and_seal", fail_once)
    before = runtime.path.read_bytes()
    with pytest.raises(PluginInstanceRuntimeError, match="cannot be decoded"):
        acquire(managed, 2)
    assert failed and runtime.path.read_bytes() == before
    with runtime._session_index() as index:
        assert not index.current


def test_foreground_import_reuses_open_index_for_stable_sources(managed, monkeypatch):
    runtime = managed.instances
    cycle(managed, 1)
    with runtime._session_index() as index:
        index.seal.unlink()
    reads = []
    page = runtime._index_projection.prepare_index_page
    open_index = runtime._index_projection.session_index

    def observed(*args, **kwargs):
        reads[-1] += 1
        return open_index(*args, **kwargs)

    def tiny(budget, progress):
        reads.append(0)
        return page(1, progress)

    with monkeypatch.context() as patch:
        patch.setattr(runtime._index_projection, "prepare_index_page", tiny)
        patch.setattr(runtime._index_projection, "session_index", observed)
        assert runtime.prepare_session_index() == 3
    assert reads == [2, 1, 1]


def test_oversize_retirement_does_not_starve_other_intents(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts/dev"))
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    import maintain_session_lifecycle as maintenance
    from _session_pending import pending_fixture

    layout = pending_fixture(tmp_path, 3)
    lifecycle = build_coding_plugin_lifecycle(layout)
    try:
        ledger = maintenance.PluginRetirementIntentLedger(layout.retirement_intents)
        assert ledger.prepare_intent_index() == 3
        first, second, third = ledger.intent_page(limit=3)
        state = tmp_path / "maintenance.sqlite"
        visited = []

        def visit(self, intent, *, budget):
            visited.append(intent)
            if intent in (first, third) and budget.max_bytes < 200:
                budget.required_bytes = 200
                raise maintenance._OutcomePageFull("bytes")
            return False

        monkeypatch.setattr(type(lifecycle), "reconcile_retirement", visit)

        def run(size=100):
            return maintenance.reconcile_page(
                lifecycle, state, limit=3, budget_ms=60000, budget_bytes=size
            )

        def status():
            return maintenance.continuing_sweep(
                state, maintenance.argparse.Namespace(status=True), layout
            )["retirement_pass"]

        assert run()["stopped"] == "bytes"
        assert run()["stopped"] == "bytes"
        assert visited == [first, second, third]
        report = status()
        assert report["waiting"] == 2 and report["next"] is None
        assert report["waiting_by_reason"] == {"bytes": 2}
        assert report["max_required_bytes"] == 200
        assert report["oldest_wait_seconds"] >= 0
        assert run(200)["stopped"] == "pass_complete"
        assert visited[3:] == [first, second, third]
        assert status()["waiting"] == 0 and status()["waiting_by_reason"] == {}
        assert status()["max_required_bytes"] is None
    finally:
        lifecycle.release_owned_process_startup_lease()


@pytest.mark.parametrize("fault", ["seal", "database", "security"])
def test_local_admission_survives_index_eviction(managed, monkeypatch, fault):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )

    cycle(managed, 17)
    lease = _local_base_lease(managed, "cold-after-open")
    runtime = managed.instances
    with runtime._session_index() as index:
        stamp, database = index.seal, index.target
        revision = index.revision
    stamp.unlink()
    if fault == "database":
        database.unlink()

    def forbidden(*args, **kwargs):
        pytest.fail("reimported an unchanged admission source")

    with monkeypatch.context() as patch:
        patch.setattr(runtime, "_stage_page", forbidden)
        patch.setattr(runtime, "_load_epoch_records_unlocked", forbidden)
        patch.setattr(runtime, "_load_sources", forbidden)
        lease.prepare_owner_generations(receipts(18))
        if fault == "security":
            managed.security._accept((
                PluginInstanceRevocationV1.create(
                    installation_key=lease.installation_key,
                    instance_revision_ref=lease.instance_revision_ref,
                    operation_id="evict-revoke",
                    idempotency_key="evict-revoke-request",
                    authority_reference="security:admin",
                    reason_code="source_revoked",
                ),
            ))
            with pytest.raises(RuntimeError, match="security acceptance"):
                lease.publish_owner_generations(receipts(18))
        else:
            lease.publish_owner_generations(receipts(18))
        lease.retire_owner_generations(receipts(18))
        lease.close()
        assert not stamp.exists()
    assert runtime.prepare_session_index() == revision + 1
    assert runtime.session_page(after="", limit=1) == ()


def test_local_admission_rechecks_child_after_index_eviction(managed):
    lease = _local_base_lease(managed, "derive")
    runtime = managed.instances
    child = runtime.derive_agent_membership(
        lease.family.family_id,
        operation_id="derive-child",
        idempotency_key="derive-child",
        holder_reference="child",
    )
    with runtime._session_index() as index:
        index.seal.unlink()
    with pytest.raises(RuntimeError, match="open child"):
        lease.close()
    runtime.release_family(managed._membership_policy.family_release(child))
    lease.close()


@pytest.mark.parametrize("role", ["operation_id", "idempotency_key"])
def test_local_admission_checks_release_identity_before_eviction(managed, monkeypatch, role):
    from dataclasses import replace

    prior = acquire(managed, 35)
    prior.close()
    policy = type(managed._membership_policy)
    release = policy.family_release

    def conflict(self, family):
        return replace(release(self, family), **{role: getattr(prior.family, role)})

    with monkeypatch.context() as patch:
        patch.setattr(policy, "family_release", conflict)
        lease = _local_base_lease(managed, "occupied")
        with managed.instances._session_index() as index:
            index.seal.unlink()
        with pytest.raises(RuntimeError, match="partially reused"):
            lease.close()
    assert managed.instances.session_page(after="", limit=1) == (lease.family,)
    lease.close()


def test_local_admission_rejects_replaced_source_after_eviction(managed):
    lease = _local_base_lease(managed, "replacement")
    runtime = managed.instances
    with runtime._session_index() as index:
        index.seal.unlink()
    path = runtime.path
    original = path.with_suffix(".old")
    path.rename(original)
    path.write_bytes(original.read_bytes().rsplit(b"\n", 2)[0] + b"\n")
    try:
        with pytest.raises(RuntimeError, match="no longer open"):
            lease.prepare_owner_generations(receipts(28))
        with pytest.raises(RuntimeError, match="does not exist"):
            lease.close()
    finally:
        original.replace(path)
    lease.close()


@pytest.mark.parametrize("operation", ["publish", "root_retry", "child_retry", "new_session"])
@pytest.mark.parametrize("lookup", ["current", "unindexed"])
def test_direct_revocation_fences_session_handles(managed, monkeypatch, operation, lookup):
    from contextlib import nullcontext

    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )

    lease = _local_base_lease(managed, "direct")
    runtime = managed.instances
    family = lease.family
    lease.prepare_owner_generations(receipts(82))

    def derive():
        return runtime.derive_agent_membership(
            family.family_id,
            operation_id="old-child",
            idempotency_key="old-child-retry",
            holder_reference="old-child",
        )

    child = derive()
    key = lease.installation_key
    desired = managed.desired.snapshot()
    accepted = managed.security.accepted_revocations()
    runtime.begin_revoke(PluginInstanceRevocationV1.create(
        installation_key=key,
        instance_revision_ref=lease.instance_revision_ref,
        operation_id="direct-revoke",
        idempotency_key="direct-revoke-request",
        authority_reference="security:admin",
        reason_code="source_revoked",
    ))
    assert managed.desired.snapshot() == desired
    assert managed.security.accepted_revocations() == accepted
    before = runtime.path.read_bytes()
    try:
        with monkeypatch.context() as patch:
            if lookup == "unindexed":
                patch.setattr(runtime, "_session_index", lambda **kw: nullcontext(None))
            with pytest.raises(RuntimeError, match="Instance|ACTIVE"):
                if operation == "publish":
                    lease.publish_owner_generations(receipts(82))
                elif operation == "root_retry":
                    runtime.acquire_current_family(
                        (key,), lease_kind=family.lease_kind,
                        operation_id=family.operation_id,
                        idempotency_key=family.idempotency_key,
                        holder_reference=family.holder_reference,
                    )
                elif operation == "child_retry":
                    derive()
                else:
                    _local_base_lease(managed, "unrelated")
        assert runtime.path.read_bytes() == before
    finally:
        lease.retire_owner_generations(receipts(82))
        runtime.release_family(managed._membership_policy.family_release(child))
        lease.close()


def test_local_admission_can_publish_during_graceful_drain(managed):
    lease = _local_base_lease(managed, "graceful")
    runtime = managed.instances
    key = lease.installation_key
    _toggle(managed, key, "disable")
    _toggle(managed, key, "enable")
    intent = runtime.pending_predecessor(key)
    assert runtime.begin_drain(intent).state == "DRAINING"
    lease.prepare_owner_generations(receipts(93))
    lease.publish_owner_generations(receipts(93))
    lease.retire_owner_generations(receipts(93))
    lease.close()


def _workspace_admission_fixture(tmp_path, monkeypatch):
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )

    home = tmp_path / "home"
    home.mkdir(mode=0o700)
    monkeypatch.setenv("LOUSHANG_HOME", str(home))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    host = build_coding_plugin_lifecycle(layout)
    key = host.installation_key("coding.base")
    host.bootstrap_first_party_default(
        key,
        package_revision_ref(
            plugin_id="coding.base", plugin_version="1.0.0",
            package_content_digest="a" * 64, dependency_lock_digest="b" * 64,
            package_source_identity="embedded:coding.base",
        ),
    )
    cycle(host, 1)
    host.release_owned_process_startup_lease()
    return home, workspace, layout


def test_workspace_admission_without_ordinary_cache(tmp_path, monkeypatch):
    home, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    # The first lifecycle bootstrapped installation and changed management inputs.
    old = build_coding_plugin_lifecycle(layout)
    old.release_owned_process_startup_lease()
    cache = home / "cache"
    if cache.exists():
        cache.rename(home / "old-cache")

    def forbidden(*args, **kwargs):
        pytest.fail("cache eviction imported historical journals")

    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeLedger,
    )
    from loushang.harness.plugin_management.ledger import PluginDesiredStateLedger
    from loushang.harness.plugin_management.service import PluginManagementService

    monkeypatch.setattr(PluginManagementService, "_load_and_replay_unlocked", forbidden)
    monkeypatch.setattr(PluginDesiredStateLedger, "_load_and_replay_unlocked", forbidden)
    monkeypatch.setattr(PluginInstanceRuntimeLedger, "_stage_page", forbidden)
    monkeypatch.setattr(PluginInstanceRuntimeLedger, "_load_epoch_records_unlocked", forbidden)
    new = build_coding_plugin_lifecycle(layout)
    try:
        _local_base_lease(new, "new-after-eviction").close()
        with new.instances._session_index() as index:
            assert index.current and index.revision == 5
            assert index.target.is_relative_to(home / "state")
            assert not index.target.is_relative_to(layout.root)
    finally:
        new.release_owned_process_startup_lease()


def test_interactive_startup_recovers_unprepared_legacy_admission(tmp_path, monkeypatch):
    from loushang.harness.journal import _lookup
    from loushang.harness.session.plugin_lifecycle._admission import (
        legacy_admission_pending,
    )
    from loushang.harness.session.plugin_lifecycle._coding_admission import (
        recover_coding_admission,
    )

    home, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    private = home / "state" / "session-admission-v1"
    if private.exists():
        private.rename(home / "former-state")
    assert legacy_admission_pending(layout)

    with _lookup.admission_read_scope(interactive=True):
        assert legacy_admission_pending(layout)
        with _lookup.admission_read_scope(interactive=False):
            report = recover_coding_admission(layout)
        assert report["complete"]
        assert not legacy_admission_pending(layout)
        # The outer interactive scope now protects the prepared journals.
        assert _lookup.requires_prepared_journal(layout.instance_runtime)


def test_workspace_admission_prepare_without_owner_import(tmp_path, monkeypatch):
    import subprocess

    home, workspace, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    root = Path(__file__).resolve().parents[2]
    private = home / "state" / "session-admission-v1"
    private.rename(home / "old-projections")
    cache = home / "cache"
    cache.rename(home / "old-cache")
    owner = layout.owner_generation_evidence
    evidence = owner.read_bytes()

    def prepare(budget):
        return json.loads(subprocess.check_output(
            [sys.executable, str(root / "scripts/dev/maintain_session_lifecycle.py"),
             "--workspace", str(workspace), "--prepare-admission",
             "--budget-bytes", str(budget)],
            env=dict(os.environ, PYTHONPATH=str(root / "src")), text=True, timeout=90,
        ))

    partial = prepare(1)
    assert not partial["complete"] and partial["instance_revision"] == 1
    report = prepare(1048576)
    assert report["complete"] and report["instance_revision"] == 3
    assert report["security_revision"] == 0
    assert owner.read_bytes() == evidence
    with _lookup.journal_index(owner, existing_only=True) as owner_index:
        assert owner_index is None
    cache.rename(home / "second-cache")
    lifecycle = build_coding_plugin_lifecycle(layout)
    try:
        def forbidden(*args, **kwargs):
            pytest.fail("prepared workspace re-imported legacy history")

        monkeypatch.setattr(lifecycle.instances, "_stage_page", forbidden)
        monkeypatch.setattr(lifecycle.owner_evidence, "_load_unlocked", forbidden)
        _local_base_lease(lifecycle, "upgrade-first").close()
        assert owner.read_bytes() == evidence
    finally:
        lifecycle.release_owned_process_startup_lease()


@pytest.mark.parametrize("authority", ["direct", "accepted"])
def test_workspace_admission_rechecks_old_writer_revocation(tmp_path, monkeypatch, authority):
    from contextlib import nullcontext

    from loushang.harness.plugin_management._instance import (
        security as security_acceptance,
    )
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )

    home, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    old = build_coding_plugin_lifecycle(layout)
    try:
        key = old.installation_key("coding.base")
        ref = old.desired.snapshot().installation(key).selection.instance_revision_ref
        revoke = PluginInstanceRevocationV1.create(
            installation_key=key, instance_revision_ref=ref,
            operation_id="old-writer", idempotency_key="old-retry",
            authority_reference="security:admin", reason_code="source_revoked",
        )
        # An old writer knows only JSONL and cannot refresh any derived state.
        with monkeypatch.context() as patch:
            patch.setattr(old.instances, "_session_index", lambda **kw: nullcontext(None))
            patch.setattr(security_acceptance, "journal_index", lambda *a, **kw: nullcontext(None))
            if authority == "direct":
                old.instances.begin_revoke(revoke)
            else:
                old.security._accept((revoke,))
    finally:
        old.release_owned_process_startup_lease()
    (home / "cache").rename(home / "before-upgrade")
    new = build_coding_plugin_lifecycle(layout)
    try:
        prior = new.instances.path.read_bytes()
        with pytest.raises(RuntimeError, match="Instance|ACTIVE|security acceptance"):
            _local_base_lease(new, "after-revocation")
        assert new.instances.path.read_bytes() == prior
    finally:
        new.release_owned_process_startup_lease()


@pytest.mark.skipif(os.name != "posix", reason="private POSIX directory permissions")
@pytest.mark.parametrize("fault", ["symlink", "public", "missing_management"])
def test_workspace_admission_cannot_certify_unsafe_projection(tmp_path, monkeypatch, fault):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts/dev"))
    from _session_migration import prepare_admission

    home, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    try:
        directory = home / "state" / "session-admission-v1"
        before = layout.instance_runtime.read_bytes()
        if fault == "symlink":
            saved = home / "saved"
            directory.rename(saved)
            directory.symlink_to(saved, target_is_directory=True)
        elif fault == "public":
            directory.chmod(0o755)
        else:
            with _lookup.journal_index(
                layout.management_operations, layout.desired_state, layout.retirement_intents,
                layout.retirement_sets, gate=host._gc_reservations, admission=True
            ) as index:
                index.seal.unlink()
            monkeypatch.setattr(host.management, "recover", lambda **kwargs: ())
        with pytest.raises(_lookup.JournalIndexRequired):
            prepare_admission(host)
        assert layout.instance_runtime.read_bytes() == before
    finally:
        host.release_owned_process_startup_lease()


def test_admission_operator_status_and_resume(tmp_path, monkeypatch):
    import subprocess

    from loushang.harness.session.plugin_lifecycle._admission import (
        legacy_admission_pending,
    )

    home, workspace, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    private = home / "state" / "session-admission-v1"
    private.rename(home / "old-projections")
    (home / "cache").rename(home / "old-cache")
    source = Path(__file__).resolve().parents[2] / "src"

    def run(action, *flags):
        raw = subprocess.check_output(
            [sys.executable, "-m", "loushang.coding.cli.session_maintenance",
             action, "--workspace", str(workspace), *flags],
            cwd=workspace, env=dict(os.environ, PYTHONPATH=str(source)),
            text=True, timeout=90,
        )
        return json.loads(raw)

    def inventory():
        return {p.relative_to(home): (p.stat().st_size, p.stat().st_ctime_ns)
                for p in home.rglob("*")}

    def status():
        before = inventory()
        report = run("status")
        assert before == inventory()
        return report

    initial = status()
    assert not initial["complete"] and initial["journals"]["instance"]["state"] == "missing"
    assert not private.exists()
    before = layout.instance_runtime.read_bytes()
    partial = run("prepare", "--budget-bytes", "1")
    assert partial["complete"] is False
    staged = status()["journals"]["instance"]
    assert staged["state"] == "partial" and staged["revision"] == 1
    assert 0 < staged["offset"] < staged["source_bytes"] == len(before)
    assert run("prepare")["complete"]
    assert status()["complete"]
    assert layout.instance_runtime.read_bytes() == before
    with layout.instance_runtime.open("ab") as journal:
        journal.write(b'{"partial":')
    stale = status()
    assert legacy_admission_pending(layout)
    assert not stale["complete"] and stale["journals"]["instance"]["state"] == "stale"
    assert layout.instance_runtime.read_bytes() == before + b'{"partial":'


def test_admission_operator_never_replays_or_repairs(tmp_path, monkeypatch):
    from loushang.harness.journal import DURABLE_LOCKED_JOURNAL, journal_file_lock
    from loushang.harness.session.plugin_lifecycle._admission import (
        admission_status,
        legacy_admission_pending,
        prepare_admission,
    )

    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    try:
        prepare_admission(host)
        with host.instances._session_index() as index:
            target = index.target
            stamp = index.seal
    finally:
        host.release_owned_process_startup_lease()

    def state():
        return admission_status(layout)["journals"]["instance"]["state"]

    def forbidden(*args, **kwargs):
        pytest.fail("inspection opened a writable journal index")

    monkeypatch.setattr(_lookup.JournalIndex, "__init__", forbidden)
    with journal_file_lock(
        layout.instance_runtime, "exclusive", lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
    ):
        assert state() == "busy"
    assert state() == "current"
    pending = target.with_name(target.name + "-journal")
    pending.write_bytes(b"recovery")
    assert state() == "unsettled"
    assert legacy_admission_pending(layout)
    assert pending.read_bytes() == b"recovery"
    pending.unlink()
    target.write_bytes(b"broken")
    assert state() == "unsealed"
    stamp.write_bytes(json.dumps(_lookup._identity(target)).encode("ascii"))
    assert state() == "unavailable"
    assert legacy_admission_pending(layout)
    assert target.read_bytes() == b"broken"
    assert not list(target.parent.glob("*.corrupt"))


def test_admission_operator_respects_maintenance_lock_and_fence(tmp_path, monkeypatch, capsys):
    from loushang.coding.cli.session_maintenance import main
    from loushang.harness.cli import session_maintenance as operator
    from loushang.harness.journal import journal_file_lock
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_package_epoch_layout,
    )
    from loushang.harness.session.plugin_lifecycle import _coding_admission

    _, workspace, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(_coding_admission, "build_coding_plugin_lifecycle", lambda *_: pytest.fail("opened writer"))
    with journal_file_lock(operator.maintenance_lock_path(layout.instance_runtime), "exclusive"):
        with pytest.raises(SystemExit) as busy:
            main(["prepare", "--workspace", str(workspace)])
        assert busy.value.code == 2 and "busy" in capsys.readouterr().err
    control = resolve_coding_package_epoch_layout(layout).control_root
    control.mkdir(parents=True, exist_ok=True)
    (control / "epoch.jsonl").write_bytes(b"unfinished")
    for action in ("status", "prepare"):
        with pytest.raises(SystemExit) as fenced:
            main([action, "--workspace", str(workspace)])
        assert fenced.value.code == 2 and "fence" in capsys.readouterr().err


@pytest.mark.skipif(sys.platform != "linux", reason="uses /proc fd resolution")
def test_independent_holder_trace_detects_foreign_access(tmp_path, monkeypatch):
    import atexit

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts/dev"))
    import benchmark_session_cli as cli

    monkeypatch.chdir(tmp_path)
    Path("live-leases").write_text(json.dumps(["foreign.lease"]))
    root = tmp_path / "process-startups"
    root.mkdir()
    hooks, callbacks = [], []
    # Capture callbacks locally so no permanent hooks escape this probe.
    monkeypatch.setattr(sys, "addaudithook", hooks.append)
    monkeypatch.setattr(atexit, "register", callbacks.append)
    cli.trace_lifecycle()
    [observe] = hooks
    observe("open", ("local.lease",))
    observe("open", (str(root / "foreign.lease"),))
    observe("open", (b"foreign.lease",))
    observe("os.listdir", ("session-owners/",))
    observe("os.scandir", ("pre-fence-registrations-123",))
    fd = os.open(root, os.O_RDONLY)
    try:
        observe("os.scandir", (fd,))
    finally:
        os.close(fd)
    callbacks[-1]()
    counts = json.loads(Path("lifecycle-counts").read_text())
    assert counts["open.unrelated_lease"] == 2
    assert counts["scan.lease_directory"] == 3


def test_independent_holder_pair_rejects_mixed_provenance(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts/dev"))
    from summarize_session_cli import summarize

    path = tmp_path / "sample.jsonl"
    rows = [
        dict(
            workspace=group, full_reads=None, additional_transcripts=0,
            active=active, independent=bool(active), instance_events=5 + active,
            combined_owner_events=2 * active if active else None, owner_bytes_added=0,
            opening_ms=1, ready_ms=2, echo_ms=3, exit_ms=1,
        )
        for group, active in (("small", 0), ("large", 100))
    ]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    args = dict(samples=1, history=0, active=100, combined=True)
    assert summarize(path, independent=True, **args)["independent_holders"] == 100
    with pytest.raises(ValueError, match="process fixture"):
        summarize(path, **args)
    rows[1]["independent"] = False
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    with pytest.raises(ValueError, match="process fixture"):
        summarize(path, independent=True, **args)


def test_interactive_admission_observation_requires_no_history(tmp_path, monkeypatch):
    from loushang.harness.session.plugin_lifecycle._admission import (
        legacy_admission_pending,
        prepare_admission,
    )

    home, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    state = home / "state" / "session-admission-v1"
    originals = {p: p.stat().st_ctime_ns for p in layout.root.glob("*.jsonl")}
    state.rename(home / "former-state")
    assert legacy_admission_pending(layout)
    assert not state.exists()
    assert originals == {p: p.stat().st_ctime_ns for p in layout.root.glob("*.jsonl")}
    host = build_coding_plugin_lifecycle(layout)
    try:
        assert not prepare_admission(host, budget_bytes=1)["complete"]
        assert legacy_admission_pending(layout)
        assert prepare_admission(host)["complete"]
        assert not legacy_admission_pending(layout)
        with host.instances._session_index() as index:
            seal = index.seal
        seal.unlink()
        assert legacy_admission_pending(layout)
        assert not seal.exists()
    finally:
        host.release_owned_process_startup_lease()


def test_interactive_admission_scope_resets_after_error(monkeypatch):
    import asyncio
    from contextvars import copy_context
    from types import SimpleNamespace

    from loushang.harness.cli import application
    from loushang.harness.session.plugin_lifecycle._admission import (
        interactive_session_start,
    )

    inherited = []

    async def fail(*args):
        inherited.append(copy_context())
        assert interactive_session_start() == expected
        raise RuntimeError("failed bootstrap")

    monkeypatch.setattr(application, "resolve_agent_cli_session", fail)
    async def check(argv):
        context = SimpleNamespace(
            bootstrap=SimpleNamespace(raw_argv=argv, project_root="."),
            runtime=object(), state=SimpleNamespace(args=SimpleNamespace(resume="old")),
        )
        with pytest.raises(RuntimeError, match="failed bootstrap"):
            await application._resolve_bound_agent_cli_session(
                context, session_resolution_error=None,
            )
        assert not interactive_session_start()
        assert not inherited.pop().run(interactive_session_start)

    for argv, expected in [
        ((), True), (("--resume", "old"), True), (("--resume=old",), True),
        (("--resume",), False), (("--resume", "old", "--print"), False),
        (("--resume", "other"), False),
    ]:
        asyncio.run(check(argv))


@pytest.mark.parametrize("missing", ["management", "desired", "migration", "security", "reservation"])
def test_interactive_admission_detects_isolated_checkpoint_loss(tmp_path, monkeypatch, missing):
    from dataclasses import replace

    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )
    from loushang.harness.plugin_management.instance_runtime import (
        plugin_instance_security_acceptance_journal_path,
    )
    from loushang.harness.plugin_management.package_gc_reservation import (
        _SESSION_SCHEMA,
    )
    from loushang.harness.session.plugin_lifecycle._admission import (
        admission_status,
        legacy_admission_pending,
        prepare_admission,
    )

    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    try:
        if missing == "security":
            key = host.installation_key("coding.base")
            ref = host.desired.snapshot().installation(key).selection.instance_revision_ref
            host.security._accept((PluginInstanceRevocationV1.create(
                installation_key=key, instance_revision_ref=replace(ref, revision=42),
                operation_id="old", idempotency_key="old",
                authority_reference="security:admin", reason_code="source_revoked",
            ),))
        if missing == "reservation":
            _gc_history(host, 10)
        assert prepare_admission(host)["complete"]
        assert not legacy_admission_pending(layout)
        path = {
            "management": layout.management_operations,
            "desired": layout.desired_state,
            "migration": layout.enablement_migration,
            "security": plugin_instance_security_acceptance_journal_path(layout.instance_runtime),
            "reservation": layout.package_gc_reservations,
        }[missing]
        schema = _SESSION_SCHEMA if missing == "reservation" else b""
        target, _ = _lookup._index_location(path, schema, True, True)
        seal = target.with_suffix(".stamp")
        seal.unlink()
        assert admission_status(layout)["incomplete"] == [missing]
        assert legacy_admission_pending(layout)
        assert not seal.exists()
        assert prepare_admission(host)["complete"]
        assert not legacy_admission_pending(layout)
    finally:
        host.release_owned_process_startup_lease()


def test_interactive_admission_control_seals_do_not_open_databases(tmp_path, monkeypatch):
    from loushang.harness.session.plugin_lifecycle._admission import (
        admission_status,
        legacy_admission_pending,
        prepare_admission,
    )

    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    try:
        assert prepare_admission(host)["complete"]
        connect = _lookup.sqlite3.connect
        opened = []

        def record(database, *args, **kwargs):
            opened.append(database)
            return connect(database, *args, **kwargs)

        monkeypatch.setattr(_lookup.sqlite3, "connect", record)
        assert not legacy_admission_pending(layout)
        assert len(opened) == 1
        assert opened[0].endswith("?mode=ro")
        opened.clear()
        status = admission_status(layout)
        assert status["complete"]
        assert len(opened) == sum(
            item["state"] == "current" for item in status["journals"].values()
        )
    finally:
        host.release_owned_process_startup_lease()


@pytest.mark.parametrize("change", ["finalized", "future_epoch"])
def test_enablement_index_advances_only_compatible_events(managed, monkeypatch, change):
    from types import SimpleNamespace

    from loushang.harness.plugin_management.enablement_migration import (
        PluginEnablementFinalizationEvidenceV1,
        PluginEnablementMigrationError,
        PluginEnablementMigrationRequestV1,
    )

    journal = managed.enablement_migrations.journal
    key = managed.installation_key("coding.base")
    desired = managed.desired.snapshot()
    package = desired.installation(key).selection.package_revision

    def check():
        journal.assert_runtime_compatible(
            supported_migration_epoch=1, runtime_version="1.0.0", session_start=True,
        )

    check()
    if change == "future_epoch":
        journal.accept(
            PluginEnablementMigrationRequestV1(
                installation_key=key, package_revision=package, legacy_disabled=False,
                manifest_enabled_default=True, legacy_input_fingerprint="f" * 64,
                migration_epoch=2,
            ),
            accepted_desired_inventory_revision=desired.inventory_revision,
            prior_desired_history_revision=desired.inventory_revision,
        )
        with pytest.raises(PluginEnablementMigrationError) as rejection:
            check()
        assert rejection.value.code == "plugin_enablement_migration_epoch_unsupported"
        return

    migrated = managed.migrate_legacy_enablement(
        key, package, legacy_disabled=False, manifest_enabled_default=True,
        legacy_input_fingerprint="f" * 64,
    )
    with monkeypatch.context() as guard:
        guard.setattr(journal, "_load_unlocked", lambda: pytest.fail("unexpected replay"))
        check()
        assert journal.has_session_receipt(key)
        with _lookup.journal_index(journal.path, admission=True) as index:
            assert index.current and index.revision == migrated.journal_revision
            scope = json.dumps((key.product_id, key.installation_scope, key.scope_id))
            assert [json.loads(row) for row in index.get("migrated-key", scope)] == [
                key.to_dict()
            ]
    journal.finalize(
        migrated.migration_id,
        PluginEnablementFinalizationEvidenceV1(
            minimum_runtime_version="2.0.0", minimum_migration_epoch=1,
            backup_receipt="backup:verified", restore_test_receipt="restore:test:passed",
            roll_forward_procedure="runbook:plugin-enable:v1",
        ),
        authority=SimpleNamespace(verify_finalization=lambda *_: None),
    )
    with pytest.raises(PluginEnablementMigrationError) as rejection:
        check()
    assert rejection.value.code == "plugin_enablement_migration_runtime_version_unsupported"


def test_interactive_admission_distinguishes_dependency_change(tmp_path, monkeypatch):
    from loushang.harness.session.plugin_lifecycle._admission import (
        admission_status,
        legacy_admission_pending,
        prepare_admission,
    )

    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    try:
        assert prepare_admission(host)["complete"]
        layout.desired_state.touch()
        observed = admission_status(layout)["journals"]["instance"]
        assert observed == {"state": "stale", "dependencies_only": 1}
        assert not legacy_admission_pending(layout)
        layout.instance_runtime.touch()
        assert legacy_admission_pending(layout)
    finally:
        host.release_owned_process_startup_lease()


def test_admission_operator_console_is_separate_from_session(tmp_path, monkeypatch, capsys):
    from loushang.coding.cli import __main__ as console
    from loushang.harness.session.plugin_lifecycle import _coding_admission

    _, workspace, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(console, "_run_entry", lambda *_: pytest.fail("started session"))
    monkeypatch.setattr(_coding_admission, "build_coding_plugin_lifecycle", lambda *_: pytest.fail("opened writer"))
    before = layout.instance_runtime.stat().st_ctime_ns
    args = ["--session-maintenance", "status", "--workspace", str(workspace)]
    assert console.main(args) == 0
    assert "journals" in json.loads(capsys.readouterr().out)
    for options in (
        ["--session-maintenance", "prepare", "--work", str(workspace)],
        ["--session-maintenance", "prepare", "--workspace", str(workspace), "--resume", "old"],
        ["--session-maintenance", "prepare"],
    ):
        with pytest.raises(SystemExit) as invalid:
            console.main(tuple(options))
        assert invalid.value.code == 2
        assert "loushang --session-maintenance" in capsys.readouterr().err
    assert layout.instance_runtime.stat().st_ctime_ns == before


@pytest.mark.parametrize("fault", ["source", "database", "seal", "sidecar", "damaged", "desired"])
def test_interactive_admission_rechecks_locked_input(tmp_path, monkeypatch, fault):
    from contextvars import copy_context

    from loushang.harness.session.plugin_lifecycle._admission import (
        legacy_admission_pending,
        prepare_admission,
    )

    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)

    def forbidden(*args, **kwargs):
        pytest.fail("foreground attempted legacy import")

    try:
        assert prepare_admission(host)["complete"]
        with host.instances._session_index() as index:
            target = index.target
        with _lookup.admission_read_scope(), monkeypatch.context() as patch:
            assert not legacy_admission_pending(layout)
            assert _lookup.requires_prepared_journal(host.instances.path)
            inherited = copy_context()
            if fault == "source":
                layout.instance_runtime.touch()
            elif fault == "database":
                target.unlink()
            elif fault == "seal":
                target.with_suffix(".stamp").unlink()
            elif fault == "sidecar":
                sidecar = Path(str(target) + "-journal")
                sidecar.write_bytes(b"unsettled")
            elif fault == "damaged":
                target.write_bytes(b"damaged")
            else:
                layout.desired_state.touch()
            patch.setattr(host.instances, "prepare_session_index", forbidden)
            patch.setattr(host.instances, "_load_sources", forbidden)
            patch.setattr(host.instances, "_load_and_replay_unlocked", forbidden)
            patch.setattr(host.desired, "_load_and_replay_unlocked", forbidden)
            before = layout.instance_runtime.stat().st_ctime_ns
            with pytest.raises(_lookup.AdmissionCheckpointChanged):
                _local_base_lease(host, "changed-after-observation")
            assert layout.instance_runtime.stat().st_ctime_ns == before
            assert not list(target.parent.glob("*.corrupt"))
            if fault == "database":
                assert not target.exists()
            if fault == "sidecar":
                assert sidecar.read_bytes() == b"unsettled"
                sidecar.unlink()
        assert not inherited.run(_lookup.requires_prepared_journal, layout.instance_runtime)
        assert prepare_admission(host)["complete"]
        with _lookup.admission_read_scope():
            assert not legacy_admission_pending(layout)
            _local_base_lease(host, "after-repair").close()
    finally:
        host.release_owned_process_startup_lease()


@pytest.mark.parametrize("authority", ["direct", "accepted"])
def test_interactive_admission_old_writer_after_preflight(tmp_path, monkeypatch, authority):
    from contextlib import nullcontext
    from contextvars import Context

    from loushang.harness.plugin_management._instance import (
        security as security_acceptance,
    )
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )
    from loushang.harness.session.plugin_lifecycle._admission import (
        legacy_admission_pending,
        prepare_admission,
    )

    _, _, layout = _workspace_admission_fixture(tmp_path, monkeypatch)
    host = build_coding_plugin_lifecycle(layout)
    writer = build_coding_plugin_lifecycle(layout)
    try:
        key = writer.installation_key("coding.base")
        ref = writer.desired.snapshot().installation(key).selection.instance_revision_ref
        revoke = PluginInstanceRevocationV1.create(
            installation_key=key, instance_revision_ref=ref,
            operation_id="raced", idempotency_key="raced",
            authority_reference="security:admin", reason_code="source_revoked",
        )

        def old_writer():
            with monkeypatch.context() as patch:
                patch.setattr(writer.instances, "_session_index", lambda **kw: nullcontext(None))
                patch.setattr(security_acceptance, "journal_index", lambda *a, **kw: nullcontext(None))
                if authority == "direct":
                    writer.instances.begin_revoke(revoke)
                else:
                    writer.security._accept((revoke,))

        assert prepare_admission(host)["complete"]
        with _lookup.admission_read_scope(), monkeypatch.context() as patch:
            assert not legacy_admission_pending(layout)
            Context().run(old_writer)
            previous = layout.instance_runtime.read_bytes()
            patch.setattr(host.instances, "prepare_session_index", lambda: pytest.fail("import"))
            with pytest.raises(_lookup.AdmissionCheckpointChanged):
                _local_base_lease(host, "raced")
            assert layout.instance_runtime.read_bytes() == previous
        assert prepare_admission(host)["complete"]
        with _lookup.admission_read_scope():
            assert not legacy_admission_pending(layout)
            with pytest.raises(RuntimeError, match="Instance|ACTIVE|security acceptance"):
                _local_base_lease(host, "after-race")
            assert layout.instance_runtime.read_bytes() == previous
    finally:
        writer.release_owned_process_startup_lease()
        host.release_owned_process_startup_lease()


def test_paired_cli_large_id_fixture_requires_content_and_tools(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts/dev"))
    from summarize_session_cli import summarize

    path = tmp_path / "measure.jsonl"
    rows = [
        dict(
            workspace=group, additional_transcripts=count, initial_id_rows=count,
            seeded_exchanges=count * 8, full_reads={} if trace else None,
            traced_tools=["read", "write"] if trace else None,
            instance_events=5 + 2 * int(trace),
            opening_ms=1, ready_ms=2, echo_ms=3, exit_ms=1,
        )
        for trace in (False, True)
        for group, count in (("small", 0), ("large", 4200))
    ]

    def measure():
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))
        return summarize(
            path, samples=1, history=0, transcripts=4200, exchanges=8,
            trace_final=True, index_ids=True,
        )

    assert measure()["initial_id_rows"] == 4200
    for key, value in (
        ("seeded_exchanges", 4200), ("initial_id_rows", 4199),
        ("traced_tools", []), ("traced_tools", ["read", "write", "bash"]),
        ("full_reads", {"open.seeded_transcript": 1}),
    ):
        with monkeypatch.context() as patch:
            patch.setitem(rows[-1], key, value)
            with pytest.raises(ValueError):
                measure()


def test_local_refresh_reuses_bounded_authority_count(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts/dev"))
    from benchmark_session_directory import seed

    from loushang.harness.transcript.session_catalog import (
        AgentTranscriptSessionCatalog,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path))
    root = tmp_path / "sessions"
    root.mkdir(mode=0o700)
    expected = {seed(root, number)[0] for number in range(1, 202)}
    catalog = AgentTranscriptSessionCatalog(root)
    store = catalog._provider.store
    original = store._scan_entries_sync
    scans = []

    def count(namespace):
        scans.append(namespace)
        return original(namespace)

    monkeypatch.setattr(store, "_scan_entries_sync", count)
    assert {item.session_id for item in catalog.refresh_index()} == expected
    assert len(scans) == 1
    assert {item.session_id for item in catalog.load_index()} == expected


def test_cli_loading_frame_timeline(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts/dev"))
    from summarize_session_cli import startup_metrics

    original = dict(
        before_runtime_ms=100, runtime_ms=1, interface_ms=2, opening_ms=3,
        ready_ms=106, echo_ms=108, exit_ms=5,
    )
    loading = dict(original, loading_ms=42)
    assert "loading_ms" not in startup_metrics([original])
    assert "loading_ms" in startup_metrics([loading])
    for bad in (original, dict(loading, loading_ms=107), dict(loading, loading_ms=None)):
        with pytest.raises(ValueError, match="loading frame"):
            startup_metrics([bad, loading])
    with pytest.raises(ValueError, match="diagnostics"):
        startup_metrics([dict(loading, early_echo_ms=51)])


def test_cli_screen_loader_leaves_agent_arguments_unloaded(tmp_path):
    import subprocess

    source = Path(__file__).resolve().parents[2] / "src"
    subprocess.run(
        [sys.executable, "-I", "-c", f"""
import sys
sys.path.insert(0, {str(source)!r})
from loushang.coding.cli import __main__, _load_screen_first_runner
assert callable(_load_screen_first_runner())
assert 'loushang.harness.cli.agent_args' not in sys.modules
assert 'loushang.harness.config.agent' not in sys.modules
assert 'loushang.harness.sandbox' not in sys.modules
"""],
        cwd=tmp_path, env={"HOME": str(tmp_path), "USERPROFILE": str(tmp_path)},
        check=True, timeout=45,
    )


@pytest.mark.parametrize(
    "case", ["selected", "different_workspace", "state", "package", "source", "epoch", "closing", "unselected"]
)
def test_continuity_legacy_disabled_view_requires_selection(tmp_path, monkeypatch, case):
    import asyncio
    from types import SimpleNamespace

    from test_continuity_bootstrap import (
        CodingContinuityBootstrapError,
        CodingFencedProductApplicationSelection,
        _Runtime,
        _test_layout,
        bind_coding_configured_continuity,
        enablement_owner,
        shutdown_coding_continuity,
    )

    from loushang.harness.package_product._application_runtime import (
        LegacyProductWorkspace,
    )

    workspace = tmp_path / "project"
    workspace.mkdir()
    layout = _test_layout(tmp_path / "state", workspace)
    runtime = _Runtime(tmp_path / "sessions")
    selection = CodingFencedProductApplicationSelection()
    runtime._product_owner_selection = selection
    control = tmp_path / "control"
    roots = LegacyProductWorkspace(
        control, tmp_path if case == "state" else layout.root,
        tmp_path if case == "package" else layout.package_root,
    )
    monkeypatch.setattr(selection, "_open_workspace_selection", lambda *a, **k: roots)
    if case != "unselected":
        with selection._workspace_selection_scope():
            selection._select_workspace(
                tmp_path if case == "different_workspace" else workspace,
                settings_manager=None, require_current_admission=None,
            )
    if case == "epoch":
        control.mkdir()
        (control / "epoch.jsonl").write_text("incomplete")
    if case == "closing":
        selection.fence()
    settings = SimpleNamespace(
        get_settings=lambda: SimpleNamespace(
            plugin_sources=("./plugin",) if case == "source" else (),
            disabled_plugins=("coding.base",),
        )
    )
    monkeypatch.setattr(
        enablement_owner, "bind_coding_plugin_enablement_compatibility",
        lambda *_: pytest.fail("unexpected legacy writer"),
    )
    try:
        operation = bind_coding_configured_continuity(
            runtime, settings_manager=settings, session_dir=runtime.session_dir,
            cwd=workspace, state_layout=layout,
        )
        if case == "selected":
            result = asyncio.run(operation)
            assert result.plugin_publication is None
            asyncio.run(shutdown_coding_continuity(runtime))
        else:
            with pytest.raises(CodingContinuityBootstrapError) as failed:
                asyncio.run(operation)
            assert failed.value.code == "coding_product_legacy_plugin_configuration_unsupported"
        assert not layout.package_root.exists()
    finally:
        selection.close()


epoch_registry = _epoch_registry_fixture


@pytest.fixture
def product_leases(epoch_registry, monkeypatch, tmp_path):
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    epoch_registry._session_lookup = True
    return epoch_registry


def test_product_lease_checkpoint_skips_history(product_leases, monkeypatch):
    registry = product_leases
    with registry.register(runtime_id="runtime:initial", runtime_protocol_epoch=2):
        pass
    original = registry._load_unlocked
    with monkeypatch.context() as patch:
        patch.setattr(registry, "_load_unlocked", lambda: pytest.fail("full lease history"))
        with registry.register(runtime_id="runtime:a", runtime_protocol_epoch=2) as a:
            with registry.register(runtime_id="runtime:b", runtime_protocol_epoch=2) as b:
                snapshot = registry.snapshot(store_id=registry.store_id)
                assert set(snapshot.active_leases) == {a.lease, b.lease}
                assert snapshot.owner_revision == 4
                # Releasing b only needs b's row.
                from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
                    PackageEpochRuntimeLeaseV1,
                )

                decode = PackageEpochRuntimeLeaseV1.from_dict

                def only_b(value):
                    lease = decode(value)
                    assert lease == b.lease
                    return lease

                patch.setattr(PackageEpochRuntimeLeaseV1, "from_dict", staticmethod(only_b))
            patch.setattr(PackageEpochRuntimeLeaseV1, "from_dict", staticmethod(decode))
            assert registry.snapshot(store_id=registry.store_id).active_leases == (a.lease,)
    records, active = original()
    assert len(records) == 6 and not active


@pytest.mark.parametrize("fault", ["unsealed", "old-writer", "interrupted", "corrupt", "link"])
def test_product_lease_checkpoint_revalidation(product_leases, monkeypatch, fault):
    from loushang.harness.resources.packages.plugin_lifecycle import lease_registry

    registry = product_leases
    def register(name):
        return registry.register(runtime_id=name, runtime_protocol_epoch=2)

    with register("runtime:before") as handle:
        if fault == "interrupted":
            monkeypatch.setattr(lease_registry, "update_index", lambda *_: None)
    if fault == "unsealed":
        with registry._lookup() as index:
            index.seal.unlink()
    if fault in {"corrupt", "link"}:
        if fault == "link":
            moved = registry.path.with_suffix(".moved")
            registry.path.rename(moved)
            registry.path.symlink_to(moved)
        else:
            raw = registry.path.read_bytes()
            registry.path.write_bytes(raw.replace(b"runtime:before", b"runtime:forged"))
        with pytest.raises(lease_registry.PackageEpochRuntimeLeaseRegistryError) as exc:
            register("runtime:other")
        assert exc.value.code == "package_epoch_lease_journal_corrupt"
        return
    if fault == "old-writer":
        with monkeypatch.context() as patch:
            patch.setattr(registry, "_session_lookup", False)
            with register("runtime:old"):
                pass
    with register("runtime:next") as new:
        snapshot = registry.snapshot(store_id=registry.store_id)
        assert snapshot.active_leases == (new.lease,)
        assert snapshot.owner_revision == (5 if fault == "old-writer" else 3)
        assert new.lease != handle.lease
    assert not registry._load_unlocked()[1]


def test_product_lease_checkpoint_never_replaces_orphan_proof(product_leases, tmp_path):
    from tests.harness.resources.packages.test_plc9b_lease_registry import (
        test_crashed_runtime_requires_proven_orphan_repair,
    )

    with product_leases.register(runtime_id="runtime:before", runtime_protocol_epoch=2):
        pass
    test_crashed_runtime_requires_proven_orphan_repair(product_leases, tmp_path)


def test_product_lease_checkpoint_large_closed_history(product_leases, monkeypatch):
    from loushang.harness.resources.packages.plugin_lifecycle.lease_registry import (
        PackageEpochRuntimeLeaseRecordV1,
        PackageEpochRuntimeLeaseV1,
    )

    registry = product_leases
    with registry.path.open("x") as stream:
        os.fchmod(stream.fileno(), 0o600)
        for i in range(5000):
            lease = PackageEpochRuntimeLeaseV1.create(
                runtime_id=f"runtime:past-{i}",
                runtime_epoch=1,
                store_root_identity="2" * 64,
                registration_receipt_id=f"{i + 1:064x}",
            )
            for j, kind in enumerate(("registered", "released"), 1):
                record = PackageEpochRuntimeLeaseRecordV1(
                    record_revision=2 * i + j,
                    store_id=registry.store_id,
                    kind=kind,
                    lease=lease,
                )
                stream.write(json.dumps(record.to_dict()) + "\n")
    # An older writer left no seal. Establish the current head outside the
    # measured interval, then reopen through independent registry instances.
    with registry.register(runtime_id="runtime:prepare", runtime_protocol_epoch=2):
        pass
    for n in range(3):
        reopened = type(registry)(
            path=registry.path,
            coordination_lock=registry.coordination_lock,
            file_io=registry._io,
            fences=registry.fences,
            store_id=registry.store_id,
            session_lookup=True,
        )
        monkeypatch.setattr(reopened, "_load_unlocked", lambda: pytest.fail("read lease history"))
        with reopened.register(runtime_id="runtime:new", runtime_protocol_epoch=2) as handle:
            snapshot = reopened.snapshot(store_id=registry.store_id)
            assert snapshot.owner_revision == 10003 + n * 2
            assert snapshot.active_leases == (handle.lease,)
    records, active = registry._load_unlocked()
    assert len(records) == 10008 and not active


def test_product_lease_session_only_reads_target(product_leases, monkeypatch):
    from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
        PackageEpochRuntimeAdmissionRequestV1,
        PackageEpochRuntimeLeaseV1,
    )
    from loushang.harness.resources.packages.plugin_lifecycle.lease_registry import (
        PackageEpochRuntimeLeaseRegistryError,
    )

    registry = product_leases
    fence = registry.fences.current(registry.store_id)
    with registry.register(runtime_id="runtime:foreign", runtime_protocol_epoch=2) as foreign:
        decode = PackageEpochRuntimeLeaseV1.from_dict
        live = registry._require_live

        def only_target(value):
            item = decode(value)
            assert item != foreign.lease
            return item

        def require_target(active):
            assert foreign.lease.lease_id not in active
            live(active)

        def acquire():
            return registry.register_session(
                runtime_id="runtime:target", runtime_protocol_epoch=2
            )

        with monkeypatch.context() as patch:
            patch.setattr(registry, "_load_unlocked", lambda: pytest.fail("read lease history"))
            patch.setattr(PackageEpochRuntimeLeaseV1, "from_dict", staticmethod(only_target))
            patch.setattr(registry, "_require_live", require_target)
            with acquire() as target:
                request = PackageEpochRuntimeAdmissionRequestV1.create(
                    fence=fence, runtime_id=target.lease.runtime_id, runtime_version="2.0.0",
                    runtime_protocol_epoch=2, runtime_epoch=target.lease.runtime_epoch,
                    store_root_identity=target.lease.store_root_identity,
                    lease_id=target.lease.lease_id,
                )
                assert registry.session_revision(request) == 2
                with pytest.raises(PackageEpochRuntimeLeaseRegistryError) as conflict:
                    acquire()
                assert conflict.value.code == "package_epoch_lease_identity_conflict"
            with acquire() as replacement:
                assert replacement.lease.lease_id != request.lease_id
                with pytest.raises(PackageEpochRuntimeLeaseRegistryError) as stale:
                    registry.session_revision(request)
                assert stale.value.code == "package_epoch_lease_stale"
        assert registry.snapshot(store_id=registry.store_id).active_leases == (foreign.lease,)


@pytest.mark.parametrize("case", ["ready", "pending", "unknown", "changed", "guard"])
def test_product_lease_session_activation(tmp_path, monkeypatch, case):
    from contextlib import contextmanager

    from tests.harness.resources.packages.test_plc9a2_product_activation import (
        _activation,
        _EpochGuard,
        _Recovery,
    )

    class Guard(_EpochGuard):
        @contextmanager
        def shared_runtime(self, *, store_id):
            with super().shared_runtime(store_id=store_id):
                yield
            if case == "guard":
                raise RuntimeError("release failed")

    guard = Guard()
    events = []
    recovery = _Recovery(events, guard=guard)
    activation, _ = _activation(tmp_path, recovery=recovery, transaction_guard=guard)
    revisions = iter((1, 2 if case == "changed" else 1))

    def witness(request):
        assert guard.entered == 1
        assert request == activation._admission_request
        return next(revisions)

    monkeypatch.setattr(activation._runtime_admission, "session_revision", witness, raising=False)
    if case != "unknown":
        monkeypatch.setattr(type(recovery), "session_ready", lambda self: case != "pending", raising=False)
    if case in {"guard", "changed"}:
        with pytest.raises(RuntimeError, match="release failed|lease changed"):
            activation.try_activate_session()
        assert not activation.active
    elif case == "ready":
        assert activation.try_activate_session()
        assert activation.active and activation._receipt is None
        assert activation.execute_guarded_mutation(lambda receipt: receipt) is activation._receipt
        assert activation._receipt is not None
    else:
        assert not activation.try_activate_session()
        assert not activation.active
        assert not events
        activation.activate()
        assert events == ["recovered"]


def test_product_lease_session_orphan_scope(product_leases):
    from loushang.harness.resources.packages.plugin_lifecycle.lease_registry import (
        PackageEpochRuntimeLeaseRegistryError,
    )

    registry = product_leases
    orphan = registry.register(runtime_id="runtime:dead", runtime_protocol_epoch=2)
    # Simulate the OS dropping this process's lock without a journal release.
    orphan._lock.__exit__(None, None, None)
    with pytest.raises(PackageEpochRuntimeLeaseRegistryError) as collision:
        registry.register_session(runtime_id="runtime:dead", runtime_protocol_epoch=2)
    assert collision.value.code == "package_epoch_lease_orphaned"
    with registry.register_session(runtime_id="runtime:other", runtime_protocol_epoch=2):
        with pytest.raises(PackageEpochRuntimeLeaseRegistryError) as snapshot:
            registry.snapshot(store_id=registry.store_id)
        assert snapshot.value.code == "package_epoch_lease_orphaned"
        assert registry.review_orphans(store_id=registry.store_id) == (orphan.lease,)
    registry.repair_orphan(orphan.lease.lease_id)
    assert not registry._load_unlocked()[1]


def test_product_lease_session_unsettled_commit(tmp_path, monkeypatch):
    from loushang.harness.resources.packages.product_composition import (
        PackageCommittedProductHandoffRecovery,
    )
    from tests.harness.resources.packages.test_plc9b_adversarial import (
        test_product_committed_replay_recovers_before_handoff_open,
    )

    recover = PackageCommittedProductHandoffRecovery.recover_exact
    observed = []

    def inspect(self, admission, operation_id):
        assert not self.session_ready()
        result = recover(self, admission, operation_id)
        observed.append(self.session_ready())
        return result

    monkeypatch.setattr(PackageCommittedProductHandoffRecovery, "recover_exact", inspect)
    test_product_committed_replay_recovers_before_handoff_open(tmp_path)
    assert observed == [False, True]


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product completion proofs")
def test_session_terminal_check_invalidation(tmp_path, monkeypatch):
    from loushang.harness.journal._terminal import terminal_check
    from loushang.harness.journal.jsonl import journal_file_lock

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    paths = (tmp_path / "commands", tmp_path / "handoffs")
    for path in paths:
        with journal_file_lock(path, "exclusive"):
            path.write_bytes(b"done")
            path.chmod(0o600)
    calls = []

    def verify():
        calls.append(True)
        return all(p.read_bytes() == b"done" for p in paths)

    def check(product="coding"):
        return terminal_check("test-complete", paths, (product,), verify)

    with _lookup.admission_read_scope(interactive=True):
        assert check() and check()
        assert len(calls) == 1
        assert check("other")
        assert len(calls) == 2
        for path in paths:
            path.write_bytes(b"wait")
            assert not check() and not check()
            path.write_bytes(b"done")
            assert check() and check()
        assert len(calls) == 8
        index, _ = _lookup._index_location(paths[0], b"terminal-v1:test-complete", True, False)
        marker = index.with_suffix(".verified")
        marker.write_bytes(b"corrupt")
        assert check() and len(calls) == 9
        marker.unlink()
        marker.symlink_to(paths[0])
        assert check() and paths[0].read_bytes() == b"done"
        assert len(calls) == 10
    assert check() and len(calls) == 11


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product completion proofs")
def test_session_terminal_check_no_publish_on_race(tmp_path, monkeypatch):
    from loushang.harness.journal._terminal import terminal_check
    from loushang.harness.journal.jsonl import journal_file_lock

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    path = tmp_path / "handoffs"
    with journal_file_lock(path, "exclusive"):
        path.write_bytes(b"done")
        path.chmod(0o600)

    def race():
        with journal_file_lock(path, "exclusive"):
            path.write_bytes(b"pending")
        return True

    with _lookup.admission_read_scope(interactive=True):
        with pytest.raises(RuntimeError, match="journals changed"):
            terminal_check("race", (path,), (), race)
        assert not terminal_check("race", (path,), (), lambda: False)


def test_product_session_installation_tracks_origin_and_selection(managed, monkeypatch):
    desired = managed.desired
    key = managed.installation_key("coding.base")
    missing = managed.installation_key("coding.lsp.default")
    snapshot, origin = desired.session_installation(key, strict=True)
    assert snapshot == desired.snapshot()
    install, enable = desired.transitions()
    assert enable.transition_kind == "enable"
    assert origin == install and origin.transition_kind == "install"

    def forbidden(*args, **kwargs):
        pytest.fail("Session replayed a verified inventory")

    for action in ("disable", "enable", "remove"):
        _toggle(managed, key, action)
        expected = desired.snapshot()
        with monkeypatch.context() as patch:
            patch.setattr(type(desired), "_load_and_replay_unlocked", forbidden)
            assert desired.session_installation(key) == (expected, origin)
            absent, proof = desired.session_installation(missing, strict=True)
            assert absent.inventory_revision == expected.inventory_revision
            assert absent.installations == () and proof is None


def test_product_session_installation_rechecks_old_writer(managed, monkeypatch):
    from loushang.harness.plugin_management.state import ledger

    desired = managed.desired
    key = managed.installation_key("coding.base")
    _, origin = desired.session_installation(key)
    with monkeypatch.context() as patch:
        patch.setattr(ledger, "_has_origins", lambda _: False)
        _toggle(managed, key, "disable")
    expected = desired.snapshot()
    loads = []
    replay = type(desired)._load_and_replay_unlocked

    def observe(self, **kwargs):
        loads.append(self.path)
        return replay(self, **kwargs)

    monkeypatch.setattr(type(desired), "_load_and_replay_unlocked", observe)
    for _ in range(2):
        assert desired.session_installation(key, strict=True) == (expected, origin)
    assert loads == [desired.path]
    with desired.path.open("ab") as stream:
        stream.write(b'{"partial":')
    before = desired.path.read_bytes()
    with pytest.raises(ledger.PluginLifecycleError):
        desired.session_installation(key, strict=True)
    assert desired.path.read_bytes() == before


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
def test_product_gc_index_remains_scoped_to_fenced_parent(managed, monkeypatch, tmp_path):
    from loushang.harness.plugin_management.gc_fence import gc_session_guard
    from loushang.harness.plugin_management.package_gc_reservation import (
        PluginPackageGcReservationJournal,
    )

    package = _gc_history(managed, 10, blocked=True)
    root = tmp_path / "fenced-product"
    root.mkdir()
    path = root / "gc-reservations.jsonl"
    path.write_bytes(managed._gc_reservations.path.read_bytes())

    def open_gate():
        info = root.stat()
        return PluginPackageGcReservationJournal(
            path, parent_identity=(info.st_dev, info.st_ino)
        )

    gate = open_gate()
    with gc_session_guard(gate) as reserved:
        assert package in reserved
    with gate.read_snapshot_guard() as snapshot:
        [pending] = snapshot.active

    def check(expected):
        def forbidden(*args, **kwargs):
            pytest.fail("Session replayed a verified Product reservation history")

        with monkeypatch.context() as patch:
            patch.setattr(type(gate), "_replay_unlocked", forbidden)
            with gc_session_guard(open_gate()) as reserved:
                assert (package in reserved) == expected

    check(True)
    gate.cancel(
        pending.reservation_id, operation_id="cancel-live",
        idempotency_key="cancel-live", reason_code="probe",
    )
    check(False)
    # A writer without the derived index changes the reservation set.
    path.write_bytes(managed._gc_reservations.path.read_bytes())
    with gc_session_guard(gate) as reserved:
        assert package in reserved
    check(True)
    root.rename(tmp_path / "old-product")
    root.mkdir()
    with pytest.raises(ValueError, match="parent directory changed"):
        with gc_session_guard(gate):
            pytest.fail("reused the previous Product gate")
    with gc_session_guard(open_gate()) as reserved:
        assert package not in reserved


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
def test_product_gc_guard_rejects_unverified_history(managed, monkeypatch):
    from loushang.harness.plugin_management.package_gc_reservation import (
        PluginPackageGcReservationError,
        PluginPackageGcReservationJournal,
    )

    package = _gc_history(managed, 5, blocked=True)
    path = managed._gc_reservations.path
    info = path.parent.stat()
    gate = PluginPackageGcReservationJournal(
        path, parent_identity=(info.st_dev, info.st_ino)
    )
    with gate._session_guard() as reserved:
        assert package in reserved

    def unavailable(*args, **kwargs):
        raise OSError("unavailable session index")

    monkeypatch.setattr(_lookup.sqlite3, "connect", unavailable)
    with gate._session_guard() as reserved:
        assert package in reserved
    with path.open("ab") as stream:
        stream.write(b'{"invalid":1}\n')
    for guard in (gate._session_guard, gate.guard, gate.read_guard):
        with pytest.raises(PluginPackageGcReservationError):
            with guard():
                pytest.fail("accepted corrupt Product GC reservations")


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
def test_product_gc_blocks_selected_package_before_store_access(managed, monkeypatch):
    from unittest.mock import Mock

    from loushang.harness.plugin_management.adapters import package_product as product
    from loushang.harness.plugin_management.package_gc_reservation import (
        PluginPackageGcReservationJournal,
    )

    key = managed.installation_key("coding.base")
    package = _gc_history(managed, 10, blocked=True)
    path = managed._gc_reservations.path
    info = path.parent.stat()
    gate = PluginPackageGcReservationJournal(
        path, parent_identity=(info.st_dev, info.st_ino)
    )
    reader = product.PackageProductSelectedRootReader(
        product_id=key.product_id,
        scope_id=key.scope_id,
        installation_scope=key.installation_scope,
        desired_state=product.PluginDesiredStateLedger(managed.desired.path, gc_gate=gate),
        bindings=Mock(spec=product.PluginPackageGcBindingJournal),
        committed_sets=Mock(spec=product.PackageCommittedSetJournal),
        root_settlements=Mock(spec=product.PackageStoreSettlementJournal),
        root_store=Mock(),
        gc_gate=gate,
    )
    with gate._session_guard() as view:
        assert package in view
    with _lookup.admission_read_scope(interactive=True):
        monkeypatch.setattr(gate, "_replay_unlocked", lambda: pytest.fail("GC replay"))
        with pytest.raises(product.PackageProductRuntimeReadError, match="not selected"):
            reader.read_selected_file(key, "manifest.json", max_bytes=1024)
    reader.bindings.records.assert_not_called()
    reader.root_store.read_root_file.assert_not_called()


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
@pytest.mark.parametrize("prior", ["missing", "stale", "unsealed"])
def test_product_gc_writer_restores_session_index(managed, monkeypatch, prior):
    from loushang.harness.plugin_management.package_gc_reservation import (
        PluginPackageGcReservationJournal,
    )

    path = managed._gc_reservations.path
    info = path.parent.stat()
    gate = PluginPackageGcReservationJournal(
        path, parent_identity=(info.st_dev, info.st_ino)
    )
    if prior == "stale":
        _gc_history(managed, 3)
        gate.prepare_session_index()
    package = _gc_history(managed, 20, blocked=True)
    if prior == "unsealed":
        gate.prepare_session_index()
        with _lookup.journal_index(path, schema=gate._session_schema(), admission=True) as view:
            view.seal.unlink()
    with gate.read_snapshot_guard() as snapshot:
        [pending] = snapshot.active

    loads = []
    replay = gate._replay_unlocked

    def observe(**kwargs):
        loads.append(path)
        return replay(**kwargs)

    monkeypatch.setattr(gate, "_replay_unlocked", observe)
    gate.cancel(
        pending.reservation_id, operation_id="release", idempotency_key="release",
        reason_code="probe",
    )
    assert loads == [path]
    with gate._session_guard() as reserved:
        assert package not in reserved
    assert loads == [path]


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
def test_product_gc_writer_rejects_corruption_even_with_session_view(managed, monkeypatch):
    from loushang.harness.plugin_management.package_gc_reservation import (
        PluginPackageGcReservationError,
        PluginPackageGcReservationJournal,
    )

    _gc_history(managed, 2, blocked=True)
    path = managed._gc_reservations.path
    info = path.parent.stat()
    gate = PluginPackageGcReservationJournal(path, parent_identity=(info.st_dev, info.st_ino))
    gate.prepare_session_index()
    with gate.read_snapshot_guard() as snapshot:
        [pending] = snapshot.active

    def reject():
        raise PluginPackageGcReservationError(
            "authoritative read failed", code="plugin_package_gc_journal_corrupt", path=path
        )

    before = path.read_bytes()
    monkeypatch.setattr(gate, "_replay_unlocked", reject)
    with pytest.raises(PluginPackageGcReservationError, match="authoritative read failed"):
        gate.cancel(
            pending.reservation_id, operation_id="release", idempotency_key="release",
            reason_code="probe",
        )
    assert path.read_bytes() == before


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
def test_product_session_epoch_scope_rechecks_source(product_leases, monkeypatch):
    from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
        PackageEpochFenceError,
        PackageEpochFenceJournal,
    )

    journal = product_leases.fences
    store = product_leases.store_id
    current = journal.current(store)
    loads = []
    load = PackageEpochFenceJournal._load_unlocked

    def observe(self):
        loads.append(self.path)
        return load(self)

    monkeypatch.setattr(PackageEpochFenceJournal, "_load_unlocked", observe)
    with _lookup.admission_read_scope(interactive=True):
        assert journal.current(store) == current
        assert PackageEpochFenceJournal(journal.path).current(store) == current
        assert len(loads) == 1
    with _lookup.admission_read_scope(interactive=True):
        assert journal.current(store) == current
        assert len(loads) == 2
        other = journal.path.with_suffix(".other")
        other.write_bytes(journal.path.read_bytes().replace(b"package-store:test", b"package-store:fake"))
        other.replace(journal.path)
        with pytest.raises(PackageEpochFenceError):
            journal.current(store)


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
def test_product_session_commit_tombstone_invalidates_selection(tmp_path, monkeypatch):
    from tests.harness.resources.packages import test_plc9b_committed_sets as sets

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    journal = sets.PackageCommittedSetJournal(tmp_path / "commit.jsonl")
    commit = sets._publish(journal)

    def query():
        return journal.current_with_tombstone(
            sets.OPERATION_ID, root_ref_id=commit.root_ref.ref_id, session=True
        )

    with _lookup.admission_read_scope(interactive=True):
        record, tombstone = query()
        assert record and record.committed_set == commit and not tombstone
        with monkeypatch.context() as patch:
            patch.setattr(journal, "_load_events_unlocked", lambda: pytest.fail("replay"))
            assert query() == (record, False)
        journal.tombstone(record)
        assert query() == (record, True)
        with journal.path.open("ab") as stream:
            stream.write(b'{}\n')
        with pytest.raises(sets.PackageCommittedSetJournalError):
            query()


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
def test_product_session_store_tombstone_invalidates_selection(tmp_path, monkeypatch):
    from tests.harness.resources.packages import (
        test_plc9b_posix_materialization as store,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    _, _, request, candidate, _, payloads = store._requests_and_candidates()
    root = tmp_path / "store"
    root.mkdir(mode=0o700)
    journal = store.PackageStoreSettlementJournal(tmp_path / "settlements.jsonl")
    owner = store.PosixPackagePluginRootMaterializationStore(
        root, store_identity="plugin-revision-store", settlement_journal=journal
    )
    owner.stage_root(request, candidate)
    [settlement] = journal.records()
    members = tuple((name, len(data)) for name, data in payloads.items())
    with _lookup.admission_read_scope(interactive=True):
        assert owner.read_root_files(settlement, members) == tuple(payloads.values())
        with monkeypatch.context() as patch:
            patch.setattr(journal, "_load_events_unlocked", lambda: pytest.fail("replay"))
            assert owner.read_root_files(settlement, members) == tuple(payloads.values())
        journal.tombstone(settlement)
        with pytest.raises(store.PackagePhysicalStagingError) as refused:
            owner.read_root_files(settlement, members)
        assert refused.value.code == "package_publication_collision"


def _epoch_chain(tmp_path, count):
    from loushang.harness.resources.packages.plugin_lifecycle import (
        epoch_fence as fences,
    )

    path = tmp_path / "epoch.jsonl"
    journal = fences.PackageEpochFenceJournal(path)
    previous = None
    with path.open("xb") as stream:
        for i in range(1, count + 1):
            request = fences.PackageEpochFenceRequestV1.create(
                store_id="store:probe", prior_fence=previous,
                legacy_root_identity=f"{i:064x}", fenced_root_identity=f"{i + 1:064x}",
                namespace_id=f"{i:064x}", minimum_runtime_version="1",
                minimum_runtime_protocol_epoch=1, quiescence_receipt_id="a" * 64,
                snapshot_receipt_id="b" * 64, root_switch_receipt_id="c" * 64,
            )
            if i == count:
                break
            previous = fences.PackageEpochFenceReceiptV1.create(request)
            stream.write(fences._epoch_line(fences.PackageEpochFenceRecordV1(i, previous)))
    return journal, journal.publish(request)


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
@pytest.mark.parametrize("count", [3, 1000])
def test_product_epoch_tail_is_bounded(tmp_path, monkeypatch, count):
    from loushang.harness.resources.packages.plugin_lifecycle import (
        epoch_fence as fences,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    journal, latest = _epoch_chain(tmp_path, count)
    expected = journal.records()
    assert len(expected) == count
    decoded = []
    decode = fences.decode_jsonl

    def observe(raw, **kwargs):
        result = decode(raw, **kwargs)
        decoded.append((len(raw), len(result.records)))
        return result

    with monkeypatch.context() as patch:
        patch.setattr(fences, "decode_jsonl", observe)
        patch.setattr(
            fences.PackageEpochFenceJournal, "_load_unlocked",
            lambda self: pytest.fail("replayed complete epoch history"),
        )
        for read_only in (True, False):
            with _lookup.admission_read_scope(interactive=True):
                reader = fences.PackageEpochFenceJournal(journal.path, read_only=read_only)
                assert reader.recent() == expected[-2:]
                assert reader.current(latest.store_id) == latest
                assert reader.current("store:other") is None
    assert len(decoded) == 2
    assert all(size < 16384 and rows == 2 for size, rows in decoded)
    with _lookup.admission_read_scope(interactive=True):
        assert journal.recent() == expected[-2:]
        assert journal.records() == expected
    print("epoch chain", count, "source bytes", journal.path.stat().st_size, "decoded", decoded)


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
@pytest.mark.parametrize("fault", ["prefix", "replace", "partial", "missing", "corrupt"])
def test_product_epoch_tail_revalidation(tmp_path, monkeypatch, fault):
    from loushang.harness.resources.packages.plugin_lifecycle import (
        epoch_fence as fences,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    journal, latest = _epoch_chain(tmp_path, 20)
    path = journal.path
    proof = _lookup._derived_path(path, fences._EPOCH_TAIL.encode(), True, True).with_suffix(".verified")
    assert proof.stat().st_size == 32
    original = path.read_bytes()
    if fault == "missing":
        proof.unlink()
    elif fault == "corrupt":
        proof.write_bytes(b"x" * 32)
    elif fault == "partial":
        with path.open("ab") as stream:
            stream.write(b'{"partial":')
    else:
        target = path if fault == "prefix" else path.with_suffix(".new")
        target.write_bytes(original.replace(b"store:probe", b"store:other", 1))
        if target != path:
            target.replace(path)
    before = path.read_bytes()
    reader = fences.PackageEpochFenceJournal(path, read_only=True)
    with _lookup.admission_read_scope(interactive=True):
        if fault in {"prefix", "replace", "partial"}:
            with pytest.raises(fences.PackageEpochFenceError):
                reader.current(latest.store_id)
        else:
            assert reader.current(latest.store_id) == latest
            assert not proof.exists() if fault == "missing" else proof.read_bytes() == b"x" * 32
            assert journal.current(latest.store_id) == latest
            assert proof.stat().st_size == 32 and proof.read_bytes() != b"x" * 32
    assert path.read_bytes() == before


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
def test_product_epoch_reopen_after_native_cutovers(tmp_path, monkeypatch):
    from tests.harness.resources.packages import test_plc9b_posix_epoch_cutover as posix

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    owner, journal, _, _, authority, _, epochs = posix._owner(tmp_path)

    def advance(prior, number):
        request = posix.PackagePosixEpochCutoverRequestV1.create(
            store_id=posix.STORE_ID,
            prior_fence=prior,
            expected_legacy_root_identity=owner.current_root_identity(),
            namespace_id=f"{number:064x}",
            minimum_runtime_version=f"{number}.0.0",
            minimum_runtime_protocol_epoch=number,
        )
        result = owner.cutover(request)
        assert result.fence is not None
        return result

    def reopen():
        with monkeypatch.context() as patch:
            patch.setattr(journal, "_load_unlocked", lambda: pytest.fail("full epoch history"))
            return owner.reopen_fenced(
                authority, store_id=posix.STORE_ID, epoch_journal=journal,
                epochs_root_name=epochs.name,
            )

    first = advance(None, 1)
    second = advance(first.fence, 2)
    third = advance(second.fence, 3)
    with _lookup.admission_read_scope(interactive=True):
        assert reopen() == third
        fourth = advance(third.fence, 4)
        assert reopen() == fourth
        assert len(journal.records()) == 4
        active = epochs / fourth.fence.request.namespace_id
        active.rename(epochs / "displaced")
        active.mkdir(mode=0o700)
        with pytest.raises(posix.PackagePosixEpochCutoverError):
            reopen()


@pytest.mark.skipif(sys.platform != "linux", reason="Linux Product admission")
def test_product_epoch_tail_does_not_certify_changed_prefix_during_append(tmp_path, monkeypatch):
    from loushang.harness.resources.packages.plugin_lifecycle import (
        epoch_fence as fences,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    journal, latest = _epoch_chain(tmp_path, 5)
    append = journal._append_unlocked

    def interfere(records, record):
        append(records, record)
        raw = journal.path.read_bytes()
        journal.path.write_bytes(raw.replace(b"store:probe", b"store:other", 1))

    monkeypatch.setattr(journal, "_append_unlocked", interfere)
    journal.publish(fences.PackageEpochFenceRequestV1.create(
        store_id=latest.store_id, prior_fence=latest,
        legacy_root_identity=latest.fenced_root_identity,
        fenced_root_identity="f" * 64, namespace_id="e" * 64,
        minimum_runtime_version="2", minimum_runtime_protocol_epoch=2,
        quiescence_receipt_id="a" * 64, snapshot_receipt_id="b" * 64,
        root_switch_receipt_id="c" * 64,
    ))
    with _lookup.admission_read_scope(interactive=True):
        with pytest.raises(fences.PackageEpochFenceError):
            journal.current(latest.store_id)


@pytest.mark.parametrize("unavailable", [False, True])
def test_product_lease_old_writer_orphan_repair(product_leases, monkeypatch, unavailable):
    from loushang.harness.journal import _lookup
    from loushang.harness.resources.packages.plugin_lifecycle.lease_registry import (
        PackageEpochRuntimeLeaseRegistryError,
    )

    registry = product_leases
    with monkeypatch.context() as patch:
        patch.setattr(registry, "_session_lookup", False)
        orphan = registry.register(runtime_id="runtime:dead", runtime_protocol_epoch=2)
        orphan._lock.__exit__(None, None, None)

    def offline(*args, **kwargs):
        raise OSError("index unavailable")

    with monkeypatch.context() as patch:
        if unavailable:
            patch.setattr(_lookup.sqlite3, "connect", offline)
        live = registry.register_session(runtime_id="runtime:other", runtime_protocol_epoch=2)
    with live:
        with pytest.raises(PackageEpochRuntimeLeaseRegistryError) as collision:
            registry.register_session(runtime_id="runtime:dead", runtime_protocol_epoch=2)
        assert collision.value.code == "package_epoch_lease_orphaned"
        with pytest.raises(PackageEpochRuntimeLeaseRegistryError) as blocked:
            with registry.exclusive_runtime_quiescence(store_id=registry.store_id):
                pytest.fail("orphan allowed offline mutation")
        assert blocked.value.code == "package_epoch_lease_orphaned"
        registry.repair_orphan(orphan.lease.lease_id)
        monkeypatch.setattr(registry, "_load_unlocked", lambda: pytest.fail("replayed after repair"))
        with registry.register_session(runtime_id="runtime:dead", runtime_protocol_epoch=2) as new:
            assert new.lease.lease_id != orphan.lease.lease_id
            snapshot = registry.snapshot(store_id=registry.store_id)
            assert set(snapshot.active_leases) == {live.lease, new.lease}


@pytest.mark.parametrize("fault", ["missing", "offline", "lost-update", "replaced"])
def test_product_lease_local_witness(product_leases, monkeypatch, fault):
    from loushang.harness.journal import _lookup
    from loushang.harness.resources.packages.plugin_lifecycle import lease_registry
    from loushang.harness.resources.packages.plugin_lifecycle.epoch_fence import (
        PackageEpochRuntimeAdmissionRequestV1,
    )

    registry = product_leases
    fence = registry.fences.current(registry.store_id)
    load = registry._load_unlocked
    reads = []

    def history():
        reads.append(True)
        return load()

    def offline(*args, **kwargs):
        raise OSError("offline")

    with registry.register(runtime_id="runtime:foreign", runtime_protocol_epoch=2) as foreign:
        with monkeypatch.context() as patch:
            if fault == "lost-update":
                patch.setattr(lease_registry, "update_index", lambda *_: None)
            elif fault == "offline":
                patch.setattr(_lookup.sqlite3, "connect", offline)
            with registry.register_session(runtime_id="runtime:self", runtime_protocol_epoch=2) as own:
                request = PackageEpochRuntimeAdmissionRequestV1.create(
                    fence=fence, runtime_id=own.lease.runtime_id, runtime_version="2.0.0",
                    runtime_protocol_epoch=2, runtime_epoch=own.lease.runtime_epoch,
                    store_root_identity=own.lease.store_root_identity, lease_id=own.lease.lease_id,
                )
                if fault == "missing":
                    with registry._lookup() as index:
                        index.seal.unlink()
                elif fault == "replaced":
                    replacement = registry.path.with_suffix(".copy")
                    replacement.write_bytes(registry.path.read_bytes())
                    replacement.chmod(0o600)
                    replacement.replace(registry.path)
                patch.setattr(registry, "_load_unlocked", history)
                assert registry.session_revision(request) == 2
                assert bool(reads) == (fault == "replaced")
            assert bool(reads) == (fault == "replaced")
        # An exact witness must never seal a partial active set over the peer.
        assert registry.snapshot(store_id=registry.store_id).active_leases == (foreign.lease,)
        with pytest.raises(lease_registry.PackageEpochRuntimeLeaseRegistryError) as stale:
            registry.session_revision(request)
        assert stale.value.code == "package_epoch_lease_stale"


@pytest.mark.skipif(sys.platform != "linux", reason="Linux idle proof")
@pytest.mark.parametrize("fault", ["index", "old-writer", "changed", "truncated", "corrupt", "link"])
def test_product_lease_idle_restart(product_leases, monkeypatch, fault):
    registry = product_leases
    with registry.register_session(runtime_id="runtime:first", runtime_protocol_epoch=2):
        pass
    marker = _lookup._derived_path(
        registry.path, registry._idle_domain.encode(), True, True
    ).with_suffix(".idle")
    assert marker.stat().st_size == 40
    with registry._lookup() as index:
        index.seal.unlink()
    peer = None
    if fault == "old-writer":
        with monkeypatch.context() as patch:
            patch.setattr(registry, "_session_lookup", False)
            peer = registry.register(runtime_id="runtime:peer", runtime_protocol_epoch=2)
    elif fault == "changed":
        new = registry.path.with_suffix(".changed")
        new.write_bytes(registry.path.read_bytes())
        new.chmod(0o600)
        new.replace(registry.path)
    elif fault == "truncated":
        marker.write_bytes(b"")
    elif fault == "corrupt":
        marker.write_bytes((42).to_bytes(8, "big") + marker.read_bytes()[8:])
    elif fault == "link":
        target = marker.with_suffix(".saved")
        marker.rename(target)
        marker.symlink_to(target)

    reopened = type(registry)(
        path=registry.path, coordination_lock=registry.coordination_lock, file_io=registry._io,
        fences=registry.fences, store_id=registry.store_id, session_lookup=True,
    )
    reads = []
    load = reopened._load_unlocked

    def observe():
        reads.append(True)
        return load()

    monkeypatch.setattr(reopened, "_load_unlocked", observe)
    try:
        with reopened.register_session(runtime_id="runtime:second", runtime_protocol_epoch=2) as own:
            snapshot = reopened.snapshot(store_id=registry.store_id)
            assert snapshot.owner_revision == (4 if peer else 3)
            assert set(snapshot.active_leases) == ({own.lease, peer.lease} if peer else {own.lease})
        assert len(reads) == int(fault != "index")
        assert set(load()[1]) == ({peer.lease.lease_id} if peer else set())
    finally:
        if peer:
            peer.release()


def test_retirement_one_revision_skips_other_memberships(managed, monkeypatch):
    from contextlib import ExitStack

    old = acquire(managed, 1)
    key = old.installation_key
    _toggle(managed, key, "disable")
    _toggle(managed, key, "enable")
    with ExitStack() as stack:
        stack.callback(old.close)
        for i in range(2, 34):
            current = acquire(managed, i)
            stack.callback(current.close)
        [intent] = managed.management_retirement_intents()
        ledger = managed.instances
        original = ledger.snapshot()
        ref = old.instance_revision_ref
        other = current.instance_revision_ref
        assert len(original.instance(other).open_family_ids) == 33
        assert ledger.instance_snapshot(other) == original.instance(other)

        with monkeypatch.context() as patch:
            read = _lookup.JournalIndex.get
            counts = []

            def observe(index, kind, key):
                rows = read(index, kind, key)
                if kind == "member":
                    counts.append(len(rows))
                return rows

            patch.setattr(_lookup.JournalIndex, "get", observe)
            patch.setattr(ledger, "snapshot", lambda: pytest.fail("unrelated family scan"))
            assert ledger.instance_snapshot(ref) == original.instance(ref)
            assert managed.reconcile_retirement(intent)
            assert counts and max(counts) == 1
            old.close()
            assert len(ledger.instance_snapshot(ref).open_family_ids) == 1
            patch.setattr(ledger, "events", lambda: pytest.fail("replayed Session history"))
            patch.setattr(ledger, "_load_epoch_records_unlocked", lambda: pytest.fail("full replay"))
            assert not managed.reconcile_retirement(intent)
            assert max(counts) == 1
        after = ledger.snapshot()
        assert after.instance(ref).state == "RETIRED"
        assert after.instance(other) == original.instance(other)


def test_retirement_cleanup_checks_each_event_once(managed):
    from dataclasses import replace

    from loushang.harness.plugin_management.package_lifecycle import (
        PluginPackageLifecycleError,
    )

    key = managed.installation_key("coding.base")
    for i in range(3):
        cycle(managed, i)
        _toggle(managed, key, "disable")
        managed.reconcile_retirements()
        _toggle(managed, key, "enable")
    packages = managed.packages
    tasks = sorted(
        (entry.task for entry in packages.snapshot().cleanup_tasks),
        key=lambda task: task.source_runtime_revision,
        reverse=True,
    )
    assert len(tasks) == 3
    evidence = packages._load_sources()
    reads = []

    class Observed(tuple):
        def __getitem__(self, position):
            assert position == len(reads)
            reads.append(position)
            return super().__getitem__(position)

    packages._validate_cleanup_sources(
        tasks, sources=replace(evidence, runtime_events=Observed(evidence.runtime_events)), replay=True
    )
    assert len(reads) == tasks[0].source_runtime_revision
    # Move the first direct release before its own cleanup. Later tasks
    # remain valid, so checking only the latest inventory would miss this.
    events = list(evidence.runtime_events)
    cut = tasks[-1].source_runtime_revision
    assert events[cut].release.family_id == tasks[-1].source_family.family_id
    events[cut - 1], events[cut] = events[cut], events[cut - 1]
    with pytest.raises(PluginPackageLifecycleError, match="source family"):
        packages._validate_cleanup_sources(
            tasks, sources=replace(evidence, runtime_events=tuple(events)), replay=True
        )


def test_retirement_host_cleanup_retry_and_original_revisions(managed, monkeypatch):
    from loushang.harness.plugin_management.package_lifecycle import (
        PluginPackageLifecycleError,
    )
    from tests.harness.plugin_management.test_package_lifecycle import _family_release

    ledger = managed.instances
    packages = managed.packages
    for i in range(12):
        cycle(managed, i)
    key = managed.installation_key("coding.base")
    _toggle(managed, key, "disable")
    [intent] = managed.management_retirement_intents()
    instance = ledger.begin_drain(intent)
    family = instance.activation.direct_host_family
    # Leave the host open after committing the exact owner plan.
    with monkeypatch.context() as patch:
        patch.setattr(type(managed), "_complete_ready_retirement", lambda *_: None)
        managed.reconcile_retirements()

    def handoff():
        return packages.handoff_cleanup_and_release(
            family.family_id, retirement_target_id=None, cleanup_kind="host.shutdown",
            operation_id="host-handoff", idempotency_key="host-key",
            cleanup_reference="host:fixture", family_release=_family_release(family, suffix="host"),
        )

    def fail_release(*args):
        raise OSError("injected release failure")

    with monkeypatch.context() as patch:
        patch.setattr(ledger, "release_family", fail_release)
        with pytest.raises(OSError, match="injected release failure"):
            handoff()
    [task] = [row.task for row in packages.snapshot().cleanup_tasks]
    assert ledger.snapshot().family(family.family_id) == family
    with monkeypatch.context() as patch:
        patch.setattr(ledger, "events", lambda: pytest.fail("loaded full history"))
        patch.setattr(ledger, "snapshot", lambda: pytest.fail("loaded full inventory"))
        assert handoff() == handoff() == task
        host = packages._host_cleanup_sources(family.family_id)
        assert host.runtime_snapshot.family is None
        assert host.runtime_snapshot.journal_revision > task.source_runtime_revision
        assert len(host.runtime_snapshot.events) < task.source_runtime_revision
    assert ledger.snapshot().family(family.family_id) is None
    assert len(packages.snapshot().cleanup_tasks) == 1
    full = packages._load_sources()
    for revision in (1, task.source_runtime_revision + 1):
        invalid = type(task).create(
            source_runtime_revision=revision, source_family=family,
            coordination_kind=task.coordination_kind, coordination_id=task.coordination_id,
            retirement_target_id=None, cleanup_kind=task.cleanup_kind,
            operation_id=task.operation_id, idempotency_key=task.idempotency_key,
            cleanup_reference=task.cleanup_reference,
        )
        for sources in (host, full):
            with pytest.raises(PluginPackageLifecycleError):
                packages._validate_cleanup_sources([invalid], sources=sources, replay=True)


@pytest.mark.parametrize("mode", ["indexed", "old-writer", "rebuild"])
def test_retirement_host_cleanup_mixed_owner_sources(tmp_path, monkeypatch, mode):
    from tests.harness.plugin_management.test_package_lifecycle import (
        _attempt,
        _context,
        _family_release,
        _handoff_owner,
        _prepare_graceful_retirement,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    graph = _context(tmp_path)
    prepared = _prepare_graceful_retirement(graph)
    owner = _handoff_owner(graph, prepared)
    packages = graph.packages
    direct = prepared.direct_family
    assert packages._host_cleanup_sources(direct.family_id) is not None
    assert graph.runtime.host_cleanup_sources(
        direct.family_id, desired_state=object(), retirement_sets=graph.sets
    ) is None
    if mode == "old-writer":
        with graph.runtime._session_index() as index:
            index.db.execute(
                "UPDATE entries SET payload='' WHERE kind='released' AND key=?",
                (prepared.owner_family.family_id,),
            )
            index.checkpoint(index.revision)
    elif mode == "rebuild":
        with graph.runtime._session_index() as index:
            index.seal.unlink()
        graph.runtime.prepare_session_index()
    loads = []
    load = packages._load_sources

    def observe():
        loads.append(True)
        return load()

    with monkeypatch.context() as patch:
        patch.setattr(packages, "_load_sources", observe)
        if mode != "old-writer":
            patch.setattr(graph.runtime, "events", lambda: pytest.fail("unrelated history"))
            patch.setattr(graph.runtime, "snapshot", lambda: pytest.fail("inventory scan"))
        assert _handoff_owner(graph, prepared) == owner
        packages.record_cleanup_attempt(_attempt(owner, 1, "succeeded", suffix="owner"))
        task = packages.handoff_cleanup_and_release(
            direct.family_id, retirement_target_id=None, cleanup_kind="host.shutdown",
            operation_id="host-handoff", idempotency_key="host-key",
            cleanup_reference="host:fixture", family_release=_family_release(direct, suffix="host"),
        )
    assert len(loads) == (3 if mode == "old-writer" else 0)
    assert {row.task.cleanup_id for row in packages.snapshot().cleanup_tasks} == {
        owner.cleanup_id, task.cleanup_id
    }


def test_retirement_host_cleanup_security_and_gc(tmp_path, monkeypatch):
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceRevocationV1,
    )
    from loushang.harness.plugin_management.package_lifecycle import (
        PluginPackageLifecycleError,
    )
    from tests.harness.plugin_management.test_package_lifecycle import (
        _activate,
        _context,
        _family_release,
        _install_enable,
        _key,
    )

    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    graph = _context(tmp_path)
    key = _key("plugin.a")
    _install_enable(graph, key)
    active = _activate(graph, key)
    direct = active.activation.direct_host_family
    revoke = PluginInstanceRevocationV1.create(
        installation_key=key, instance_revision_ref=active.instance_revision_ref,
        operation_id="revoke-a", idempotency_key="revoke-request-a",
        authority_reference="security:a", reason_code="digest.compromised",
    )
    graph.runtime.begin_revoke(revoke)
    events = graph.runtime.events
    reads = []

    def observe():
        reads.append(True)
        return events()

    monkeypatch.setattr(graph.runtime, "events", observe)
    task = graph.packages.handoff_cleanup_and_release(
        direct.family_id, retirement_target_id=None, cleanup_kind="host.security",
        operation_id="security-host", idempotency_key="security-host-key",
        cleanup_reference="host:security", family_release=_family_release(direct, suffix="host"),
    )
    assert task.coordination_kind == "security"
    assert task.coordination_id == revoke.revocation_id
    assert not reads
    with pytest.raises(PluginPackageLifecycleError) as blocked:
        graph.packages.gc_candidates()
    assert blocked.value.code == "plugin_package_recovery_incomplete"
    assert reads
    barrier = graph.packages.complete_startup_recovery(
        operation_id="recovery", idempotency_key="recovery-1", recovery_reference="offline:1"
    )
    assert barrier.open_cleanup_ids == (task.cleanup_id,)
    reads.clear()
    assert not graph.packages.gc_candidates()
    assert reads
