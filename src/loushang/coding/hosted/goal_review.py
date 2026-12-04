"""Compatibility entry points for the original Coding task review."""

from __future__ import annotations

import asyncio as asyncio
from hashlib import sha256 as sha256
from hmac import compare_digest as compare_digest
from typing import TYPE_CHECKING

from loushang.apphost.integrations._goal_commands import (
    summarize_review as _summarize_review,
)
from loushang.appserver.execution.model import (
    InteractiveGoalReviewSubmissionV1,
    InteractiveGoalReviewV1,
)
from loushang.harnesswork.integrations.goal_run import submit_goal_review

if TYPE_CHECKING:
    from loushang.coding.adapters.interactive_goal import InteractiveGoal


async def summarize_review(owner: InteractiveGoal, goal_id: str) -> InteractiveGoalReviewV1:
    return await _summarize_review(owner, goal_id)


async def execute_review(owner: InteractiveGoal, command: InteractiveGoalReviewSubmissionV1) -> None:
    await submit_goal_review(owner, command)
