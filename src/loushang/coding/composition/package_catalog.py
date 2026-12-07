"""Prepare Coding’s initial Catalog and recheck its admission evidence on refresh."""

from __future__ import annotations

from loushang.coding.composition.base_plugin import (
    CodingBasePluginAssembly,
    CodingBasePluginSessionPreparation,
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
    _prepare_fenced_capabilities as _prepare_fenced_capabilities,
)
from loushang.coding.resources.catalog import CodingResourceCatalogSourcePolicy
from loushang.coding.resources.runtime import CodingPackageMaterializer
from loushang.coding.session.manager import SessionManager
from loushang.harness.session.bootstrap_construction import SessionStartupCustody

CatalogStartup = SessionStartupCustody[
    CodingCapabilityPluginCompositionPreparation,
    CodingResourceCatalogSourcePolicy,
    CodingBaseProductCompilation,
    CodingExternalDataProductCompilation,
    CodingBasePluginAssembly,
    CodingBasePluginSessionPreparation,
    CodingCapabilityPluginCompositionRequest,
    CodingCapabilityPluginConfig,
    CodingCapabilityPluginCompositionAssembly,
    CodingPackageMaterializer,
    SessionManager,
]
