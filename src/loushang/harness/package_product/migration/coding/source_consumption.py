"""Replayable Product consumption of one accepted old plugin_sources entry."""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import TYPE_CHECKING

from loushang.harness.package_product.application.wheel_sources import (
    trust_class_for_legacy_data_resource,
)
from loushang.harness.package_product.migration.coding.installation_inventory import (
    _read_legacy_inventory,
)
from loushang.harness.package_product.migration.coding.local_acceptance import (
    CodingLegacyLocalAcceptanceV1,
    reopen_coding_legacy_installed_local_acceptance,
)
from loushang.harness.package_product.migration.coding.source_evidence import (
    read_coding_legacy_source_evidence as read_coding_legacy_source_evidence,
)
from loushang.harness.package_product.migration.coding.source_snapshot import (
    _CONSUMPTION_BLOCKING_SOURCE_KEYS,
    _source_projection,
)
from loushang.harness.package_product.migration.consumption import (
    _SourceConsumptionProtocol,
)
from loushang.harness.package_product.migration.local_migration import (
    PosixLegacyLocalAdoptions,
    PosixLegacyProductReplay,
    _LegacyLocalEnablementReceipt,
    _LegacyLocalInstallationResult,
    _LegacyLocalInstallPolicy,
    _LegacyLocalInstallReceipt,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.package_product._coding_package_layout import (
        CodingPluginLifecycleStateLayout,
    )
    from loushang.harness.package_product.application.bootstrap import (
        FreshProductBootstrap,
    )
    from loushang.harness.package_product.application.runtime import (
        _SessionManagerT,
    )
    from loushang.harness.package_product.migration.coding.records import (
        CodingLegacyLocalAdoptionReviewV1,
    )
    from loushang.harness.package_product.migration.coding.snapshot_member import (
        CodingPackagePreBCutover,
    )

_MAX_RECEIPT_BYTES = 4096


class CodingLegacySourceConsumptionError(RuntimeError):
    """The accepted old Source cannot be safely consumed or replayed."""


_consumption_protocol = partial(
    _SourceConsumptionProtocol.from_snapshot,
    read_source=read_coding_legacy_source_evidence,
    read_inventory=_read_legacy_inventory,
    reopen_acceptance=reopen_coding_legacy_installed_local_acceptance,
    projection=_source_projection,
    other_source_keys=_CONSUMPTION_BLOCKING_SOURCE_KEYS,
    error_type=CodingLegacySourceConsumptionError,
    max_receipt_bytes=_MAX_RECEIPT_BYTES,
)


__all__ = ["CodingLegacySourceConsumptionError"]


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


@compatibility_record
class CodingLegacyLocalInstallReceiptV1(_LegacyLocalInstallReceipt):
    pass


@compatibility_record
class CodingLegacyLocalEnablementReceiptV1(_LegacyLocalEnablementReceipt):
    pass


@dataclass(frozen=True, slots=True)
class CodingLegacyLocalSkillAdoptionV1:
    acceptance: CodingLegacyLocalAcceptanceV1
    installation: CodingLegacyLocalInstallReceiptV1
    enablement: CodingLegacyLocalEnablementReceiptV1 | None


CodingLegacyLocalDataAdoptionV1 = CodingLegacyLocalSkillAdoptionV1


def _project_local_adoption_receipt(
    acceptance: CodingLegacyLocalAcceptanceV1,
    installation: _LegacyLocalInstallationResult,
    enablement: _LegacyLocalInstallationResult | None,
    plugin_id: str,
) -> CodingLegacyLocalSkillAdoptionV1:
    return CodingLegacyLocalSkillAdoptionV1(
        acceptance,
        CodingLegacyLocalInstallReceiptV1._from_replay(installation, plugin_id),
        None if enablement is None else CodingLegacyLocalEnablementReceiptV1._from_replay(enablement, plugin_id),
    )


def bind_coding_legacy_product_replay(
    *,
    bootstrap: FreshProductBootstrap[CodingPluginLifecycleStateLayout, CodingPackagePreBCutover, _SessionManagerT],
) -> PosixLegacyProductReplay[
    CodingPluginLifecycleStateLayout, CodingLegacyLocalAdoptionReviewV1, CodingLegacyLocalAcceptanceV1,
    CodingLegacyLocalSkillAdoptionV1,
]:
    """Share current Package source custody between reviewed installation and replay."""
    from loushang.harness.package_product.application.runtime import (
        open_fenced_product_settlement_reader,
    )
    from loushang.harness.package_product.migration.coding.builtin_acceptance import (
        accept_coding_first_b_builtin_only,
        read_coding_first_b_builtin_only_acceptance,
    )
    from loushang.harness.package_product.migration.coding.disabled_acceptance import (
        accept_coding_first_b_disabled_only,
        read_coding_first_b_disabled_only_acceptance,
    )
    from loushang.harness.package_product.migration.coding.local_acceptance import (
        _acceptance,
    )
    from loushang.harness.package_product.migration.coding.removed_acceptance import (
        accept_coding_first_b_removed_local,
        read_coding_first_b_removed_local_acceptance,
    )
    from loushang.harness.package_product.migration.coding.source_evidence import (
        _DATA_ADMISSION,
    )

    source_catalogs = bootstrap.source_catalogs
    local_adoptions = PosixLegacyLocalAdoptions(
        acceptance=_acceptance,
        open_settings=bootstrap.open_settings,
        open_application=bootstrap.open_application,
        consume_source=_consumption_protocol,
        source_admission=_DATA_ADMISSION,
        source_catalog=source_catalogs.legacy,
        install_policy=_INSTALL_POLICY,
        bootstrap_policy=bootstrap.policy,
        open_manifests=partial(
            open_fenced_product_settlement_reader,
            source_catalogs=source_catalogs,
        ),
        policy_revision=source_catalogs.policy_revision,
        trust_classes=source_catalogs.legacy_trust_classes,
        product_label="Coding",
        removal_label="Coding removed builtin Product",
        handoff_error="Coding legacy adoption handoff changed",
    )
    return PosixLegacyProductReplay(
        local_adoptions=local_adoptions,
        project_local_receipt=_project_local_adoption_receipt,
        read_inventory=_read_legacy_inventory,
        disabled=(
            read_coding_first_b_disabled_only_acceptance,
            partial(bootstrap.adopt_reviewed, accept_review=accept_coding_first_b_disabled_only),
        ),
        builtin=(
            read_coding_first_b_builtin_only_acceptance,
            partial(
                bootstrap.adopt_reviewed,
                accept_review=accept_coding_first_b_builtin_only,
                removal_label="Coding removed builtin Product",
                native_candidate_label="Windows builtin migration candidate",
            ),
        ),
        removed=(
            read_coding_first_b_removed_local_acceptance,
            partial(
                bootstrap.adopt_reviewed,
                accept_review=accept_coding_first_b_removed_local,
                removal_label="Coding removed local Product",
            ),
        ),
        bootstrap=partial(
            bootstrap.install, windows_candidate=False, require_current_admission=None,
        ),
        default_local_kind="skill",
        removals_pending="Coding old local removals need explicit adoption or retry",
        pre_adoption_removals_pending=(
            "Coding old local removals need explicit adoption before active locals"
        ),
        sources_pending="Coding old local Skills need explicit adoption or retry",
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._coding_legacy_source_consumption"
)
