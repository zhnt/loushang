"""Local terminal grammar and evidence for Plugin management."""

from __future__ import annotations

import asyncio
import shlex
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from loushang.harness.cli import _discovery
from loushang.harness.cli._discovery.contracts import BindProject, PinnedChange
from loushang.harness.cli._plugin_diagnostics import (
    InspectWheel,
    describe,
    doctor,
    inspect_report,
)
from loushang.harness.cli._plugin_selection import (
    RELOAD_HINT,
    compare_plugins,
    read_pins,
    terminal_token,
)
from loushang.harness.cli.plugin_listing import PluginBrowser, PluginComparison
from loushang.harness.host.types import HostActionResult
from loushang.harness.plugin_management import PluginPackageRevisionRefV1
from loushang.harness.workspace.paths import (
    assert_workspace_directory_identity,
    read_workspace_directory_identity,
)

if TYPE_CHECKING:
    from loushang.harness.cli.package_lifecycle import _AdmittedPackageWheel
    from loushang.harness.package_product._application_runtime import (
        PackageChangeFailureEvidence,
    )
    from loushang.harness.resources.packages.product_contract import (
        PackageProductLifecycleRecordV1,
    )

Recovery = Callable[[Path, str, str | None, Callable[[], None]], HostActionResult]
PackageChange = Callable[[Path, Literal["install", "update"], Path, Callable[[], None]], HostActionResult]
_HELP = (
    "/plugins doctor [ID] | inspect PATH.whl (read-only Skill or Prompt check)\n"
    "/plugins manage · browse selections and prepare a command\n"
    "/plugins list | status | info ID | versions ID\n"
    "/plugins install PATH.whl | update PATH.whl (local data Wheel, quote spaces)\n"
    "/plugins enable ID | disable ID | remove ID\n"
    "/plugins explain OPERATION_ID | repair OPERATION_ID | repair-package ACTION OPERATION_ID"
)
_LIMIT = 8


def _count(value: object) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("Invalid count")
    return value


def _revision(value: object, plugin_id: str) -> str:
    ref = PluginPackageRevisionRefV1.from_dict(value)
    if ref.plugin_id != plugin_id:
        raise ValueError("Mismatched revision")
    version = "unknown" if ref.plugin_version is None else terminal_token(ref.plugin_version)
    return f"{version} (sha256 {ref.package_content_digest})"


def _detail(document: dict[str, object], plugin_id: str, *, versions: bool) -> str:
    owners = document.get("ownerRevisions")
    rows = document.get("installations")
    if _count(document.get("projectionVersion")) != 1 or not isinstance(owners, dict) or not isinstance(rows, list):
        raise ValueError("Unsupported projection")
    revision = _count(owners["desiredState"])
    matches = [row for row in rows if row["installationKey"]["pluginId"] == plugin_id]
    if not matches:
        return f"No installation found for {plugin_id}. See /plugins list."
    row, = matches
    selected = row["selectedPackageRevision"]
    unknown = row["unknownDimensions"]
    if not isinstance(unknown, list):
        raise ValueError("Invalid dimensions")
    lines = [
        f"{plugin_id} · Desired r{revision} {terminal_token(row['desiredState'])} · {terminal_token(row['convergence'])}",
        f"Selected version: {'none' if selected is None else _revision(selected, plugin_id)}",
        "Unknown: " + (", ".join(map(terminal_token, unknown)) or "none"),
    ]
    if versions:
        instances = row["instances"]
        if not isinstance(instances, list):
            raise ValueError("Invalid instances")
        if not instances and "instances" in unknown:
            lines.append("Observed instances: unknown")
        else:
            lines.append(f"Observed instances: {len(instances)}")
        for instance in instances[:_LIMIT]:
            if instance["instanceRevisionRef"]["pluginId"] != plugin_id:
                raise ValueError("Mismatched instance")
            lines.append(
                f"{_revision(instance['packageRevision'], plugin_id)} "
                f"{terminal_token(instance['state'])} · leases {_count(instance['openLeaseCount'])}"
            )
        if len(instances) > _LIMIT:
            lines.append(f"{len(instances) - _LIMIT} more instances omitted")
        lines.append("Running Sessions keep their versions. See /plugins status.")
    else:
        lines.append(f"See /plugins versions {plugin_id} or /plugins status.")
    return "\n".join(lines)


def _source(operand: str) -> Path:
    if not operand.isprintable() or "\\" in operand:
        raise ValueError("Invalid path")
    raw, = shlex.split(operand)
    path = Path(raw)
    if (
        raw.startswith(("-", "~", "//")) or ":" in raw or ".." in path.parts
        or path.suffix != ".whl" or not raw.endswith(".whl")
    ):
        raise ValueError("Expected a local Wheel")
    return path


def _selection_text(
    comparisons: tuple[PluginComparison, ...], *, detail: bool = False,
) -> str:
    if not comparisons:
        return ""
    lines = [
        f"{item.plugin_id} · {item.summary}" for item in comparisons
    ]
    if detail:
        lines.append(comparisons[0].explanation)
    if any(item.needs_reload for item in comparisons):
        lines.append(RELOAD_HINT)
    return "\n" + "\n".join(lines)


async def dispatch_center(
    text: str, *,
    scope: Callable[[], tuple[object, Path]],
    require_scope: Callable[[object, Path], None],
    read: Callable[[object, Path, str | None], dict[str, object]],
    render_list: Callable[[dict[str, object]], str],
    change: PackageChange | None,
    present: PluginBrowser | None,
    inspect_wheel: InspectWheel | None = None,
    pinned_change: PinnedChange | None = None,
    recovery: Recovery | None = None,
    bind_project: BindProject | None = None,
) -> HostActionResult:
    words = text.split(maxsplit=2)
    if words[1:] == ["help"]:
        help_text = _HELP + ("\n" + _discovery.HELP if pinned_change else "")
        if bind_project:
            help_text += "\n/plugins manage overview | manage detail ID (offline)"
            help_text += "\n/plugins project export local|remote NAME WHEEL... | project status | project plan | project sync SHA256"
        if recovery:
            help_text += "\n/plugins rollbacks ID | rollback ID TOKEN"
        return HostActionResult(status_message=help_text)
    try:
        token = None
        if len(words) == 3 and words[1] == "manage" and bind_project:
            match words[2].split():
                case ["overview"]:
                    action, operand = "team-view", ""
                case ["detail", key]:
                    action, operand = "team-view", terminal_token(key)
                case _:
                    raise ValueError("Invalid team view")
        elif len(words) >= 2 and words[1] in {"rollbacks", "rollback"}:
            if recovery is None:
                raise ValueError("No binding")
            _, action, args = words
            if action == "rollback":
                operand, token = args.split()
                terminal_token(token)
            else:
                operand = args
        elif len(words) >= 2 and words[1] in _discovery.ACTIONS:
            action, operand = words[1], ""
        elif words[1:] in (["list"], ["manage"], ["doctor"]):
            action, operand = words[1], ""
        else:
            _, action, operand = words
            if action not in ("install", "update", "info", "versions", "doctor", "inspect"):
                raise ValueError("Unknown plugin action")
        source = _source(operand) if action in ("install", "update", "inspect") else None
        if action == "inspect":
            if inspect_wheel is None:
                return HostActionResult(error_message="Local Wheel inspection is unavailable.")
        elif source is None and operand:
            terminal_token(operand)
        elif source is not None and change is None:
            return HostActionResult(error_message="Local Wheel changes are unavailable.")
    except ValueError:
        return HostActionResult(error_message=_HELP)

    try:
        session, workspace = scope()
        identity = read_workspace_directory_identity(workspace)
        if identity is None:
            raise RuntimeError("Missing workspace identity")

        def check() -> None:
            require_scope(session, workspace)
            assert_workspace_directory_identity(workspace, identity, changed=RuntimeError)

        pins = None
        if action in {"info", "doctor", "inspect", "team-view"}:
            pins = read_pins(session, diagnostics=True)
        elif action in {"list", "manage"}:
            pins = read_pins(session)

        def execute() -> HostActionResult | tuple[PluginComparison, ...]:
            check()
            if action == "team-view" and bind_project and inspect_wheel:
                from loushang.harness.cli._discovery.center import render

                return HostActionResult(status_message=render(
                    workspace, operand or None, pins,
                    lambda keys, policy: bind_project(workspace).read(
                        keys, policy, inspect=inspect_wheel if operand else None,
                    ),
                ))
            if action in {"rollback", "rollbacks"} and recovery is not None:
                return recovery(workspace, operand, token, check)
            if action in _discovery.ACTIONS:
                return _discovery.execute(text, workspace, check, inspect_wheel, pinned_change,
                                          lambda: read(session, workspace, None), bind_project)
            if action == "inspect":
                assert source is not None and inspect_wheel is not None
                candidate = inspect_wheel(workspace / source)
                if candidate is None:
                    return HostActionResult(error_message=(
                        "Inspection refused. Provide a readable, valid Skill or Prompt data Wheel "
                        "without dependencies or extras."
                    ))
                check()
                snapshot = read(session, workspace, candidate.plugin_id)
                return HostActionResult(status_message=inspect_report(candidate, snapshot, pins))
            if source is not None and change is not None:
                return change(workspace, "install" if action == "install" else "update", workspace / source, check)
            projection = read(session, workspace, operand or None)
            if action == "doctor":
                return HostActionResult(status_message=doctor(projection, pins, operand or None))
            if action in {"list", "manage"}:
                summary = render_list(projection)
                rows = compare_plugins(projection, pins)
                if action == "manage" and present is not None:
                    return rows
                guide = "\n" + _HELP if action == "manage" else ""
                if action == "manage" and bind_project:
                    guide += "\n/plugins manage overview | manage detail ID"
                return HostActionResult(status_message=summary + _selection_text(rows) + guide)
            details = _detail(projection, operand, versions=action == "versions")
            if action == "info":
                details += _selection_text(compare_plugins(projection, pins, only=operand), detail=True)
                details += "\n" + describe(pins, operand)
            return HostActionResult(status_message=details)

        result = await asyncio.to_thread(execute)
        check()
        if isinstance(result, tuple):
            if present is None:
                raise RuntimeError("Missing Plugin browser")
            present(result, check)
            return HostActionResult()
        return result
    except Exception:
        message = (
            "Package outcome unavailable. Check /plugins list in the original workspace before retrying."
            if action in {"install", "update", "apply", "rollback", "remote-apply"} else "Plugin details are unavailable."
        )
        if action == "project":
            message = "Project outcome unavailable. Check /plugins project status in the original workspace before retrying."
        if action in {"source-add", "source-remove"}:
            message = "Check /plugins sources in the original workspace before retrying."
        return HostActionResult(error_message=message)


class TerminalPackageOutput:
    """Buffer one A2 result until the original Product has finished closing."""

    def __init__(self, *, pinned: bool = False) -> None:
        self.pinned = pinned

    operation_id: str | None = None
    result: HostActionResult | None = None

    def started(self, operation_id: str) -> None:
        self.operation_id = terminal_token(operation_id)

    def incomplete(self, stage: str = "unknown") -> HostActionResult:
        hint = f"/plugins explain {self.operation_id}" if self.operation_id else "/plugins list"
        return HostActionResult(error_message=f"Package change incomplete ({stage}). Check {hint} before retrying.")

    def unstarted(self, error: BaseException) -> None:
        from loushang.harness.package_product.release_trust.statement import TrustError

        if isinstance(error, TrustError):
            self.result = HostActionResult(error_message=f"Release trust refused · {error}")
            return
        hint = "Recheck with /plugins browse and /plugins list." if self.pinned else "Check the data Wheel and /plugins list."
        self.result = HostActionResult(error_message=f"Package change refused before routing. {hint}")

    def package_success(
        self, action: Literal["install", "update"], wheel: _AdmittedPackageWheel,
        record: PackageProductLifecycleRecordV1,
    ) -> None:
        if (
            record.operation_id != self.operation_id or record.action != action
            or record.lifecycle != "installed"
        ):
            raise ValueError("Mismatched package outcome")
        name = terminal_token(wheel.plugin_id)
        verb = "Installed" if action == "install" else "Updated"
        enable = f"/plugins enable {name}\n" if action == "install" else ""
        self.result = HostActionResult(status_message=(
            f"{verb} {name} {terminal_token(wheel.version)}.\n{enable}"
            "For a saved conversation use /reload session when idle or reopen with --resume.\n"
            f"/plugins explain {self.operation_id}"
        ))

    def package_failure(
        self, operation_id: str, error_code: str, evidence: PackageChangeFailureEvidence,
    ) -> None:
        self.result = self.incomplete(terminal_token(evidence.stage))
