"""Compatibility names for the shared Worker journal.

Native Windows custody for inert Coding Worker opt-in decisions.
"""

from loushang.harness.worker.history._opt_in import (
    _CODING_OPT_IN_CODEC as _CODEC,  # noqa: F401 (legacy import)
)
from loushang.harness.worker.history._windows_record_journals import (
    CodingWindowsWorkerOptInJournal,
)

__all__ = ["CodingWindowsWorkerOptInJournal"]
