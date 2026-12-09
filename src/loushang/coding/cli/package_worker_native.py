"""Explicit Linux operator actions for Worker candidates and native release."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.coding.package.product_runtime import _FRESH_BOOTSTRAP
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


_CANDIDATE_OPERATOR = NativeWorkerCandidateOperator.coding_linux(CodingWorkerNativeCandidateCommandError)


def main(argv: Sequence[str] | None = None) -> int:
    return _CANDIDATE_OPERATOR.run_coding(
        argv,
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        product_bootstrap=_FRESH_BOOTSTRAP,
        actions=_ACTIONS,
    )


def _load_query():
    from loushang.coding.package.product_worker_session_composition import (
        query_coding_product_worker,
    )

    return query_coding_product_worker


_ACTIONS = bind_coding_posix_candidate_actions(_CANDIDATE_OPERATOR, load_query=_load_query)


if __name__ == "__main__":
    raise SystemExit(main())
