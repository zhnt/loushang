from __future__ import annotations

from collections.abc import Callable as Callable
from functools import partial
from pathlib import Path as Path  # record annotation

from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.authorization import (
    EffectiveExecutionProfile as EffectiveExecutionProfile,
)
from loushang.harness.authorization import (
    ExecutionProfileProvider as ExecutionProfileProvider,
)
from loushang.harness.authorization.execution_profile import WorkspaceExecutionSelection
from loushang.harness.permissions import (
    PermissionProfileSnapshot,  # noqa: F401 (record annotation)
)
from loushang.harness.sandbox.authorization import WorkspaceSandboxScopePolicy
from loushang.harness.sandbox.authorization import (
    host_execution_profile as coding_host_execution_profile,
)
from loushang.harness.sandbox.authorization import (
    workspace_execution_profile as coding_workspace_execution_profile,
)
from loushang.harness.sandbox.runtime import bind_workspace_sandbox_runtime
from loushang.harness.workspace.git import (
    attached_process_read_roots,
    git_workspace_access_roots,
)


@compatibility_record
class CodingExecutionAuthority(WorkspaceExecutionSelection):
    """Live user selection within immutable Product and delegated ceilings."""

    _process_read_roots = staticmethod(attached_process_read_roots)


@compatibility_record
class CodingSandboxScopePolicy(WorkspaceSandboxScopePolicy):
    """Derive one usable process scope from a Coding session workspace."""

    _workspace_roots = staticmethod(git_workspace_access_roots)
    _product_label = "Coding"


bind_coding_sandbox_runtime = partial(bind_workspace_sandbox_runtime, CodingSandboxScopePolicy)


__all__ = [
    "CodingSandboxScopePolicy",
    "CodingExecutionAuthority",
    "bind_coding_sandbox_runtime",
    "coding_workspace_execution_profile",
    "coding_host_execution_profile",
]
