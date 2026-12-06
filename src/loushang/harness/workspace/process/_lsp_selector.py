"""Bind Coding's public records and errors to workspace language-server selection."""

from __future__ import annotations

import inspect as inspect
from pathlib import Path

from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.process._lsp_catalog import LspCatalog
from loushang.harness.workspace.process._lsp_model import (
    LspInvalidInputError,
    LspServerDefinition,
    LspServerSelection,
    LspUnavailableError,
)
from loushang.harness.workspace.process._lsp_ports import PathExists
from loushang.harness.workspace.process.language_server_selection import (
    LanguageServerSelector,
)


class LspSelector(LanguageServerSelector[LspServerDefinition, LspServerSelection]):
    def __init__(
        self,
        *,
        workspace_root: Path,
        catalog: LspCatalog,
        path_exists: PathExists | None = None,
    ) -> None:
        super().__init__(
            workspace_root=workspace_root,
            catalog=catalog,
            path_exists=path_exists,
            make_selection=LspServerSelection,
            invalid_input=LspInvalidInputError,
            unavailable=LspUnavailableError,
            path_boundary_message="LSP path must stay within the Coding workspace",
        )

    def select(
        self, path: str | Path, *, language_id: str | None = None,
    ) -> LspServerSelection:
        return super().select(path, language_id=language_id)

    async def select_async(
        self, path: str | Path, *, language_id: str | None = None,
    ) -> LspServerSelection:
        """Select through a workspace facet that may implement async reads."""
        return await super().select_async(path, language_id=language_id)


__all__ = ["LspSelector"]


_restore_module_identities(globals(), __name__, "loushang.coding.lsp.selector")
