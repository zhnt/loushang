"""Check synchronous admission and scope the fenced source catalog."""

from __future__ import annotations

import inspect
import os
import stat
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import (
    NamedTuple,
    TypedDict,
    TypeVar,
    cast,
)

from loushang.harness.package_product.migration.layout import (
    LegacyPluginLifecycleLayout,
)
from loushang.harness.package_product.migration.runtime import (
    _FencedRuntime,
)
from loushang.harness.resources.packages.product_epoch_guard import (
    PackageProductPosixFencedRuntimeOwner,
)
from loushang.harness.resources.packages.product_windows_epoch_guard import (
    PackageProductWindowsFencedRuntimeOwner,
    inspect_windows_product_private_directory_identity,
)
from loushang.harness.sdk_surface import _restore_module_identities


def require_synchronous_admission(
    check: Callable[[], None], *, invalid_check: str, invalid_return: str
) -> None:
    if not callable(check) or inspect.iscoroutinefunction(check):
        raise TypeError(invalid_check)
    invoke_current_admission(check, invalid_return=invalid_return)


def invoke_current_admission(
    check: Callable[[], None], *, invalid_return: str
) -> None:
    """Invoke an already admitted synchronous check and reject returned values."""
    result = cast(Callable[[], object], check)()
    if result is not None:
        if inspect.iscoroutine(result):
            result.close()
        raise TypeError(invalid_return)


def require_current_product_admission(
    check: Callable[[], None] | None, *, label: str
) -> None:
    if check is not None:
        require_synchronous_admission(
            check,
            invalid_check=f"{label} requires a synchronous current admission check",
            invalid_return=f"{label} admission check must return None",
        )


def is_explicit_worker_plugin_id(plugin_id: object) -> bool:
    return not (
        not isinstance(plugin_id, str)
        or not plugin_id
        or plugin_id != plugin_id.strip()
    )


class SourceCatalogIdentity(TypedDict):
    source_root: Path
    store_id: str
    namespace_id: str
    scope_id: str


class FencedSourceCatalogRoots(NamedTuple):
    state_root: Path
    identity: SourceCatalogIdentity


def fenced_source_catalog_roots(
    runtime: _FencedRuntime,
    *,
    scope_id: str,
    no_namespace: str,
    state_root: Path | None = None,
    read_only: bool = False,
    require_existing_source: bool = False,
) -> FencedSourceCatalogRoots:
    """Bind one native fence to its Catalog and controlled Source roots."""
    switch = runtime.cutover_result.switch_receipt
    if switch is None:
        raise ValueError(no_namespace)
    if require_existing_source:
        # Management ports observe a previously established Source authority.
        # A write port may prepare it only after that observation succeeds.
        if not isinstance(runtime, PackageProductPosixFencedRuntimeOwner):
            raise TypeError("Existing Product Source catalog requires a POSIX epoch")
        source_root = runtime.control_root / "product-sources"
        try:
            private_product_state_identity(
                source_root, unsafe_message="Fenced Product Source root is unsafe"
            )
        except FileNotFoundError as exc:
            raise ValueError("Fenced Product Source root is absent") from exc
        if not read_only:
            runtime.prepare_product_source_root()
        state_root = runtime.control_root / "product-state"
    elif read_only:
        state_root = runtime.control_root / "product-state"
        source_root = runtime.control_root / "product-sources"
        if isinstance(runtime, PackageProductWindowsFencedRuntimeOwner):
            runtime.observe_current_epoch_fence()
            inspect_windows_product_private_directory_identity(state_root)
            inspect_windows_product_private_directory_identity(source_root)
        elif isinstance(runtime, PackageProductPosixFencedRuntimeOwner):
            runtime.require_existing_product_state_root()
        else:
            raise TypeError("Read-only Product Source catalog requires a native epoch")
    else:
        if state_root is None:
            state_root = runtime.prepare_product_state_root()
        source_root = runtime.prepare_product_source_root()
    return FencedSourceCatalogRoots(
        state_root,
        SourceCatalogIdentity(
            source_root=source_root,
            store_id=runtime.registry.store_id,
            namespace_id=switch.namespace_id,
            scope_id=scope_id,
        ),
    )


@contextmanager
def fenced_source_catalog_scope(
    runtime: _FencedRuntime, *, scope_id: str, no_namespace: str
) -> Iterator[FencedSourceCatalogRoots]:
    """Hold the opened epoch while a controlled Source is pinned."""
    with closing(runtime):
        yield fenced_source_catalog_roots(
            runtime, scope_id=scope_id, no_namespace=no_namespace
        )


_SourceRecordT_co = TypeVar("_SourceRecordT_co", covariant=True)
_SourceRecordT = TypeVar("_SourceRecordT")
_SourceLayoutT = TypeVar("_SourceLayoutT", bound=LegacyPluginLifecycleLayout)


def private_product_state_identity(
    state_root: Path, *, unsafe_message: str
) -> tuple[int, int]:
    metadata = state_root.lstat()
    if (
        not stat.S_ISDIR(metadata.st_mode)
        or stat.S_IMODE(metadata.st_mode) & 0o077
        or metadata.st_uid != os.geteuid()
    ):
        raise ValueError(unsafe_message)
    return metadata.st_dev, metadata.st_ino


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._application_runtime"
)
