"""Discover an inert language-server catalog from layered declarations."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import Generic, Literal, Protocol, TypeVar

from loushang.harness.sdk_surface import _restore_module_identities

from ._lsp_model import LspServerDefinition
from .language_server_config import (
    LSP_SERVER_DEFINITION_FIELDS,
    LanguageServerDefinition,
    decode_lsp_server_definition,
    encode_lsp_server_definition,
)

LspAdmissionState = Literal["admitted", "disabled", "rejected", "unavailable"]
ExecutableResolver = Callable[[str, Mapping[str, str]], str | None]
ConfigPath = str | Path | Literal[False] | None

@dataclass(frozen=True, slots=True)
class LspAdmissionRecord:
    definition_id: str
    source: str
    state: LspAdmissionState
    detail: str
    executable: str | None = None


@dataclass(frozen=True, slots=True)
class LspCatalogSnapshot:
    """One immutable workspace catalog with its admission facts."""

    generation: str
    definitions: tuple[LspServerDefinition, ...]
    records: tuple[LspAdmissionRecord, ...]

    @property
    def admitted_count(self) -> int:
        return len(self.definitions)


_restore_module_identities(
    {"LspAdmissionRecord": LspAdmissionRecord, "LspCatalogSnapshot": LspCatalogSnapshot},
    __name__, "loushang.coding.lsp.discovery",
)


_DefinitionT = TypeVar("_DefinitionT", bound=LanguageServerDefinition)
_ConfigurationT = TypeVar("_ConfigurationT")
_ConfigurationCo = TypeVar("_ConfigurationCo", covariant=True)
_CatalogT = TypeVar("_CatalogT")
_CatalogCo = TypeVar("_CatalogCo", covariant=True)
_DefinitionContra = TypeVar("_DefinitionContra", bound=LanguageServerDefinition, contravariant=True)


class _BuildSessionConfiguration(Protocol[_DefinitionContra, _ConfigurationCo]):
    def __call__(
        self, *, workspace_root: str | Path, definitions: Iterable[_DefinitionContra],
        baseline_environment: Mapping[str, str],
    ) -> _ConfigurationCo: ...


class _DiscoverWorkspaceCatalog(Protocol[_DefinitionContra, _CatalogCo]):
    def __call__(
        self,
        *,
        workspace_root: str | Path,
        baseline_environment: Mapping[str, str],
        explicit_definitions: Iterable[_DefinitionContra],
        global_config_path: ConfigPath,
        project_config_path: ConfigPath,
    ) -> _CatalogCo: ...


class _LanguageServerConfigPaths(Protocol):
    def __call__(
        self, settings_manager: object | None, /, *, workspace_root: str | Path,
    ) -> tuple[ConfigPath, ConfigPath]: ...


def language_server_config_paths(
    settings_manager: object | None,
    *,
    default_project: Callable[[], Path],
) -> tuple[ConfigPath, ConfigPath]:
    """Read the active settings roots before opening any server declarations."""
    global_base = getattr(settings_manager, "global_base_dir", None)
    project_base = getattr(settings_manager, "project_base_dir", None)
    global_config: ConfigPath = Path(global_base) / "lsp.json" if global_base is not None else False
    project_config = Path(project_base) / "lsp.json" if project_base is not None else default_project()
    return global_config, project_config


def reject_untrusted_project_server(
    definition: LanguageServerDefinition,
    trusted: LanguageServerDefinition | None,
    *,
    command_rejection: str,
    environment_rejection: str,
) -> str | None:
    """Require command authority from a user declaration or built-in default."""
    if trusted is None or definition.command != trusted.command:
        return command_rejection
    if definition.environment:
        return environment_rejection
    return None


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


def default_language_server_environment(
    environ: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Project a stable, secret-averse environment for language servers."""

    source = os.environ if environ is None else environ
    return {
        name: value
        for name, value in source.items()
        if name in _BASELINE_ENVIRONMENT_NAMES and isinstance(value, str)
    }

class WorkspaceLanguageServerDiscovery(Generic[_DefinitionT, _CatalogT]):
    """Read one workspace catalog and retain inputs for a later generation."""

    def __init__(
        self,
        *,
        workspace: Callable[[], str | Path],
        settings_manager: object | None,
        read_config_paths: _LanguageServerConfigPaths,
        discover: _DiscoverWorkspaceCatalog[_DefinitionT, _CatalogT],
        default_environment: Callable[[], dict[str, str]],
        baseline_environment: Mapping[str, str] | None = None,
        explicit_definitions: Iterable[_DefinitionT] = (),
        snapshot_config_paths: bool = False,
    ) -> None:
        def read_paths() -> tuple[ConfigPath, ConfigPath]:
            return read_config_paths(settings_manager, workspace_root=workspace())

        # Offline reports take one path snapshot. Deferred Session generations
        # reread paths under the same settings authority.
        snapshot = read_paths() if snapshot_config_paths else None
        self._config_paths = read_paths if snapshot is None else lambda: snapshot
        self.baseline_environment = (
            dict(baseline_environment) if baseline_environment is not None else default_environment()
        )
        self._explicit_definitions = tuple(explicit_definitions)
        self._workspace = workspace
        self._discover = discover

    def current(self) -> _CatalogT:
        return self._read(self._config_paths())

    def bind_configurations(
        self,
        build: _BuildSessionConfiguration[_DefinitionT, _ConfigurationT],
        *,
        read_definitions: Callable[[_CatalogT], tuple[_DefinitionT, ...]],
        eager: bool,
        enabled: bool = True,
        reader_override: object | None = None,
        workspace_reader_error: str = "Language servers read only through harness.workspace",
    ) -> tuple[Callable[[], _ConfigurationT], Callable[[], _ConfigurationT]]:
        """Freeze initial definitions and let each deferred generation reread them."""
        if enabled and reader_override is not None:
            raise ValueError(workspace_reader_error)
        paths = self._config_paths()
        initial_definitions = read_definitions(self._read(paths)) if eager else ()

        def configure(definitions: tuple[_DefinitionT, ...]) -> _ConfigurationT:
            return build(
                workspace_root=self._workspace(), definitions=definitions,
                baseline_environment=self.baseline_environment,
            )

        return lambda: configure(initial_definitions), lambda: configure(read_definitions(self.current()))

    def _read(self, paths: tuple[ConfigPath, ConfigPath]) -> _CatalogT:
        global_config, project_config = paths
        return self._discover(
            workspace_root=self._workspace(),
            baseline_environment=self.baseline_environment,
            explicit_definitions=self._explicit_definitions,
            global_config_path=global_config,
            project_config_path=project_config,
        )


_MAX_CONFIG_BYTES = 256 * 1024
_MAX_SERVER_DECLARATIONS = 64
_ALLOWED_SERVER_FIELDS = (LSP_SERVER_DEFINITION_FIELDS - {"source"}) | {"enabled"}


@dataclass(frozen=True, slots=True)
class _Declaration(Generic[_DefinitionT]):
    definition_id: str
    source: str
    definition: _DefinitionT | None
    enabled: bool = True
    error: str | None = None


@dataclass(frozen=True, slots=True)
class LanguageServerDiscoveryProfile:
    """Product inputs for the same discovery used by reports and Sessions."""

    product_defaults: Callable[[], tuple[LspServerDefinition, ...]]
    default_global_config: Callable[[], Path]
    default_project_config: Callable[[str | Path], Path]
    command_rejection: str
    environment_rejection: str
    disabled_detail: str

    def config_paths(
        self, settings_manager: object | None, *, workspace_root: str | Path,
    ) -> tuple[ConfigPath, ConfigPath]:
        return language_server_config_paths(
            settings_manager,
            default_project=lambda: self.default_project_config(workspace_root),
        )

    def discover(
        self,
        *,
        workspace_root: str | Path,
        baseline_environment: Mapping[str, str],
        explicit_definitions: Iterable[LspServerDefinition] = (),
        global_config_path: ConfigPath = None,
        project_config_path: ConfigPath = None,
        executable_resolver: ExecutableResolver | None = None,
        include_product_defaults: bool = True,
    ) -> LspCatalogSnapshot:
        """Build one catalog without launching or communicating with a server."""
        root = Path(workspace_root).expanduser().resolve()
        declarations: list[_Declaration[LspServerDefinition]] = []
        if include_product_defaults:
            declarations.extend(
                _Declaration(item.id, item.source, item)
                for item in self.product_defaults()
            )
        user_declarations = _load_optional_config(
            global_config_path,
            default=self.default_global_config(),
            source="user-config",
            definition_type=LspServerDefinition,
        )
        project_declarations = _load_optional_config(
            project_config_path,
            default=self.default_project_config(root),
            source="project-config",
            definition_type=LspServerDefinition,
        )
        declarations.extend(user_declarations)
        declarations.extend(
            _admit_project_declarations(
                project_declarations,
                user_declarations=user_declarations,
                defaults=self.product_defaults(),
                project_rejection=partial(
                    reject_untrusted_project_server,
                    command_rejection=self.command_rejection,
                    environment_rejection=self.environment_rejection,
                ),
            )
        )
        declarations.extend(
            _Declaration(item.id, "session", item) for item in explicit_definitions
        )

        # Later sources have higher precedence. A disabled higher-precedence
        # declaration intentionally masks the same lower-precedence definition.
        selected: dict[str, _Declaration[LspServerDefinition]] = {}
        malformed: list[_Declaration[LspServerDefinition]] = []
        for declaration in declarations:
            if declaration.error is not None and declaration.definition_id.startswith("<"):
                malformed.append(declaration)
                continue
            selected[declaration.definition_id] = declaration

        resolve = executable_resolver or _resolve_executable
        admitted: list[LspServerDefinition] = []
        records: list[LspAdmissionRecord] = []
        for declaration in (*malformed, *(selected[key] for key in sorted(selected))):
            if declaration.error is not None:
                records.append(
                    LspAdmissionRecord(declaration.definition_id, declaration.source, "rejected", declaration.error, None)
                )
                continue
            if not declaration.enabled:
                records.append(
                    LspAdmissionRecord(declaration.definition_id, declaration.source, "disabled", self.disabled_detail, None)
                )
                continue
            definition = declaration.definition
            assert definition is not None
            # Public SDK definitions are already-admitted session declarations. The
            # production config/default paths are resolved here before publication.
            effective_environment = dict(baseline_environment)
            effective_environment.update(definition.environment)
            executable = (
                definition.command[0]
                if declaration.source == "session"
                else resolve(definition.command[0], effective_environment)
            )
            if executable is None:
                records.append(
                    LspAdmissionRecord(
                        definition.id, declaration.source, "unavailable",
                        f"executable not found: {definition.command[0]}", None,
                    )
                )
                continue
            admitted_definition = (
                definition
                if declaration.source == "session"
                else replace(
                    definition,
                    command=(executable, *definition.command[1:]),
                )
            )
            admitted.append(admitted_definition)
            records.append(
                LspAdmissionRecord(
                    definition.id, declaration.source, "admitted",
                    "definition validated and executable is available", executable,
                )
            )

        definitions = tuple(sorted(admitted, key=lambda item: item.id))
        generation_input = json.dumps(
            {
                "definitions": [
                    encode_lsp_server_definition(definition, definition_type=LspServerDefinition)
                    for definition in definitions
                ],
                "records": [
                    {
                        "id": item.definition_id,
                        "source": item.source,
                        "state": item.state,
                        "detail": item.detail,
                        "executable": item.executable,
                    }
                    for item in records
                ],
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        generation = hashlib.sha256(generation_input).hexdigest()[:12]
        return LspCatalogSnapshot(generation, definitions, tuple(records))


    def bind(
        self,
        *,
        workspace: Callable[[], str | Path],
        settings_manager: object | None,
        baseline_environment: Mapping[str, str] | None = None,
        explicit_definitions: Iterable[LspServerDefinition] = (),
        snapshot_config_paths: bool = False,
        discover: _DiscoverWorkspaceCatalog[LspServerDefinition, LspCatalogSnapshot] | None = None,
    ) -> WorkspaceLanguageServerDiscovery[LspServerDefinition, LspCatalogSnapshot]:
        return WorkspaceLanguageServerDiscovery(
            workspace=workspace,
            settings_manager=settings_manager,
            read_config_paths=self.config_paths,
            discover=self.discover if discover is None else discover,
            default_environment=default_language_server_environment,
            baseline_environment=baseline_environment,
            explicit_definitions=explicit_definitions,
            snapshot_config_paths=snapshot_config_paths,
        )


def standard_language_server_definitions() -> tuple[LspServerDefinition, ...]:
    """Describe common editor servers; discovery admits only installed binaries."""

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


def _load_config(
    path: Path, *, source: str, definition_type: type[_DefinitionT],
) -> tuple[_Declaration[_DefinitionT], ...]:
    if not path.is_file():
        return ()
    try:
        if path.stat().st_size > _MAX_CONFIG_BYTES:
            raise ValueError(f"config exceeds {_MAX_CONFIG_BYTES} bytes")
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, Mapping):
            raise TypeError("config root must be an object")
        unknown = set(raw) - {"servers"}
        if unknown:
            raise ValueError(f"unknown config fields: {', '.join(sorted(unknown))}")
        servers = raw.get("servers", ())
        if not isinstance(servers, list):
            raise TypeError("servers must be an array")
        if len(servers) > _MAX_SERVER_DECLARATIONS:
            raise ValueError(
                f"servers exceeds the {_MAX_SERVER_DECLARATIONS}-entry limit"
            )
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
        return (_Declaration("<config>", source, None, error=str(exc)),)

    declarations: list[_Declaration[_DefinitionT]] = []
    for index, value in enumerate(servers):
        try:
            declarations.append(_parse_declaration(value, source=source, definition_type=definition_type))
        except (OverflowError, TypeError, ValueError) as exc:
            definition_id = (
                value.get("id")
                if isinstance(value, Mapping) and isinstance(value.get("id"), str)
                else f"<server:{index}>"
            )
            declarations.append(
                _Declaration(str(definition_id), source, None, error=str(exc))
            )
    return tuple(declarations)


def _load_optional_config(
    path: ConfigPath,
    *,
    default: Path,
    source: str,
    definition_type: type[_DefinitionT],
) -> tuple[_Declaration[_DefinitionT], ...]:
    if path is False:
        return ()
    return _load_config(
        Path(path) if path is not None else default, source=source, definition_type=definition_type,
    )


def _admit_project_declarations(
    declarations: tuple[_Declaration[_DefinitionT], ...],
    *,
    user_declarations: tuple[_Declaration[_DefinitionT], ...],
    defaults: tuple[_DefinitionT, ...],
    project_rejection: Callable[[_DefinitionT, _DefinitionT | None], str | None],
) -> tuple[_Declaration[_DefinitionT], ...]:
    """Join project overrides to the trusted default or user declaration."""
    trusted_definitions = {definition.id: definition for definition in defaults}
    for declaration in user_declarations:
        if not declaration.enabled:
            trusted_definitions.pop(declaration.definition_id, None)
        elif declaration.definition is not None:
            trusted_definitions[declaration.definition_id] = declaration.definition

    admitted: list[_Declaration[_DefinitionT]] = []
    for declaration in declarations:
        definition = declaration.definition
        if not declaration.enabled or definition is None:
            admitted.append(declaration)
            continue
        trusted_definition = trusted_definitions.get(declaration.definition_id)
        rejection = project_rejection(definition, trusted_definition)
        if rejection is not None:
            admitted.append(replace(declaration, definition=None, error=rejection))
            continue
        assert trusted_definition is not None
        admitted.append(
            replace(
                declaration,
                definition=replace(
                    definition,
                    command=trusted_definition.command,
                    environment=trusted_definition.environment,
                ),
            )
        )
    return tuple(admitted)


def _parse_declaration(
    value: object, *, source: str, definition_type: type[_DefinitionT],
) -> _Declaration[_DefinitionT]:
    if not isinstance(value, Mapping):
        raise TypeError("server declarations must be objects")
    unknown = set(value) - _ALLOWED_SERVER_FIELDS
    if unknown:
        raise ValueError(f"unknown server fields: {', '.join(sorted(unknown))}")
    raw_id = value.get("id")
    if not isinstance(raw_id, str) or not raw_id.strip():
        raise TypeError("server id must be a non-empty string")
    definition_id = raw_id.strip()
    enabled = value.get("enabled", True)
    if not isinstance(enabled, bool):
        raise TypeError("server enabled must be a boolean")
    if not enabled:
        return _Declaration(definition_id, source, None, enabled=False)

    definition = decode_lsp_server_definition(
        {key: item for key, item in value.items() if key != "enabled"},
        definition_type=definition_type, source=source,
    )
    return _Declaration(definition_id, source, definition)


def _resolve_executable(command: str, environment: Mapping[str, str]) -> str | None:
    path = Path(command)
    if path.is_absolute():
        return (
            str(path.resolve()) if path.is_file() and os.access(path, os.X_OK) else None
        )
    if len(path.parts) != 1:
        return None
    return shutil.which(command, path=environment.get("PATH"))
