"""Prepare Coding’s initial Catalog and recheck its admission evidence on refresh."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from loushang.coding.composition.base_plugin import (
    CodingBasePluginAssembly,
    CodingBasePluginSessionPreparation,
    prepare_coding_base_plugin_session,
    prepare_coding_base_resource_plan_seed,
)
from loushang.coding.composition.base_product import (
    CodingBaseProductCompilation,
)
from loushang.coding.composition.capability_plugins import (
    CodingCapabilityPluginCompositionAssembly,
    CodingCapabilityPluginCompositionPreparation,
    CodingCapabilityPluginCompositionRequest,
)
from loushang.coding.composition.capability_specs import CodingCapabilityPluginConfig
from loushang.coding.composition.external_data import (
    CodingExternalDataProductCompilation,
)
from loushang.coding.composition.product_capability_plugins import (
    CodingBuiltinProductCompositionPreparation,
)
from loushang.coding.composition.product_capability_plugins import (
    _prepare_fenced_capabilities as _prepare_fenced_capabilities,
)
from loushang.coding.resources.catalog import (
    _PACKAGE_COMPILER,
    CODING_PRODUCT_BASE_DISABLED_RESOURCE_CATALOG_SOURCE_POLICY,
    CODING_STANDARD_RESOURCE_CATALOG_SOURCE_POLICY,
    CodingResourceCatalogSourcePolicy,
    build_coding_initial_resource_catalog_adapter,
    finalize_coding_package_plugin_plan_seed,  # noqa: F401
)
from loushang.coding.resources.catalog import (
    prepare_coding_package_plugin_plan_seed as prepare_coding_package_plugin_plan_seed,
)
from loushang.harness.session.bootstrap_construction import (
    LegacyCatalogBasePreparer,
    SessionStartupCustody,
)
from loushang.harness.session.product_composition_assembly import (
    CatalogPackageCompiler,
    ProductPluginPlanSeed,
)


@dataclass(slots=True, kw_only=True)
class InitialCatalogHandoff(
    SessionStartupCustody[
        CodingCapabilityPluginCompositionPreparation,
        CodingResourceCatalogSourcePolicy,
        CodingBaseProductCompilation,
        CodingExternalDataProductCompilation,
        CodingBuiltinProductCompositionPreparation,
        CodingBasePluginAssembly,
        CodingBasePluginSessionPreparation,
        CodingCapabilityPluginCompositionRequest,
        CodingCapabilityPluginConfig,
        CodingCapabilityPluginCompositionAssembly,
    ]
):
    """Keep startup Catalog projection and its Session intake in one place."""

    disabled_source_policy: CodingResourceCatalogSourcePolicy = field(
        default=CODING_PRODUCT_BASE_DISABLED_RESOURCE_CATALOG_SOURCE_POLICY, init=False
    )
    initial_data_source_policy: CodingResourceCatalogSourcePolicy = field(
        default=CODING_STANDARD_RESOURCE_CATALOG_SOURCE_POLICY, init=False
    )
    legacy_packages: CatalogPackageCompiler = field(default=_PACKAGE_COMPILER, init=False)
    legacy_base_refresh_seed: Callable[
        [CodingBasePluginAssembly], ProductPluginPlanSeed | None
    ] = field(default=prepare_coding_base_resource_plan_seed, init=False)
    prepare_legacy_base: LegacyCatalogBasePreparer[
        CodingBasePluginAssembly, CodingBasePluginSessionPreparation
    ] = field(default=prepare_coding_base_plugin_session, init=False)
    _bind_catalog_adapter = staticmethod(build_coding_initial_resource_catalog_adapter)
