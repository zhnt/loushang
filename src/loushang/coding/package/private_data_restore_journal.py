"""Product-private start and completion evidence for Arch backup restoration."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.plugin_management._private_data_journal import (
    bind_product_state_journal,
)
from loushang.harness.plugin_management.private_data_restore_journal import (
    PRIVATE_DATA_RESTORE_JOURNAL_NAME,
    PrivateDataRestoreEvent,
    PrivateDataRestoreJournal,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .private_data_backup_records import _PLUGIN_ID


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


_CODEC = CodingArchPrivateDataRestoreEventV1._bind_journal_codec(
    message="Coding Arch restore event is invalid",
    code="coding_arch_restore_event_invalid",
)


class CodingArchPrivateDataRestoreJournal(
    PrivateDataRestoreJournal[CodingArchPrivateDataRestoreEventV1]
):
    __init__ = bind_product_state_journal(
        PrivateDataRestoreJournal.__init__, PRIVATE_DATA_RESTORE_JOURNAL_NAME, "Coding Arch restore state root is invalid",
        event_type=CodingArchPrivateDataRestoreEventV1, identity_for=restore_id_for,
        codec=_CODEC, label="Coding Arch",
    )


__all__ = [
    "CodingArchPrivateDataRestoreEventV1",
    "CodingArchPrivateDataRestoreJournal",
    "restore_id_for",
]
