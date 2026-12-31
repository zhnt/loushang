"""Compatibility exports for execution.worker_admission."""

from .execution import worker_admission as _impl
from .execution.worker_admission import __all__ as __all__

_SIMPLE_PLUGIN_ID = _impl._SIMPLE_PLUGIN_ID
admit_explicit_local_worker_wheel_candidate = _impl.admit_explicit_local_worker_wheel_candidate
