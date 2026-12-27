from __future__ import annotations

import re
from collections.abc import Mapping
from hashlib import sha256
from types import MappingProxyType
from typing import NoReturn

from loushang.plugin.protocol.strict_json import (
    PluginJsonCodecError,
    StrictPluginJsonCodec,
)

MAX_PLUGIN_DECLARATION_DOCUMENT_BYTES = 4_194_304
_IDENTIFIER = re.compile(r"[a-z0-9](?:[a-z0-9._-]*[a-z0-9])?")


class PluginDeclarationCodecError(PluginJsonCodecError):
    """Finite schema diagnostic from a PLC1B declaration codec."""


def require_identifier(value: object, *, name: str) -> None:
    if type(value) is not str or not _IDENTIFIER.fullmatch(value):
        raise ValueError(f"Invalid {name}")


def _require_sha256(value: object, *, name: str) -> None:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise ValueError(f"{name} must be a lowercase SHA-256 digest")


def freeze_json_mapping(value: Mapping[str, object]) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise TypeError("Plugin declaration data must be a mapping")
    frozen = {
        key: _freeze_json_value(item) for key, item in value.items() if type(key) is str
    }
    if len(frozen) != len(value):
        raise ValueError("Plugin declaration object keys must be strings")
    StrictPluginJsonCodec.encode(frozen)
    return MappingProxyType(frozen)


def _freeze_json_value(value: object) -> object:
    if value is None or type(value) in {str, bool, int, float}:
        StrictPluginJsonCodec.encode(value)
        return value
    if isinstance(value, Mapping):
        return freeze_json_mapping(value)
    if isinstance(value, list | tuple):
        return tuple(_freeze_json_value(item) for item in value)
    raise ValueError("Plugin declaration data must contain only JSON values")


def thaw_json(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: thaw_json(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [thaw_json(item) for item in value]
    return value


def _canonical_json(value: object) -> bytes:
    return StrictPluginJsonCodec.encode(thaw_json(value))


def document_digest(value: object) -> str:
    return sha256(_canonical_json(value)).hexdigest()


def _domain_digest(domain: str, **fields: object) -> str:
    return document_digest({"domain": domain, **fields})


def exact_document(value: object, *, name: str, keys: set[str]) -> dict[str, object]:
    """Internal typed-object helper; wire records use the coded validators."""

    if not isinstance(value, dict) or set(value) != keys:
        raise ValueError(f"{name} fields do not match the supported format")
    return value


def _require_object(value: object, *, name: str) -> dict[str, object]:
    if not isinstance(value, dict):
        _raise_codec(
            "plugin_declaration_field_type_mismatch", f"{name} must be an object"
        )
    return value


def _require_exact_fields(
    document: Mapping[str, object], *, keys: set[str], name: str
) -> None:
    if set(document) != keys:
        _raise_codec(
            "plugin_declaration_exact_field_mismatch",
            f"{name} fields do not match the supported format",
        )


def _require_version(
    document: Mapping[str, object], *, key: str, supported: int, code: str
) -> None:
    if key not in document:
        _raise_codec(code, f"{key} is missing or unsupported")
    version = document[key]
    if type(version) is not int:
        _raise_codec(
            "plugin_declaration_field_type_mismatch", f"{key} must be an integer"
        )
    if version != supported:
        _raise_codec(code, f"Unsupported {key}: {version}")


def _require_supported_version(
    document: Mapping[str, object],
    *,
    key: str,
    supported: frozenset[int],
    code: str,
) -> int:
    if key not in document:
        _raise_codec(code, f"{key} is missing or unsupported")
    version = document[key]
    if type(version) is not int:
        _raise_codec(
            "plugin_declaration_field_type_mismatch", f"{key} must be an integer"
        )
    if version not in supported:
        _raise_codec(code, f"Unsupported {key}: {version}")
    return version


def _require_union_tag(
    document: Mapping[str, object],
    *,
    key: str,
    supported: set[str] | frozenset[str],
    code: str,
) -> str:
    if key not in document:
        _raise_codec("plugin_declaration_exact_field_mismatch", f"{key} is required")
    value = document[key]
    if type(value) is not str:
        _raise_codec(
            "plugin_declaration_field_type_mismatch", f"{key} must be a string"
        )
    if value not in supported:
        _raise_codec(code, f"Unsupported {key}: {value}")
    return value


def _require_string(value: object, *, name: str) -> str:
    if type(value) is not str:
        _raise_codec(
            "plugin_declaration_field_type_mismatch", f"{name} must be a string"
        )
    return value


def _require_integer(value: object, *, name: str) -> int:
    if type(value) is not int:
        _raise_codec(
            "plugin_declaration_field_type_mismatch", f"{name} must be an integer"
        )
    return value


def _require_sorted_unique_strings(value: object, *, name: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(type(item) is str for item in value):
        _raise_codec(
            "plugin_declaration_field_type_mismatch",
            f"{name} must be a string list",
        )
    result = tuple(value)
    if result != tuple(sorted(result)) or len(result) != len(set(result)):
        _raise_codec(
            "plugin_declaration_field_value_mismatch",
            f"{name} must be sorted and unique",
        )
    try:
        for item in result:
            require_identifier(item, name=name)
    except ValueError as exc:
        _raise_codec(
            "plugin_declaration_field_value_mismatch",
            f"Invalid {name}: {exc}",
            cause=exc,
        )
    return result


def _raise_codec(
    code: str, message: str, *, cause: BaseException | None = None
) -> NoReturn:
    error = PluginDeclarationCodecError(message, code=code)
    if cause is None:
        raise error
    raise error from cause


def encode_document(value: object) -> bytes:
    encoded = StrictPluginJsonCodec.encode(value)
    if len(encoded) > MAX_PLUGIN_DECLARATION_DOCUMENT_BYTES:
        _raise_codec(
            "plugin_declaration_document_too_large",
            "Plugin declaration document exceeds the byte limit",
        )
    return encoded
