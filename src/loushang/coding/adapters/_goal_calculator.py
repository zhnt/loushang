"""Coding's fixed calculator Goal requirements, inputs and repair Method."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import cast

from loushang.coding.adapters import _goal_driver as driver
from loushang.coding.adapters._verification_work import (
    inspect_verification,
    prepare_coding_python_verification,
)
from loushang.coding.adapters.harnesswork import _create_coding_turn_executor
from loushang.harness.artifacts import SessionBlobStore
from loushang.harness.workspace.git import observe_plain_workspace_inventory
from loushang.harnesswork.goal import (
    GoalBasis,
    GoalError,
    PolicyStop,
    Requirement,
    WorkCandidate,
)
from loushang.harnesswork.goal.records import canonical
from loushang.harnesswork.integrations.fixed_verification_goal import (
    FixedGoalVerificationProfile,
    FixedVerificationGoalPolicy,
    put_goal_input,
    read_goal_input,
)
from loushang.harnesswork.integrations.fixed_verification_goal import (
    GoalEvidenceUnavailable as GoalEvidenceUnavailable,
)
from loushang.harnesswork.integrations.session import (
    PreparedSessionWorkTurn,
    project_prepared_session_work_turns,
)
from loushang.harnesswork.ports import WorkExecutionBinding
from loushang.method.loader import MethodLoader
from loushang.method.runtime import (
    MethodDomainProfile,
    MethodDomainRequest,
    MethodDomainRuntime,
    MethodPolicy,
)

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


def _select_repair_method(root: Path) -> tuple[str, str]:
    methods = MethodLoader().discover_methods(root)
    selected = [m for m in methods if m.name == "goal-calculator-repair"]
    if len(selected) != 1 or selected[0].source_path is None:
        raise GoalError("explicit goal-calculator-repair Method required")
    method = selected[0]
    assert method.source_path is not None
    return method.id, Path(method.source_path).resolve().relative_to(root).as_posix()


class CalculatorPolicy(FixedVerificationGoalPolicy):
    policy_id = POLICY_ID
    _fixed_verification = FixedGoalVerificationProfile(
        requirements=REQUIREMENTS,
        source_name="calculator.py",
        tests_name="TESTS.json",
        inventory=inventory,
        select_method=_select_repair_method,
        input_budget_error="input bundle exceeds calculator profile",
        driver=driver,
        driver_path=lambda: Path(driver.__file__),
        put_input=put,
        prepare_python_verification=prepare_coding_python_verification,
        inspect_verification=inspect_verification,
    )

    def prepare_repair(self, basis: GoalBasis, snapshot, previous):
        """Bind the original Method after the caller has checked current failure evidence."""
        op_id, common = self._operation_inputs(basis, snapshot)
        request = (
            "Repair calculator.py using these actual current verification failures. "
            "Only calculator.py may change. Preserve exact function signatures. "
            "Use only parameter reads, bounded integer constants, +/-, comparisons, "
            "boolean conditions, if and return. No imports/calls/docstrings/annotations. "
            "Use read/edit/write tools only. Do not create files, change tests or Method.\n"
            + canonical(
                {
                    "requirements": [
                        {"id": r.id, "text": r.text} for r in basis.goal.requirements
                    ],
                    "revision": basis.goal.revision,
                    "epoch": basis.goal.epoch,
                    "evidence": previous,
                }
            )
        )
        prepared = MethodDomainRuntime(
            profile=MethodDomainProfile(domain="coding")
        ).prepare_turns(
            MethodDomainRequest(
                request,
                self.root,
                method_policy=MethodPolicy.explicit("goal-calculator-repair"),
            )
        )
        if not prepared or any(
            t.plan_mode != "fixed" or t.method_id != basis.goal.metadata["method_id"]
            for t in prepared
        ):
            return PolicyStop("unsupported Method or executor")
        if any(
            t.metadata.get("planned_constraint") or t.metadata.get("audit_policy")
            for t in prepared
        ):
            return PolicyStop(
                "Method constraint/audit execution is unsupported by this profile"
            )
        turns = project_prepared_session_work_turns(
            cast(Sequence[PreparedSessionWorkTurn], prepared),
            images=None,
            follow_up_messages=(),
        )
        operation, spec, executor = _create_coding_turn_executor(
            self.execution_session, turns=turns,
        ).prepare_submission(
            session_id=basis.header.session_id, operation_id=op_id,
            planned=True, source=self.transcript_source,
        )
        self.prepared[op_id] = WorkExecutionBinding(executor, executor)
        return WorkCandidate(basis, operation, spec, {**common, "phase": "repair"})


def initial_metadata(root: Path, blobs: SessionBlobStore) -> Mapping[str, object]:
    return CalculatorPolicy.capture_initial_metadata(root, blobs)
