"""Read-only projection of a committed input on the displayed Session branch."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol, TypeVar

from loushang.harness.session._resume.admission import (
    _DisplayedResumeHistory as DisplayedResumeHistory,
)
from loushang.harness.transcript._resume_continuation import (
    _ResumeViewHistory,
    require_resume_history_extension,
)

if TYPE_CHECKING:
    from loushang.harness.session._resume_continuation import _ResumeContinuationSession
    from loushang.harness.transcript.types import AgentTranscriptRecord

_ViewT = TypeVar("_ViewT")


class SelectedResumeHistory(DisplayedResumeHistory, _ResumeViewHistory, Protocol):
    """History with the selected records needed to render a verified branch."""


class ObservedResumeInput(Protocol):
    """Identity of the input published on the original continuation."""

    @property
    def session(self) -> _ResumeContinuationSession[Any]: ...
    @property
    def attempt_id(self) -> str: ...
    @property
    def input_record_id(self) -> str: ...
    @property
    def input_lookup_query(self) -> object: ...


def project_committed_resume_history(
    continuation: ObservedResumeInput,
    *,
    target: Path,
    history: SelectedResumeHistory,
    input_changed: Callable[[], bool],
    project: Callable[[list[AgentTranscriptRecord]], _ViewT],
) -> _ViewT:
    """Keep proof verification and projection inside the original Writer scope."""
    return continuation.session._resume_transcript._project_committed_resume_history_view(
        continuation.attempt_id,
        continuation.input_record_id,
        target=target,
        history=history,
        input_changed=input_changed,
        project=project,
    )


__all__ = [
    "DisplayedResumeHistory",
    "ObservedResumeInput",
    "SelectedResumeHistory",
    "project_committed_resume_history",
    "require_resume_history_extension",
]
