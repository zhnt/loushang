"""Closed scenario grammar for a prompt-only provider."""

import math
from collections.abc import Iterable


def unique_fields(items: Iterable[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate workflow field")
        result[key] = value
    return result


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_plugin_input(payload: object) -> None:
    if not isinstance(payload, dict) or payload.get("backend") != "plugin":
        return
    if payload.keys() - {"backend", "name", "steps"} or not _text(
        payload.get("name", "workflow")
    ):
        raise ValueError("Invalid plugin workflow fields")
    steps = payload.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("Plugin workflow requires prompt steps")
    for step in steps:
        if (
            not isinstance(step, dict)
            or step.keys() - {"prompt", "timeout_s", "hold", "expect"}
            or not _text(step.get("prompt"))
            or step.get("hold", False) is not False
        ):
            raise ValueError("Plugin workflow permits ordinary prompts only")
        timeout = step.get("timeout_s", 300)
        if (
            type(timeout) not in (float, int)
            or not 0 < timeout <= 300
            or not math.isfinite(timeout)
        ):
            raise ValueError("Invalid plugin step timeout")
        expect = step.get("expect", {})
        if not isinstance(expect, dict):
            raise ValueError("Invalid plugin expectation")
        for key, value in expect.items():
            if key == "no_traceback" and type(value) is bool:
                continue
            if key in {
                "assistant_contains",
                "assistant_contains_any",
                "assistant_not_contains",
            } and (
                isinstance(value, str)
                or isinstance(value, list)
                and all(isinstance(item, str) for item in value)
            ):
                continue
            raise ValueError("Plugin workflow permits text expectations only")
