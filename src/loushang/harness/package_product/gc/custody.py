"""Offline GC custody under Product quiescence and the original gate."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Protocol

from loushang.harness.plugin_management.package_gc_reservation import (
    PluginPackageGcReservationJournal,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
)
from loushang.harness.sdk_surface import _restore_identity


class _OfflineGcOwner(Protocol):
    @property
    def epoch_runtime(
        self,
    ) -> (
        PackageProductPosixFencedRuntimeOwner | PackageProductWindowsFencedRuntimeOwner
    ): ...

    @property
    def gc_gate(self) -> PluginPackageGcReservationJournal: ...

    def assert_root_gc_authority_current(self) -> None: ...


@contextmanager
def hold_offline_product_gc_guard(
    product: _OfflineGcOwner,
    *,
    active_error: Callable[[], Exception],
    require_write: bool,
) -> Iterator[None]:
    """Hold runtime quiescence and the GC guard in their original lock order."""
    registry = product.epoch_runtime.registry
    with registry.exclusive_runtime_quiescence(
        store_id=registry.store_id
    ) as quiescence:
        if quiescence.active_runtime_lease_ids:
            raise active_error()
        product.assert_root_gc_authority_current()
        with product.gc_gate.guard(require_write=require_write):
            yield
        product.assert_root_gc_authority_current()


_restore_identity(
    hold_offline_product_gc_guard,
    __name__,
    "loushang.harness.package_product.product_local_wheel_runtime",
    set(),
)
