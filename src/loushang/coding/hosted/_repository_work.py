"""Repository evidence for a trusted review of current verification."""

from __future__ import annotations

from loushang.harnesswork.integrations.session_goal import (
    _RepositoryGoalLifetime,
)


def review_material(owner, goal_id):
    return _RepositoryGoalLifetime.capture_review_request(owner, goal_id)
