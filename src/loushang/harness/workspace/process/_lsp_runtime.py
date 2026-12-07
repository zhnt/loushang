"""Production composition boundary for one session-owned Coding LSP runtime."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.workspace.process import AuthorizedProcessLauncher
from loushang.harness.workspace.process._lsp_binding import (
    CodingLspBinding,
    _CodingLspQueries,
)
from loushang.harness.workspace.process._lsp_diagnostics import DiagnosticInboxSnapshot
from loushang.harness.workspace.process._lsp_model import (
    CodeDiagnostic,
    LspServerDefinition,
)
from loushang.harness.workspace.process._lsp_ports import (
    PathExists,
    WorkspaceTextReader,
)
from loushang.harness.workspace.process._lsp_status import LspSessionStatus
from loushang.harness.workspace.process.execution_scope import ProcessExecutionScope
from loushang.harness.workspace.process.execution_scope import (
    ProcessLauncherBinder as _ProcessLauncherBinder,
)
from loushang.harness.workspace.process.language_server_supervision import (
    DormantLanguageServerAccess,
    LanguageServerRuntimeControl,
)


class ProcessLauncherBinder(_ProcessLauncherBinder, Protocol):
    """Narrow Sandbox-runtime shape needed by Coding's composition root."""


class CodingLspSessionAccess(Protocol):
    """Non-owning status and control view retained by a Product Session."""

    def status(self) -> LspSessionStatus: ...

    async def stop(
        self,
        *,
        definition_id: str,
        workspace_root: str | Path,
    ) -> bool: ...


@dataclass(slots=True)
class CodingLspRuntime(_CodingLspQueries, LanguageServerRuntimeControl):
    """Own the Product binding while exposing only its semantic query surface."""

    _binding: CodingLspBinding

    def _query_target(self) -> CodingLspBinding:
        return self._binding

    def status(self) -> LspSessionStatus:
        return self._binding.status()

    def current_diagnostics(self) -> tuple[CodeDiagnostic, ...]:
        return self._binding.current_diagnostics()

    def diagnostics_snapshot(self) -> DiagnosticInboxSnapshot:
        return self._binding.diagnostics_snapshot()


def bind_coding_lsp_runtime(
    *,
    workspace_root: str | Path,
    definitions: Iterable[LspServerDefinition],
    process_launcher_binder: ProcessLauncherBinder,
    execution_scope: ProcessExecutionScope,
    read_text: WorkspaceTextReader,
    baseline_environment: Mapping[str, str],
) -> CodingLspRuntime:
    """Bind Coding semantics to the sole Product-visible Harness launch port."""

    launcher = process_launcher_binder.bind_process_launcher(execution_scope)
    return _bind_coding_lsp_runtime_from_launcher(
        workspace_root=workspace_root,
        definitions=definitions,
        process_launcher=launcher,
        read_text=read_text,
        baseline_environment=baseline_environment,
    )


def _bind_coding_lsp_runtime_from_launcher(
    *,
    workspace_root: str | Path,
    definitions: Iterable[LspServerDefinition],
    process_launcher: AuthorizedProcessLauncher,
    read_text: WorkspaceTextReader,
    baseline_environment: Mapping[str, str],
    path_exists: PathExists | None = None,
) -> CodingLspRuntime:
    """Bind LSP semantics to an already-authorized process launch facet."""

    return CodingLspRuntime(
        CodingLspBinding(
            workspace_root=workspace_root,
            definitions=definitions,
            launcher=process_launcher,
            read_text=read_text,
            baseline_environment=baseline_environment,
            path_exists=path_exists,
        )
    )


__all__ = [
    "CodingLspRuntime",
    "CodingLspSessionAccess",
    "ProcessLauncherBinder",
    "bind_coding_lsp_runtime",
]


_DORMANT_LSP_ACCESS = DormantLanguageServerAccess(LspSessionStatus)


_restore_module_identities(globals(), __name__, "loushang.coding.lsp.runtime")
