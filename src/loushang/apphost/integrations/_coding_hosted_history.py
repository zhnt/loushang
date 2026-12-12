"""AppHost history readers and detached display for the retained Coding format."""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Generic, TypeVar

from loushang.apphost import SessionCandidateRefV1
from loushang.apphost.integrations._canonical_transcript_catalog import (
    CandidateT,
    RecordBindingT,
    _CanonicalHistoryCandidateBinding,
    _CanonicalResumeHistoryCatalog,
    _CanonicalResumeSource,
    _CanonicalTranscriptCandidateValidator,
    _CanonicalWritableCandidateBinding,
    _HostedHistoryReadPolicy,
)
from loushang.apphost.integrations._coding_hosted_identity import (
    _HOSTED_IDENTITY,
    CODING_HOSTED_COMPATIBILITY_ID,
    CodingHostedCatalogError,
    CodingHostedScopeV1,
    _Record,
)
from loushang.apphost.integrations._session_projection import (
    CodingHostedHistoryBindingV1,
)
from loushang.apphost.integrations.session_control import CodingHostedSessionBindingV1
from loushang.harness.runtime import ResolvedRuntimeProfile, RuntimeProfileBinding
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.session._coding_resume_history import (
    MAX_CODING_RESUME_HISTORY_BYTES,
    CodingResumeHeaderPreview,
    CodingResumeHistoryPreview,
    inspect_coding_resume_header,
    read_coding_resume_snapshot,
)
from loushang.harness.session._coding_resume_model_outcome import (
    CodingResumeModelOutcomeObservationV1,
    observe_coding_resume_model_outcome,
)
from loushang.harness.transcript import (
    AgentTranscriptSessionFactory,
    ProductTranscriptSession,
)
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
)

_HOSTED_HISTORY = _HostedHistoryReadPolicy(
    max_bytes=MAX_CODING_RESUME_HISTORY_BYTES,
    error=CodingHostedCatalogError,
    history_type=CodingResumeHistoryPreview,
    read_snapshot=read_coding_resume_snapshot,
    display=CodingHostedHistoryBindingV1,
)


class _CodingHostedHistoryCatalog(
    _CanonicalResumeHistoryCatalog[
        _Record, CandidateT, ResolvedRuntimeProfile, RuntimeProfileBinding,
        CodingResumeHeaderPreview, CodingResumeHistoryPreview,
        CodingHostedSessionBindingV1, RecordBindingT,
    ]
):
    """Preview and reopen history using AppHost's canonical transcript catalog."""

    _history_policy = _HOSTED_HISTORY
    _history_header = staticmethod(inspect_coding_resume_header)
    _hosted_identity = _HOSTED_IDENTITY
    _hosted_record_type = _Record
    _scope_type = CodingHostedScopeV1
    _catalog_candidate_limit = 256
    _catalog_discovery_budget = 32 * 1024 * 1024

    def __init__(
        self, scopes: tuple[CodingHostedScopeV1, ...], *, owned_transcripts: bool = False,
        store_state_root: Path | None = None, store_root_observed: threading.Event | None = None,
    ) -> None:
        self._initialize_catalog(
            scopes, owned_transcripts=owned_transcripts, store_state_root=store_state_root,
            store_root_observed=store_root_observed,
        )

    async def preview_resume_model_outcome(
        self, reference: SessionCandidateRefV1, query: CodingResumeInputLookupQueryV1,
        *, max_bytes: int, selected_leaf_id: str | None = None,
    ) -> CodingResumeModelOutcomeObservationV1:
        """Observe original model facts under the current catalog source fence.

        The caller owns current read authorization. A stale discovery reference
        is rejected; no cached display, Writer or executable Runtime is used.
        """

        return await self._preview_history_outcome(
            reference, query, query_type=CodingResumeInputLookupQueryV1,
            invalid_query="invalid Coding Resume outcome query", max_bytes=max_bytes,
            selected_leaf_id=selected_leaf_id, observe=observe_coding_resume_model_outcome,
        )


_ManagerT = TypeVar(
    "_ManagerT", bound=ProductTranscriptSession[ResolvedRuntimeProfile, RuntimeProfileBinding],
)


class CodingHostedCandidateBindingV1(
    _CanonicalWritableCandidateBinding[_Record, _ManagerT]
):
    """One already-open transcript; Product Session construction takes it once."""

    _candidate_error = CodingHostedCatalogError


@dataclass(slots=True)
class CodingHostedResumeSourceV1(
    _CanonicalResumeSource[_Record, CodingHostedHistoryBindingV1, CodingResumeHistoryPreview],
    Generic[_ManagerT],
):
    """Transferred read view plus the original catalog's Resume Writer owner."""

    record: _Record
    history_binding: CodingHostedHistoryBindingV1
    manager_type: type[_ManagerT]
    writer_factory: AgentTranscriptSessionFactory[
        ResolvedRuntimeProfile,
        RuntimeProfileBinding,
    ]
    _require_accepting: Callable[[], None] = field(repr=False)
    _closed: bool = False
    _history_policy = _HOSTED_HISTORY


class CodingHostedHistoryCandidateBindingV1(
    _CanonicalHistoryCandidateBinding[
        _Record, CodingHostedSessionBindingV1, _ManagerT,
        ResolvedRuntimeProfile, RuntimeProfileBinding,
        CodingHostedHistoryBindingV1, CodingResumeHistoryPreview, CodingHostedResumeSourceV1[_ManagerT],
    ]
):
    """Claimed display ownership, without transcript or runtime ownership."""

    _history_policy = _HOSTED_HISTORY
    _resume_source = staticmethod(CodingHostedResumeSourceV1)

    def __init__(
        self, record: _Record, binding: CodingHostedSessionBindingV1,
        require_accepting: Callable[[], None],
        *,
        manager_type: type[_ManagerT],
        writer_factory: AgentTranscriptSessionFactory[
            ResolvedRuntimeProfile,
            RuntimeProfileBinding,
        ],
    ) -> None:
        super().__init__(
            record, binding, require_accepting,
            manager_type=manager_type, writer_factory=writer_factory,
        )

    def take_binding(self) -> CodingHostedHistoryBindingV1:
        return super().take_binding()

    def take_resume_source(self) -> CodingHostedResumeSourceV1[_ManagerT]:
        return super().take_resume_source()


class CodingHostedCandidateValidatorV1(_CanonicalTranscriptCandidateValidator):
    _binding_types = (CodingHostedCandidateBindingV1, CodingHostedHistoryCandidateBindingV1)
    _compatibility_id = CODING_HOSTED_COMPATIBILITY_ID
    _candidate_error = CodingHostedCatalogError


_seen: set[int] = set()
for _value in (
    CodingHostedCandidateBindingV1,
    CodingHostedResumeSourceV1,
    CodingHostedHistoryCandidateBindingV1,
    CodingHostedCandidateValidatorV1,
):
    _restore_identity(_value, __name__, "loushang.coding.hosted_catalog", _seen)
