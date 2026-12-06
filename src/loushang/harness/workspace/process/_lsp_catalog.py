"""Coding's admitted language-server catalog."""

from __future__ import annotations

from collections.abc import Iterable

from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.process._lsp_model import LspServerDefinition
from loushang.harness.workspace.process.language_server_config import (
    LanguageServerCatalog,
)


class LspCatalog(LanguageServerCatalog[LspServerDefinition]):
    def __init__(self, definitions: Iterable[LspServerDefinition]) -> None:
        super().__init__(definitions)

    def definition(self, definition_id: str) -> LspServerDefinition:
        return super().definition(definition_id)

    def definitions(self) -> tuple[LspServerDefinition, ...]:
        return super().definitions()


__all__ = ["LspCatalog"]


_restore_module_identities(globals(), __name__, "loushang.coding.lsp.catalog")
