"""Compatibility imports for the dependency Wheel Source contracts."""

from __future__ import annotations

from typing import ClassVar as ClassVar

from loushang.harness.package_product._coding_wheel_sources import (
    _DIRECTORY as _DIRECTORY,
)
from loushang.harness.package_product._coding_wheel_sources import (
    _INSPECTION_BUDGET as _INSPECTION_BUDGET,
)
from loushang.harness.package_product._coding_wheel_sources import (
    _MAX_WHEEL_BYTES as _MAX_WHEEL_BYTES,
)
from loushang.harness.package_product._coding_wheel_sources import (
    _MAX_WHEEL_FILENAME as _MAX_WHEEL_FILENAME,
)
from loushang.harness.package_product._coding_wheel_sources import (
    CodingExternalDependencyWheelBindingV1,
    CodingExternalDependencyWheelCatalog,
    CodingExternalDependencyWheelError,
)

__all__ = [
    "CodingExternalDependencyWheelBindingV1",
    "CodingExternalDependencyWheelCatalog",
    "CodingExternalDependencyWheelError",
]
