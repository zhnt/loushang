"""Coding bindings for the standard Agent transcript summary runtime."""

from __future__ import annotations

from loushang.coding.compaction.profiles import (
    CODING_BRANCH_SUMMARY_PROFILE,
    CODING_COMPACTION_SUMMARY_PROFILE,
    CODING_TURN_PREFIX_SUMMARY_PROFILE,
)
from loushang.harness.transcript.summarization import (
    STANDARD_WORKSPACE_SUMMARY_RESOURCE_OPERATIONS as CODING_SUMMARY_RESOURCE_OPERATION_PROFILE,
)
from loushang.harness.transcript.summarization import TranscriptSummaryRuntime

_SUMMARY_RUNTIME = TranscriptSummaryRuntime.for_workspace_tools(
    compaction_profile=CODING_COMPACTION_SUMMARY_PROFILE,
    turn_prefix_profile=CODING_TURN_PREFIX_SUMMARY_PROFILE,
    branch_profile=CODING_BRANCH_SUMMARY_PROFILE,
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
