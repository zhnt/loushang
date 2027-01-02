"""Public LSP contracts and runtime bindings for Product integrations.

Re-exports the stable model, port, query, and runtime types implemented by the
internal ``_lsp_*`` modules so Product composition code does not import private
module paths. Process launch types continue to come from
``loushang.harness.workspace.process``.
"""

from __future__ import annotations

from loushang.harness.workspace.process._lsp_binding import CodingLspBinding
from loushang.harness.workspace.process._lsp_catalog import LspCatalog
from loushang.harness.workspace.process._lsp_client import LspClient
from loushang.harness.workspace.process._lsp_documents import (
    DocumentSnapshot,
    LspDocumentManager,
)
from loushang.harness.workspace.process._lsp_model import (
    CodeDiagnostic,
    CodeHover,
    CodeLocation,
    CodePosition,
    CodeQueryResult,
    CodeRange,
    CodeSymbol,
    DocumentOutlineResult,
    LspError,
    LspInvalidInputError,
    LspProtocolError,
    LspServerDefinition,
    LspServerKey,
    LspServerSelection,
    LspUnavailableError,
)
from loushang.harness.workspace.process._lsp_ports import (
    InspectSymbolRuntime,
    WorkspaceTextReader,
)
from loushang.harness.workspace.process._lsp_queries import (
    DOCUMENT_OUTLINE_TOOL_NAME,
    INSPECT_SYMBOL_TOOL_NAME,
    MAX_DOCUMENT_OUTLINE_DEPTH,
    MAX_DOCUMENT_OUTLINE_RESULTS,
    MAX_HOVER_CONTENT_CHARACTERS,
    MAX_INSPECT_SYMBOL_RESULTS,
    CodingLspTools,
)
from loushang.harness.workspace.process._lsp_runtime import (
    CodingLspRuntime,
    CodingLspSessionAccess,
    ProcessLauncherBinder,
    bind_coding_lsp_runtime,
)
from loushang.harness.workspace.process._lsp_selector import LspSelector
from loushang.harness.workspace.process._lsp_status import (
    LspServerRuntimeState,
    LspServerRuntimeStatus,
    LspSessionStatus,
    disabled_lsp_session_status,
)
from loushang.harness.workspace.process._lsp_supervisor import (
    LspRuntimeHandle,
    LspServerSupervisor,
)

__all__ = [
    "DOCUMENT_OUTLINE_TOOL_NAME",
    "INSPECT_SYMBOL_TOOL_NAME",
    "MAX_DOCUMENT_OUTLINE_DEPTH",
    "MAX_DOCUMENT_OUTLINE_RESULTS",
    "MAX_HOVER_CONTENT_CHARACTERS",
    "MAX_INSPECT_SYMBOL_RESULTS",
    "CodeDiagnostic",
    "CodeHover",
    "CodeLocation",
    "CodePosition",
    "CodeQueryResult",
    "CodeRange",
    "CodeSymbol",
    "CodingLspBinding",
    "CodingLspRuntime",
    "CodingLspSessionAccess",
    "CodingLspTools",
    "DocumentOutlineResult",
    "DocumentSnapshot",
    "InspectSymbolRuntime",
    "LspCatalog",
    "LspClient",
    "LspDocumentManager",
    "LspError",
    "LspInvalidInputError",
    "LspProtocolError",
    "LspRuntimeHandle",
    "LspSelector",
    "LspServerDefinition",
    "LspServerKey",
    "LspServerSelection",
    "LspServerRuntimeState",
    "LspServerRuntimeStatus",
    "LspServerSupervisor",
    "LspSessionStatus",
    "LspUnavailableError",
    "ProcessLauncherBinder",
    "WorkspaceTextReader",
    "bind_coding_lsp_runtime",
    "disabled_lsp_session_status",
]
