"""Durable confirmation of one verified Coding Arch private-data restore."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.harness.journal import (
    FunctionalJournalRecordCodec,
)
from loushang.harness.journal._path_admission import private_journal_path
from loushang.harness.plugin_management.private_data_restore_journal import (
    PrivateDataRestoreConfirmation,
    PrivateDataRestoreConfirmationJournal,
)
from loushang.harness.plugin_management.records import (
    PluginInstallationKeyV1 as PluginInstallationKeyV1,
)

from .private_data_backup_records import _PLUGIN_ID
from .private_data_restore_journal import CodingArchPrivateDataRestoreEventV1
from .private_data_restore_journal import (
    restore_id_for as restore_id_for,
)

_JOURNAL_NAME = "private-data-restore-confirmations.jsonl"
_MAX_RECORDS = 4096
_MAX_BYTES = 32 * 1024 * 1024
@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataRestoreConfirmationV1(PrivateDataRestoreConfirmation):
    _label = "Coding Arch"
    _plugin_id = _PLUGIN_ID
    _restore_id_prefix = CodingArchPrivateDataRestoreEventV1._restore_id_prefix
    _restore_id_domain = CodingArchPrivateDataRestoreEventV1._restore_id_domain
    _confirmation_prefix = "arch-restore-confirm:"
    _confirmation_domain = b"loushang.coding-arch-restore-confirmation/v1\0"
    _invalid_fields = "Coding Arch restore confirmation fields are invalid"


_CODEC = FunctionalJournalRecordCodec.with_decode_error(
    encoder=CodingArchPrivateDataRestoreConfirmationV1.to_dict,
    decoder=lambda value: CodingArchPrivateDataRestoreConfirmationV1.from_dict(value),
    message="Coding Arch restore confirmation is invalid",
    code="coding_arch_restore_confirmation_invalid",
)


class CodingArchPrivateDataRestoreConfirmationJournal(
    PrivateDataRestoreConfirmationJournal[CodingArchPrivateDataRestoreConfirmationV1]
):
    def __init__(self, state_root: Path) -> None:
        path = private_journal_path(
            state_root, _JOURNAL_NAME, invalid_root="Coding Arch restore confirmation root is invalid"
        )
        super().__init__(
            path,
            record_type=CodingArchPrivateDataRestoreConfirmationV1,
            codec=_CODEC,
            label="Coding Arch",
            max_records=_MAX_RECORDS,
            max_bytes=_MAX_BYTES,
        )


_SCHEMA_RESTORE_CONFIRMATION_V1 = (
    CodingArchPrivateDataRestoreConfirmationV1._bind_restore_wire_schema()
)

__all__ = [
    "CodingArchPrivateDataRestoreConfirmationJournal",
    "CodingArchPrivateDataRestoreConfirmationV1",
]
