"""Pure comparison of exact requested releases with observed Product evidence."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.cli._discovery.project.documents import Target
from loushang.harness.cli._discovery.query import _version
from loushang.harness.cli._plugin_diagnostics import WheelCandidate
from loushang.harness.cli._plugin_selection import terminal_token
from loushang.harness.plugin_management import PluginPackageRevisionRefV1


@dataclass(frozen=True, slots=True)
class Current:
    state: str = "absent"
    ref: PluginPackageRevisionRefV1 | None = None
    trust: str = "missing"
    publisher: str | None = None
    refused: bool = False
    unsupported: bool = False

    @property
    def enabled(self) -> bool:
        return self.state == "installed_enabled"


@dataclass(frozen=True, slots=True)
class View:
    identity: tuple[str, ...]
    revision: int
    installed: dict[str, Current]
    signed: frozenset[str]
    retained: dict[str, tuple[str, str, str | None]]
    member: WheelCandidate | None = None


@dataclass(frozen=True, slots=True)
class Row:
    target: Target
    current: Current
    steps: tuple[str, ...] = ()
    blocked: str = ""

    @property
    def pending(self) -> bool:
        return any(step in ("install", "update") for step in self.steps)

    def render(self) -> str:
        item, current = self.target.item, self.current
        state = current.state
        if current.ref:
            state += f" {terminal_token(current.ref.plugin_version or 'unknown')} {current.ref.package_content_digest}"
        choice = "enabled" if self.target.enabled else "disabled"
        diff = "refused · " + self.blocked if self.blocked else " → ".join(self.steps) or "matching"
        return (
            f"{item.plugin_id} · project {item.version} {item.digest} {choice} · {self.target.source} "
            f"{self.target.name} · {self.target.publisher or 'unsigned local'}\n"
            f"Desired {state} · {current.trust} · {diff}"
        )


def compare(target: Target, view: View) -> Row:
    item = target.item
    current = view.installed.get(item.plugin_id, Current())
    ref = current.ref
    if current.unsupported:
        return Row(target, current, blocked="unsupported installed source")
    if target.publisher is None and item.plugin_id in view.signed:
        return Row(target, current, blocked="signed history requires proof")
    steps = []
    if current.enabled and not target.enabled:
        steps.append("disable")
    if ref is None:
        steps.append("install")
    elif (ref.plugin_version, ref.package_content_digest) == (item.version, item.digest):
        if current.refused or current.publisher != target.publisher:
            return Row(target, current, blocked="check publisher policy and proof")
    else:
        before, after = _version(ref.plugin_version or ""), _version(item.version)
        if not before or not after or after <= before:
            return Row(target, current, blocked="replacement or downgrade · check /plugins rollbacks " + item.plugin_id)
        steps.append("update")
    if target.enabled and not current.enabled:
        steps.append("enable")
    return Row(target, current, tuple(steps))


def verified(before: View, after: View, target: Target, action: str) -> bool:
    key = target.item.plugin_id
    old, new = before.installed[key], after.installed[key]
    if (after.identity != before.identity or after.revision != before.revision + 1
            or any(after.installed[k] != v for k, v in before.installed.items() if k != key)
            or new.enabled != (action == "enable" or (action == "update" and old.enabled))
            or new.ref is None or new.unsupported):
        return False
    if action in ("enable", "disable") and old.ref != new.ref:
        return False
    row = compare(target, after)
    return not row.blocked and (action == "disable" or not row.pending)
