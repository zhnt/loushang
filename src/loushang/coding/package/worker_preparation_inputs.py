"""Coding query policy and native preparation journal bindings."""

from __future__ import annotations

from functools import partial

from loushang.coding.package.product_worker_activation_state import (
    open_coding_product_worker_activation_state_store,
    open_coding_windows_product_worker_activation_state_store,
)
from loushang.coding.package.product_worker_capability import (
    _bind_query_authority,
)
from loushang.coding.package.product_worker_cleanup_evidence import (
    CodingPosixWorkerCleanupEvidenceAuthority,
)
from loushang.coding.package.product_worker_payload import (
    open_coding_product_worker_supervisor_journal,
)
from loushang.coding.package.product_worker_provider import (
    CodingWorkerBaseCompositionPolicyBinding,
)
from loushang.coding.package.product_worker_provider_host import (
    CodingPreparedWorkerProvider,
)
from loushang.coding.package.product_worker_query_consumer import (
    CODING_WORKER_QUERY_CAPABILITY_ID,
    CODING_WORKER_QUERY_DEFINITION,
    CODING_WORKER_QUERY_FACET_ID,
    coding_worker_query_owner_authority,
)
from loushang.coding.package.product_worker_receipt import (
    CodingWorkerProductReceiptOwner,
)
from loushang.coding.package.product_worker_receipt import (
    open_coding_product_selected_worker_receipt_owner as open_coding_product_selected_worker_receipt_owner,
)
from loushang.coding.package.product_worker_resume import (
    CodingWorkerResumeSettlementBinding,
    _parent_failure,
)
from loushang.coding.package.product_worker_session_composition import (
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
from loushang.coding.package.product_worker_windows_provisioning import (
    CodingWindowsProductWorkerProvisioningStateStore,
)
from loushang.coding.package.product_worker_windows_receipt import (
    CodingWindowsWorkerProductReceiptOwner,
)
from loushang.coding.package.product_worker_windows_supervisor_journal import (
    open_coding_windows_product_worker_supervisor_journal,
)
from loushang.harness.session._worker_provider import (
    _PendingWorkerSessionInputs,
)

# Native preparation uses these Product-owned journals and cleanup evidence.
CodingWorkerProductReceiptOwner._worker_state_store_factory = staticmethod(
    open_coding_product_worker_activation_state_store
)
CodingWorkerProductReceiptOwner._worker_supervisor_factory = staticmethod(
    open_coding_product_worker_supervisor_journal
)
CodingWorkerProductReceiptOwner._worker_evidence_type = (
    CodingPosixWorkerCleanupEvidenceAuthority
)
CodingWorkerProductReceiptOwner._worker_start_gate_type = CodingProductWorkerStartGate
CodingWindowsWorkerProductReceiptOwner._worker_state_store_factory = staticmethod(
    open_coding_windows_product_worker_activation_state_store
)
CodingWindowsWorkerProductReceiptOwner._worker_supervisor_factory = staticmethod(
    open_coding_windows_product_worker_supervisor_journal
)
CodingWindowsWorkerProductReceiptOwner._worker_evidence_type = (
    CodingWindowsWorkerCleanupEvidenceAuthority
)
CodingWindowsWorkerProductReceiptOwner._worker_commit_intent_factory = staticmethod(
    _INTENT_RECORDS.commit_bound
)
CodingWindowsWorkerProductReceiptOwner._worker_provisioning_factory = staticmethod(
    CodingWindowsProductWorkerProvisioningStateStore
)


bind_pending_provider = partial(
    CodingPreparedWorkerProvider._bind_pending_prepare,
    bind_authority=_bind_query_authority,
    capability_id=CODING_WORKER_QUERY_CAPABILITY_ID,
    facet_id=CODING_WORKER_QUERY_FACET_ID,
    parent_failure=_parent_failure,
)


bind_pending_session_inputs = partial(
    _PendingWorkerSessionInputs,
    definition=CODING_WORKER_QUERY_DEFINITION,
    expected_provider_owner=coding_worker_query_owner_authority,
    base_policy_type=CodingWorkerBaseCompositionPolicyBinding,
    resume_settlement_type=CodingWorkerResumeSettlementBinding,
    prepare_session_inputs=prepare_coding_product_worker_session_inputs,
)
