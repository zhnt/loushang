"""Coding Session construction and open policy for Host-owned workspaces."""

from __future__ import annotations

import hashlib
from pathlib import Path

from loushang.ai.model import Model, ModelSelection
from loushang.apphost.integrations._canonical_transcript_catalog import (
    _WorkspaceTranscriptCatalogMethods,
)
from loushang.apphost.workspace_registry import (
    HostWorkspaceRegistryPort,
    Workspace,
)
from loushang.appserver.protocol import (
    SessionScopeV1,
)
from loushang.appservice.managed_mux import TEMPORARY_MUX, project_mux_name
from loushang.coding.hosted.catalog import (
    _MAX_TRANSCRIPT_BYTES,
    CodingHostedCatalogError,
    CodingHostedScopeV1,
    CodingHostedSessionCatalogV1,
)
from loushang.coding.hosted.managed.catalog import CodingManagedSessionCatalogV1
from loushang.coding.hosted.models import preview_workspace_models
from loushang.coding.hosted_workspace import CodingHostedWorkspace


class CodingWorkspaceCatalog(
    _WorkspaceTranscriptCatalogMethods[CodingHostedSessionCatalogV1]
):
    """One AppHost identity catalog, with independently owned transcript stores.

    Registration prepares catalog metadata only. Product/Harness construction
    remains the original resolver's per-Session responsibility. No cwd switch,
    AppService, Registry or additional AppHost is constructed here.
    """

    _preview_workspace_models = staticmethod(preview_workspace_models)

    def __init__(
        self, registry: HostWorkspaceRegistryPort, session_root: Path, store_state_root: Path,
        *, model: Model | ModelSelection | None = None,
    ):
        self.registry = registry
        self._model = model
        self._root = session_root
        self._state = store_state_root
        self._catalogs: dict[Path, CodingHostedSessionCatalogV1] = {}
        self._logical_catalogs: dict[str, Path] = {}
        self._loaded = False
        self._closed = False

    def _create_catalog(
        self, path: Path, workspace_id: str | None = None
    ) -> CodingHostedSessionCatalogV1:
        leaf = workspace_id or hashlib.sha256(str(path).encode()).hexdigest()
        historical = workspace_id is None
        roots = self._workspace_transcript_roots(leaf, historical=historical)
        if self._native_workspace_transcripts:
            return CodingHostedSessionCatalogV1(
                tuple(
                    CodingHostedScopeV1(
                        scope, root, path, workspace_id=workspace_id, historical_origin=historical,
                    )
                    for scope, root in zip(
                        (SessionScopeV1.CWD, SessionScopeV1.USER_HOME), roots, strict=True,
                    )
                )
            )
        (root,) = roots
        return CodingManagedSessionCatalogV1(
            session_root=root, workspace=path, store_state_root=self._state,
            workspace_id=workspace_id, historical_origin=historical,
        )

    def _workspace_mux_name(self, workspace: Workspace) -> str:
        if workspace.default:
            return TEMPORARY_MUX
        if workspace.legacy_origins:
            return project_mux_name(str(workspace.legacy_origins[0]))
        return f"ws-{workspace.id}"

    def runtime_workspace(self, scope: CodingHostedScopeV1) -> CodingHostedWorkspace:
        """Materialize a default and freeze the approved target identities."""
        return self._capture_runtime_workspace(
            scope, construct=CodingHostedWorkspace, unavailable=CodingHostedCatalogError,
        )

    def admits(self, scope) -> bool:
        return not self._closed and any(
            scope.product_id == "coding"
            and item.scope is scope.scope
            and item.fingerprint == scope.scope_fingerprint
            for item in self.scopes
        )

    async def _open_workspace_candidate(
        self, catalog: CodingHostedSessionCatalogV1, reference
    ):
        if self._native_workspace_transcripts:
            return await catalog.open_candidate(reference)
        return await catalog.open_history_candidate(
            reference, max_bytes=_MAX_TRANSCRIPT_BYTES
        )
