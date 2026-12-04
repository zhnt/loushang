"""Product bindings for the finite model-planning calculator profile."""

from __future__ import annotations

from loushang.harnesswork.integrations.fixed_verification_goal import (
    read_calculator_inspection,
)
from loushang.harnesswork.integrations.planning import (
    FixedVerificationBatchPlanningPolicy,
)

from ._goal_calculator import CalculatorPolicy
from ._goal_planning_shared import BatchPlanningPolicy
from ._goal_planning_shared import planning_prompt as planning_prompt
from ._goal_planning_work import publish_report
from ._goal_proposal import LIMITS, POLICY_ID
from ._goal_proposal import planning_instructions as planning_instructions


class ModelPlanningPolicy(FixedVerificationBatchPlanningPolicy, BatchPlanningPolicy, CalculatorPolicy):
    policy_id = POLICY_ID
    _observations = BatchPlanningPolicy._project_observations
    _fixed_planning_limits = LIMITS
    _fixed_planning_repair_steps = ("inspect", "repair")
    _fixed_planning_method_error = "model planning requires the supported inspect/repair Method"
    _fixed_inspection_operation = "InspectGoalCalculator"
    _fixed_inspection_domain = "coding"
    _fixed_inspection_role = "goal_inspection_report"
    _fixed_inspection_stale = "inspection inputs changed after admission"
    _read_fixed_inspection = staticmethod(read_calculator_inspection)
    _publish_fixed_inspection = staticmethod(publish_report)

    def __init__(self, *, allowance, tool_policy, history, **kwargs):
        super().__init__(**kwargs)
        self.allowance, self.tool_policy, self.history = allowance, tool_policy, history
