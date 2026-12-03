"""Product-private start and receipt history for exact Arch data deletion.

The journal records authority/recovery and sequences a caller-supplied deletion.
Native IO and admission remain with their owners; the Coding data-domain owner
must hold Product quiescence around execution.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from loushang.harness.journal._path_admission import private_journal_path
from loushang.harness.plugin_management.private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionEventV1,
    PluginPrivateDataDeletionPlanV1,
    confirmed_deletion_digest,
)
from loushang.harness.plugin_management.private_data_deletion_journal import (
    PRIVATE_DATA_DELETION_JOURNAL_NAME as _JOURNAL_NAME,
)
from loushang.harness.plugin_management.private_data_deletion_journal import (
    PosixProductDeletionJournal,
)

from .private_data_deletion_preview import (
    _OWNER_ID,
    CodingArchPrivateDataTargetSnapshotV1,
    _capture_target_snapshot,
)


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataDeletionEventV1(
    PluginPrivateDataDeletionEventV1[CodingArchPrivateDataTargetSnapshotV1]
):
    target: CodingArchPrivateDataTargetSnapshotV1
    target_type = CodingArchPrivateDataTargetSnapshotV1


def _tombstone_name(started: CodingArchPrivateDataDeletionEventV1) -> str:
    digest = confirmed_deletion_digest(
        started.plan, started.confirmation,
        domain=b"loushang.coding-arch-private-data-tombstone/v1\0",
    )
    return ".deleting-" + digest


def _receipt_id(
    plan: PluginPrivateDataDeletionPlanV1,
    confirmation: PluginPrivateDataDeletionConfirmationV1,
) -> str:
    return confirmed_deletion_digest(
        plan, confirmation, domain=b"loushang.coding-arch-private-data-receipt/v1\0"
    )



CodingArchPrivateDataDeletionEventV1._bind_target_schema(
    decode_target=CodingArchPrivateDataTargetSnapshotV1.from_dict,
    encode_target=CodingArchPrivateDataTargetSnapshotV1.to_dict,
)
_CODEC = CodingArchPrivateDataDeletionEventV1._bind_journal_codec(
    message="Coding Arch private-data deletion event is invalid",
    code="coding_arch_private_data_deletion_record_invalid",
)


class CodingArchPrivateDataDeletionJournal(
    PosixProductDeletionJournal[
        CodingArchPrivateDataTargetSnapshotV1, CodingArchPrivateDataDeletionEventV1
    ]
):
    def __init__(self, state_root: Path) -> None:
        path = private_journal_path(
            state_root, _JOURNAL_NAME, invalid_root="Coding Arch deletion Product state root is invalid"
        )
        super().__init__(
            path,
            event_type=CodingArchPrivateDataDeletionEventV1,
            codec=_CODEC,
            label="Coding Arch deletion",
        )

    _posix_owner_id = _OWNER_ID
    _posix_capture = staticmethod(_capture_target_snapshot)
    _posix_tombstone_name = staticmethod(_tombstone_name)
    _posix_receipt_id = staticmethod(_receipt_id)


__all__ = [
    "CodingArchPrivateDataDeletionEventV1",
    "CodingArchPrivateDataDeletionJournal",
]
