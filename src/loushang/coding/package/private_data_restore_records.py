"""Platform-neutral plan and result records for Coding Arch backup restore."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.harness.plugin_management._private_data_records import (
    PrivateDataRestorePlanWire,
)

from .private_data_backup_records import _PLUGIN_ID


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


__all__ = ["CodingArchPrivateDataRestorePlanV1", "CodingArchPrivateDataRestoreResultV1"]
