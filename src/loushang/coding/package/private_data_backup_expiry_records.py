"""Coding Arch bindings for the shared backup-expiry records."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.plugin_management._private_data_expiry import (
    ExpiryPlan,
    PrivateDataBackupExpiryConfirmationWire,
    PrivateDataBackupExpiryReceiptWire,
    expiry_acceptance_matches,
    expiry_confirmation_digest,
)
from loushang.harness.plugin_management._private_data_records import (
    PRIVATE_DATA_INSTALLATION_KEY_FIELD,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1

from .private_data_backup_records import _PLUGIN_ID, _RECEIPT_PREFIX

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
    if (
        not isinstance(plan, CodingArchPrivateDataBackupExpiryPlanV1)
        or plan.installation_key != key
    ):
        raise ValueError(f"{label} backup expiry plan is foreign")


def require_expiry_acceptance(
    plan: object,
    confirmation: object,
    *,
    label: str,
) -> None:
    if not expiry_acceptance_matches(
        plan,
        confirmation,
        plan_type=CodingArchPrivateDataBackupExpiryPlanV1,
        confirmation_type=CodingArchPrivateDataBackupExpiryConfirmationV1,
    ):
        raise ValueError(f"{label} backup expiry acceptance is invalid")


_SCHEMA_BACKUP_EXPIRY_PLAN_V1 = (
    CodingArchPrivateDataBackupExpiryPlanV1._bind_expiry_plan_schema()
)
_SCHEMA_BACKUP_EXPIRY_CONFIRMATION_V1 = (
    CodingArchPrivateDataBackupExpiryConfirmationV1._bind_wire_schema()
)
_SCHEMA_BACKUP_EXPIRY_RECEIPT_V1 = (
    CodingArchPrivateDataBackupExpiryReceiptV1._bind_wire_schema(
        PRIVATE_DATA_INSTALLATION_KEY_FIELD,
    )
)


def _tombstone_name(
    plan: CodingArchPrivateDataBackupExpiryPlanV1,
    confirmation: CodingArchPrivateDataBackupExpiryConfirmationV1,
) -> str:
    return ".expiring-" + expiry_confirmation_digest(
        b"loushang.coding-arch-backup-expiry-tombstone/v1\0",
        confirmation.confirmation_id,
        plan.fingerprint,
    )


__all__ = [
    "CodingArchPrivateDataBackupExpiryPlanV1",
    "CodingArchPrivateDataBackupExpiryConfirmationV1",
    "CodingArchPrivateDataBackupExpiryReceiptV1",
]
