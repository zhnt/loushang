"""Coding storage decisions for an already selected Session startup route."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from loushang.harness.approval._plugin_resume_parents import _SessionDirectory
    from loushang.harness.package_product._coding_package_layout import (
        CodingPluginLifecycleStateLayout,
    )
    from loushang.harness.package_product.product_runtime import (
        PackageProductRuntimeBindingV1,
    )
    from loushang.harness.session._startup.inputs import (
        InteractiveAdmission,
        _ManagedStartupSession,
    )


def _plugin_lifecycle_layout(session: _ManagedStartupSession) -> CodingPluginLifecycleStateLayout:
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.session._startup.inputs import (
        resolve_session_plugin_lifecycle_layout,
    )

    return resolve_session_plugin_lifecycle_layout(
        session, resolve=resolve_coding_plugin_lifecycle_state_layout,
    )


def coding_interactive_admission(session: _ManagedStartupSession) -> InteractiveAdmission:
    """Attempt legacy recovery once, before inspecting optional provider eligibility."""
    from loushang.harness.package_product._coding_package_layout import (
        coding_fenced_product_exists,
    )

    from ._coding_admission import coding_admission_pending

    layout = _plugin_lifecycle_layout(session)
    if coding_admission_pending(layout):
        return "pending"
    if layout.instance_runtime.is_file() and not coding_fenced_product_exists(layout):
        return "optional"
    return "normal"


def coding_persistent_capability_root(session: _SessionDirectory, session_id: str) -> Path:
    from loushang.harness.approval._plugin_resume_parents import (
        _coding_capability_plugin_state_root,
    )

    return _coding_capability_plugin_state_root(session, session_id=session_id)


def coding_managed_private_root(
    session: _ManagedStartupSession, product_runtime: PackageProductRuntimeBindingV1, session_id: str,
) -> Path:
    from loushang.harness.package_product._coding_private_installation import (
        prepare_coding_product_arch_private_data_root,
    )

    return prepare_coding_product_arch_private_data_root(
        _plugin_lifecycle_layout(session), product_runtime, session_id=session_id,
    )


def reconcile_coding_startup_compatibility(
    session: _ManagedStartupSession, settings_manager: object, admission_pending: bool,
) -> None:
    from loushang.harness.package_product._coding_plugin_enablement import (
        bind_coding_plugin_enablement_compatibility,
    )

    compatibility = bind_coding_plugin_enablement_compatibility(
        _plugin_lifecycle_layout(session), settings_manager,
    )
    if compatibility is not None and not admission_pending:
        compatibility._reconcile_session()
