"""Read-only local diagnostic reports. Keep Session and workspace evidence separate."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from loushang.harness.cli._plugin_selection import (
    RELOAD_HINT,
    compare_plugins,
    terminal_token,
)
from loushang.harness.session.plugin_lifecycle.selection import (
    PluginDeclarationHint,
    SessionPluginPins,
)

_LIMIT = 8
_RUNTIME = "Runtime availability and actual use: unknown. Selection does not grant permission."
_Group = tuple[PluginDeclarationHint, ...]


@dataclass(frozen=True, slots=True)
class WheelCandidate:
    plugin_id: str
    version: str
    digest: str
    kind: str
    contribution_id: str
    label: str
    resources: tuple[tuple[str, str, str], ...] = ()

    def __post_init__(self) -> None:
        if self.kind == "bundle" and 2 <= len(self.resources) <= 8:
            for kind, identity, label in self.resources:
                if kind not in {"skill", "prompt"}:
                    raise ValueError("Invalid resource")
                for token in (identity, label, self.plugin_id, self.version):
                    terminal_token(token)
            if not re.fullmatch("[a-f0-9]{64}", self.digest):
                raise ValueError("Invalid digest")
            return
        for token in (self.plugin_id, self.version, self.contribution_id, self.label):
            terminal_token(token)
        if self.kind not in {"skill", "prompt"} or not re.fullmatch("[a-f0-9]{64}", self.digest):
            raise ValueError("Invalid data Wheel")


InspectWheel = Callable[[Path], WheelCandidate | None]


def _groups(pins: SessionPluginPins | None, *, indexed: dict | None = None) -> dict[str, _Group]:
    if pins is None:
        return {}
    held = None if indexed is not None else set(pins.revisions)
    groups = {}
    for group in pins.declarations:
        key = group.revision.plugin_id
        known = group.revision in held if held is not None else indexed is not None and indexed.get(key) == group.revision
        if not known or key in groups:
            return {}
        groups[key] = group.items
    return groups


def _label(item: PluginDeclarationHint) -> str:
    try:
        name = f" ({terminal_token(item.label)})" if item.label is not None else ""
        return f"{terminal_token(item.kind)} {terminal_token(item.contribution_id)}{name}"
    except ValueError:
        return "unknown declaration"


def _summary(items: Iterable[str]) -> str:
    visible: list[str] = []
    omitted = 0
    for value in items:
        if len(visible) < _LIMIT:
            visible.append(value)
        else:
            omitted += 1
    if omitted:
        visible.append(f"{omitted} more omitted")
    return ", ".join(visible) or "none"


def _declarations(group: _Group | None) -> str:
    return "Session declarations: " + ("unknown" if group is None else _summary(map(_label, group)))


def describe(pins: SessionPluginPins | None, plugin_id: str) -> str:
    return _declarations(_groups(pins).get(plugin_id)) + "\n" + _RUNTIME


def _inventory(document: dict[str, object]) -> list[dict]:
    owners = document.get("ownerRevisions")
    rows = document.get("installations")
    if (
        document.get("projectionVersion") != 1 or not isinstance(owners, dict)
        or type(owners.get("desiredState")) is not int or owners["desiredState"] < 0
        or not isinstance(rows, list)
    ):
        raise ValueError("Invalid management snapshot")
    return rows


def _signals(row: dict) -> str:
    state = terminal_token(row["convergence"])
    dimensions = row["unknownDimensions"]
    operations = row["operations"]
    debt = row.get("cleanupDebtIds", [])
    if not all(isinstance(values, list) for values in (dimensions, operations, debt)):
        raise ValueError("Invalid management evidence")
    pending = sum(op["status"] in {"accepted", "running"} for op in operations)
    text = (
        f"{state} · Unknown: {_summary(map(terminal_token, dimensions))}"
        f" · Pending operations: {pending} · Cleanup debt: {len(debt)}"
    )
    if pending or debt or state in {"draining", "retirement_pending", "revoking", "cleanup_debt"}:
        return text + "\nReview /plugins list before retrying any change."
    if state in {"unknown", "stale"} or dimensions:
        return text + "\nCheck /plugins status for missing or stale evidence."
    return text


def doctor(document: dict[str, object], pins: SessionPluginPins | None, only: str | None) -> str:
    rows = _inventory(document)
    comparisons = compare_plugins(document, pins, only=only)
    source = {row["installationKey"]["pluginId"]: row for row in rows}
    groups = _groups(pins)
    lines = ["Plugin diagnostics", _RUNTIME]
    if not comparisons:
        lines.append("No installation or Session pin observed. Check /plugins list.")
    for item in comparisons[:_LIMIT]:
        key = item.plugin_id
        lines.append(f"{key} · {item.desired} · {item.summary}")
        lines.append(_declarations(groups.get(key)))
        if key in source:
            lines.append(_signals(source[key]))
        else:
            lines.append("Workspace evidence missing. Check /plugins status.")
        if item.status == "Disabled":
            lines.append(f"Review /plugins info {key} before enabling.")
        elif item.status == "Unknown":
            lines.append(item.explanation)
        elif item.needs_reload:
            lines.extend((item.explanation, RELOAD_HINT))
    if len(comparisons) > _LIMIT:
        lines.append(f"{len(comparisons) - _LIMIT} more omitted. Use /plugins doctor ID.")
    return "\n".join(lines)


def inspect_report(
    wheel: WheelCandidate, document: dict[str, object], pins: SessionPluginPins | None,
) -> str:
    _inventory(document)
    key = wheel.plugin_id
    matches = compare_plugins(document, pins, only=key)
    groups = _groups(pins)
    candidates = tuple(PluginDeclarationHint(*item) for item in wheel.resources) or (
        PluginDeclarationHint(wheel.kind, wheel.contribution_id, wheel.label),
    )
    labels = {(item.kind, item.label) for item in candidates}
    lines = [
        f"Local {wheel.kind} Wheel · {key} {wheel.version} · sha256 {wheel.digest}",
        "Inert profile passed · no distribution dependencies or extras.",
        "Source trust, workspace compatibility and Product admission: not checked.",
        "Candidate declaration: " + _summary(map(_label, candidates)),
    ]
    if matches:
        row, = matches
        lines.append(f"{row.desired} · {row.summary}")
        if wheel.version in {row.workspace, row.session}:
            lines.append("Same version label may hide different contents.")
    else:
        lines.append("No installation or Session pin observed.")
    existing = groups.get(key)
    if existing is None:
        lines.append("Declaration changes vs Session: unknown (no baseline).")
    else:
        lines.append("Compared with Session declarations only. Body changes unknown.")
        lines.append("Added: " + _summary(_label(item) for item in candidates if item not in existing))
        lines.append("Removed: " + _summary(_label(old) for old in existing if old not in candidates))
    collisions = (
        terminal_token(other) for other, group in groups.items() if other != key
        and any((item.kind, item.label) in labels for item in group)
    )
    lines.append("Possible resource name conflicts in observed Session declarations: " + _summary(collisions))
    lines.append("Partial check excludes native resources, aliases and unobserved packages.")
    lines.append("Installation revalidates the file. Check enablement after any change. " + RELOAD_HINT)
    return "\n".join(lines)
