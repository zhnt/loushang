"""Strict selected-path correspondence for explicit v1 and v2 Coding facts.

No projection result establishes present admission or native effect settlement.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, Literal, Protocol, Self, TypeVar

from loushang.foundation.json import JSONValue
from loushang.harness.runtime import ResolvedRuntimeProfile, RuntimeProfileBinding
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.transcript._coding_resume_attempt import (
    _V1_ATTEMPT_RECORDS,
    CodingActivationAttemptV1,
    CodingResumeRecoveryRequired,
)
from loushang.harness.transcript._coding_resume_attempt import (
    CODING_ACTIVATION_ATTEMPT_EXTENSION_TYPE as CODING_ACTIVATION_ATTEMPT_EXTENSION_TYPE,
)
from loushang.harness.transcript._coding_resume_attempt import (
    _encoded as _encoded,
)
from loushang.harness.transcript._coding_resume_attempt import (
    prepare_coding_activation_attempt_record as prepare_coding_activation_attempt_record,
)
from loushang.harness.transcript._coding_resume_attempt import (
    validate_coding_activation_attempt_record as validate_coding_activation_attempt_record,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import _V2_ATTEMPT_RECORDS
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    CODING_ACTIVATION_ATTEMPT_V2_EXTENSION_TYPE as CODING_ACTIVATION_ATTEMPT_V2_EXTENSION_TYPE,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    CodingActivationAttemptV2 as CodingActivationAttemptV2,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    prepare_coding_activation_attempt_v2_record as prepare_coding_activation_attempt_v2_record,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    validate_coding_activation_attempt_v2_record as validate_coding_activation_attempt_v2_record,
)
from loushang.harness.transcript._coding_resume_binding import (
    _ANCESTRY_DOMAIN as _ANCESTRY_DOMAIN,
)
from loushang.harness.transcript._coding_resume_binding import (
    _V1_INPUT_RECORDS,
    CodingRuntimeBindingV1,
    coding_user_input_digest,
    coding_user_payload_digest,
    freeze_coding_user_input,
    inspect_coding_runtime_binding,
)
from loushang.harness.transcript._coding_resume_binding import (
    CODING_RUNTIME_BINDING_METADATA_KEY as CODING_RUNTIME_BINDING_METADATA_KEY,
)
from loushang.harness.transcript._coding_resume_binding import (
    prepare_coding_resume_user_record as prepare_coding_resume_user_record,
)
from loushang.harness.transcript._coding_resume_binding import (
    validate_coding_runtime_binding_record as validate_coding_runtime_binding_record,
)
from loushang.harness.transcript._coding_resume_binding_v2 import (
    _V2_INPUT_RECORDS,
    CodingRuntimeBindingV2,
)
from loushang.harness.transcript._coding_resume_binding_v2 import (
    CODING_RUNTIME_BINDING_V2_METADATA_KEY as CODING_RUNTIME_BINDING_V2_METADATA_KEY,
)
from loushang.harness.transcript._coding_resume_binding_v2 import (
    decode_coding_runtime_binding_v2 as decode_coding_runtime_binding_v2,
)
from loushang.harness.transcript._coding_resume_binding_v2 import (
    prepare_coding_resume_v2_user_record as prepare_coding_resume_v2_user_record,
)
from loushang.harness.transcript._coding_resume_binding_v2 import (
    validate_coding_resume_v2_user_record as validate_coding_resume_v2_user_record,
)
from loushang.harness.transcript._coding_resume_input_lookup import (
    CodingResumeInputLookupQueryV1,
    CodingResumeInputLookupResultV1,
    coding_resume_input_record_digest,
)
from loushang.harness.transcript._resume_continuation import (
    PlanT,
    _ResumeContinuationTranscript,
)
from loushang.harness.transcript._resume_records import (
    _ResumeRecordCodec,
    find_legacy_bound_input,
)
from loushang.harness.transcript.types import AgentTranscriptRecord

_CompositionT = TypeVar("_CompositionT")


class _WriterCompositionEvidence(Protocol[_CompositionT]):
    """Session evidence operations borrowed by the transcript Writer."""

    def fork_header(self, metadata: Mapping[str, object]) -> dict[str, JSONValue] | None: ...

    def bind_choice(
        self, writer: _ResumeContinuationTranscript, plan: _CompositionT, *,
        build_header: Callable[[_CompositionT], dict[str, JSONValue]],
    ) -> _CompositionT: ...

    def mark_prepared(self, writer: _ResumeContinuationTranscript) -> None: ...

    def require_input_ready(self, writer: _ResumeContinuationTranscript, message: object) -> None: ...


@dataclass(frozen=True, slots=True)
class CodingActivationAttemptProjectionV2:
    status: Literal["none", "pending", "unknown_version"]
    attempt: CodingActivationAttemptV1 | None = None
    record_id: str | None = None
    ancestry_digest: str = ""
    binding_status: Literal["none", "bound", "unknown_version"] = "none"
    binding: CodingRuntimeBindingV1 | CodingRuntimeBindingV2 | None = None
    binding_record_id: str | None = None


_RESUME_RECORDS = _ResumeRecordCodec(
    product_label="Coding",
    legacy_attempts=_V1_ATTEMPT_RECORDS,
    versioned_attempts=_V2_ATTEMPT_RECORDS,
    intent_extension_prefix="coding.activation-attempt/",
    legacy_binding_type=CodingRuntimeBindingV1,
    versioned_binding_type=CodingRuntimeBindingV2,
    binding_key_prefix="coding.runtimeBinding",
    legacy_binding_key=CODING_RUNTIME_BINDING_METADATA_KEY,
    versioned_binding_key=CODING_RUNTIME_BINDING_V2_METADATA_KEY,
    inspect_legacy_binding=inspect_coding_runtime_binding,
    decode_versioned_binding=decode_coding_runtime_binding_v2,
    prepare_legacy_input=_V1_INPUT_RECORDS.prepare,
    prepare_versioned_input=_V2_INPUT_RECORDS.prepare,
    payload_digest=coding_user_payload_digest,
    verify_versioned_binding=_V2_INPUT_RECORDS.require_decoded,
    ancestry_domain=_ANCESTRY_DOMAIN,
    encode_history=_encoded,
    make_projection=CodingActivationAttemptProjectionV2,
)


class _CodingResumeMessages:
    freeze_input = staticmethod(freeze_coding_user_input)
    input_digest = staticmethod(coding_user_input_digest)
    record_digest = staticmethod(coding_resume_input_record_digest)


CODING_RESUME_WRITER_CAPABILITIES = frozenset({"coding.resume-continuation/v2"})


class _CodingResumeTranscript(
    _ResumeContinuationTranscript[
        ResolvedRuntimeProfile, RuntimeProfileBinding,
        CodingActivationAttemptV1, CodingRuntimeBindingV1 | CodingRuntimeBindingV2, PlanT,
    ],
    Generic[PlanT, _CompositionT],
):
    """Keep the deployed Resume input encoding, Writer checks and lookup together."""

    _resume_messages = _CodingResumeMessages()
    _resume_records = _RESUME_RECORDS
    _resume_recovery_error = CodingResumeRecoveryRequired
    _resume_label = "Coding Resume"
    _resume_writer_capabilities = CODING_RESUME_WRITER_CAPABILITIES

    _composition_startup: _WriterCompositionEvidence[_CompositionT]
    _resolve_new_composition: Callable[[str], _CompositionT]
    _build_composition_header: Callable[[_CompositionT], dict[str, JSONValue]]

    @classmethod
    async def new_with_composition(
        cls,
        *,
        session_dir: Path,
        cwd: str,
        composition_set: str = "coding-standard",
        persist: bool = True,
        parent_session: str | None = None,
        session_id: str | None = None,
        defer_materialization: bool = True,
    ) -> Self:
        """Pin the canonical creation choice before transcript materialization."""
        plan = cls._resolve_new_composition(composition_set)
        return await cls.new(
            session_dir=session_dir,
            cwd=cwd,
            persist=persist,
            parent_session=parent_session,
            session_id=session_id,
            additional_header_metadata=cls._build_composition_header(plan),
            defer_materialization=defer_materialization,
        )

    def _fork_header_metadata(self) -> Mapping[str, JSONValue] | None:
        return self._composition_startup.fork_header(self.get_header().metadata)

    def bind_new_composition_plan(self, plan: _CompositionT) -> _CompositionT:
        """Seal the canonical creation choice before the first durable record."""
        return self._composition_startup.bind_choice(
            self, plan, build_header=self._build_composition_header,
        )

    def mark_composition_startup_prepared(self) -> None:
        self._composition_startup.mark_prepared(self)

    def _require_ordinary_input_policy(self, message: object) -> None:
        self._composition_startup.require_input_ready(self, message)

    @property
    def runtime_profile(self) -> ResolvedRuntimeProfile:
        return self._lifecycle_session.product_binding.profile

    def _fork_binding_input(self) -> ResolvedRuntimeProfile:
        return self.runtime_profile

    def get_runtime_capability(self, slot: str) -> object | tuple[object, ...]:
        return self._lifecycle_session.product_binding.value(slot)

    async def lookup_resume_input(
        self, query: CodingResumeInputLookupQueryV1,
    ) -> CodingResumeInputLookupResultV1:
        """Observe an exact logical input through the current Transcript authority.

        Ancestry includes records outside model context. Only an exact staged
        record can prove absence. Callers hold current read authorization.
        """
        return await self._lookup_resume_input(
            query, query_type=CodingResumeInputLookupQueryV1, result=CodingResumeInputLookupResultV1,
        )


def project_coding_activation_attempt_path_v2(
    records: Iterable[AgentTranscriptRecord],
    *,
    current_session_id: str,
) -> CodingActivationAttemptProjectionV2:
    return _RESUME_RECORDS.project(records, current_session_id=current_session_id)


async def project_coding_activation_attempt_path_v2_async(
    records: Iterable[AgentTranscriptRecord],
    *,
    current_session_id: str,
) -> CodingActivationAttemptProjectionV2:
    """Perform the same complete historical check while allowing UI work."""
    return await _RESUME_RECORDS.project_async(records, current_session_id=current_session_id)


find_input_records = _RESUME_RECORDS.find_input_records


def find_legacy_model_input(
    records: Iterable[AgentTranscriptRecord], *, current_session_id: str, input_id: str,
    expected_digest: str, digest: Callable[[AgentTranscriptRecord], str],
) -> tuple[int, AgentTranscriptRecord] | Literal["unknown", "conflict"]:
    """Find the exact V1-bound input and its position for model observation."""
    return find_legacy_bound_input(
        records, current_session_id=current_session_id, input_id=input_id,
        expected_digest=expected_digest, digest=digest,
        inspect_binding=inspect_coding_runtime_binding, payload_digest=coding_user_payload_digest,
    )


# Keep stored type identities and the published SDK pickle paths.
_legacy_seen: set[int] = set()
for _value in (
    CodingActivationAttemptProjectionV2,
    project_coding_activation_attempt_path_v2,
    project_coding_activation_attempt_path_v2_async,
    find_legacy_model_input,
):
    _restore_identity(_value, __name__, "loushang.coding.resume_activation_projection_v2", _legacy_seen)
