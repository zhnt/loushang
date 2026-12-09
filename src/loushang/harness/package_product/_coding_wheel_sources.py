"""Published bindings and read/write owners for the Coding Wheel Source catalogs.

Package Product pins the bytes and retains the original data, Worker and
dependency record formats. Product admission and native resource selection
enter through their existing bindings.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, ClassVar, Literal

from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.journal import JournalCodecError, JournalFileError
from loushang.harness.resources.packages._wheel_archive import (
    AUTHORED_DATA_WHEEL_FILENAME_LIMIT,
    AUTHORED_DATA_WHEEL_FILENAME_PATTERN,
    AUTHORED_DATA_WHEEL_MAX_BYTES,
)
from loushang.harness.resources.packages.plugin_lifecycle._exact_product_source import (
    ExactProductSourceFiles,
    InstalledProductWheelInventory,
)
from loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt import (
    _receipt_io as _worker_receipt_io,
)
from loushang.harness.resources.packages.plugin_lifecycle.wheel import (
    PackageInspectionBudgetV1,
)
from loushang.harness.resources.packages.product_legacy_source_wheel import (
    LEGACY_SOURCE_WHEEL_FILENAME,
    _LegacyLocalWheelFields,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    LEGACY_DATA_TRUST_CLASS_BY_RESOURCE_KIND,
    LOCAL_DATA_WHEEL_TRUST_CLASS,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    LEGACY_LOCAL_DATA_TRUST_CLASSES as LEGACY_LOCAL_DATA_TRUST_CLASSES,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    LegacyDataResourceKind as CodingLegacyDataResourceKind,
)
from loushang.harness.resources.packages.product_local_wheel_policy import (
    PackageProductLocalWorkerAdmissionV1 as PackageProductLocalWorkerAdmissionV1,
)
from loushang.harness.sdk_surface import _restore_identity

from ._coding_legacy_installation_inventory import _BUILTINS as _BUILTIN_PLUGIN_IDS
from ._coding_legacy_records import (
    CodingLegacyLocalAcceptanceV1,
)
from ._legacy_local_migration import LegacyLocalBindingRecord
from ._local_source_catalog import (
    _DataWheelBindingMethods,
    _DataWheelSourceCatalog,
    _DependencyWheelBindingMethods,
    _DependencyWheelSourceCatalog,
    _LegacyLocalSourceCatalog,
    _PosixWorkerSourceCatalog,
    _WindowsWorkerSourceCatalog,
    _WorkerWheelBindingMethods,
)

if TYPE_CHECKING:
    from ._application_runtime import FencedProductSourceCatalogs
    from ._coding_package_layout import CodingPluginLifecycleStateLayout

_MAX_WHEEL_BYTES = 2 * 1024 * 1024
_MAX_WHEEL_FILENAME = 180


class CodingExternalDataWheelError(RuntimeError):
    """External data Wheel Source was not safely admitted."""


@compatibility_record
class CodingExternalDataWheelBindingV1(_DataWheelBindingMethods):
    _binding_label = "External data Wheel"

    _wheel_name: ClassVar[re.Pattern[str]] = AUTHORED_DATA_WHEEL_FILENAME_PATTERN
    _max_wheel_filename: ClassVar[int] = AUTHORED_DATA_WHEEL_FILENAME_LIMIT
    _data_trust_class = LOCAL_DATA_WHEEL_TRUST_CLASS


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
    _max_source_bytes = staticmethod(lambda: AUTHORED_DATA_WHEEL_MAX_BYTES)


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


def trust_class_for_legacy_data_resource(
    resource_kind: CodingLegacyDataResourceKind,
) -> str:
    return LEGACY_DATA_TRUST_CLASS_BY_RESOURCE_KIND[resource_kind]


@compatibility_record
class CodingLegacyLocalWheelCandidateV1(_LegacyLocalWheelFields):
    """Inert bytes; only a later Product policy can authorize publication."""


_BINDINGS_JOURNAL = "legacy-local-bindings.jsonl"


class CodingLegacyBindingError(RuntimeError):
    """A durable migrated Source binding cannot be trusted or replayed."""


@compatibility_record
class CodingLegacyLocalBindingV1(LegacyLocalBindingRecord):
    record_version: int = 1
    resource_kind: Literal["skill", "prompt", "theme"] = "skill"

    _reserved_plugin_ids = _BUILTIN_PLUGIN_IDS
    _candidate_type = CodingLegacyLocalWheelCandidateV1
    _trust_class_for = staticmethod(trust_class_for_legacy_data_resource)
    _invalid_record = "Invalid Coding legacy binding record"
    _invalid_code = "coding_legacy_binding_invalid"


class CodingLegacyLocalBindingCatalog(
    _LegacyLocalSourceCatalog[
        CodingLegacyLocalBindingV1,
        CodingLegacyLocalWheelCandidateV1,
        CodingLegacyLocalAcceptanceV1,
    ]
):
    """Original legacy authorization; shared Source storage mechanics."""

    _label = "Legacy Product"
    _product_id = "coding"
    _product_journal_name = _BINDINGS_JOURNAL
    _codec = CodingLegacyLocalBindingV1._record_codec()
    _error_factory = staticmethod(CodingLegacyBindingError)
    _candidate_type = CodingLegacyLocalWheelCandidateV1
    _new_binding = staticmethod(CodingLegacyLocalBindingV1.create)
    _max_wheel_bytes = staticmethod(lambda: _MAX_WHEEL_BYTES)
    _wheel_filename_pattern = LEGACY_SOURCE_WHEEL_FILENAME
    _acceptance_type = CodingLegacyLocalAcceptanceV1


# Both published v1 capability wheel identities share the same filename.
# Reopen retains the exact digest already selected by the workspace's Product.
_worker_source_files = ExactProductSourceFiles(
    "Coding",
    lambda: _MAX_WHEEL_BYTES,
    retained_identities={
        "coding_arch_default-1-py3-none-any.whl": (
            (5966, "b2f1a9292770bef279908652b21529c546703309883d395a31b548ffafaf81b7"),
            (5524, "539a12e96cb39388c6e30aa3fe0d8cc5c451973cb84f4a58a266a88a55706c87"),
        ),
        "coding_lsp_default-1-py3-none-any.whl": (
            (5978, "4e3448f6c73608c36187350831137d65b99a15091b72b8eefe6874c53fd185d8"),
            (5536, "30563a8c46adac6a6ede97108ccf79009d1bbbc0a75200bd044951187b1a11e5"),
        ),
    },
)


class CodingWindowsExternalWorkerWheelCatalog(_CodingWindowsWorkerWheelSource):
    """Bind the installed Product native file and receipt providers."""

    _receipt_io = _worker_receipt_io
    _source_files = _worker_source_files


_PRODUCT_SOURCE_IDENTITY = "coding-product"

CODING_PACKAGE_PRODUCT_POLICY_REVISION = "coding-product-package-policy:1"


def bind_coding_fenced_source_catalogs(
    installed_wheels: InstalledProductWheelInventory,
) -> FencedProductSourceCatalogs[
    CodingPluginLifecycleStateLayout,
    CodingExternalWorkerWheelBindingV1,
    CodingLegacyLocalAcceptanceV1,
]:
    """Use the same durable Source families for capture, replay and preview."""
    from ._application_runtime import FencedProductSourceCatalogs
    from ._coding_legacy_local_acceptance import (
        reopen_coding_legacy_installed_local_acceptance,
    )
    from ._coding_package_layout import (
        CodingPluginLifecycleStateLayout,
        resolve_coding_package_epoch_layout,
    )

    return FencedProductSourceCatalogs(
        legacy=CodingLegacyLocalBindingCatalog,
        data=CodingExternalDataWheelCatalog,
        dependency=CodingExternalDependencyWheelCatalog,
        posix_worker=CodingExternalWorkerWheelCatalog,
        windows_worker=CodingWindowsExternalWorkerWheelCatalog,
        data_trust_class=LOCAL_DATA_WHEEL_TRUST_CLASS,
        legacy_trust_classes=LEGACY_LOCAL_DATA_TRUST_CLASSES,
        installed_wheels=installed_wheels,
        policy_revision=CODING_PACKAGE_PRODUCT_POLICY_REVISION,
        quota_profile_revision="coding-product-package-quota:1",
        authority_id="coding-product-local-source",
        max_transport_bytes=2 * 1024 * 1024,
        product_label="Coding",
        identity_prefix=_PRODUCT_SOURCE_IDENTITY,
        layout_type=CodingPluginLifecycleStateLayout,
        resolve_epoch=resolve_coding_package_epoch_layout,
        read_legacy_acceptance=reopen_coding_legacy_installed_local_acceptance,
    )


for _legacy_name, _values in {
    "external_data_wheel": (
        CodingExternalDataWheelError,
        CodingExternalDataWheelBindingV1,
        CodingExternalDataWheelCatalog,
    ),
    "external_dependency_wheel": (
        CodingExternalDependencyWheelError,
        CodingExternalDependencyWheelBindingV1,
        CodingExternalDependencyWheelCatalog,
    ),
    "external_worker_wheel": (
        CodingExternalWorkerWheelError,
        CodingExternalWorkerWheelBindingV1,
        _CodingWorkerWheelSource,
        CodingExternalWorkerWheelCatalog,
        CodingWindowsExternalWorkerWheelCatalog,
    ),
    "legacy_data_trust": (trust_class_for_legacy_data_resource,),
    "legacy_local_wheel": (CodingLegacyLocalWheelCandidateV1,),
    "legacy_binding_catalog": (
        CodingLegacyBindingError,
        CodingLegacyLocalBindingV1,
        CodingLegacyLocalBindingCatalog,
    ),
}.items():
    _legacy_module = f"loushang.coding.package_{_legacy_name}"
    _seen: set[int] = set()
    for _value in _values:
        _restore_identity(_value, __name__, _legacy_module, _seen)
