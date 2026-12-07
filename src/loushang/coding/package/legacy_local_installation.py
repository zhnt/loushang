"""Internal Product transaction for one accepted legacy data-only Wheel."""

from __future__ import annotations

from functools import partial

from loushang.harness.package_product._application_runtime import (
    open_fenced_product_settlement_reader,
)
from loushang.harness.package_product._coding_legacy_local_acceptance import (
    _acceptance,
)
from loushang.harness.package_product._coding_legacy_source_consumption import (
    _consumption_protocol,
)
from loushang.harness.package_product._coding_legacy_source_evidence import (
    _DATA_ADMISSION,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
)
from loushang.harness.package_product._coding_wheel_sources import (
    LEGACY_LOCAL_DATA_TRUST_CLASSES,
    CodingLegacyLocalBindingCatalog,
    trust_class_for_legacy_data_resource,
)
from loushang.harness.package_product._legacy_local_migration import (
    PosixLegacyLocalAdoptions,
    _LegacyLocalEnablementReceipt,
    _LegacyLocalInstallPolicy,
    _LegacyLocalInstallReceipt,
)
from loushang.harness.plugin_management.records import (
    PluginPackageRevisionRefV1 as PluginPackageRevisionRefV1,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)

from ..control.settings_store import open_coding_workspace_settings
from .product_runtime import (
    _CODING_BUILTIN_BOOTSTRAP_POLICY,
    _SOURCE_CATALOGS,
    CODING_PACKAGE_PRODUCT_POLICY_REVISION,
    open_coding_fenced_product_application_owner,
)


class CodingLegacyLocalInstallationError(RuntimeError):
    """A reviewed local Plugin cannot be installed by this Product operation."""


_INSTALL_POLICY = _LegacyLocalInstallPolicy(
    product_id="coding",
    install_prefix="coding-legacy-local-install:",
    enable_prefix="coding-legacy-local-enable:",
    session_prefix="coding-legacy-local:",
    source_trust=trust_class_for_legacy_data_resource,
    error_type=CodingLegacyLocalInstallationError,
)


_LOCAL_ADOPTIONS = PosixLegacyLocalAdoptions(
    acceptance=_acceptance,
    open_settings=open_coding_workspace_settings,
    open_application=open_coding_fenced_product_application_owner,
    consume_source=_consumption_protocol,
    source_admission=_DATA_ADMISSION,
    source_catalog=CodingLegacyLocalBindingCatalog,
    install_policy=_INSTALL_POLICY,
    bootstrap_policy=_CODING_BUILTIN_BOOTSTRAP_POLICY,
    open_manifests=partial(
        open_fenced_product_settlement_reader,
        layout_type=CodingPluginLifecycleStateLayout,
        source_catalogs=_SOURCE_CATALOGS,
    ),
    policy_revision=CODING_PACKAGE_PRODUCT_POLICY_REVISION,
    trust_classes=LEGACY_LOCAL_DATA_TRUST_CLASSES,
    product_label="Coding",
    removal_label="Coding removed builtin Product",
    handoff_error="Coding legacy adoption handoff changed",
)


@compatibility_record
class CodingLegacyLocalInstallReceiptV1(_LegacyLocalInstallReceipt):
    pass


@compatibility_record
class CodingLegacyLocalEnablementReceiptV1(_LegacyLocalEnablementReceipt):
    pass


__all__ = [
    "CodingLegacyLocalInstallationError",
    "CodingLegacyLocalInstallReceiptV1",
    "CodingLegacyLocalEnablementReceiptV1",
]
