"""Read and write the published Arch installation backup and recovery records.

The historical wire identities remain necessary for retained archives and receipts.
Installation selection and permission to perform effects come from the product.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.sdk_surface import _restore_identity

from ._private_data_expiry import (
    PRIVATE_DATA_BACKUP_EXPIRY_JOURNAL_NAME,
    ExpiryPlan,
    PrivateDataBackupExpiryConfirmationWire,
    PrivateDataBackupExpiryEventWire,
    PrivateDataBackupExpiryReceiptWire,
    PrivateDataExpiryJournal,
    expiry_confirmation_digest,
)
from ._private_data_journal import bind_product_state_journal
from ._private_data_records import (
    PrivateDataMemberV1,
    PrivateDataRestorePlanWire,
    PrivateDataTargetSnapshotV1,
    WindowsPrivateArchiveSnapshotRecord,
)
from ._private_data_restore_windows import WindowsRestorePublication
from .private_data_backup import (
    PrivateArchiveManifestCodec,
    PrivateDataBackupReceiptWire,
)
from .private_data_deletion import (
    PluginPrivateDataDeletionConfirmationV1,
    PluginPrivateDataDeletionEventV1,
    PluginPrivateDataDeletionPlanV1,
    confirmed_deletion_digest,
)
from .private_data_restore_journal import (
    PRIVATE_DATA_RESTORE_CONFIRMATION_JOURNAL_NAME,
    PRIVATE_DATA_RESTORE_JOURNAL_NAME,
    PrivateDataRestoreConfirmation,
    PrivateDataRestoreConfirmationJournal,
    PrivateDataRestoreEvent,
    PrivateDataRestoreJournal,
)
from .records import PluginInstallationKeyV1

ARCH_SNAPSHOT_MAX_ENTRIES = 4096
_ARCH_RESTORE_STAGE_PREFIX = ".arch-restore-"


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataMemberV1(PrivateDataMemberV1):
    label: ClassVar[str] = "Coding Arch"


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataTargetSnapshotV1(
    PrivateDataTargetSnapshotV1[CodingArchPrivateDataMemberV1]
):
    label: ClassVar[str] = "Coding Arch"
    max_entries: ClassVar[int] = ARCH_SNAPSHOT_MAX_ENTRIES
    fingerprint_domain: ClassVar[bytes] = (
        b"loushang.coding-arch-private-data-preview/v1\0"
    )
    members: tuple[CodingArchPrivateDataMemberV1, ...]

    @classmethod
    def member_from_dict(cls, value: object) -> CodingArchPrivateDataMemberV1:
        return CodingArchPrivateDataMemberV1.from_dict(value)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupArchiveSnapshotV1(
    WindowsPrivateArchiveSnapshotRecord[CodingArchPrivateDataMemberV1]
):
    """Archive root plus a full 4096-member files snapshot and manifest."""

    label: ClassVar[str] = "Windows Coding Arch"
    fingerprint_domain: ClassVar[bytes] = (
        b"loushang.coding-arch-windows-backup-archive/v1\0"
    )
    root_path_digest: str
    root_identity: tuple[int, int, int, int, int]
    files: CodingArchPrivateDataTargetSnapshotV1
    manifest: CodingArchPrivateDataMemberV1

    @classmethod
    def _archive_files_type(cls) -> type[CodingArchPrivateDataTargetSnapshotV1]:
        return CodingArchPrivateDataTargetSnapshotV1

    @classmethod
    def _archive_manifest_type(cls) -> type[CodingArchPrivateDataMemberV1]:
        return CodingArchPrivateDataMemberV1


_PLUGIN_ID = "coding.arch.default"


_RECEIPT_PREFIX = "arch-backup:"


@compatibility_record
class CodingArchPrivateDataBackupReceiptV1(PrivateDataBackupReceiptWire):
    _plugin_id = _PLUGIN_ID
    _label = "Coding Arch"
    _backup_domain = b"loushang.coding-arch-private-data-backup/v1\0"
    _receipt_prefix = _RECEIPT_PREFIX
    _invalid_fields = "Coding Arch backup receipt fields are invalid"


def backup_id(
    key: PluginInstallationKeyV1, target: CodingArchPrivateDataTargetSnapshotV1
) -> str:
    return CodingArchPrivateDataBackupReceiptV1._backup_id_for(key, target)


def backup_manifest_codec(
    *, windows: bool
) -> PrivateArchiveManifestCodec[
    CodingArchPrivateDataTargetSnapshotV1, CodingArchPrivateDataBackupReceiptV1
]:
    return PrivateArchiveManifestCodec(
        CodingArchPrivateDataTargetSnapshotV1,
        CodingArchPrivateDataBackupReceiptV1,
        windows=windows,
    )


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataDeletionEventV1(
    PluginPrivateDataDeletionEventV1[CodingArchPrivateDataTargetSnapshotV1]
):
    target: CodingArchPrivateDataTargetSnapshotV1
    target_type = CodingArchPrivateDataTargetSnapshotV1


def _deletion_tombstone_name(started: CodingArchPrivateDataDeletionEventV1) -> str:
    digest = confirmed_deletion_digest(
        started.plan,
        started.confirmation,
        domain=b"loushang.coding-arch-private-data-tombstone/v1\0",
    )
    return ".deleting-" + digest


def _deletion_receipt_id(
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


_DELETION_EVENT_CODEC = CodingArchPrivateDataDeletionEventV1._bind_journal_codec(
    message="Coding Arch private-data deletion event is invalid",
    code="coding_arch_private_data_deletion_record_invalid",
)


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataRestorePlanV1(PrivateDataRestorePlanWire):
    _label = "Coding Arch"
    _plugin_id = _PLUGIN_ID
    _fingerprint_domain = b"loushang.coding-arch-restore-plan/v1\0"
    _invalid_fields = "Coding Arch restore plan fields are invalid"


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataRestoreResultV1:
    backup_id: str
    disposition: str
    restore_id: str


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


_RESTORE_EVENT_CODEC = CodingArchPrivateDataRestoreEventV1._bind_journal_codec(
    message="Coding Arch restore event is invalid",
    code="coding_arch_restore_event_invalid",
)


class CodingArchPrivateDataRestoreJournal(
    PrivateDataRestoreJournal[CodingArchPrivateDataRestoreEventV1]
):
    __init__ = bind_product_state_journal(
        PrivateDataRestoreJournal.__init__,
        PRIVATE_DATA_RESTORE_JOURNAL_NAME,
        "Coding Arch restore state root is invalid",
        event_type=CodingArchPrivateDataRestoreEventV1,
        identity_for=restore_id_for,
        codec=_RESTORE_EVENT_CODEC,
        label="Coding Arch",
    )


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataRestoreConfirmationV1(PrivateDataRestoreConfirmation):
    _label = "Coding Arch"
    _plugin_id = _PLUGIN_ID
    _restore_id_prefix = CodingArchPrivateDataRestoreEventV1._restore_id_prefix
    _restore_id_domain = CodingArchPrivateDataRestoreEventV1._restore_id_domain
    _confirmation_prefix = "arch-restore-confirm:"
    _confirmation_domain = b"loushang.coding-arch-restore-confirmation/v1\0"
    _invalid_fields = "Coding Arch restore confirmation fields are invalid"


_RESTORE_CONFIRMATION_CODEC = (
    CodingArchPrivateDataRestoreConfirmationV1._bind_journal_codec(
        message="Coding Arch restore confirmation is invalid",
        code="coding_arch_restore_confirmation_invalid",
    )
)


class CodingArchPrivateDataRestoreConfirmationJournal(
    PrivateDataRestoreConfirmationJournal[CodingArchPrivateDataRestoreConfirmationV1]
):
    __init__ = bind_product_state_journal(
        PrivateDataRestoreConfirmationJournal.__init__,
        PRIVATE_DATA_RESTORE_CONFIRMATION_JOURNAL_NAME,
        "Coding Arch restore confirmation root is invalid",
        record_type=CodingArchPrivateDataRestoreConfirmationV1,
        codec=_RESTORE_CONFIRMATION_CODEC,
        label="Coding Arch",
    )


_CONFIRMATION_PREFIX = "arch-backup-expiry-confirm:"


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupExpiryPlanV1(ExpiryPlan):
    _label = "Coding Arch"
    _plugin_id = _PLUGIN_ID
    _backup_receipt_prefix = _RECEIPT_PREFIX
    _restore_confirmation_prefix = "arch-restore-confirm:"
    _fingerprint_domain = b"loushang.coding-arch-backup-expiry-plan/v1\0"
    _invalid_fields = "Coding Arch backup expiry plan fields are invalid"


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupExpiryConfirmationV1(
    PrivateDataBackupExpiryConfirmationWire
):
    _label = "Coding Arch"
    _confirmation_prefix = _CONFIRMATION_PREFIX
    _confirmation_domain = b"loushang.coding-arch-backup-expiry-confirmation/v1\0"
    _invalid_fields = "Coding Arch backup expiry confirmation fields are invalid"


@dataclass(frozen=True, slots=True)
class CodingArchPrivateDataBackupExpiryReceiptV1(PrivateDataBackupExpiryReceiptWire):
    _label = "Coding Arch"
    _plugin_id = _PLUGIN_ID
    _confirmation_prefix = _CONFIRMATION_PREFIX
    _receipt_prefix = "arch-backup-expiry:"
    _receipt_domain = b"loushang.coding-arch-backup-expiry-receipt/v1\0"
    _invalid_fields = "Coding Arch backup expiry receipt fields are invalid"


def require_expiry_plan_installation(
    plan: object, key: PluginInstallationKeyV1, *, label: str = "Coding Arch"
) -> None:
    CodingArchPrivateDataBackupExpiryPlanV1.require_installation(plan, key, label=label)


def _expiry_tombstone_name(
    plan: ExpiryPlan,
    confirmation: PrivateDataBackupExpiryConfirmationWire,
) -> str:
    return ".expiring-" + expiry_confirmation_digest(
        b"loushang.coding-arch-backup-expiry-tombstone/v1\0",
        confirmation.confirmation_id,
        plan.fingerprint,
    )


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


_POSIX_EXPIRY_EVENT_CODEC = (
    CodingArchPrivateDataBackupExpiryEventV1._bind_journal_codec(
        message="Coding Arch backup expiry event is invalid",
        code="coding_arch_backup_expiry_record_invalid",
    )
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
        PRIVATE_DATA_BACKUP_EXPIRY_JOURNAL_NAME,
        "Coding Arch backup expiry state root is invalid",
        codec=_POSIX_EXPIRY_EVENT_CODEC,
    )

    _label = "Coding Arch"
    _event_wire_type = CodingArchPrivateDataBackupExpiryEventV1

    @property
    def _event_factory(self) -> type[CodingArchPrivateDataBackupExpiryEventV1]:
        return CodingArchPrivateDataBackupExpiryEventV1


_POSIX_EXPIRY_EVENT_SCHEMA = (
    CodingArchPrivateDataBackupExpiryEventV1._bind_expiry_event_schema()
)


@dataclass(frozen=True, slots=True)
class CodingWindowsArchRestorePublicationV1(WindowsRestorePublication):
    _label = "Windows Coding Arch"
    _restore_id_pattern = re.compile(r"arch-restore:[0-9a-f]{64}")
    _stage_prefix = _ARCH_RESTORE_STAGE_PREFIX
    _stage_suffix = ".staging"
    _invalid_fields = "Windows Coding Arch restore publication fields changed"


@dataclass(frozen=True, slots=True)
class CodingWindowsArchBackupExpiryEventV1(PrivateDataBackupExpiryEventWire):
    plan: CodingArchPrivateDataBackupExpiryPlanV1
    confirmation: CodingArchPrivateDataBackupExpiryConfirmationV1
    archive: CodingWindowsArchBackupArchiveSnapshotV1 | None = None
    receipt: CodingArchPrivateDataBackupExpiryReceiptV1 | None = None

    _label = "Windows Coding Arch"
    _plan_type = CodingArchPrivateDataBackupExpiryPlanV1
    _confirmation_type = CodingArchPrivateDataBackupExpiryConfirmationV1
    _archive_type = CodingWindowsArchBackupArchiveSnapshotV1
    _receipt_type = CodingArchPrivateDataBackupExpiryReceiptV1
    _unstarted_effects_error = "Unstarted Windows Coding Arch backup expiry has effects"
    _unfinished_receipt_error = (
        "Unfinished Windows Coding Arch backup expiry has receipt"
    )
    _invalid_fields = "Windows Coding Arch backup expiry event fields changed"


_WINDOWS_EXPIRY_EVENT_SCHEMA = (
    CodingWindowsArchBackupExpiryEventV1._bind_expiry_event_schema()
)


def read_arch_private_data_expiry_events(
    state_root: Path,
) -> tuple[PrivateDataBackupExpiryEventWire, ...]:
    return CodingArchPrivateDataBackupExpiryJournal(state_root).events()


# The old modules expose these private callbacks under their original names.
for _callback, _name in (
    (_deletion_tombstone_name, "_tombstone_name"),
    (_deletion_receipt_id, "_receipt_id"),
    (_expiry_tombstone_name, "_tombstone_name"),
):
    _callback.__name__ = _callback.__qualname__ = _name


for _legacy_name, _values in {
    "private_data_deletion_preview": (
        CodingArchPrivateDataMemberV1,
        CodingArchPrivateDataTargetSnapshotV1,
    ),
    "private_data_windows_archive_snapshot": (
        CodingWindowsArchBackupArchiveSnapshotV1,
    ),
    "private_data_backup_records": (
        CodingArchPrivateDataBackupReceiptV1,
        backup_id,
        backup_manifest_codec,
    ),
    "private_data_deletion_journal": (
        CodingArchPrivateDataDeletionEventV1,
        _deletion_tombstone_name,
        _deletion_receipt_id,
    ),
    "private_data_restore_records": (
        CodingArchPrivateDataRestorePlanV1,
        CodingArchPrivateDataRestoreResultV1,
    ),
    "private_data_restore_journal": (
        CodingArchPrivateDataRestoreEventV1,
        restore_id_for,
        CodingArchPrivateDataRestoreJournal,
    ),
    "private_data_restore_confirmation": (
        CodingArchPrivateDataRestoreConfirmationV1,
        CodingArchPrivateDataRestoreConfirmationJournal,
    ),
    "private_data_backup_expiry_records": (
        CodingArchPrivateDataBackupExpiryPlanV1,
        CodingArchPrivateDataBackupExpiryConfirmationV1,
        CodingArchPrivateDataBackupExpiryReceiptV1,
        require_expiry_plan_installation,
        _expiry_tombstone_name,
    ),
    "private_data_backup_expiry_journal": (
        CodingArchPrivateDataBackupExpiryEventV1,
        CodingArchPrivateDataBackupExpiryJournal,
    ),
    "private_data_windows_restore_journal": (CodingWindowsArchRestorePublicationV1,),
    "private_data_windows_backup_expiry_journal": (
        CodingWindowsArchBackupExpiryEventV1,
    ),
}.items():
    _legacy_module = f"loushang.coding.package_{_legacy_name}"
    _seen: set[int] = set()
    for _value in _values:
        _restore_identity(_value, __name__, _legacy_module, _seen)
