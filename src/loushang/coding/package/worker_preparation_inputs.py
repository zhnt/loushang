"""Coding query policy and native preparation journal bindings."""

from __future__ import annotations

from functools import partial

from loushang.coding.package.product_worker_activation_state import (
    CodingWindowsWorkerActivationStateStore,
    open_coding_product_worker_activation_state_store,
)
from loushang.coding.package.product_worker_capability import (
    CodingProductWorkerCapabilityAuthority,
)
from loushang.coding.package.product_worker_cleanup_evidence import (
    CodingPosixWorkerCleanupEvidenceAuthority,
)
from loushang.coding.package.product_worker_payload import (
    _PAYLOAD_CUSTODY,
    open_coding_product_worker_supervisor_journal,
)
from loushang.coding.package.product_worker_provider import (
    CodingWorkerBaseCompositionPolicyBinding,
)
from loushang.coding.package.product_worker_provider_host import (
    CodingPreparedWorkerProvider,
)
from loushang.coding.package.product_worker_query_consumer import (
    CODING_WORKER_QUERY_FACET_ID,
)
from loushang.coding.package.product_worker_receipt import (
    open_coding_product_selected_worker_receipt_owner as open_coding_product_selected_worker_receipt_owner,
)
from loushang.coding.package.product_worker_resume import (
    CodingWorkerResumeSettlementBinding,
    _parent_failure,
)
from loushang.coding.package.product_worker_session_composition import (
    _WORKER_SESSION_COMPOSITION,
    prepare_coding_product_worker_session_inputs,
)
from loushang.coding.package.product_worker_start_gate import (
    CodingProductWorkerStartGate,
)
from loushang.coding.package.product_worker_windows_cleanup_evidence import (
    CodingWindowsWorkerCleanupEvidenceAuthority,
)
from loushang.coding.package.product_worker_windows_launch_intent import (
    _INTENT_RECORDS,
)
from loushang.coding.package.product_worker_windows_payload import _PAYLOAD_PROGRAM
from loushang.coding.package.product_worker_windows_provisioning import (
    CodingWindowsProductWorkerProvisioningStateStore,
)
from loushang.coding.package.product_worker_windows_supervisor_journal import (
    open_coding_windows_product_worker_supervisor_journal,
)
from loushang.harness.package_product._worker_product_authority import (
    _PosixWorkerPreparationBindings,
    _WindowsWorkerPreparationBindings,
)
from loushang.harness.session._worker_provider import (
    _PendingWorkerSessionInputs,
)

_POSIX_PREPARATION = _PosixWorkerPreparationBindings(
    open_state=open_coding_product_worker_activation_state_store,
    open_supervisor=open_coding_product_worker_supervisor_journal,
    evidence=CodingPosixWorkerCleanupEvidenceAuthority,
    payload=_PAYLOAD_CUSTODY,
    start_gate=CodingProductWorkerStartGate,
)
_WINDOWS_PREPARATION = _WindowsWorkerPreparationBindings(
    open_state=CodingWindowsWorkerActivationStateStore,
    open_supervisor=open_coding_windows_product_worker_supervisor_journal,
    evidence=CodingWindowsWorkerCleanupEvidenceAuthority,
    payload=_PAYLOAD_PROGRAM,
    commit_intent=_INTENT_RECORDS.commit_bound,
    open_provisioning=CodingWindowsProductWorkerProvisioningStateStore,
)


bind_pending_provider = partial(
    CodingPreparedWorkerProvider._bind_pending_prepare,
    bind_authority=CodingProductWorkerCapabilityAuthority._bind_query_authority,
    capability_id=_WORKER_SESSION_COMPOSITION.worker_definition.capability_id,
    facet_id=CODING_WORKER_QUERY_FACET_ID,
    parent_failure=_parent_failure,
)


bind_pending_session_inputs = partial(
    _PendingWorkerSessionInputs,
    definition=_WORKER_SESSION_COMPOSITION.worker_definition,
    expected_provider_owner=_WORKER_SESSION_COMPOSITION.make_provider_owner,
    base_policy_type=CodingWorkerBaseCompositionPolicyBinding,
    resume_settlement_type=CodingWorkerResumeSettlementBinding,
    prepare_session_inputs=prepare_coding_product_worker_session_inputs,
)
