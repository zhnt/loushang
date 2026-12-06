"""Compatibility names for the shared Worker journal.

Durable, default-dark Coding Product decisions for local Worker candidates.
"""

from typing import Literal as Literal

from loushang.harness.journal import (
    SORTED_UNICODE_JSONL_FORMAT as SORTED_UNICODE_JSONL_FORMAT,
)
from loushang.harness.worker.history._opt_in import (
    _CODING_OPT_IN_CODEC as _CODEC,  # noqa: F401 (legacy import)
)
from loushang.harness.worker.history._opt_in import (
    CodingWorkerOptInDecisionV1,
    CodingWorkerOptInJournalError,
    CodingWorkerOptInRetentionProjectionV1,
)
from loushang.harness.worker.history._opt_in_store import _STEM as _STEM
from loushang.harness.worker.history._opt_in_store import CodingWorkerOptInJournal
from loushang.harness.worker.product_facts import (
    CodingWorkerOptInV1 as CodingWorkerOptInV1,
)

__all__ = [
    "CodingWorkerOptInDecisionV1",
    "CodingWorkerOptInJournal",
    "CodingWorkerOptInJournalError",
    "CodingWorkerOptInRetentionProjectionV1",
]
