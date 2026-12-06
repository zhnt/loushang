"""Trusted server configuration, not a client task-upload API."""

from __future__ import annotations

import inspect
import sys
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from loushang.apphost.integrations._foreground_launch import (
    validate_foreground_goal_deadline,
)
from loushang.coding.adapters._goal_repository import (
    RepositoryDomain,
    RepositoryProfile,
)
from loushang.coding.adapters._goal_repository_hosted_task import HostedRepositoryTask
from loushang.coding.hosted._goal_config import CodingHostedGoalV1


@dataclass(frozen=True, slots=True)
class CodingHostedRepositoryGoalV1(CodingHostedGoalV1):
    """Reviewer is trusted bounded async pure assessment: no I/O or owned resources.

    It receives isolated JSON values and returns decision/reason/coverage/findings.
    Normal return, exception and completed cancellation leave no retained effects.
    This is a host code contract, not a sandbox for an untrusted callback.
    """

    manifest: Path = Path()
    expected_sha256: str = ""
    reviewer_id: str = ""
    reviewer: Callable[[Mapping], Awaitable[dict]] | None = None
    max_advances: int = 6
    closeout_reserve_seconds: float = 0.0

    def _validate_deadline(self) -> None:
        validate_foreground_goal_deadline(
            self.deadline_seconds, closeout_reserve=self.closeout_reserve_seconds,
        )

    def __post_init__(self):
        super(CodingHostedRepositoryGoalV1, self).__post_init__()
        if (
            self.max_advances > 6
            or not self.reviewer_id.strip()
            or not inspect.iscoroutinefunction(self.reviewer)
        ):
            raise ValueError("bounded async reviewer and at most six commands required")
        if not isinstance(self.manifest, Path) or not self.manifest.is_absolute():
            raise ValueError("explicit manifest required")

    def prepare(self, launch):
        self.validate_roots(launch)
        task = HostedRepositoryTask(self.manifest, self.expected_sha256)
        task.require_hosted_environment(
            workspace=self.workspace, data_root=self.data_root,
            application_root=launch.application_root,
            session_roots=tuple(scope.session_dir for scope in launch.scopes),
            interpreter=sys.executable,
        )
        repair_turn = RepositoryDomain.prepare_repair_turn(
            task.path, task.root, lambda: "Validate protected Method"
        )
        if repair_turn is None:
            raise ValueError("hosted repository requires the single repair Method")
        return RepositoryProfile(task)
