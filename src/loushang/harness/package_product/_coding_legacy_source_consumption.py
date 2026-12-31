"""Compatibility exports for migration.coding.source_consumption."""

from .migration.coding.source_consumption import _INSTALL_POLICY as _INSTALL_POLICY
from .migration.coding.source_consumption import (
    _MAX_RECEIPT_BYTES as _MAX_RECEIPT_BYTES,
)
from .migration.coding.source_consumption import (
    CodingLegacyLocalDataAdoptionV1 as CodingLegacyLocalDataAdoptionV1,
)
from .migration.coding.source_consumption import (
    CodingLegacyLocalEnablementReceiptV1 as CodingLegacyLocalEnablementReceiptV1,
)
from .migration.coding.source_consumption import (
    CodingLegacyLocalInstallationError as CodingLegacyLocalInstallationError,
)
from .migration.coding.source_consumption import (
    CodingLegacyLocalInstallReceiptV1 as CodingLegacyLocalInstallReceiptV1,
)
from .migration.coding.source_consumption import (
    CodingLegacyLocalSkillAdoptionV1 as CodingLegacyLocalSkillAdoptionV1,
)
from .migration.coding.source_consumption import (
    CodingLegacySourceConsumptionError as CodingLegacySourceConsumptionError,
)
from .migration.coding.source_consumption import (
    _consumption_protocol as _consumption_protocol,
)
from .migration.coding.source_consumption import (
    _project_local_adoption_receipt as _project_local_adoption_receipt,
)
from .migration.coding.source_consumption import (
    bind_coding_legacy_product_replay as bind_coding_legacy_product_replay,
)
from .migration.coding.source_consumption import (
    read_coding_legacy_source_evidence as read_coding_legacy_source_evidence,
)

__all__ = ["CodingLegacySourceConsumptionError"]
