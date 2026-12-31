"""Capture and verify the exact Windows attempt stage."""

from __future__ import annotations

import os
import stat
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from hashlib import sha256
from typing import Protocol, TypeVar, cast

from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_quarantine import (
    open_windows_directory,
    open_windows_regular_file_at,
    windows_listdir_at,
    windows_stat_at,
)
from loushang.harness.resources.plugins.locators import canonical_plugin_relative_path
from loushang.harness.sdk_surface import _restore_module_identities
from loushang.harness.worker.contracts import (
    WorkerRuntimeBindingV1,
)
from loushang.harness.worker.history._windows_launch_intent_base import (
    WindowsLaunchIntentMethods,
)
from loushang.harness.worker.history._windows_stage_review_wire import (
    _WindowsPartialStageReviewMethods,
    _WindowsReservedStageReviewMethods,
)
from loushang.harness.worker.payload._windows_stage_io import (
    WINDOWS_PAYLOAD_MARKER,
    WINDOWS_PAYLOAD_MARKER_MAX_BYTES,
    WINDOWS_PAYLOAD_STAGE_PREFIX,
    FileIdentity,
    LaunchIntent,
    WindowsStageInspection,
    marker_bytes,
    require_payload_root,
    require_payload_streams,
)
from loushang.harness.worker.payload._windows_stage_io import identity as _file_identity
from loushang.harness.worker.payload._windows_stage_retirement import close_opened
from loushang.harness.worker.product_activation import ProductWorkerActivationReceiptV1


@dataclass(frozen=True, slots=True)
class CapturedWindowsWorkerStage:
    entrypoint: str
    stage_identity: FileIdentity
    directory_identities: tuple[tuple[str, FileIdentity], ...]
    marker_identity: FileIdentity
    executable_identity: FileIdentity
    executable_digest: str


def captured_stage_review_fields(stage: CapturedWindowsWorkerStage) -> dict[str, object]:
    return {
        "stage_identity": stage.stage_identity,
        "directory_identities": stage.directory_identities,
        "marker_identity": stage.marker_identity,
        "executable_identity": stage.executable_identity,
        "executable_digest": stage.executable_digest,
    }


class _StageCaptureIntent(LaunchIntent, Protocol):
    @property
    def stage_identity(self) -> tuple[int, int]: ...


StageReviewT = TypeVar("StageReviewT")
_PartialReviewT = TypeVar("_PartialReviewT", bound=_WindowsPartialStageReviewMethods)
_ReservedReviewT = TypeVar("_ReservedReviewT", bound=_WindowsReservedStageReviewMethods)


def verify_windows_product_worker_live_stage(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    receipt: ProductWorkerActivationReceiptV1,
    payload_lease: _StageCaptureIntent,
    runtime: WorkerRuntimeBindingV1,
    entrypoint: str,
    initial: bool,
    error_type: type[RuntimeError],
    error_prefix: str,
) -> None:
    """Verify a live stage under the original Product root and ACL custody."""

    require_root = partial(
        require_payload_root, error_type=error_type, error_prefix=error_prefix
    )
    require_streams = partial(
        require_payload_streams, error_type=error_type, error_prefix=error_prefix
    )
    stage_name = WINDOWS_PAYLOAD_STAGE_PREFIX + payload_lease.attempt_id
    with WindowsPrivateDirectoryAcl() as acl:
        with product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            acl.validate(root)
            require_root(product.state_root, root)
            stage = open_windows_directory(
                stage_name, dir_fd=root, share_delete=False, read_control=True
            )
            try:
                if initial:
                    acl.validate(stage)
                require_streams(stage, directory=True)
                if (
                    os.fstat(stage).st_dev,
                    os.fstat(stage).st_ino,
                ) != payload_lease.stage_identity or not os.path.samestat(
                    windows_stat_at(root, stage_name), os.fstat(stage)
                ):
                    raise error_type(error_prefix + "_stage_changed")
                top_name = entrypoint.split("/", 1)[0]
                if set(windows_listdir_at(stage)) != {WINDOWS_PAYLOAD_MARKER, top_name}:
                    raise error_type(error_prefix + "_stage_changed")
                parts = entrypoint.split("/")
                current = stage
                children: list[int] = []
                try:
                    for index, name in enumerate(parts[:-1]):
                        child = open_windows_directory(
                            name,
                            dir_fd=current,
                            share_delete=False,
                            read_control=True,
                        )
                        children.append(child)
                        if initial:
                            acl.validate(child)
                        require_streams(child, directory=True)
                        if set(windows_listdir_at(child)) != {parts[index + 1]}:
                            raise error_type(error_prefix + "_stage_changed")
                        current = child
                    executable = open_windows_regular_file_at(
                        current,
                        parts[-1],
                        create_new=False,
                        write=False,
                        read_control=True,
                    )
                    try:
                        if initial:
                            acl.validate(executable)
                        require_streams(executable, directory=False)
                        if os.fstat(executable).st_size != runtime.executable_size:
                            raise error_type(error_prefix + "_stage_changed")
                    finally:
                        os.close(executable)
                finally:
                    for child in reversed(children):
                        os.close(child)
                marker = open_windows_regular_file_at(
                    stage, WINDOWS_PAYLOAD_MARKER, create_new=False, write=False, read_control=True
                )
                try:
                    if initial:
                        acl.validate(marker)
                    require_streams(marker, directory=False)
                    expected = marker_bytes(
                        attempt_id=payload_lease.attempt_id,
                        entrypoint=entrypoint,
                        owner_id=payload_lease.owner_id,
                        payload_digest=payload_lease.payload_digest,
                        payload_size=runtime.executable_size,
                        receipt_fingerprint=receipt.fingerprint,
                        stage_identity=payload_lease.stage_identity,
                    )
                    if os.read(marker, len(expected) + 1) != expected:
                        raise error_type(error_prefix + "_marker_changed")
                finally:
                    os.close(marker)
                require_root(product.state_root, root)
            finally:
                os.close(stage)


def _open_windows_worker_stage(
    product: WindowsLocalWheelProductSessionOwner,
    root: int,
    stage_name: str,
    inspection: WindowsStageInspection,
    acl: WindowsPrivateDirectoryAcl,
    *,
    error_type: type[Exception],
    error_prefix: str,
) -> int:
    """Verify the pinned Product root before opening the stage without write access."""
    inspection.require_direct(root, acl, directory=True)
    if not os.path.samestat(os.fstat(root), product.state_root.lstat()):
        raise error_type(f"{error_prefix}_root_changed")
    return open_windows_directory(
        stage_name, dir_fd=root, share_delete=False, read_control=True
    )


def capture_windows_product_worker_stage(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    attempt_id: str,
    expected_stage: tuple[int, int],
    intent: _StageCaptureIntent,
    inspect: Callable[[], WindowsStageInspection],
) -> CapturedWindowsWorkerStage:
    """Capture the live tree against the exact Product launch-intent type."""
    inspection = inspect()
    if type(intent) is not inspection.intent_type:
        raise inspection.error_type(inspection.error_prefix + "_intent_invalid")
    return _capture_windows_product_worker_stage(
        product,
        attempt_id=attempt_id,
        expected_stage=expected_stage,
        intent=intent,
        inspection=inspection,
        max_payload_bytes=inspection.max_payload_bytes,
        error_type=inspection.error_type,
        error_prefix=inspection.error_prefix,
        result_factory=lambda captured: captured,
    )


def _capture_windows_product_worker_stage(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    attempt_id: str,
    expected_stage: tuple[int, int],
    intent: _StageCaptureIntent,
    inspection: WindowsStageInspection,
    max_payload_bytes: int,
    error_type: type[Exception],
    error_prefix: str,
    result_factory: Callable[[CapturedWindowsWorkerStage], StageReviewT],
) -> StageReviewT:
    """Construct the caller's pure result before the original root scopes exit."""
    stage_name = WINDOWS_PAYLOAD_STAGE_PREFIX + attempt_id
    with WindowsPrivateDirectoryAcl() as acl:
        with product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            stage = _open_windows_worker_stage(
                product, root, stage_name, inspection, acl,
                error_type=error_type, error_prefix=error_prefix,
            )
            try:
                stage_identity = inspection.require_direct(stage, acl, directory=True)
                if (
                    stage_identity[:2] != expected_stage
                    or stage_identity[:2] != intent.stage_identity
                    or _file_identity(windows_stat_at(root, stage_name))
                    != stage_identity
                ):
                    raise error_type(f"{error_prefix}_stage_changed")
                raw_marker, marker_identity = inspection.read_checked_file(
                    stage,
                    WINDOWS_PAYLOAD_MARKER,
                    acl,
                    maximum_bytes=WINDOWS_PAYLOAD_MARKER_MAX_BYTES,
                )
                entrypoint, marker_payload_size = inspection.verify_marker(
                    raw_marker, intent=intent, stage_identity=expected_stage
                )
                parts = entrypoint.split("/")
                if set(windows_listdir_at(stage)) != {WINDOWS_PAYLOAD_MARKER, parts[0]}:
                    raise error_type(f"{error_prefix}_tree_changed")
                current = stage
                children: list[int] = []
                directory_identities: list[tuple[str, FileIdentity]] = []
                try:
                    for index, name in enumerate(parts[:-1]):
                        child = open_windows_directory(
                            name,
                            dir_fd=current,
                            share_delete=False,
                            read_control=True,
                        )
                        children.append(child)
                        identity = inspection.require_direct(child, acl, directory=True)
                        if _file_identity(
                            windows_stat_at(current, name)
                        ) != identity or set(windows_listdir_at(child)) != {
                            parts[index + 1]
                        }:
                            raise error_type(f"{error_prefix}_tree_changed")
                        directory_identities.append(
                            ("/".join(parts[: index + 1]), identity)
                        )
                        current = child
                    executable, executable_identity = inspection.read_checked_file(
                        current,
                        parts[-1],
                        acl,
                        maximum_bytes=max_payload_bytes,
                    )
                    executable_digest = sha256(executable).hexdigest()
                    if (
                        executable_digest != intent.payload_digest
                        or len(executable) != marker_payload_size
                    ):
                        raise error_type(f"{error_prefix}_payload_changed")
                finally:
                    for child in reversed(children):
                        os.close(child)
                if (
                    _file_identity(os.fstat(stage)) != stage_identity
                    or _file_identity(windows_stat_at(root, stage_name))
                    != stage_identity
                    or set(windows_listdir_at(stage)) != {WINDOWS_PAYLOAD_MARKER, parts[0]}
                ):
                    raise error_type(f"{error_prefix}_stage_changed")
                return result_factory(
                    CapturedWindowsWorkerStage(
                        entrypoint=entrypoint,
                        stage_identity=stage_identity,
                        directory_identities=tuple(directory_identities),
                        marker_identity=marker_identity,
                        executable_identity=executable_identity,
                        executable_digest=executable_digest,
                    )
                )
            finally:
                os.close(stage)


def capture_windows_product_worker_partial_stage(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    attempt_id: str,
    expected_stage: tuple[int, int] | None,
    lease_owner_revision: int,
    record_type: type[_PartialReviewT],
    inspect: Callable[[], WindowsStageInspection],
    error_prefix: str,
) -> _PartialReviewT:
    """Capture a marker-absent stage without granting deletion authority."""
    inspection = inspect()
    max_payload_bytes = record_type._payload_maximum()
    max_depth = record_type._depth_maximum()
    error_type = record_type._record_error
    stage_name = WINDOWS_PAYLOAD_STAGE_PREFIX + attempt_id
    with WindowsPrivateDirectoryAcl() as acl:
        with product.epoch_runtime.borrow_product_state_root_descriptor() as root:
            stage = _open_windows_worker_stage(
                product, root, stage_name, inspection, acl,
                error_type=error_type, error_prefix=error_prefix,
            )
            try:
                stage_identity = inspection.require_direct(stage, acl, directory=True)
                if (
                    expected_stage is None
                    or stage_identity[:2] != expected_stage
                    or _file_identity(windows_stat_at(root, stage_name))
                    != stage_identity
                ):
                    raise error_type(f"{error_prefix}_changed")
                directories: list[tuple[str, FileIdentity]] = []
                opened: list[int] = []
                observed: list[tuple[int, FileIdentity, tuple[str, ...]]] = []
                entrypoint = None
                executable_identity = None
                executable_digest = None
                current = stage
                names_before = tuple(windows_listdir_at(stage))
                try:
                    for depth in range(max_depth + 1):
                        names = tuple(windows_listdir_at(current))
                        if len(names) > 1 or any(
                        name.casefold() == WINDOWS_PAYLOAD_MARKER for name in names
                        ):
                            raise error_type(f"{error_prefix}_shape_invalid")
                        if not names:
                            break
                        name = names[0]
                        prefix = directories[-1][0] if directories else ""
                        path = f"{prefix}/{name}" if prefix else name
                        try:
                            canonical = canonical_plugin_relative_path(path)
                        except ValueError as exc:
                            raise error_type(f"{error_prefix}_shape_invalid") from exc
                        if canonical.as_posix() != path:
                            raise error_type(f"{error_prefix}_shape_invalid")
                        metadata = windows_stat_at(current, name)
                        if stat.S_ISDIR(metadata.st_mode):
                            if depth == max_depth:
                                raise error_type(f"{error_prefix}_depth_exceeded")
                            child = open_windows_directory(
                                name,
                                dir_fd=current,
                                share_delete=False,
                                read_control=True,
                            )
                            opened.append(child)
                            identity = inspection.require_direct(
                                child, acl, directory=True
                            )
                            if (
                                _file_identity(windows_stat_at(current, name))
                                != identity
                            ):
                                raise error_type(f"{error_prefix}_changed")
                            directories.append((path, identity))
                            observed.append(
                                (child, identity, tuple(windows_listdir_at(child)))
                            )
                            current = child
                        elif stat.S_ISREG(metadata.st_mode):
                            raw, identity = inspection.read_checked_file(
                                current, name, acl, maximum_bytes=max_payload_bytes
                            )
                            entrypoint = path
                            executable_identity = identity
                            executable_digest = sha256(raw).hexdigest()
                            break
                        else:
                            raise error_type(f"{error_prefix}_shape_invalid")
                    if any(
                        inspection.require_direct(descriptor, acl, directory=True)
                        != identity
                        or tuple(windows_listdir_at(descriptor)) != names
                        for descriptor, identity, names in observed
                    ) or (
                        _file_identity(os.fstat(stage)) != stage_identity
                        or _file_identity(windows_stat_at(root, stage_name))
                        != stage_identity
                        or tuple(windows_listdir_at(stage)) != names_before
                    ):
                        raise error_type(f"{error_prefix}_changed")
                    return cast(Callable[..., _PartialReviewT], record_type)(
                        attempt_id=attempt_id,
                        lease_owner_revision=lease_owner_revision,
                        stage_identity=stage_identity,
                        directory_identities=tuple(directories),
                        entrypoint=entrypoint,
                        executable_identity=executable_identity,
                        executable_digest=executable_digest,
                    )
                finally:
                    close_opened(opened)
            finally:
                os.close(stage)


def capture_windows_product_worker_reserved_stage(
    product: WindowsLocalWheelProductSessionOwner,
    *,
    intent: WindowsLaunchIntentMethods,
    native_revision: int | None,
    lease_owner_revision: int,
    record_type: type[_ReservedReviewT],
    inspection: Callable[[], WindowsStageInspection],
    error_prefix: str,
) -> _ReservedReviewT:
    """Capture the exact stage whose native reservation had no launch effect."""
    if native_revision not in (1, 2):
        raise record_type._record_error(error_prefix + "_history_unverified")
    build = cast(Callable[..., _ReservedReviewT], record_type)
    return _capture_windows_product_worker_stage(
        product,
        attempt_id=intent.attempt_id,
        expected_stage=intent.stage_identity,
        intent=intent,
        inspection=inspection(),
        max_payload_bytes=record_type._payload_maximum(),
        error_type=record_type._record_error,
        error_prefix=error_prefix,
        result_factory=lambda stage: build(
            attempt_id=intent.attempt_id,
            intent_fingerprint=intent.fingerprint,
            lease_owner_revision=lease_owner_revision,
            native_revision=native_revision,
            **captured_stage_review_fields(stage),
            entrypoint=stage.entrypoint,
        ),
    )


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product._worker_windows_attempt"
)
