"""Catalog source for immutable Resources selected by a Package Product owner."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from hashlib import sha256
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Generic, Literal, NoReturn, Protocol, Self, TypeVar

from loushang.harness.capabilities.contribution_admission import (
    OwnerContributionAdmissionRecord,
    OwnerContributionAuthority,
    ResourceContributionSpec,
)
from loushang.harness.resources._catalog_package_source import (
    PackageResourceDiscoveryRequest,
)
from loushang.harness.resources._catalog_projection import (
    ResourceProjectionDescriptorBinding,
    build_resource_projection_binding,
)
from loushang.harness.resources._catalog_records import (
    ResourceBodyRead,
    ResourceCandidateSummary,
    ResourceIdentity,
    ResourceInvocationPolicy,
    ResourceLoadHandle,
    ResourceSourceGenerationRef,
    ResourceSourceSnapshot,
    VerifiedPluginResourceOrigin,
    build_candidate_summary,
    build_source_snapshot,
    fingerprint_catalog_value,
)
from loushang.harness.resources._catalog_source_contracts import (
    ResourceDiscoveryRequest,
)
from loushang.harness.resources._resource_item_projection import project_catalog_item
from loushang.harness.resources.types import (
    PromptFragmentDescriptor,
    RevisionResourceRef,
    SkillDescriptor,
    ThemeDescriptor,
)

if TYPE_CHECKING:
    from loushang.harness.capabilities.consumer_requirements import (
        ProductCompositionCompilation,
    )
    from loushang.harness.package_product.product_local_wheel_runtime import (
        PackageProductSelectedPluginManifestV1,
    )
    from loushang.harness.resources.plugins.selection import PluginSelectionPlanV2


class ProductSnapshotResourceSourceError(RuntimeError):
    def __init__(self, *, code: str, reason: str) -> None:
        self.code = code
        self.reason = reason
        super().__init__(f"{code}: {reason}")


@dataclass(frozen=True, slots=True)
class ProductSelectedResourceInput:
    """One owner admission paired with bytes from its selected Store capture."""

    admission: OwnerContributionAdmissionRecord
    selected_manifest: PackageProductSelectedPluginManifestV1 = field(
        repr=False, compare=False
    )
    relative_path: str
    source_root_order: int = 0
    _body: bytes = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        # Selected Store evidence is only constructed after Package selection;
        # importing its runtime for an empty Catalog would load Wheel ownership.
        from loushang.harness.package_product.product_local_wheel_runtime import (
            PackageProductSelectedPluginManifestV1,
        )

        if not isinstance(self.admission, OwnerContributionAdmissionRecord):
            raise TypeError("Product Resource requires an owner admission")
        resource = self.admission.candidate.contribution
        if (
            self.admission.contribution_kind != "resource_item"
            or not isinstance(resource, ResourceContributionSpec)
            or resource.resource_kind not in {"prompt", "skill", "theme"}
            or resource.managed_skill_actions
        ):
            raise ValueError("Product Resource must be a supported data-only admission")
        if self.admission.owner_id != f"resources.{resource.resource_kind}":
            raise ValueError("Product Resource admission owner is invalid")
        if not isinstance(self.selected_manifest, PackageProductSelectedPluginManifestV1):
            raise TypeError("Product Resource requires a selected Store manifest")
        manifest = self.selected_manifest.verified_manifest()
        snapshot = self.selected_manifest.snapshot
        candidate = self.admission.candidate
        if (
            self.admission.product_id != snapshot.installation_key.product_id
            or self.admission.plugin_id != manifest.name
            or candidate.instance_revision_ref != snapshot.instance_revision_ref
            or candidate.package_content_digest
            != snapshot.package_revision.package_content_digest
            or candidate.dependency_lock_digest
            != snapshot.package_revision.dependency_lock_digest
            or candidate.package_source_identity
            != snapshot.package_revision.package_source_identity
        ):
            raise ValueError("Product Resource admission changed selected Store identity")
        expected_path = (
            f"{resource.locator}/SKILL.md"
            if resource.locator_kind == "directory"
            and resource.resource_kind == "skill"
            else resource.locator
        )
        if self.relative_path != expected_path:
            raise ValueError("Product Resource path changed the admitted locator")
        body = _captured_store_body(
            dict(snapshot.files), manifest.root_relative_path.as_posix(), self.relative_path
        )
        if body is None:
            raise ValueError("Product Resource body is absent from selected Store bytes")
        object.__setattr__(self, "_body", body)
        if type(self.source_root_order) is not int or self.source_root_order < 0:
            raise ValueError("Product Resource root order must be non-negative")

    @property
    def body(self) -> bytes:
        return self._body

    def policy_payload(self) -> dict[str, object]:
        return {
            "admissionFingerprint": self.admission.fingerprint,
            "bodyDigest": sha256(self.body).hexdigest(),
            "bodyLength": len(self.body),
            "relativePath": self.relative_path,
            "sourceRootOrder": self.source_root_order,
        }



def _captured_store_body(
    members: Mapping[str, bytes], root: str, relative_path: str
) -> bytes | None:
    captured_path = relative_path if root == "." else f"{root}/{relative_path}"
    return members.get(captured_path)


_CapturedBodyT = TypeVar("_CapturedBodyT", bound="_CapturedProductResourceBody")


def capture_selected_resource_bodies(
    admissions: tuple[OwnerContributionAdmissionRecord, ...],
    selected: tuple[PackageProductSelectedPluginManifestV1, ...],
    *,
    reject: Callable[[Literal["store_provenance", "unsupported_directory", "missing_body"]], Exception],
    record_type: Callable[..., _CapturedBodyT],
) -> Iterator[_CapturedBodyT]:
    """Capture each admitted Resource and bind its immutable content digest."""
    by_id = {item.manifest.name: item for item in selected}
    for admission in admissions:
        candidate = admission.candidate
        resource = candidate.contribution
        selected_root = by_id[admission.plugin_id]
        snapshot = selected_root.snapshot
        members = dict(snapshot.files)
        root = selected_root.manifest.root_relative_path.as_posix()
        if (
            not isinstance(resource, ResourceContributionSpec)
            or candidate.package_content_digest
            != snapshot.package_revision.package_content_digest
            or candidate.instance_revision_ref != snapshot.instance_revision_ref
        ):
            raise reject("store_provenance")
        locator = resource.locator
        if resource.locator_kind == "directory":
            if resource.resource_kind != "skill":
                raise reject("unsupported_directory")
            locator = f"{locator}/SKILL.md"
        body = _captured_store_body(members, root, locator)
        if body is None:
            raise reject("missing_body")
        yield record_type(
            admission_fingerprint=admission.fingerprint,
            contribution_id=candidate.contribution_id,
            logical_path=locator,
            content_digest=sha256(body).hexdigest(),
            body=body,
        )


class _CapturedProductResourceBody(Protocol):
    @property
    def admission_fingerprint(self) -> str: ...

    @property
    def contribution_id(self) -> str: ...

    @property
    def logical_path(self) -> str: ...

    @property
    def body(self) -> bytes: ...


@dataclass(frozen=True, slots=True)
class CapturedProductResourceBody:
    """Immutable content bound to one selected Store admission."""

    admission_fingerprint: str
    contribution_id: str
    logical_path: str
    content_digest: str
    body: bytes = field(repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.body, bytes):
            raise TypeError("Product Resource body must be immutable bytes")
        if sha256(self.body).hexdigest() != self.content_digest:
            raise ValueError("Product Resource body changed captured bytes")

    @classmethod
    def capture(
        cls,
        selected: PackageProductSelectedPluginManifestV1 | None,
        compilation: ProductCompositionCompilation,
        *,
        external_selected: tuple[PackageProductSelectedPluginManifestV1, ...] = (),
        reject: Callable[[Literal["store_provenance", "unsupported_directory", "missing_body"]], Exception],
    ) -> tuple[Self, ...]:
        """Capture admitted bytes from the base and external selections in order."""
        manifests = ((selected,) if selected is not None else ()) + external_selected
        return tuple(capture_selected_resource_bodies(
            compilation.resource_admissions, manifests, reject=reject, record_type=cls,
        ))


class _ResourceOwnerBinding(Protocol):
    @property
    def authority(self) -> OwnerContributionAuthority: ...


class SelectedResourceCompilation(Generic[_CapturedBodyT]):
    """Project the exact Store selections and captured bytes admitted to the catalog."""

    __slots__ = ()
    product_composition: ProductCompositionCompilation
    resource_bodies: tuple[_CapturedBodyT, ...]

    def _resource_manifests(self) -> tuple[PackageProductSelectedPluginManifestV1, ...]:
        raise NotImplementedError

    def product_resource_inputs(self) -> tuple[ProductSelectedResourceInput, ...]:
        return project_selected_resource_inputs(
            self.product_composition.resource_admissions, self._resource_manifests(),
            self.resource_bodies,
        )


class SelectedBaseResourceCompilation(SelectedResourceCompilation[_CapturedBodyT]):
    """Verify a base Plugin's complete Store selection before exposing any captured body."""

    __slots__ = ()
    plan: PluginSelectionPlanV2
    owner_bindings: tuple[_ResourceOwnerBinding, ...]
    selected_manifest: PackageProductSelectedPluginManifestV1
    selected_capability_manifests: tuple[PackageProductSelectedPluginManifestV1, ...]
    selected_external_data_manifests: tuple[PackageProductSelectedPluginManifestV1, ...]
    _base_plugin_id: str
    _authority_changed: str
    _maximum_body_bytes: int
    _unavailable_body: Callable[[], Exception]

    def _resource_manifests(self) -> tuple[PackageProductSelectedPluginManifestV1, ...]:
        return (self.selected_manifest, *self.selected_external_data_manifests)

    def __post_init__(self) -> None:
        validate_product_resource_compilation(
            self.plan, self.product_composition,
            (binding.authority for binding in self.owner_bindings),
            base_plugin_id=self._base_plugin_id, selected_base=self.selected_manifest,
            selected_capabilities=self.selected_capability_manifests,
            selected_resources=self.selected_external_data_manifests,
            bodies=self.resource_bodies, changed_authority=self._authority_changed,
        )

    def read_resource_body(self, admission_fingerprint: str, *, max_bytes: int) -> bytes:
        return read_captured_resource_body(
            self.resource_bodies, admission_fingerprint, max_bytes=max_bytes,
            maximum_bytes=self._maximum_body_bytes, unavailable=self._unavailable_body,
        )


def read_captured_resource_body(
    bodies: Iterable[_CapturedProductResourceBody], admission_fingerprint: str,
    *, max_bytes: int, maximum_bytes: int, unavailable: Callable[[], Exception],
) -> bytes:
    if type(max_bytes) is not int or not 0 <= max_bytes <= maximum_bytes:
        raise ValueError("Product Resource read budget is invalid")
    for item in bodies:
        if item.admission_fingerprint == admission_fingerprint:
            if len(item.body) > max_bytes:
                break
            return item.body
    raise unavailable()


def validate_product_resource_compilation(
    plan: PluginSelectionPlanV2,
    composition: ProductCompositionCompilation,
    authorities: Iterable[OwnerContributionAuthority],
    *,
    base_plugin_id: str,
    selected_base: PackageProductSelectedPluginManifestV1,
    selected_capabilities: tuple[PackageProductSelectedPluginManifestV1, ...],
    selected_resources: tuple[PackageProductSelectedPluginManifestV1, ...],
    bodies: tuple[_CapturedProductResourceBody, ...],
    changed_authority: str,
) -> None:
    """Join the compiled Catalog proof to its exact plan and selected Store."""
    context = composition.authority_context
    if (
        plan.context.product_id != context.product_id
        or plan.context.scope_id != context.scope_id
        or plan.context.policy_revision != context.product_policy_revision
        or tuple(owner.snapshot() for owner in authorities) != context.owner_snapshots
    ):
        raise ValueError(changed_authority)
    expected = {
        item.fingerprint: item.contribution_id
        for item in composition.resource_admissions
    }
    actual = {item.admission_fingerprint: item.contribution_id for item in bodies}
    if actual != expected or len(actual) != len(bodies):
        raise ValueError("Product Resource bodies changed owner admissions")
    selected_additions = (*selected_capabilities, *selected_resources)
    selected_ids = sorted(item.verified_manifest().name for item in selected_additions)
    if selected_ids != [
        plugin_id for plugin_id in plan.selected_plugin_ids if plugin_id != base_plugin_id
    ]:
        raise ValueError("Product manifests changed the selected plan")
    instance_refs = plan.context.instance_revisions_by_plugin()
    trust = {item.plugin_id: item for item in plan.source_trust_snapshots}
    if any(
        item.snapshot.instance_revision_ref != instance_refs.get(item.manifest.name)
        or item.source_trust_snapshot != trust.get(item.manifest.name)
        for item in selected_additions
    ):
        raise ValueError("Product manifests changed B selection facts")
    project_selected_resource_inputs(
        composition.resource_admissions,
        (selected_base, *selected_resources),
        bodies,
        verify_bodies=True,
    )


def project_selected_resource_inputs(
    admissions: tuple[OwnerContributionAdmissionRecord, ...],
    selected: tuple[PackageProductSelectedPluginManifestV1, ...],
    bodies: tuple[_CapturedProductResourceBody, ...],
    *,
    verify_bodies: bool = False,
) -> tuple[ProductSelectedResourceInput, ...]:
    """Bind each admitted Resource to the current proof of its captured bytes."""
    by_admission = {item.admission_fingerprint: item for item in bodies}
    if len(by_admission) != len(bodies):
        raise ValueError("Product data Resource body identity is duplicated")
    by_id = {item.manifest.name: item for item in selected}
    inputs = []
    for admission in admissions:
        manifest = by_id[admission.plugin_id]
        compiled = by_admission[admission.fingerprint]
        item = ProductSelectedResourceInput(
            admission=admission,
            selected_manifest=manifest,
            relative_path=compiled.logical_path,
        )
        if verify_bodies and item.body != compiled.body:
            raise ValueError("Product Resource body changed selected Store bytes")
        inputs.append(item)
    return tuple(inputs)


def product_snapshot_source_policy_fingerprint(
    *, product_id: str, resources: tuple[ProductSelectedResourceInput, ...]
) -> str:
    return fingerprint_catalog_value(
        "loushang.product-snapshot-resource-source-policy/v1",
        {
            "productId": product_id,
            "resources": [
                item.policy_payload()
                for item in sorted(
                    resources, key=lambda value: value.admission.fingerprint
                )
            ],
        },
    )


class ProductSelectedResourceSource:
    """Read admitted Product bytes without a publisher or ambient path lookup."""

    def __init__(
        self,
        *,
        source_generation_ref: ResourceSourceGenerationRef,
        resources: tuple[ProductSelectedResourceInput, ...],
    ) -> None:
        if not isinstance(source_generation_ref, ResourceSourceGenerationRef):
            raise TypeError("Product Resource source requires a generation ref")
        if any(
            not isinstance(item, ProductSelectedResourceInput) for item in resources
        ):
            raise TypeError("Product Resource source requires typed inputs")
        if len({item.admission.fingerprint for item in resources}) != len(resources):
            raise ValueError("Product Resource admissions must not repeat")
        if any(
            item.admission.product_id != source_generation_ref.product_id
            for item in resources
        ):
            raise ValueError("Product Resource admissions must match Product")
        if (
            source_generation_ref.source_policy_fingerprint
            != product_snapshot_source_policy_fingerprint(
                product_id=source_generation_ref.product_id, resources=resources
            )
        ):
            raise ValueError("Product Resource source policy changed")
        self._source_generation_ref = source_generation_ref
        self._resources = {item.admission.fingerprint: item for item in resources}
        self._snapshot: ResourceSourceSnapshot | None = None
        self._bindings: tuple[ResourceProjectionDescriptorBinding, ...] = ()
        self._bodies: dict[str, tuple[str, bytes]] = {}
        self._disposed = False

    @property
    def source_generation_ref(self) -> ResourceSourceGenerationRef:
        return self._source_generation_ref

    @property
    def projection_bindings(self) -> tuple[ResourceProjectionDescriptorBinding, ...]:
        self._require_live()
        return self._bindings

    def discover_initial(
        self, request: ResourceDiscoveryRequest
    ) -> ResourceSourceSnapshot:
        self._require_live()
        if not isinstance(request, PackageResourceDiscoveryRequest):
            raise TypeError(
                "Product Resource discovery requires a typed package request"
            )
        if (
            request.product_id != self._source_generation_ref.product_id
            or request.source_generation_ref != self._source_generation_ref
        ):
            self._fail("resource_source_stale", "foreign_source_generation")
        if request.admission_fingerprints != tuple(sorted(self._resources)):
            self._fail("resource_source_snapshot_invalid", "admission_set_mismatch")
        if self._snapshot is not None:
            if (
                self._snapshot.discovery_request_fingerprint
                != request.request_fingerprint
            ):
                self._fail("resource_source_stale", "discovery_request_changed")
            return self._snapshot
        if len(self._resources) > request.budget.maximum_items:
            self._fail("resource_source_budget_exceeded", "item_count_exceeded")
        metadata_bytes = 0
        candidates: list[ResourceCandidateSummary] = []
        bindings: list[ResourceProjectionDescriptorBinding] = []
        bodies: dict[str, tuple[str, bytes]] = {}
        for fingerprint in request.admission_fingerprints:
            self._check_request(request)
            item = self._resources[fingerprint]
            resource = item.admission.candidate.contribution
            assert isinstance(resource, ResourceContributionSpec)
            metadata_bytes += len(item.body)
            if metadata_bytes > request.budget.maximum_metadata_bytes:
                self._fail("resource_source_budget_exceeded", "metadata_bytes_exceeded")
            logical_path = PurePosixPath(item.relative_path)
            projection = project_catalog_item(
                resource_kind=resource.resource_kind,
                logical_path=logical_path,
                body=item.body,
                fallback_public_id=item.admission.contribution_id,
                source_kind="external_package",
                source_scope="package",
                source_label="product_selected_snapshot",
                source_root_order=item.source_root_order,
            )
            if (
                projection is None
                or not projection.valid
                or projection.descriptor is None
            ):
                self._fail("resource_source_snapshot_invalid", "invalid_resource_body")
            candidate_ref = item.admission.candidate
            instance = candidate_ref.instance_revision_ref
            instance_text = (
                f"{instance.instance_id}:{instance.plugin_id}@{instance.revision}"
            )
            identity = ResourceIdentity(
                resource_kind=resource.resource_kind,
                schema_id=resource.schema_id,
                schema_version=resource.schema_version,
                public_id=projection.public_id,
            )
            digest = sha256(item.body).hexdigest()
            opaque_locator = f"{fingerprint}/{item.relative_path}"
            discovery_fingerprint = fingerprint_catalog_value(
                "loushang.product-snapshot-resource-discovery/v1",
                {
                    "admissionFingerprint": fingerprint,
                    "bodyDigest": digest,
                    "bodyLength": len(item.body),
                    "identity": identity.to_payload(),
                    "requestFingerprint": request.request_fingerprint,
                },
            )
            candidate = build_candidate_summary(
                identity=identity,
                canonical_name=projection.canonical_name,
                description=projection.description,
                media_type=resource.media_type,
                invocation_policy=ResourceInvocationPolicy(
                    enabled=True,
                    model_invocable=projection.model_invocable,
                    reason="product_selected_resource",
                ),
                source_generation_ref=self._source_generation_ref,
                source_class="external_package",
                scope_id="package",
                source_root_order=item.source_root_order,
                content_origin=VerifiedPluginResourceOrigin(
                    resource_contribution_id=item.admission.contribution_id,
                    resource_admission_fingerprint=fingerprint,
                    plugin_instance_revision_ref=instance_text,
                    package_content_digest=candidate_ref.package_content_digest,
                ),
                opaque_locator=opaque_locator,
                discovery_fingerprint=discovery_fingerprint,
                expected_content_digest=digest,
                expected_content_length=len(item.body),
            )
            descriptor = projection.descriptor
            assert isinstance(
                descriptor, PromptFragmentDescriptor | SkillDescriptor | ThemeDescriptor
            )
            # This is a logical package path for display and sorting; the source
            # never resolves it or reads it from the host filesystem.
            descriptor = replace(
                descriptor,
                source_path=Path(item.relative_path),
                source_root=Path("."),
                revision_ref=RevisionResourceRef(
                    content_digest=candidate_ref.package_content_digest,
                    relative_path=item.relative_path,
                ),
            )
            bindings.append(
                build_resource_projection_binding(
                    candidate=candidate, descriptor=descriptor, body=item.body
                )
            )
            candidates.append(candidate)
            bodies[opaque_locator] = (candidate.candidate_fingerprint, item.body)
        snapshot = build_source_snapshot(
            source_generation_ref=self._source_generation_ref,
            discovery_request_fingerprint=request.request_fingerprint,
            candidate_summaries=candidates,
        )
        self._snapshot = snapshot
        self._bindings = tuple(
            sorted(bindings, key=lambda value: value.candidate_fingerprint)
        )
        self._bodies = bodies
        return snapshot

    @staticmethod
    def _check_request(request: PackageResourceDiscoveryRequest) -> None:
        probe = request.cancellation_probe
        if probe is not None and probe():
            raise asyncio.CancelledError
        deadline = request.deadline_monotonic_ns
        if deadline is not None and time.monotonic_ns() >= deadline:
            ProductSelectedResourceSource._fail(
                "resource_source_budget_exceeded", "deadline_exceeded"
            )

    def load(self, handle: ResourceLoadHandle) -> ResourceBodyRead:
        self._require_live()
        if not isinstance(handle, ResourceLoadHandle):
            raise TypeError("Product Resource load requires a Catalog handle")
        if handle.source_generation_ref != self._source_generation_ref:
            self._fail("resource_source_stale", "foreign_source_generation")
        stored = self._bodies.get(handle.opaque_locator)
        if stored is None:
            self._fail("resource_body_read_failed", "unknown_opaque_locator")
        fingerprint, body = stored
        digest = sha256(body).hexdigest()
        if (
            handle.candidate_fingerprint != fingerprint
            or handle.expected_content_digest != digest
            or handle.expected_content_length != len(body)
        ):
            self._fail(
                "resource_body_identity_mismatch", "load_handle_identity_mismatch"
            )
        return ResourceBodyRead(
            source_generation_ref=self._source_generation_ref,
            opaque_locator=handle.opaque_locator,
            body=body,
            observed_content_digest=digest,
            observed_content_length=len(body),
        )

    def dispose(self) -> None:
        self._disposed = True
        self._resources.clear()
        self._bodies.clear()
        self._bindings = ()
        self._snapshot = None

    def _require_live(self) -> None:
        if self._disposed:
            self._fail("resource_source_stale", "source_disposed")

    @staticmethod
    def _fail(code: str, reason: str) -> NoReturn:
        raise ProductSnapshotResourceSourceError(code=code, reason=reason)


__all__ = [
    "ProductSelectedResourceInput",
    "ProductSelectedResourceSource",
    "ProductSnapshotResourceSourceError",
    "product_snapshot_source_policy_fingerprint",
]
