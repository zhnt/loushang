"""Explicit CLI bridge to the installed offline Coding smoke command."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

from loushang.plugin.artifacts.wheels.validation import DataWheelFacts
from loushang.plugin.authoring.coding.project import ProjectError
from loushang.plugin.authoring.coding.verification import PRODUCT_STAGES, ProductFailure
from loushang.plugin.protocol.strict_json import StrictPluginJsonCodec

_FAILURES = {
    "product_install_refused": ("product_admission", ProductFailure(
        "productAdmission", "product_install_refused", "Check the package identity and Product admission policy.",
    )),
    "product_enable_refused": ("product_selection", ProductFailure(
        "productSelection", "product_enable_refused", "Check whether this plugin ID can be enabled.",
    )),
    "resource_not_selected": ("product_selection", ProductFailure(
        "productSelection", "resource_not_selected", "Check the resource name, frontmatter and name conflicts.",
    )),
    "resource_selection_unproven": ("product_selection", ProductFailure(
        "productSelection", "resource_selection_unproven", "Check the resource declaration and Markdown frontmatter.",
    )),
    "resource_use_unproven": ("product_use", ProductFailure(
        "productUse", "resource_use_unproven", "Check the Markdown body and Prompt argument expansion.",
    )),
}


def _observation(result: subprocess.CompletedProcess[bytes], digest: str, expected_items: list[list[str]] | None = None) -> ProductFailure | None:
    invalid = ProjectError("invalid_evidence", "Check the installed Coding smoke command and its version.")
    try:
        data = StrictPluginJsonCodec.decode_bytes(result.stdout)
    except ValueError as exc:
        raise invalid from exc
    if (
        not isinstance(data, dict) or data.get("workspace") != "disposable"
        or data.get("modelTransport") != "offline"
    ):
        raise invalid
    if (
        result.returncode == 1 and data.get("status") == "failed"
        and data.get("failedStage") == "artifact" and data.get("errorCode") == "wheel_capture_refused"
    ):
        raise ProjectError("wheel_capture_refused", "Check the temporary Wheel file and its permissions.")
    if data.get("artifactSha256") != digest:
        raise ProjectError("unverified_artifact", "The Product could not confirm the built Wheel digest.")
    states = tuple(data.get(step) for step in PRODUCT_STAGES)
    proven = 0
    if expected_items:
        observed = data.get("provenItems", [])
        if not isinstance(observed, list) or observed != expected_items[:len(observed)]:
            raise invalid
        proven = len(observed)
        if result.returncode == 0:
            if observed != expected_items:
                raise invalid
        elif proven == len(expected_items) or (proven and data.get("failedStage") != "product_use"):
            raise invalid
    if result.returncode == 0 and data.get("status") == "passed":
        if states == ("passed",) * 3 and "failedStage" not in data and "errorCode" not in data:
            return None
        raise invalid
    code = data.get("errorCode")
    if result.returncode != 1 or data.get("status") != "failed" or not isinstance(code, str):
        raise invalid
    if (
        code == "product_cutover_refused" and data.get("failedStage") == "workspace_setup"
        and states == ("not_checked",) * 3
    ):
        raise ProjectError("workspace_setup", "Check disposable workspace storage and Product setup.")
    if code not in _FAILURES:
        raise invalid
    stage, failure = _FAILURES[code]
    index = PRODUCT_STAGES.index(failure.stage)
    expected = ("passed",) * index + ("failed",) + ("not_checked",) * (2 - index)
    if data.get("failedStage") != stage or states != expected:
        raise invalid
    if expected_items and failure.stage == "productUse":
        kind, name = expected_items[proven]
        return replace(failure, proven=proven, hint=f"Check {kind} {name}. {failure.hint}")
    return failure


def check_disposable_product(wheel: Path, facts: DataWheelFacts) -> ProductFailure | None:
    if os.name != "posix":
        raise ProjectError("posix_required", "Run the disposable Coding check on POSIX.")
    scratch = str(wheel.parent)
    items = [[item.kind, item.name] for item in facts.resources]
    try:
        result = subprocess.run(
            [
                sys.executable, "-I", "-B", "-m", "loushang.coding.authoring.plugin_smoke",
                str(wheel), "--kind", facts.kind, "--plugin-id", facts.identity.plugin_id,
                "--resource-name", json.dumps(items) if items else facts.resource_name,
            ],
            cwd=scratch, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            env={**os.environ, "TMPDIR": scratch, "HOME": scratch, "LOUSHANG_HOME": str(wheel.parent / "home")},
            timeout=180, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ProjectError("smoke_timeout", "Check local resources and retry the offline smoke.") from exc
    except OSError as exc:
        raise ProjectError("smoke_unavailable", "Install Coding in the same Python environment.") from exc
    return _observation(result, facts.identity.digest, items)
