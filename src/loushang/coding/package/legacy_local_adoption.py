"""Bind Harness replay to the Coding workspace and Package Product."""

from __future__ import annotations

from loushang.coding.control.settings_store import open_coding_workspace_settings
from loushang.harness.package_product._coding_legacy_local_acceptance import (
    CodingLegacyLocalAcceptanceV1 as CodingLegacyLocalAcceptanceV1,
)
from loushang.harness.package_product._coding_legacy_source_consumption import (
    CodingLegacyLocalDataAdoptionV1,
    CodingLegacyLocalSkillAdoptionV1,
    bind_coding_legacy_product_replay,
)
from loushang.harness.package_product._coding_legacy_source_consumption import (
    CodingLegacyLocalEnablementReceiptV1 as CodingLegacyLocalEnablementReceiptV1,
)
from loushang.harness.package_product._coding_legacy_source_consumption import (
    CodingLegacyLocalInstallReceiptV1 as CodingLegacyLocalInstallReceiptV1,
)

from .product_runtime import (
    _FRESH_BOOTSTRAP,
    open_coding_fenced_product_application_owner,
)

_PRODUCT_REPLAY = bind_coding_legacy_product_replay(
    open_settings=open_coding_workspace_settings,
    open_application=open_coding_fenced_product_application_owner,
    bootstrap=_FRESH_BOOTSTRAP,
)
_LOCAL_ADOPTIONS = _PRODUCT_REPLAY.local_adoptions


__all__ = [
    "CodingLegacyLocalDataAdoptionV1",
    "CodingLegacyLocalSkillAdoptionV1",
]
