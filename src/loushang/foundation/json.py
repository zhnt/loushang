"""Strict JSON value contracts shared across Loushang subsystems."""

from __future__ import annotations

import json as stdlib_json
import math
from collections.abc import Callable, Iterable
from typing import Any, TypeAlias, cast

JSONPrimitive: TypeAlias = str | int | float | bool | None
JSONValue: TypeAlias = JSONPrimitive | list["JSONValue"] | dict[str, "JSONValue"]

_MAX_ERROR_PATH_CHARS = 512
_MAX_ERROR_PATH_SEGMENT_CHARS = 80
_TRUNCATED_PATH_SUFFIX = "...[truncated]"


def _unique_json_object_hook(
    duplicate_message: Callable[[], str], *, error_type: type[ValueError] = ValueError,
) -> Callable[[list[tuple[str, object]]], dict[str, object]]:
    """Build a JSON pairs hook; defer caller diagnostics until a duplicate.

    This only constructs objects. The caller keeps parser, scalar and schema
    policy, including whether nonfinite JSON constants are permitted.
    """

    def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise error_type(duplicate_message())
            result[key] = value
        return result

    return unique_object


class JsonValueError(TypeError):
    def __init__(self, message: str, *, path: str, value_type: str) -> None:
        super().__init__(message)
        self.path = path
        self.value_type = value_type


def require_json_value(value: object, *, name: str = "value") -> JSONValue:
    """Validate and copy a value from the strict JSON algebra."""

    return _require_json_value(value, path=name, seen=set())


def validate_json_value(value: object, *, name: str = "value") -> None:
    """Validate a value from the strict JSON algebra without copying it.

    Applies exactly the same acceptance rules as :func:`require_json_value`
    but skips the projecting copy and eager error-path construction, which
    makes it suitable for bulk read paths (for example transcript journal
    loads).  On rejection it re-runs the detailed validator so callers
    observe the identical :class:`JsonValueError` (including ``path`` and
    ``value_type``) that :func:`require_json_value` would raise.
    """

    try:
        _validate_json_value_fast(value, seen=set())
    except _JsonRejection:
        # The input is invalid; the detailed validator raises JsonValueError.
        _require_json_value(value, path=name, seen=set())
        raise JsonValueError(
            f"{name} must be JSON-safe",
            path=name,
            value_type=type(value).__name__,
        )  # pragma: no cover - the detailed validator always raises here


def require_json_mapping(
    value: object,
    *,
    name: str = "value",
) -> dict[str, JSONValue]:
    projected = require_json_value(value, name=name)
    if not isinstance(projected, dict):
        raise JsonValueError(
            f"{name} must be a JSON object, got {type(value).__name__}",
            path=name,
            value_type=type(value).__name__,
        )
    return projected


def dump_json_value(
    value: object,
    *,
    name: str = "value",
    ensure_ascii: bool = False,
    sort_keys: bool = False,
    separators: tuple[str, str] | None = (",", ":"),
) -> str:
    validate_json_value(value, name=name)
    return stdlib_json.dumps(
        cast(JSONValue, value),
        ensure_ascii=ensure_ascii,
        sort_keys=sort_keys,
        separators=separators,
        allow_nan=False,
    )


class _JsonRejection(Exception):
    """Internal marker: fast validation rejected; details come from slow pass."""


def _validate_json_value_fast(value: object, *, seen: set[int]) -> None:
    """Single-pass strict JSON check mirroring ``_require_json_value`` rules."""

    value_type = type(value)
    object_id = None
    if value_type is list or value_type is dict:
        if not value:
            return
        object_id = id(value)
        if object_id in seen:
            raise _JsonRejection
        seen.add(object_id)
    try:
        items: Iterable[object]
        container: Any = value
        if value_type is dict:
            for key in container:
                if type(key) is not str:
                    raise _JsonRejection
                if not key.isascii():
                    try:
                        key.encode("utf-8")
                    except UnicodeEncodeError as exc:
                        raise _JsonRejection from exc
            items = container.values()
        elif value_type is list:
            items = container
        else:
            items = (value,)

        item: Any
        for item in items:
            item_type = type(item)
            if item_type is str:
                if not item.isascii():
                    try:
                        item.encode("utf-8")
                    except UnicodeEncodeError as exc:
                        raise _JsonRejection from exc
            elif item_type is dict or item_type is list:
                if item:
                    _validate_json_value_fast(item, seen=seen)
            elif item is None or item_type is bool:
                continue
            elif item_type is int:
                try:
                    str(item)
                except ValueError as exc:
                    raise _JsonRejection from exc
            elif item_type is float:
                if not math.isfinite(item):
                    raise _JsonRejection
            else:
                raise _JsonRejection
    finally:
        if object_id is not None:
            seen.discard(object_id)


def _require_json_value(
    value: object,
    *,
    path: str,
    seen: set[int],
) -> JSONValue:
    if value is None:
        return None
    if type(value) is str:
        return _require_json_string(cast(str, value), path=path)
    if type(value) is bool:
        return cast(bool, value)
    if type(value) is int:
        return _require_json_integer(cast(int, value), path=path)
    if type(value) is float:
        value = cast(float, value)
        if not math.isfinite(value):
            raise JsonValueError(
                f"{path} must be JSON-safe: non-finite float",
                path=path,
                value_type="float",
            )
        return value
    if type(value) is list:
        list_value = cast(list[object], value)
        return cast(
            list[JSONValue],
            _project_container(
                list_value,
                path=path,
                seen=seen,
                project=lambda: [
                    _require_json_value(item, path=f"{path}[{index}]", seen=seen)
                    for index, item in enumerate(list_value)
                ],
            ),
        )
    if type(value) is dict:
        value = cast(dict[object, object], value)
        return cast(
            dict[str, JSONValue],
            _project_container(
                value,
                path=path,
                seen=seen,
                project=lambda: _project_mapping(value, path=path, seen=seen),
            ),
        )
    raise JsonValueError(
        f"{path} must be JSON-safe: got {type(value).__name__}",
        path=path,
        value_type=type(value).__name__,
    )


def _project_mapping(
    value: dict[object, object],
    *,
    path: str,
    seen: set[int],
) -> dict[str, JSONValue]:
    result: dict[str, JSONValue] = {}
    for key, item in value.items():
        if type(key) is not str:
            raise JsonValueError(
                f"{path} must be JSON-safe: keys must be strings",
                path=path,
                value_type=type(key).__name__,
            )
        # Immutable scalar fields that cannot fail validation need no
        # diagnostic path. Keep large integers on the encoder-limit path.
        if key.isascii():
            if item is None or type(item) is bool:
                result[key] = item
                continue
            if type(item) is str and item.isascii():
                result[key] = item
                continue
            if type(item) is int and item.bit_length() <= 64:
                result[key] = item
                continue
        key = _require_json_string(cast(str, key), path=path)
        child_path = _mapping_child_path(path, key)
        result[key] = _require_json_value(item, path=child_path, seen=seen)
    return result


def _mapping_child_path(path: str, key: str) -> str:
    display_key = key
    if len(display_key) > _MAX_ERROR_PATH_SEGMENT_CHARS:
        display_key = display_key[: _MAX_ERROR_PATH_SEGMENT_CHARS - 3] + "..."
    suffix = (
        f".{display_key}"
        if display_key and display_key.isidentifier()
        else f"[{stdlib_json.dumps(display_key, ensure_ascii=True)}]"
    )
    candidate = path + suffix
    if len(candidate) <= _MAX_ERROR_PATH_CHARS:
        return candidate
    return (
        candidate[: _MAX_ERROR_PATH_CHARS - len(_TRUNCATED_PATH_SUFFIX)]
        + _TRUNCATED_PATH_SUFFIX
    )


def _require_json_string(value: str, *, path: str) -> str:
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise JsonValueError(
            f"{path} must be JSON-safe: string is not valid UTF-8",
            path=path,
            value_type="str",
        ) from exc
    return value


def _require_json_integer(value: int, *, path: str) -> int:
    try:
        str(value)
    except ValueError as exc:
        raise JsonValueError(
            f"{path} must be JSON-safe: integer exceeds the encoder limit",
            path=path,
            value_type="int",
        ) from exc
    return value


def _project_container(
    value: object,
    *,
    path: str,
    seen: set[int],
    project: Callable[[], object],
) -> object:
    object_id = id(value)
    if object_id in seen:
        raise JsonValueError(
            f"{path} must be JSON-safe: circular reference",
            path=path,
            value_type=type(value).__name__,
        )
    seen.add(object_id)
    try:
        return project()
    finally:
        seen.remove(object_id)


__all__ = [
    "JSONPrimitive",
    "JSONValue",
    "JsonValueError",
    "dump_json_value",
    "require_json_mapping",
    "require_json_value",
    "validate_json_value",
]
