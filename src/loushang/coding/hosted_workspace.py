"""Coding's original type for an AppHost-owned logical Workspace."""

from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.workspace.hosted import HostedWorkspace


@compatibility_record
class CodingHostedWorkspace(HostedWorkspace):
    pass
