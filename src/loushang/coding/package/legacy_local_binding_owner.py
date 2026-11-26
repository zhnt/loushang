"""Product-only Source binding for one accepted old local Installation."""

from __future__ import annotations

from functools import partial

from loushang.coding.plugin_manager.lifecycle import CodingPluginLifecycleStateLayout
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)

from .epoch_layout import (
    resolve_coding_package_epoch_layout as resolve_coding_package_epoch_layout,
)
from .legacy_binding_catalog import (
    CodingLegacyLocalBindingCatalog as CodingLegacyLocalBindingCatalog,
)
from .legacy_binding_catalog import (
    CodingLegacyLocalBindingV1,
)
from .legacy_local_acceptance import (
    reopen_coding_legacy_installed_local_acceptance as reopen_coding_legacy_installed_local_acceptance,
)
from .legacy_reacquisition import _reacquire_source


def bind_coding_accepted_legacy_local_source(
    lifecycle: CodingPluginLifecycleStateLayout,
    epoch_runtime: PackageProductPosixFencedRuntimeOwner,
    *,
    plugin_id: str,
    policy_revision: str,
) -> CodingLegacyLocalBindingV1:
    """Bind only exact accepted bytes; do not install or enable the Plugin."""

    return CodingLegacyLocalBindingCatalog.publish_reviewed_source(
        plugin_id=plugin_id,
        acceptance_reader=lambda selected: (
            reopen_coding_legacy_installed_local_acceptance(
                lifecycle, epoch_runtime, plugin_id=selected, policy_revision=policy_revision
            )
        ),
        reacquire=partial(_reacquire_source, lifecycle, epoch_runtime, plugin_id=plugin_id),
        epoch_runtime=epoch_runtime,
        resolve_epoch=partial(resolve_coding_package_epoch_layout, lifecycle),
        read_scope_id=lambda: lifecycle.scope_id,
        policy_revision=policy_revision,
    )


__all__ = ["bind_coding_accepted_legacy_local_source"]
