from __future__ import annotations

from loushang.harnesstui.testing.performance import (
    build_synthetic_long_transcript_records,
)
from loushang.harnesstui.testing.scenarios.transcript import (
    TranscriptScenarioFixtures,
    transcript_scenarios,
)
from loushang.tui.transcript import (
    DisplayRecord,
    ToolExecutionRecord,
)
from tests.coding.tui_support.scenario_binding import (
    CODING_SCENARIO_FACTORY,
    CODING_SCENARIO_FRAME_CONTRACTS,
)


def _coding_long_transcript_records() -> tuple[DisplayRecord, ...]:
    return build_synthetic_long_transcript_records(
        turns=40,
        tail_tool_output_lines=300,
    )


def _coding_tool_output_records() -> tuple[DisplayRecord, ...]:
    return (
        ToolExecutionRecord(
            name="bash pytest tests/coding -q",
            state="completed",
            elapsed_seconds=0.6,
            output="\n".join(f"line {index}" for index in range(1, 13)),
        ),
    )


_CODING_TRANSCRIPT_FIXTURES = TranscriptScenarioFixtures(
    long_transcript_records=_coding_long_transcript_records,
    tool_output_records=_coding_tool_output_records,
    long_transcript_anchor="›",
    tool_preview_visible=(
        "  └ line 1",
        "    line 2",
        "    line 3",
        "    … +6 lines (ctrl + t to view transcript)",
        "    line 10",
        "    line 11",
        "    line 12",
    ),
    tool_preview_hidden=("    line 4", "    line 9"),
)


_NEUTRAL_TRANSCRIPT_SCENARIOS = transcript_scenarios(
    CODING_SCENARIO_FACTORY,
    CODING_SCENARIO_FRAME_CONTRACTS,
    fixtures=_CODING_TRANSCRIPT_FIXTURES,
)

TRANSCRIPT_SCENARIOS = _NEUTRAL_TRANSCRIPT_SCENARIOS


__all__ = ["TRANSCRIPT_SCENARIOS"]
