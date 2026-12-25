"""Local terminal grammar and evidence for Plugin management."""

from __future__ import annotations

import asyncio
import re
import shlex
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Literal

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

PackageChange = Callable[[Path, Literal["install", "update"], Path, Callable[[], None]], HostActionResult]
_HELP = (
    "/plugins list | status | info ID | versions ID\n"
    "/plugins install PATH.whl | update PATH.whl (local data Wheel, quote spaces)\n"
    "/plugins enable ID | disable ID | remove ID\n"
    "/plugins explain OPERATION_ID | repair OPERATION_ID | repair-package ACTION OPERATION_ID"
)
_LIMIT = 8


def _token(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._+:-]{0,255}", value):
        raise ValueError("Invalid terminal identifier")
    return value


def _count(value: object) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("Invalid count")
    return value


def _revision(value: object, plugin_id: str) -> str:
    ref = PluginPackageRevisionRefV1.from_dict(value)
    if ref.plugin_id != plugin_id:
        raise ValueError("Mismatched revision")
    version = "unknown" if ref.plugin_version is None else _token(ref.plugin_version)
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
        f"{plugin_id} · Desired r{revision} {_token(row['desiredState'])} · {_token(row['convergence'])}",
        f"Selected version: {'none' if selected is None else _revision(selected, plugin_id)}",
        "Unknown: " + (", ".join(map(_token, unknown)) or "none"),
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
                f"{_token(instance['state'])} · leases {_count(instance['openLeaseCount'])}"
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


async def dispatch_center(
    text: str, *,
    scope: Callable[[], tuple[object, Path]],
    require_scope: Callable[[object, Path], None],
    read: Callable[[object, Path, str], dict[str, object]],
    change: PackageChange | None,
) -> HostActionResult:
    words = text.split(maxsplit=2)
    if words[1:] == ["help"]:
        return HostActionResult(status_message=_HELP)
    try:
        _, action, operand = words
        if action not in ("install", "update", "info", "versions"):
            raise ValueError("Unknown plugin action")
        source = _source(operand) if action in ("install", "update") else None
        if source is None:
            _token(operand)
        elif change is None:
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

        def execute() -> HostActionResult:
            check()
            if source is not None and change is not None:
                return change(workspace, "install" if action == "install" else "update", workspace / source, check)
            projection = read(session, workspace, operand)
            return HostActionResult(status_message=_detail(projection, operand, versions=action == "versions"))

        result = await asyncio.to_thread(execute)
        check()
        return result
    except Exception:
        message = (
            "Package outcome unavailable. Check /plugins list in the original workspace before retrying."
            if source is not None else "Plugin details are unavailable."
        )
        return HostActionResult(error_message=message)


class TerminalPackageOutput:
    """Buffer one A2 result until the original Product has finished closing."""

    operation_id: str | None = None
    result: HostActionResult | None = None

    def started(self, operation_id: str) -> None:
        self.operation_id = _token(operation_id)

    def incomplete(self, stage: str = "unknown") -> HostActionResult:
        hint = f"/plugins explain {self.operation_id}" if self.operation_id else "/plugins list"
        return HostActionResult(error_message=f"Package change incomplete ({stage}). Check {hint} before retrying.")

    def unstarted(self, error: BaseException) -> None:
        self.result = HostActionResult(error_message="Package change refused before routing. Check the data Wheel and /plugins list.")

    def package_success(
        self, action: Literal["install", "update"], wheel: _AdmittedPackageWheel,
        record: PackageProductLifecycleRecordV1,
    ) -> None:
        if (
            record.operation_id != self.operation_id or record.action != action
            or record.lifecycle != "installed"
        ):
            raise ValueError("Mismatched package outcome")
        name = _token(wheel.plugin_id)
        verb = "Installed" if action == "install" else "Updated"
        enable = f"/plugins enable {name}\n" if action == "install" else ""
        self.result = HostActionResult(status_message=(
            f"{verb} {name} {_token(wheel.version)}.\n{enable}"
            "Reopen a saved conversation with --resume or start a new Session to use changes.\n"
            f"/plugins explain {self.operation_id}"
        ))

    def package_failure(
        self, operation_id: str, error_code: str, evidence: PackageChangeFailureEvidence,
    ) -> None:
        self.result = self.incomplete(_token(evidence.stage))
