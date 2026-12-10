"""Coding defaults and admission policy for shared language-server discovery."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path

from loushang.harness.environment import resolve_platform_home
from loushang.harness.workspace.process._lsp_model import LspServerDefinition
from loushang.harness.workspace.process.language_server_discovery import (
    ConfigPath as ConfigPath,
)
from loushang.harness.workspace.process.language_server_discovery import (
    ExecutableResolver as ExecutableResolver,
)
from loushang.harness.workspace.process.language_server_discovery import (
    LanguageServerDiscoveryProfile,
    default_language_server_environment,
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


def default_global_lsp_config_path() -> Path:
    return resolve_platform_home() / "coding" / "lsp.json"


def default_project_lsp_config_path(workspace_root: str | Path) -> Path:
    return Path(workspace_root).expanduser().resolve() / ".loushang" / "lsp.json"


def default_lsp_environment(
    environ: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Project the shared language-server environment for Coding."""

    return default_language_server_environment(environ)


def product_default_lsp_definitions() -> tuple[LspServerDefinition, ...]:
    """Return inert Product defaults; discovery admits only installed binaries."""

    return (
        LspServerDefinition(
            id="pyright",
            command=("pyright-langserver", "--stdio"),
            language_extensions={"python": (".py", ".pyi")},
            root_markers=("pyrightconfig.json", "pyproject.toml", ".git"),
            source="product-default",
        ),
        LspServerDefinition(
            id="typescript-language-server",
            command=("typescript-language-server", "--stdio"),
            language_extensions={
                "javascript": (".js", ".mjs", ".cjs"),
                "javascriptreact": (".jsx",),
                "typescript": (".ts", ".mts", ".cts"),
                "typescriptreact": (".tsx",),
            },
            root_markers=("tsconfig.json", "jsconfig.json", "package.json", ".git"),
            source="product-default",
        ),
        LspServerDefinition(
            id="rust-analyzer",
            command=("rust-analyzer",),
            language_extensions={"rust": (".rs",)},
            root_markers=("rust-project.json", "Cargo.toml", ".git"),
            source="product-default",
        ),
        LspServerDefinition(
            id="gopls",
            command=("gopls", "serve"),
            language_extensions={"go": (".go",)},
            root_markers=("go.work", "go.mod", ".git"),
            source="product-default",
        ),
        LspServerDefinition(
            id="clangd",
            command=("clangd",),
            language_extensions={
                "c": (".c", ".h"),
                "cpp": (".cc", ".cpp", ".cxx", ".hh", ".hpp", ".hxx"),
            },
            root_markers=(
                ".clangd",
                "compile_commands.json",
                "compile_flags.txt",
                ".git",
            ),
            source="product-default",
        ),
    )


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
