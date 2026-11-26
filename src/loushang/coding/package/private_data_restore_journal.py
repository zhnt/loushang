"""Product-private start and completion evidence for Arch backup restoration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal as Literal

from loushang.harness.journal import (
    FunctionalJournalRecordCodec,
)
from loushang.harness.journal._path_admission import private_journal_path
from loushang.harness.plugin_management.private_data_restore_journal import (
    PrivateDataRestoreEvent,
    PrivateDataRestoreJournal,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .private_data_backup_records import _PLUGIN_ID

_JOURNAL_NAME = "private-data-restores.jsonl"
_MAX_EVENTS = 4096
_MAX_JOURNAL_BYTES = 32 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataRestoreEventV1(PrivateDataRestoreEvent):
    _label = "Coding Arch"
    _plugin_id = _PLUGIN_ID
    _restore_id_prefix = "arch-restore:"
    _restore_id_domain = b"loushang.coding-arch-private-data-restore/v1\0"
    _invalid_fields = "Coding Arch restore event fields are invalid"


def restore_id_for(
    key: PluginInstallationKeyV1, backup_id: str, deletion_receipt_id: str
) -> str:
    return CodingArchPrivateDataRestoreEventV1._restore_id_for(
        key, backup_id, deletion_receipt_id
    )


_CODEC = FunctionalJournalRecordCodec.with_decode_error(
    encoder=CodingArchPrivateDataRestoreEventV1.to_dict,
    decoder=lambda value: CodingArchPrivateDataRestoreEventV1.from_dict(value),
    message="Coding Arch restore event is invalid",
    code="coding_arch_restore_event_invalid",
)


class CodingArchPrivateDataRestoreJournal(
    PrivateDataRestoreJournal[CodingArchPrivateDataRestoreEventV1]
):
    def __init__(self, state_root: Path) -> None:
        path = private_journal_path(
            state_root, _JOURNAL_NAME, invalid_root="Coding Arch restore state root is invalid"
        )
        super().__init__(
            path,
            event_type=CodingArchPrivateDataRestoreEventV1,
            identity_for=restore_id_for,
            codec=_CODEC,
            label="Coding Arch",
            max_events=_MAX_EVENTS,
            max_bytes=_MAX_JOURNAL_BYTES,
        )


_SCHEMA_RESTORE_EVENT_V1 = (
    CodingArchPrivateDataRestoreEventV1._bind_restore_wire_schema()
)

__all__ = [
    "CodingArchPrivateDataRestoreEventV1",
    "CodingArchPrivateDataRestoreJournal",
    "restore_id_for",
]
