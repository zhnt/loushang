"""Product-selected snapshot revision input to existing Plugin composition.

Captured bytes never come from the diagnostic root. Existing currentness,
installed Source and distribution owners retain every read and IO operation.
This module neither approves nor executes a Plugin Definition.
"""

from __future__ import annotations

import io
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path, PurePosixPath
from types import TracebackType
from typing import (
    TYPE_CHECKING,
    BinaryIO,
    Generic,
    Literal,
    Protocol,
    Self,
    TypedDict,
    TypeVar,
    Unpack,
)

from loushang.harness.package_product.product_local_wheel_runtime import (
    PackageProductSelectedPluginManifestV1,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductPluginDesiredSelectionV1,
    PackageProductRuntimeActivationError,
    PackageProductRuntimeBindingV1,
)
from loushang.harness.plugin_management.package_product import (
    PackageProductRuntimeReadError,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1
from loushang.harness.resources.packages.plugin_lifecycle._exact_product_source import (
    resolve_installed_product_root,
)
from loushang.harness.resources.packages.plugin_lifecycle.records import (
    canonical_json_bytes,
)
from loushang.harness.resources.plugins.authority import PluginRuntimeResolution
from loushang.harness.resources.plugins.declarations import (
    PluginContributionReservation,
    PluginDeclaration,
    admits_single_data_resource,
)
from loushang.harness.resources.plugins.dependencies import (
    PluginDependencyClosureLock,
    PluginPythonDistributionLock,
)
from loushang.harness.resources.plugins.distribution_evidence import (
    InstalledPythonDistributionEvidenceError,
    InstalledPythonDistributionEvidenceResolver,
)
from loushang.harness.resources.plugins.locators import canonical_plugin_relative_path
from loushang.harness.resources.plugins.revisions import (
    PluginRevisionError,
    VerifiedRevisionHandle,
)
from loushang.harness.resources.plugins.selection import PluginSourceTrustSnapshotV1
from loushang.harness.resources.plugins.types import (
    InstalledPlugin,
    PluginManifest,
    PluginSource,
    PluginSourceBinding,
    PublishedPluginPackage,
)

if TYPE_CHECKING:
    from loushang.harness.capabilities.consumer_requirements import (
        ProductCompositionCompilation,
    )
    from loushang.harness.environment import HostEnvironment
    from loushang.harness.resources.plugins.selection import PluginSelectionPlanV2


_COMPOSITION_MANIFEST_MAX_FILES = 64
_COMPOSITION_MANIFEST_MAX_BYTES = 1024 * 1024


class ProductBaseSelectionEvidence(Protocol):
    """Compiled base and exact selected Packages retained across Session startup."""

    @property
    def plan(self) -> PluginSelectionPlanV2: ...
    @property
    def product_composition(self) -> ProductCompositionCompilation: ...
    @property
    def selected_manifest(self) -> PackageProductSelectedPluginManifestV1: ...
    @property
    def selected_capability_manifests(self) -> tuple[PackageProductSelectedPluginManifestV1, ...]: ...
    @property
    def selected_external_data_manifests(self) -> tuple[PackageProductSelectedPluginManifestV1, ...]: ...


class CapabilityRevisionSpec(Protocol):
    @property
    def provider_contribution_id(self) -> str: ...
    @property
    def tool_contribution_id(self) -> str: ...
    @property
    def requested_authorities(self) -> tuple[str, ...]: ...


class _SelectedCapabilitySpec(Protocol):
    @property
    def plugin_id(self) -> str: ...


@dataclass(frozen=True, slots=True)
class ProductSelectedRevisionPolicy:
    product_id: str
    product_label: str
    base_plugin_id: str
    base_root_relative: str
    plugin_version: str
    source_trust_class: str
    definition_entrypoint: Callable[[], str]
    capability_spec: Callable[[str], CapabilityRevisionSpec]
    capability_location: Callable[[str], tuple[str, tuple[str, ...]]]
    matches_wheel_digest: Callable[[str, str], bool]
    distribution_resolver: Callable[[], InstalledPythonDistributionEvidenceResolver]
    distribution_name: str
    handle_type: Callable[..., ProductSelectedRevisionHandle]
    external_trust_classes: frozenset[str]
    permits_external_owner: Callable[[str, str], bool]
    external_resource_owners: frozenset[str]


def _capability_root(policy: ProductSelectedRevisionPolicy, plugin_id: str) -> Path:
    module_file, parts = policy.capability_location(plugin_id)
    return resolve_installed_product_root(module_file, parts)


class ProductSelectedRevisionHandle(VerifiedRevisionHandle):
    """Read one immutable capture only while its live Product selection agrees.

    The root is a diagnostic name, never a filesystem source. Every read
    rechecks the Product selection; bytes come from the pinned, verified
    capture, so neither a legacy root nor a stale Desired selection can
    supply executable bytes.
    """

    def __init__(
        self,
        runtime: PackageProductRuntimeBindingV1,
        selected: PackageProductSelectedPluginManifestV1,
    ) -> None:
        selected.verified_manifest()
        snapshot = selected.snapshot
        self.root = (
            Path("/__loushang_product_snapshot__")
            / snapshot.root_ref.artifact_digest
            / snapshot.installation_key.plugin_id.replace(".", "_")
        )
        self.content_digest = snapshot.root_ref.artifact_digest
        self._runtime = runtime
        self._selected = selected
        root_relative = selected.manifest.root_relative_path.as_posix()
        prefix = "" if root_relative == "." else f"{root_relative}/"
        self._files = {
            name[len(prefix) :]: body
            for name, body in snapshot.files
            if name.startswith(prefix)
        }
        self._directories = {
            PurePosixPath(*parts[:index]).as_posix()
            for name in self._files
            for parts in (PurePosixPath(name).parts,)
            for index in range(1, len(parts))
        }
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    def _snapshot_verify(self) -> None:
        self._require_open()
        try:
            self._runtime.assert_selected_plugin_manifest_current(self._selected)
        except (
            PackageProductRuntimeActivationError,
            PackageProductRuntimeReadError,
            ValueError,
        ) as exc:
            raise PluginRevisionError(
                "Product-selected Plugin revision changed",
                code="plugin_revision_changed",
                path=self.root,
            ) from exc

    def _snapshot_open_file(self, relative_path: str | PurePosixPath) -> BinaryIO:
        self.verify()
        key = canonical_plugin_relative_path(relative_path).as_posix()
        try:
            return io.BytesIO(self._files[key])
        except KeyError as exc:
            raise self._invalid_path(key) from exc

    def entry_kind(
        self, relative_path: str | PurePosixPath
    ) -> Literal["file", "directory"]:
        self.verify()
        key = canonical_plugin_relative_path(relative_path).as_posix()
        if key in self._files:
            return "file"
        if key in self._directories:
            return "directory"
        raise self._invalid_path(key)

    def file_identity(self, relative_path: str | PurePosixPath) -> tuple[str, int]:
        self.verify()
        key = canonical_plugin_relative_path(relative_path).as_posix()
        try:
            body = self._files[key]
        except KeyError as exc:
            raise self._invalid_path(key) from exc
        return (sha256(body).hexdigest(), len(body))

    def acquire(self) -> Self:
        self.verify()
        return type(self)(self._runtime, self._selected)

    def close(self) -> None:
        self._closed = True

    def __enter__(self) -> ProductSelectedRevisionHandle:
        self.verify()
        return self

    def _invalid_path(self, key: str) -> PluginRevisionError:
        return PluginRevisionError(
            "Product-selected Plugin file is unavailable",
            code="invalid_plugin_revision_path",
            path=self.root / key,
        )

    verify: Callable[..., None] = _snapshot_verify
    open_file: Callable[..., BinaryIO] = _snapshot_open_file


def select_builtin_and_external_ids(
    runtime: PackageProductRuntimeBindingV1,
    *,
    builtin_ids: tuple[str, ...],
    external_ids: tuple[str, ...],
    product_label: str,
) -> tuple[tuple[str, ...], frozenset[str]]:
    """Match the declared external selection before capturing any revision."""
    if not isinstance(external_ids, tuple):
        raise ValueError(f"{product_label} external data selection changed")
    external = frozenset(external_ids)
    if (
        tuple(sorted(external)) != external_ids
        or external.intersection(builtin_ids)
        or external_ids != runtime.selected_external_data_plugin_ids()
    ):
        raise ValueError(f"{product_label} external data selection changed")
    return tuple(sorted((*builtin_ids, *external_ids))), external


@dataclass(frozen=True, slots=True)
class ProductSelectedRevisions:
    """Admit a requested group before the existing revision owner takes custody."""

    product_label: str
    base_plugin_id: str
    order_capabilities: Callable[[tuple[str, ...]], Iterable[_SelectedCapabilitySpec]]
    read_policy: Callable[[], ProductSelectedRevisionPolicy]

    def open_composition(
        self,
        runtime: PackageProductRuntimeBindingV1,
        plugin_ids: tuple[str, ...],
        *,
        include_base: bool,
        external_ids: tuple[str, ...] = (),
    ) -> PluginRuntimeResolution:
        invalid = f"{self.product_label} Product Capability selection is invalid"
        if (
            not isinstance(plugin_ids, tuple)
            or not plugin_ids
            or len(plugin_ids) != len(set(plugin_ids))
        ):
            raise ValueError(invalid)
        selected = tuple(self.order_capabilities(plugin_ids))
        if len(selected) != len(plugin_ids):
            raise ValueError(invalid)
        ordered_ids = tuple(spec.plugin_id for spec in selected)
        if include_base:
            ids, external = select_builtin_and_external_ids(
                runtime, builtin_ids=(self.base_plugin_id, *ordered_ids),
                external_ids=external_ids, product_label=self.product_label,
            )
            return self.open_selected(runtime, ids, external_data_plugin_ids=external)
        return self.open_selected(runtime, ordered_ids)

    def open_selected(
        self,
        runtime: PackageProductRuntimeBindingV1,
        plugin_ids: tuple[str, ...],
        *,
        external_data_plugin_ids: frozenset[str] = frozenset(),
    ) -> PluginRuntimeResolution:
        return open_selected_resolution(
            self.read_policy(), runtime, plugin_ids,
            external_data_plugin_ids=external_data_plugin_ids,
        )


def open_selected_resolution(
    policy: ProductSelectedRevisionPolicy,
    runtime: PackageProductRuntimeBindingV1,
    plugin_ids: tuple[str, ...],
    *,
    external_data_plugin_ids: frozenset[str] = frozenset(),
) -> PluginRuntimeResolution:
    if not isinstance(runtime, PackageProductRuntimeBindingV1):
        raise TypeError(
            f"{policy.product_label} Product Plugin requires a Product runtime"
        )
    packages: list[PublishedPluginPackage] = []
    bindings: list[PluginSourceBinding] = []
    plugins: list[InstalledPlugin] = []
    try:
        for plugin_id in plugin_ids:
            selected = _capture_composition_manifest(
                runtime.capture_selected_plugin_manifest_for, plugin_id,
            )
            if plugin_id in external_data_plugin_ids:
                capture_external_data_declaration(
                    selected,
                    trust_classes=policy.external_trust_classes,
                    resource_owners=policy.external_resource_owners,
                    permits_owner=policy.permits_external_owner,
                    invalid=f"{policy.product_label} external data selection is not admissible",
                    expected_selection=(policy.product_id, plugin_id),
                )
            else:
                _validate_builtin_selection(policy, selected, plugin_id)
            handle = policy.handle_type(runtime, selected)
            try:
                lock = (
                    PluginDependencyClosureLock(
                        package_content_digest=selected.snapshot.root_ref.artifact_digest,
                        python_distributions=(),
                    )
                    if plugin_id in external_data_plugin_ids
                    else _host_distribution_lock(
                        policy, plugin_id, selected.snapshot.root_ref.artifact_digest
                    )
                )
                manifest = selected.verified_manifest()
                root = handle.root
                source = PluginSource(path=root)
                package = PublishedPluginPackage(
                    root=root,
                    package_root=root,
                    manifest=PluginManifest(
                        name=manifest.name,
                        root=root,
                        version=manifest.version,
                        enabled=True,
                        package_root=root,
                        metadata=manifest.metadata,
                    ),
                    source=source,
                    manifest_path=root / "plugin.json",
                    manifest_digest=manifest.manifest_digest,
                    package_root_relative=Path("."),
                    contribution_index=manifest.contribution_index,
                    content_digest=handle.content_digest,
                    revision_handle=handle,
                    dependency_lock=lock,
                )
                binding = PluginSourceBinding(
                    source=str(root.resolve()),
                    source_identity=selected.snapshot.package_revision.package_source_identity,
                    source_kind="local",
                    plugin_id=plugin_id,
                    manifest_digest=manifest.manifest_digest,
                    content_digest=handle.content_digest,
                    revision=handle.content_digest,
                    revision_kind="content_sha256",
                    dependency_lock=lock,
                )
                packages.append(package)
                bindings.append(binding)
                plugins.append(
                    InstalledPlugin(
                        manifest=package.manifest,
                        source=source,
                        enabled=True,
                        resolved_package=package,
                    )
                )
            except BaseException:
                handle.close()
                raise
        return PluginRuntimeResolution(
            packages=tuple(packages), plugins=tuple(plugins), bindings=tuple(bindings)
        )
    except BaseException:
        for package in packages:
            package.revision_handle.close()
        raise


def capture_data_only_base_contributions(
    selected: PackageProductSelectedPluginManifestV1,
    *,
    installation_key: PluginInstallationKeyV1,
    product_id: str,
    plugin_id: str,
    trust_class: str,
    require_requested_base: Callable[[], None],
    untrusted: Callable[[], Exception],
    mismatch: Callable[[], Exception],
) -> tuple[PluginSourceTrustSnapshotV1, tuple[PluginContributionReservation, ...]]:
    """Admit one exact data-only base using the Product's selection policy."""
    manifest = selected.verified_manifest()
    trust = selected.source_trust_snapshot
    if not isinstance(trust, PluginSourceTrustSnapshotV1):
        raise untrusted()
    require_requested_base()
    snapshot = selected.snapshot
    if (
        manifest.name != plugin_id
        or snapshot.installation_key != installation_key
        or snapshot.installation_key.product_id != product_id
        or snapshot.instance_revision_ref.plugin_id != plugin_id
        or trust.plugin_id != plugin_id
        or trust.package_source_identity != snapshot.package_revision.package_source_identity
        or trust.source_trust_class != trust_class
        or not trust.trusted
        or any(
            item.contribution_execution_model != "data_only"
            for item in manifest.contribution_index.items
        )
    ):
        raise mismatch()
    pairs = selected._data_only_declaration_pairs(manifest)
    return trust, tuple(reservation for reservation, _ in pairs)


def _validate_builtin_selection(
    policy: ProductSelectedRevisionPolicy,
    selected: PackageProductSelectedPluginManifestV1,
    plugin_id: str,
) -> None:
    manifest = selected.verified_manifest()
    trust = selected.source_trust_snapshot

    def identity_matches(expected_root: Callable[[], str]) -> bool:
        return not (
            selected.snapshot.installation_key.product_id != policy.product_id
            or manifest.name != plugin_id
            or manifest.version != policy.plugin_version
            or not manifest.enabled
            or manifest.root_relative_path.as_posix() != expected_root()
            or manifest.package_root_relative_path != PurePosixPath(".")
            or trust is None
            or trust.source_trust_class != policy.source_trust_class
        )

    if plugin_id == policy.base_plugin_id:
        if not identity_matches(
            lambda: policy.base_root_relative
        ) or not policy.matches_wheel_digest(
            plugin_id, selected.snapshot.root_ref.artifact_digest
        ):
            raise ValueError(
                f"{policy.product_label} Product base selection is not first-party"
            )
        selected.verified_data_only_declarations()
        return
    spec = policy.capability_spec(plugin_id)
    reservations = {
        item.contribution_id: item for item in manifest.contribution_index.items
    }
    provider = reservations.get(spec.provider_contribution_id)
    tool = reservations.get(spec.tool_contribution_id)
    if (
        not identity_matches(lambda: _capability_root(policy, plugin_id).name)
        or (
            set(reservations)
            != {spec.provider_contribution_id, spec.tool_contribution_id}
        )
        or (provider is None)
        or (provider.kind != "capability_provider")
        or (provider.declaration_source.kind != "in_process")
        or (provider.declaration_source.entrypoint != policy.definition_entrypoint())
        or (provider.requested_authorities != spec.requested_authorities)
        or (tool is None)
        or (tool.kind != "tool_pack")
        or (tool.declaration_source.kind != "document")
        or not policy.matches_wheel_digest(
            plugin_id, selected.snapshot.root_ref.artifact_digest
        )
    ):
        raise ValueError(
            f"{policy.product_label} Product Capability selection is not first-party"
        )


def fingerprint_external_data_selection(
    external: tuple[PackageProductSelectedPluginManifestV1, ...],
) -> str:
    """Fingerprint the exact installed source revisions in their admitted order."""
    return sha256(
        canonical_json_bytes(
            [
                {
                    "pluginId": item.manifest.name,
                    "committedSetId": item.snapshot.committed_record.committed_set.set_id,
                    "instanceRevision": item.snapshot.instance_revision_ref.to_dict(),
                }
                for item in external
            ]
        )
    ).hexdigest()


def capture_external_data_declaration(
    selected: PackageProductSelectedPluginManifestV1,
    *,
    trust_classes: frozenset[str],
    resource_owners: frozenset[str],
    permits_owner: Callable[[str, str], bool],
    invalid: str,
    expected_selection: tuple[str, str] | None = None,
    standalone: bool = False,
) -> tuple[PluginContributionReservation, PluginDeclaration]:
    """Read the single declaration allowed by the Product's data Source policy."""
    manifest = selected.verified_manifest() if expected_selection is not None else None
    trust = selected.source_trust_snapshot
    pairs = selected.verified_data_only_declarations()
    if (
        (
            expected_selection is not None
            and (
                selected.snapshot.installation_key.product_id != expected_selection[0]
                or manifest is None
                or manifest.name != expected_selection[1]
            )
        )
        or trust is None
        or (standalone and not isinstance(trust, PluginSourceTrustSnapshotV1))
        or not trust.trusted
        or (expected_selection is not None and trust.plugin_id != expected_selection[1])
        or not admits_single_data_resource(
            pairs,
            trust.source_trust_class,
            trust_classes=trust_classes,
            resource_owners=resource_owners,
            permits_owner=permits_owner,
        )
        or (
            standalone
            and (
                selected.snapshot.installation_key.plugin_id != selected.manifest.name
                or selected.snapshot.instance_revision_ref.plugin_id != selected.manifest.name
            )
        )
    ):
        raise ValueError(invalid)
    (declaration,) = pairs
    return declaration


def select_external_resource_owners(
    selected: tuple[PackageProductSelectedPluginManifestV1, ...],
    *,
    trust_classes: frozenset[str],
    permits_owner: Callable[[str, str], bool],
    base_owner_ids: Iterable[str],
    base_trust_classes: tuple[str, ...],
) -> tuple[set[str], dict[str, tuple[str, ...]]]:
    """Collect the external Resource selections and trust of their shared owners."""
    selected_ids: set[str] = set()
    trust_by_owner: dict[str, set[str]] = {}
    for item in selected:
        trust = item.source_trust_snapshot
        if trust is None or trust.source_trust_class not in trust_classes:
            continue
        owners = tuple(
            reservation.owner
            for reservation, _ in item.verified_data_only_declarations()
        )
        if not all(permits_owner(trust.source_trust_class, owner) for owner in owners):
            continue
        selected_ids.add(item.manifest.name)
        for owner in owners:
            trust_by_owner.setdefault(owner, set()).add(trust.source_trust_class)
    for owner in base_owner_ids:
        if owner in trust_by_owner:
            trust_by_owner[owner].update(base_trust_classes)
    return selected_ids, {
        owner: tuple(sorted(classes)) for owner, classes in trust_by_owner.items()
    }


def _host_distribution_lock(
    policy: ProductSelectedRevisionPolicy, plugin_id: str, content_digest: str
) -> PluginDependencyClosureLock:
    if plugin_id == policy.base_plugin_id:
        return PluginDependencyClosureLock(
            package_content_digest=content_digest, python_distributions=()
        )
    _spec = policy.capability_spec(plugin_id)
    try:
        evidence = policy.distribution_resolver().resolve(
            policy.distribution_name,
            required_paths=(_capability_root(policy, plugin_id) / "definition.py",),
        )
    except InstalledPythonDistributionEvidenceError as exc:
        raise ValueError(
            f"{policy.product_label} Product Capability host distribution is unavailable"
        ) from exc
    return PluginDependencyClosureLock(
        package_content_digest=content_digest,
        python_distributions=(
            PluginPythonDistributionLock(
                name=evidence.distribution.name, version=evidence.distribution.version
            ),
        ),
    )


def validate_preparation_lineage(
    runtime: PluginRuntimeResolution,
    selected: tuple[PackageProductSelectedPluginManifestV1, ...],
    *,
    label: str,
) -> None:
    if len(runtime.packages) != len(selected):
        raise ValueError(f"{label} selection is incomplete")
    for package, binding, item in zip(
        runtime.packages, runtime.bindings, selected, strict=True
    ):
        verified = item.verified_manifest()
        if (
            package.manifest.name != verified.name
            or package.manifest.version != verified.version
            or package.manifest.metadata != verified.metadata
            or (package.manifest_digest != verified.manifest_digest)
            or (package.contribution_index != verified.contribution_index)
            or (not package.manifest.enabled)
            or (not package.source.enabled)
            or (package.content_digest != item.snapshot.root_ref.artifact_digest)
            or (
                binding.source_identity
                != item.snapshot.package_revision.package_source_identity
            )
            or (item.source_trust_snapshot is None)
        ):
            raise ValueError(f"{label} revision changed")
        package.revision_handle.verify()


@dataclass(slots=True)
class SelectedProductPreparationScope:
    """Retain the original runtime across second capture and domain preparation.

    Successful work transfers the runtime to its nominal result. Any failure
    after a completed open closes it, with the original close-error priority.
    A class context also preserves StopIteration from acquisition/validation.
    """

    product_runtime: PackageProductRuntimeBindingV1
    open_runtime: Callable[[], PluginRuntimeResolution]
    plugin_ids: tuple[str, ...] | None
    label: str
    _runtime: PluginRuntimeResolution = field(init=False, repr=False)

    def __enter__(
        self,
    ) -> tuple[
        PluginRuntimeResolution, tuple[PackageProductSelectedPluginManifestV1, ...]
    ]:
        self._runtime = self.open_runtime()
        try:
            plugin_ids = (
                self.plugin_ids
                if self.plugin_ids is not None
                else (item.manifest.name for item in self._runtime.packages)
            )
            selected = capture_selected_manifests(
                self.product_runtime.capture_selected_plugin_manifest_for, plugin_ids,
            )
            validate_preparation_lineage(self._runtime, selected, label=self.label)
        except BaseException:
            self._runtime.close()
            raise
        return self._runtime, selected

    def __exit__(
        self,
        error_type: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if error_type is not None:
            self._runtime.close()


def selected_runtime_recheck(runtime: PluginRuntimeResolution) -> Callable[[], None]:
    """Keep only this runtime and read its current packages on every recheck."""

    def recheck_selected_revisions() -> None:
        for package in runtime.packages:
            package.revision_handle.verify()

    return recheck_selected_revisions


ProductAdmissionFailure = Callable[[tuple[str, ...]], Exception]


def observe_requested_plugins(
    runtime: PackageProductRuntimeBindingV1,
    requests: tuple[tuple[str, bool], ...],
    admission_failure: ProductAdmissionFailure,
) -> tuple[list[str], tuple[PackageProductPluginDesiredSelectionV1, ...]]:
    enabled: list[str] = []
    observed: list[PackageProductPluginDesiredSelectionV1] = []
    for plugin_id, requested in requests:
        if not requested:
            continue
        selection = runtime.capture_plugin_desired_selection_for(plugin_id)
        observed.append(selection)
        if selection.desired_state == "absent" and not selection.recorded:
            raise admission_failure(("product_requested_capability_not_installed",))
        if selection.desired_state == "installed_enabled":
            enabled.append(plugin_id)
    return enabled, tuple(observed)


def require_current_manifests(
    runtime: PackageProductRuntimeBindingV1,
    manifests: tuple[PackageProductSelectedPluginManifestV1, ...],
    reason: str = "",
    admission_failure: ProductAdmissionFailure | None = None,
) -> None:
    try:
        for manifest in manifests:
            runtime.assert_selected_plugin_manifest_current(manifest)
    except (
        PackageProductRuntimeActivationError,
        PackageProductRuntimeReadError,
    ) as exc:
        if admission_failure is None:
            raise
        raise admission_failure((reason,)) from exc


def capture_catalog_base_selection(
    runtime: PackageProductRuntimeBindingV1,
    plugin_id: str,
    admission_failure: ProductAdmissionFailure,
) -> PackageProductPluginDesiredSelectionV1 | None:
    """Distinguish a recorded disabled base from a missing installation."""
    selection = runtime.capture_plugin_desired_selection_for(plugin_id)
    if selection.desired_state == "installed_disabled" or (
        selection.desired_state == "absent" and selection.recorded
    ):
        return selection
    if selection.desired_state != "installed_enabled":
        raise admission_failure(("product_requested_base_not_installed",))
    return None


@dataclass(frozen=True, slots=True)
class ProductCatalogSelection:
    """Exact Package Store evidence retained from Catalog preparation to refresh."""

    runtime: PackageProductRuntimeBindingV1 | None = None
    capability_selections: tuple[PackageProductPluginDesiredSelectionV1, ...] = ()
    disabled_base: PackageProductPluginDesiredSelectionV1 | None = None
    base: PackageProductSelectedPluginManifestV1 | None = None
    capabilities: tuple[PackageProductSelectedPluginManifestV1, ...] = ()
    external: tuple[PackageProductSelectedPluginManifestV1, ...] = ()

    @property
    def desired(self) -> tuple[PackageProductPluginDesiredSelectionV1, ...]:
        if self.disabled_base is None:
            return self.capability_selections
        return (self.disabled_base, *self.capability_selections)

    def capture_capabilities_without_base(self) -> tuple[PackageProductSelectedPluginManifestV1, ...]:
        if self.base is not None or self.runtime is None:
            return ()
        return capture_selected_manifests(
            self.runtime.capture_selected_plugin_manifest_for,
            (
                selection.installation_key.plugin_id
                for selection in self.capability_selections
                if selection.desired_state == "installed_enabled"
            ),
        )

    def require_current(
        self,
        *,
        product_label: str,
        refresh_failure: ProductAdmissionFailure | None = None,
    ) -> None:
        """Recheck the pinned startup evidence and refresh-specific Store membership."""

        def require_runtime(role: str) -> PackageProductRuntimeBindingV1:
            if self.runtime is None:
                raise RuntimeError(
                    f"{product_label} Product {role} runtime is unavailable"
                )
            return self.runtime

        if self.capability_selections:
            owner = require_runtime("Capability")
            try:
                for selection in self.capability_selections:
                    owner.assert_plugin_desired_selection_current(selection)
            except (
                PackageProductRuntimeActivationError,
                PackageProductRuntimeReadError,
            ) as exc:
                if refresh_failure is None:
                    raise
                raise refresh_failure(
                    ("product_capability_selection_refresh_requires_restart",)
                ) from exc
        if self.disabled_base is not None:
            owner = require_runtime("disabled-base")
            try:
                owner.assert_plugin_desired_selection_current(self.disabled_base)
                if refresh_failure is not None:
                    current_ids = owner.selected_external_data_plugin_ids()
                    if current_ids != tuple(
                        item.manifest.name for item in self.external
                    ):
                        raise RuntimeError("Product external data selection changed")
                require_current_manifests(owner, self.external)
            except RuntimeError as exc:
                if refresh_failure is None:
                    raise
                raise refresh_failure(
                    ("product_disabled_base_refresh_requires_restart",)
                ) from exc
        if self.base is not None and refresh_failure is not None:
            owner = require_runtime("base")
            for manifests, reason in (
                ((self.base,), "product_selected_base_refresh_requires_restart"),
                (
                    self.capabilities,
                    "product_selected_capability_refresh_requires_restart",
                ),
                (self.external, "product_selected_resource_refresh_requires_restart"),
            ):
                require_current_manifests(owner, manifests, reason, refresh_failure)


SelectionPhase = Literal[
    "worker", "desired", "base", "capability", "selected", "deferred"
]
SelectionError = PackageProductRuntimeActivationError | PackageProductRuntimeReadError
SelectionFailure = Callable[
    [SelectionPhase, SelectionError, PackageProductSelectedPluginManifestV1 | None],
    BaseException,
]


@contextmanager
def translate_selection_failure(
    failure: SelectionFailure,
    phase: SelectionPhase,
    selected: PackageProductSelectedPluginManifestV1 | None = None,
) -> Iterator[None]:
    try:
        yield
    except (
        PackageProductRuntimeActivationError,
        PackageProductRuntimeReadError,
    ) as exc:
        raise failure(phase, exc, selected) from exc


@dataclass(frozen=True, slots=True)
class ProductSessionSelection:
    """Package facts pinned by a Session across construction, execution and receipt creation."""

    runtime: PackageProductRuntimeBindingV1 | None
    desired: tuple[PackageProductPluginDesiredSelectionV1, ...]
    base: PackageProductSelectedPluginManifestV1 | None
    capabilities: tuple[PackageProductSelectedPluginManifestV1, ...]
    external: tuple[PackageProductSelectedPluginManifestV1, ...]
    worker: PackageProductSelectedPluginManifestV1 | None

    def manifests(
        self, *, include_worker: bool = True
    ) -> tuple[PackageProductSelectedPluginManifestV1, ...]:
        return (
            *((self.base,) if self.base is not None else ()),
            *self.capabilities,
            *self.external,
            *((self.worker,) if include_worker and self.worker is not None else ()),
        )

    def require_current(
        self, failure: SelectionFailure, *, check_desired: bool
    ) -> None:
        runtime = self.runtime
        if runtime is None:
            return
        if self.worker is not None:
            with translate_selection_failure(failure, "worker"):
                runtime.assert_selected_plugin_manifest_current(self.worker)
        if check_desired:
            for selection in self.desired:
                with translate_selection_failure(failure, "desired"):
                    runtime.assert_plugin_desired_selection_current(selection)
        if self.base is not None:
            with translate_selection_failure(failure, "base"):
                runtime.assert_selected_plugin_manifest_current(self.base)
            for manifest in self.capabilities:
                with translate_selection_failure(failure, "capability", manifest):
                    runtime.assert_selected_plugin_manifest_current(manifest)
        else:
            for manifest in (*self.capabilities, *self.external):
                with translate_selection_failure(failure, "selected"):
                    runtime.assert_selected_plugin_manifest_current(manifest)

    def require_prepared_inventory(
        self, packages: tuple[PublishedPluginPackage, ...], *, product_label: str
    ) -> None:
        """Check the composition inventory before a Session can use it."""
        selected = (
            self.manifests(include_worker=False)
            if self.base is not None
            else self.capabilities
        )
        inventory_changed = (
            tuple(package.manifest.name for package in packages)
            != tuple(sorted(item.manifest.name for item in selected))
            if self.base is not None
            else len(packages) != len(selected)
        )
        if inventory_changed or {
            package.manifest.name: package.content_digest for package in packages
        } != {
            item.manifest.name: item.snapshot.root_ref.artifact_digest
            for item in selected
        }:
            raise ValueError(f"{product_label} Product Session packages changed")


def _capture_composition_manifest(
    capture: Callable[..., PackageProductSelectedPluginManifestV1], plugin_id: str,
) -> PackageProductSelectedPluginManifestV1:
    return capture(
        plugin_id, max_files=_COMPOSITION_MANIFEST_MAX_FILES,
        max_total_bytes=_COMPOSITION_MANIFEST_MAX_BYTES,
    )


def capture_selected_manifests(
    capture: Callable[..., PackageProductSelectedPluginManifestV1],
    plugin_ids: Iterable[str],
) -> tuple[PackageProductSelectedPluginManifestV1, ...]:
    return tuple(_capture_composition_manifest(capture, plugin_id) for plugin_id in plugin_ids)


class CatalogBaseContributionOptions(TypedDict, total=False):
    include_tool_contribution: bool
    include_tool_claim_prompt: bool
    include_skill_contribution: bool
    include_command_contribution: bool


_CatalogCompositionContra = TypeVar("_CatalogCompositionContra", contravariant=True)
_CatalogCompositionT = TypeVar("_CatalogCompositionT")
_CatalogDataCo = TypeVar("_CatalogDataCo", covariant=True)
_CatalogDataT = TypeVar("_CatalogDataT")
_CatalogBaseT = TypeVar("_CatalogBaseT")
_CatalogBaseCo = TypeVar("_CatalogBaseCo", covariant=True)


class CatalogBaseCompiler(Protocol[_CatalogCompositionContra, _CatalogBaseCo]):
    def __call__(
        self, selected: PackageProductSelectedPluginManifestV1,
        composition: _CatalogCompositionContra, /, *,
        installation_key: PluginInstallationKeyV1, evaluated_at: int,
        session_id: str, host_environment: HostEnvironment,
        **contributions: Unpack[CatalogBaseContributionOptions],
    ) -> _CatalogBaseCo: ...


class CatalogStandaloneDataCompiler(Protocol[_CatalogCompositionContra, _CatalogDataCo]):
    def __call__(
        self, selected: tuple[PackageProductSelectedPluginManifestV1, ...], /, *,
        composition_set: _CatalogCompositionContra, evaluated_at: int, session_id: str,
    ) -> _CatalogDataCo: ...


class CatalogBaseDataExtender(Protocol[_CatalogBaseT]):
    def __call__(
        self, base: _CatalogBaseT, selected: tuple[PackageProductSelectedPluginManifestV1, ...],
        /, *, evaluated_at: int,
    ) -> _CatalogBaseT: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class FencedResourceCompilers(Generic[_CatalogCompositionT, _CatalogBaseT, _CatalogDataT]):
    """One Product binding used by the live Catalog and its read-only projection."""

    compile_base: CatalogBaseCompiler[_CatalogCompositionT, _CatalogBaseT]
    compile_standalone_data: CatalogStandaloneDataCompiler[_CatalogCompositionT, _CatalogDataT]
    extend_base_data: CatalogBaseDataExtender[_CatalogBaseT]


@dataclass(frozen=True, slots=True)
class FencedSelectedResourceInputs:
    """Compile one detached or live Catalog from its caller's selected revisions."""

    capture_manifest: Callable[..., PackageProductSelectedPluginManifestV1]
    read_session_id: Callable[[], str]
    read_time: Callable[[], int]
    read_host: Callable[[], HostEnvironment]

    def compile_base(
        self,
        base_plugin_id: str,
        composition: _CatalogCompositionT,
        *,
        compiler: CatalogBaseCompiler[_CatalogCompositionT, _CatalogBaseT],
        **contributions: Unpack[CatalogBaseContributionOptions],
    ) -> tuple[_CatalogBaseT, int]:
        selected = _capture_composition_manifest(self.capture_manifest, base_plugin_id)
        evaluated_at = self.read_time()
        base = compiler(
            selected, composition,
            installation_key=selected.snapshot.installation_key,
            evaluated_at=evaluated_at,
            session_id=self.read_session_id(),
            host_environment=self.read_host(),
            **contributions,
        )
        return base, evaluated_at

    def compile_standalone(
        self, plugin_ids: tuple[str, ...], *, composition: _CatalogCompositionT,
        compile_data: CatalogStandaloneDataCompiler[_CatalogCompositionT, _CatalogDataT],
    ) -> _CatalogDataT:
        return compile_data(
            capture_selected_manifests(self.capture_manifest, plugin_ids),
            composition_set=composition, evaluated_at=self.read_time(), session_id=self.read_session_id(),
        )

    def extend_base(
        self, base: _CatalogBaseT, plugin_ids: tuple[str, ...], *,
        evaluated_at: int, compile_data: CatalogBaseDataExtender[_CatalogBaseT],
    ) -> _CatalogBaseT:
        return compile_data(
            base, capture_selected_manifests(self.capture_manifest, plugin_ids),
            evaluated_at=evaluated_at,
        )


def capture_enabled_plugin_recheck(
    runtime: PackageProductRuntimeBindingV1,
    plugin_id: str,
    *,
    admission_failure: ProductAdmissionFailure,
) -> Callable[[], None]:
    """Retain the exact enabled selection and immutable manifest for rebinding."""
    selection = runtime.capture_plugin_desired_selection_for(plugin_id)
    if selection.desired_state != "installed_enabled":
        raise admission_failure(("product_requested_capability_not_installed",))
    manifest = _capture_composition_manifest(runtime.capture_selected_plugin_manifest_for, plugin_id)

    def require_current() -> None:
        runtime.assert_plugin_desired_selection_current(selection)
        runtime.assert_selected_plugin_manifest_current(manifest)

    return require_current
