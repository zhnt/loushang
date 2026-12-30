"""Exact plugin types and inputs handed to a prepared Session."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Generic, Protocol, TypeVar

from loushang.harness.package_product._application_runtime import (
    ProductWorkspaceWitness,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PackageProductSelectedPluginManifestV1,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductPluginDesiredSelectionV1,
    PackageProductRuntimeBindingV1,
)
from loushang.harness.resource_catalog.bootstrap_projection import (
    _InstalledResourceCompilation,
)
from loushang.harness.resources.packages.roots import SelectedPluginPackageInput
from loushang.harness.session._startup.roots import _PreparedStartupPlugin
from loushang.harness.session.bootstrap_utils import _WorkspaceToolBase
from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
    _PublishedCapabilityComposition,
)

if TYPE_CHECKING:
    from loushang.harness.capabilities.component_host import CapabilityComponentHost
    from loushang.harness.session._product_composition.plan_seed import (
        ProductPluginPlanSeed,
    )
    from loushang.harness.session.agent_product import WorkerSymbolQueryToolExecution
    from loushang.harness.session.capability_composition_inputs import (
        SessionCapabilityCompositionInputs,
    )
    from loushang.harness.session.product_composition_assembly import (
        ProductWorkspaceBaseSession,
        _PreparedSessionInputs,
        _WorkerOrdinarySessionBindingMethods,
    )


class _DirectSessionBasePreparation(_PreparedStartupPlugin, Protocol):
    def selected_package_inputs(self) -> tuple[SelectedPluginPackageInput, ...]: ...


class SessionCompositionExtension(Protocol):
    """Extend the prepared Product inputs inside startup custody."""

    def __call__(
        self, inputs: SessionCapabilityCompositionInputs, /
    ) -> tuple[SessionCapabilityCompositionInputs, CapabilityComponentHost]: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class PreparedSessionPluginTypes:
    capability: type[_PublishedCapabilityComposition]
    legacy_base: type[object]
    legacy_session: type[object]
    product_base: type[ProductWorkspaceBaseSession[Any]]
    workspace_witness: type[ProductWorkspaceWitness]


class _CatalogDataCompilation(_InstalledResourceCompilation, Protocol):
    @property
    def selected_manifests(self) -> tuple[PackageProductSelectedPluginManifestV1, ...]: ...


class _CatalogSeedSource(_DirectSessionBasePreparation, _WorkspaceToolBase, Protocol):
    @property
    def plan_seed(self) -> ProductPluginPlanSeed: ...

    def resource_plan_seed(self) -> ProductPluginPlanSeed | None: ...


_CatalogSeedSourceT = TypeVar("_CatalogSeedSourceT", bound=_CatalogSeedSource)


_CatalogDataT = TypeVar("_CatalogDataT", bound=_CatalogDataCompilation)
_LegacyBaseAssemblyT = TypeVar("_LegacyBaseAssemblyT", bound="_PreparedSessionInputs")
_ProductBaseAssemblyT = TypeVar(
    "_ProductBaseAssemblyT", bound="ProductWorkspaceBaseSession[Any]",
)
_CatalogWorkerT = TypeVar("_CatalogWorkerT", bound="_WorkerOrdinarySessionBindingMethods")
_CatalogWorkerToolT = TypeVar("_CatalogWorkerToolT", bound="WorkerSymbolQueryToolExecution")


_CatalogPluginCapabilityT = TypeVar("_CatalogPluginCapabilityT")


@dataclass(frozen=True, slots=True, kw_only=True)
class CatalogPreparedSessionPlugins(
    Generic[
        _CatalogSeedSourceT, _CatalogPluginCapabilityT, _LegacyBaseAssemblyT,
        _ProductBaseAssemblyT, _CatalogWorkerT, _CatalogWorkerToolT, _CatalogDataT,
    ],
):
    """Plugin ownership and Package evidence from one Catalog handoff."""

    extend_inputs: SessionCompositionExtension | None = None
    admission_pending: bool = False
    primary: _CatalogSeedSourceT | None = None
    capabilities: _CatalogPluginCapabilityT | None = None
    legacy: _LegacyBaseAssemblyT | None = None
    base: _ProductBaseAssemblyT | None = None
    worker: _CatalogWorkerT | None = None
    worker_tool: _CatalogWorkerToolT | None = None
    external: _CatalogDataT | None = None
    runtime: PackageProductRuntimeBindingV1 | None = None
    selected_capabilities: tuple[PackageProductSelectedPluginManifestV1, ...] = ()
    desired: tuple[PackageProductPluginDesiredSelectionV1, ...] = ()
    workspace_witness: ProductWorkspaceWitness | None = field(default=None, repr=False)
    clock: Callable[[], int] | None = field(default=None, repr=False)
