"""Explicit Windows Worker management and offline recovery."""

from __future__ import annotations

from loushang.coding.package.product_runtime import (
    _FRESH_BOOTSTRAP,
)
from loushang.harness.cli.worker_candidate import (
    NativeWorkerCandidateCommandError,
    bind_coding_windows_candidate_command,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
)


class WindowsWorkerCandidateCommandError(NativeWorkerCandidateCommandError):
    """A classified operator refusal for this native Product route."""


_ACTIONS, main = bind_coding_windows_candidate_command(
    error_type=WindowsWorkerCandidateCommandError,
    resolve_layout=lambda workspace: resolve_coding_plugin_lifecycle_state_layout(workspace),
    read_bootstrap=lambda: _FRESH_BOOTSTRAP,
)


if __name__ == "__main__":
    raise SystemExit(main())
