"""Strict selected-path correspondence for explicit v1 and v2 Coding facts.

No projection result establishes present admission or native effect settlement.
"""

from __future__ import annotations

import re as re
from collections.abc import Callable, Generator, Iterable
from collections.abc import Mapping as Mapping
from dataclasses import dataclass
from typing import Literal

from loushang.ai.types import UserMessage as UserMessage
from loushang.coding.resume.activation_attempt import (
    CODING_ACTIVATION_ATTEMPT_EXTENSION_TYPE as CODING_ACTIVATION_ATTEMPT_EXTENSION_TYPE,
)
from loushang.coding.resume.activation_attempt import (
    CodingActivationAttemptV1,
    prepare_coding_activation_attempt_record,
)
from loushang.coding.resume.activation_attempt import (
    _encoded as _encoded,
)
from loushang.coding.resume.activation_attempt import (
    validate_coding_activation_attempt_record as validate_coding_activation_attempt_record,
)
from loushang.coding.resume.activation_attempt_v2 import (
    CODING_ACTIVATION_ATTEMPT_V2_EXTENSION_TYPE as CODING_ACTIVATION_ATTEMPT_V2_EXTENSION_TYPE,
)
from loushang.coding.resume.activation_attempt_v2 import (
    CodingActivationAttemptV2 as CodingActivationAttemptV2,
)
from loushang.coding.resume.activation_attempt_v2 import (
    prepare_coding_activation_attempt_v2_record,
)
from loushang.coding.resume.activation_attempt_v2 import (
    validate_coding_activation_attempt_v2_record as validate_coding_activation_attempt_v2_record,
)
from loushang.coding.resume.binding import (
    _ANCESTRY_DOMAIN as _ANCESTRY_DOMAIN,
)
from loushang.coding.resume.binding import (
    CODING_RUNTIME_BINDING_METADATA_KEY as CODING_RUNTIME_BINDING_METADATA_KEY,
)
from loushang.coding.resume.binding import (
    CodingRuntimeBindingV1,
    coding_user_payload_digest,
    inspect_coding_runtime_binding,
    prepare_coding_resume_user_record,
)
from loushang.coding.resume.binding import (
    validate_coding_runtime_binding_record as validate_coding_runtime_binding_record,
)
from loushang.coding.resume.binding_v2 import (
    CODING_RUNTIME_BINDING_V2_METADATA_KEY as CODING_RUNTIME_BINDING_V2_METADATA_KEY,
)
from loushang.coding.resume.binding_v2 import (
    CodingRuntimeBindingV2,
    prepare_coding_resume_v2_user_record,
)
from loushang.coding.resume.binding_v2 import (
    _require_decoded_v2_binding as _require_decoded_v2_binding,
)
from loushang.coding.resume.binding_v2 import (
    _require_v2_user_payload as _require_v2_user_payload,
)
from loushang.coding.resume.binding_v2 import (
    decode_coding_runtime_binding_v2 as decode_coding_runtime_binding_v2,
)
from loushang.coding.resume.binding_v2 import (
    validate_coding_resume_v2_user_record as validate_coding_resume_v2_user_record,
)
from loushang.harness.runtime._owned_tasks import _finish_cooperative_scan
from loushang.harness.transcript._resume_records import (
    _ResumeRecordCodec,
    find_legacy_bound_input,
    finish_history_scan,
)
from loushang.harness.transcript.kinds import AGENT_MESSAGE_KIND as AGENT_MESSAGE_KIND
from loushang.harness.transcript.types import AgentTranscriptRecord
from loushang.harness.transcript.types import ExtensionData as ExtensionData

_RESUME_RECORDS = _ResumeRecordCodec(
    product_label="Coding",
    legacy_intent_type=CodingActivationAttemptV1,
    versioned_intent_type=CodingActivationAttemptV2,
    intent_extension_prefix="coding.activation-attempt/",
    legacy_extension_type=CODING_ACTIVATION_ATTEMPT_EXTENSION_TYPE,
    versioned_extension_type=CODING_ACTIVATION_ATTEMPT_V2_EXTENSION_TYPE,
    legacy_binding_type=CodingRuntimeBindingV1,
    versioned_binding_type=CodingRuntimeBindingV2,
    binding_key_prefix="coding.runtimeBinding",
    legacy_binding_key=CODING_RUNTIME_BINDING_METADATA_KEY,
    versioned_binding_key=CODING_RUNTIME_BINDING_V2_METADATA_KEY,
    validate_legacy_attempt=validate_coding_activation_attempt_record,
    validate_versioned_attempt=validate_coding_activation_attempt_v2_record,
    prepare_legacy_attempt=prepare_coding_activation_attempt_record,
    prepare_versioned_attempt=prepare_coding_activation_attempt_v2_record,
    inspect_legacy_binding=inspect_coding_runtime_binding,
    decode_versioned_binding=decode_coding_runtime_binding_v2,
    prepare_legacy_input=prepare_coding_resume_user_record,
    prepare_versioned_input=prepare_coding_resume_v2_user_record,
    payload_digest=coding_user_payload_digest,
    verify_versioned_binding=_require_decoded_v2_binding,
)


@dataclass(frozen=True, slots=True)
class CodingActivationAttemptProjectionV2:
    status: Literal["none", "pending", "unknown_version"]
    attempt: CodingActivationAttemptV1 | None = None
    record_id: str | None = None
    ancestry_digest: str = ""
    binding_status: Literal["none", "bound", "unknown_version"] = "none"
    binding: CodingRuntimeBindingV1 | CodingRuntimeBindingV2 | None = None
    binding_record_id: str | None = None


def project_coding_activation_attempt_path_v2(
    records: Iterable[AgentTranscriptRecord],
    *,
    current_session_id: str,
) -> CodingActivationAttemptProjectionV2:
    return finish_history_scan(
        _project_activation_history_steps(records, current_session_id=current_session_id)
    )

async def project_coding_activation_attempt_path_v2_async(
    records: Iterable[AgentTranscriptRecord],
    *,
    current_session_id: str,
) -> CodingActivationAttemptProjectionV2:
    """Perform the same complete historical check while allowing UI work."""

    return await _finish_cooperative_scan(
        _project_activation_history_steps(records, current_session_id=current_session_id)
    )


def _project_activation_history_steps(
    records: Iterable[AgentTranscriptRecord],
    *,
    current_session_id: str,
    input_id: str | None = None,
) -> Generator[
    AgentTranscriptRecord | None,
    None,
    CodingActivationAttemptProjectionV2,
]:
    return (yield from _RESUME_RECORDS.project_history_steps(
        records,
        current_session_id=current_session_id,
        ancestry_domain=_ANCESTRY_DOMAIN,
        encode=_encoded,
        construct=CodingActivationAttemptProjectionV2,
        input_id=input_id,
    ))


def find_input_records(
    records: Iterable[AgentTranscriptRecord],
    *,
    current_session_id: str,
    input_id: str,
) -> list[AgentTranscriptRecord] | None:
    """Find exact-session inputs while verifying the whole selected path."""
    steps = _project_activation_history_steps(
        records, current_session_id=current_session_id, input_id=input_id
    )
    matches: list[AgentTranscriptRecord] = []
    history = finish_history_scan(steps, matches)
    # A later unknown version invalidates even an earlier known input.
    return None if history.status == "unknown_version" else matches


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
