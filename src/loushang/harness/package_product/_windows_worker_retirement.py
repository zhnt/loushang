"""Compatibility exports for worker.windows.retirement."""

from .worker.windows.retirement import _PARTIAL_RETIRED_DEBTS as _PARTIAL_RETIRED_DEBTS
from .worker.windows.retirement import (
    _UNLAUNCHED_RETIRED_DEBTS as _UNLAUNCHED_RETIRED_DEBTS,
)
from .worker.windows.retirement import (
    WindowsProductWorkerCompleteStageRetirement as WindowsProductWorkerCompleteStageRetirement,
)
from .worker.windows.retirement import (
    WindowsProductWorkerCrashStageRetirement as WindowsProductWorkerCrashStageRetirement,
)
from .worker.windows.retirement import (
    WindowsProductWorkerPartialStageRetirement as WindowsProductWorkerPartialStageRetirement,
)
from .worker.windows.retirement import (
    WindowsProductWorkerUnlaunchedStageRetirement as WindowsProductWorkerUnlaunchedStageRetirement,
)
from .worker.windows.retirement import _bound_retirement_root as _bound_retirement_root
from .worker.windows.retirement import (
    _clean_retirement_history_matches as _clean_retirement_history_matches,
)
from .worker.windows.retirement import _CrashT as _CrashT
from .worker.windows.retirement import (
    _NoEffectStageRetirement as _NoEffectStageRetirement,
)
from .worker.windows.retirement import _NoEffectT as _NoEffectT
from .worker.windows.retirement import _PartialT as _PartialT
from .worker.windows.retirement import (
    _publish_retirement_completion as _publish_retirement_completion,
)
from .worker.windows.retirement import _receipt_for_review as _receipt_for_review
from .worker.windows.retirement import _ReceiptContra as _ReceiptContra
from .worker.windows.retirement import _ReceiptT as _ReceiptT
from .worker.windows.retirement import _RemoveCompleteStage as _RemoveCompleteStage
from .worker.windows.retirement import (
    _require_empty_stage_delete_intent as _require_empty_stage_delete_intent,
)
from .worker.windows.retirement import _ReservedT as _ReservedT
from .worker.windows.retirement import (
    _retirement_receipt_matches as _retirement_receipt_matches,
)
from .worker.windows.retirement import _ReviewRecordT as _ReviewRecordT
from .worker.windows.retirement import _ReviewT as _ReviewT
from .worker.windows.retirement import _StageReviewRecord as _StageReviewRecord
from .worker.windows.retirement import (
    has_other_windows_worker_retirement_artifact as has_other_windows_worker_retirement_artifact,
)
from .worker.windows.retirement import (
    windows_worker_stage_exists as windows_worker_stage_exists,
)
