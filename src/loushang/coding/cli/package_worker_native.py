"""Explicit Linux operator actions for Worker candidates and native release."""

from __future__ import annotations

from loushang.coding.package.product_runtime import _FRESH_BOOTSTRAP
from loushang.harness.cli.worker_candidate import (
    NativeWorkerCandidateCommandError,
    bind_coding_posix_candidate_command,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
)


class CodingWorkerNativeCandidateCommandError(NativeWorkerCandidateCommandError):
    """A classified operator refusal for this native Product route."""


def _load_query():
    from loushang.coding.package.product_worker_session_composition import (
        query_coding_product_worker,
    )

    return query_coding_product_worker


_CANDIDATE_OPERATOR, _ACTIONS, main = bind_coding_posix_candidate_command(
    error_type=CodingWorkerNativeCandidateCommandError,
    resolve_layout=lambda workspace: resolve_coding_plugin_lifecycle_state_layout(workspace),
    product_bootstrap=_FRESH_BOOTSTRAP,
    load_query=_load_query,
)


if __name__ == "__main__":
    raise SystemExit(main())
