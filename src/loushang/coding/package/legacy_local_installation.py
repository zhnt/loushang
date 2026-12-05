"""Internal Product transaction for one accepted legacy data-only Wheel."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import Self

from loushang.harness.package_product._application_runtime import (
    open_fenced_product_settlement_reader,
)
from loushang.harness.package_product._legacy_local_migration import (
    PosixLegacyLocalAdoptions,
    _LegacyLocalInstallationResult,
    _LegacyLocalInstallPolicy,
)
from loushang.harness.plugin_management.records import (
    PluginPackageRevisionRefV1,
)

from ..control.settings_store import open_coding_workspace_settings
from .epoch_layout import CodingPluginLifecycleStateLayout
from .legacy_binding_catalog import CodingLegacyLocalBindingCatalog
from .legacy_data_trust import (
    LEGACY_LOCAL_DATA_TRUST_CLASSES,
    trust_class_for_legacy_data_resource,
)
from .legacy_local_acceptance import (
    _acceptance,
)
from .legacy_review import _reviewed_local_builtin_choices
from .legacy_skill_cutover_admission import _DATA_ADMISSION
from .legacy_source_consumption import _consumption_protocol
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
    reviewed_choices=lambda accepted: _reviewed_local_builtin_choices(accepted.review),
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


@dataclass(frozen=True, slots=True)
class CodingLegacyLocalInstallReceiptV1:
    acceptance_id: str
    operation_id: str
    desired_command_id: str
    plugin_id: str
    package_revision: PluginPackageRevisionRefV1

    @classmethod
    def _from_replay(cls, result: _LegacyLocalInstallationResult, plugin_id: str) -> Self:
        return cls(
            result.acceptance_id, result.install_operation_id, result.install_command_id,
            plugin_id, result.package_revision,
        )


@dataclass(frozen=True, slots=True)
class CodingLegacyLocalEnablementReceiptV1:
    acceptance_id: str
    install_operation_id: str
    install_command_id: str
    enable_operation_id: str
    plugin_id: str
    package_revision: PluginPackageRevisionRefV1

    @classmethod
    def _from_replay(cls, result: _LegacyLocalInstallationResult, plugin_id: str) -> Self:
        return cls(
            result.acceptance_id, result.install_operation_id, result.install_command_id,
            result.enable_operation_id, plugin_id, result.package_revision,
        )


__all__ = [
    "CodingLegacyLocalInstallationError",
    "CodingLegacyLocalInstallReceiptV1",
    "CodingLegacyLocalEnablementReceiptV1",
]
