"""Compatibility exports for worker.windows.backend_release."""

from .worker.windows import backend_release as _impl
from .worker.windows.backend_release import _N as _N
from .worker.windows.backend_release import _ClosureCo as _ClosureCo
from .worker.windows.backend_release import _ClosureT as _ClosureT
from .worker.windows.backend_release import _N_co as _N_co

_ApprovalOwner = _impl._ApprovalOwner
_BackendReview = _impl._BackendReview
_InstalledWindowsWorkerBackendReader = _impl._InstalledWindowsWorkerBackendReader
_NativeClosureFactory = _impl._NativeClosureFactory
_REQUIRED = _impl._REQUIRED
_WindowsBackendApprovalOwnerMethods = _impl._WindowsBackendApprovalOwnerMethods
_WindowsBackendCandidateMethods = _impl._WindowsBackendCandidateMethods
_WindowsBackendInstalledMethods = _impl._WindowsBackendInstalledMethods
_WindowsBackendMaterialMethods = _impl._WindowsBackendMaterialMethods
