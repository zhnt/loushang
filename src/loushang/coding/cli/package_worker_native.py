"""Explicit Linux operator actions for Worker candidates and native release."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial

from loushang.coding.package.product_runtime import (
    _SOURCE_CATALOGS,
    _open_installed_product,
    admit_coding_external_worker_wheel,
)
from loushang.coding.package.product_worker_operator_query import (
    query_coding_product_worker,
)
from loushang.coding.package.product_worker_registered_recovery import (
    _REGISTERED_RECOVERY,
)
from loushang.coding.package.product_worker_start_gate_recovery import (
    _GATED_RECOVERY,
)
from loushang.harness.cli.worker_candidate import (
    NativeWorkerCandidateCommandError,
    NativeWorkerCandidateOperator,
    execute_linux_worker_release_action,
)
from loushang.harness.cli.worker_recovery import (
    execute_posix_worker_recovery_action,
)
from loushang.harness.package_product._application_runtime import (
    open_fenced_product_worker_reader,
)
from loushang.harness.package_product._coding_package_layout import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product._coding_worker_installed_native import (
    _PRODUCT_NATIVE_RELEASE,
)
from loushang.harness.package_product._coding_worker_native_approval import (
    CodingWorkerNativeApprovalJournal,
)
from loushang.harness.package_product._worker_product_authority import (
    CodingWorkerProductOptInOwner,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_worker_candidate import (
    NativeWorkerReleaseInput,
)
from loushang.harness.worker.history._opt_in_store import CodingWorkerOptInJournal

_RELEASE_INPUT = NativeWorkerReleaseInput(
    "Coding Worker native Wheel", 4 * 1024 * 1024, "linux-x86_64"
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
        admit=admit_coding_external_worker_wheel,
        open_application=_open_installed_product,
        product_type=PosixLocalWheelProductSessionOwner,
        execute=_execute,
        platform_unavailable="platform_unsupported",
        product_unavailable="Coding Worker native Product owner is unsupported",
        observe_status=_observe_candidate_status,
    )


_observe_candidate_status = partial(
    _CANDIDATE_OPERATOR.observe_candidate_status,
    open_read=partial(
        open_fenced_product_worker_reader,
        layout_type=CodingPluginLifecycleStateLayout,
        source_catalogs=_SOURCE_CATALOGS,
        journal=CodingWorkerOptInJournal,
    ),
)


_release = partial(
    execute_linux_worker_release_action,
    release_input=_RELEASE_INPUT, custody=_PRODUCT_NATIVE_RELEASE,
    open_approval=lambda product: CodingWorkerNativeApprovalJournal(product),
    label=_CANDIDATE_OPERATOR.label,
)


_execute = _CANDIDATE_OPERATOR.bind_product_actions(
    opt_in_owner=lambda product: CodingWorkerProductOptInOwner(product),
    recover=partial(
        execute_posix_worker_recovery_action,
        gated_recovery=_GATED_RECOVERY,
        registered_recovery=_REGISTERED_RECOVERY,
    ),
    release=_release,
    query=query_coding_product_worker,
)


if __name__ == "__main__":
    raise SystemExit(main())
