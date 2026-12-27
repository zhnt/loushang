"""Compare a single management observation with one Session's package pins."""

from __future__ import annotations

import re

from loushang.harness.cli.plugin_listing import PluginComparison
from loushang.harness.plugin_management import PluginPackageRevisionRefV1
from loushang.harness.session.plugin_lifecycle.selection import (
    SessionPluginDiagnostics,
    SessionPluginPins,
    SessionPluginSelection,
)


def terminal_token(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._+:-]{0,255}", value):
        raise ValueError("Invalid terminal identifier")
    return value


def read_pins(session: object, *, diagnostics: bool = False) -> SessionPluginPins | None:
    try:
        if diagnostics and isinstance(session, SessionPluginDiagnostics):
            observed = session.observe_plugin_diagnostics()
        elif isinstance(session, SessionPluginSelection):
            observed = session.observe_plugin_selection()
        else:
            return None
        if isinstance(observed, SessionPluginPins):
            return observed
    except Exception:
        # Workspace details are still useful when the Session cannot attest to its pins.
        pass
    return None


RELOAD_HINT = "Use /reload session in an idle saved conversation to re-evaluate the selection."


def _version(ref: PluginPackageRevisionRefV1 | None, missing: str) -> str:
    if ref is None:
        return missing
    return terminal_token(ref.plugin_version) if ref.plugin_version is not None else "unversioned"


def _compare(
    plugin_id: str, desired: str, workspace: PluginPackageRevisionRefV1 | None,
    pin: PluginPackageRevisionRefV1 | None, *, covered: bool,
) -> PluginComparison:
    status = "Unknown"
    if pin is not None or covered:
        if desired == "installed_enabled" and workspace is not None:
            if pin is None:
                status = "Not selected"
            else:
                status = "Matched" if pin == workspace else "Update pending"
        elif desired in {"installed_disabled", "absent"}:
            status = "Still pinned" if pin else "Disabled" if desired == "installed_disabled" else "Removed"
    return PluginComparison(
        plugin_id, desired, _version(workspace, "unknown"),
        _version(pin, "—" if covered else "unknown"), status,
    )


def index_pins(pins: SessionPluginPins | None) -> dict[str, PluginPackageRevisionRefV1]:
    held: dict[str, PluginPackageRevisionRefV1] = {}
    if pins is not None:
        for ref in pins.revisions:
            key = terminal_token(ref.plugin_id)
            if held.setdefault(key, ref) != ref:
                raise ValueError("Conflicting Session pins")

    return held


def compare_plugins(
    document: dict[str, object], pins: SessionPluginPins | None, *, only: str | None = None,
) -> tuple[PluginComparison, ...]:
    rows = document.get("installations")
    if not isinstance(rows, list):
        raise ValueError("Invalid Plugin inventory")
    held = index_pins(pins)
    result: dict[str, PluginComparison] = {}
    for row in rows:
        key = terminal_token(row["installationKey"]["pluginId"])
        if only is not None and key != only:
            continue
        raw = row.get("selectedPackageRevision")
        package = PluginPackageRevisionRefV1.from_dict(raw) if raw is not None else None
        if key in result or (package is not None and package.plugin_id != key):
            raise ValueError("Ambiguous Plugin selection")
        result[key] = _compare(
            key, terminal_token(row["desiredState"]), package, held.pop(key, None),
            covered=pins is not None and pins.complete is True and key not in pins.excluded_ids,
        )
    for key, pin in held.items():
        if only is None or key == only:
            result[key] = _compare(key, "unknown", None, pin, covered=False)
    return tuple(result.values())
