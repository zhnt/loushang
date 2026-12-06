"""Compatibility names for the shared Worker journal.

Coding-compatible entry point for shared segmented C5 state storage.
"""

from loushang.harness.worker.history._activation import (
    CodingProductWorkerRetainedAttemptV1,
)
from loushang.harness.worker.history._activation_store import (
    CodingProductWorkerActivationStateJournal,
)

__all__ = [
    "CodingProductWorkerActivationStateJournal",
    "CodingProductWorkerRetainedAttemptV1",
]
