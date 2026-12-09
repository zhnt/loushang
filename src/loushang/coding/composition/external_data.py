"""Product-selected data Resources whose composition does not require coding.base."""

from __future__ import annotations

from functools import partial

from loushang.coding.composition.base_plugin import _BASE_PLUGIN
from loushang.coding.composition.base_product import (
    _EXTERNAL_DATA_RESOURCES,
    CodingBaseProductResourceBody,
    compile_coding_base_product_selection,
    extend_coding_base_product_data_resources,
)
from loushang.coding.composition.base_product import (
    _resource_bodies as _resource_bodies,
)
from loushang.harness.capabilities.consumer_requirements import (
    ProductCompositionCompilation as ProductCompositionCompilation,
)
from loushang.harness.package_product._selected_plugin_revisions import (
    FencedResourceCompilers,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.resource_catalog.product_snapshot_source import (
    SelectedResourceCompilation,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)


@compatibility_record
class CodingExternalDataProductCompilation(SelectedResourceCompilation[CodingBaseProductResourceBody]):
    resource_bodies: tuple[CodingBaseProductResourceBody, ...]

    def assert_current(self, runtime: PackageProductRuntimeBindingV1) -> None:
        super(CodingExternalDataProductCompilation, self).assert_current(runtime)


compile_coding_external_data_product_selection = partial(
    _EXTERNAL_DATA_RESOURCES.compile_standalone,
    base_policy=_BASE_PLUGIN,
    policy_revision_prefix="coding-external-data-v1",
    capture_bodies=_resource_bodies,
    make_result=CodingExternalDataProductCompilation,
)


_FENCED_RESOURCE_COMPILERS = FencedResourceCompilers(
    compile_base=compile_coding_base_product_selection,
    compile_standalone_data=compile_coding_external_data_product_selection,
    extend_base_data=extend_coding_base_product_data_resources,
)


__all__ = [
    "CodingExternalDataProductCompilation",
    "compile_coding_external_data_product_selection",
]
