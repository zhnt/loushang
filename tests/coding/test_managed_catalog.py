from __future__ import annotations

import asyncio
import errno
import hashlib
import os
import sys
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from loushang.ai.types import ImagePart, ToolResultMessage, UserMessage
from loushang.apphost.managed.workspaces import WorkspaceRegistry
from loushang.apphost.workspace_registry import (
    HostWorkspaceRegistryPort,
    Workspace,
    WorkspaceRegistrationError,
)
from loushang.appserver.protocol import (
    AppErrorCodeV1,
    AppServiceError,
    SessionAvailabilityV1,
    SessionCompatibilityV1,
    WorkspaceRequestV1,
)
from loushang.appservice.discovery_ports import HostedSessionDiscoveryScopeV1
from loushang.coding.composition.plan import CODING_CAPABILITY_PROFILE_METADATA_KEY
from loushang.coding.composition.provenance import CODING_COMPOSITION_HEADER_KEY
from loushang.coding.hosted.catalog import (
    CodingHostedCatalogError,
    CodingHostedSessionCatalogV1,
)
from loushang.coding.hosted.managed.catalog import CodingManagedSessionCatalogV1
from loushang.coding.hosted.workspace_catalog import CodingWorkspaceCatalog
from loushang.coding.session.manager import SessionManager
from loushang.harness.conversation import StoreCommitOutcomeUnknown
from loushang.harness.conversation.stores import file as file_module
from loushang.harness.transcript.jsonl_file import (
    load_agent_transcript_file,
    write_agent_transcript_export,
)
from loushang.harness.transcript.writer_lease import TranscriptWriterError

from .test_hosted_catalog import _intent
from .test_managed_launch import managed_workspace as managed_workspace

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux owned managed catalog")


def catalog(tmp_path, *, workspace=None):
    root = tmp_path / "sessions"
    root.mkdir(mode=0o700, exist_ok=True)
    return CodingManagedSessionCatalogV1(session_root=root, workspace=workspace or tmp_path)


def tree(root):
    # Same complete oracle as test_writer_root_binding; callers include the
    # Session root's parent so sibling attachment/index trees are covered.
    return {str(path.relative_to(root)): (
        path.lstat().st_mode, path.lstat().st_ino, path.lstat().st_mtime_ns,
        path.read_bytes() if path.is_file() else None,
    ) for path in (root, *root.rglob("*"))}


@pytest.mark.parametrize("grant", [False, True])
def test_missing_root_discovery_readonly_and_creation_requires_grant(tmp_path, grant):
    async def scenario():
        root = tmp_path / "new" / "sessions"
        owner = CodingManagedSessionCatalogV1(
            session_root=root, workspace=tmp_path, initialize_session_root=grant,
        )
        try:
            before = tree(tmp_path)
            for scope in owner.scopes:
                assert not (await discovery(owner, scope)).candidates
            assert not await owner.list_identities(tuple(s.discovery_scope for s in owner.scopes), limit=256)
            assert tree(tmp_path) == before
            if not grant:
                with pytest.raises(TranscriptWriterError, match="unavailable"):
                    await owner.create_candidate(_intent(owner.scopes[0]))
                assert tree(tmp_path) == before
            else:
                active = await owner.create_candidate(_intent(owner.scopes[0]))
                try:
                    assert len(tuple(root.glob("*.jsonl"))) == 1
                    assert root.stat().st_mode & 0o777 == 0o700
                    assert not owner._root_initialization
                finally:
                    await active.close()
        finally:
            await owner.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("observe_existing", [False, True])
def test_missing_old_root_never_gets_a_second_initialization_grant(tmp_path, observe_existing):
    async def scenario():
        root = tmp_path / "sessions"
        owner = CodingManagedSessionCatalogV1(
            session_root=root, workspace=tmp_path, initialize_session_root=True,
        )
        active = None
        try:
            if observe_existing:
                root.mkdir(mode=0o700)
                await discovery(owner, owner.scopes[0])
            else:
                active = await owner.create_candidate(_intent(owner.scopes[0]))
            assert not owner._root_initialization
            saved = tmp_path / "saved-sessions"
            root.rename(saved)
            with pytest.raises(TranscriptWriterError, match="unavailable"):
                await owner.create_candidate(_intent(owner.scopes[1]))
            assert not root.exists() and saved.is_dir()
            fresh = CodingManagedSessionCatalogV1(session_root=root, workspace=tmp_path)
            try:
                with pytest.raises(TranscriptWriterError, match="unavailable"):
                    await fresh.create_candidate(_intent(fresh.scopes[0]))
                assert not root.exists()
            finally:
                await fresh.close()
        finally:
            if active is not None:
                await active.close()
            await owner.close()

    asyncio.run(scenario())


def test_history_deletion_matches_the_hosted_identity(tmp_path):
    async def scenario():
        owner = catalog(tmp_path)
        try:
            candidate = await owner.create_candidate(_intent(owner.scopes[0]))
            await candidate.close()
            identity = candidate._binding.record.identity
            path = candidate._binding.record.path
            assert path.is_file()
            with pytest.raises(CodingHostedCatalogError):
                await owner.delete_session_history(replace(identity, continuity_id="different"))
            assert path.is_file()
            await owner.delete_session_history(identity)
            assert not path.exists()
            assert not (await discovery(owner, owner.scopes[0])).candidates
        finally:
            await owner.close()

    asyncio.run(scenario())


def test_failed_initialization_keeps_sync_owner_without_reissuing_grant(tmp_path, monkeypatch):
    from loushang.harness.journal import _directory_lease as directory_module

    async def scenario():
        root = tmp_path / "new" / "sessions"
        owner = CodingManagedSessionCatalogV1(
            session_root=root, workspace=tmp_path, initialize_session_root=True,
        )
        sync = os.fsync
        identity = tmp_path.stat()

        def fail_sync(fd):
            if os.path.samestat(os.fstat(fd), identity):
                raise OSError("sync unavailable")
            return sync(fd)

        try:
            with monkeypatch.context() as patch:
                patch.setattr(directory_module.os, "fsync", fail_sync)
                with pytest.raises(TranscriptWriterError, match="unavailable"):
                    await owner.create_candidate(_intent(owner.scopes[0]))
                retained, = owner._owned_factory.pending_preparations
                assert retained.cleanup_pending and not owner._root_initialization
                assert root.parent.exists() and not root.exists()
                with pytest.raises(TranscriptWriterError, match="unavailable"):
                    await owner.create_candidate(_intent(owner.scopes[0]))
                assert owner._owned_factory.pending_preparations == (retained,)
                with pytest.raises(TranscriptWriterError, match="unavailable"):
                    await owner.close()
                assert not root.exists()
            await owner.close()
            assert not retained.cleanup_pending and not root.exists()
            assert root.parent.is_dir()
        finally:
            await owner.close()

    asyncio.run(scenario())


def test_discovery_observation_revokes_grant_even_if_root_disappears_before_return(tmp_path, monkeypatch):
    async def scenario():
        root = tmp_path / "sessions"
        owner = CodingManagedSessionCatalogV1(
            session_root=root, workspace=tmp_path, initialize_session_root=True,
        )
        read = owner._read_discovery

        def appear_read_disappear(*args, **kwargs):
            root.mkdir(mode=0o700)
            result = read(*args, **kwargs)
            root.rename(tmp_path / "saved-sessions")
            return result

        monkeypatch.setattr(owner, "_read_discovery", appear_read_disappear)
        try:
            result = await discovery(owner, owner.scopes[0])
            assert result.complete and not result.candidates
            assert not root.exists() and not owner._root_initialization
            with pytest.raises(TranscriptWriterError, match="unavailable"):
                await owner.create_candidate(_intent(owner.scopes[0]))
            assert not root.exists()
        finally:
            await owner.close()

    asyncio.run(scenario())


async def ordinary(owner, *, metadata=None, image=False):
    scope = owner.scopes[0]
    mask = os.umask(0o077)
    try:
        manager = await SessionManager.new(
            session_dir=scope.session_dir, cwd=str(scope.cwd),
            additional_header_metadata=metadata, defer_materialization=False,
        )
        try:
            await manager.append_message(UserMessage(
                role="user", timestamp=1.0,
                content=[ImagePart(type="image", data="aGVsbG8=", mime_type="image/png")] if image else "original",
            ))
            return manager.session_file
        finally:
            await manager.dispose_runtime_profile()
    finally:
        os.umask(mask)


async def discovery(owner, scope):
    return await owner.discover_sessions(
        HostedSessionDiscoveryScopeV1("coding", scope.scope, scope.fingerprint), stop=lambda: False,
    )


@pytest.mark.parametrize("reverse", [False, True])
def test_ordinary_history_two_views_same_identity_readonly_and_same_writer(tmp_path, reverse):
    async def scenario():
        first, second = catalog(tmp_path), catalog(tmp_path)
        path = await ordinary(first, image=True)
        original = path.read_bytes()
        header, _ = load_agent_transcript_file(path)
        expected = hashlib.sha256("\0".join((
            "coding.managed.continuity/v1", "coding", str(path.parent), header.conversation_id,
        )).encode()).hexdigest()
        scopes = first.scopes[::-1] if reverse else first.scopes
        before = tree(tmp_path)
        rows = await first.list_identities(tuple(s.discovery_scope for s in scopes), limit=256)
        assert len(rows) == 2 and rows[0].envelope == rows[1].envelope
        assert rows[0].envelope.continuity_id == expected
        assert rows[0].reference != rows[1].reference
        for scope in scopes:
            snapshot = await discovery(first, scope)
            assert snapshot.complete and len(snapshot.candidates) == 1
            assert snapshot.candidates[0].identity.scope is scope.scope
        assert tree(tmp_path) == before
        active = await first.open_candidate(rows[0].reference)
        try:
            other_rows = await second.list_identities((rows[1].scope,), limit=256)
            with pytest.raises(TranscriptWriterError, match="busy"):
                await second.open_candidate(other_rows[0].reference)
            manager = active._binding.manager_for_construction()
            assert manager.build_session_context().messages[0].content[0].data == "aGVsbG8="
            assert path.read_bytes() == original
        finally:
            await active.close()
        reopened = await second.open_candidate(other_rows[0].reference)
        try:
            await reopened._binding.manager_for_construction().append_message(
                UserMessage(role="user", content="continued", timestamp=2.0)
            )
            assert path.read_bytes().startswith(original)
        finally:
            await reopened.close()
            await first.close()
            await second.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("created_scope", [0, 1])
def test_managed_create_preserves_v1_identity_across_views_and_retry(tmp_path, created_scope):
    async def scenario():
        first = catalog(tmp_path)
        scope = first.scopes[created_scope]
        candidate = await first.create_candidate(_intent(scope))
        envelope = candidate.projection.envelope
        await candidate.close()
        await first.close()
        fresh = catalog(tmp_path)
        retry = await fresh.find_created_candidate(_intent(scope).request)
        assert retry.projection.envelope == envelope
        await retry.close()
        rows = await fresh.list_identities(tuple(s.discovery_scope for s in fresh.scopes), limit=256)
        assert len(rows) == 2 and all(row.envelope == envelope for row in rows)
        active = await fresh.open_candidate(rows[1 - created_scope].reference)
        assert active._binding.record.identity.scope is scope.scope
        await active.close()
        assert len(tuple(scope.session_dir.glob("*.jsonl"))) == 1
        await fresh.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("raw", [None, {}, {"version": 2}, {"scope": "invalid"}])
def test_invalid_hosted_metadata_never_falls_back_to_ordinary(tmp_path, raw):
    async def scenario():
        owner = catalog(tmp_path)
        await ordinary(owner, metadata={"coding.hosted": raw})
        before = tree(tmp_path)
        with pytest.raises(CodingHostedCatalogError):
            await owner.list_identities((owner.scopes[1].discovery_scope,), limit=256)
        assert tree(tmp_path) == before
        await owner.close()

    asyncio.run(scenario())


def test_cross_workspace_is_visible_only_globally_and_cannot_open(tmp_path):
    async def scenario():
        source = catalog(tmp_path)
        await ordinary(source)
        other = tmp_path / "other"
        other.mkdir()
        owner = catalog(tmp_path, workspace=other)
        before = tree(tmp_path)
        cwd, home = owner.scopes
        assert not (await discovery(owner, cwd)).candidates
        snapshot = await discovery(owner, home)
        assert snapshot.candidates[0].availability is SessionAvailabilityV1.UNAVAILABLE
        rows = await owner.list_identities((home.discovery_scope,), limit=256)
        with pytest.raises(CodingHostedCatalogError):
            await owner.open_candidate(rows[0].reference)
        assert tree(tmp_path) == before and not owner._owned_factory.pending_preparations
        await owner.close()
        await source.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("hidden_workspace", [False, True])
def test_different_files_with_same_identity_are_not_deduplicated(tmp_path, hidden_workspace):
    async def scenario():
        owner = catalog(tmp_path)
        path = await ordinary(owner)
        duplicate = path.parent / ("duplicate-" + path.name)
        header, records = load_agent_transcript_file(path)
        if hidden_workspace:
            header = replace(header, metadata={**header.metadata, "cwd": "/another-workspace"})
        write_agent_transcript_export(duplicate, header, records)
        for scopes in (owner.scopes, owner.scopes[::-1], (owner.scopes[0],)):
            with pytest.raises(CodingHostedCatalogError):
                await owner.list_identities(tuple(s.discovery_scope for s in scopes), limit=256)
        await owner.close()

    asyncio.run(scenario())


def test_changed_header_after_discovery_is_rejected_without_owned_admission(tmp_path):
    async def scenario():
        owner = catalog(tmp_path)
        path = await ordinary(owner)
        rows = await owner.list_identities((owner.scopes[0].discovery_scope,), limit=256)
        header, records = load_agent_transcript_file(path)
        write_agent_transcript_export(path, replace(header, metadata={**header.metadata, "cwd": "/elsewhere"}), records)
        before = tree(tmp_path)
        with pytest.raises(CodingHostedCatalogError):
            await owner.open_candidate(rows[0].reference)
        assert tree(tmp_path) == before
        await owner.close()

    asyncio.run(scenario())


def test_unsupported_runtime_is_observed_but_not_bound(tmp_path, monkeypatch):
    async def scenario():
        owner = catalog(tmp_path)
        path = await ordinary(owner)
        from loushang.coding.composition.plan import CODING_TRANSCRIPT_RUNTIME

        header, records = load_agent_transcript_file(path)
        key = CODING_TRANSCRIPT_RUNTIME.spec.metadata_key
        runtime = dict(header.metadata[key])
        runtime["productId"] = "another-product"
        write_agent_transcript_export(path, replace(header, metadata={**header.metadata, key: runtime}), records)

        async def forbidden(*args):
            raise AssertionError("unsupported catalog called runtime binder")

        monkeypatch.setattr(owner._owned_factory._lifecycle, "_bind_runtime_owned", forbidden)
        before = tree(tmp_path)
        scope = owner.scopes[1]
        snapshot = await discovery(owner, scope)
        assert snapshot.candidates[0].compatibility is SessionCompatibilityV1.UNSUPPORTED
        assert snapshot.candidates[0].availability is SessionAvailabilityV1.UNAVAILABLE
        rows = await owner.list_identities((scope.discovery_scope,), limit=256)
        with pytest.raises(CodingHostedCatalogError):
            await owner.open_candidate(rows[0].reference)
        assert tree(tmp_path) == before and not owner._owned_factory.pending_preparations
        await owner.close()

    asyncio.run(scenario())


def test_changed_environment_keeps_history_preview_and_allows_writable_open(
    tmp_path,
):
    async def scenario():
        owner = catalog(tmp_path)
        path = await ordinary(owner)
        header, records = load_agent_transcript_file(path)
        metadata = deepcopy(dict(header.metadata))
        metadata[CODING_COMPOSITION_HEADER_KEY] = {
            "version": 1,
            "setId": "retired-coding-set",
            "planFingerprint": "a" * 64,
        }
        capability = metadata[CODING_CAPABILITY_PROFILE_METADATA_KEY]
        assert isinstance(capability, dict)
        capability["capabilities"] = []
        write_agent_transcript_export(path, replace(header, metadata=metadata), records)

        before = path.read_bytes()
        scope = owner.scopes[1]
        rows = await owner.list_identities((scope.discovery_scope,), limit=256)
        preview = await owner.preview_history_header(rows[0].reference)
        assert preview.product_identity == "coding"
        assert preview.composition is not None
        assert preview.composition.set_id == "retired-coding-set"
        history = await owner.preview_history_snapshot(
            rows[0].reference, max_bytes=1024 * 1024,
        )
        assert history.header_preview == preview
        assert any(record.kind == "agent.message" for record in history.records)
        active = await owner.open_candidate(rows[0].reference)
        try:
            assert path.read_bytes() == before
        finally:
            await active.close()
        assert not owner._owned_factory.pending_preparations
        await owner.close()

    asyncio.run(scenario())


def test_old_catalog_still_rejects_same_root_views(tmp_path):
    owner = catalog(tmp_path)
    with pytest.raises(ValueError, match="distinct Session roots"):
        CodingHostedSessionCatalogV1(owner.scopes)


def test_committed_create_lost_receipt_recovers_same_canonical_file(tmp_path, monkeypatch):
    async def scenario():
        owner = catalog(tmp_path)
        scope = owner.scopes[0]
        write = file_module._write_unlocked

        def committed_then_failed(*args, **kwargs):
            write(*args, **kwargs)
            raise OSError("managed create receipt lost")

        with monkeypatch.context() as patch:
            patch.setattr(file_module, "_write_unlocked", committed_then_failed)
            with pytest.raises(StoreCommitOutcomeUnknown):
                await owner.create_candidate(_intent(scope))
        await owner.close()
        fresh = catalog(tmp_path)
        found = await fresh.find_created_candidate(_intent(scope).request)
        assert found is not None
        envelope = found.projection.envelope
        await found.close()
        repeated = await fresh.create_candidate(_intent(scope))
        assert repeated.projection.envelope == envelope
        await repeated.close()
        assert len(tuple(scope.session_dir.glob("*.jsonl"))) == 1
        await fresh.close()

    asyncio.run(scenario())


def test_post_restore_rejection_retains_original_session_on_cleanup_failure(tmp_path, monkeypatch):
    async def scenario():
        owner = catalog(tmp_path)
        await ordinary(owner)
        scope = owner.scopes[0]
        rows = await owner.list_identities((scope.discovery_scope,), limit=256)
        restore = owner._owned_factory.restore_context

        def unsupported(_header):
            raise ValueError("runtime changed after restore")

        async def failed_cleanup():
            raise OSError("retained original Session cleanup")

        retained = []
        with monkeypatch.context() as patch:
            async def restore_then_reject(*args):
                session = await restore(*args)
                retained.append(session)
                patch.setattr(owner, "_validate_managed_header", unsupported)
                patch.setattr(session, "dispose", failed_cleanup)
                return session

            patch.setattr(owner._owned_factory, "restore_context", restore_then_reject)
            with pytest.raises(CodingHostedCatalogError):
                await owner.open_candidate(rows[0].reference)
            assert owner.pending_sessions == tuple(retained)
            # Use the already-captured canonical record to test actual leases;
            # the injected new validator intentionally rejects fresh discovery.
            contender = catalog(tmp_path)
            with pytest.raises(TranscriptWriterError, match="busy"):
                await contender._owned_factory.restore_context(retained[0].context)
            await contender.close()
            with pytest.raises(OSError, match="retained original"):
                await owner.close()
            assert owner.pending_sessions == tuple(retained)
        await owner.close()
        fresh = catalog(tmp_path)
        current = await fresh.list_identities((scope.discovery_scope,), limit=256)
        opened = await fresh.open_candidate(current[0].reference)
        await opened.close()
        await fresh.close()

    asyncio.run(scenario())

def test_two_workspaces_route_real_transcripts_without_runtime_or_cwd_switch(tmp_path):
    a, b = tmp_path / 'a', tmp_path / 'b'
    a.mkdir()
    b.mkdir()
    registry = WorkspaceRegistry(tmp_path / 'registry')
    original_cwd = Path.cwd()

    async def scenario():
        catalog = CodingWorkspaceCatalog(registry, tmp_path / 'sessions', tmp_path / 'stores')
        try:
            await catalog.load()
            assert catalog.scopes == ()
            await catalog.register(str(a))
            await catalog.register(str(b))
            sa, sb = await catalog.select(str(a)), await catalog.select(str(b))
            assert sa.source_id != sb.source_id
            assert sa.fingerprint != sb.fingerprint
            assert not (tmp_path / 'sessions').exists()
            for scope in (sa, sb):
                intent = _intent(scope)
                candidate = await catalog.create_candidate(intent)
                if scope == sa:
                    await candidate._binding.manager_for_construction().append_message(
                        ToolResultMessage("toolResult", "call", "write", [], False, 1.0,
                                          {"path": str(a / "index.html"), "operation": "create"}),
                    )
                await candidate.close()
            headers = [load_agent_transcript_file(p, read_only=True)[0]
                       for p in (tmp_path / 'sessions').rglob('*.jsonl')]
            assert {h.metadata['cwd'] for h in headers} == {str(a), str(b)}
            rows = await catalog.list_identities((sa.discovery_scope,), limit=256)
            assert len(rows) == 2
            a_rows = await catalog.workspace_identities(sa.fingerprint, sa.discovery_scope, limit=1)
            assert len(a_rows) == 1 and a_rows[0].reference.source_id == sa.source_id
            session = a_rows[0].envelope.session_id
            inspected = await catalog.workspace(WorkspaceRequestV1("inspect", str(a), session))
            assert inspected.workspaces[0].inspection["sessionChanges"] == [
                {"path": "index.html", "created": True, "added": None, "removed": None},
            ]
            unrelated = await catalog.workspace(WorkspaceRequestV1("inspect", str(b), session))
            assert "sessionChanges" not in unrelated.workspaces[0].inspection
            assert len({r.reference.source_id for r in rows}) == 2
            for row in rows:
                candidate = await catalog.open_candidate(row.reference)
                await candidate.close()
            assert Path.cwd() == original_cwd
        finally:
            await catalog.close()
    asyncio.run(scenario())


def test_workspace_catalog_uses_registry_port_and_releases_it_after_session_catalogs(
    tmp_path, monkeypatch,
):
    project = tmp_path / "project"
    temporary = tmp_path / "scratch"
    project.mkdir()
    temporary.mkdir()
    registry = Mock(spec=HostWorkspaceRegistryPort)
    registry.workspaces.return_value = ()
    registry.list.return_value = (project,)
    registry.register.return_value = project
    registry.select.return_value = project
    registry.default_workspace.return_value = Workspace("default", "Chats", default=True)
    registry.session_context.return_value = temporary
    new_project = tmp_path / "new"
    new_project.mkdir()
    registry.create.return_value = new_project
    registry.is_temporary.side_effect = lambda path: path == temporary
    closed = []
    registry.close.side_effect = lambda: closed.append("registry")

    async def scenario():
        catalog = CodingWorkspaceCatalog(registry, tmp_path / "sessions", tmp_path / "stores")
        try:
            await catalog.load()
            assert await catalog.register(str(project)) == project
            scope = await catalog.select(str(project))
            assert scope.cwd == project
            allocated = await catalog.workspace(WorkspaceRequestV1("allocate-temporary"))
            assert [item.path for item in allocated.workspaces] == [str(temporary)]
            projects = await catalog.workspace(WorkspaceRequestV1("projects"))
            assert [item.path for item in projects.workspaces] == [str(project)]
            created = await catalog.workspace(WorkspaceRequestV1("create", str(new_project)))
            assert [item.path for item in created.workspaces] == [str(new_project)]
            projects = await catalog.workspace(WorkspaceRequestV1("projects"))
            assert {item.path for item in projects.workspaces} == {str(new_project), str(project)}
            assert catalog.pending_sessions == ()

            close_project = catalog._catalogs[project].close

            async def close_session_catalog():
                await close_project()
                closed.append("session catalog")

            monkeypatch.setattr(catalog._catalogs[project], "close", close_session_catalog)
            candidate = await catalog.create_candidate(_intent(scope))
            await candidate.close()
        finally:
            await catalog.close()
        assert closed == ["session catalog", "registry"]

    asyncio.run(scenario())
    registry.open.assert_called_once_with()
    registry.list.assert_called_once_with()
    registry.register.assert_called_once_with(str(project))
    registry.select.assert_called_once_with(str(project))
    registry.default_workspace.assert_called_once_with()
    registry.create.assert_called_once_with(str(new_project))


@pytest.mark.parametrize("failure,code", [
    (ValueError("invalid_workspace"), AppErrorCodeV1.INVALID_REQUEST),
    (FileNotFoundError(errno.ENOENT, "parent"), AppErrorCodeV1.NOT_FOUND),
    (FileExistsError(errno.EEXIST, "leaf"), AppErrorCodeV1.ALREADY_EXISTS),
    (PermissionError(errno.EACCES, "parent"), AppErrorCodeV1.PERMISSION_DENIED),
    (OSError(errno.ENOSPC, "disk"), AppErrorCodeV1.OPERATION_UNAVAILABLE),
    (WorkspaceRegistrationError(), AppErrorCodeV1.WORKSPACE_REGISTRATION_FAILED),
])
def test_workspace_catalog_exposes_safe_create_errors(tmp_path, failure, code):
    registry = Mock(spec=HostWorkspaceRegistryPort)
    registry.workspaces.return_value = ()
    registry.list.return_value = ()
    registry.create.side_effect = failure

    async def scenario():
        catalog = CodingWorkspaceCatalog(registry, tmp_path / "sessions", tmp_path / "stores")
        try:
            await catalog.load()
            with pytest.raises(AppServiceError) as error:
                await catalog.workspace(WorkspaceRequestV1("create", str(tmp_path / "new")))
            assert error.value.code is code
            assert catalog.scopes == ()
        finally:
            await catalog.close()

    asyncio.run(scenario())


def test_workspace_catalog_reopens_previous_project_store(tmp_path):
    workspace = tmp_path / "project"
    workspace.mkdir()
    session_root = tmp_path / "sessions"
    state_root = tmp_path / "stores"
    previous_root = session_root / hashlib.sha256(str(workspace).encode()).hexdigest()

    async def scenario():
        previous = CodingManagedSessionCatalogV1(
            session_root=previous_root, workspace=workspace, store_state_root=state_root,
        )
        scope = previous.scopes[0]
        candidate = await previous.create_candidate(_intent(scope))
        await candidate.close()
        old_rows = await previous.list_identities((scope.discovery_scope,), limit=2)
        await previous.close()

        registry = WorkspaceRegistry(tmp_path / "registry")
        catalog = CodingWorkspaceCatalog(registry, session_root, state_root)
        await catalog.load()
        try:
            await catalog.register(str(workspace))
            selected = await catalog.select(str(workspace))
            assert selected.fingerprint == scope.fingerprint
            rows = await catalog.workspace_identities(selected.fingerprint, selected.discovery_scope, limit=2)
            assert [row.reference for row in rows] == [row.reference for row in old_rows]
            candidate = await catalog.open_candidate(rows[0].reference)
            await candidate.close()
        finally:
            await catalog.close()

    asyncio.run(scenario())


@pytest.mark.parametrize("replacement", ["missing", "file", "symlink"])
def test_workspace_catalog_starts_with_an_unavailable_registered_project(tmp_path, replacement):
    async def scenario():
        project = tmp_path / "project"
        healthy = tmp_path / "healthy"
        project.mkdir()
        healthy.mkdir()

        def owner():
            return CodingWorkspaceCatalog(
                WorkspaceRegistry(tmp_path / "registry"), tmp_path / "sessions", tmp_path / "stores",
            )

        original = owner()
        await original.load()
        try:
            await original.register(str(project))
            await original.register(str(healthy))
            scope = await original.select(str(project))
            candidate = await original.create_candidate(_intent(scope))
            await candidate.close()
            rows = await original.workspace_identities(scope.fingerprint, scope.discovery_scope, limit=2)
        finally:
            await original.close()
        before = (tmp_path / "registry/workspaces.json").read_bytes()
        project.rmdir()
        if replacement == "file":
            project.write_text("unavailable directory")
        elif replacement == "symlink":
            project.symlink_to(healthy, target_is_directory=True)

        reopened = owner()
        try:
            await reopened.load()
            assert {item.cwd for item in reopened.scopes if item.workspace_id is None} == {healthy, project}
            missing = next(item for item in reopened.scopes if item.cwd == project)
            assert missing.fingerprint == scope.fingerprint
            found = await reopened.workspace_identities(missing.fingerprint, missing.discovery_scope, limit=2)
            assert [item.reference for item in found] == [item.reference for item in rows]
            selected = await reopened.select(str(healthy))
            candidate = await reopened.create_candidate(_intent(selected))
            await candidate.close()
            assert await asyncio.to_thread(reopened.registry.list) == (healthy, project)
            assert (tmp_path / "registry/workspaces.json").read_bytes() == before
        finally:
            await reopened.close()
        if replacement != "missing":
            project.unlink()
        project.mkdir()

        restored = owner()
        try:
            await restored.load()
            selected = await restored.select(str(project))
            found = await restored.workspace_identities(selected.fingerprint, selected.discovery_scope, limit=2)
            assert [item.reference for item in found] == [item.reference for item in rows]
        finally:
            await restored.close()

    asyncio.run(scenario())


def test_registered_session_follows_workspace_identity_across_host_context_move(tmp_path):
    async def scenario():
        root = tmp_path / "sessions"
        root.mkdir(mode=0o700)
        old = tmp_path / "old-context"
        old.mkdir()
        new = tmp_path / "new-context"
        new.mkdir()
        options = {"session_root": root, "workspace_id": "a" * 32}
        owner = CodingManagedSessionCatalogV1(workspace=old, **options)
        candidate = await owner.create_candidate(_intent(owner.scopes[0]))
        identity = candidate.projection.envelope
        await candidate.close()
        await owner.close()
        old.rmdir()

        reopened = CodingManagedSessionCatalogV1(workspace=new, **options)
        try:
            rows = await reopened.list_identities((reopened.scopes[0].discovery_scope,), limit=16)
            assert [row.envelope for row in rows] == [identity]
            candidate = await reopened.open_history_candidate(rows[0].reference, max_bytes=1024 * 1024)
            await candidate.close()
        finally:
            await reopened.close()

    asyncio.run(scenario())
