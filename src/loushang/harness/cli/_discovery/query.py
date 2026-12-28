"""One bounded request over explicitly selected directories and Desired state."""

from __future__ import annotations

import os
import re
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path

from loushang.harness.cli._discovery.registry import directory
from loushang.harness.cli._plugin_diagnostics import InspectWheel, WheelCandidate
from loushang.harness.cli._plugin_selection import terminal_token
from loushang.harness.plugin_management import PluginPackageRevisionRefV1

_Version = tuple[int, ...]
_Baseline = tuple[str, PluginPackageRevisionRefV1 | None]


def _version(label: str) -> _Version:
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,2}", label):
        return ()
    parts = tuple(map(int, label.split(".")))
    return parts + (0,) * (3 - len(parts))


def _index(snapshot: dict[str, object]) -> dict[str, _Baseline]:
    rows = snapshot.get("installations")
    if type(snapshot.get("projectionVersion")) is not int or snapshot["projectionVersion"] != 1 or not isinstance(rows, list):
        raise ValueError("Unsupported management snapshot")
    result: dict[str, _Baseline] = {}
    for row in rows:
        key = terminal_token(row["installationKey"]["pluginId"])
        selected = row["selectedPackageRevision"]
        ref = PluginPackageRevisionRefV1.from_dict(selected) if selected is not None else None
        if key in result or (ref and ref.plugin_id != key):
            raise ValueError("Ambiguous installation")
        result[key] = terminal_token(row["desiredState"]), ref
    return result


def _compare(candidate: WheelCandidate, baseline: _Baseline | None) -> str:
    if baseline is None:
        return "new"
    state, ref = baseline
    if state == "absent":
        return "removed"
    if not ref or not ref.plugin_version:
        return f"{state} version unknown"
    label = terminal_token(ref.plugin_version)
    old, new = _version(label), _version(candidate.version)
    prefix = f"{state} {label} · "
    if not old or not new:
        return prefix + "order unknown"
    if new != old:
        return prefix + ("newer" if new > old else "older")
    comparison = "matching digest" if candidate.digest == ref.package_content_digest else "different digest, possible replacement"
    return prefix + "same version, " + comparison + " (fenced local Wheel only, otherwise content unknown)"


def browse(sources: dict[str, Path], inspect: InspectWheel, read: Callable[[], dict[str, object]]) -> str:
    lines = ["Local candidates · publisher, admission and Session use unverified"]
    observed: dict[tuple[int, int], str] = {}
    candidates: list[tuple[str, str, WheelCandidate]] = []
    count = 0
    incomplete = not sources
    for key, root in sources.items():
        lines.append(f"{key} = {root}")
        try:
            before = directory(root)
            identity = before.st_dev, before.st_ino
            if identity in observed:
                lines.append(f"Alias of {observed[identity]}")
                continue
            observed[identity] = key
            with os.scandir(root) as entries:
                for index, entry in enumerate(entries):
                    if index >= 512:
                        lines.append("Directory limit reached")
                        incomplete = True
                        break
                    if not entry.name.endswith(".whl"):
                        continue
                    if count >= 64:
                        lines.append("Wheel limit reached")
                        incomplete = True
                        break
                    count += 1
                    item = inspect(root / entry.name)
                    if item is None or not entry.name.isprintable():
                        lines.append("Invalid or unreadable Wheel skipped")
                        incomplete = True
                        continue
                    candidates.append((key, entry.name, item))
            after = directory(root)
            if (before.st_dev, before.st_ino, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_dev, after.st_ino, after.st_mtime_ns, after.st_ctime_ns
            ):
                lines.append("Directory changed")
                incomplete = True
        except (OSError, ValueError):
            lines.append("Source unavailable or invalid")
            incomplete = True
    return render(lines, candidates, incomplete, read, "Select explicitly with /plugins apply install|update PATH.whl SHA256")


def render(
    lines: list[str], candidates: list[tuple[str, str, WheelCandidate]], incomplete: bool,
    read: Callable[[], dict[str, object]], guide: str, statuses: dict[str, str] | None = None,
) -> str:
    origins: dict[str, set[str]] = defaultdict(set)
    variants: dict[tuple[str, _Version], set[str]] = defaultdict(set)
    for key, _, item in candidates:
        origins[item.plugin_id].add(key)
        variants[item.plugin_id, _version(item.version)].add(item.digest)
    installed = _index(read()) if candidates else {}
    for key, filename, item in sorted(candidates, key=lambda row: row[:2]):
        comparison = _compare(item, installed.get(item.plugin_id))
        incomplete |= "version unknown" in comparison or "order unknown" in comparison
        if len(origins[item.plugin_id]) > 1:
            comparison += " · multiple sources"
        if len(variants[item.plugin_id, _version(item.version)]) > 1:
            comparison += " · CONFLICT: same version, different archives"
        if statuses is not None:
            comparison += " · " + statuses[item.digest]
        resources = item.resources or ((item.kind, item.contribution_id, item.label),)
        names = ", ".join(f"{kind} {label} ({identity})" for kind, identity, label in resources)
        lines.append(f"{key} / {filename} · {item.plugin_id} {item.version} · {comparison}\n"
                     f"{names} · SHA256 {item.digest}")
    if not candidates:
        lines.append("No candidates observed")
    if incomplete:
        lines.append("Incomplete results. Check sources and retry.")
    lines.append(guide)
    return "\n".join(lines)
