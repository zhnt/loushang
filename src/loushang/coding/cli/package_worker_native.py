"""Explicit Linux operator actions for Worker candidates and native release."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.coding.package.product_runtime import _FRESH_BOOTSTRAP
from loushang.coding.package.product_worker_session_composition import (
    query_coding_product_worker,
)
from loushang.harness.cli.worker_candidate import (
    NativeWorkerCandidateCommandError,
    NativeWorkerCandidateOperator,
    bind_coding_posix_candidate_actions,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
)


class CodingWorkerNativeCandidateCommandError(NativeWorkerCandidateCommandError):
    """A classified operator refusal for this native Product route."""


_CANDIDATE_OPERATOR = NativeWorkerCandidateOperator(
    product_id="coding",
    native_platform="linux-x86_64",
    label="Coding Worker",
    error_type=CodingWorkerNativeCandidateCommandError,
    error_prefix="coding_worker",
    not_directory="Coding workspace is not a directory",
    refused="Coding Worker native command refused",
    failure_code="coding_worker_native_command_unavailable",
    ordinary_session_routing="python_sdk_explicit_linux",
    compact=True,
)


def main(argv: Sequence[str] | None = None) -> int:
    return _CANDIDATE_OPERATOR.run(
        argv,
        program="loushang-worker-native",
        workspace_help="fenced Coding workspace",
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        product_bootstrap=_FRESH_BOOTSTRAP,
        actions=_ACTIONS,
        platform_unavailable="platform_unsupported",
        product_unavailable="Coding Worker native Product owner is unsupported",
    )


_ACTIONS = bind_coding_posix_candidate_actions(_CANDIDATE_OPERATOR, query=query_coding_product_worker)
_execute = _ACTIONS.execute


if __name__ == "__main__":
    raise SystemExit(main())
