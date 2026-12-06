"""Bind Coding's definition type to the language-server declaration codec."""

from __future__ import annotations

from loushang.harness.workspace.process import language_server_config
from loushang.harness.workspace.process._lsp_model import LspServerDefinition
from loushang.harness.workspace.process.language_server_config import (
    LSP_SERVER_DEFINITION_FIELDS as LSP_SERVER_DEFINITION_FIELDS,
)


def decode_lsp_server_definition(
    value: object,
    *,
    source: str | None = None,
    require_exact_fields: bool = False,
) -> LspServerDefinition:
    """Decode user-config or canonical Provider JSON through one rule set."""

    return language_server_config.decode_lsp_server_definition(
        value, definition_type=LspServerDefinition,
        source=source, require_exact_fields=require_exact_fields,
    )


def encode_lsp_server_definition(
    value: LspServerDefinition,
) -> dict[str, object]:
    """Encode the exact canonical Provider/replay representation."""

    return language_server_config.encode_lsp_server_definition(
        value, definition_type=LspServerDefinition,
    )


__all__ = [
    "LSP_SERVER_DEFINITION_FIELDS",
    "decode_lsp_server_definition",
    "encode_lsp_server_definition",
]
