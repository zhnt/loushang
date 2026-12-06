"""Compatibility imports for the data Wheel Source contracts."""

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
    CodingExternalDataWheelBindingV1,
    CodingExternalDataWheelCatalog,
    CodingExternalDataWheelError,
)

__all__ = [
    "CodingExternalDataWheelBindingV1",
    "CodingExternalDataWheelCatalog",
    "CodingExternalDataWheelError",
]
