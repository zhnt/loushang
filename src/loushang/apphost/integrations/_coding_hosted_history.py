"""AppHost history readers and detached display for the retained Coding format."""

from __future__ import annotations

from loushang.apphost import SessionCandidateRefV1
from loushang.apphost.integrations._canonical_transcript_catalog import (
    CandidateT,
    RecordBindingT,
    _CanonicalResumeHistoryCatalog,
    _HostedHistoryReadPolicy,
)
from loushang.apphost.integrations._coding_hosted_identity import (
    CodingHostedCatalogError,
    _Record,
)
from loushang.apphost.integrations._session_projection import (
    CodingHostedHistoryBindingV1,
)
from loushang.apphost.integrations.session_control import CodingHostedSessionBindingV1
from loushang.harness.runtime import ResolvedRuntimeProfile, RuntimeProfileBinding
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
