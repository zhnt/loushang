"""Explicit Linux operator actions for Worker candidates and native release."""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Sequence
from pathlib import Path

from loushang.coding.package.product_preview import (
    CodingFencedProductReadOnlyPreviewOwner,
)
from loushang.coding.package.product_runtime import (
    _open_installed_product,
    admit_coding_external_worker_wheel,
)
from loushang.coding.package.product_worker_installed_native import (
    _product_native_release_custody,
)
from loushang.coding.package.product_worker_native_approval import (
    CodingWorkerNativeApprovalJournal,
)
from loushang.coding.package.product_worker_operator_query import (
    query_coding_product_worker,
)
from loushang.coding.package.product_worker_opt_in_owner import (
    CodingWorkerProductOptInOwner,
)
from loushang.coding.package.product_worker_registered_recovery import (
    _recovery_bindings,
)
from loushang.coding.package.product_worker_start_gate_recovery import (
    _GATED_RECOVERY,
)
from loushang.coding.plugin_manager.lifecycle import (
    CodingPluginLifecycleStateLayout,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.cli.worker_candidate import (
    NativeWorkerCandidateOperator,
    execute_linux_worker_release_action,
    read_worker_candidate_status,
)
from loushang.harness.cli.worker_recovery import (
    execute_posix_worker_recovery_action,
)
from loushang.harness.package_product.product_local_wheel_runtime import (
    PosixLocalWheelProductSessionOwner,
)
from loushang.harness.package_product.product_worker_candidate import (
    NativeWorkerReleaseInput,
)

_RELEASE_INPUT = NativeWorkerReleaseInput(
    "Coding Worker native Wheel", 4 * 1024 * 1024, "linux-x86_64"
)


class CodingWorkerNativeCandidateCommandError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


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
        open_application=lambda layout, workspace: _open_installed_product(
            layout, workspace=workspace, worker_candidates=True
        ),
        product_type=PosixLocalWheelProductSessionOwner,
        execute=_execute,
        platform_unavailable="platform_unsupported",
        product_unavailable="Coding Worker native Product owner is unsupported",
        observe_status=_observe_candidate_status,
    )


def _observe_candidate_status(
    lifecycle: CodingPluginLifecycleStateLayout, plugin_id: str,
) -> dict[str, object]:
    with CodingFencedProductReadOnlyPreviewOwner.open(
        lifecycle, worker_candidates=True
    ) as read_owner:
        return _read_candidate_status_document(read_owner, plugin_id)


def _read_candidate_status_document(
    owner: CodingFencedProductReadOnlyPreviewOwner, plugin_id: str
) -> dict[str, object]:
    return read_worker_candidate_status(
        owner,
        plugin_id,
        ordinary_session_routing=_CANDIDATE_OPERATOR.ordinary_session_routing,
    )


def _execute(
    product: PosixLocalWheelProductSessionOwner,
    args: argparse.Namespace,
) -> dict[str, object]:
    candidate_result = _CANDIDATE_OPERATOR.execute_candidate_action(
        product, args, opt_in_owner=lambda: CodingWorkerProductOptInOwner(product)
    )
    if candidate_result is not None:
        return candidate_result
    if args.action == "query":
        answer = asyncio.run(
            query_coding_product_worker(
                product=product,
                workspace=product.workspace,
                plugin_id=args.plugin_id,
                session_file=Path(args.session_file).expanduser(),
                symbol=args.symbol,
            )
        )
        return {"workerQuery": {"text": answer}}
    recovered = execute_posix_worker_recovery_action(
        product,
        args,
        gated_recovery=_GATED_RECOVERY,
        recovery_bindings=_recovery_bindings,
    )
    if recovered is not None:
        return recovered
    return execute_linux_worker_release_action(
        product, args, _RELEASE_INPUT, _product_native_release_custody(),
        CodingWorkerNativeApprovalJournal(product), label=_CANDIDATE_OPERATOR.label,
    )


if __name__ == "__main__":
    raise SystemExit(main())
