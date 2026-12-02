"""Private review encoding and Work binding, owned by the repository adapter."""

from __future__ import annotations

from uuid import uuid4

from loushang.harnesswork.goal.tasks import TrustedReviewRecord
from loushang.harnesswork.integrations.session_goal import (
    SnapshotReviewWork,
    prepare_goal_report_work,
)
from loushang.harnesswork.ports import WorkExecutionBinding

from ._goal_planning_work import publish_report

REPOSITORY_REVIEW = TrustedReviewRecord(
    requirements=frozenset(f"RC-0{i}" for i in range(1, 7)),
    approval_coverage=frozenset({"RC-05", "RC-06"}),
)


def review_candidate(policy, basis, value):
    inventory = policy._current_inputs(basis)[0]
    REPOSITORY_REVIEW.require_work_basis(basis, value, inventory)
    op_id = "goal-review-" + uuid4().hex
    executor = ReviewWork(policy, value)
    return prepare_goal_report_work(
        basis, prepared=policy.prepared, operation_id=op_id,
        operation_kind="ReportRepositoryReview", domain="coding", plan_id="review:" + op_id,
        step_id="review", binding=WorkExecutionBinding(executor, cancellation=executor),
        source=REPOSITORY_REVIEW.work_source(basis, value, inventory),
    )


class ReviewWork(SnapshotReviewWork):
    _record = REPOSITORY_REVIEW
    _scope_label = "repository"
    _report_role = "repository_review"

    def _snapshot(self):
        return self.policy.task.snapshot()

    def _publish_report(self, operation, context, value, *, role):
        publish_report(self.policy.blobs, operation, context, value, role=role)
