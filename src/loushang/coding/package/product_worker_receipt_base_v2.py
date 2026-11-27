"""Coding public receipt bases; decoding remains a pure value-codec binding."""

from __future__ import annotations

from loushang.harness.worker.history._base_codec import history_record
from loushang.harness.worker.history._receipts import (
    _ReceiptBaseMethods,
    _ReceiptReplayFields,
)

from .product_worker_receipt import CodingWorkerReceiptRecordV1
from .product_worker_receipt import _parse_receipt_segment as _parse_receipt_segment


@history_record
class CodingWorkerReceiptReplayV2(_ReceiptReplayFields):
    retained_records: tuple[CodingWorkerReceiptRecordV1, ...]


@history_record
class CodingWorkerReceiptSemanticBaseV2(_ReceiptBaseMethods):

    _replay_type = CodingWorkerReceiptReplayV2
    _decode_segment = staticmethod(_parse_receipt_segment)


CodingWorkerReceiptSemanticBaseV2._wire_schema = (
    CodingWorkerReceiptSemanticBaseV2._make_wire_schema()
)

__all__ = ["CodingWorkerReceiptReplayV2", "CodingWorkerReceiptSemanticBaseV2"]
