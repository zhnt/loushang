"""Explicit Windows Worker management and offline recovery."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.coding.package.product_runtime import (
    _FRESH_BOOTSTRAP,
)
from loushang.harness.cli.worker_candidate import (
    NativeWorkerCandidateCommandError,
    NativeWorkerCandidateOperator,
    bind_coding_windows_candidate_actions,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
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
        product_bootstrap=_FRESH_BOOTSTRAP,
        actions=_ACTIONS,
        platform_unavailable="windows_worker_candidate_platform_closed",
        product_unavailable="Windows Worker candidate Product is unavailable",
    )


_ACTIONS = bind_coding_windows_candidate_actions(_CANDIDATE_OPERATOR)
_execute = _ACTIONS.execute


if __name__ == "__main__":
    raise SystemExit(main())
