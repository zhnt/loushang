"""Compatibility imports for the worker Wheel Source contracts."""

from __future__ import annotations

import re as re
from typing import ClassVar as ClassVar

from loushang.harness.package_product._coding_wheel_sources import (
    _MAX_WHEEL_BYTES as _MAX_WHEEL_BYTES,
)
from loushang.harness.package_product._coding_wheel_sources import (
    _MAX_WHEEL_FILENAME as _MAX_WHEEL_FILENAME,
)
from loushang.harness.package_product._coding_wheel_sources import (
    _MAX_WINDOWS_RECORD_BYTES as _MAX_WINDOWS_RECORD_BYTES,
)
from loushang.harness.package_product._coding_wheel_sources import (
    CodingExternalWorkerWheelBindingV1,
    CodingExternalWorkerWheelCatalog,
    CodingExternalWorkerWheelError,
    _CodingWindowsWorkerWheelSource,
)
from loushang.harness.package_product._coding_wheel_sources import (
    _CodingWorkerWheelSource as _CodingWorkerWheelSource,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _receipt_io as _worker_receipt_io,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWorkerAdmissionV1 as PackageProductLocalWorkerAdmissionV1,
)

from .builtin_wheel import _product_source_files as _worker_source_files


class CodingWindowsExternalWorkerWheelCatalog(_CodingWindowsWorkerWheelSource):
    """Bind the installed Product native file and receipt providers."""

    _receipt_io = _worker_receipt_io
    _source_files = _worker_source_files


__all__ = [
    "CodingExternalWorkerWheelBindingV1",
    "CodingExternalWorkerWheelCatalog",
    "CodingWindowsExternalWorkerWheelCatalog",
    "CodingExternalWorkerWheelError",
]
