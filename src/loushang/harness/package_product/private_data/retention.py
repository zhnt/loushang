"""Coding Arch bindings for the shared backup-expiry records."""

from __future__ import annotations

from loushang.harness.package_product.private_data.topology import (
    BackupRetentionProjection,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    _CONFIRMATION_PREFIX as _CONFIRMATION_PREFIX,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryConfirmationV1 as CodingArchPrivateDataBackupExpiryConfirmationV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryPlanV1 as CodingArchPrivateDataBackupExpiryPlanV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingArchPrivateDataBackupExpiryReceiptV1 as CodingArchPrivateDataBackupExpiryReceiptV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    ExpiryPlan as ExpiryPlan,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    PluginInstallationKeyV1 as PluginInstallationKeyV1,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    PrivateDataBackupExpiryConfirmationWire as PrivateDataBackupExpiryConfirmationWire,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    _expiry_tombstone_name as _tombstone_name,
)
from loushang.harness.plugin_management._arch_private_data_records import (
    require_expiry_plan_installation as require_expiry_plan_installation,
)

_RETENTION = BackupRetentionProjection(
    revision_domain=b"loushang.coding-arch-backup-retention/v1\0",
    revision_prefix="coding-arch-backup:",
    tombstone_name=_tombstone_name,
)

__all__ = [
    "CodingArchPrivateDataBackupExpiryPlanV1",
    "CodingArchPrivateDataBackupExpiryConfirmationV1",
    "CodingArchPrivateDataBackupExpiryReceiptV1",
]
