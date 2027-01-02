"""Runtime activation request and caller-facing evidence ports."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from loushang.harness.plugin_management.records import (
    PluginDesiredState,
    PluginInstallationKeyV1,
)
from loushang.harness.sdk_surface import _restore_module_identities

if TYPE_CHECKING:
    from loushang.harness.package_product.recovery.cleanup import (
        PackageProductAcquiredCleanupObservationV1,
        PackageProductPinnedCleanupObservationV1,
        PackageProductRebindCleanupObservationV1,
        PackageProductResolvingCleanupObservationV1,
    )
    from loushang.harness.package_product.recovery.lease import (
        PackageProductRebindLeaseObservationV1,
    )
    from loushang.harness.package_product.recovery.source import (
        PackageProductRebindSourceObservationV1,
    )
    from loushang.harness.package_product.sources.manifest import (
        PackageProductSelectedPluginManifestV1,
    )
    from loushang.harness.plugin_management.package_product import (
        PackageProductSelectedDependencyClosureSnapshotV1,
        PackageProductSelectedDependencySnapshotV1,
        PackageProductSelectedRootSnapshotV1,
    )
    from loushang.harness.resources.packages.plugin_lifecycle.staging_set_runtime import (
        PackagePublishedSetCheckpointV1,
        PackageStagingCheckpointV1,
    )


PACKAGE_PRODUCT_RUNTIME_REQUEST_VERSION = 1


class PackageProductRuntimeActivationError(RuntimeError):
    """Stable refusal raised before the standard Session activation graph."""

    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class PackageProductPluginDesiredSelectionV1:
    """Current state plus whether this Installation has a durable Desired row."""

    installation_key: PluginInstallationKeyV1
    inventory_revision: int
    desired_state: PluginDesiredState
    recorded: bool

    def __post_init__(self) -> None:
        if not isinstance(self.installation_key, PluginInstallationKeyV1):
            raise TypeError("Product Plugin selection key is required")
        if type(self.inventory_revision) is not int or self.inventory_revision < 0:
            raise ValueError("Product Plugin selection revision is invalid")
        if self.desired_state not in {
            "absent",
            "installed_disabled",
            "installed_enabled",
        }:
            raise ValueError("Product Plugin selection state is invalid")
        if type(self.recorded) is not bool:
            raise ValueError("Product Plugin selection history flag is invalid")
        if self.desired_state != "absent" and not self.recorded:
            raise ValueError("Installed Product Plugin selection must be recorded")


class PackageProductSelectedRootReadPort(Protocol):
    """Read one selected Plugin member without granting a pathname or execution."""

    def read_selected_file(
        self,
        installation_key: PluginInstallationKeyV1,
        logical_path: str,
        *,
        max_bytes: int,
    ) -> bytes: ...

    def read_selected_files(
        self,
        installation_key: PluginInstallationKeyV1,
        logical_paths: tuple[str, ...],
        *,
        max_total_bytes: int,
    ) -> tuple[bytes, ...]: ...

    def capture_selected_root(
        self,
        installation_key: PluginInstallationKeyV1,
        *,
        max_files: int,
        max_total_bytes: int,
    ) -> PackageProductSelectedRootSnapshotV1: ...


class PackageProductSelectedManifestReadPort(Protocol):
    def capture_plugin_desired_selection_for(
        self, plugin_id: str
    ) -> PackageProductPluginDesiredSelectionV1: ...

    def selected_external_data_plugin_ids(self) -> tuple[str, ...]: ...

    def assert_selected_manifest_current(
        self, selected: PackageProductSelectedPluginManifestV1
    ) -> None: ...

    def capture_selected_manifest(
        self,
        installation_key: PluginInstallationKeyV1,
        *,
        max_files: int,
        max_total_bytes: int,
    ) -> PackageProductSelectedPluginManifestV1: ...

    def capture_selected_manifest_for_plugin(
        self,
        plugin_id: str,
        *,
        max_files: int,
        max_total_bytes: int,
    ) -> PackageProductSelectedPluginManifestV1: ...


class PackageProductSelectedDependencyReadPort(Protocol):
    def capture_selected_dependency_closure_for_plugin(
        self,
        plugin_id: str,
        *,
        max_dependencies: int,
        max_files_per_dependency: int,
        max_total_bytes: int,
    ) -> PackageProductSelectedDependencyClosureSnapshotV1: ...

    def assert_selected_dependency_closure_current(
        self, snapshot: PackageProductSelectedDependencyClosureSnapshotV1
    ) -> None: ...

    def capture_selected_dependency_for_plugin(
        self,
        plugin_id: str,
        *,
        max_files: int,
        max_total_bytes: int,
    ) -> PackageProductSelectedDependencySnapshotV1: ...

    def assert_selected_dependency_current(
        self, snapshot: PackageProductSelectedDependencySnapshotV1
    ) -> None: ...


class PackageProductRebindSourceReadPort(Protocol):
    def observe(
        self, operation_id: str, *, max_bytes: int
    ) -> PackageProductRebindSourceObservationV1: ...

    def observe_acquired_claim(
        self, operation_id: str, *, max_bytes: int
    ) -> PackageProductRebindSourceObservationV1: ...

    def observe_resolving_claim(
        self, operation_id: str, *, max_bytes: int
    ) -> PackageProductRebindSourceObservationV1: ...

    def observe_verified_claim(
        self, operation_id: str, *, max_bytes: int
    ) -> PackageProductRebindSourceObservationV1: ...

    def observe_pinned_claim(
        self, operation_id: str, *, max_bytes: int
    ) -> PackageProductRebindSourceObservationV1: ...

    def observe_published_claim(
        self, operation_id: str, *, max_bytes: int
    ) -> PackageProductRebindSourceObservationV1: ...


class PackageProductRebindLeaseReadPort(Protocol):
    def observe(self, operation_id: str) -> PackageProductRebindLeaseObservationV1: ...

    def observe_acquired_claim(
        self, operation_id: str
    ) -> PackageProductRebindLeaseObservationV1: ...

    def observe_resolving_claim(
        self, operation_id: str
    ) -> PackageProductRebindLeaseObservationV1: ...

    def observe_verified_claim(
        self, operation_id: str
    ) -> PackageProductRebindLeaseObservationV1: ...

    def observe_pinned_claim(
        self, operation_id: str
    ) -> PackageProductRebindLeaseObservationV1: ...

    def observe_published_claim(
        self, operation_id: str
    ) -> PackageProductRebindLeaseObservationV1: ...


class PackageProductRebindCleanupReadPort(Protocol):
    def observe(
        self, operation_id: str
    ) -> PackageProductRebindCleanupObservationV1: ...

    def observe_acquired_claim(
        self, operation_id: str
    ) -> PackageProductAcquiredCleanupObservationV1: ...

    def observe_resolving_claim(
        self, operation_id: str
    ) -> PackageProductResolvingCleanupObservationV1: ...

    def observe_verified_claim(
        self, operation_id: str
    ) -> PackageProductResolvingCleanupObservationV1: ...

    def observe_pinned_claim(
        self, operation_id: str
    ) -> PackageProductPinnedCleanupObservationV1: ...


class PackageStagingCheckpointReadPort(Protocol):
    def inspect_checkpoint(self, operation_id: str) -> PackageStagingCheckpointV1: ...

    def inspect_published_checkpoint(
        self, operation_id: str
    ) -> PackagePublishedSetCheckpointV1: ...


@dataclass(frozen=True, slots=True)
class PackageProductRuntimeRequestV1:
    """Identity-only request used by a Product to select its runtime owners."""

    product_id: str
    session_id: str
    cwd: str
    request_version: int = PACKAGE_PRODUCT_RUNTIME_REQUEST_VERSION

    def __post_init__(self) -> None:
        for value, name in (
            (self.product_id, "Package Product id"),
            (self.session_id, "Package Product Session id"),
            (self.cwd, "Package Product cwd"),
        ):
            if not isinstance(value, str) or not value:
                raise ValueError(f"{name} must be non-empty")
        cwd = Path(self.cwd)
        if not cwd.is_absolute():
            raise ValueError("Package Product cwd must be absolute")
        object.__setattr__(self, "cwd", str(cwd.resolve(strict=False)))
        if self.request_version != PACKAGE_PRODUCT_RUNTIME_REQUEST_VERSION:
            raise ValueError("Unsupported Package Product runtime request")


_restore_module_identities(
    globals(), __name__, "loushang.harness.package_product.product_runtime"
)
