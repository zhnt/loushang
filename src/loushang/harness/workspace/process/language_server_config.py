"""Admitted language-server declarations, immutable catalogs and Provider wire data."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from math import isfinite
from pathlib import PurePath
from types import MappingProxyType
from typing import Generic, TypeVar, cast


@dataclass(frozen=True, slots=True)
class LanguageServerDefinition:
    """One admitted, declarative stdio language-server definition."""

    id: str
    command: tuple[str, ...]
    language_extensions: Mapping[str, tuple[str, ...]]
    root_markers: tuple[str, ...] = ()
    priority: int = 0
    environment: Mapping[str, str] = field(default_factory=dict)
    initialization_options: Mapping[str, object] = field(default_factory=dict)
    settings: Mapping[str, object] = field(default_factory=dict)
    startup_timeout_seconds: float = 20.0
    request_timeout_seconds: float = 15.0
    shutdown_timeout_seconds: float = 3.0
    source: str = "product"

    def __post_init__(self) -> None:
        definition_id = self.id.strip()
        if not definition_id:
            raise ValueError("LSP server id must be non-empty")
        command = tuple(self.command)
        if not command or any(
            not isinstance(part, str) or not part for part in command
        ):
            raise ValueError("LSP server command must be a non-empty argv tuple")

        language_extensions = _normalize_language_extensions(self.language_extensions)
        root_markers = tuple(self.root_markers)
        for marker in root_markers:
            if not isinstance(marker, str):
                raise TypeError("LSP root markers must be strings")
            marker_path = PurePath(marker)
            if (
                not marker
                or marker_path.is_absolute()
                or ".." in marker_path.parts
                or any(character in marker for character in "*?[")
            ):
                raise ValueError(
                    "LSP root markers must be literal relative workspace paths"
                )
        for name, value in self.environment.items():
            if not isinstance(name, str) or not name or not isinstance(value, str):
                raise TypeError("LSP environment overrides must map strings to strings")
        for timeout in (
            self.startup_timeout_seconds,
            self.request_timeout_seconds,
            self.shutdown_timeout_seconds,
        ):
            if (
                not isinstance(timeout, int | float)
                or isinstance(timeout, bool)
                or not isfinite(timeout)
                or timeout <= 0
            ):
                raise ValueError("LSP timeouts must be positive")

        object.__setattr__(self, "id", definition_id)
        object.__setattr__(self, "command", command)
        object.__setattr__(self, "language_extensions", language_extensions)
        object.__setattr__(self, "root_markers", root_markers)
        object.__setattr__(
            self, "environment", MappingProxyType(dict(self.environment))
        )
        object.__setattr__(
            self,
            "initialization_options",
            _freeze_json_mapping(self.initialization_options),
        )
        object.__setattr__(self, "settings", _freeze_json_mapping(self.settings))

    @property
    def languages(self) -> tuple[str, ...]:
        return tuple(self.language_extensions)

    @property
    def extensions(self) -> tuple[str, ...]:
        return tuple(
            extension
            for extensions in self.language_extensions.values()
            for extension in extensions
        )

    def language_for_filename(self, filename: str) -> str | None:
        normalized = filename.lower()
        matches = [
            (len(extension), language)
            for language, extensions in self.language_extensions.items()
            for extension in extensions
            if normalized.endswith(extension)
        ]
        if not matches:
            return None
        matches.sort(key=lambda item: (-item[0], item[1]))
        return matches[0][1]


_DefinitionT = TypeVar("_DefinitionT", bound=LanguageServerDefinition)


class LanguageServerCatalog(Generic[_DefinitionT]):
    def __init__(self, definitions: Iterable[_DefinitionT]) -> None:
        by_id: dict[str, _DefinitionT] = {}
        for definition in definitions:
            if definition.id in by_id:
                raise ValueError(f"duplicate LSP server id: {definition.id!r}")
            by_id[definition.id] = definition
        self._definitions = MappingProxyType(by_id)

    def definition(self, definition_id: str) -> _DefinitionT:
        try:
            return self._definitions[definition_id]
        except KeyError as exc:
            raise KeyError(f"unknown LSP server definition: {definition_id!r}") from exc

    def definitions(self) -> tuple[_DefinitionT, ...]:
        return tuple(self._definitions[key] for key in sorted(self._definitions))


LSP_SERVER_DEFINITION_FIELDS = frozenset(
    {
        "command",
        "environment",
        "id",
        "initialization_options",
        "language_extensions",
        "priority",
        "request_timeout_seconds",
        "root_markers",
        "settings",
        "shutdown_timeout_seconds",
        "source",
        "startup_timeout_seconds",
    }
)


def decode_lsp_server_definition(
    value: object,
    *,
    definition_type: type[_DefinitionT],
    source: str | None = None,
    require_exact_fields: bool = False,
) -> _DefinitionT:
    """Decode user-config or canonical Provider JSON through one rule set."""

    if not isinstance(value, Mapping) or any(not isinstance(key, str) for key in value):
        raise TypeError("server declarations must be objects")
    expected = (
        LSP_SERVER_DEFINITION_FIELDS
        if source is None
        else LSP_SERVER_DEFINITION_FIELDS - {"source"}
    )
    actual = frozenset(value)
    if require_exact_fields:
        if actual != expected:
            raise ValueError("server definition fields do not match the exact contract")
    else:
        unknown = actual - expected
        if unknown:
            raise ValueError(f"unknown server fields: {', '.join(sorted(unknown))}")

    raw_id = value.get("id")
    if not isinstance(raw_id, str) or not raw_id.strip():
        raise TypeError("server id must be a non-empty string")
    command = _string_sequence(value.get("command"), name="server command")
    language_extensions = value.get("language_extensions")
    if not isinstance(language_extensions, Mapping) or any(
        not isinstance(language, str) or not language
        for language in language_extensions
    ):
        raise TypeError("server language_extensions must be an object")
    normalized_languages = {
        language: _string_sequence(
            extensions,
            name="language_extensions",
        )
        for language, extensions in language_extensions.items()
    }
    resolved_source = source if source is not None else value.get("source")
    if not isinstance(resolved_source, str) or not resolved_source.strip():
        raise TypeError("server source must be a non-empty string")

    return definition_type(
        id=raw_id.strip(),
        command=command,
        language_extensions=normalized_languages,
        root_markers=_string_sequence(
            value.get("root_markers", ()),
            name="server root_markers",
        ),
        priority=_integer_field(value, "priority", 0),
        environment=_string_mapping(value.get("environment", {}), "environment"),
        initialization_options=_object_mapping(
            value.get("initialization_options", {}),
            "initialization_options",
        ),
        settings=_object_mapping(value.get("settings", {}), "settings"),
        startup_timeout_seconds=_number_field(
            value,
            "startup_timeout_seconds",
            20.0,
        ),
        request_timeout_seconds=_number_field(
            value,
            "request_timeout_seconds",
            15.0,
        ),
        shutdown_timeout_seconds=_number_field(
            value,
            "shutdown_timeout_seconds",
            3.0,
        ),
        source=resolved_source.strip(),
    )


def encode_lsp_server_definition(
    value: LanguageServerDefinition,
    *,
    definition_type: type[LanguageServerDefinition],
) -> dict[str, object]:
    """Encode the exact canonical Provider/replay representation."""

    if not isinstance(value, definition_type):
        raise TypeError("LSP server definition codec requires a definition")
    return {
        "command": list(value.command),
        "environment": dict(value.environment),
        "id": value.id,
        "initialization_options": _thaw_json(value.initialization_options),
        "language_extensions": {
            language: list(extensions)
            for language, extensions in value.language_extensions.items()
        },
        "priority": value.priority,
        "request_timeout_seconds": value.request_timeout_seconds,
        "root_markers": list(value.root_markers),
        "settings": _thaw_json(value.settings),
        "shutdown_timeout_seconds": value.shutdown_timeout_seconds,
        "source": value.source,
        "startup_timeout_seconds": value.startup_timeout_seconds,
    }


def _string_sequence(value: object, *, name: str) -> tuple[str, ...]:
    if not isinstance(value, list | tuple) or any(
        not isinstance(item, str) for item in value
    ):
        raise TypeError(f"{name} must be a string array")
    return tuple(cast(Sequence[str], value))


def _integer_field(value: Mapping[object, object], name: str, default: int) -> int:
    item = value.get(name, default)
    if not isinstance(item, int) or isinstance(item, bool):
        raise TypeError(f"server {name} must be an integer")
    return item


def _number_field(value: Mapping[object, object], name: str, default: float) -> float:
    item = value.get(name, default)
    if not isinstance(item, int | float) or isinstance(item, bool):
        raise TypeError(f"server {name} must be a number")
    return float(item)


def _string_mapping(value: object, name: str) -> dict[str, str]:
    if not isinstance(value, Mapping) or not all(
        isinstance(key, str) and isinstance(item, str) for key, item in value.items()
    ):
        raise TypeError(f"server {name} must map strings to strings")
    return dict(value)


def _object_mapping(value: object, name: str) -> dict[str, object]:
    if not isinstance(value, Mapping) or not all(isinstance(key, str) for key in value):
        raise TypeError(f"server {name} must be an object")
    return dict(value)


def _thaw_json(value: object) -> object:
    if isinstance(value, Mapping):
        return {str(name): _thaw_json(item) for name, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw_json(item) for item in value]
    return value


def _normalize_extension(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("LSP server extensions must be strings")
    extension = value.strip().lower()
    if not extension:
        raise ValueError("LSP server extensions must be non-empty")
    return extension if extension.startswith(".") else f".{extension}"


def _normalize_language_extensions(
    value: Mapping[str, tuple[str, ...]],
) -> Mapping[str, tuple[str, ...]]:
    if not isinstance(value, Mapping) or not value:
        raise ValueError("LSP language_extensions must be a non-empty mapping")
    normalized: dict[str, tuple[str, ...]] = {}
    owner_by_extension: dict[str, str] = {}
    for raw_language, raw_extensions in value.items():
        if not isinstance(raw_language, str) or not raw_language.strip():
            raise TypeError("LSP language ids must be non-empty strings")
        language = raw_language.strip().lower()
        if language in normalized:
            raise ValueError(f"duplicate LSP language id: {language!r}")
        if isinstance(raw_extensions, str):
            raise TypeError("LSP language extensions must be string sequences")
        extensions = tuple(_normalize_extension(item) for item in raw_extensions)
        if not extensions:
            raise ValueError(f"LSP language {language!r} has no extensions")
        if len(set(extensions)) != len(extensions):
            raise ValueError(f"LSP language {language!r} has duplicate extensions")
        for extension in extensions:
            owner = owner_by_extension.get(extension)
            if owner is not None:
                raise ValueError(
                    f"LSP extension {extension!r} belongs to both {owner!r} "
                    f"and {language!r}"
                )
            owner_by_extension[extension] = language
        normalized[language] = extensions
    return MappingProxyType(normalized)


def _freeze_json_mapping(value: Mapping[str, object]) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise TypeError("LSP JSON configuration must be an object")
    frozen: dict[str, object] = {}
    for name, item in value.items():
        if not isinstance(name, str):
            raise TypeError("LSP JSON configuration keys must be strings")
        frozen[name] = _freeze_json_value(item)
    return MappingProxyType(frozen)


def _freeze_json_value(value: object) -> object:
    if value is None or isinstance(value, str | bool | int):
        return value
    if isinstance(value, float):
        if not isfinite(value):
            raise ValueError("LSP JSON configuration numbers must be finite")
        return value
    if isinstance(value, Mapping):
        return _freeze_json_mapping(value)
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json_value(item) for item in value)
    raise TypeError(f"unsupported LSP JSON configuration value: {type(value).__name__}")
