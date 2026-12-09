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


_CANDIDATE_OPERATOR = NativeWorkerCandidateOperator.coding_windows(WindowsWorkerCandidateCommandError)


def main(argv: Sequence[str] | None = None) -> int:
    return _CANDIDATE_OPERATOR.run_coding(
        argv,
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        product_bootstrap=_FRESH_BOOTSTRAP,
        actions=_ACTIONS,
    )


_ACTIONS = bind_coding_windows_candidate_actions(_CANDIDATE_OPERATOR)


if __name__ == "__main__":
    raise SystemExit(main())
