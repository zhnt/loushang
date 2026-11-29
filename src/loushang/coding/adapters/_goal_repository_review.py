"""Private review encoding and Work binding, owned by the repository adapter."""

from __future__ import annotations

from uuid import uuid4

from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.goal.tasks import TrustedReviewRecord
from loushang.harnesswork.integrations.session_goal import (
    SnapshotReviewWork,
    prepare_goal_review_work,
)

from ._goal_planning_work import publish_report

_RECORD = TrustedReviewRecord(
    requirements=frozenset(f"RC-0{i}" for i in range(1, 7)),
    approval_coverage=frozenset({"RC-05", "RC-06"}),
)
validate_review = _RECORD.validate
review_value = _RECORD.value
review_value_from_response = _RECORD.value_from_response
review_fingerprint = _RECORD.fingerprint
is_review_replay = _RECORD.is_replay
require_unreviewed = _RECORD.require_unreviewed


def review_candidate(policy, basis, value):
    snapshot = policy._current_inputs(basis)[0]
    identity = value["identity"]
    if (
        snapshot != identity["inventory"]
        or identity["goal_id"] != basis.goal.id
        or identity["revision"] != basis.goal.revision
        or identity["epoch"] != basis.goal.epoch
    ):
        raise GoalError("review basis changed")
    op_id = "goal-review-" + uuid4().hex
    return prepare_goal_review_work(
        basis, prepared=policy.prepared, operation_id=op_id,
        operation_kind="ReportRepositoryReview", domain="coding", plan_id="review:" + op_id,
        executor=ReviewWork(policy, value),
        source={
            "phase": "review",
            "basis": basis.identity,
            "inventory": snapshot,
            "review_id": value["review_id"],
            "review_sha256": review_fingerprint(value),
        },
    )


class ReviewWork(SnapshotReviewWork):
    _record = _RECORD
    _scope_label = "repository"
    _report_role = "repository_review"

    def _snapshot(self):
        return self.policy.task.snapshot()

    def _publish_report(self, operation, context, value, *, role):
        publish_report(self.policy.blobs, operation, context, value, role=role)
