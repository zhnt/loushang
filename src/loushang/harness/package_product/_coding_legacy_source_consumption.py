"""Replayable Product consumption of one accepted old plugin_sources entry."""

from __future__ import annotations

from functools import partial

from loushang.harness.package_product._coding_legacy_installation_inventory import (
    _read_legacy_inventory,
)
from loushang.harness.package_product._coding_legacy_local_acceptance import (
    reopen_coding_legacy_installed_local_acceptance,
)
from loushang.harness.package_product._coding_legacy_source_evidence import (
    read_coding_legacy_source_evidence as read_coding_legacy_source_evidence,
)
from loushang.harness.package_product._coding_source_snapshot import (
    _CONSUMPTION_BLOCKING_SOURCE_KEYS,
    _source_projection,
)
from loushang.harness.package_product._legacy_local_migration import (
    _SourceConsumptionProtocol,
)
from loushang.harness.sdk_surface import _restore_identity

_MAX_RECEIPT_BYTES = 4096


class CodingLegacySourceConsumptionError(RuntimeError):
    """The accepted old Source cannot be safely consumed or replayed."""


_consumption_protocol = partial(
    _SourceConsumptionProtocol.from_snapshot,
    read_source=read_coding_legacy_source_evidence,
    read_inventory=_read_legacy_inventory,
    reopen_acceptance=reopen_coding_legacy_installed_local_acceptance,
    projection=_source_projection,
    other_source_keys=_CONSUMPTION_BLOCKING_SOURCE_KEYS,
    error_type=CodingLegacySourceConsumptionError,
    max_receipt_bytes=_MAX_RECEIPT_BYTES,
)


__all__ = ["CodingLegacySourceConsumptionError"]


_restore_identity(CodingLegacySourceConsumptionError, __name__, "loushang.coding.package_legacy_source_consumption", set())
