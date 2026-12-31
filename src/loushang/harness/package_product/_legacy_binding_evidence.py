"""Compatibility exports for migration.binding_evidence."""

from .migration import binding_evidence as _impl

LEGACY_BINDING_CAPTURE_MAX_BYTES = _impl.LEGACY_BINDING_CAPTURE_MAX_BYTES
LEGACY_BINDING_LOCK_NAME = _impl.LEGACY_BINDING_LOCK_NAME
LegacyLocalBindingEvidence = _impl.LegacyLocalBindingEvidence
_BINDING_KEYS = _impl._BINDING_KEYS
_TOP_LEVEL_KEYS = _impl._TOP_LEVEL_KEYS
decode_legacy_local_binding_heads = _impl.decode_legacy_local_binding_heads
read_legacy_binding_lock = _impl.read_legacy_binding_lock
read_required_legacy_binding_lock = _impl.read_required_legacy_binding_lock
