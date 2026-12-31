"""Product-private start and receipt history for exact Arch data deletion.

The journal records authority/recovery and sequences a caller-supplied deletion.
Native IO and admission remain with their owners; the Coding data-domain owner
must hold Product quiescence around execution.
"""

from __future__ import annotations

from loushang.harness.package_product.private_data.snapshot import (
    _OWNER_ID,
    _capture_target_snapshot,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    _DELETION_EVENT_CODEC as _CODEC,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataDeletionEventV1 as CodingArchPrivateDataDeletionEventV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataTargetSnapshotV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    PluginPrivateDataDeletionConfirmationV1 as PluginPrivateDataDeletionConfirmationV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    PluginPrivateDataDeletionPlanV1 as PluginPrivateDataDeletionPlanV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    _deletion_receipt_id as _receipt_id,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    _deletion_tombstone_name as _tombstone_name,
)
from loushang.harness.plugin_management._private_data_journal import (
    bind_product_state_journal,
)
from loushang.harness.plugin_management.private_data_deletion_journal import (
    PRIVATE_DATA_DELETION_JOURNAL_NAME as _JOURNAL_NAME,
)
from loushang.harness.plugin_management.private_data_deletion_journal import (
    PosixProductDeletionJournal,
)
from loushang.harness.sdk_surface import _restore_identity, _restore_module_identities


class CodingArchPrivateDataDeletionJournal(
    PosixProductDeletionJournal[
        CodingArchPrivateDataTargetSnapshotV1, CodingArchPrivateDataDeletionEventV1
    ]
):
    __init__ = bind_product_state_journal(
        PosixProductDeletionJournal.__init__,
        _JOURNAL_NAME, "Coding Arch deletion Product state root is invalid",
        event_type=CodingArchPrivateDataDeletionEventV1, codec=_CODEC, label="Coding Arch deletion",
    )

    _posix_owner_id = _OWNER_ID
    _posix_capture = staticmethod(_capture_target_snapshot)
    _posix_tombstone_name = staticmethod(_tombstone_name)
    _posix_receipt_id = staticmethod(_receipt_id)


__all__ = [
    "CodingArchPrivateDataDeletionEventV1",
    "CodingArchPrivateDataDeletionJournal",
]


_restore_identity(CodingArchPrivateDataDeletionJournal, __name__, "loushang.coding.package_private_data_deletion_journal", set())


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_posix_private_deletion_journal"
)
