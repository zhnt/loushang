"""Coding Session construction and open policy for Host-owned workspaces."""

from __future__ import annotations

from functools import cache
from hashlib import sha256
from pathlib import Path

from loushang.ai.model import Model, ModelSelection
from loushang.apphost.integrations._canonical_transcript_catalog import (
    _WorkspaceTranscriptCatalogMethods,
)
from loushang.apphost.workspace_registry import HostWorkspaceRegistryPort
from loushang.coding.composition.plan import CODING_PRODUCT_ID
from loushang.coding.hosted.catalog import (
    CodingHostedCatalogError,
    CodingHostedScopeV1,
    CodingHostedSessionCatalogV1,
)
from loushang.coding.hosted.managed.catalog import CodingManagedSessionCatalogV1
from loushang.coding.hosted.models import preview_workspace_models
from loushang.coding.hosted_workspace import CodingHostedWorkspace


@cache
def _default_chat_context_id() -> str:
    """Use a private runtime context for this exact built-in package set."""
    from loushang.coding.package.builtin_wheel import _INSTALLED_WHEELS

    generation = sha256(b"coding.default-chat-runtime/v1")
    generation.update(sha256(_INSTALLED_WHEELS.build_base()).digest())
    for plugin_id in sorted(_INSTALLED_WHEELS.capabilities):
        generation.update(sha256(_INSTALLED_WHEELS.build_capability(plugin_id)).digest())
    return generation.hexdigest()[:32]


class CodingWorkspaceCatalog(
    _WorkspaceTranscriptCatalogMethods[CodingHostedSessionCatalogV1, CodingHostedScopeV1]
):
    """One AppHost identity catalog, with independently owned transcript stores.

    Registration prepares catalog metadata only. Product/Harness construction
    remains the original resolver's per-Session responsibility. No cwd switch,
    AppService, Registry or additional AppHost is constructed here.
    """

    _workspace_product_id = CODING_PRODUCT_ID
    _workspace_scope_factory = CodingHostedScopeV1
    _native_catalog_factory = CodingHostedSessionCatalogV1
    _managed_catalog_factory = CodingManagedSessionCatalogV1
    _preview_workspace_models = staticmethod(preview_workspace_models)

    def __init__(
        self, registry: HostWorkspaceRegistryPort, session_root: Path, store_state_root: Path,
        *, model: Model | ModelSelection | None = None,
    ):
        super().__init__(registry, session_root, store_state_root, model=model)

    def runtime_workspace(self, scope: CodingHostedScopeV1) -> CodingHostedWorkspace:
        """Materialize a default and freeze the approved target identities."""
        return self._capture_runtime_workspace(
            scope,
            construct=CodingHostedWorkspace,
            default_context_id=_default_chat_context_id,
            unavailable=CodingHostedCatalogError,
        )
