"""Selection and shutdown evidence for the installed explicit AppHost canary.

The AppHost probe owns admission and settlement. Its retained selection and
report types keep the original Product wire and Python identities.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.foundation.platform_paths import PlatformPaths, resolve_platform_paths
from loushang.harness.journal import FunctionalJournalRecordCodec, JournalRecordCodec
from loushang.harness.journal._private_operations import (
    _SELECTION_RECORD_VERSION as CODING_APPHOST_CANARY_CONTROL_VERSION,
)
from loushang.harness.journal._private_operations import (
    _PrivateJournalOperations,
    _SelectionRecordMethods,
    _SelectionSnapshotMethods,
)
from loushang.harness.journal._private_operations import (
    _SelectionOperation as CanaryControlOperation,
)
from loushang.harness.journal._private_operations import (
    _SelectionState as CanaryControlState,
)
from loushang.harness.sdk_surface import _restore_identity

from .._ownership import _validate_product_settlement_report, _validate_rollback_latch
from ..contracts import AppHostShutdownReportV1


class CodingAppHostCanaryControlError(RuntimeError):
    """Stable failure from the canary selection journal."""

    def __init__(
        self,
        *,
        code: str,
        path: Path,
        selection_generation: int = 0,
    ) -> None:
        if type(selection_generation) is not int or selection_generation < 0:
            raise ValueError("Coding AppHost canary error generation is invalid")
        self.code = code
        self.path = Path(path)
        self.selection_generation = selection_generation
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class CodingAppHostCanaryControlRecordV1(_SelectionRecordMethods):
    """One immutable enable/rollback transition in the Product journal."""

    operation: CanaryControlOperation
    state: Literal["enabled", "disabled"]
    selection_generation: int
    record_revision: int
    operation_id: str
    record_version: int = CODING_APPHOST_CANARY_CONTROL_VERSION

    _control_label = "Coding AppHost canary"


@dataclass(frozen=True, slots=True)
class CodingAppHostCanaryControlSnapshotV1(_SelectionSnapshotMethods):
    """Current bounded selection fact; generation zero is fail-closed."""

    state: CanaryControlState
    selection_generation: int
    record_revision: int

    _control_label = "Coding AppHost canary"


class CodingAppHostCanaryControlJournal(
    _PrivateJournalOperations[
        CodingAppHostCanaryControlRecordV1, CodingAppHostCanaryControlSnapshotV1
    ]
):
    """Strict append-only authority serializing canary runs and transitions."""

    _storage_label = "Coding AppHost canary control"
    _timeout_message = "Coding AppHost canary lock timeout is invalid"
    _control_label = "Coding AppHost canary"
    _code_prefix = "coding_apphost_canary"
    _record_type = CodingAppHostCanaryControlRecordV1
    _snapshot_type = CodingAppHostCanaryControlSnapshotV1

    @property
    def _record_codec(self) -> JournalRecordCodec[CodingAppHostCanaryControlRecordV1]:
        return CODING_APPHOST_CANARY_CONTROL_CODEC

    _domain_error_type = CodingAppHostCanaryControlError


def _encode_record(
    record: CodingAppHostCanaryControlRecordV1,
) -> dict[str, object]:
    if type(record) is not CodingAppHostCanaryControlRecordV1:
        raise TypeError("Coding AppHost canary control requires typed records")
    return record.to_dict()


CODING_APPHOST_CANARY_CONTROL_CODEC = FunctionalJournalRecordCodec.with_decode_error(
    encoder=_encode_record,
    decoder=CodingAppHostCanaryControlRecordV1.from_dict,
    message="Coding AppHost canary control record is invalid",
    code="invalid_coding_apphost_canary_control_record",
)


CODING_APPHOST_ROLLBACK_REPORT_VERSION = 1


CODING_APPHOST_MAX_ACTIVE_ATTEMPT_FINGERPRINTS = 4096


CodingAppHostSettlementMode = Literal["close", "rollback"]


CodingAppHostSettlementPhase = Literal[
    "rollback_latch",
    "apphost_shutdown",
    "product_cleanup",
]


@dataclass(frozen=True, slots=True)
class CodingAppHostRollbackLatchV1:
    """Bounded result of the durable future-attempt latch."""

    selection_generation: int
    active_attempt_fingerprints: tuple[str, ...]
    latch_version: int = CODING_APPHOST_ROLLBACK_REPORT_VERSION

    def __post_init__(self) -> None:
        _validate_rollback_latch(
            self.selection_generation,
            self.active_attempt_fingerprints,
            self.latch_version,
            limit=CODING_APPHOST_MAX_ACTIVE_ATTEMPT_FINGERPRINTS,
            expected_version=CODING_APPHOST_ROLLBACK_REPORT_VERSION,
            label="Coding AppHost",
        )


@dataclass(frozen=True, slots=True)
class CodingAppHostSettlementReportV1:
    """Bounded owner-specific close/rollback facts without raw failures."""

    mode: CodingAppHostSettlementMode
    completed: bool
    admission_fenced: bool
    rollback_latch: CodingAppHostRollbackLatchV1 | None
    apphost_shutdown: AppHostShutdownReportV1 | None
    product_cleanup_complete: bool
    failed_phases: tuple[CodingAppHostSettlementPhase, ...]
    report_version: int = CODING_APPHOST_ROLLBACK_REPORT_VERSION

    def __post_init__(self) -> None:
        _validate_product_settlement_report(
            self.mode,
            self.completed,
            self.admission_fenced,
            self.rollback_latch,
            self.apphost_shutdown,
            self.product_cleanup_complete,
            self.failed_phases,
            self.report_version,
            latch_type=CodingAppHostRollbackLatchV1,
            expected_version=CODING_APPHOST_ROLLBACK_REPORT_VERSION,
            label="Coding AppHost",
        )


for _legacy_module, _values in (
    (
        "loushang.coding._apphost_canary_control",
        (
            CodingAppHostCanaryControlError,
            CodingAppHostCanaryControlRecordV1,
            CodingAppHostCanaryControlSnapshotV1,
            CodingAppHostCanaryControlJournal,
            _encode_record,
        ),
    ),
    (
        "loushang.coding.apphost_composition",
        (CodingAppHostRollbackLatchV1, CodingAppHostSettlementReportV1),
    ),
):
    _seen: set[int] = set()
    for _value in _values:
        _restore_identity(_value, __name__, _legacy_module, _seen)


def default_coding_apphost_canary_control_path(
    *,
    platform_paths: PlatformPaths | None = None,
) -> Path:
    paths = platform_paths or resolve_platform_paths()
    return paths.state / "products" / "coding" / "apphost-explicit-canary-control.jsonl"


_restore_identity(
    default_coding_apphost_canary_control_path,
    __name__,
    "loushang.coding._apphost_canary_control",
    set(),
)
