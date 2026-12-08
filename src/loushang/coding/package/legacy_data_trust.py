"""Compatibility imports for the Package data Wheel trust policy."""

from loushang.harness.package_product._coding_wheel_sources import (
    CodingLegacyDataResourceKind as CodingLegacyDataResourceKind,
)
from loushang.harness.package_product._coding_wheel_sources import (
    trust_class_for_legacy_data_resource as trust_class_for_legacy_data_resource,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    EXTERNAL_DATA_RESOURCE_OWNERS as EXTERNAL_DATA_RESOURCE_OWNERS,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    EXTERNAL_DATA_TRUST_CLASSES as EXTERNAL_DATA_TRUST_CLASSES,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    EXTERNAL_DATA_TRUST_CLASSES_ORDERED as EXTERNAL_DATA_TRUST_CLASSES_ORDERED,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    LEGACY_LOCAL_DATA_OWNER_BY_TRUST_CLASS as LEGACY_LOCAL_DATA_OWNER_BY_TRUST_CLASS,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    LEGACY_LOCAL_DATA_TRUST_CLASSES as LEGACY_LOCAL_DATA_TRUST_CLASSES,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    permits_external_data_owner as permits_external_data_owner,
)
