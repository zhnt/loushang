"""Coding's fixed calculator Goal requirements, inputs and repair Method."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from loushang.coding.adapters._verification_work import (
    inspect_verification,
    prepare_coding_python_verification,
)
from loushang.coding.adapters.harnesswork import _create_coding_turn_executor
from loushang.coding.domain.app import CodingDomainApp
from loushang.harness.artifacts import SessionBlobStore
from loushang.harness.workspace.git import observe_plain_workspace_inventory
from loushang.harnesswork.goal import (
    GoalError,
    Requirement,
)
from loushang.harnesswork.integrations import _calculator_verifier as driver
from loushang.harnesswork.integrations.fixed_verification_goal import (
    FixedGoalVerificationProfile,
    FixedVerificationGoalPolicy,
    put_goal_input,
    read_goal_input,
)
from loushang.harnesswork.integrations.fixed_verification_goal import (
    GoalEvidenceUnavailable as GoalEvidenceUnavailable,
)
from loushang.method.loader import MethodLoader

POLICY_ID = "coding-calculator/v1"
read = read_goal_input
REQUIREMENTS = (
    Requirement(
        "R-SUB", "Return the exact integer difference for all agreed subtract cases."
    ),
    Requirement(
        "R-CLAMP",
        "Clamp to the nearest endpoint or retain the value for all agreed cases.",
    ),
    Requirement(
        "R-FILES",
        "Change only calculator.py; preserve all other project paths, types and bytes.",
    ),
)


def inventory(root: Path) -> dict[str, object]:
    """Complete bounded inventory, including directories; never follow links."""
    result = observe_plain_workspace_inventory(
        root, max_depth=16, max_entries=256, max_file_bytes=64 * 1024,
        max_bytes=1024 * 1024, limit_label="calculator profile", error_type=GoalError,
    )
    entry = result.get("calculator.py")
    if not isinstance(entry, dict) or entry.get("type") != "file":
        raise GoalError("calculator.py must be a regular file")
    return result



def check_inventory(root: Path, baseline: Mapping[str, object]) -> dict[str, object]:
    return CalculatorPolicy.check_inventory(root, baseline)



def put(blobs: SessionBlobStore, content: bytes, name: str) -> Mapping[str, object]:
    return put_goal_input(
        blobs, content, name, kind="coding-goal-input", source="coding-goal:trusted-input",
    )


class CalculatorPolicy(FixedVerificationGoalPolicy):
    policy_id = POLICY_ID
    _fixed_verification = FixedGoalVerificationProfile(
        requirements=REQUIREMENTS,
        source_name="calculator.py",
        tests_name="TESTS.json",
        inventory=inventory,
        method_name="goal-calculator-repair",
        discover_methods=lambda root: MethodLoader().discover_methods(root),
        prepare_method=lambda request, root, name: CodingDomainApp().prepare_selected_turns(
            request, root, name,
        ),
        repair_prompt=(
            "Repair calculator.py using these actual current verification failures. "
            "Only calculator.py may change. Preserve exact function signatures. "
            "Use only parameter reads, bounded integer constants, +/-, comparisons, "
            "boolean conditions, if and return. No imports/calls/docstrings/annotations. "
            "Use read/edit/write tools only. Do not create files, change tests or Method.\n"
        ),
        input_budget_error="input bundle exceeds calculator profile",
        driver=driver,
        driver_path=lambda: Path(driver.__file__),
        put_input=put,
        prepare_python_verification=prepare_coding_python_verification,
        inspect_verification=inspect_verification,
    )

    _create_fixed_repair_executor = staticmethod(_create_coding_turn_executor)


def initial_metadata(root: Path, blobs: SessionBlobStore) -> Mapping[str, object]:
    return CalculatorPolicy.capture_initial_metadata(root, blobs)
