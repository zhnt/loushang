"""Coding Session construction and open policy for Host-owned workspaces."""

from __future__ import annotations

from functools import cache

from loushang.apphost.integrations._canonical_transcript_catalog import (
    _WorkspaceTranscriptCatalogMethods,
)
from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.control.settings_store import open_coding_workspace_settings
from loushang.coding.hosted.catalog import (
    CodingHostedCatalogError,
    CodingHostedScopeV1,
    CodingHostedSessionCatalogV1,
)
from loushang.coding.hosted.managed.catalog import CodingManagedSessionCatalogV1
from loushang.coding.hosted_workspace import CodingHostedWorkspace
from loushang.coding.resources.runtime import CodingResourceLoader


@cache
def _default_chat_context_id() -> str:
    """Use a private runtime context for this exact built-in package set."""
    from loushang.coding.package.builtin_wheel import _INSTALLED_WHEELS

    return _INSTALLED_WHEELS.generation_id(b"coding.default-chat-runtime/v1")


class CodingWorkspaceCatalog(
    _WorkspaceTranscriptCatalogMethods[
        CodingHostedSessionCatalogV1, CodingHostedScopeV1, CodingHostedWorkspace,
    ]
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
    _open_workspace_settings = staticmethod(open_coding_workspace_settings)
    _open_workspace_resource_loader = staticmethod(CodingResourceLoader)
    _make_runtime_workspace = staticmethod(CodingHostedWorkspace)
    _runtime_workspace_error = CodingHostedCatalogError
    _default_runtime_context_id = staticmethod(lambda: _default_chat_context_id())
