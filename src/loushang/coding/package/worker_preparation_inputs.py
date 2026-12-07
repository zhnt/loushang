"""Coding query policy for pending Worker Session inputs."""

from __future__ import annotations

from functools import partial

from loushang.coding.package.product_worker_capability import (
    CodingProductWorkerCapabilityAuthority,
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
from loushang.coding.package.product_worker_session_composition import (
    _WORKER_SESSION_COMPOSITION,
    prepare_coding_product_worker_session_inputs,
)
from loushang.harness.session._worker_provider import (
    CodingWorkerResumeSettlementBinding,
    _parent_failure,
)

bind_pending_session_inputs = partial(
    CodingPreparedWorkerProvider._bind_pending_session_inputs,
    bind_authority=CodingProductWorkerCapabilityAuthority._bind_query_authority,
    facet_id=CODING_WORKER_QUERY_FACET_ID,
    parent_failure=_parent_failure,
    definition=_WORKER_SESSION_COMPOSITION.worker_definition,
    expected_provider_owner=_WORKER_SESSION_COMPOSITION.make_provider_owner,
    base_policy_type=CodingWorkerBaseCompositionPolicyBinding,
    resume_settlement_type=CodingWorkerResumeSettlementBinding,
    prepare_session_inputs=prepare_coding_product_worker_session_inputs,
)
