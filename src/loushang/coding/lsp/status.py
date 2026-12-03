"""Bounded, source-free status values for one Coding LSP session."""

from __future__ import annotations

from typing import Literal as Literal

from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.workspace.process.language_server_supervision import (
    LanguageServerRuntimeStatus,
    LanguageServerSessionStatus,
)
from loushang.harness.workspace.process.language_server_supervision import (
    LspServerRuntimeState as LspServerRuntimeState,
)


@compatibility_record
class LspServerRuntimeStatus(LanguageServerRuntimeStatus):
    """One known Coding server runtime without process or source data."""


@compatibility_record
class LspSessionStatus(LanguageServerSessionStatus[LspServerRuntimeStatus]):
    """Read-only status for the LSP capability bound to one Coding session."""

    servers: tuple[LspServerRuntimeStatus, ...] = ()


def disabled_lsp_session_status() -> LspSessionStatus:
    return LspSessionStatus(enabled=False)


__all__ = [
    "LspServerRuntimeState",
    "LspServerRuntimeStatus",
    "LspSessionStatus",
    "disabled_lsp_session_status",
]
