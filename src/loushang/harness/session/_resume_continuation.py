"""Opt-in live continuation on the original Agent Product Session.

This profile borrows Product intent/receipts and existing owner APIs. It owns
only the fixed local program, never historical admission or a second runtime.
"""

from __future__ import annotations

import asyncio
import inspect
import os
import re
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping, Sequence
from contextlib import AbstractContextManager, asynccontextmanager
from dataclasses import dataclass, replace
from datetime import datetime
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Generic,
    Literal,
    Protocol,
    Self,
    TypedDict,
    TypeVar,
    Unpack,
    cast,
)

from loushang.ai.options import CallOptions, RetryOptions
from loushang.ai.types import AssistantMessage, ImagePart, UserMessage
from loushang.foundation.file_identity import is_file_status_fingerprint
from loushang.foundation.json import JSONValue
from loushang.harness.approval._plugin_resume_parents import (
    _PluginResumeParentMethods,
    require_absent_plugin_resume_effects,
)
from loushang.harness.approval.requests import (
    ApprovalGrantProposal,
    ApprovalRequest,
    ensure_approval_action_id,
)
from loushang.harness.authorization import (
    EffectiveExecutionProfile,
    execution_profile_expansion_codes,
)
from loushang.harness.capabilities.tools import ToolSelection
from loushang.harness.package_product._application_runtime import (
    invoke_current_admission,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeFactoryPort,
    guard_unbound_factory,
)
from loushang.harness.permissions import PermissionProfilePolicyEvaluator
from loushang.harness.policy.engine import PolicyEngine
from loushang.harness.resources._catalog_records import fingerprint_catalog_value
from loushang.harness.resume_effects import (
    WORKER_RESUME_EFFECT_OWNER_ID,
    NativeResumeIntentEffects,
    ResumeEffectParentContextV1,
    _ResumeEffectOwnerFields,
    is_resume_digest,
    is_resume_identifier,
    native_resume_effect_owner_ids,
    select_native_resume_parents,
    valid_resume_effect_codes,
)
from loushang.harness.sdk_surface import _restore_identity
from loushang.harness.transcript._resume_continuation import (
    _ResumeContinuationTranscript,
    _ResumeHistoryHeader,
    _ResumeIntentRead,
    _ResumePlanRead,
    _ResumeProjector,
    _ResumeViewHistory,
    _ResumeViewProjectionT,
    _ResumeWriterHistory,
    resume_intent_matches_plan,
)
from loushang.harness.transcript._resume_records import (
    CodingCompositionProvenanceV1,
    _ResumeCompositionFacts,
    _ResumeCompositionOrigin,
    canonical_binding_bytes,
)
from loushang.harness.transcript.kinds import (
    MODEL_SELECTION_KIND,
    THINKING_SELECTION_KIND,
)
from loushang.harness.transcript.product_session import ProductTranscriptSession
from loushang.harness.transcript.types import AgentTranscriptRecord

from ._cleanup import get_session_construction_cleanup
from .agent_product import AgentProductSession
from .bootstrap_services import build_session_with_factory
from .bootstrap_utils import normalize_no_tools
from .composition_evidence import (
    CompositionStartupEvidence,
    ResumeCapabilityStartup,
    _FingerprintedComposition,
    observe_session_composition_evidence,
)
from .plugin_lifecycle._session_lease import claim_prepared_session_owners

if TYPE_CHECKING:
    from loushang.agent.types import StreamFn, ThinkingLevel
    from loushang.ai.model import Model, ModelSelection
    from loushang.harness.approval import (
        ApprovalConfirmation,
        InteractiveApprovalResolver,
    )
    from loushang.harness.capabilities.consumer_requirements import (
        ProductCompositionCompilation,
    )
    from loushang.harness.config.agent import SettingsManager
    from loushang.harness.package_product._selected_plugin_revisions import (
        ProductSessionSelection,
    )
    from loushang.harness.policy import PolicyEvaluator
    from loushang.harness.resources.loader import ResourceLoader
    from loushang.harness.session._worker_provider import (
        CodingWorkerResumeSettlementBinding,
    )
    from loushang.harness.session.bootstrap_services import BootstrapServices
    from loushang.harness.session.bootstrap_utils import NoToolsMode
    from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
        _PublishedCapabilityComposition,
    )
    from loushang.harness.session.plugin_lifecycle._publication import (
        _OwnerPublicationHooks,
    )
    from loushang.harness.session.plugin_lifecycle._session_lease import (
        SessionPluginRestartPolicy,
        _ManagedBaseRuntime,
    )
    from loushang.harness.session.plugin_lifecycle.selection import SessionPluginPins
    from loushang.harness.session.product_composition_assembly import (
        _PreparedBaseSession,
    )
    from loushang.harness.tools.core import ToolDefinition
    from loushang.harness.transcript._coding_resume_attempt_v2 import (
        CodingActivationAttemptV2,
    )
    from loushang.harness.transcript.session_factory import (
        AgentTranscriptSessionFactory,
    )
    from loushang.harness.worker.product_activation import (
        ProductWorkerActivationReceiptV1,
    )
    from loushang.harness.workspace.exec.capture_lease import ExecCaptureFactory
    from loushang.harness.workspace.hosted import HostedWorkspace


IntentT = TypeVar("IntentT", bound=_ResumeIntentRead)
IntentCo = TypeVar("IntentCo", bound=_ResumeIntentRead, covariant=True)


class _ActivationOwnerRef(Protocol):
    @property
    def owner_id(self) -> str: ...

    @property
    def fingerprint(self) -> str: ...


_ACTIVATION_OWNER_ID = re.compile(r"[a-z][a-z0-9._-]{0,127}\Z")


def require_activation_owner_reference(reference: _ActivationOwnerRef, *, input_only: bool = False) -> None:
    """Reject invalid identifiers and digests for both kinds of Plan reference."""
    owner_id = reference.owner_id
    if type(owner_id) is not str or _ACTIVATION_OWNER_ID.fullmatch(owner_id) is None:
        label = "input owner" if input_only else "owner"
        raise ValueError(f"activation {label} id is invalid")
    if not is_resume_digest(reference.fingerprint):
        label = "input" if input_only else "owner"
        raise ValueError(f"activation {label} fingerprint is invalid")


_ACTIVATION_GENERATION = re.compile(r"[A-Za-z0-9._:-]{1,128}\Z")


@dataclass(frozen=True, slots=True)
class _ActivationOwnerSelectionRecord:
    """Selection identity observed by the original owner."""

    owner_id: str
    fingerprint: str
    generation: str

    def __post_init__(self) -> None:
        require_activation_owner_reference(self)
        if (
            type(self.generation) is not str
            or _ACTIVATION_GENERATION.fullmatch(self.generation) is None
        ):
            raise ValueError("activation owner generation is invalid")


@dataclass(frozen=True, slots=True)
class _ActivationOwnerInputRecord:
    """A fingerprint of one dependency observed by its original owner."""

    owner_id: str
    fingerprint: str

    def __post_init__(self) -> None:
        require_activation_owner_reference(self, input_only=True)


_RefT = TypeVar("_RefT", bound=_ActivationOwnerRef)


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


def require_native_resume_journal_writers(*, unavailable: Callable[[], Exception]) -> None:
    """Negotiate the original native writers before touching their state paths."""
    from loushang.harness.approval._plugin_resume_parents import plugin_resume_journals
    from loushang.harness.approval.plugin_activation import PluginActivationJournalError
    from loushang.harness.approval.plugin_execution import PluginExecutionJournalError
    from loushang.harness.worker.activation_state_journal import (
        WorkerActivationStateJournal,
        WorkerActivationStateJournalError,
    )

    probe_root = Path.cwd().resolve(strict=False) / ".resume-protocol-probe"
    try:
        plugin_resume_journals("protocol-probe", probe_root, require_resume_context=True)
        WorkerActivationStateJournal(
            probe_root / "worker-activation-state.jsonl",
            required_writer_capabilities=frozenset(
                {"harness.worker-activation.resume-context/v1"}
            ),
        )
    except (
        PluginExecutionJournalError,
        PluginActivationJournalError,
        WorkerActivationStateJournalError,
    ) as error:
        raise unavailable() from error


_InputOwnerT = TypeVar("_InputOwnerT", bound=_ResumeEffectOwnerFields)
_PluginParentsT = TypeVar("_PluginParentsT", bound=_PluginResumeParentMethods)


@dataclass(frozen=True, slots=True)
class _AdmittedResumeWriterInputs(Generic[_PluginParentsT]):
    plugin_parents: _PluginParentsT | None
    worker_parent: ResumeEffectParentContextV1 | None
    effect_owner_ids: frozenset[str] | None
    required_capabilities: frozenset[str]


@dataclass(frozen=True, slots=True)
class ResumeWriterAdmission(Generic[_PluginParentsT]):
    """Negotiate the exact record writers and native participants before opening a transcript."""

    writer_type: type[_ResumeContinuationTranscript]
    plan_type: type[_ResumePlanRead]
    plugin_parents: Callable[[ResumeEffectParentContextV1, ResumeEffectParentContextV1], _PluginParentsT]
    required_capabilities: frozenset[str]

    @classmethod
    def coding(
        cls, *,
        writer_type: type[_ResumeContinuationTranscript],
        plan_type: type[_ResumePlanRead],
        plugin_parents: Callable[[ResumeEffectParentContextV1, ResumeEffectParentContextV1], _PluginParentsT],
    ) -> ResumeWriterAdmission[_PluginParentsT]:
        """Admit the same writer protocol that the Coding transcript publishes."""
        from loushang.harness.transcript._coding_resume_projection import (
            CODING_RESUME_WRITER_CAPABILITIES,
        )

        return cls(writer_type, plan_type, plugin_parents, CODING_RESUME_WRITER_CAPABILITIES)

    def native_parents(
        self, attempt: NativeResumeIntentEffects[_InputOwnerT], worker_plugin_id: str | None,
    ) -> tuple[_PluginParentsT | None, ResumeEffectParentContextV1 | None]:
        pair, worker = select_native_resume_parents(
            attempt.effect_owners, effect_classes=attempt.effect_classes,
            worker_candidate_id=worker_plugin_id, parent=attempt.parent_context,
            unsupported=lambda: self.writer_type._resume_recovery_error("input.effect_owner_set_unsupported"),
        )
        return (self.plugin_parents(*pair) if pair is not None else None, worker)

    def require_native_writers(self, writer: type[_ResumeContinuationTranscript]) -> None:
        writer._require_resume_writer_capabilities(self.required_capabilities)
        require_native_resume_journal_writers(
            unavailable=lambda: self.writer_type._resume_recovery_error("writer.resume_protocol_unsupported"),
        )

    def prepare(
        self, writer: type[_ResumeContinuationTranscript], plan: _ResumePlanRead, attempt: _ResumeIntentRead,
        *, require_selection: Callable[[], object], worker_candidates: bool, worker_plugin_id: str | None,
    ) -> _AdmittedResumeWriterInputs[_PluginParentsT]:
        if not isinstance(writer, type) or not issubclass(writer, self.writer_type):
            raise TypeError(f"{self.writer_type._resume_label} requires its original {self.writer_type.__name__} type")
        records = self.writer_type._resume_records
        attempt_writer = records.writer_for(attempt)
        if isinstance(attempt, records.legacy_attempts.intent_type) and attempt_writer is None:
            raise self.writer_type._resume_recovery_error("writer.resume_protocol_unsupported")
        require_selection()
        parents: _PluginParentsT | None = None
        worker: ResumeEffectParentContextV1 | None = None
        owners: frozenset[str] | None = None
        if attempt_writer is records.versioned_attempts:
            native = cast(NativeResumeIntentEffects[_ResumeEffectOwnerFields], attempt)
            if worker_candidates and worker_plugin_id is None:
                raise self.writer_type._resume_recovery_error("input.effect_owner_set_unsupported")
            parents, worker = self.native_parents(native, worker_plugin_id)
            self.require_native_writers(writer)
            owners = frozenset(owner.owner_id for owner in native.effect_owners)
        elif worker_plugin_id is not None:
            raise self.writer_type._resume_recovery_error("input.effect_owner_set_unsupported")
        if (
            not isinstance(plan, self.plan_type) or not isinstance(attempt, records.legacy_attempts.intent_type)
            or plan.status != "needs_final_validation" or not resume_intent_matches_plan(attempt, plan)
        ):
            raise ValueError(f"{self.writer_type._resume_label} attempt differs from its activation Plan")
        return _AdmittedResumeWriterInputs(
            parents, worker, owners, self.required_capabilities if owners is not None else frozenset(),
        )


def require_activation_plan_workspace_root(workspace_root: Path) -> None:
    if not isinstance(workspace_root, Path) or not workspace_root.is_absolute():
        raise ValueError("activation Plan requires a canonical absolute workspace root")
    if str(workspace_root) != os.path.normpath(str(workspace_root)):
        raise ValueError("activation Plan requires a canonical absolute workspace root")
    if len(str(workspace_root).encode("utf-8")) > 4096:
        raise ValueError("activation Plan workspace root exceeds its budget")


def require_activation_plan_source(
    history: _ActivationPlanSource, *, session_id: str
) -> None:
    """Check the typed file identity and ancestry facts before fingerprinting a Plan."""
    if not is_resume_identifier(session_id):
        raise ValueError("activation Plan Session id is invalid")
    if history.selected_leaf_id is not None and not is_resume_identifier(
        history.selected_leaf_id
    ):
        raise ValueError("activation Plan selected leaf id is invalid")
    if not is_file_status_fingerprint(history.source_fingerprint):
        raise ValueError("activation Plan source fingerprint is invalid")
    if not is_resume_digest(history.source_content_digest):
        raise ValueError("activation Plan source content digest is invalid")
    if history.selected_ancestry_digest is not None and not is_resume_digest(
        history.selected_ancestry_digest
    ):
        raise ValueError("activation Plan ancestry digest is invalid")


def checked_activation_plan_owner_refs(
    refs: Sequence[_RefT],
    ref_type: type[_RefT],
    *,
    type_error: str,
    order_error: str,
    budget: tuple[int, str] | None = None,
) -> tuple[_RefT, ...]:
    items = tuple(refs)
    if budget is not None and len(items) > budget[0]:
        raise ValueError(budget[1])
    if any(not isinstance(item, ref_type) for item in items):
        raise TypeError(type_error)
    if items != tuple(sorted(items, key=lambda item: item.owner_id)) or len(
        {item.owner_id for item in items}
    ) != len(items):
        raise ValueError(order_error)
    return items


def require_current_activation_plan_inputs(
    current: Sequence[_RefT], ref_type: type[_RefT], *,
    recorded: Callable[[], Sequence[_RefT]], label: str, stale: type[ValueError],
) -> None:
    """Compare the freshly observed dependencies against the original Plan."""
    inputs = checked_activation_plan_owner_refs(
        current, ref_type,
        type_error=f"{label} owner inputs are invalid",
        order_error=f"{label} owner inputs must be sorted and unique",
    )
    if inputs != recorded():
        raise stale(f"{label} owner inputs changed")


def activation_plan_fingerprint(
    identity: object, *, digest_domain: bytes, name: str, max_bytes: int
) -> str:
    encoded = canonical_binding_bytes(identity, name=name)
    if len(encoded) > max_bytes:
        raise ValueError("activation Plan exceeds its byte budget")
    return sha256(digest_domain + encoded).hexdigest()


class _ActivationSelectionRef(_ActivationOwnerRef, Protocol):
    @property
    def generation(self) -> str: ...


class _ActivationPlanHistory(_ActivationPlanSource, Protocol):
    @property
    def selected_records(self) -> tuple[AgentTranscriptRecord, ...]: ...

    @property
    def binding_status(self) -> str: ...

    @property
    def binding(self) -> object: ...

    @property
    def activation_status(self) -> str: ...

    @property
    def pending_activation_attempt(self) -> object: ...

    @property
    def pending_activation_record_id(self) -> str | None: ...


class _ResumeCompositionHeader(Protocol):
    @property
    def product_identity(self) -> str: ...
    @property
    def composition(self) -> _ResumeCompositionOrigin | None: ...


class _ResumeComparisonHistory(Protocol):
    @property
    def header_preview(self) -> _ResumeCompositionHeader: ...
    @property
    def provenance_conflict(self) -> bool: ...
    @property
    def selected_ancestry_digest(self) -> str | None: ...
    @property
    def binding_status(self) -> str: ...
    @property
    def activation_status(self) -> str: ...


@dataclass(frozen=True, slots=True)
class CodingResumeCompositionComparisonV1:
    """Read-only composition evidence used when planning a Resume."""

    status: Literal["same", "changed", "legacy_unknown", "unavailable"]
    origin: CodingCompositionProvenanceV1 | None
    candidate_set_id: str
    candidate_fingerprint: str
    difference_codes: tuple[str, ...] = ()
    reason_codes: tuple[str, ...] = ()


_restore_identity(
    CodingResumeCompositionComparisonV1, __name__,
    "loushang.coding.resume.composition_comparison", set(),
)


def compare_resume_composition(
    history: _ResumeComparisonHistory,
    current: _ResumeCompositionT,
    *,
    history_type: type[_ResumeComparisonHistory],
    composition_type: type[_ResumeCompositionT],
    resolve: Callable[[str], _ResumeCompositionT],
    product_id: str,
    label: str,
    make_comparison: Callable[..., _PlanComparisonT],
) -> _PlanComparisonT:
    """Compare a registered Product choice with bounded read-only history."""
    if not isinstance(history, history_type):
        raise TypeError(f"{label} comparison requires a history preview")
    if not isinstance(current, composition_type) or resolve(current.set_id) != current:
        raise ValueError(f"{label} comparison requires a canonical current set")
    header = history.header_preview
    origin = header.composition
    candidate_set, candidate_fingerprint = current.set_id, current.fingerprint
    reason = None
    if header.product_identity != product_id:
        reason = "history.identity_unverified"
    elif history.provenance_conflict:
        reason = "history.provenance_conflict"
    elif history.selected_ancestry_digest is None:
        reason = "history.ancestry_invalid"
    elif history.binding_status in {"unknown_version", "invalid"}:
        reason = f"history.binding_{history.binding_status}"
    elif history.activation_status != "none":
        reason = f"history.activation_{history.activation_status}"

    status: Literal["same", "changed", "legacy_unknown", "unavailable"]
    difference_codes: tuple[str, ...] = ()
    if reason is not None:
        status = "unavailable"
    elif origin is None:
        status, difference_codes = "legacy_unknown", ("composition.origin_unknown",)
    elif origin.set_id != candidate_set:
        status, difference_codes = "changed", ("composition.set_changed",)
    elif origin.plan_fingerprint != candidate_fingerprint:
        status, difference_codes = "changed", ("composition.definition_changed",)
    else:
        status = "same"
    return make_comparison(
        status=status,
        origin=origin,
        candidate_set_id=candidate_set,
        candidate_fingerprint=candidate_fingerprint,
        difference_codes=difference_codes,
        reason_codes=() if reason is None else (reason,),
    )


class _ActivationPlanIdentity(TypedDict):
    plan_id: str
    session_id: str
    selected_leaf_id: str | None
    source_fingerprint: str
    source_content_digest: str
    ancestry_digest: str | None
    workspace_root: str
    status: Literal["needs_final_validation", "unavailable"]


def project_activation_plan_identity(
    history: _ActivationPlanHistory,
    *,
    session_id: str,
    workspace_root: Path,
    comparison: dict[str, object],
    inputs: Sequence[_ActivationOwnerRef],
    selections: Sequence[_ActivationSelectionRef],
    project_path: _ResumeProjector[_ResumeIntentRead],
    digest_domain: bytes,
    label: str,
    max_bytes: int,
) -> _ActivationPlanIdentity:
    """Authenticate the selected path and fingerprint the bounded Plan envelope."""
    require_activation_plan_source(history, session_id=session_id)
    unavailable = comparison["status"] == "unavailable"
    status: Literal["needs_final_validation", "unavailable"] = (
        "unavailable" if unavailable else "needs_final_validation"
    )
    if not unavailable:
        selected = history.selected_records
        projection = project_path(selected, current_session_id=session_id)
        if (
            projection.ancestry_digest != history.selected_ancestry_digest
            or projection.binding_status != history.binding_status
            or projection.binding != history.binding
            or projection.status != history.activation_status
            or projection.attempt != history.pending_activation_attempt
            or projection.record_id != history.pending_activation_record_id
            or (selected[-1].record_id if selected else None)
            != history.selected_leaf_id
        ):
            raise ValueError("activation Plan selected history facts differ")

    document = {
        "schemaVersion": 1,
        "sessionId": session_id,
        "selectedLeafId": history.selected_leaf_id,
        "sourceFingerprint": history.source_fingerprint,
        "sourceContentDigest": history.source_content_digest,
        "ancestryDigest": history.selected_ancestry_digest,
        "workspaceRoot": str(workspace_root),
        "composition": comparison,
        "ownerSelections": [
            {
                "ownerId": item.owner_id,
                "fingerprint": item.fingerprint,
                "generation": item.generation,
            }
            for item in selections
        ],
        "ownerInputs": [
            {"ownerId": item.owner_id, "fingerprint": item.fingerprint}
            for item in inputs
        ],
        "status": status,
    }
    return _ActivationPlanIdentity(
        plan_id=activation_plan_fingerprint(
            document, digest_domain=digest_domain, name=label, max_bytes=max_bytes
        ),
        session_id=session_id,
        selected_leaf_id=history.selected_leaf_id,
        source_fingerprint=history.source_fingerprint,
        source_content_digest=history.source_content_digest,
        ancestry_digest=history.selected_ancestry_digest,
        workspace_root=str(workspace_root),
        status=status,
    )


class _DisplayedPlanHistory(_ActivationPlanHistory, _DisplayedResumeHistory, _ResumeWriterHistory, Protocol):
    pass


class _PlanCompositionComparison(_ResumeCompositionFacts, Protocol):
    @property
    def origin(self) -> _ResumeCompositionOrigin | None: ...
    @property
    def status(self) -> str: ...
    @property
    def candidate_set_id(self) -> str: ...
    @property
    def candidate_fingerprint(self) -> str: ...
    @property
    def reason_codes(self) -> tuple[str, ...]: ...


class _RecordedActivationPlan(_ActivationSourcePlan, Protocol):
    @property
    def composition_comparison(self) -> _PlanCompositionComparison: ...
    @property
    def owner_inputs(self) -> Sequence[_ActivationOwnerRef]: ...
    @property
    def owner_selections(self) -> Sequence[_ActivationSelectionRef]: ...


class _PlanInputRef(_ActivationOwnerRef, Protocol):
    def __init__(self, owner_id: str, fingerprint: str) -> None: ...


_PlanHistoryT = TypeVar("_PlanHistoryT", bound=_DisplayedPlanHistory)
_PlanInputT = TypeVar("_PlanInputT", bound=_PlanInputRef)
_ActivationPlanT = TypeVar("_ActivationPlanT", bound=_RecordedActivationPlan)
_ResumeCompositionT = TypeVar("_ResumeCompositionT", bound=_FingerprintedComposition)
_PlanComparisonT = TypeVar("_PlanComparisonT", bound=_PlanCompositionComparison)
_PlanSelectionT = TypeVar("_PlanSelectionT", bound=_ActivationSelectionRef)


@dataclass(frozen=True, slots=True)
class _SessionActivationPlanRecord(Generic[_PlanComparisonT, _PlanInputT, _PlanSelectionT]):
    """Bounded Plan evidence awaiting live admission and owner validation."""

    plan_id: str
    session_id: str
    selected_leaf_id: str | None
    source_fingerprint: str
    source_content_digest: str
    ancestry_digest: str | None
    workspace_root: str
    composition_comparison: _PlanComparisonT
    owner_inputs: tuple[_PlanInputT, ...]
    owner_selections: tuple[_PlanSelectionT, ...]
    status: Literal["needs_final_validation", "unavailable"]
    schema_version: int = 1


_PlanHistoryCo = TypeVar("_PlanHistoryCo", bound=_DisplayedPlanHistory, covariant=True)


class _ReadPlanHistory(Protocol[_PlanHistoryCo]):
    def __call__(
        self, path: Path, /, *, max_bytes: int, selected_leaf_id: str | None,
        expected_source_fingerprint: str,
    ) -> _PlanHistoryCo: ...


@dataclass(frozen=True, slots=True)
class ResumeActivationPlanner(Generic[_PlanHistoryT, _ResumeCompositionT, _PlanInputT, _ActivationPlanT]):
    """Observe original owners and assemble the same envelope for preview and Writer validation."""

    resolve: Callable[[str], _ResumeCompositionT]
    stale: type[ValueError]
    compare: Callable[[_PlanHistoryT, _ResumeCompositionT], _PlanCompositionComparison]
    project_path: _ResumeProjector[_ResumeIntentRead]
    plan_type: type[_ActivationPlanT]
    read_history: _ReadPlanHistory[_PlanHistoryT]
    history_budget: int
    input_type: type[_PlanInputT]
    selection_type: type[_ActivationSelectionRef]
    policy_owner: str
    subject_owner: str
    digest_domain: bytes
    label: str
    max_bytes: int
    max_refs: int

    def domain_inputs(self, *, policy_digest: str, subject_digest: str) -> tuple[_PlanInputT, ...]:
        return (
            self.input_type(self.policy_owner, policy_digest),
            self.input_type(self.subject_owner, subject_digest),
        )

    def _bounded_refs(self, refs: Sequence[_RefT], ref_type: type[_RefT], name: str) -> tuple[_RefT, ...]:
        label = f"activation Plan owner {name}"
        return checked_activation_plan_owner_refs(
            refs, ref_type, type_error=f"{label} are invalid",
            order_error=f"{label} must be sorted and unique",
            budget=(self.max_refs, f"{label} exceed their budget"),
        )

    def build(
        self, history: _PlanHistoryT, current_composition: _ResumeCompositionT, *, workspace_root: Path,
        owner_inputs: Sequence[_ActivationOwnerRef] = (), owner_selections: Sequence[_ActivationSelectionRef] = (),
    ) -> _ActivationPlanT:
        require_activation_plan_workspace_root(workspace_root)
        inputs = self._bounded_refs(owner_inputs, self.input_type, "inputs")
        selections = self._bounded_refs(owner_selections, self.selection_type, "selections")
        comparison = self.compare(history, current_composition)
        identity = project_activation_plan_identity(
            history, session_id=history.header_preview.header.conversation_id, workspace_root=workspace_root,
            comparison={
                "originSetId": comparison.origin.set_id if comparison.origin else None,
                "originFingerprint": comparison.origin.plan_fingerprint if comparison.origin else None,
                "candidateSetId": comparison.candidate_set_id,
                "candidateFingerprint": comparison.candidate_fingerprint,
                "status": comparison.status,
                "differenceCodes": list(comparison.difference_codes),
                "reasonCodes": list(comparison.reason_codes),
            },
            inputs=inputs, selections=selections, project_path=self.project_path,
            digest_domain=self.digest_domain, label=self.label, max_bytes=self.max_bytes,
        )
        return cast(Callable[..., _ActivationPlanT], self.plan_type)(
            **identity, composition_comparison=comparison, owner_inputs=inputs, owner_selections=selections,
        )

    def read_writer_history(
        self, path: Path, plan: _RecordedActivationPlan,
    ) -> _PlanHistoryT:
        return self.read_history(
            path, max_bytes=self.history_budget, selected_leaf_id=plan.selected_leaf_id,
            expected_source_fingerprint=plan.source_fingerprint,
        )

    def require_current_inputs(
        self, plan: _RecordedActivationPlan, current_owner_inputs: Sequence[_ActivationOwnerRef],
    ) -> None:
        if not isinstance(plan, self.plan_type):
            raise TypeError(f"invalid {self.label}")
        require_current_activation_plan_inputs(
            current_owner_inputs, self.input_type, recorded=lambda: plan.owner_inputs,
            label=self.label, stale=self.stale,
        )

    def require_current_plan(
        self, plan: _RecordedActivationPlan, history: _PlanHistoryT,
        current: Sequence[_ActivationOwnerRef],
    ) -> None:
        self.require_current_source(plan, history)
        self.require_current_inputs(plan, current)

    def require_current_source(self, plan: _RecordedActivationPlan, history: _PlanHistoryT) -> None:
        if not isinstance(plan, self.plan_type):
            raise TypeError(f"invalid {self.label}")
        current = self.resolve(plan.composition_comparison.candidate_set_id)
        if (
            not resume_plan_matches_history(plan, history, session_id=history.header_preview.header.conversation_id)
            or plan.composition_comparison != self.compare(history, current)
        ):
            raise self.stale(f"{self.label} source changed")

    def rebuild(self, plan: _RecordedActivationPlan, history: _PlanHistoryT) -> _ActivationPlanT:
        return self.build(
            history, self.resolve(plan.composition_comparison.candidate_set_id),
            workspace_root=Path(plan.workspace_root),
            owner_inputs=plan.owner_inputs, owner_selections=plan.owner_selections,
        )

    def plan(
        self, history: _PlanHistoryT, current_composition: _ResumeCompositionT, *, workspace_root: Path,
        resource_loader: ResourceLoader, work_probe: Callable[[], None] | None = None,
    ) -> _ActivationPlanT:
        require_activation_plan_workspace_root(workspace_root)
        inputs: tuple[_PlanInputT, ...] = ()
        if self.compare(history, current_composition).status != "unavailable":
            receipt = resource_loader.preview_catalog_input_receipt(workspace_root, work_probe=work_probe)
            inputs = (self.input_type("resources.catalog", receipt.input_fingerprint),)
        return self.build(history, current_composition, workspace_root=workspace_root, owner_inputs=inputs)

    async def plan_async(
        self, history: _PlanHistoryT, current_composition: _ResumeCompositionT, *, workspace_root: Path,
        resource_loader: ResourceLoader, subject_digest: str, policy_digest: str,
        max_work_units: int, time_budget_seconds: float, priority: Literal["foreground", "background"] = "background",
    ) -> _ActivationPlanT:
        require_activation_plan_workspace_root(workspace_root)
        inputs = self.domain_inputs(policy_digest=policy_digest, subject_digest=subject_digest)
        if self.compare(history, current_composition).status != "unavailable":
            fingerprint = await resource_loader.preview_catalog_input_fingerprint(
                workspace_root, subject_digest=subject_digest, policy_digest=policy_digest,
                max_work_units=max_work_units, time_budget_seconds=time_budget_seconds, priority=priority,
            )
            inputs += (self.input_type("resources.catalog", fingerprint),)
        return self.build(history, current_composition, workspace_root=workspace_root, owner_inputs=inputs)


_InputAttemptT = TypeVar("_InputAttemptT", bound=_ResumeIntentRead)
_InputReferenceT = TypeVar("_InputReferenceT")
_FirstResumeResultT = TypeVar("_FirstResumeResultT", covariant=True)
_FirstResumeIntentT = TypeVar("_FirstResumeIntentT", bound=_ResumeIntentRead, covariant=True)
_FirstResumeAttemptT = TypeVar("_FirstResumeAttemptT", bound=_ResumeIntentRead, contravariant=True)


class FirstResumeInput(TypedDict, Generic[IntentT, _InputAttemptT]):
    """Exact input and the current owner checks for its continuation."""

    attempt: _InputAttemptT
    input_record_id: str
    created_at: datetime
    require_current_admission: Callable[[IntentT], None]
    require_current_epoch_settlement: Callable[[IntentT, Mapping[str, object]], None]


class _FirstResumePluginSettlement(Protocol[_FirstResumeAttemptT]):
    def __call__(
        self,
        attempt: _FirstResumeAttemptT,
        receipt: Mapping[str, object],
        /,
        *,
        state_root: Path,
        clock: Callable[[], int],
        allowed_external_owner_ids: frozenset[str],
    ) -> None: ...


class _FirstResumeContinuation(Protocol[_FirstResumeIntentT, _FirstResumeAttemptT, _FirstResumeResultT]):
    def __call__(
        self, **input: Unpack[FirstResumeInput[_FirstResumeIntentT, _FirstResumeAttemptT]],
    ) -> Awaitable[_FirstResumeResultT]: ...


class _DetachedResumeRecord(Protocol):
    @property
    def path(self) -> Path: ...


_WriterT = TypeVar("_WriterT", bound=_ResumeContinuationTranscript[Any, Any, Any, Any, Any])
_DetachedWriterCo = TypeVar(
    "_DetachedWriterCo", bound=_ResumeContinuationTranscript[Any, Any, Any, Any, Any],
    covariant=True,
)


class _DetachedResumeInputSource(Protocol[_DetachedWriterCo]):
    @property
    def record(self) -> _DetachedResumeRecord: ...

    @property
    def manager_type(self) -> type[_DetachedWriterCo]: ...

    @property
    def writer_factory(self) -> object: ...


class _ResumeWriterOptions(TypedDict, total=False):
    required_writer_capabilities: frozenset[str]
    _factory: AgentTranscriptSessionFactory[Any, Any]
    _hosted_workspace: HostedWorkspace


async def _open_resume_writer(
    manager_type: type[_WriterT],
    session_file: str | Path,
    *,
    plan: _RecordedActivationPlan,
    current_owner_inputs: Sequence[_ActivationOwnerRef],
    writer_factory: object,
    required_capabilities: frozenset[str] | None = None,
    hosted_workspace: object | None = None,
) -> _WriterT:
    options: _ResumeWriterOptions = {}
    if required_capabilities is not None:
        options["required_writer_capabilities"] = required_capabilities
    options["_factory"] = cast("AgentTranscriptSessionFactory[Any, Any]", writer_factory)
    if hosted_workspace is not None:
        options["_hosted_workspace"] = cast("HostedWorkspace", hosted_workspace)
    return await manager_type._load_resume_writer(
        session_file, plan=plan, current_owner_inputs=current_owner_inputs, **options,
    )


async def open_detached_resume_writer(
    source: _DetachedResumeInputSource[_DetachedWriterCo], plan: _RecordedActivationPlan,
    *, hosted_workspace: HostedWorkspace | None,
) -> _DetachedWriterCo:
    """Open the original detached Writer using the same saved Plan and owner inputs."""
    return await _open_resume_writer(
        source.manager_type, source.record.path, plan=plan, current_owner_inputs=plan.owner_inputs,
        writer_factory=source.writer_factory, hosted_workspace=hosted_workspace,
    )


def require_first_resume_input_plan(
    plan: _ResumePlanRead, *, recovery_error: Callable[[str], RuntimeError],
) -> None:
    if plan.status != "needs_final_validation" or plan.ancestry_digest is None:
        raise recovery_error("input.plan_unavailable")


_StartupEffectOwnerT = TypeVar("_StartupEffectOwnerT", covariant=True)


class _ResumeStartupHistory(Protocol):
    @property
    def startup(self) -> Mapping[str, object] | None: ...


class _BindStartupEffectOwners(Protocol[_StartupEffectOwnerT]):
    def __call__(
        self, *, session_id: str, state_root: Path,
    ) -> tuple[_StartupEffectOwnerT, ...]: ...


@dataclass(frozen=True, slots=True)
class ResumePluginEffectInputs:
    """Inputs read during the first-input admission, after the epoch is prepared."""

    history: object
    session_dir: Path
    settings_manager: object | None
    no_tools: object


async def prepare_first_resume_input(
    plan: _RecordedActivationPlan, *,
    prepare_epoch: Callable[[], str],
    startup_policy: ResumeCapabilityStartup,
    relative_plugin_state_path: Callable[[str], Path],
    bind_plugin_owners: _BindStartupEffectOwners[_InputOwnerT],
    capability_plugin_ids: frozenset[str],
    read_plugin_inputs: Callable[[], ResumePluginEffectInputs],
    select_worker: Callable[[], _InputOwnerT] | None = None,
    identify: Callable[[], tuple[str, str, _InputReferenceT]],
    subject_digest: str, clock: Callable[[], int],
    attempt_type: type[_InputAttemptT],
    recovery_error: Callable[[str], RuntimeError],
    with_plugins: _FirstResumePluginSettlement[_InputAttemptT],
    prepare_plugin_state_root: Callable[[Path], Path],
    require_current: Callable[[_InputAttemptT], None],
    created_at: Callable[[], datetime],
    identify_record: Callable[[_InputReferenceT], str],
    continue_input: _FirstResumeContinuation[IntentT, _InputAttemptT, _FirstResumeResultT],
) -> _FirstResumeResultT:
    """Prepare the first input and continue under the same effect and admission checks."""
    epoch_fingerprint = prepare_epoch()
    plugin_inputs = read_plugin_inputs()
    set_id = plan.composition_comparison.candidate_set_id
    enabled = startup_policy.requires_effects(
        set_id, plugin_inputs.settings_manager,
        tools_disabled=normalize_no_tools(cast("NoToolsMode | bool | None", plugin_inputs.no_tools)) == "all",
        read_startup=lambda: cast(_ResumeStartupHistory, plugin_inputs.history).startup,
    )
    state_root = plugin_inputs.session_dir / relative_plugin_state_path(plan.session_id)
    plugin_owners = bind_plugin_owners(session_id=plan.session_id, state_root=state_root) if enabled else ()
    worker_owner = select_worker() if select_worker is not None else None
    attempt_id, request_id, reference = identify()
    owners = plugin_owners + (() if worker_owner is None else (worker_owner,))
    external = native_resume_effect_owner_ids(plugins=False, worker=worker_owner is not None)
    make_attempt: Callable[..., _InputAttemptT] = attempt_type
    attempt = make_attempt(
        attempt_id=attempt_id, request_id=request_id, session_id=plan.session_id,
        original_leaf_id=plan.selected_leaf_id, ancestry_digest=plan.ancestry_digest,
        plan_fingerprint=plan.plan_id, epoch_fingerprint=epoch_fingerprint,
        subject_digest=subject_digest, effect_owners=tuple(sorted(owners, key=lambda item: item.identity)),
    )

    def require_attempt(observed: IntentT) -> _InputAttemptT:
        if type(observed) is not attempt_type:
            raise recovery_error("input.effect_owner_set_unsupported")
        return cast(_InputAttemptT, observed)

    def settle(observed: IntentT, receipt: Mapping[str, object]) -> None:
        current = require_attempt(observed)
        if plugin_owners:
            with_plugins(
                current,
                receipt,
                state_root=prepare_plugin_state_root(state_root),
                clock=clock,
                allowed_external_owner_ids=external,
            )
        else:
            require_absent_plugin_resume_effects(
                cast(NativeResumeIntentEffects[_ResumeEffectOwnerFields], current), receipt,
                expected_set_id=set_id, capability_plugin_ids=capability_plugin_ids,
                allowed_owner_ids=external,
                unsupported=lambda: recovery_error("input.effect_owner_set_unsupported"),
                unsettled=lambda: recovery_error("input.effect_settlement_unknown"),
            )

    def admit(observed: IntentT) -> None:
        require_current(require_attempt(observed))

    timestamp = created_at()
    return await continue_input(
        attempt=attempt, input_record_id=identify_record(reference), created_at=timestamp,
        require_current_admission=admit, require_current_epoch_settlement=settle,
    )


NativeResumePolicy = PolicyEngine | PermissionProfilePolicyEvaluator


def bind_coding_first_resume_input(
    startup_policy: ResumeCapabilityStartup,
    *,
    bind_plugin_owners: _BindStartupEffectOwners[_InputOwnerT],
    capability_plugin_ids: frozenset[str],
    with_plugins: _FirstResumePluginSettlement[CodingActivationAttemptV2],
) -> partial:
    """Bind the original native effect and approval records to first input."""
    from loushang.harness.approval._plugin_resume_parents import (
        coding_session_plugin_state_relative_path,
        prepare_coding_product_approval_state_root,
    )
    from loushang.harness.transcript._coding_resume_attempt import (
        CodingResumeRecoveryRequired,
    )
    from loushang.harness.transcript._coding_resume_attempt_v2 import (
        CodingActivationAttemptV2,
    )

    return partial(
        prepare_first_resume_input,
        startup_policy=startup_policy,
        relative_plugin_state_path=coding_session_plugin_state_relative_path,
        bind_plugin_owners=bind_plugin_owners,
        capability_plugin_ids=capability_plugin_ids,
        attempt_type=CodingActivationAttemptV2,
        recovery_error=CodingResumeRecoveryRequired,
        with_plugins=with_plugins,
        prepare_plugin_state_root=prepare_coding_product_approval_state_root,
    )


class _EmbeddedResumeApprovalSubject(Protocol):
    def require_current_embedded_resume_subject(
        self, attempt: _ResumeIntentRead, *, approval_owner: InteractiveApprovalResolver | None = None,
    ) -> None: ...


_HostedApprovalScopeT = TypeVar("_HostedApprovalScopeT")
_HostedApprovalControlT = TypeVar("_HostedApprovalControlT")


@dataclass(frozen=True, slots=True)
class ResumePermissionRequestBuilder(Generic[IntentT, _HostedApprovalScopeT, _HostedApprovalControlT]):
    """Check the original Resume ingress and bind its exact Approval request."""

    label: str
    capability: str
    reason_prefix: str
    summary: str
    scope_domain: bytes
    request_domain: bytes
    attempt_type: type[IntentT]
    attempt_document: Callable[[IntentT], Mapping[str, object]]
    embedded_label: str
    embedded_actor: str
    embedded_owner: str
    embedded_root_type: Callable[[], type[_EmbeddedResumeApprovalSubject]]
    hosted_owner: str
    require_hosted_subject: Callable[[IntentT, _HostedApprovalScopeT | None, _HostedApprovalControlT | None], None]

    def request(
        self,
        attempt: IntentT,
        *,
        actor_id: str,
        expansion_codes: tuple[str, ...],
        action_id: str | None = None,
        execution_profile: EffectiveExecutionProfile | None = None,
        baseline_execution_profile: EffectiveExecutionProfile | None = None,
        policy_evaluator: NativeResumePolicy | None = None,
        hosted_subject_scope: _HostedApprovalScopeT | None = None,
        hosted_subject_control: _HostedApprovalControlT | None = None,
        embedded_subject_root: _EmbeddedResumeApprovalSubject | None = None,
    ) -> ApprovalRequest:
        label = self.label
        if not isinstance(attempt, self.attempt_type):
            raise TypeError(f"{label} confirmation requires an activation attempt")
        subject_owner = None
        if embedded_subject_root is not None:
            if type(embedded_subject_root) is not self.embedded_root_type():
                raise TypeError(f"{self.embedded_label} requires its original native Root")
            if hosted_subject_scope is not None or hosted_subject_control is not None:
                raise ValueError(f"{label} subject must have one original ingress")
            if actor_id != self.embedded_actor:
                raise PermissionError(f"{self.embedded_label} requires its original Root actor")
            embedded_subject_root.require_current_embedded_resume_subject(attempt)
            subject_owner = self.embedded_owner
        if hosted_subject_scope is not None or hosted_subject_control is not None:
            self.require_hosted_subject(attempt, hosted_subject_scope, hosted_subject_control)
            subject_owner = self.hosted_owner

        if not valid_resume_effect_codes(expansion_codes, required=True):
            raise ValueError(f"{label} permission expansion codes are invalid")
        if execution_profile is None and baseline_execution_profile is not None:
            raise ValueError(f"{label} baseline requires a current execution scope")
        if execution_profile is not None:
            observed = execution_profile_expansion_codes(
                execution_profile, baseline_execution_profile
            )
            expansion_codes = tuple(sorted({*expansion_codes, *observed}))
            if len(expansion_codes) > 16:
                raise ValueError(f"{label} permission expansion codes exceed their budget")
        arguments: dict[str, object] = {
            **self.attempt_document(attempt),
            "permissionExpansion": list(expansion_codes),
        }
        if subject_owner is not None:
            arguments["subjectOwner"] = subject_owner
        if policy_evaluator is not None:
            arguments["policyConfigurationFingerprint"] = self._policy_fingerprint(policy_evaluator)
        if execution_profile is not None:
            scope, fingerprint = self._execution_scope(execution_profile)
            arguments["executionScope"] = scope
            arguments["executionProfileFingerprint"] = fingerprint
            arguments["baselineExecutionProfileFingerprint"] = (
                self._execution_scope(baseline_execution_profile)[1]
                if baseline_execution_profile is not None else None
            )
        encoded = canonical_binding_bytes(arguments, name=f"{label} permission confirmation")
        fingerprint = sha256(self.request_domain + encoded).hexdigest()
        return ensure_approval_action_id(ApprovalRequest(
            tool_name="resume",
            actor_id=actor_id,
            action_id=action_id,
            action_fingerprint=fingerprint,
            arguments=arguments,
            policy_code="resume_permission_expansion",
            reason=self.reason_prefix + ", ".join(expansion_codes),
            session_grant=ApprovalGrantProposal(
                capability=self.capability,
                constraints=(("confirmationFingerprint", fingerprint),),
                summary=self.summary,
            ),
        ))

    def require_current_confirmation(
        self,
        confirmation: ApprovalConfirmation,
        owner: InteractiveApprovalResolver,
        *,
        attempt: IntentT,
        confirmed_attempt: IntentT,
        actor_id: str,
        expansion_codes: tuple[str, ...],
        hosted_subject_scope: _HostedApprovalScopeT | None,
        hosted_subject_control: _HostedApprovalControlT | None,
        embedded_subject_root: _EmbeddedResumeApprovalSubject | None,
        current_execution_profile: EffectiveExecutionProfile | None,
        execution_profile: EffectiveExecutionProfile | None,
        baseline_execution_profile: EffectiveExecutionProfile | None,
        current_policy_evaluator: NativeResumePolicy | None,
        policy_evaluator: NativeResumePolicy | None,
    ) -> None:
        """Recheck live subject and authority before borrowing the original approval."""
        label = self.label
        if attempt != confirmed_attempt:
            raise PermissionError(f"{label} permission confirmation target changed")
        if embedded_subject_root is not None:
            embedded_subject_root.require_current_embedded_resume_subject(attempt, approval_owner=owner)
        if hosted_subject_scope is not None or hosted_subject_control is not None:
            self.require_hosted_subject(attempt, hosted_subject_scope, hosted_subject_control)
        if (
            current_execution_profile is not None
            and type(current_execution_profile) is not EffectiveExecutionProfile
        ) or (
            execution_profile is not None and type(execution_profile) is not EffectiveExecutionProfile
        ):
            raise PermissionError(f"{label} execution scope is not a native profile")
        if current_execution_profile != execution_profile:
            raise PermissionError(f"{label} current execution scope is missing or changed")
        if (current_policy_evaluator is None) != (policy_evaluator is None):
            raise PermissionError(f"{label} current Policy is missing or unbound")
        if (
            current_policy_evaluator is not None
            and policy_evaluator is not None
            and self._policy_fingerprint(current_policy_evaluator)
            != self._policy_fingerprint(policy_evaluator)
        ):
            raise PermissionError(f"{label} current Policy configuration changed")
        expected = self.request(
            attempt,
            actor_id=actor_id,
            action_id=confirmation.request.action_id,
            expansion_codes=expansion_codes,
            execution_profile=execution_profile,
            baseline_execution_profile=baseline_execution_profile,
            policy_evaluator=policy_evaluator,
            hosted_subject_scope=hosted_subject_scope,
            hosted_subject_control=hosted_subject_control,
            embedded_subject_root=embedded_subject_root,
        )
        owner.require_current_confirmation(confirmation, request=expected)

    def _policy_fingerprint(self, policy: NativeResumePolicy) -> str:
        if type(policy) not in {PolicyEngine, PermissionProfilePolicyEvaluator}:
            raise TypeError(f"{self.label} requires the original native Policy observation entry")
        return policy.configuration_fingerprint()

    def _execution_scope(
        self, profile: EffectiveExecutionProfile,
    ) -> tuple[dict[str, object], str]:
        execution_profile_expansion_codes(profile, None)  # Native type/root budget.
        document: dict[str, object] = {
            "readableRoots": sorted(str(root) for root in profile.readable_roots),
            "writableRoots": sorted(str(root) for root in profile.writable_roots),
            "deniedRoots": sorted(str(root) for root in profile.denied_roots),
            "network": profile.network,
            "policyCode": profile.policy_code,
            "approvalActionId": profile.approval_action_id,
        }
        name = f"{self.label} execution scope"
        encoded = canonical_binding_bytes(document, name=name)
        if len(encoded) > 16 * 1024:
            raise ValueError(f"{name} exceeds its byte budget")
        return document, sha256(self.scope_domain + encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class ResumePermissionConfirmation(Generic[IntentT, _HostedApprovalScopeT, _HostedApprovalControlT]):
    """Borrow an exact native confirmation; never persist it as authority."""

    attempt: IntentT
    actor_id: str
    expansion_codes: tuple[str, ...]
    owner: InteractiveApprovalResolver
    confirmation: ApprovalConfirmation
    execution_profile: EffectiveExecutionProfile | None = None
    baseline_execution_profile: EffectiveExecutionProfile | None = None
    policy_evaluator: NativeResumePolicy | None = None
    hosted_subject_scope: _HostedApprovalScopeT | None = None
    hosted_subject_control: _HostedApprovalControlT | None = None
    embedded_subject_root: _EmbeddedResumeApprovalSubject | None = None

    @property
    def _approval_builder(self) -> ResumePermissionRequestBuilder[
        IntentT, _HostedApprovalScopeT, _HostedApprovalControlT,
    ]:
        raise NotImplementedError

    def require_current(
        self, attempt: IntentT,
        *, current_execution_profile: EffectiveExecutionProfile | None = None,
        current_policy_evaluator: NativeResumePolicy | None = None,
    ) -> None:
        self._approval_builder.require_current_confirmation(
            self.confirmation, self.owner,
            attempt=attempt,
            confirmed_attempt=self.attempt,
            actor_id=self.actor_id,
            expansion_codes=self.expansion_codes,
            hosted_subject_scope=self.hosted_subject_scope,
            hosted_subject_control=self.hosted_subject_control,
            embedded_subject_root=self.embedded_subject_root,
            current_execution_profile=current_execution_profile,
            execution_profile=self.execution_profile,
            baseline_execution_profile=self.baseline_execution_profile,
            current_policy_evaluator=current_policy_evaluator,
            policy_evaluator=self.policy_evaluator,
        )


@dataclass(frozen=True, slots=True)
class _ResumeRuntimeCandidate(Generic[IntentT]):
    attempt: IntentT
    consumer: object
    graph_generation: int
    receipt_fingerprint: str


@dataclass(frozen=True, slots=True)
class _ResumeRuntimePublication(Generic[IntentT]):
    candidate: _ResumeRuntimeCandidate[IntentT]
    input_record_id: str
    current_admission: Callable[[IntentT], None]
    current_epoch_settlement: Callable[[IntentT, Mapping[str, object]], None]


class _ResumeTranscriptLifecycle(Protocol):
    def sync_operation_scope(self) -> AbstractContextManager[None]: ...


class _ResumeBootstrapWriter(Protocol[IntentCo]):
    @property
    def _lifecycle_session(self) -> _ResumeTranscriptLifecycle: ...
    def _require_committed_resume_plan(
        self, attempt_id: str,
    ) -> tuple[IntentCo, _RecordedActivationPlan]: ...
    def require_no_unsettled_resume_activation(self) -> None: ...
    def is_persisted(self) -> bool: ...


_BootstrapWriterContra = TypeVar("_BootstrapWriterContra", contravariant=True)
_BootstrapWriterT = TypeVar("_BootstrapWriterT", bound=_ResumeBootstrapWriter[Any])
_BootstrapSelectionT = TypeVar("_BootstrapSelectionT")
_BootstrapSelectionContra = TypeVar("_BootstrapSelectionContra", contravariant=True)
_BootstrapSettingsContra = TypeVar("_BootstrapSettingsContra", contravariant=True)


class _ResumeFactoryBinder(Protocol[_BootstrapWriterContra, _BootstrapSelectionContra, _BootstrapSettingsContra]):
    def __call__(
        self,
        manager: _BootstrapWriterContra, /, *,
        selection: _BootstrapSelectionContra | None,
        worker_candidates: bool,
        worker_plugin_id: str | None,
        require_selected_plugin: bool,
        read_settings: Callable[[], _BootstrapSettingsContra | None],
        windows_candidate: Callable[[], bool],
    ) -> Callable[[], PackageProductRuntimeFactoryPort | None]: ...


@dataclass(frozen=True, slots=True)
class ResumeBootstrapAdmission(Generic[_ResumeCompositionT, IntentT, _PluginParentsT]):
    """Bind the original Writer and composition through an undelivered bootstrap."""

    manager: _ResumeBootstrapWriter[IntentT]
    attempt_id: str
    composition: _ResumeCompositionT
    current_admission: Callable[[IntentT], None]
    plugin_parents: _PluginParentsT | None = None
    worker_parent: ResumeEffectParentContextV1 | None = None
    effect_owner_ids: frozenset[str] | None = None
    _bootstrap_label: ClassVar[str]
    _composition_type: ClassVar[type[_FingerprintedComposition]]
    _resolve_composition: ClassVar[Callable[[str], _FingerprintedComposition]]
    _plugin_parents_type: ClassVar[type[object]]

    @classmethod
    def require_startup_inputs(
        cls,
        manager: _ResumeBootstrapWriter[IntentT],
        admission: Self | None,
        *,
        worker_selected: bool,
    ) -> None:
        """Admit ordinary startup or accept only the exact prepared Resume facts."""
        label = cls._bootstrap_label
        if admission is None:
            manager.require_no_unsettled_resume_activation()
            return
        if type(admission) is not cls:
            raise TypeError(f"{label} bootstrap requires its current admission context")
        if admission.plugin_parents is not None and type(admission.plugin_parents) is not cls._plugin_parents_type:
            raise TypeError(f"{label} Plugin parents require current Resume admission")
        worker_parent = admission.worker_parent
        if worker_parent is not None and (
            type(worker_parent) is not ResumeEffectParentContextV1
            or worker_parent.owner_id != WORKER_RESUME_EFFECT_OWNER_ID
            or not worker_selected
        ):
            raise TypeError(f"{label} Worker parent requires one selected Worker")
        effect_owner_ids = admission.effect_owner_ids
        if effect_owner_ids is not None and (
            type(effect_owner_ids) is not frozenset
            or any(type(item) is not str for item in effect_owner_ids)
        ):
            raise TypeError(f"{label} effect owners require current Resume admission")

    def require_startup_participation(
        self,
        *,
        plugins_selected: bool,
        worker_selected: bool,
        changed: Callable[[tuple[str, ...]], Exception],
    ) -> None:
        """Rejoin the admitted parents to the actual startup participants."""
        if self.effect_owner_ids is not None and self.effect_owner_ids != native_resume_effect_owner_ids(
            plugins=plugins_selected, worker=worker_selected,
        ):
            raise changed(("resume_plugin_participation_changed",))
        if self.plugin_parents is not None and not plugins_selected:
            raise ValueError(f"{self._bootstrap_label} Plugin parents require selected capability Plugins")

    @classmethod
    async def construct_candidate(
        cls,
        *,
        session_manager: _BootstrapWriterT,
        attempt_id: str,
        composition_set: _ResumeCompositionT,
        require_current_admission: Callable[[IntentT], None],
        canonical_plan: Callable[[_ResumeCompositionT], _ResumeCompositionT],
        bind_factory: _ResumeFactoryBinder[_BootstrapWriterT, _BootstrapSelectionT, SettingsManager],
        windows_candidate: Callable[[], bool],
        read_builder: Callable[[], Callable[..., _SessionT]],
        cleanup_error: type[ResumeContinuationCleanupFailure],
        agent_factory: Callable[..., object],
        product_owner_selection: _BootstrapSelectionT | None = None,
        worker_candidates: bool = False,
        worker_candidate_plugin_id: str | None = None,
        resume_plugin_parents: _PluginParentsT | None = None,
        resume_worker_parent: ResumeEffectParentContextV1 | None = None,
        resume_effect_owner_ids: frozenset[str] | None = None,
        services: BootstrapServices | None = None,
        model: Model | ModelSelection | None = None,
        thinking_level: ThinkingLevel | None = None,
        stream_fn: StreamFn | None = None,
        tools: list[ToolDefinition] | None = None,
        output_capture_factory: ExecCaptureFactory | None = None,
        no_tools: NoToolsMode | bool | None = None,
        allowed_tool_names: list[str] | ToolSelection | None = ToolSelection.ALL,
        approval_resolver: InteractiveApprovalResolver | None = None,
        tool_policy_evaluator: PolicyEvaluator | None = None,
    ) -> _SessionT:
        """Own Package selection, Writer admission and cleanup before Session delivery."""
        manager = session_manager
        build = read_builder()
        acquire_factory = bind_factory(
            manager, selection=product_owner_selection, worker_candidates=worker_candidates,
            worker_plugin_id=worker_candidate_plugin_id, require_selected_plugin=resume_worker_parent is not None,
            read_settings=lambda: None if services is None else services.settings_manager,
            windows_candidate=windows_candidate,
        )
        composition = canonical_plan(composition_set)
        admission = cls(
            manager, attempt_id, composition, require_current_admission,
            plugin_parents=resume_plugin_parents, worker_parent=resume_worker_parent,
            effect_owner_ids=resume_effect_owner_ids,
        )

        def admit() -> None:
            admission.require(manager, composition)

        with guard_unbound_factory(admit=admit, acquire=acquire_factory) as factory:
            admit()
            candidate = build_session_with_factory(build, manager, factory, {
                "services": services,
                "model": model,
                "thinking_level": thinking_level,
                "stream_fn": stream_fn,
                "tools": tools,
                "output_capture_factory": output_capture_factory,
                "no_tools": no_tools,
                "agent_factory": agent_factory,
                "allowed_tool_names": allowed_tool_names,
                "approval_resolver": approval_resolver,
                "tool_policy_evaluator": tool_policy_evaluator,
                "worker_candidate_plugin_id": worker_candidate_plugin_id,
                "composition_set": admission.composition,
                "composition_set_explicit": True,
                "_resume_bootstrap_admission": admission,
            })
        async with cleanup_error.guard_candidate_handoff(
            candidate, cleanup_note=f"{cls._bootstrap_label} candidate cleanup also failed: "
        ):
            admit()
        return candidate

    def require(
        self, manager: _ResumeBootstrapWriter[IntentT],
        composition: _ResumeCompositionT,
    ) -> _ResumeCompositionT:
        label = self._bootstrap_label
        if manager is not self.manager or composition != self.composition:
            raise ValueError(f"{label} bootstrap admission belongs to another candidate")
        with manager._lifecycle_session.sync_operation_scope():
            attempt, plan = manager._require_committed_resume_plan(self.attempt_id)
            if (
                not isinstance(composition, self._composition_type)
                or type(self)._resolve_composition(composition.set_id) != composition
                or composition.set_id != plan.composition_comparison.candidate_set_id
                or composition.fingerprint != plan.composition_comparison.candidate_fingerprint
            ):
                raise ValueError(f"{label} bootstrap composition differs from its Writer Plan")
            if not callable(self.current_admission) or inspect.iscoroutinefunction(self.current_admission):
                raise TypeError(f"{label} bootstrap admission must be synchronous")
            invoke_current_admission(
                lambda: self.current_admission(attempt),
                invalid_return=f"{label} bootstrap admission must return None",
            )
        return composition


class _ResumeTranscript(Protocol[IntentCo]):
    @property
    def _lifecycle_session(self) -> _ResumeTranscriptLifecycle: ...
    @property
    def resume_runtime_publication_pending(self) -> bool: ...
    def require_no_unsettled_resume_activation(self) -> None: ...
    def mark_composition_startup_prepared(self) -> None: ...
    async def prepare_resume_activation_guard(self) -> None: ...
    def _resume_input_digest(self, message: UserMessage) -> str: ...
    def _require_resume_runtime_preparation(self, attempt_id: str) -> IntentCo: ...
    def _require_resume_staged_input(
        self, attempt_id: str, message: UserMessage
    ) -> None: ...
    def _require_committed_resume_input(
        self, attempt_id: str, record_id: str
    ) -> tuple[IntentCo, object]: ...
    def _project_committed_resume_history_view(
        self, attempt_id: str, record_id: str, *, target: Path,
        history: _ResumeViewHistory, input_changed: Callable[[], bool],
        project: Callable[[list[AgentTranscriptRecord]], _ResumeViewProjectionT],
    ) -> _ResumeViewProjectionT: ...
    async def _verify_resume_publication_input(
        self, attempt_id: str, record_id: str
    ) -> IntentCo: ...
    def _publish_resume_runtime(self, attempt_id: str, record_id: str) -> None: ...


class _ExternalCompositionEvidence(Protocol):
    @property
    def product_composition(self) -> ProductCompositionCompilation: ...


class _PreparedSessionReceiptSources(Protocol):
    @property
    def primary(self) -> _ManagedBaseRuntime | None: ...

    @property
    def capabilities(self) -> _PublishedCapabilityComposition | None: ...

    @property
    def workspace_witness(self) -> _SelectionWitness | None: ...

    @property
    def base(self) -> _PreparedBaseSession | None: ...

    @property
    def external(self) -> _ExternalCompositionEvidence | None: ...

    @property
    def worker(self) -> _WorkerCompositionEvidence | None: ...


class _WorkerCompositionEvidence(Protocol):
    @property
    def activation_receipt(self) -> ProductWorkerActivationReceiptV1 | None: ...

    @property
    def resume_settlement(self) -> CodingWorkerResumeSettlementBinding | None: ...


class _SelectionWitness(Protocol):
    def assert_current(self) -> None: ...


class _DeferredSelectionSlot(Protocol):
    @property
    def active(self) -> _SelectionWitness | None: ...


_PublishedResumeSessionCo = TypeVar(
    "_PublishedResumeSessionCo", bound="_ResumeContinuationSession[Any]", covariant=True,
)


class _PublishedResumeInput(Protocol[_PublishedResumeSessionCo]):
    @property
    def session(self) -> _PublishedResumeSessionCo: ...
    @property
    def attempt_id(self) -> str: ...
    @property
    def input_record_id(self) -> str: ...


class _ResumeContinuationSession(AgentProductSession, Generic[IntentT]):
    """Same Session, locks and owners; explicitly selected by a Product binding.

    Product policy hooks are synchronous at their original effect/decision
    points. Graph and committed-input execution remain the existing owners.
    """

    _resume_label: ClassVar[str]
    _resume_recovery_error: ClassVar[type[RuntimeError]]
    _resume_candidate_fingerprint_domain: ClassVar[str]
    _session_startup_evidence: ClassVar[CompositionStartupEvidence]
    _session_plugin_restart: ClassVar[SessionPluginRestartPolicy]
    _runtime_claim_prefix: ClassVar[str]
    _composition_catalog_schema: ClassVar[str]
    _missing_composition_receipt_plan: ClassVar[str]
    _composition_session_info_key: ClassVar[str | None] = None
    _product_session_selection: ProductSessionSelection

    @property
    def execution_available(self) -> bool:
        return (
            super().execution_available
            and not self._resume_transcript.resume_runtime_publication_pending
        )

    def observe_plugin_selection(self) -> SessionPluginPins | None:
        """Observe the current binding without resolving or refreshing any owner."""
        return self._observe_plugin_pins(diagnostics=False)

    def observe_plugin_diagnostics(self) -> SessionPluginPins | None:
        return self._observe_plugin_pins(diagnostics=True)

    def _observe_plugin_pins(self, *, diagnostics: bool) -> SessionPluginPins | None:
        from .plugin_lifecycle.selection import observe_pins

        selected = getattr(self, "_product_session_selection", None)
        if selected is None or not self.execution_available or getattr(self, "_plugin_startup_notice", None):
            return None
        base = self._read_profile_base()
        slot = self._deferred_tool_slot
        return observe_pins(
            selected, base_id=self._session_plugin_restart.base_plugin_id,
            base_lease=base.management_lease if base is not None else None,
            capabilities=self._read_profile_capabilities(),
            deferred=slot is not None,
            deferred_id=getattr(self, "_language_server_plugin_id", None),
            active_generation=slot.active if slot is not None else None,
            diagnostics=diagnostics,
        )

    def _get_builtin_session_info(self) -> dict[str, object]:
        info = super()._get_builtin_session_info()
        if key := self._composition_session_info_key:
            info[key] = self._session_startup_evidence.describe(self.session_manager)
        return info

    def _require_session_operation_admission(self) -> None:
        self._resume_transcript.require_no_unsettled_resume_activation()
        publication = getattr(self, "_resume_publication", None)
        if publication is not None:
            self._require_current_resume_publication(publication)

    def _is_current_model_call_session(self) -> bool:
        if not super()._is_current_model_call_session():
            return False
        publication = getattr(self, "_resume_publication", None)
        if publication is not None:
            self._require_current_resume_publication(publication)
        return True

    async def prepare_model_call_runtime(self) -> None:
        await self._resume_transcript.prepare_resume_activation_guard()
        publication = self._resume_publication
        if publication is not None:
            self._require_current_resume_publication(publication)
            await super().prepare_model_call_runtime()
            self._require_current_resume_publication(publication)
            return
        self._require_current_runtime_selection()
        self._claim_runtime_owners()
        await super().prepare_model_call_runtime()
        self._activate_prepared_runtime_tools()
        self._require_session_owner_generation_evidence()
        await self._record_session_startup()
        self._mark_runtime_preflight_complete()

    def _bind_prepared_session_profile(
        self,
        transcript: ProductTranscriptSession,
        *,
        plugins: _PreparedSessionReceiptSources,
        selection: ProductSessionSelection,
        base_plugin_id: str,
        product_label: str,
        publish_access: Callable[[_PublishedCapabilityComposition], None] | None = None,
    ) -> tuple[_OwnerPublicationHooks, ...]:
        """Bind startup publication and Resume to the same original owners before graph IO."""
        self._product_session_selection = selection
        self._receipt_base = plugins.base.compilation if plugins.base is not None else None
        self._receipt_external = plugins.external
        self._coding_capability_plugin_assembly = plugins.capabilities
        self._coding_base_plugin_assembly = plugins.primary
        self.coding_product_workspace_witness = plugins.workspace_witness
        self._receipt_worker = plugins.worker
        self._desired_preflight_completed = False
        self._worker_turn_tool_lease = None
        self._composition_startup_lock = asyncio.Lock()
        self._resume_runtime_preparation_lock = asyncio.Lock()
        self._resume_graph_attempt_id: str | None = None
        self._resume_candidate: _ResumeRuntimeCandidate[IntentT] | None = None
        self._resume_publication: _ResumeRuntimePublication[IntentT] | None = None
        self._resume_dispatch_claimed = False
        self._resume_input_commit_claimed = False
        self._resume_input_preflight_claimed = False
        self._resume_preflight_input_digest: str | None = None
        # Model settings can be saved before the first input prepares the Session.
        self._composition_had_entries_at_construction = any(
            entry.kind not in {MODEL_SELECTION_KIND, THINKING_SELECTION_KIND}
            for entry in transcript.get_entries()
        )
        return self._bind_profile_owner_publications(
            read_base=lambda: self._coding_base_plugin_assembly,
            read_capabilities=lambda: self._coding_capability_plugin_assembly,
            base_plugin_id=base_plugin_id,
            product_label=product_label,
            publish_access=publish_access,
        )

    @property
    def _resume_transcript(self) -> _ResumeTranscript[IntentT]:
        raise NotImplementedError

    def _prepare_resource_refresh(self) -> None:
        self._session_plugin_restart.require_management_current(
            self._read_profile_capabilities(),
            self._coding_base_plugin_assembly,
            record=self._record_runtime_diagnostic,
        )
        super()._prepare_resource_refresh()

    async def _dispose_session_runtime_profile(self) -> None:
        await self._retire_session_profile_owners(
            diagnostic_prefix=self._session_plugin_restart.product_label,
        )

    def _require_current_runtime_selection(self) -> None:
        workspace = self.coding_product_workspace_witness
        if workspace is not None:
            workspace.assert_current()
        failure = partial(
            self._session_plugin_restart.selection_failure,
            record=self._record_runtime_diagnostic,
        )
        self._product_session_selection.require_current(
            failure, check_desired=not self._desired_preflight_completed,
        )
        # Resolve the active generation after the package owners have been checked.
        slot = cast("_DeferredSelectionSlot | None", self._deferred_tool_slot)
        active = slot.active if slot is not None else None
        if active is not None:
            from ..package_product._selected_plugin_revisions import (
                translate_selection_failure,
            )

            with translate_selection_failure(failure, "deferred"):
                active.assert_current()

    def _claim_runtime_owners(self) -> None:
        claim_prepared_session_owners(
            capabilities=self._read_profile_capabilities(),
            runtime_claim_id=(
                self._runtime_claim_prefix + self.session_manager.get_header().conversation_id
            ),
            read_legacy_base=lambda: self._coding_base_plugin_assembly,
            has_deferred_capability=lambda: self._deferred_tool_slot is not None,
        )

    def _session_startup_plan(self) -> _FingerprintedComposition | None:
        raise NotImplementedError

    def _has_session_startup_worker(self) -> bool:
        return self._receipt_worker is not None

    async def _preflight_worker_preparation(self, catalog_snapshot: object | None) -> None:
        if not self._has_session_startup_worker():
            return
        attempt_id = self._resume_graph_attempt_id
        if attempt_id is not None:
            self._resume_transcript._require_resume_runtime_preparation(attempt_id)
            self._require_current_runtime_selection()
            self._build_resume_composition_receipt(prepared_catalog_snapshot=catalog_snapshot)
            return
        await self._record_session_startup(
            existing_only=True, prepared_catalog_snapshot=catalog_snapshot
        )

    async def _record_session_startup(
        self, *, existing_only: bool = False, prepared_catalog_snapshot: object | None = None,
    ) -> None:
        async with self._composition_startup_lock:
            plan = self._session_startup_plan()
            if plan is None or not self.session_manager.persist:
                return
            await self._session_startup_evidence.publish(
                self.session_manager,
                set_id=plan.set_id,
                existing_only=existing_only,
                had_entries_at_construction=lambda: self._composition_had_entries_at_construction,
                build_current_receipt=lambda: self._build_resume_composition_receipt(
                    prepared_catalog_snapshot=prepared_catalog_snapshot
                ),
                mark_prepared=self._resume_transcript.mark_composition_startup_prepared,
            )

    def _require_resume_worker_effect_settlement(self, attempt: IntentT) -> None:
        from ._worker_provider import _require_coding_worker_resume_settlement

        binding = self._receipt_worker
        _require_coding_worker_resume_settlement(
            attempt, None if binding is None else binding.resume_settlement,
        )

    def _mark_runtime_preflight_complete(self) -> None:
        self._desired_preflight_completed = True

    def _build_resume_composition_receipt(
        self, *, prepared_catalog_snapshot: object | None = None,
    ) -> dict[str, object]:
        """Observe the selected owners without reading history or leasing execution."""
        plan = self._session_startup_plan()
        if plan is None:
            raise ValueError(self._missing_composition_receipt_plan)
        external = self._receipt_external
        worker = self._receipt_worker
        return observe_session_composition_evidence(
            self._product_session_selection,
            set_id=plan.set_id,
            plan_fingerprint=plan.fingerprint,
            base=self._receipt_base,
            external=external.product_composition if external is not None else None,
            capability=self._read_profile_capabilities(),
            base_publication=self._base_owner_publication,
            capability_publication=self._capability_owner_publication,
            catalog_snapshot=(
                prepared_catalog_snapshot
                if prepared_catalog_snapshot is not None
                else self._resource_catalog_snapshot
            ),
            catalog_schema=self._composition_catalog_schema,
            worker_receipt=worker.activation_receipt if worker is not None else None,
        )

    async def _prepare_resume_runtime_graph(
        self,
        *,
        attempt_id: str,
        require_current_admission: Callable[[IntentT], None],
    ) -> dict[str, object]:
        """Prepare current owners for one committed intent, keeping execution fenced.

        The activation coordinator supplies live subject/policy admission. This
        path returns current observations; it does not commit input, activate
        the Worker turn Tool or publish Product execution readiness.
        """

        manager = self._resume_transcript

        def require_current() -> None:
            # Graph rollback can retire this same Transcript Writer. Never hold
            # its operation scope across graph awaits or retirement would wait
            # for the operation that is itself waiting for retirement.
            with manager._lifecycle_session.sync_operation_scope():
                attempt = manager._require_resume_runtime_preparation(attempt_id)
                self._require_candidate_preparation_admission(
                    lambda: require_current_admission(attempt)
                )
                self._require_current_runtime_selection()

        async with self._resume_runtime_preparation_lock:
            self._require_candidate_preparation_admission(require_current)
            self._resume_graph_attempt_id = attempt_id
            try:
                self._claim_runtime_owners()
                await self._prepare_candidate_session_graph(
                    require_current_admission=require_current
                )
                self._require_session_owner_generation_evidence()
                require_current()
                receipt = self._build_resume_composition_receipt()
                self._resume_candidate = _ResumeRuntimeCandidate(
                    manager._require_resume_runtime_preparation(attempt_id),
                    self._model_call_consumer,
                    self._capability_graph_runtime.generation,
                    fingerprint_catalog_value(self._resume_candidate_fingerprint_domain, receipt),
                )
                return receipt
            except BaseException:
                self._execution_preparation_failed = True
                raise
            finally:
                self._resume_graph_attempt_id = None

    async def _prepare_resume_first_user_input(
        self,
        text: str,
        *,
        attempt_id: str,
        require_current_admission: Callable[[IntentT], None],
        images: list[ImagePart] | None = None,
    ) -> UserMessage:
        """Prepare one current input through original prompt/Resource owners.

        Formal preparation requires the locally committed intent and prepared
        graph. It does not stage or commit a UserMessage, execute commands,
        publish a runtime or run a model. The coordinator still owns those steps.
        """

        from loushang.harness.runtime.turn import TurnInput

        if not isinstance(text, str) or (not text.strip() and not images):
            raise ValueError(f"{self._resume_label} requires nonempty user input")
        manager = self._resume_transcript
        async with self._resume_runtime_preparation_lock:
            candidate = self._resume_candidate
            if candidate is None or candidate.attempt.attempt_id != attempt_id:
                raise self._resume_recovery_error("runtime.candidate_unverified")
            if (
                self._resume_input_preflight_claimed
                or self._resume_input_commit_claimed
            ):
                raise self._resume_recovery_error("input.preflight_already_claimed")

            def require_current() -> None:
                with manager._lifecycle_session.sync_operation_scope():
                    manager._require_resume_runtime_preparation(attempt_id)
                    self._require_candidate_preparation_admission(
                        lambda: require_current_admission(candidate.attempt),
                    )
                    self._require_resume_candidate(candidate)
                    self._require_candidate_preparation_admission(
                        lambda: require_current_admission(candidate.attempt),
                    )

            require_current()
            commands = self._composition.command_controller
            if (
                commands.extract_extension_command_invocation(text) is not None
                or commands.extract_builtin_command_invocation(text) is not None
            ):
                raise self._resume_recovery_error(
                    "input.command_requires_separate_admission"
                )
            self._resume_input_preflight_claimed = True
            evidence_owner = object()
            try:
                message = await self._composition.session_runtime.prompt_controller.prepare_user_message(
                    TurnInput(
                        text=text,
                        attachments=None if images is None else list(images),
                        source="resume",
                    ),
                    evidence_owner=evidence_owner,
                )
                require_current()
                self._resume_preflight_input_digest = self._resume_transcript._resume_input_digest(
                    message
                )
                return message
            except BaseException:
                self._request_evidence_runtime.discard_owner(evidence_owner)
                self._execution_preparation_failed = True
                raise

    async def _commit_resume_first_user_input(
        self,
        message: UserMessage,
        *,
        attempt_id: str,
        require_current_admission: Callable[[IntentT], None],
    ) -> str:
        """Commit the staged fixed input through native Request Evidence owners.

        This initial route is claimed once, including unknown outcomes. The
        coordinator must use durable lookup for recovery and still settle the
        current epoch before publication or model dispatch.
        """

        if not isinstance(message, UserMessage):
            raise TypeError(f"{self._resume_label} input requires a UserMessage")
        manager = self._resume_transcript
        async with self._resume_runtime_preparation_lock:
            candidate = self._resume_candidate
            if candidate is None or candidate.attempt.attempt_id != attempt_id:
                raise self._resume_recovery_error("runtime.candidate_unverified")
            if self._resume_input_commit_claimed:
                raise self._resume_recovery_error("input.commit_already_claimed")
            if (
                self._resume_preflight_input_digest is not None
                and manager._resume_input_digest(message)
                != self._resume_preflight_input_digest
            ):
                raise self._resume_recovery_error("input.preflight_payload_changed")
            with manager._lifecycle_session.sync_operation_scope():
                manager._require_resume_runtime_preparation(attempt_id)
                manager._require_resume_staged_input(attempt_id, message)
                self._require_candidate_preparation_admission(
                    lambda: require_current_admission(candidate.attempt),
                )
                self._require_resume_candidate(candidate)
                self._require_candidate_preparation_admission(
                    lambda: require_current_admission(candidate.attempt),
                )
            self._resume_input_commit_claimed = True
            try:
                record_id = await self._composition.session_runtime.agent_event_router.commit_prepared_user_message(
                    message
                )
                with manager._lifecycle_session.sync_operation_scope():
                    manager._require_committed_resume_input(attempt_id, record_id)
                    self._require_candidate_preparation_admission(
                        lambda: require_current_admission(candidate.attempt),
                    )
                    self._require_resume_candidate(candidate)
                    self._require_candidate_preparation_admission(
                        lambda: require_current_admission(candidate.attempt),
                    )
                return record_id
            except BaseException:
                self._execution_preparation_failed = True
                raise

    def _require_resume_candidate(
        self,
        candidate: _ResumeRuntimeCandidate[IntentT],
    ) -> dict[str, object]:
        if (
            not super().execution_available
            or self._resume_candidate is not candidate
            or candidate.consumer is None
            or self._model_call_consumer is not candidate.consumer
            or self._capability_graph_runtime.is_closed
            or self._capability_graph_runtime.generation != candidate.graph_generation
        ):
            raise self._resume_recovery_error("runtime.candidate_changed")
        self._require_current_runtime_selection()
        self.require_current_capability_component_activations()
        receipt = self._build_resume_composition_receipt()
        if fingerprint_catalog_value(
            self._resume_candidate_fingerprint_domain, receipt
        ) != candidate.receipt_fingerprint:
            raise self._resume_recovery_error("runtime.candidate_changed")
        return receipt

    def _require_current_resume_publication(
        self,
        publication: _ResumeRuntimePublication[IntentT],
    ) -> None:
        candidate = publication.candidate
        with self._resume_transcript._lifecycle_session.sync_operation_scope():
            attempt, _ = self._resume_transcript._require_committed_resume_input(
                candidate.attempt.attempt_id,
                publication.input_record_id,
            )
            self._require_candidate_preparation_admission(
                lambda: publication.current_admission(attempt)
            )
            receipt = self._require_resume_candidate(candidate)
            self._require_candidate_preparation_admission(
                lambda: publication.current_admission(attempt)
            )
            self._require_resume_worker_effect_settlement(attempt)
            self._require_candidate_preparation_admission(
                lambda: publication.current_admission(attempt)
            )
            self._require_candidate_preparation_admission(
                lambda: publication.current_epoch_settlement(attempt, receipt),
            )
            self._require_candidate_preparation_admission(
                lambda: publication.current_admission(attempt)
            )
            self._require_resume_candidate(candidate)
            self._require_candidate_preparation_admission(
                lambda: publication.current_admission(attempt)
            )

    async def _publish_resume_runtime(
        self,
        *,
        attempt_id: str,
        input_record_id: str,
        require_current_admission: Callable[[IntentT], None],
        require_current_epoch_settlement: Callable[
            [IntentT, Mapping[str, object]], None
        ],
    ) -> None:
        """Publish a prepared graph after exact durable input and live owner checks.

        The activation coordinator owns current grants and native effect
        settlement. Historical Binding and these local observations grant none.
        Publication is in memory; recovery must acquire fresh owner authority.
        """

        manager = self._resume_transcript
        async with self._resume_runtime_preparation_lock:
            candidate = self._resume_candidate
            if candidate is None or candidate.attempt.attempt_id != attempt_id:
                raise self._resume_recovery_error("runtime.candidate_unverified")
            if self._resume_publication is not None:
                raise self._resume_recovery_error("runtime.already_published")
            with manager._lifecycle_session.sync_operation_scope():
                manager._require_committed_resume_input(attempt_id, input_record_id)
                self._require_candidate_preparation_admission(
                    lambda: require_current_admission(candidate.attempt),
                )
                self._require_resume_candidate(candidate)
                self._require_candidate_preparation_admission(
                    lambda: require_current_admission(candidate.attempt)
                )
            await manager._verify_resume_publication_input(attempt_id, input_record_id)
            publication = _ResumeRuntimePublication(
                candidate,
                input_record_id,
                require_current_admission,
                require_current_epoch_settlement,
            )
            self._require_current_resume_publication(publication)
            with manager._lifecycle_session.sync_operation_scope():
                try:
                    self._activate_prepared_runtime_tools()
                    self._require_current_resume_publication(publication)
                    manager._publish_resume_runtime(attempt_id, input_record_id)
                    self._resume_publication = publication
                    self._mark_runtime_preflight_complete()
                except BaseException:
                    self._execution_preparation_failed = True
                    raise

    def _consume_restore_command(self, attempt_id: str, record_id: str) -> None:
        """Claim a verified management input without entering the model dispatch path."""
        from loushang.harness.transcript.profile import is_restore_receipt

        publication = self._resume_publication
        leaf = self.session_manager.get_leaf_entry()
        if (
            publication is None or self._resume_dispatch_claimed
            or publication.candidate.attempt.attempt_id != attempt_id
            or publication.input_record_id != record_id
            or leaf is None or leaf.record_id != record_id or not is_restore_receipt(leaf)
        ):
            self._execution_preparation_failed = True
            raise self._resume_recovery_error("input.command_unverified")
        try:
            self._require_current_resume_publication(publication)
            self._resume_dispatch_claimed = True
            self._refresh_agent_messages()
        except BaseException:
            self._execution_preparation_failed = True
            raise

    async def _run_published_resume_input(
        self, *, attempt_id: str, input_record_id: str,
        interrupt_requested: Callable[[], bool] | None = None,
    ) -> None:
        """Consume the published input once through the original Host/Agent loop.

        No prompt submission or user append occurs here. The original Model
        Input transport barrier remains installed. A claimed run is never
        automatically replayed after an error, cancellation or unknown outcome.
        """

        publication = self._resume_publication
        if (
            publication is None
            or publication.candidate.attempt.attempt_id != attempt_id
            or publication.input_record_id != input_record_id
        ):
            raise self._resume_recovery_error("model.publication_unverified")
        if self._resume_dispatch_claimed:
            raise self._resume_recovery_error("model.dispatch_already_claimed")
        await self.prepare_model_call_runtime()
        original_options: CallOptions | None = None
        claimed_here = False

        def prepare_current_input() -> None:
            nonlocal original_options, claimed_here
            self._require_current_resume_publication(publication)
            if (
                self._resume_dispatch_claimed
                or self.session_manager.leaf_id != input_record_id
                or self.agent.has_queued_messages()
                or self._composition.retry_runtime.is_retrying
            ):
                raise self._resume_recovery_error("model.input_not_current")
            self._refresh_agent_messages()
            if (
                not self.agent.state.messages
                or getattr(self.agent.state.messages[-1], "role", None) != "user"
            ):
                raise self._resume_recovery_error("model.input_not_current")
            original_options = self.agent.call_options
            self.agent.call_options = replace(
                original_options, retry=RetryOptions(max_attempts=1)
            )
            self._resume_dispatch_claimed = claimed_here = True

        def confirmed_interrupt() -> bool:
            # A user stop can end a live turn after publication. Never treat an
            # unrelated task cancellation or unrecorded outcome as a clean stop.
            if interrupt_requested is None or not interrupt_requested():
                return False
            leaf = self.session_manager.get_leaf_entry()
            return (
                leaf is not None and leaf.record_id != input_record_id
                and isinstance(leaf.payload, AssistantMessage)
                and leaf.payload.stop_reason == "aborted"
            )

        try:
            await self._composition.session_runtime.run_committed_input(
                prepare_current_input=prepare_current_input
            )
            last_assistant = next(
                (
                    message
                    for message in reversed(self.agent.state.messages)
                    if getattr(message, "role", None) == "assistant"
                ),
                None,
            )
            if claimed_here and (
                last_assistant is None
                or getattr(last_assistant, "stop_reason", None) in {"error", "aborted"}
            ) and not confirmed_interrupt():
                self._execution_preparation_failed = True
        except asyncio.CancelledError:
            if claimed_here and not confirmed_interrupt():
                self._execution_preparation_failed = True
            raise
        except BaseException:
            if claimed_here:
                self._execution_preparation_failed = True
            raise
        finally:
            if original_options is not None:
                self.agent.call_options = original_options


_SessionT = TypeVar("_SessionT", bound=_ResumeContinuationSession[Any])
_QueryT = TypeVar("_QueryT")
_ResumeProductSelectionT = TypeVar("_ResumeProductSelectionT")
_ResumeCleanupSession = _ResumeContinuationSession[Any]
_ResumeCleanupWriter = _ResumeContinuationTranscript[Any, Any, Any, Any, Any]
_ResumeCleanupOwner = _ResumeCleanupSession | _ResumeCleanupWriter


_CandidateWriterContra = TypeVar("_CandidateWriterContra", contravariant=True)
_CandidatePlanContra = TypeVar("_CandidatePlanContra", contravariant=True)
_CandidateIntentCo = TypeVar("_CandidateIntentCo", bound=_ResumeIntentRead, covariant=True)
_CandidateParentsContra = TypeVar("_CandidateParentsContra", contravariant=True)
_CandidateSelectionContra = TypeVar("_CandidateSelectionContra", contravariant=True)
_CandidateSessionCo = TypeVar("_CandidateSessionCo", covariant=True)


class _ResumeCandidateBuilder(Protocol[
    _CandidateWriterContra, _CandidatePlanContra, _CandidateIntentCo,
    _CandidateParentsContra, _CandidateSelectionContra, _CandidateSessionCo,
]):
    def __call__(
        self, *, session_manager: _CandidateWriterContra, composition_set: _CandidatePlanContra,
        attempt_id: str, require_current_admission: Callable[[_CandidateIntentCo], None],
        resume_plugin_parents: _CandidateParentsContra | None,
        resume_worker_parent: ResumeEffectParentContextV1 | None,
        resume_effect_owner_ids: frozenset[str] | None,
        product_owner_selection: _CandidateSelectionContra | None,
        worker_candidates: bool, worker_candidate_plugin_id: str | None,
        services: BootstrapServices | None, model: Model | ModelSelection | None,
        thinking_level: ThinkingLevel | None, stream_fn: StreamFn | None,
        tools: list[ToolDefinition] | None, output_capture_factory: ExecCaptureFactory | None,
        no_tools: NoToolsMode | bool | None, allowed_tool_names: list[str] | ToolSelection | None,
        approval_resolver: InteractiveApprovalResolver | None, tool_policy_evaluator: PolicyEvaluator | None,
    ) -> Awaitable[_CandidateSessionCo]: ...


async def _dispose_resume_candidate(
    owner: _ResumeCleanupOwner, original_error: BaseException, *, is_session: bool,
) -> None:
    if is_session:
        session = cast(_ResumeCleanupSession, owner)
        cleanup = get_session_construction_cleanup(original_error)
        if cleanup is not None and cleanup.owns_session(session):
            await cleanup.retry_cleanup()
        else:
            await session.dispose()
    else:
        await cast(_ResumeCleanupWriter, owner).dispose_runtime_profile()


class ResumeContinuationCleanupFailure(RuntimeError):
    """Retain the original undelivered Session or Writer for cleanup retry."""

    _cleanup_label: ClassVar[str]

    def __init__(
        self,
        *,
        original_owner: _ResumeCleanupOwner,
        original_error: BaseException,
        cleanup_error: BaseException,
    ) -> None:
        super().__init__(f"{self._cleanup_label} continuation cleanup remains pending")
        self.original_owner = original_owner
        self.original_error = original_error
        self.cleanup_error = cleanup_error
        self._is_session = isinstance(original_owner, _ResumeContinuationSession)

    async def retry_cleanup(self) -> None:
        await _dispose_resume_candidate(
            self.original_owner, self.original_error, is_session=self._is_session,
        )

    @classmethod
    def retain_resume_cleanup_failure(
        cls,
        *,
        original_owner: _ResumeCleanupOwner,
        original_error: BaseException,
        cleanup_error: BaseException,
    ) -> Self:
        """Fence the admitting factory before retaining its exact owner."""
        writer = (
            cast(_ResumeCleanupWriter, original_owner._resume_transcript)
            if isinstance(original_owner, _ResumeContinuationSession)
            else original_owner
        )
        try:
            type(writer)._factory_for_persistence(True).fence()
        except BaseException as fence_error:
            original_error.add_note(
                f"Original {cls._cleanup_label} factory fencing also failed: {fence_error!r}"
            )
        return cls(
            original_owner=original_owner,
            original_error=original_error,
            cleanup_error=cleanup_error,
        )

    @classmethod
    async def discard_candidate(
        cls,
        session: _ResumeCleanupSession | None,
        original_error: BaseException,
        *,
        manager: _ResumeCleanupWriter | None = None,
        cleanup_note: str | None = None,
    ) -> None:
        """Dispose the original candidate and retain its owner on failure."""
        if session is None and manager is not None:
            cleanup = get_session_construction_cleanup(original_error)
            candidate = cleanup.candidate if cleanup is not None else None
            if isinstance(candidate, _ResumeContinuationSession) and candidate._resume_transcript is manager:
                session = candidate
        owner = session if session is not None else manager
        if owner is None:
            return
        try:
            await _dispose_resume_candidate(owner, original_error, is_session=session is not None)
        except BaseException as cleanup_error:
            if cleanup_note is not None:
                original_error.add_note(f"{cleanup_note}{cleanup_error!r}")
            retained = cls.retain_resume_cleanup_failure(
                original_owner=owner,
                original_error=original_error,
                cleanup_error=cleanup_error,
            )
            retained._is_session = session is not None
            raise retained from original_error

    @classmethod
    @asynccontextmanager
    async def guard_candidate_handoff(
        cls,
        candidate: _ResumeCleanupSession,
        *,
        cleanup_note: str | None = None,
    ) -> AsyncIterator[None]:
        """Keep the exact undelivered candidate reachable if its handoff fails."""
        try:
            yield
        except BaseException as error:
            await cls.discard_candidate(candidate, error, cleanup_note=cleanup_note)
            raise


@dataclass(frozen=True, slots=True)
class ResumePreparedContinuation(Generic[_SessionT, _QueryT]):
    """A published Session with committed input, pending Product adoption and dispatch."""

    session: _SessionT
    attempt_id: str
    input_record_id: str
    input_lookup_query: _QueryT


@dataclass(frozen=True, slots=True)
class ResumeContinuationBinding(
    Generic[
        _WriterT, _ResumeCompositionT, IntentT, _PluginParentsT, _ResumeProductSelectionT,
        _SessionT, _QueryT,
    ]
):
    """Product inputs to the original Writer and Session continuation transaction."""

    product_label: str
    writer_admission: ResumeWriterAdmission[_PluginParentsT]
    require_selection: Callable[[_ResumeProductSelectionT | None, bool, str | None], object]
    resolve_composition: Callable[[str], _ResumeCompositionT]
    build_session: _ResumeCandidateBuilder[
        _WriterT, _ResumeCompositionT, IntentT, _PluginParentsT, _ResumeProductSelectionT, _SessionT,
    ]
    prepare_plugin_state_root: Callable[[_WriterT, str], Path]
    input_query: Callable[[str, str], _QueryT]
    retained_cleanup_error: type[ResumeContinuationCleanupFailure]

    async def prepare(
        self,
        *,
        manager_type: type[_WriterT],
        session_file: str | Path,
        plan: _RecordedActivationPlan,
        current_owner_inputs: Sequence[_ActivationOwnerRef],
        attempt: IntentT,
        input_record_id: str,
        text: str,
        created_at: datetime,
        require_current_admission: Callable[[IntentT], None],
        require_current_epoch_settlement: Callable[[IntentT, Mapping[str, object]], None],
        images: list[ImagePart] | None = None,
        input_metadata: Mapping[str, JSONValue] | None = None,
        services: BootstrapServices | None = None,
        model: Model | ModelSelection | None = None,
        thinking_level: ThinkingLevel | None = None,
        stream_fn: StreamFn | None = None,
        tools: list[ToolDefinition] | None = None,
        output_capture_factory: ExecCaptureFactory | None = None,
        no_tools: NoToolsMode | bool | None = None,
        allowed_tool_names: list[str] | ToolSelection | None = ToolSelection.ALL,
        approval_resolver: InteractiveApprovalResolver | None = None,
        tool_policy_evaluator: PolicyEvaluator | None = None,
        observe_input_identity: Callable[[_QueryT], None] | None = None,
        product_owner_selection: _ResumeProductSelectionT | None = None,
        resume_writer_factory: AgentTranscriptSessionFactory[Any, Any] | None = None,
        _hosted_workspace: HostedWorkspace | None = None,
        worker_candidates: bool = False,
        worker_candidate_plugin_id: str | None = None,
    ) -> ResumePreparedContinuation[_SessionT, _QueryT]:
        """Commit initial input on the original Writer and publish its prepared Session."""

        composition_comparison = plan.composition_comparison
        admitted = self.writer_admission.prepare(
            manager_type, plan, attempt,
            require_selection=partial(self.require_selection, product_owner_selection, worker_candidates, worker_candidate_plugin_id),
            worker_candidates=worker_candidates, worker_plugin_id=worker_candidate_plugin_id,
        )
        plugin_parents = admitted.plugin_parents
        if not is_resume_identifier(input_record_id):
            raise ValueError(f"{self.product_label} input record identity is invalid")
        if input_record_id == attempt.attempt_id:
            raise ValueError(f"{self.product_label} intent and input require distinct record identities")
        if not isinstance(text, str) or (not text.strip() and not images):
            raise ValueError(f"{self.product_label} requires nonempty user input")
        if not isinstance(created_at, datetime) or created_at.tzinfo is None:
            raise ValueError(f"{self.product_label} timestamp must be timezone-aware")
        if any(
            not callable(check) or inspect.iscoroutinefunction(check)
            for check in (require_current_admission, require_current_epoch_settlement)
        ):
            raise TypeError(f"{self.product_label} requires synchronous current owner checks")

        invalid_check_return = f"{self.product_label} owner check must return None"

        def checked(check: Callable[[], None]) -> None:
            invoke_current_admission(check, invalid_return=invalid_check_return)

        def current() -> None:
            checked(lambda: require_current_admission(attempt))

        manager: _WriterT | None = None
        session: _SessionT | None = None
        observed_input = False
        phase = "writer_preparation"
        current()
        try:
            writer = manager = await _open_resume_writer(
                manager_type, session_file, plan=plan, current_owner_inputs=current_owner_inputs,
                writer_factory=resume_writer_factory, required_capabilities=admitted.required_capabilities,
                hosted_workspace=_hosted_workspace,
            )
            with writer._lifecycle_session.sync_operation_scope():
                current()
                writer._require_fresh_resume_input(attempt, input_record_id)
            phase = "intent_commit"
            await writer._commit_resume_activation_intent(
                writer._resume_records.prepare_attempt(attempt, created_at=created_at)
            )
            plugin_state_root = None

            def plugin_clock() -> int:
                return int(created_at.timestamp() * 1000)

            if plugin_parents is not None:
                phase = "native_owner_enrollment"
                current()
                plugin_state_root = self.prepare_plugin_state_root(writer, attempt.session_id)
                plugin_parents.enroll(
                    session_id=attempt.session_id, state_root=plugin_state_root, clock=plugin_clock
                )
                current()

            phase = "runtime_preparation"
            prepared = session = await self.build_session(
                session_manager=writer,
                composition_set=self.resolve_composition(composition_comparison.candidate_set_id),
                attempt_id=attempt.attempt_id,
                require_current_admission=require_current_admission,
                resume_plugin_parents=plugin_parents,
                resume_worker_parent=admitted.worker_parent,
                resume_effect_owner_ids=admitted.effect_owner_ids,
                product_owner_selection=product_owner_selection,
                worker_candidates=worker_candidates,
                worker_candidate_plugin_id=worker_candidate_plugin_id,
                services=services,
                model=model,
                thinking_level=thinking_level,
                stream_fn=stream_fn,
                tools=tools,
                output_capture_factory=output_capture_factory,
                no_tools=no_tools,
                allowed_tool_names=allowed_tool_names,
                approval_resolver=approval_resolver,
                tool_policy_evaluator=tool_policy_evaluator,
            )
            receipt = await prepared._prepare_resume_runtime_graph(
                attempt_id=attempt.attempt_id,
                require_current_admission=require_current_admission,
            )
            if plugin_parents is not None:
                phase = "native_owner_seal"
                current()
                assert plugin_state_root is not None
                plugin_parents.seal(
                    session_id=attempt.session_id, state_root=plugin_state_root, clock=plugin_clock
                )
                current()

            def settled() -> None:
                with writer._lifecycle_session.sync_operation_scope():
                    current()
                    candidate = prepared._resume_candidate
                    if candidate is None:
                        raise RuntimeError(f"{self.product_label} candidate was not delivered")
                    prepared._require_resume_candidate(candidate)
                    current()
                    prepared._require_resume_worker_effect_settlement(attempt)
                    current()
                    checked(lambda: require_current_epoch_settlement(attempt, receipt))
                    current()
                    prepared._require_resume_candidate(candidate)
                    current()

            settled()
            phase = "input_preparation"
            message = await prepared._prepare_resume_first_user_input(
                text,
                images=images,
                attempt_id=attempt.attempt_id,
                require_current_admission=require_current_admission,
            )
            settled()
            writer._stage_resume_first_user_input(
                message,
                prepare_binding=partial(
                    writer._resume_records.bind_first_input,
                    attempt,
                    record_id=input_record_id,
                    comparison=composition_comparison,
                ),
                created_at=created_at,
                original_leaf_id=attempt.original_leaf_id,
                ancestry_digest=attempt.ancestry_digest,
                attempt_id=attempt.attempt_id,
            )
            phase = "input_commit"
            router = prepared._composition.session_runtime.agent_event_router
            with router.bind_user_input_metadata(input_metadata, message=message):
                record_id = await prepared._commit_resume_first_user_input(
                    message,
                    attempt_id=attempt.attempt_id,
                    require_current_admission=require_current_admission,
                )
            _, committed = writer._require_committed_resume_input(attempt.attempt_id, record_id)
            query = self.input_query(attempt.request_id, writer._resume_messages.record_digest(committed))
            observed_input = True
            if observe_input_identity is not None:
                checked(lambda: observe_input_identity(query))
            phase = "runtime_publication"
            await prepared._publish_resume_runtime(
                attempt_id=attempt.attempt_id,
                input_record_id=record_id,
                require_current_admission=require_current_admission,
                require_current_epoch_settlement=require_current_epoch_settlement,
            )
            return ResumePreparedContinuation(prepared, attempt.attempt_id, record_id, query)
        except BaseException as error:
            error.add_note(
                f"{self.product_label} continuation failed during {phase}; "
                "no model was dispatched by this entry."
            )
            if isinstance(error, self.retained_cleanup_error):
                # The failed bootstrap already retains the complete candidate and Writer.
                raise
            if phase in {"input_commit", "runtime_publication"}:
                error.add_note(
                    "Input may already be committed; use original input lookup before any explicit recovery."
                )
                if manager is not None and not observed_input and observe_input_identity is not None:
                    proof = manager._resume_committed_input
                    pending = manager._resume_first_input
                    record = proof[1] if proof is not None else (
                        pending.prepared_record if pending is not None else None
                    )
                    if record is not None:
                        try:
                            recovery_query = self.input_query(
                                attempt.request_id, manager._resume_messages.record_digest(record)
                            )
                            checked(lambda: observe_input_identity(recovery_query))
                        except BaseException as observation_error:
                            error.add_note(
                                f"Resume input identity delivery also failed: {observation_error!r}"
                            )
            await self.retained_cleanup_error.discard_candidate(
                session,
                error,
                manager=manager,
                cleanup_note=f"Original {self.product_label} owner cleanup also failed: ",
            )
            raise
