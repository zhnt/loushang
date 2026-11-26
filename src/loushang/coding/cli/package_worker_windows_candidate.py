"""Explicit Windows Worker management and offline recovery."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from functools import partial
from pathlib import Path

from loushang.coding.package.product_runtime import (
    _open_installed_product,
    admit_coding_external_worker_wheel,
)
from loushang.coding.package.product_worker_windows_backend_release import (
    review_coding_windows_worker_backend_release,
)
from loushang.coding.package.product_worker_windows_crash_recovery import (
    recover_coding_windows_product_worker_crash_attempt,
)
from loushang.coding.package.product_worker_windows_installed_backend import (
    install_coding_windows_worker_backend_release,
)
from loushang.coding.package.product_worker_windows_native_approval_owner import (
    CodingWindowsWorkerNativeApprovalOwner,
)
from loushang.coding.package.product_worker_windows_opt_in_owner import (
    CodingWindowsWorkerProductOptInOwner,
)
from loushang.coding.package.product_worker_windows_orphan_review import (
    review_coding_windows_product_worker_orphan_runtime,
)
from loushang.coding.package.product_worker_windows_recovery_inventory import (
    _HISTORY_INVENTORY,
)
from loushang.coding.package.product_worker_windows_stage_retirement import (
    _operations as _NORMAL_STAGE_RETIREMENT,
)
from loushang.coding.package.product_worker_windows_stage_review import (
    CodingWindowsWorkerStageReviewError,
    review_coding_windows_product_worker_complete_stage,
)
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.cli.worker_candidate import (
    NativeWorkerCandidateOperator,
    execute_windows_worker_release_action,
)
from loushang.harness.cli.worker_recovery import (
    execute_windows_worker_recovery_action,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    WindowsLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_worker_candidate import (
    NativeWorkerReleaseInput,
)

_RELEASE_INPUT = NativeWorkerReleaseInput(
    "Windows Worker backend Wheel", 64 * 1024 * 1024, "windows-amd64"
)


class WindowsWorkerCandidateCommandError(ValueError):
    """A classified operator refusal; no state transition is implied."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


_CANDIDATE_OPERATOR = NativeWorkerCandidateOperator(
    product_id="coding",
    native_platform="windows-amd64",
    label="Windows Worker",
    error_type=WindowsWorkerCandidateCommandError,
    error_prefix="windows_worker",
    not_directory="Coding workspace must be a directory",
    refused="Windows Worker candidate refused",
    failure_code="windows_worker_candidate_recovery_unavailable",
)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _CANDIDATE_OPERATOR.operator_parser(
        program="loushang-worker-windows-candidate", workspace_help="fenced Coding workspace"
    )
    return _CANDIDATE_OPERATOR.run(
        parser.parse_args(argv),
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        admit=lambda layout: partial(admit_coding_external_worker_wheel, layout),
        execute=_run_product_action,
        platform_unavailable="windows_worker_candidate_platform_closed",
    )


def _run_product_action(
    lifecycle: CodingPluginLifecycleStateLayout,
    workspace: Path,
    args: argparse.Namespace,
) -> dict[str, object]:
    return _CANDIDATE_OPERATOR.execute_installed_product(
        _open_installed_product(lifecycle, workspace=workspace, windows_candidate=True, worker_candidates=True),
        WindowsLocalWheelProductSessionOwner, args, _execute,
        unavailable="Windows Worker candidate Product is unavailable",
    )


_RECOVERY_OPERATOR = partial(
    execute_windows_worker_recovery_action,
    histories=_HISTORY_INVENTORY,
    review_orphan=review_coding_windows_product_worker_orphan_runtime,
    recover_crash=recover_coding_windows_product_worker_crash_attempt,
    retirement=_NORMAL_STAGE_RETIREMENT,
    review_normal=review_coding_windows_product_worker_complete_stage,
    retry_error=CodingWindowsWorkerStageReviewError,
    retry_code="coding_worker_stage_review_settlement_unverified",
)


def _execute(
    product: WindowsLocalWheelProductSessionOwner, args: argparse.Namespace
) -> dict[str, object]:
    candidate_result = _CANDIDATE_OPERATOR.execute_candidate_action(
        product,
        args,
        opt_in_owner=lambda: CodingWindowsWorkerProductOptInOwner(product),
    )
    if candidate_result is not None:
        return candidate_result
    recovery_result = _RECOVERY_OPERATOR(product, args)
    if recovery_result is not None:
        return recovery_result
    return execute_windows_worker_release_action(
        args,
        _RELEASE_INPUT,
        approval_owner=lambda: CodingWindowsWorkerNativeApprovalOwner(product),
        inspect_release=lambda body: review_coding_windows_worker_backend_release(
            product, loushang_wheel=body
        ),
        install_release=lambda body, review_id: install_coding_windows_worker_backend_release(
            product, loushang_wheel=body, review_id=review_id
        ),
    )


if __name__ == "__main__":
    raise SystemExit(main())
