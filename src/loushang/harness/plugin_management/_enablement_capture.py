"""Compatibility exports for execution.capture."""

from .execution import capture as _owner
from .execution.capture import _EnablementLayoutT as _EnablementLayoutT
from .execution.capture import _EnablementWriterContra as _EnablementWriterContra
from .execution.capture import _EnablementWriterT as _EnablementWriterT

ClassVar = _owner.ClassVar
LegacyPluginEnablementWriter = _owner.LegacyPluginEnablementWriter
Literal = _owner.Literal
project_captured_plugin_enablement = _owner.project_captured_plugin_enablement
project_existing_plugin_enablement = _owner.project_existing_plugin_enablement
_CompatibilityReconciler = _owner._CompatibilityReconciler
_EnablementCapture = _owner._EnablementCapture
_EnablementCaptureLayout = _owner._EnablementCaptureLayout
_EnablementWriterLayout = _owner._EnablementWriterLayout
_capture_existing_plugin_enablement_state = _owner._capture_existing_plugin_enablement_state
_session_compatibility_projection = _owner._session_compatibility_projection
