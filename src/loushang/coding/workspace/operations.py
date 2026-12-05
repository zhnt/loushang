"""Coding compatibility type for authorized workspace operations."""

from __future__ import annotations

from pathlib import Path as Path

from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.authorization import (
    EffectiveExecutionProfile,  # noqa: F401 (record annotation)
    ExecutionProfileProvider,  # noqa: F401 (record annotation)
)
from loushang.harness.workspace.operations import (
    ToolOperations,  # noqa: F401 (record annotation)
    WorkspaceOperationAdmission,
)


@compatibility_record
class CodingWorkspaceOperations(WorkspaceOperationAdmission):
    """Constrain filesystem operations to one admitted Coding workspace."""

    _profile_type_error = "Coding workspace operations require an EffectiveExecutionProfile"


__all__ = ["CodingWorkspaceOperations"]
