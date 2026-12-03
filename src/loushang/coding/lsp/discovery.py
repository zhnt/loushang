"""Coding defaults and admission policy for shared language-server discovery."""

from __future__ import annotations

import os
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from loushang.coding.lsp.model import LspServerDefinition
from loushang.harness.environment import resolve_platform_home
from loushang.harness.workspace.process.language_server_discovery import (
    ConfigPath as ConfigPath,
)
from loushang.harness.workspace.process.language_server_discovery import (
    ExecutableResolver as ExecutableResolver,
)
from loushang.harness.workspace.process.language_server_discovery import (
    LspAdmissionState as LspAdmissionState,
)
from loushang.harness.workspace.process.language_server_discovery import (
    discover_language_server_catalog,
)

_BASELINE_ENVIRONMENT_NAMES = frozenset(
    {
        "CONDA_PREFIX",
        "COMSPEC",
        "HOME",
        "LANG",
        "LC_ALL",
        "LC_CTYPE",
        "LOGNAME",
        "NODE_PATH",
        "NVM_BIN",
        "NVM_DIR",
        "PATH",
        "PATHEXT",
        "PYENV_ROOT",
        "SHELL",
        "SYSTEMROOT",
        "TEMP",
        "TMP",
        "TMPDIR",
        "USER",
        "VIRTUAL_ENV",
        "XDG_CACHE_HOME",
        "XDG_CONFIG_HOME",
        "XDG_DATA_HOME",
    }
)


@dataclass(frozen=True, slots=True)
class LspAdmissionRecord:
    definition_id: str
    source: str
    state: LspAdmissionState
    detail: str
    executable: str | None = None


@dataclass(frozen=True, slots=True)
class LspCatalogSnapshot:
    """One immutable Product catalog snapshot plus bounded admission facts."""

    generation: str
    definitions: tuple[LspServerDefinition, ...]
    records: tuple[LspAdmissionRecord, ...]

    @property
    def admitted_count(self) -> int:
        return len(self.definitions)


def default_global_lsp_config_path() -> Path:
    return resolve_platform_home() / "coding" / "lsp.json"


def default_project_lsp_config_path(workspace_root: str | Path) -> Path:
    return Path(workspace_root).expanduser().resolve() / ".loushang" / "lsp.json"


def coding_lsp_config_paths(
    settings_manager: object | None,
    *,
    workspace_root: str | Path,
) -> tuple[ConfigPath, ConfigPath]:
    """Resolve Product config beside the active generic settings layers."""

    global_base = getattr(settings_manager, "global_base_dir", None)
    project_base = getattr(settings_manager, "project_base_dir", None)
    global_path: ConfigPath = (
        Path(global_base) / "lsp.json" if global_base is not None else False
    )
    project_path: ConfigPath = (
        Path(project_base) / "lsp.json"
        if project_base is not None
        else default_project_lsp_config_path(workspace_root)
    )
    return global_path, project_path


def default_lsp_environment(
    environ: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Project a stable, secret-averse environment for language servers."""

    source = os.environ if environ is None else environ
    return {
        name: value
        for name, value in source.items()
        if name in _BASELINE_ENVIRONMENT_NAMES and isinstance(value, str)
    }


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
    """Build one catalog without launching or communicating with any server."""

    return LspCatalogSnapshot(*discover_language_server_catalog(
        workspace_root=workspace_root,
        baseline_environment=baseline_environment,
        definition_type=LspServerDefinition,
        make_record=LspAdmissionRecord,
        product_defaults=product_default_lsp_definitions,
        default_global_config=default_global_lsp_config_path,
        default_project_config=default_project_lsp_config_path,
        project_rejection=_project_rejection,
        disabled_detail="disabled by higher-precedence Coding configuration",
        explicit_definitions=explicit_definitions,
        global_config_path=global_config_path,
        project_config_path=project_config_path,
        executable_resolver=executable_resolver,
        include_product_defaults=include_product_defaults,
    ))


def _project_rejection(
    definition: LspServerDefinition, trusted: LspServerDefinition | None,
) -> str | None:
    if trusted is None or definition.command != trusted.command:
        return (
            "project config cannot introduce or alter a process command; "
            "add the complete command to user-level Coding lsp.json first"
        )
    if definition.environment:
        return (
            "project config cannot set process environment overrides; "
            "configure them in user-level Coding lsp.json"
        )
    return None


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
