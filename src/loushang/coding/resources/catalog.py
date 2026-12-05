"""Private source-complete initial Resource Catalog adapter for Coding."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial

from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompilation,
)
from loushang.harness.resource_catalog._loader_inputs import (
    ProductCatalogReceiptBinding,
)
from loushang.harness.resource_catalog._loader_inputs import (
    _CatalogReceiptSource as _ResourceCatalogReceiptSource,
)
from loushang.harness.resource_catalog.bootstrap_projection import (
    ResourceCatalogAdmissionError,
)
from loushang.harness.resource_catalog.product_inputs import (
    InitialResourceCatalogProductAdapter,
)
from loushang.harness.resources._catalog_input_receipt import (
    ResourceCatalogInputReceipt,
)
from loushang.harness.resources.plugins.selection import (
    PluginSelection,
)
from loushang.harness.session.product_composition_assembly import (
    CatalogContributionOwnerPolicy,
    CatalogPackageCompiler,
    ProductCompositionAssemblyRequest,  # noqa: F401 (historical module import)
    ProductPluginPlanSeed,
    ProductPluginSelectionSeed,
    _complete_catalog_plugin_selection_seed,  # noqa: F401 (historical module import)
    _finalize_catalog_plugin_plan_seed,  # noqa: F401 (historical module import)
    _prepare_catalog_plugin_plan_seed,  # noqa: F401 (historical module import)
    assemble_product_composition,  # noqa: F401 (historical module import)
)

_CATALOG_PRODUCT_ID = "coding"
_CATALOG_PRODUCT_LABEL = "Coding"
_CODING_RESOURCE_CATALOG_POLICY_REVISION = "coding-resource-catalog-v3"
_CODING_PACKAGE_TRUST_CLASS = "coding-configured-published"
_CODING_PACKAGE_TRUST_POLICY_REVISION = "coding-resource-package-trust-v1"
_CATALOG_OWNER_POLICY = CatalogContributionOwnerPolicy(
    product_id=_CATALOG_PRODUCT_ID,
    configured_trust_class=_CODING_PACKAGE_TRUST_CLASS,
    policy_revision=lambda owner_id, kind: f"{owner_id}-{kind}-coding-ingress-v1",
)


@dataclass(frozen=True, slots=True)
class CodingResourceCatalogSourcePolicy:
    """Product-authored admission policy for Catalog source classes."""

    policy_id: str
    product_policy_revision: str
    include_native_resources: bool
    include_package_resources: bool
    include_embedded_resources: bool

    def __post_init__(self) -> None:
        if (
            not isinstance(self.policy_id, str)
            or not self.policy_id.strip()
            or not isinstance(self.product_policy_revision, str)
            or not self.product_policy_revision.strip()
        ):
            raise ValueError("Coding Resource Catalog source policy is invalid")
        for value in (
            self.include_native_resources,
            self.include_package_resources,
            self.include_embedded_resources,
        ):
            if not isinstance(value, bool):
                raise TypeError(
                    "Coding Resource Catalog source policy flags must be bools"
                )


CODING_STANDARD_RESOURCE_CATALOG_SOURCE_POLICY = CodingResourceCatalogSourcePolicy(
    policy_id="coding.standard",
    product_policy_revision=_CODING_RESOURCE_CATALOG_POLICY_REVISION,
    include_native_resources=True,
    include_package_resources=True,
    include_embedded_resources=True,
)
CODING_PRODUCT_BASE_DISABLED_RESOURCE_CATALOG_SOURCE_POLICY = (
    CodingResourceCatalogSourcePolicy(
        policy_id="coding.product.base-disabled",
        product_policy_revision=_CODING_RESOURCE_CATALOG_POLICY_REVISION,
        include_native_resources=True,
        include_package_resources=False,
        include_embedded_resources=True,
    )
)
CODING_READ_ONLY_AGENT_RESOURCE_CATALOG_SOURCE_POLICY = (
    CodingResourceCatalogSourcePolicy(
        policy_id="coding.agent.read-only-v1",
        product_policy_revision="coding-resource-catalog-agent-read-only-v1",
        include_native_resources=False,
        include_package_resources=False,
        include_embedded_resources=False,
    )
)
_CODING_RESOURCE_CATALOG_SOURCE_POLICIES = {
    item.policy_id: item
    for item in (
        CODING_STANDARD_RESOURCE_CATALOG_SOURCE_POLICY,
        CODING_PRODUCT_BASE_DISABLED_RESOURCE_CATALOG_SOURCE_POLICY,
        CODING_READ_ONLY_AGENT_RESOURCE_CATALOG_SOURCE_POLICY,
    )
}


def canonical_coding_resource_catalog_source_policy(
    policy: CodingResourceCatalogSourcePolicy,
) -> CodingResourceCatalogSourcePolicy:
    """Reject forged Product policies while retaining immutable shared values."""

    if not isinstance(policy, CodingResourceCatalogSourcePolicy):
        raise TypeError("Coding Resource Catalog source policy is invalid")
    canonical = _CODING_RESOURCE_CATALOG_SOURCE_POLICIES.get(policy.policy_id)
    if canonical is None or policy != canonical:
        raise ValueError("Coding Resource Catalog source policy must be canonical")
    return canonical


class CodingResourceCatalogAdmissionError(ResourceCatalogAdmissionError):
    """Coding cannot faithfully admit an input to its Resource Catalog."""

    code = "coding_resource_catalog_unsupported"
    product_label = _CATALOG_PRODUCT_LABEL


_PACKAGE_COMPILER = CatalogPackageCompiler(
    owners=_CATALOG_OWNER_POLICY,
    product_policy_revision=_CODING_RESOURCE_CATALOG_POLICY_REVISION,
    trust_policy_revision=_CODING_PACKAGE_TRUST_POLICY_REVISION,
    product_label=_CATALOG_PRODUCT_LABEL,
    reject=CodingResourceCatalogAdmissionError,
)


_CATALOG_RECEIPTS = ProductCatalogReceiptBinding(
    product_id=_CATALOG_PRODUCT_ID,
    product_label=_CATALOG_PRODUCT_LABEL,
    canonical_policy=canonical_coding_resource_catalog_source_policy,
    reject=CodingResourceCatalogAdmissionError,
    compile_package=_PACKAGE_COMPILER.compile,
)


def prepare_coding_initial_resource_catalog_adapter(
    resource_loader: _ResourceCatalogReceiptSource,
    *,
    product_scope_id: str | None = None,
    disabled_skills: Sequence[str] = (),
    product_composition: ProductCompositionCompilation | None = None,
    product_selection: PluginSelection | None = None,
    admission_now: int | None = None,
    clock: Callable[[], int] | None = None,
    source_policy: CodingResourceCatalogSourcePolicy = (
        CODING_STANDARD_RESOURCE_CATALOG_SOURCE_POLICY
    ),
) -> InitialResourceCatalogProductAdapter:
    """Consume exactly one owner-issued receipt for a Catalog-owned Session."""

    return _CATALOG_RECEIPTS.take(
        resource_loader, product_scope_id=product_scope_id, disabled_skills=disabled_skills,
        product_composition=product_composition, product_selection=product_selection,
        admission_now=admission_now, clock=clock, source_policy=source_policy,
    )


build_coding_initial_resource_catalog_adapter = partial(
    _CATALOG_RECEIPTS.bind, source_policy=CODING_STANDARD_RESOURCE_CATALOG_SOURCE_POLICY,
)
prepare_coding_catalog_projection = partial(
    _CATALOG_RECEIPTS.project,
    product_id=_CATALOG_PRODUCT_ID, source_policy=CODING_STANDARD_RESOURCE_CATALOG_SOURCE_POLICY,
)


def prepare_coding_package_plugin_plan_seed(
    receipt: ResourceCatalogInputReceipt,
    *,
    product_scope_id: str | None,
    evaluated_at: int,
    product_selection: PluginSelection | None = None,
    plan_seed: ProductPluginPlanSeed | None = None,
    include_configured_resource_plugins: bool = True,
) -> ProductPluginPlanSeed | None:
    """Merge package facts into an inert plan without finalizing selection."""
    return _PACKAGE_COMPILER.prepare(
        receipt, product_scope_id=product_scope_id, evaluated_at=evaluated_at,
        product_selection=product_selection, plan_seed=plan_seed,
        include_configured_resource_plugins=include_configured_resource_plugins,
    )


def finalize_coding_package_plugin_plan_seed(
    seed: ProductPluginPlanSeed,
    *,
    resolve: Callable[[ProductPluginPlanSeed], PluginSelection] | None = None,
) -> ProductPluginSelectionSeed:
    """Finalize a complete package plan exactly once, then bind its owners."""
    return _PACKAGE_COMPILER.finalize(seed, resolve=resolve)


def complete_coding_package_plugin_selection_seed(
    seed: ProductPluginPlanSeed, *, selection: PluginSelection
) -> ProductPluginSelectionSeed:
    """Attach exact contribution owners to one already-finalized selection."""
    return _PACKAGE_COMPILER.complete(seed, selection=selection)


__all__ = [
    "CODING_READ_ONLY_AGENT_RESOURCE_CATALOG_SOURCE_POLICY",
    "CODING_STANDARD_RESOURCE_CATALOG_SOURCE_POLICY",
    "CODING_PRODUCT_BASE_DISABLED_RESOURCE_CATALOG_SOURCE_POLICY",
    "CodingResourceCatalogSourcePolicy",
    "CodingResourceCatalogAdmissionError",
    "InitialResourceCatalogProductAdapter",
    "ResourceCatalogInputReceipt",
    "prepare_coding_initial_resource_catalog_adapter",
]
