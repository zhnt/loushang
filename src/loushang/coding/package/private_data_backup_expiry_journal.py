"""Private confirmation and crash-recovery history for one Arch backup expiry.

Only the archive owner may perform filesystem effects. This journal records
the exact reviewed plan, original archive tree, rename checkpoint, and receipt.
"""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.plugin_management._private_data_expiry import (
    PrivateDataBackupExpiryEventWire,
    PrivateDataExpiryJournal,
)
from loushang.harness.plugin_management._private_data_journal import (
    bind_product_state_journal,
)

from .private_data_backup_expiry_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1,
    CodingArchPrivateDataBackupExpiryPlanV1,
    CodingArchPrivateDataBackupExpiryReceiptV1,
)
from .private_data_deletion_preview import CodingArchPrivateDataTargetSnapshotV1

_JOURNAL_NAME = "private-data-backup-expiries.jsonl"
_MAX_RECORDS = 4096
_MAX_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupExpiryEventV1(PrivateDataBackupExpiryEventWire):
    plan: CodingArchPrivateDataBackupExpiryPlanV1
    confirmation: CodingArchPrivateDataBackupExpiryConfirmationV1
    archive: CodingArchPrivateDataTargetSnapshotV1 | None = None
    receipt: CodingArchPrivateDataBackupExpiryReceiptV1 | None = None

    _label = "Coding Arch"
    _plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _confirmation_type = CodingArchPrivateDataBackupExpiryConfirmationV1
    _archive_type = CodingArchPrivateDataTargetSnapshotV1
    _receipt_type = CodingArchPrivateDataBackupExpiryReceiptV1
    _unstarted_effects_error = "Unstarted backup expiry has effects"
    _unfinished_receipt_error = "Unfinished backup expiry cannot claim a receipt"
    _require_receipt_type = True
    _invalid_fields = "Coding Arch backup expiry event fields are invalid"


_CODEC = CodingArchPrivateDataBackupExpiryEventV1._bind_journal_codec(
    message="Coding Arch backup expiry event is invalid",
    code="coding_arch_backup_expiry_record_invalid",
)


class CodingArchPrivateDataBackupExpiryJournal(
    PrivateDataExpiryJournal[
        CodingArchPrivateDataBackupExpiryPlanV1,
        CodingArchPrivateDataBackupExpiryConfirmationV1,
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupExpiryEventV1,
    ]
):
    """Bind original Arch identity, limits and records to the shared Journal."""

    __init__ = bind_product_state_journal(
        PrivateDataExpiryJournal.__init__,
        _JOURNAL_NAME, "Coding Arch backup expiry state root is invalid", codec=_CODEC,
    )

    _label = "Coding Arch"
    _event_wire_type = CodingArchPrivateDataBackupExpiryEventV1

    @property
    def _event_factory(self) -> type[CodingArchPrivateDataBackupExpiryEventV1]:
        return CodingArchPrivateDataBackupExpiryEventV1

    @property
    def _max_records(self) -> int:
        return _MAX_RECORDS

    @property
    def _max_bytes(self) -> int:
        return _MAX_BYTES


_SCHEMA_BACKUP_EXPIRY_EVENT_V1 = CodingArchPrivateDataBackupExpiryEventV1._bind_expiry_event_schema()

__all__ = [
    "CodingArchPrivateDataBackupExpiryConfirmationV1",
    "CodingArchPrivateDataBackupExpiryEventV1",
    "CodingArchPrivateDataBackupExpiryJournal",
    "CodingArchPrivateDataBackupExpiryReceiptV1",
]
