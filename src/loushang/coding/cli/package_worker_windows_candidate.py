"""Explicit Windows Worker management and offline recovery."""

from __future__ import annotations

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


_ACTIONS = bind_coding_windows_candidate_actions(_CANDIDATE_OPERATOR)

main = _CANDIDATE_OPERATOR.bind_coding_command(
    resolve_layout=lambda workspace: resolve_coding_plugin_lifecycle_state_layout(workspace),
    product_bootstrap=_FRESH_BOOTSTRAP,
    read_actions=lambda: _ACTIONS,
)


if __name__ == "__main__":
    raise SystemExit(main())
