"""Coding canonical Session owner for explicitly admitted hosted scopes.

Identity and create-idempotency facts live in the real transcript header, not
in a parallel Session index. Candidate tokens never supply filesystem paths.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.apphost import (
    ClaimedSessionCandidateV1,
    OpenedProductCandidateV1,
    SessionCandidateRefV1,
    SessionIdentityEnvelopeV1,
)
from loushang.apphost import SessionCandidateMode as SessionCandidateMode
from loushang.apphost import (
    SessionIdentityProjectionV1 as SessionIdentityProjectionV1,
)
from loushang.apphost.integrations._canonical_transcript_catalog import (
    _CanonicalHistoryCandidateBinding,
    _CanonicalResumeHistoryCatalog,
    _CanonicalResumeSource,
    _CanonicalTranscriptCandidate,
    _CanonicalWritableCandidateBinding,
    _HostedOwnedTranscript,
    open_canonical_transcript_candidate,
)
from loushang.apphost.integrations._coding_hosted_identity import (
    _HOSTED_IDENTITY,
    CODING_HOSTED_COMPATIBILITY_ID,
    CodingHostedCatalogError,
    CodingHostedScopeV1,
    _Record,
    _session_path,
)
from loushang.apphost.integrations._coding_hosted_identity import (
    _METADATA_KEY as _METADATA_KEY,
)
from loushang.apphost.integrations._coding_hosted_identity import (
    _hosted_session_path as _hosted_session_path,
)
from loushang.apphost.integrations._coding_hosted_identity import (
    _scope_fingerprint as _scope_fingerprint,
)
from loushang.appserver.protocol import (
    SessionIdentityV1 as SessionIdentityV1,
)
from loushang.appserver.protocol import (
    SessionScopeV1 as SessionScopeV1,
)
from loushang.coding.composition.plan import (
    CODING_TRANSCRIPT_RUNTIME as CODING_TRANSCRIPT_RUNTIME,
)
from loushang.coding.composition.provenance import composition_header_metadata
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.coding.hosted.service_adapter import CodingHostedSessionBindingV1
from loushang.coding.resume.history import (
    MAX_CODING_RESUME_HISTORY_BYTES,
    CodingResumeHeaderPreview,
    CodingResumeHistoryPreview,
    inspect_coding_resume_header,
    read_coding_resume_snapshot,
)
from loushang.coding.session.manager import (
    CODING_SESSION_TRANSCRIPT_FACTORY,
    SessionManager,
)
from loushang.harness.runtime import ResolvedRuntimeProfile, RuntimeProfileBinding
from loushang.harness.session._coding_resume_model_outcome import (
    CodingResumeModelOutcomeObservationV1,
    observe_coding_resume_model_outcome,
)
from loushang.harness.transcript import (
    AgentTranscriptSessionFactory,
)
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
)
from loushang.harness.transcript.jsonl_file import AgentTranscriptFileLayout
from loushang.harnesswork.integrations.goal_store import is_goal_journal_filename

if TYPE_CHECKING:
    from loushang.coding.hosted.session import CodingHostedHistoryBindingV1

_MAX_CANDIDATES = 256
_MAX_TRANSCRIPT_BYTES = MAX_CODING_RESUME_HISTORY_BYTES
_DISCOVERY_BYTES = 32 * 1024 * 1024

_HOSTED_FACTORY = CODING_SESSION_TRANSCRIPT_FACTORY._for_layout(
    session_file_factory=_session_path,
)


class _HostedTranscript(SessionManager):
    @classmethod
    def _session_factory(
        cls,
    ) -> AgentTranscriptSessionFactory[ResolvedRuntimeProfile, RuntimeProfileBinding]:
        return _HOSTED_FACTORY


class _OwnedHostedTranscript(_HostedOwnedTranscript, SessionManager):
    _hosted_catalog_error = CodingHostedCatalogError


def _hosted_history_display_type() -> type[CodingHostedHistoryBindingV1]:
    from loushang.coding.hosted.session import CodingHostedHistoryBindingV1

    return CodingHostedHistoryBindingV1


class CodingHostedCandidateBindingV1(
    _CanonicalWritableCandidateBinding[_Record, SessionManager]
):
    """One already-open transcript; Product Session construction takes it once."""

    _candidate_error = CodingHostedCatalogError


@dataclass(slots=True)
class CodingHostedResumeSourceV1(
    _CanonicalResumeSource[_Record, "CodingHostedHistoryBindingV1", CodingResumeHistoryPreview],
):
    """Transferred read view plus the original catalog's Resume Writer owner."""

    record: _Record
    history_binding: CodingHostedHistoryBindingV1
    manager_type: type[SessionManager]
    writer_factory: AgentTranscriptSessionFactory[
        ResolvedRuntimeProfile,
        RuntimeProfileBinding,
    ]
    _require_accepting: Callable[[], None] = field(repr=False)
    _closed: bool = False
    _candidate_error = CodingHostedCatalogError
    _history_type = CodingResumeHistoryPreview
    _history_read_limit = _MAX_TRANSCRIPT_BYTES
    _history_snapshot_reader = staticmethod(read_coding_resume_snapshot)
    _history_display_factory = staticmethod(_hosted_history_display_type)

    @property
    def history(self) -> CodingResumeHistoryPreview:
        return self._read_display_history()

    async def refresh_after_model_change(self, manager: SessionManager) -> None:
        """Refresh the detached view from the original Writer before releasing it."""
        await self._replace_history_after_writer_update(manager)


class CodingHostedHistoryCandidateBindingV1(
    _CanonicalHistoryCandidateBinding[
        _Record, CodingHostedSessionBindingV1, SessionManager,
        ResolvedRuntimeProfile, RuntimeProfileBinding,
    ]
):
    """Claimed display ownership, without transcript or runtime ownership."""

    _transcript_byte_budget = _MAX_TRANSCRIPT_BYTES

    def __init__(
        self, record: _Record, binding: CodingHostedSessionBindingV1,
        require_accepting: Callable[[], None],
        *,
        manager_type: type[SessionManager],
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
        return self._take_display(_hosted_history_display_type())

    def take_resume_source(self) -> CodingHostedResumeSourceV1:
        return self._take_resume_source(self.take_binding, CodingHostedResumeSourceV1)

    def _catalog_error_class(self) -> type[RuntimeError]:
        return CodingHostedCatalogError


_CodingHostedCandidateBinding = (
    CodingHostedCandidateBindingV1 | CodingHostedHistoryCandidateBindingV1
)


class CodingHostedCandidateValidatorV1:
    async def open_product_candidate(
        self,
        candidate: ClaimedSessionCandidateV1,
        envelope: SessionIdentityEnvelopeV1,
    ) -> OpenedProductCandidateV1:
        return open_canonical_transcript_candidate(
            candidate, envelope,
            binding_types=(CodingHostedCandidateBindingV1, CodingHostedHistoryCandidateBindingV1),
            compatibility_id=CODING_HOSTED_COMPATIBILITY_ID,
            error=CodingHostedCatalogError,
        )


class CodingHostedSessionCatalogV1(
    _CanonicalResumeHistoryCatalog[
        _Record, _CanonicalTranscriptCandidate[_Record, _CodingHostedCandidateBinding],
        ResolvedRuntimeProfile, RuntimeProfileBinding,
        CodingResumeHeaderPreview, CodingResumeHistoryPreview,
        CodingHostedSessionBindingV1, _CodingHostedCandidateBinding,
    ]
):
    """Canonical create/resume owner over exact injected transcript directories."""

    _hosted_identity = _HOSTED_IDENTITY
    _hosted_record_type = _Record
    _scope_type = CodingHostedScopeV1
    _legacy_transcript_factory = _HOSTED_FACTORY
    _legacy_transcript_type = _HostedTranscript
    _owned_transcript_type = _OwnedHostedTranscript
    _history_header = staticmethod(inspect_coding_resume_header)
    _history_display_factory = staticmethod(_hosted_history_display_type)
    _candidate_type = _CanonicalTranscriptCandidate
    _history_candidate_binding_type = CodingHostedHistoryCandidateBindingV1
    _writable_candidate_binding_type = CodingHostedCandidateBindingV1
    _product_header_metadata = staticmethod(
        lambda: composition_header_metadata(resolve_coding_composition_set("coding-standard"))
    )

    def _catalog_error_class(self) -> type[RuntimeError]:
        return CodingHostedCatalogError

    def _maximum_transcript_bytes(self) -> int:
        return _MAX_TRANSCRIPT_BYTES

    def _candidate_layout(self, directory: Path) -> AgentTranscriptFileLayout:
        return AgentTranscriptFileLayout(directory, excluded_candidate_name=is_goal_journal_filename)

    def _maximum_candidates(self) -> int:
        return _MAX_CANDIDATES

    def _discovery_bytes(self) -> int:
        return _DISCOVERY_BYTES

    def __init__(self, scopes: tuple[CodingHostedScopeV1, ...], *, owned_transcripts: bool = False,
                 store_state_root: Path | None = None, store_root_observed: threading.Event | None = None) -> None:
        self._initialize_catalog(
            scopes,
            owned_transcripts=owned_transcripts, store_state_root=store_state_root,
            store_root_observed=store_root_observed,
        )

    _read_history_snapshot = staticmethod(read_coding_resume_snapshot)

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


class _NativeResumeCatalog(CodingHostedSessionCatalogV1):
    """One canonical owner for create, detached opens, and shutdown."""

    open_candidate = CodingHostedSessionCatalogV1._open_existing_history


__all__ = [
    "CODING_HOSTED_COMPATIBILITY_ID",
    "CodingHostedCandidateBindingV1",
    "CodingHostedCandidateValidatorV1",
    "CodingHostedCatalogError",
    "CodingHostedHistoryCandidateBindingV1",
    "CodingHostedResumeSourceV1",
    "CodingHostedScopeV1",
    "CodingHostedSessionCatalogV1",
]
