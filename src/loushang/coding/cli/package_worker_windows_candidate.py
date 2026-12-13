"""Explicit Windows Worker management and offline recovery."""

from __future__ import annotations

from loushang.coding.package import _read_installed_bootstrap
from loushang.harness.cli.worker_candidate import (
    NativeWorkerCandidateCommandError,
    bind_coding_windows_candidate_command,
)


class WindowsWorkerCandidateCommandError(NativeWorkerCandidateCommandError):
    """A classified operator refusal for this native Product route."""


_ACTIONS, main = bind_coding_windows_candidate_command(
    error_type=WindowsWorkerCandidateCommandError,
    read_bootstrap=_read_installed_bootstrap,
)


if __name__ == "__main__":
    raise SystemExit(main())
