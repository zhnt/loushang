"""Read-only history checks and first-input values shared by resume callers."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from loushang.harness.transcript._resume_continuation import _ResumePlanRead

if TYPE_CHECKING:
    from loushang.harness.transcript._resume_continuation import _ResumeHistoryHeader


class _ActivationPlanSource(Protocol):
    @property
    def selected_leaf_id(self) -> str | None: ...
    @property
    def source_fingerprint(self) -> str: ...
    @property
    def source_content_digest(self) -> str: ...
    @property
    def selected_ancestry_digest(self) -> str | None: ...


class _DisplayedResumeHistory(_ActivationPlanSource, Protocol):
    @property
    def header_preview(self) -> _ResumeHistoryHeader: ...


class _ActivationSourcePlan(_ResumePlanRead, Protocol):
    @property
    def source_fingerprint(self) -> str: ...

    @property
    def source_content_digest(self) -> str: ...


def resume_plan_matches_history(
    plan: _ActivationSourcePlan, history: _ActivationPlanSource, *, session_id: str
) -> bool:
    return (
        plan.session_id == session_id
        and plan.selected_leaf_id == history.selected_leaf_id
        and plan.source_fingerprint == history.source_fingerprint
        and plan.source_content_digest == history.source_content_digest
        and plan.ancestry_digest == history.selected_ancestry_digest
    )


def require_first_resume_input_plan(
    plan: _ResumePlanRead, *, recovery_error: Callable[[str], RuntimeError],
) -> None:
    if plan.status != "needs_final_validation" or plan.ancestry_digest is None:
        raise recovery_error("input.plan_unavailable")


@dataclass(frozen=True, slots=True)
class ResumePluginEffectInputs:
    """Inputs read during the first-input admission, after the epoch is prepared."""

    history: object
    session_dir: Path
    settings_manager: object | None
    no_tools: object
