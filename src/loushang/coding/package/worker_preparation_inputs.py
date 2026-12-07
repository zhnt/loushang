"""Coding query policy for pending Worker Session inputs."""

from __future__ import annotations

from functools import partial

from loushang.coding.package.product_worker_provider import (
    CodingWorkerBaseCompositionPolicyBinding,
)
from loushang.coding.package.product_worker_provider_host import (
    CodingPreparedWorkerProvider,
)
from loushang.coding.package.product_worker_receipt import (
    open_coding_product_selected_worker_receipt_owner as open_coding_product_selected_worker_receipt_owner,
)
from loushang.coding.package.product_worker_session_composition import (
    _WORKER_SESSION_INPUT_PREPARATION,
)
from loushang.harness.session._worker_provider import (
    bind_coding_pending_worker_session_inputs,
)

bind_pending_session_inputs = partial(
    bind_coding_pending_worker_session_inputs,
    bind_session_inputs=CodingPreparedWorkerProvider._bind_pending_session_inputs,
    session_inputs=_WORKER_SESSION_INPUT_PREPARATION,
    base_policy_type=CodingWorkerBaseCompositionPolicyBinding,
)
