"""Offline team views. Each section retains its own evidence and availability."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from loushang.harness.cli._discovery import registry
from loushang.harness.cli._discovery.project import documents
from loushang.harness.cli._discovery.project.planning import Current, View, compare
from loushang.harness.cli._discovery.team import transport
from loushang.harness.cli._plugin_diagnostics import (
    WheelCandidate,
    _declarations,
    _groups,
)
from loushang.harness.cli._plugin_selection import (
    RELOAD_HINT,
    _compare,
    index_pins,
    terminal_token,
)
from loushang.harness.package_product import release_trust
from loushang.harness.session.plugin_lifecycle.selection import SessionPluginPins

_LIMIT = 8
Observe = Callable[[frozenset[str] | None, release_trust.Policy], View]


def _aliases(workspace: Path) -> list[str]:
    lines = []
    try:
        local = sorted(registry.read(workspace))
        lines.append("Local folders · " + (", ".join(f"/plugins browse-source {name}" for name in local) or "none"))
    except (OSError, ValueError, TypeError, RecursionError):
        lines.append("Local folders unavailable. Check /plugins sources.")
    try:
        remote = sorted(transport.endpoints())
    except FileNotFoundError:
        remote = []
    except (OSError, ValueError, TypeError, RecursionError):
        lines.append("Remote configuration unavailable. Check /plugins remotes.")
        return lines
    lines.append("Remote repositories · " + (", ".join(f"/plugins remote {name}" for name in remote) or "none"))
    return lines


def _resources(item: WheelCandidate) -> str:
    resources = item.resources or ((item.kind, item.contribution_id, item.label),)
    return ", ".join(f"{kind} {identity} (/{'skill:' if kind == 'skill' else ''}{label})"
                     for kind, identity, label in resources)


def _release(key: str, target: documents.Target | None, view: View | None, current: Current) -> list[str]:
    lines = []
    if target:
        if view:
            row = compare(target, view)
            lines.append(row.render())
            if row.steps:
                lines.append("Review /plugins project plan before syncing. It may contact named repositories.")
        else:
            expected = "enabled" if target.enabled else "disabled"
            item = target.item
            lines.append(f"{key} · project {item.version} {item.digest} {expected} · "
                         f"{target.source} {target.name} · {target.publisher or 'unsigned local'}")
        lines.append("Project claims only · " + _resources(target.item))
    else:
        lines.append(key)
        if view:
            ref = current.ref
            identity = f"{terminal_token(ref.plugin_version or 'unknown')} {ref.package_content_digest}" if ref else "none"
            lines.append(f"Desired {current.state} · {identity} · {current.trust}")
    if current.refused:
        lines.append("Trust refused. Check publisher policy before retrying. Held content may remain available.")
    elif current.unsupported:
        lines.append("Current release evidence unavailable for this source.")
    elif current.state == "installed_disabled":
        lines.append(f"Disabled. Review /plugins info {key} before /plugins enable {key}.")
    elif view and current.ref is None:
        lines.append("No selected installation. Review the source before installing.")
    return lines


def render(workspace: Path, only: str | None, pins: SessionPluginPins | None, observe: Observe) -> str:
    lines = ["Team plugins · offline observations. Selection and declarations do not prove use.", *_aliases(workspace)]
    targets = {}
    try:
        pair = documents.read(workspace)
        if pair:
            targets = {t.item.plugin_id: t for t in documents.decode(pair)}
            lines.append(f"Project · {len(targets)} requested. Files grant no permissions.")
        else:
            lines.append("Project · none configured")
    except (OSError, ValueError, TypeError, RecursionError):
        lines.append("Project unavailable. Check /plugins project status.")
    try:
        view = observe(frozenset({only}) if only else None, release_trust.observe())
        lines.append(f"Local Desired revision {view.revision}")
    except Exception:
        view = None
        lines.append("Local state unavailable. Check /plugins list and /plugins status.")
    try:
        held = index_pins(pins)
        groups = _groups(pins, indexed=held)
    except (ValueError, TypeError, AttributeError):
        pins, held, groups = None, {}, {}
    if pins is None:
        lines.append("Session selection unknown.")
    installed = view.installed if view else {}
    names = [only] if only else sorted(targets) + sorted((installed.keys() | held.keys()) - targets.keys())
    for name in names[:_LIMIT]:
        key = terminal_token(name)
        current = installed.get(key, Current())
        pin = held.get(key)
        try:
            lines.extend(_release(key, targets.get(key), view, current))
            comparison = _compare(
                key, current.state if view else "unknown", current.ref, pin,
                covered=pins is not None and pins.complete is True and key not in pins.excluded_ids,
            )
            lines.append(comparison.summary + (f" · held SHA256 {pin.package_content_digest}" if pin else ""))
            lines.append(comparison.explanation)
            if comparison.needs_reload:
                lines.append(RELOAD_HINT)
        except ValueError:
            lines.append(f"{key} · unavailable selection evidence")
        lines.append(_declarations(groups.get(key)))
        if only:
            lines.append("Controlled Wheel · " + (_resources(view.member) if view and view.member else "unavailable"))
            lines.append(f"Review /plugins doctor {key}, /plugins versions {key} and /plugins rollbacks {key}.")
        else:
            lines.append(f"/plugins manage detail {key}")
    if len(names) > _LIMIT:
        lines.append(f"{len(names) - _LIMIT} more omitted. Use /plugins manage detail ID.")
    if not names:
        lines.append("No plugin IDs observed.")
    lines.extend((
        "Updates and rollback affect future Sessions. Running Sessions keep their selection. "
        "Rollback requires a retained release and current admission.",
        "Review /plugins check-updates for local folders. Use /plugins explain OPERATION_ID before repair.",
    ))
    return "\n".join(lines)
