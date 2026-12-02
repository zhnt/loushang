"""Durable Product-owned selection control for the explicit AppHost canary."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.foundation.platform_paths import PlatformPaths, resolve_platform_paths
from loushang.harness.journal import (
    FunctionalJournalRecordCodec,
    JournalRecordCodec,
)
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


class CodingAppHostCanaryControlError(RuntimeError):
    """Stable failure from the Product-owned canary selection authority."""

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


def default_coding_apphost_canary_control_path(
    *,
    platform_paths: PlatformPaths | None = None,
) -> Path:
    paths = platform_paths or resolve_platform_paths()
    return paths.state / "products" / "coding" / "apphost-explicit-canary-control.jsonl"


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

__all__ = [
    "CODING_APPHOST_CANARY_CONTROL_CODEC",
    "CODING_APPHOST_CANARY_CONTROL_VERSION",
    "CodingAppHostCanaryControlError",
    "CodingAppHostCanaryControlJournal",
    "CodingAppHostCanaryControlRecordV1",
    "CodingAppHostCanaryControlSnapshotV1",
    "default_coding_apphost_canary_control_path",
]
