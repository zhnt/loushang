"""Coding Product package policies, records and operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from loushang.coding.session.manager import SessionManager
    from loushang.harness.package_product._coding_legacy_snapshot_member import (
        CodingPackagePreBCutover,
    )
    from loushang.harness.package_product._coding_package_layout import (
        CodingPluginLifecycleStateLayout,
    )
    from loushang.harness.package_product._plugin_bootstrap import FreshProductBootstrap

    from .product_worker_session_composition import (
        CodingProductWorkerOrdinarySessionBinding,
        OrdinaryWorkerSessionPreparation,
    )


def _read_installed_bootstrap() -> FreshProductBootstrap[
    CodingPluginLifecycleStateLayout, CodingPackagePreBCutover, SessionManager,
]:
    from .product_runtime import _FRESH_BOOTSTRAP

    return _FRESH_BOOTSTRAP


def load_ordinary_worker_preparation() -> OrdinaryWorkerSessionPreparation[CodingProductWorkerOrdinarySessionBinding]:
    from .product_worker_session_composition import _ORDINARY_WORKER

    return _ORDINARY_WORKER
