"""Published bindings and read/write owners for the Coding Wheel Source catalogs.

Package Product pins the bytes and retains the original data, Worker and
dependency record formats. Product admission and native resource selection
enter through their existing bindings.
"""

from __future__ import annotations

import re
from typing import ClassVar

from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.journal import JournalCodecError, JournalFileError
from loushang.harness.resources.packages.plugin_lifecycle.wheel import (
    PackageInspectionBudgetV1,
)
from loushang.harness.sdk_surface import _restore_identity

from ._local_source_catalog import (
    _DataWheelBindingMethods,
    _DataWheelSourceCatalog,
    _DependencyWheelBindingMethods,
    _DependencyWheelSourceCatalog,
    _PosixWorkerSourceCatalog,
    _WindowsWorkerSourceCatalog,
    _WorkerWheelBindingMethods,
)

_MAX_WHEEL_BYTES = 2 * 1024 * 1024
_MAX_WHEEL_FILENAME = 180


_DATA_WHEEL_NAME = re.compile(
    r"(?P<plugin>[a-z][a-z0-9]*)-(?P<version>[0-9]+(?:\.[0-9]+){0,2})-py3-none-any\.whl\Z"
)


class CodingExternalDataWheelError(RuntimeError):
    """External data Wheel Source was not safely admitted."""


@compatibility_record
class CodingExternalDataWheelBindingV1(_DataWheelBindingMethods):
    _binding_label = "External data Wheel"

    _wheel_name: ClassVar[re.Pattern[str]] = _DATA_WHEEL_NAME
    _max_wheel_filename: ClassVar[int] = _MAX_WHEEL_FILENAME
    _data_trust_class = "local-data-only"


class CodingExternalDataWheelCatalog(
    _DataWheelSourceCatalog[CodingExternalDataWheelBindingV1]
):
    """Append-only Product Source authorization for a fenced B namespace."""

    _label = "External data Wheel"
    _error_factory = CodingExternalDataWheelError
    _read_only_capture_error = "Read-only Source catalog cannot capture"
    _product_id = "coding"
    _product_journal_name = "external-data-wheel-bindings.jsonl"
    _source_label = "External data Wheel"

    _record_type = CodingExternalDataWheelBindingV1
    _max_source_bytes = staticmethod(lambda: _MAX_WHEEL_BYTES)


_DIRECTORY = "dependencies"


_INSPECTION_BUDGET = PackageInspectionBudgetV1(
    max_entries=128,
    max_total_expanded_bytes=4 * 1024 * 1024,
    max_entry_expanded_bytes=2 * 1024 * 1024,
    max_path_length=512,
    max_path_components=32,
    max_metadata_bytes=128 * 1024,
    max_wall_time_ms=5000,
)


class CodingExternalDependencyWheelError(RuntimeError):
    """Dependency Source custody or its durable binding could not be proved."""


@compatibility_record
class CodingExternalDependencyWheelBindingV1(_DependencyWheelBindingMethods):
    _binding_label = "Dependency Wheel"
    _dependency_directory: ClassVar[str] = _DIRECTORY
    _max_wheel_filename = _MAX_WHEEL_FILENAME


class CodingExternalDependencyWheelCatalog(
    _DependencyWheelSourceCatalog[CodingExternalDependencyWheelBindingV1]
):
    """Append-only exact dependency Sources under one fenced Product namespace."""

    _label = "Dependency Wheel"
    _error_factory = CodingExternalDependencyWheelError

    _source_label = "Dependency Wheel"
    _product_id = "coding"
    _product_journal_name = "external-dependency-wheel-bindings.jsonl"

    _record_type = CodingExternalDependencyWheelBindingV1
    _inspection_budget = _INSPECTION_BUDGET
    _max_source_bytes = staticmethod(lambda: _MAX_WHEEL_BYTES)


_WORKER_WHEEL_NAME = re.compile(
    r"(?P<plugin>[a-z][a-z0-9]*)-(?P<version>[0-9]+(?:\.[0-9]+){0,2})-"
    r"py3-none-(?P<tag>(?:(?:linux|manylinux_[0-9]+_[0-9]+)_x86_64|win_amd64))\.whl\Z"
)


_MAX_WINDOWS_RECORD_BYTES = 16 * 1024


class CodingExternalWorkerWheelError(RuntimeError):
    """Worker Wheel Source custody or binding could not be proved."""


@compatibility_record
class CodingExternalWorkerWheelBindingV1(_WorkerWheelBindingMethods):
    _wheel_name: ClassVar[re.Pattern[str]] = _WORKER_WHEEL_NAME
    _max_wheel_filename: ClassVar[int] = _MAX_WHEEL_FILENAME


class _CodingWorkerWheelSource:
    """One inert Worker Wheel binding policy for both native catalogs."""

    _record_type = CodingExternalWorkerWheelBindingV1
    _product_id = "coding"
    _error_factory = CodingExternalWorkerWheelError

    _max_source_bytes = staticmethod(lambda: _MAX_WHEEL_BYTES)


class CodingExternalWorkerWheelCatalog(
    _CodingWorkerWheelSource,
    _PosixWorkerSourceCatalog[CodingExternalWorkerWheelBindingV1],
):
    """Pin explicit Linux Worker candidates under a fenced Product Source."""

    _label = "External Worker"
    _product_journal_name = "external-worker-wheel-bindings.jsonl"
    _source_label = "External Worker Wheel"
    _read_errors = (
        JournalFileError,
        JournalCodecError,
        OSError,
        TypeError,
        UnicodeError,
        ValueError,
    )


class _CodingWindowsWorkerWheelSource(
    _CodingWorkerWheelSource,
    _WindowsWorkerSourceCatalog[CodingExternalWorkerWheelBindingV1],
):
    """Pin inert Worker candidates in immutable Windows Product receipts.

    Every revision has one native, ACL-verified receipt. Bounded sequential
    reads refuse gaps and partial stages; no path-based append is trusted as a
    Windows catalog authority.
    """

    _label = "Windows Worker"
    _source_label = "Windows Worker Wheel"
    _receipt_write_maximum = 4 * 1024 * 1024
    _publication_label = "external Worker"

    def _max_record_bytes(self) -> int:
        return _MAX_WINDOWS_RECORD_BYTES


for _legacy_name, _values in {
    "data": (
        CodingExternalDataWheelError,
        CodingExternalDataWheelBindingV1,
        CodingExternalDataWheelCatalog,
    ),
    "dependency": (
        CodingExternalDependencyWheelError,
        CodingExternalDependencyWheelBindingV1,
        CodingExternalDependencyWheelCatalog,
    ),
    "worker": (
        CodingExternalWorkerWheelError,
        CodingExternalWorkerWheelBindingV1,
        _CodingWorkerWheelSource,
        CodingExternalWorkerWheelCatalog,
    ),
}.items():
    _legacy_module = f"loushang.coding.package_external_{_legacy_name}_wheel"
    _seen: set[int] = set()
    for _value in _values:
        _restore_identity(_value, __name__, _legacy_module, _seen)
