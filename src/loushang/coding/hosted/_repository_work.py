"""Repository evidence for a trusted review of current verification."""

from __future__ import annotations

from loushang.harnesswork.integrations.session_goal import (
    capture_workspace_review_material,
)


def review_material(owner, goal_id):
    identity, verification = owner._review_evidence(goal_id)
    return capture_workspace_review_material(
        identity, verification, read_task=lambda: owner._profile.task,
        maximum_bytes=4 * 1024 * 1024,
    )
