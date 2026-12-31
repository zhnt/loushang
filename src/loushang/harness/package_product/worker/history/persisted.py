"""Read and recheck Windows Worker checkpoints under custody."""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import TypeVar, cast

from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.worker.history.access import (
    is_windows_product,
)
from loushang.harness.resources.packages._private_receipts_windows import (
    WindowsPrivateReceiptIO,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_quarantine import (
    windows_listdir_at,
)
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.worker.history._windows_sources import (
    WINDOWS_WORKER_BASE_FILES,
    WINDOWS_WORKER_HISTORY_CHECKPOINT_MAX_BYTES,
    WINDOWS_WORKER_HISTORY_CHECKPOINT_NAME,
    WINDOWS_WORKER_HISTORY_CUTOVER_MAX_BYTES,
    WINDOWS_WORKER_HISTORY_CUTOVER_NAME,
    WINDOWS_WORKER_SEMANTIC_BASE_MAX_BYTES,
    windows_worker_history_names,
)

_PersistedCheckpointT = TypeVar("_PersistedCheckpointT")
_PersistedBasesT = TypeVar("_PersistedBasesT")
_PersistedCutoverT = TypeVar("_PersistedCutoverT")


def read_windows_product_worker_persisted_bases(
    product: WindowsLocalWheelProductSessionOwner,
    root: int,
    *,
    require_cutover: bool,
    product_id: str,
    platform: str,
    io: WindowsPrivateReceiptIO,
    decode_checkpoint: Callable[[bytes], _PersistedCheckpointT],
    make_result: Callable[[_PersistedCheckpointT, tuple[bytes, ...]], _PersistedBasesT],
    cutover_codec: Callable[
        [], Callable[[bytes, _PersistedBasesT], _PersistedCutoverT]
    ],
) -> tuple[_PersistedBasesT, _PersistedCutoverT | None]:
    """Read and recheck fixed persisted history under the caller's GC gate."""

    if (
        not is_windows_product(product, product_id, platform)
        or type(root) is not int
        or root < 0
    ):
        raise ValueError("Windows Worker persisted bases require their Product")
    product.assert_root_gc_authority_current()
    with WindowsPrivateDirectoryAcl() as acl:
        acl.validate(root)
        io._require_simple_attributes(os.fstat(root), directory=True)
        io._require_no_named_directory_streams(root)
        if not os.path.samestat(os.fstat(root), product.state_root.lstat()):
            raise ValueError("Windows Worker persisted root changed")
        names = tuple(windows_listdir_at(root))
        if require_cutover:
            if names.count(WINDOWS_WORKER_HISTORY_CUTOVER_NAME) != 1:
                raise ValueError("Windows Worker cutover marker is absent")
            known_names = tuple(
                name for name in names if name != WINDOWS_WORKER_HISTORY_CUTOVER_NAME
            )
        else:
            known_names = names
        windows_worker_history_names().require_known(known_names)
        if any(name.casefold().endswith(".stage") for name in names):
            raise ValueError("Windows Worker persisted stage remains")
        def read_checkpoint() -> bytes | None:
            return io._read_file(
                root, acl, WINDOWS_WORKER_HISTORY_CHECKPOINT_NAME,
                maximum_bytes=WINDOWS_WORKER_HISTORY_CHECKPOINT_MAX_BYTES,
            )

        def read_cutover() -> bytes | None:
            return io._read_file(
                root, acl, WINDOWS_WORKER_HISTORY_CUTOVER_NAME,
                maximum_bytes=WINDOWS_WORKER_HISTORY_CUTOVER_MAX_BYTES,
            )

        checkpoint_raw = read_checkpoint()
        if checkpoint_raw is None:
            raise ValueError("Windows Worker persisted checkpoint is absent")
        checkpoint = decode_checkpoint(checkpoint_raw)

        def read_bases() -> tuple[bytes | None, ...]:
            return tuple(
                io._read_file(
                    root, acl, name, maximum_bytes=WINDOWS_WORKER_SEMANTIC_BASE_MAX_BYTES
                )
                for _, name in WINDOWS_WORKER_BASE_FILES
            )

        raw_bases = read_bases()
        if any(raw is None for raw in raw_bases):
            raise ValueError("Windows Worker persisted base is absent")
        result = make_result(checkpoint, cast("tuple[bytes, ...]", raw_bases))
        cutover = None
        cutover_raw = None
        if require_cutover:
            decode_cutover = cutover_codec()

            cutover_raw = read_cutover()
            if cutover_raw is None:
                raise ValueError("Windows Worker cutover marker is absent")
            cutover = decode_cutover(cutover_raw, result)
        if (
            read_checkpoint() != checkpoint_raw
            or read_bases() != raw_bases
            or (require_cutover and read_cutover() != cutover_raw)
            or tuple(windows_listdir_at(root)) != names
            or not os.path.samestat(os.fstat(root), product.state_root.lstat())
        ):
            raise ValueError("Windows Worker persisted bases changed")
        acl.validate(root)
        io._require_simple_attributes(os.fstat(root), directory=True)
        io._require_no_named_directory_streams(root)
    product.assert_root_gc_authority_current()
    return result, cutover


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._worker_windows_attempt"
)
