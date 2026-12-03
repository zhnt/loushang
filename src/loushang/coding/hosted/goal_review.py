"""Bounded user-facing projection of the original Coding task review basis."""

from __future__ import annotations

import asyncio as asyncio
import json
from collections.abc import Mapping
from hashlib import sha256 as sha256
from hmac import compare_digest as compare_digest
from typing import TYPE_CHECKING

from loushang.appserver.execution.model import (
    InteractiveGoalReviewSubmissionV1,
    InteractiveGoalReviewV1,
    is_review_path,
)
from loushang.harnesswork.goal import GoalError
from loushang.harnesswork.goal.tasks import changed_review_paths, review_identity_digest
from loushang.harnesswork.integrations.goal_run import submit_goal_review

if TYPE_CHECKING:
    from loushang.coding.adapters.interactive_goal import InteractiveGoal


def _digest(identity: str) -> str:
    return review_identity_digest(identity)


async def summarize_review(owner: InteractiveGoal, goal_id: str) -> InteractiveGoalReviewV1:
    identity = await owner.review_basis(goal_id)
    snapshot = json.loads(identity)["inventory"]
    state = owner.controller.query(goal_id)
    initial = state.metadata["initial_inventory"]
    if not isinstance(initial, Mapping):
        raise GoalError("Goal creation inventory unavailable")
    changed = changed_review_paths(snapshot.keys() | initial.keys(), snapshot, initial)
    names = tuple(path for path in changed if is_review_path(path))[:100]
    count, satisfied = owner.review_check_status(goal_id, snapshot)
    return InteractiveGoalReviewV1(
        goal_id, state.revision, state.epoch, _digest(identity), names,
        len(changed) != len(names), count, satisfied,
    )


async def execute_review(owner: InteractiveGoal, command: InteractiveGoalReviewSubmissionV1) -> None:
    await submit_goal_review(
        owner, command.goal_id, token=command.review_token,
        approved=command.decision == "accept", reason=command.reason,
    )
