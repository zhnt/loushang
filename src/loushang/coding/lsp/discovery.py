"""Coding defaults and admission policy for shared language-server discovery."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path

from loushang.foundation.platform_paths import (
    resolve_platform_home,
)
from loushang.harness.workspace.process.language_server_discovery import (
    ConfigPath as ConfigPath,
)
from loushang.harness.workspace.process.language_server_discovery import (
    ExecutableResolver as ExecutableResolver,
)
from loushang.harness.workspace.process.language_server_discovery import (
    LanguageServerDiscoveryProfile,
    standard_language_server_definitions,
)
from loushang.harness.workspace.process.language_server_discovery import (
    LspAdmissionRecord as LspAdmissionRecord,
)
from loushang.harness.workspace.process.language_server_discovery import (
    LspAdmissionState as LspAdmissionState,
)
from loushang.harness.workspace.process.language_server_discovery import (
    LspCatalogSnapshot as LspCatalogSnapshot,
)
from loushang.harness.workspace.process.language_server_discovery import (
    default_language_server_environment as default_lsp_environment,
)
from loushang.harness.workspace.process.lsp_contracts import LspServerDefinition


def default_global_lsp_config_path() -> Path:
    return resolve_platform_home() / "coding" / "lsp.json"


def default_project_lsp_config_path(workspace_root: str | Path) -> Path:
    return Path(workspace_root).expanduser().resolve() / ".loushang" / "lsp.json"


def product_default_lsp_definitions() -> tuple[LspServerDefinition, ...]:
    """Select the standard Workspace server definitions for Coding."""
    return standard_language_server_definitions()


_DISCOVERY_PROFILE = LanguageServerDiscoveryProfile(
    product_defaults=product_default_lsp_definitions,
    default_global_config=default_global_lsp_config_path,
    default_project_config=default_project_lsp_config_path,
    command_rejection=(
        "project config cannot introduce or alter a process command; "
        "add the complete command to user-level Coding lsp.json first"
    ),
    environment_rejection=(
        "project config cannot set process environment overrides; "
        "configure them in user-level Coding lsp.json"
    ),
    disabled_detail="disabled by higher-precedence Coding configuration",
)

def coding_lsp_config_paths(
    settings_manager: object | None,
    *,
    workspace_root: str | Path,
) -> tuple[ConfigPath, ConfigPath]:
    """Resolve the active Coding configuration paths."""
    return _DISCOVERY_PROFILE.config_paths(settings_manager, workspace_root=workspace_root)


def discover_lsp_catalog(
    *,
    workspace_root: str | Path,
    baseline_environment: Mapping[str, str],
    explicit_definitions: Iterable[LspServerDefinition] = (),
    global_config_path: ConfigPath = None,
    project_config_path: ConfigPath = None,
    executable_resolver: ExecutableResolver | None = None,
    include_product_defaults: bool = True,
) -> LspCatalogSnapshot:
    """Build the Coding catalog without launching a server."""
    return _DISCOVERY_PROFILE.discover(**locals())


bind_coding_lsp_discovery = _DISCOVERY_PROFILE.bind


__all__ = [
    "LspAdmissionRecord",
    "LspAdmissionState",
    "LspCatalogSnapshot",
    "coding_lsp_config_paths",
    "default_global_lsp_config_path",
    "default_lsp_environment",
    "default_project_lsp_config_path",
    "discover_lsp_catalog",
    "product_default_lsp_definitions",
]
