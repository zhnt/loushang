"""Coding bindings for the standard Agent transcript summary runtime."""

from __future__ import annotations

from functools import partial

from loushang.coding.compaction.profiles import (
    CODING_BRANCH_SUMMARY_PROFILE,
    CODING_COMPACTION_SUMMARY_PROFILE,
    CODING_TURN_PREFIX_SUMMARY_PROFILE,
)
from loushang.harness.transcript.summarization import (
    SummaryResourceOperationDecorationProfile,
    TranscriptSummaryRuntime,
    decorate_summary_resource_operations,
)

CODING_SUMMARY_RESOURCE_OPERATION_PROFILE = (
    SummaryResourceOperationDecorationProfile(
        tool_operations={
            "read": "read",
            "write": "modified",
            "edit": "modified",
        },
        detail_keys={
            "read": "readFiles",
            "modified": "modifiedFiles",
        },
        tags={
            "read": "read-files",
            "modified": "modified-files",
        },
        excluded_by={"read": ("modified",)},
    )
)

_SUMMARY_RUNTIME = TranscriptSummaryRuntime(
    compaction_profile=CODING_COMPACTION_SUMMARY_PROFILE,
    turn_prefix_profile=CODING_TURN_PREFIX_SUMMARY_PROFILE,
    branch_profile=CODING_BRANCH_SUMMARY_PROFILE,
    decorate=partial(
        decorate_summary_resource_operations,
        profile=CODING_SUMMARY_RESOURCE_OPERATION_PROFILE,
    ),
)
coding_single_call_capacity_pressure = _SUMMARY_RUNTIME.single_call_capacity
execute_coding_compaction = _SUMMARY_RUNTIME.compact
execute_coding_branch_summary = _SUMMARY_RUNTIME.summarize_branch


__all__ = [
    "coding_single_call_capacity_pressure",
    "CODING_SUMMARY_RESOURCE_OPERATION_PROFILE",
    "execute_coding_branch_summary",
    "execute_coding_compaction",
]
