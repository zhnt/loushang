"""Route a project-scoped intent through the bound lifecycle."""

from __future__ import annotations

from loushang.harness.package_product.execution.runtime import (
    PackageProductRuntimeBindingV1,
)
from loushang.harness.resources.packages.product_contract import (
    PackageProductEntrypoint,
    PackageProductLifecycleAction,
    PackageProductLifecycleIntentV1,
    PackageProductLifecycleOutcomeV1,
)
from loushang.harness.sdk_surface import _restore_module_identities


def route_project_package(
    runtime: PackageProductRuntimeBindingV1,
    *,
    operation_id: str,
    action: PackageProductLifecycleAction,
    source: str,
    entrypoint: PackageProductEntrypoint,
) -> PackageProductLifecycleOutcomeV1:
    return runtime.lifecycle.route(
        PackageProductLifecycleIntentV1(
            operation_id=operation_id, action=action, source=source, scope="project"
        ),
        entrypoint=entrypoint,
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._plugin_bootstrap"
)
