"""Prepare the selected Coding plugin owners over the existing Session custody."""

from __future__ import annotations

from loushang.coding.composition.base_plugin import CodingBasePluginAssemblyError
from loushang.coding.composition.capability_plugins import (
    _MANAGED_CAPABILITY_COMPILER,
    create_coding_capability_plugin_composition_request,
)
from loushang.coding.resources.runtime import CodingPackageMaterializer
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    bind_coding_managed_plugin_startup,
)

prepare_managed_plugins = bind_coding_managed_plugin_startup(
    read_materializer_type=lambda: CodingPackageMaterializer,
    primary_error=CodingBasePluginAssemblyError,
    compile_capability=lambda request, **inputs: _MANAGED_CAPABILITY_COMPILER(request, **inputs),
    make_deferred_request=create_coding_capability_plugin_composition_request,
)
