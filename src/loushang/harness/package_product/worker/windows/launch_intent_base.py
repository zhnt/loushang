"""Typed Windows Worker launch-intent identities at a cutover boundary.

These exact source-bound identities cannot authorize a Product cutover,
substitute for native provisioning evidence, or delete a staged payload.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.package_product.worker.windows.history_preparation import (
    CodingWindowsWorkerHistoryPreparationV1,
)
from loushang.harness.package_product.worker.windows.history_sources import (
    CodingWindowsWorkerHistorySemanticReadV1 as CodingWindowsWorkerHistorySemanticReadV1,
)
from loushang.harness.package_product.worker.windows.launch_intent import (
    CodingWindowsWorkerLaunchIntentError,
    CodingWindowsWorkerLaunchIntentV1,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities
from loushang.harness.worker.history._base_codec import bind_history_schema
from loushang.harness.worker.history._windows_launch_intent_base import (
    _WindowsLaunchIntentBaseMethods,
)


@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerLaunchIntentReplayV1:
    retained_intents: tuple[CodingWindowsWorkerLaunchIntentV1, ...]
    attempt_ids: frozenset[str]


@bind_history_schema
@dataclass(frozen=True, slots=True)
class CodingWindowsWorkerLaunchIntentSemanticBaseV1(
    _WindowsLaunchIntentBaseMethods[CodingWindowsWorkerLaunchIntentReplayV1]
):
    _preparation_type = CodingWindowsWorkerHistoryPreparationV1
    _intent_type = CodingWindowsWorkerLaunchIntentV1
    _replay_type = CodingWindowsWorkerLaunchIntentReplayV1

    retained_intents: tuple[CodingWindowsWorkerLaunchIntentV1, ...]

    _wire_errors = (
        CodingWindowsWorkerLaunchIntentError,
        *_WindowsLaunchIntentBaseMethods._wire_errors,
    )


__all__ = [
    "CodingWindowsWorkerLaunchIntentReplayV1",
    "CodingWindowsWorkerLaunchIntentSemanticBaseV1",
]


_seen: set[int] = set()
for _value in (
    CodingWindowsWorkerLaunchIntentReplayV1,
    CodingWindowsWorkerLaunchIntentSemanticBaseV1,
):
    _restore_identity(_value, __name__, "loushang.coding.package_product_worker_windows_launch_intent_base", _seen)


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_windows_worker_launch_intent_base"
)
