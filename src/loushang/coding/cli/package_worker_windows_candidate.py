"""Explicit Windows Worker management and offline recovery."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.coding.package.product_runtime import (
    _open_installed_product,
    admit_coding_external_worker_wheel,
)
from loushang.coding.package.product_worker_windows_crash_recovery import _RECOVER_CRASH
from loushang.harness.cli.worker_candidate import (
    NativeWorkerCandidateCommandError,
    NativeWorkerCandidateOperator,
    bind_windows_candidate_actions,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_windows_worker_retirement import (
    _NORMAL_STAGE_RETIREMENT,
)
from loushang.harness.package_product._worker_product_authority import (
    CodingWindowsWorkerProductOptInOwner,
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


class WindowsWorkerCandidateCommandError(NativeWorkerCandidateCommandError):
    """A classified operator refusal for this native Product route."""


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
    return _CANDIDATE_OPERATOR.run(
        argv,
        program="loushang-worker-windows-candidate",
        workspace_help="fenced Coding workspace",
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        admit=admit_coding_external_worker_wheel,
        open_application=_open_installed_product,
        product_type=WindowsLocalWheelProductSessionOwner,
        execute=_execute,
        platform_unavailable="windows_worker_candidate_platform_closed",
        product_unavailable="Windows Worker candidate Product is unavailable",
    )


_execute = bind_windows_candidate_actions(
    _CANDIDATE_OPERATOR,
    opt_in_owner=lambda product: CodingWindowsWorkerProductOptInOwner(product),
    release_input=_RELEASE_INPUT,
    recover_crash=_RECOVER_CRASH,
    retirement=_NORMAL_STAGE_RETIREMENT,
)


if __name__ == "__main__":
    raise SystemExit(main())
