from __future__ import annotations

from loushang.harness.context.summary import (
    BRANCH_SUMMARY_PROMPT,
    SPLIT_TURN_SUMMARIZATION_PROMPT,
    STANDARD_BRANCH_SUMMARY_SECTIONS,
    STANDARD_COMPACTION_SUMMARY_SECTIONS,
    STANDARD_SUMMARY_PLACEHOLDER_MARKERS,
    STANDARD_SUMMARY_RESOURCE_OPERATION_TAGS,
    STANDARD_TURN_PREFIX_SUMMARY_SECTIONS,
    SUMMARIZATION_PROMPT,
    TURN_PREFIX_SUMMARIZATION_PROMPT,
    UPDATE_SUMMARIZATION_PROMPT,
    SummaryProfile,
)
from loushang.harness.transcript.summarization import TranscriptSummaryRuntime

SUMMARIZATION_SYSTEM_PROMPT = """You are a context summarization assistant. Your task is to read a conversation between a user and an AI coding assistant, then produce a structured summary following the exact format specified.

Do NOT continue the conversation. Do NOT respond to any questions in the conversation. ONLY output the structured summary."""

CODING_COMPACTION_SUMMARY_PROFILE = SummaryProfile(
    profile_id="coding.compaction",
    system_prompt=SUMMARIZATION_SYSTEM_PROMPT,
    prompts={
        "initial": SUMMARIZATION_PROMPT,
        "update": UPDATE_SUMMARIZATION_PROMPT,
        "split-turn-initial": SPLIT_TURN_SUMMARIZATION_PROMPT,
        "split-turn-update": SPLIT_TURN_SUMMARIZATION_PROMPT,
    },
    sections=STANDARD_COMPACTION_SUMMARY_SECTIONS,
    placeholder_markers=STANDARD_SUMMARY_PLACEHOLDER_MARKERS,
    resource_operation_tags=STANDARD_SUMMARY_RESOURCE_OPERATION_TAGS,
)

CODING_BRANCH_SUMMARY_PROFILE = SummaryProfile(
    profile_id="coding.branch",
    system_prompt=SUMMARIZATION_SYSTEM_PROMPT,
    prompts={"branch": BRANCH_SUMMARY_PROMPT},
    sections=STANDARD_BRANCH_SUMMARY_SECTIONS,
    placeholder_markers=STANDARD_SUMMARY_PLACEHOLDER_MARKERS,
    resource_operation_tags=STANDARD_SUMMARY_RESOURCE_OPERATION_TAGS,
)

CODING_TURN_PREFIX_SUMMARY_PROFILE = SummaryProfile(
    profile_id="coding.turn-prefix",
    system_prompt=SUMMARIZATION_SYSTEM_PROMPT,
    prompts={"turn-prefix": TURN_PREFIX_SUMMARIZATION_PROMPT},
    sections=STANDARD_TURN_PREFIX_SUMMARY_SECTIONS,
    placeholder_markers=STANDARD_SUMMARY_PLACEHOLDER_MARKERS,
)


_CODING_SUMMARY_RUNTIME = TranscriptSummaryRuntime.for_workspace_tools(
    compaction_profile=CODING_COMPACTION_SUMMARY_PROFILE,
    turn_prefix_profile=CODING_TURN_PREFIX_SUMMARY_PROFILE,
    branch_profile=CODING_BRANCH_SUMMARY_PROFILE,
)


__all__ = [
    "BRANCH_SUMMARY_PROMPT",
    "CODING_BRANCH_SUMMARY_PROFILE",
    "CODING_COMPACTION_SUMMARY_PROFILE",
    "CODING_TURN_PREFIX_SUMMARY_PROFILE",
    "SUMMARIZATION_PROMPT",
    "SUMMARIZATION_SYSTEM_PROMPT",
    "SPLIT_TURN_SUMMARIZATION_PROMPT",
    "TURN_PREFIX_SUMMARIZATION_PROMPT",
    "UPDATE_SUMMARIZATION_PROMPT",
]
