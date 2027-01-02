"""Compatibility exports for fencing.epoch."""

from .fencing import epoch as _owner
from .fencing.epoch import _RecordT as _RecordT

GcWriterJournalKind = _owner.GcWriterJournalKind
PluginGcWriterEpochError = _owner.PluginGcWriterEpochError
PluginGcWriterEpochRecords = _owner.PluginGcWriterEpochRecords
PluginGcWriterEpochSealV1 = _owner.PluginGcWriterEpochSealV1
gc_writer_epoch_codec = _owner.gc_writer_epoch_codec
split_gc_writer_epoch_records = _owner.split_gc_writer_epoch_records
__all__ = _owner.__all__
