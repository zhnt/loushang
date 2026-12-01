"""One-way Product acceptance of a frozen builtin-only migration review."""

from __future__ import annotations

from loushang.harness.package_product._legacy_local_migration import (
    _FirstAcceptanceEnvelope,
    _FirstAcceptanceJournal,
    _FirstAcceptanceRecord,
)
from loushang.harness.resources.packages.plugin_lifecycle._record_schema import (
    compatibility_record,
)

from .epoch_layout import (
    resolve_coding_package_epoch_layout,
)
from .legacy_builtin_review import (
    CodingLegacyBuiltinOnlyReviewV1,
    review_coding_first_b_builtin_only,
)
from .legacy_disabled_acceptance import _POSIX_DIAGNOSTICS
from .legacy_windows_receipt import _receipt_io


class CodingLegacyBuiltinOnlyAcceptanceError(RuntimeError):
    """The reviewed builtin-only Product acceptance is inconsistent."""


_envelope = _FirstAcceptanceEnvelope(
    invalid_message="Invalid Coding builtin-only acceptance",
    invalid_code="coding_builtin_acceptance_invalid",
    version_error="Unsupported builtin-only acceptance version",
    identity_error="Builtin-only acceptance identity changed",
)


@compatibility_record
class CodingLegacyBuiltinOnlyAcceptanceV1(
    _FirstAcceptanceRecord[CodingLegacyBuiltinOnlyReviewV1]
):
    review: CodingLegacyBuiltinOnlyReviewV1

    _envelope = _envelope
    _review_type = CodingLegacyBuiltinOnlyReviewV1
    _review_required = "Coding builtin-only review is required"


_acceptance_journal = _FirstAcceptanceJournal(
    review=review_coding_first_b_builtin_only,
    resolve_epoch=resolve_coding_package_epoch_layout,
    filename="legacy-builtin-acceptance.jsonl",
    record_type=CodingLegacyBuiltinOnlyAcceptanceV1,
    error_type=CodingLegacyBuiltinOnlyAcceptanceError,
    directory_label="Builtin-only Product state directory",
    posix=_POSIX_DIAGNOSTICS,
    changed_review="Builtin-only review ID changed",
    accept_conflict="Builtin-only acceptance conflicts with prior review",
    read_conflict="Builtin-only acceptance conflicts with first-B review",
    check_epoch_before_read=True,
    windows_receipts=_receipt_io,
    windows_untouched_message="Builtin-only adoption requires untouched Windows Product Desired State",
    check_replay_epoch=True,
)


accept_coding_first_b_builtin_only = _acceptance_journal.accept_review
read_coding_first_b_builtin_only_acceptance = _acceptance_journal.read_acceptance


__all__ = [
    "CodingLegacyBuiltinOnlyAcceptanceError",
    "CodingLegacyBuiltinOnlyAcceptanceV1",
    "accept_coding_first_b_builtin_only",
    "read_coding_first_b_builtin_only_acceptance",
]
