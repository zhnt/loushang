"""Shared, bounded presentation of Session command snapshots."""

from __future__ import annotations

from collections.abc import Mapping


def _safe(value: object) -> str:
    return "".join(c for c in str(value) if c.isprintable())[:80]


def format_jobs(data: Mapping[str, object], *, active_only: bool = False) -> str:
    entries = data.get("commands")
    if not isinstance(entries, list):
        return "" if active_only else "Command observation unavailable"
    lines = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        status = _safe(entry.get("status"))
        waiting = " · awaiting other tools" if entry.get("batch_pending") is True else ""
        if active_only and not waiting and status not in {"running", "stopping"}:
            continue
        elapsed = _safe(entry.get("elapsed")) + "s"
        if entry.get("timeout") is not None:
            elapsed += "/" + _safe(entry["timeout"]) + "s"
        quiet = "no output" if entry.get("quiet") is None else f'quiet {_safe(entry["quiet"])}s'
        if active_only:
            return f"Shell {elapsed} · {quiet}{waiting} · /jobs"
        lines.append(
            f'{_safe(entry["id"])}  {_safe(entry.get("origin"))}  {status}  {elapsed}  {quiet}{waiting}'
            + (f'  exit {_safe(entry["exit_code"])}' if entry.get("exit_code") is not None else "")
        )
    if active_only:
        return ""
    if "tail" in data and lines:
        if data.get("gap"):
            lines.append("[Earlier output omitted]")
        lines.extend("".join(c for c in line if c.isprintable()) for line in str(data["tail"]).splitlines())
    if not lines:
        return "No workspace commands in this Session."
    return "\n".join([*lines, "", "/jobs output ID    /jobs stop ID"])


def local_jobs(session: object, args: str = "", *, active_only: bool = False) -> str:
    control = getattr(session, "command_jobs", None)
    if callable(control):
        try:
            return format_jobs(control(args), active_only=active_only)
        except (KeyError, ValueError, RuntimeError):
            pass
    return "" if active_only else "Command unavailable. Use /jobs, /jobs output ID or /jobs stop ID."
