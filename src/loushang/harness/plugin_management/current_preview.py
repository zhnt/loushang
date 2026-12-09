"""Installed-composition queries and typed Catalog evidence projection.

The query contracts project Product and Catalog evidence without granting write
authority. Resource Catalog owns the fenced capture and compilation sequence.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field, replace
from functools import partial
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Generic, Literal, Protocol, TypeVar

from loushang.harness.plugin_management.ledger import PluginDesiredStateSnapshotV1
from loushang.harness.plugin_management.records import (
    PluginInstallationKeyV1,
    PluginPackageRevisionRefV1,
)
from loushang.harness.resources._catalog_records import NativeHostOrigin
from loushang.harness.resources._loader_discovery_filesystem import (
    _discover_native_fallback_metadata,
)
from loushang.harness.resources.plugins.selection import PluginInstanceRevisionRef
from loushang.harness.workspace.paths import WorkspaceOperationGuard

if TYPE_CHECKING:
    from loushang.harness.capabilities.contribution_admission import (
        OwnerContributionAdmissionRecord,
    )
    from loushang.harness.plugin_management.package_product import (
        PackageProductSelectedRootSnapshotV1,
    )
    from loushang.harness.resources._catalog_input_receipt import (
        ResourceCatalogInputReceipt,
    )
    from loushang.harness.resources._catalog_records import ResourceCatalogSnapshot
    from loushang.harness.resources.packages.product_epoch_guard import (
        PackageProductPosixFencedRuntimeOwner,
    )
    from loushang.harness.resources.packages.product_local_wheel_policy import (
        PackageProductLocalWheelBindingV1,
        PackageProductLocalWheelPolicy,
    )
    from loushang.harness.resources.types import ResourceBundle


@dataclass(frozen=True, slots=True)
class PluginCurrentPreviewRequestV1:
    correlation_id: str
    product_id: str
    scope_id: str
    composition_set_id: str

    def __post_init__(self) -> None:
        for name in (
            "correlation_id",
            "product_id",
            "scope_id",
            "composition_set_id",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or value != value.strip():
                raise ValueError(f"Plugin current preview {name} is invalid")


@dataclass(frozen=True, slots=True)
class PluginCurrentResourceAdmissionV1:
    plugin_id: str
    contribution_id: str
    resource_kind: str
    owner_id: str
    admission_fingerprint: str

    def to_dict(self) -> dict[str, str]:
        return {
            "pluginId": self.plugin_id,
            "contributionId": self.contribution_id,
            "resourceKind": self.resource_kind,
            "ownerId": self.owner_id,
            "admissionFingerprint": self.admission_fingerprint,
        }


@dataclass(frozen=True, slots=True)
class PluginCurrentResourceSelectionV1:
    """One exact Product input selected by a disposable Catalog generation."""

    installation_key: PluginInstallationKeyV1
    package_revision: PluginPackageRevisionRefV1
    instance_revision_ref: PluginInstanceRevisionRef
    contribution_id: str
    resource_kind: str
    admission_fingerprint: str
    candidate_fingerprint: str
    catalog_generation: int
    catalog_snapshot_fingerprint: str

    def __post_init__(self) -> None:
        if (
            self.installation_key.plugin_id != self.package_revision.plugin_id
            or self.installation_key.plugin_id != self.instance_revision_ref.plugin_id
            or not self.contribution_id
            or self.resource_kind not in {"skill", "prompt", "theme"}
            or self.catalog_generation < 1
        ):
            raise ValueError("Plugin current selection identity is invalid")
        for fingerprint in (
            self.admission_fingerprint,
            self.candidate_fingerprint,
            self.catalog_snapshot_fingerprint,
        ):
            if (
                len(fingerprint) != 64
                or any(character not in "0123456789abcdef" for character in fingerprint)
            ):
                raise ValueError("Plugin current selection fingerprint is invalid")

    def to_dict(self) -> dict[str, object]:
        return {
            "installationKey": self.installation_key.to_dict(),
            "packageRevisionFingerprint": plugin_package_revision_fingerprint(
                self.package_revision
            ),
            "instanceRevisionRef": self.instance_revision_ref.to_dict(),
            "contributionId": self.contribution_id,
            "resourceKind": self.resource_kind,
            "admissionFingerprint": self.admission_fingerprint,
            "candidateFingerprint": self.candidate_fingerprint,
            "catalogGeneration": self.catalog_generation,
            "catalogSnapshotFingerprint": self.catalog_snapshot_fingerprint,
        }


def plugin_package_revision_fingerprint(revision: PluginPackageRevisionRefV1) -> str:
    """Keep Source identity inside the owner while preserving exact revision equality."""

    digest = sha256(b"loushang.plugin-package-revision-fingerprint/v1\0")
    digest.update(
        json.dumps(
            revision.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
    )
    return digest.hexdigest()


@dataclass(frozen=True, slots=True)
class PluginCurrentCompositionPreviewV1:
    """Sanitized Product evidence; partial until the Session owner is joined."""

    product_id: str
    scope_id: str
    composition_set_id: str
    observed_at_unix_ns: int
    desired_inventory_revision: int
    product_policy_revision: str
    product_authority_revision: str
    compiled_plugin_ids: tuple[str, ...]
    admitted_resources: tuple[PluginCurrentResourceAdmissionV1, ...]
    catalog_resources: tuple[tuple[str, str, str], ...]
    catalog_diagnostic_codes: tuple[str, ...]
    requires_authorized_preflight: tuple[str, ...]
    evidence_gaps: tuple[str, ...]
    disposition: Literal["projected", "blocked"] = "projected"
    blocking_owner: str | None = None
    blocking_code: str | None = None
    blocking_admission_fingerprints: tuple[str, ...] = ()
    disabled_skill_settings_revision: str | None = None
    catalog_generation: int | None = None
    catalog_snapshot_fingerprint: str | None = None
    selected_resources: tuple[PluginCurrentResourceSelectionV1, ...] = ()
    snapshot_status: Literal["partial_evidence"] = "partial_evidence"
    preview_version: Literal[1] = 1

    def __post_init__(self) -> None:
        for name in ("product_id", "scope_id", "composition_set_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or value != value.strip():
                raise ValueError(f"Plugin current preview {name} is invalid")
        if self.disposition == "blocked" and (
            not self.blocking_owner or not self.blocking_code
        ):
            raise ValueError("Blocked Plugin preview requires owner and code")
        if self.disposition == "projected" and (
            self.blocking_owner is not None or self.blocking_code is not None
        ):
            raise ValueError("Projected Plugin preview cannot claim a blocker")
        if self.disabled_skill_settings_revision is not None and (
            not self.disabled_skill_settings_revision.startswith("sha256:")
            or len(self.disabled_skill_settings_revision) != 71
            or any(
                character not in "0123456789abcdef"
                for character in self.disabled_skill_settings_revision[7:]
            )
        ):
            raise ValueError("Plugin current preview Skill settings revision is invalid")
        if self.catalog_generation is None:
            if self.catalog_snapshot_fingerprint is not None or self.selected_resources:
                raise ValueError("Plugin current preview Catalog receipt is incomplete")
        elif (
            type(self.catalog_generation) is not int
            or self.catalog_generation < 1
            or self.catalog_snapshot_fingerprint is None
            or len(self.catalog_snapshot_fingerprint) != 64
            or any(
                character not in "0123456789abcdef"
                for character in self.catalog_snapshot_fingerprint
            )
            or any(
                item.catalog_generation != self.catalog_generation
                or item.catalog_snapshot_fingerprint != self.catalog_snapshot_fingerprint
                for item in self.selected_resources
            )
        ):
            raise ValueError("Plugin current preview Catalog receipt is inconsistent")
        if self.selected_resources != tuple(
            sorted(
                self.selected_resources,
                key=lambda item: (
                    item.installation_key,
                    item.contribution_id,
                    item.candidate_fingerprint,
                ),
            )
        ):
            raise ValueError("Plugin current preview selections are not canonical")
        for name in (
            "compiled_plugin_ids",
            "catalog_diagnostic_codes",
            "requires_authorized_preflight",
            "evidence_gaps",
        ):
            values = getattr(self, name)
            if values != tuple(sorted(set(values))):
                raise ValueError(f"Plugin current preview {name} is not canonical")

    def to_dict(self) -> dict[str, object]:
        """Serialize only reviewed identifiers and diagnostic codes."""

        return {
            "productId": self.product_id,
            "scopeId": self.scope_id,
            "compositionSetId": self.composition_set_id,
            "observedAtUnixNs": self.observed_at_unix_ns,
            "desiredInventoryRevision": self.desired_inventory_revision,
            "productPolicyRevision": self.product_policy_revision,
            "productAuthorityRevision": self.product_authority_revision,
            "compiledPluginIds": list(self.compiled_plugin_ids),
            "admittedResources": [item.to_dict() for item in self.admitted_resources],
            "catalogResources": [
                {"resourceKind": kind, "name": name, "sourceKind": source}
                for kind, name, source in self.catalog_resources
            ],
            "catalogDiagnosticCodes": list(self.catalog_diagnostic_codes),
            "requiresAuthorizedPreflight": list(self.requires_authorized_preflight),
            "evidenceGaps": list(self.evidence_gaps),
            "disposition": self.disposition,
            "blockingOwner": self.blocking_owner,
            "blockingCode": self.blocking_code,
            "blockingAdmissionFingerprints": list(
                self.blocking_admission_fingerprints
            ),
            "disabledSkillSettingsRevision": self.disabled_skill_settings_revision,
            "catalogGeneration": self.catalog_generation,
            "catalogSnapshotFingerprint": self.catalog_snapshot_fingerprint,
            "selectedResources": [item.to_dict() for item in self.selected_resources],
            "snapshotStatus": self.snapshot_status,
            "previewVersion": self.preview_version,
        }


class PluginCurrentPreviewQueryPort(Protocol):
    def preview_current(
        self, request: PluginCurrentPreviewRequestV1
    ) -> PluginCurrentCompositionPreviewV1: ...


class _PreviewOwner(Protocol):
    @property
    def policy(self) -> PackageProductLocalWheelPolicy: ...

    @property
    def epoch_runtime(self) -> PackageProductPosixFencedRuntimeOwner: ...

    def preview_current_data_resources(
        self, *, workspace: Path, composition_set_id: str, disabled_skills: tuple[str, ...]
    ) -> PluginCurrentCompositionPreviewV1: ...


_PREVIEW_OWNER_ERRORS = (OSError, RuntimeError, ValueError)
_PREVIEW_SETTINGS_ERRORS = (*_PREVIEW_OWNER_ERRORS, TypeError)


class _PreviewSettings(Protocol):
    def read_capabilities(self, workspace: Path) -> Mapping[str, str]: ...

    def disabled_skills(self, workspace: Path) -> tuple[tuple[str, ...], str]: ...


class _PreviewLayout(Protocol):
    @property
    def scope_id(self) -> str: ...


_PreviewLayoutT = TypeVar("_PreviewLayoutT", bound=_PreviewLayout)


class _FencedProductPreviewQuery(Generic[_PreviewLayoutT]):
    """Read fenced Product evidence and compare its Settings before publication."""

    __slots__ = ()
    workspace: Path
    layout: _PreviewLayoutT
    workspace_guard: Callable[[], None] | None
    _preview_product_id: ClassVar[str]
    _preview_settings: ClassVar[_PreviewSettings]
    _preview_error: ClassVar[staticmethod[[str], RuntimeError]]
    _preview_is_fenced: ClassVar[staticmethod[[_PreviewLayoutT], bool]]
    _require_preview_composition: ClassVar[staticmethod[[str], object]]
    _preview_owner: ClassVar[staticmethod[..., AbstractContextManager[_PreviewOwner]]]

    def _require_preview_fence(self) -> None:
        if not self._preview_is_fenced(self.layout):
            raise self._preview_error("plugin_preview_product_not_fenced")

    def configured_capabilities(self) -> dict[str, str]:
        """Read composition inference inputs under the same bounded settings policy."""
        with WorkspaceOperationGuard(self.workspace_guard):
            self._require_preview_fence()
            with self._map_preview_error("plugin_preview_settings_unavailable"):
                capabilities = self._preview_settings.read_capabilities(self.workspace)
        return dict(capabilities)

    def _open_preview_owner(self) -> AbstractContextManager[_PreviewOwner]:
        return self._preview_owner(self.layout, workspace_guard=self.workspace_guard)

    @contextmanager
    def _map_preview_error(
        self, code: str, errors: tuple[type[Exception], ...] = _PREVIEW_SETTINGS_ERRORS
    ) -> Iterator[None]:
        try:
            yield
        except errors as error:
            raise self._preview_error(code) from error

    def _disabled_skill_settings(self, error_code: str) -> tuple[tuple[str, ...], str]:
        with self._map_preview_error(error_code):
            return self._preview_settings.disabled_skills(self.workspace)

    def owner_revisions(self) -> tuple[str, str, str]:
        """Read Product policy, authority, and Skill settings without composing."""
        with WorkspaceOperationGuard(self.workspace_guard):
            self._require_preview_fence()
            unavailable = "plugin_preview_owner_unavailable"
            _, settings_revision = self._disabled_skill_settings(unavailable)
            with self._map_preview_error(unavailable), self._open_preview_owner() as owner:
                policy_revision = owner.policy.policy_revision
                authority_revision = owner.policy.authority_revision
                owner.epoch_runtime.assert_current()
            _, after_settings_revision = self._disabled_skill_settings(unavailable)
        if settings_revision != after_settings_revision:
            raise self._preview_error("plugin_preview_settings_stale")
        return policy_revision, authority_revision, settings_revision

    def preview_current(
        self, request: PluginCurrentPreviewRequestV1
    ) -> PluginCurrentCompositionPreviewV1:
        with WorkspaceOperationGuard(self.workspace_guard):
            if not isinstance(request, PluginCurrentPreviewRequestV1):
                raise TypeError("Plugin current preview requires a typed request")
            if (
                request.product_id != self._preview_product_id
                or request.scope_id != self.layout.scope_id
            ):
                raise self._preview_error("plugin_preview_scope_mismatch")
            self._require_preview_fence()
            if os.name != "posix":
                raise self._preview_error("plugin_preview_platform_unsupported")
            with self._map_preview_error(
                "plugin_preview_composition_invalid", (TypeError, ValueError)
            ):
                self._require_preview_composition(request.composition_set_id)
            disabled_skills, settings_revision = self._disabled_skill_settings(
                "plugin_preview_settings_unavailable"
            )
            if self.workspace_guard is not None:
                self.workspace_guard()
            with self._map_preview_error(
                "plugin_preview_owner_unavailable", _PREVIEW_OWNER_ERRORS
            ):
                with self._open_preview_owner() as owner:
                    preview = owner.preview_current_data_resources(
                        workspace=self.workspace,
                        composition_set_id=request.composition_set_id,
                        disabled_skills=disabled_skills,
                    )
            _, after_revision = self._disabled_skill_settings("plugin_preview_settings_unavailable")
            gaps = set(preview.evidence_gaps)
            if settings_revision != after_revision:
                gaps.add("stale_snapshot")
            return replace(
                preview,
                disabled_skill_settings_revision=settings_revision,
                evidence_gaps=tuple(sorted(gaps)),
            )


def project_current_selection_evidence(
    policy: PackageProductLocalWheelPolicy,
    desired_snapshot: PluginDesiredStateSnapshotV1,
    requested_plugin_ids: tuple[str, ...],
    *,
    executable_trust_classes: frozenset[str],
    excluded_plugin_id: str,
) -> tuple[set[str], set[str]]:
    """Find requested executable selections and the evidence still required."""

    if not isinstance(desired_snapshot, PluginDesiredStateSnapshotV1):
        raise TypeError("Product preview Desired State snapshot is required")
    desired_selected_ids = {
        item.installation_key.plugin_id
        for item in desired_snapshot.installations
        if item.installation_key.product_id == policy.product_id
        and item.installation_key.scope_id == policy.project_scope_id
        and item.selection.desired_state == "installed_enabled"
    }
    selected_ids = desired_selected_ids & set(requested_plugin_ids)
    binding_ids = {item.plugin_id for item in policy.bindings}
    executable = {
        item.plugin_id
        for item in policy.bindings
        if item.plugin_id in selected_ids
        and item.source_trust_class in executable_trust_classes
        and item.plugin_id != excluded_plugin_id
    }
    gaps = {
        "disabled_skill_settings",
        "session_invocation_options",
        "exact_catalog_generation",
    }
    if desired_selected_ids - binding_ids:
        gaps.add("product_binding_for_selected_plugin")
    if executable:
        gaps.add("capability_authorized_preflight")
    return executable, gaps


def project_plugin_current_preview(
    query: PluginCurrentPreviewQueryPort,
    request: PluginCurrentPreviewRequestV1,
) -> dict[str, object]:
    """Enforce the exact Product result shape for every read transport."""

    if not isinstance(request, PluginCurrentPreviewRequestV1):
        raise TypeError("Plugin current preview requires a typed request")
    result = query.preview_current(request)
    if type(result) is not PluginCurrentCompositionPreviewV1:
        raise TypeError("Plugin current preview requires a typed Product result")
    if (
        result.product_id != request.product_id
        or result.scope_id != request.scope_id
        or result.composition_set_id != request.composition_set_id
    ):
        raise ValueError("Plugin current preview result changed Product request")
    document = result.to_dict()
    if "correlationId" in document:
        raise ValueError("Plugin current preview document cannot set correlation id")
    return {"correlationId": request.correlation_id, **document}


class _CurrentSelectedManifest(Protocol):
    @property
    def snapshot(self) -> PackageProductSelectedRootSnapshotV1: ...


class _CurrentProductResourceInput(Protocol):
    @property
    def admission(self) -> OwnerContributionAdmissionRecord: ...

    @property
    def selected_manifest(self) -> _CurrentSelectedManifest: ...


def project_current_product_resource_selections(
    catalog: ResourceCatalogSnapshot,
    product_inputs: tuple[_CurrentProductResourceInput, ...],
) -> list[PluginCurrentResourceSelectionV1]:
    """Project exact Catalog Product selections without acquiring live authority."""
    from loushang.harness.resources._catalog_records import VerifiedPluginResourceOrigin

    selected_candidates = {
        entry.primary_candidate_fingerprint for entry in catalog.effective_entries
    }
    candidates = {
        item.candidate_fingerprint: item for item in catalog.candidate_summaries
    }
    inputs_by_admission = {item.admission.fingerprint: item for item in product_inputs}
    selections: list[PluginCurrentResourceSelectionV1] = []
    for fingerprint in sorted(selected_candidates):
        candidate = candidates[fingerprint]
        origin = candidate.content_origin
        if not isinstance(origin, VerifiedPluginResourceOrigin):
            continue
        product_input = inputs_by_admission.get(origin.resource_admission_fingerprint)
        if product_input is None:
            continue  # Legacy or built-in package Resources have no Product input.
        admission = product_input.admission
        snapshot = product_input.selected_manifest.snapshot
        instance = admission.candidate.instance_revision_ref
        if (
            admission.contribution_id != origin.resource_contribution_id
            or admission.candidate.package_content_digest
            != origin.package_content_digest
            or f"{instance.instance_id}:{instance.plugin_id}@{instance.revision}"
            != origin.plugin_instance_revision_ref
        ):
            raise ValueError("Product preview Catalog selection changed owner identity")
        selections.append(
            PluginCurrentResourceSelectionV1(
                installation_key=snapshot.installation_key,
                package_revision=snapshot.package_revision,
                instance_revision_ref=instance,
                contribution_id=admission.contribution_id,
                resource_kind=candidate.identity.resource_kind,
                admission_fingerprint=admission.fingerprint,
                candidate_fingerprint=fingerprint,
                catalog_generation=catalog.catalog_generation,
                catalog_snapshot_fingerprint=catalog.snapshot_fingerprint,
            )
        )
    return selections


def project_current_product_resource_facts(
    resource_admissions: tuple[OwnerContributionAdmissionRecord, ...],
    bundle: ResourceBundle,
) -> tuple[
    tuple[PluginCurrentResourceAdmissionV1, ...],
    tuple[tuple[str, str, str], ...],
]:
    """Project admitted and enabled Catalog facts in their original order."""
    from loushang.harness.capabilities.contribution_admission import (
        ResourceContributionSpec,
    )

    admissions = tuple(
        sorted(
            (
                PluginCurrentResourceAdmissionV1(
                    plugin_id=item.plugin_id,
                    contribution_id=item.contribution_id,
                    resource_kind=item.candidate.contribution.resource_kind,
                    owner_id=item.owner_id,
                    admission_fingerprint=item.fingerprint,
                )
                for item in (resource_admissions)
                if isinstance(item.candidate.contribution, ResourceContributionSpec)
            ),
            key=lambda item: (item.plugin_id, item.contribution_id),
        )
    )
    catalog_resources = tuple(
        sorted(
            (
                *(
                    ("skill", item.name, item.source_kind)
                    for item in bundle.skills
                    if item.enabled
                ),
                *(
                    ("prompt", item.name, item.source_kind)
                    for item in bundle.prompts
                    if item.enabled
                ),
                *(
                    ("theme", item.name, item.source_kind)
                    for item in bundle.themes
                    if item.enabled
                ),
            )
        )
    )
    return admissions, catalog_resources


__all__ = [
    "PluginCurrentPreviewQueryPort",
    "PluginCurrentPreviewRequestV1",
    "PluginCurrentCompositionPreviewV1",
    "PluginCurrentResourceAdmissionV1",
    "PluginCurrentResourceSelectionV1",
    "plugin_package_revision_fingerprint",
    "project_plugin_current_preview",
    "project_current_product_resource_selections",
    "project_current_product_resource_facts",
]


LocalKind = Literal["all", "plugin", "skill", "prompt", "theme"]
LocalSource = Literal["all", "project_local", "user_global", "local", "builtin"]


class LocalDiscoveryEvidenceError(ValueError):
    @property
    def code(self) -> str:
        return str(self)


_LocalDiscoveryLayoutT = TypeVar("_LocalDiscoveryLayoutT")
_LocalDiscoveryLayoutCo = TypeVar("_LocalDiscoveryLayoutCo", covariant=True)


_LocalDiscoveryLayoutContra = TypeVar("_LocalDiscoveryLayoutContra", contravariant=True)


class _OpenDiscoveryPreviewOwner(Protocol[_LocalDiscoveryLayoutContra]):
    def __call__(
        self, layout: _LocalDiscoveryLayoutContra, /, *, workspace_guard: Callable[[], None],
    ) -> AbstractContextManager[_PreviewOwner]: ...


class _LocalDiscoveryReader(Protocol[_LocalDiscoveryLayoutCo]):
    @property
    def workspace(self) -> Path: ...

    @property
    def layout(self) -> _LocalDiscoveryLayoutCo: ...

    @property
    def scope_id(self) -> str: ...

    def management_snapshot(self, *, correlation_id: str) -> dict[str, object]: ...

    def support_status(self, *, correlation_id: str) -> dict[str, object]: ...

    def assert_workspace_current(self) -> None: ...


_ReadInertKinds = Callable[
    [dict[str, PluginPackageRevisionRefV1]],
    tuple[dict[str, tuple[str, ...]], dict[str, str], dict[str, str]],
]


@dataclass(slots=True)
class LocalDiscoveryEvidence:
    rows: list[dict[str, object]] = field(default_factory=list)
    diagnostics: set[str] = field(default_factory=set)
    completeness: dict[str, str] = field(
        default_factory=lambda: {"product": "unavailable", "catalog": "unavailable"}
    )
    owner_evidence: dict[str, object] = field(default_factory=dict)
    management_revisions: object | None = None

    def read_installations(
        self,
        client: _LocalDiscoveryReader[object],
        *,
        product_id: str,
        read_inert_kinds: _ReadInertKinds,
    ) -> None:
        """Read one Product's management view with its original custody checks."""
        rows = self.rows
        diagnostics = self.diagnostics
        completeness = self.completeness
        evidence = self.owner_evidence
        try:
            management = client.management_snapshot(
                correlation_id="cli:local-discovery"
            )
            if management.get("projectionVersion") != 1:
                raise LocalDiscoveryEvidenceError("local_discovery_owner_version_invalid")
            self.management_revisions = management.get("ownerRevisions")
            installations = management.get("installations")
            if not isinstance(installations, list):
                raise LocalDiscoveryEvidenceError("local_discovery_owner_invalid")
            status: dict[str, object] | None = None
            try:
                status = client.support_status(
                    correlation_id="cli:local-discovery-status"
                )
            except (OSError, RuntimeError):
                diagnostics.add("local_discovery_product_preview_unavailable")
            if status is not None:
                if status.get("scopeId") != client.scope_id:
                    raise LocalDiscoveryEvidenceError("local_discovery_scope_changed")
                status_rows = status.get("installations")
                if not isinstance(status_rows, list):
                    raise LocalDiscoveryEvidenceError("local_discovery_owner_invalid")
                owner_evidence = status.get("ownerEvidence")
                if not isinstance(owner_evidence, dict) or owner_evidence.get(
                    "managementRevisions"
                ) != management.get("ownerRevisions"):
                    diagnostics.add("local_discovery_product_stale")
                    status_rows = []
            else:
                status_rows = []
            status_by_plugin = {
                item["pluginId"]: item
                for item in status_rows
                if isinstance(item, dict) and isinstance(item.get("pluginId"), str)
            }
            revisions_by_plugin: dict[str, PluginPackageRevisionRefV1] = {}
            for item in installations:
                if not isinstance(item, dict):
                    raise LocalDiscoveryEvidenceError("local_discovery_owner_invalid")
                try:
                    key = PluginInstallationKeyV1.from_dict(
                        item.get("installationKey")
                    )
                except (TypeError, ValueError):
                    raise LocalDiscoveryEvidenceError("local_discovery_scope_changed")
                if (
                    key.product_id != product_id
                    or key.installation_scope != "workspace"
                    or key.scope_id != client.scope_id
                ):
                    raise LocalDiscoveryEvidenceError("local_discovery_scope_changed")
                source_record = item.get("source")
                if source_record is not None and not isinstance(source_record, dict):
                    raise LocalDiscoveryEvidenceError("local_discovery_owner_invalid")
                if (
                    source_record is None
                    or source_record.get("availability") != "available"
                ):
                    diagnostics.add("local_discovery_source_unavailable")
                package_ref = item.get("selectedPackageRevision")
                try:
                    revision = (
                        PluginPackageRevisionRefV1.from_dict(package_ref)
                        if package_ref is not None
                        else None
                    )
                    package_fingerprint = (
                        plugin_package_revision_fingerprint(revision)
                        if revision is not None
                        else None
                    )
                except (TypeError, ValueError):
                    raise LocalDiscoveryEvidenceError("local_discovery_owner_invalid")
                if revision is not None:
                    revisions_by_plugin[key.plugin_id] = revision
                status_row = status_by_plugin.get(key.plugin_id, {})
                rows.append(
                    {
                        "identityKind": "plugin_installation",
                        "pluginId": key.plugin_id,
                        "installationKey": key.to_dict(),
                        "name": key.plugin_id,
                        "resourceKind": "plugin",
                        "resourceKinds": status_row.get("resourceKinds", []),
                        "resourceKindEvidence": (
                            "current_preview"
                            if status_row.get("resourceKinds")
                            else "not_checked"
                        ),
                        "version": (
                            source_record.get("pluginVersion")
                            if source_record
                            else None
                        ),
                        "sourceClass": (
                            source_record.get("sourceKind")
                            if source_record
                            else "unknown"
                        ),
                        "sourceScope": "workspace",
                        "sourceIdentity": (
                            source_record.get("sourceIdentity")
                            if source_record
                            else None
                        ),
                        "sourceLocation": (
                            source_record.get("sourceLocation")
                            if source_record
                            else None
                        ),
                        "sourceAvailability": (
                            source_record.get("availability")
                            if source_record
                            else "unknown"
                        ),
                        "packageRevisionFingerprint": package_fingerprint,
                        "desiredState": item.get("desiredState"),
                        "productCompatibility": (
                            "observed_in_current_projection"
                            if status_row.get("productAdmission")
                            == "observed_in_preview"
                            else "not_checked"
                        ),
                        "productAdmission": status_row.get(
                            "productAdmission", "not_checked"
                        ),
                        "productSelection": status_row.get(
                            "productSelection", "unknown"
                        ),
                        "productUse": "not_checked",
                        "diagnosticCodes": status_row.get("reasonCodes", []),
                    }
                )
            try:
                inert_kinds, inert_diagnostics, inert_evidence = (
                    read_inert_kinds(revisions_by_plugin)
                )
            except (OSError, RuntimeError, ValueError):
                inert_kinds = {}
                inert_evidence = {}
                inert_diagnostics = {
                    plugin_id: "local_discovery_artifact_metadata_unavailable"
                    for plugin_id in revisions_by_plugin
                }
            diagnostics.update(inert_diagnostics.values())
            for row in rows:
                plugin_id = row.get("pluginId")
                kinds = (
                    inert_kinds.get(plugin_id) if isinstance(plugin_id, str) else None
                )
                error_code = (
                    inert_diagnostics.get(plugin_id)
                    if isinstance(plugin_id, str)
                    else None
                )
                if error_code:
                    previous_codes = row.get("diagnosticCodes")
                    row["diagnosticCodes"] = sorted(
                        set(previous_codes if isinstance(previous_codes, list) else [])
                        | {error_code}
                    )
                if kinds and isinstance(plugin_id, str):
                    previous = row.get("resourceKinds")
                    row["resourceKinds"] = sorted(
                        set(previous if isinstance(previous, list) else []) | set(kinds)
                    )
                    row["resourceKindEvidence"] = inert_evidence[plugin_id]
            completeness["product"] = "complete" if not diagnostics else "partial"
            evidence["managementRevisions"] = management.get("ownerRevisions")
            evidence["supportStatus"] = (
                status.get("snapshotStatus") if status is not None else "unavailable"
            )
            if status is None or status.get("snapshotStatus") != "partial_evidence":
                completeness["product"] = "partial"
                diagnostics.add("local_discovery_product_stale")
        except LocalDiscoveryEvidenceError:
            raise
        except (OSError, RuntimeError):
            completeness["product"] = "partial"
            diagnostics.add("local_discovery_product_unavailable")
        except (TypeError, ValueError):
            raise LocalDiscoveryEvidenceError("local_discovery_owner_invalid")

    def project_native_catalog(self, catalog: ResourceCatalogSnapshot) -> None:
        """Project observed native resources and their live selection evidence."""
        selected = {
            entry.primary_candidate_fingerprint for entry in catalog.effective_entries
        }
        merge_reason = {
            fingerprint: decision.reason
            for decision in catalog.merge_decisions
            for fingerprint in decision.candidate_fingerprints
        }
        for candidate in catalog.candidate_summaries:
            if not isinstance(candidate.content_origin, NativeHostOrigin):
                continue
            enabled = candidate.candidate_fingerprint in selected
            self.rows.append(
                {
                    **_native_discovery_identity(
                        candidate.canonical_name,
                        candidate.identity.resource_kind,
                        candidate.source_class,
                        candidate.content_origin.workspace_or_user_scope,
                    ),
                    "resourceIdentity": candidate.identity.to_payload(),
                    "candidateFingerprint": candidate.candidate_fingerprint,
                    "contentDigest": candidate.expected_content_digest,
                    "sourceEnabled": candidate.invocation_policy.enabled,
                    "enabled": enabled,
                    "nativeCatalogSelection": "selected" if enabled else "not_selected",
                    "productCompatibility": "native_catalog_candidate",
                    "mergeReason": merge_reason.get(candidate.candidate_fingerprint),
                    "diagnosticCodes": sorted(
                        {item.code for item in candidate.diagnostics}
                    ),
                }
            )
        self.diagnostics.update(item.code for item in catalog.diagnostics)
        self.completeness["catalog"] = (
            "complete"
            if catalog.complete
            and not any(
                item.code != "skill_discovery_coverage"
                or item.reason != "complete_within_policy"
                for item in catalog.diagnostics
            )
            else "partial"
        )
        self.owner_evidence["catalogGeneration"] = catalog.catalog_generation
        self.owner_evidence["catalogSnapshotFingerprint"] = catalog.snapshot_fingerprint

    def recheck_installations(self, client: _LocalDiscoveryReader[object]) -> None:
        rows = self.rows
        diagnostics = self.diagnostics
        completeness = self.completeness
        if self.management_revisions is not None:
            try:
                final_management = client.management_snapshot(
                    correlation_id="cli:local-discovery:after"
                )
                final_revisions = final_management.get("ownerRevisions")
            except (OSError, RuntimeError):
                final_revisions = None
            except (TypeError, ValueError):
                raise LocalDiscoveryEvidenceError("local_discovery_owner_invalid")
            if final_revisions != self.management_revisions:
                completeness["product"] = "partial"
                diagnostics.add("local_discovery_product_stale")
                for row in rows:
                    if row["identityKind"] != "plugin_installation":
                        continue
                    row["productAdmission"] = "not_checked"
                    row["productSelection"] = "stale_evidence"
                    row["productCompatibility"] = "not_checked"

    def result(
        self, *, product_id: str, scope_id: str, query: str, kind: LocalKind,
        source: LocalSource, limit: int,
    ) -> dict[str, object]:
        rows = self.rows
        diagnostics = self.diagnostics
        completeness = self.completeness
        evidence = self.owner_evidence
        needle = query.casefold()
        filtered = [
            row
            for row in rows
            if _matches_kind(row, kind)
            and (source == "all" or row["sourceClass"] == source)
            and (
                not needle
                or needle in str(row["name"]).casefold()
                or needle in str(row.get("pluginId") or "").casefold()
            )
        ]
        filtered.sort(
            key=lambda row: (
                str(row["identityKind"]),
                str(row["resourceKind"]),
                str(row["name"]),
                str(row.get("sourceClass")),
                str(row.get("candidateFingerprint", "")),
            )
        )
        source_truncated = bool(
            {
                "local_discovery_source_truncated",
                "resource_source_discovery_budget_exceeded",
            }
            & diagnostics
        )
        truncated = len(filtered) > limit or source_truncated
        if truncated:
            diagnostics.add("local_discovery_result_truncated")
        disposition = (
            "complete"
            if all(value == "complete" for value in completeness.values()) and not truncated
            else "partial"
        )
        return {
            "discoveryVersion": 1,
            "productId": product_id,
            "scopeId": scope_id,
            "disposition": disposition,
            "sourceCompleteness": completeness,
            "truncated": truncated,
            "sourceTruncation": (
                "observed"
                if source_truncated
                else "none"
                if completeness["catalog"] == "complete"
                else "unknown"
            ),
            "totalMatchingRows": len(filtered),
            "totalMatchingRowsKnown": (
                not source_truncated
                and completeness["catalog"] == "complete"
                and completeness["product"] == "complete"
            ),
            "rows": filtered[:limit],
            "diagnosticCodes": sorted(diagnostics),
            "ownerEvidence": evidence,
        }


def _native_discovery_identity(
    name: str, kind: str, source_class: str, scope: str,
) -> dict[str, object]:
    return {
        "identityKind": "native_resource",
        "pluginId": None,
        "name": name,
        "resourceKind": kind,
        "resourceKinds": [kind],
        "version": None,
        "sourceClass": source_class,
        "sourceScope": scope,
        "productSelection": "not_checked",
    }


def _fallback_native_row(name: str, kind: str, source_class: str, scope: str) -> dict[str, object]:
    return {
        **_native_discovery_identity(name, kind, source_class, scope),
        "candidateFingerprint": None,
        "contentDigest": None,
        "enabled": None,
        "nativeCatalogSelection": "not_checked",
        "productCompatibility": "not_checked",
        "discoveryEvidence": "fallback_metadata",
        "diagnosticCodes": ["local_discovery_catalog_unavailable"],
    }


class _NativeFallbackAuthorityError(RuntimeError):
    """A declared root changed identity or crossed its path boundary."""


_NativeFallbackAuthorityError.__module__ = "loushang.coding.plugin_local_discovery"


read_local_native_fallback_metadata = partial(
    _discover_native_fallback_metadata,
    name_pattern=re.compile(r"[a-z][a-z0-9-]{0,127}\Z"),
    diagnostic_prefix="local_discovery_",
    row_factory=_fallback_native_row,
)


class _LocalDiscoveryCatalogProjection(Protocol):
    @property
    def catalog(self) -> ResourceCatalogSnapshot: ...


class _LocalDiscoveryCatalogLoader(Protocol):
    def prepare_catalog_input_receipt(self, workspace: Path, /) -> ResourceCatalogInputReceipt: ...


def discover_local_plugins(
    client: _LocalDiscoveryReader[_LocalDiscoveryLayoutT],
    *,
    product_id: str,
    query: str,
    kind: LocalKind,
    source: LocalSource,
    limit: int,
    max_rows: int,
    resolve_layout: Callable[[Path], _LocalDiscoveryLayoutT],
    fenced_product_exists: Callable[[_LocalDiscoveryLayoutT], bool],
    open_preview_owner: _OpenDiscoveryPreviewOwner[_LocalDiscoveryLayoutT],
    artifact_kinds: frozenset[str],
    validate_artifact: Callable[[str | Path], Mapping[str, object]],
    capture_settings: Callable[[Path], tuple[tuple[str, ...], str]],
    create_catalog_loader: Callable[..., _LocalDiscoveryCatalogLoader],
    native_catalog_source_policy: object,
    prepare_catalog: Callable[..., tuple[object, _LocalDiscoveryCatalogProjection]],
    catalog_admission_error: type[RuntimeError],
) -> dict[str, object]:
    """Join scoped Product, Catalog and native fallback evidence before projection."""
    if kind not in {"all", "plugin", "skill", "prompt", "theme"}:
        raise ValueError("Local discovery kind is invalid")
    if source not in {"all", "project_local", "user_global", "local", "builtin"}:
        raise ValueError("Local discovery source is invalid")
    if type(limit) is not int or not 1 <= limit <= max_rows:
        raise ValueError("Local discovery limit is invalid")
    if not isinstance(query, str) or len(query) > 128 or not query.isprintable():
        raise ValueError("Local discovery query is invalid")
    client.assert_workspace_current()
    workspace = client.workspace
    discovery = LocalDiscoveryEvidence()
    try:
        layout = resolve_layout(workspace)
        if layout != client.layout:
            raise LocalDiscoveryEvidenceError("local_discovery_scope_changed")
        if fenced_product_exists(layout):
            discovery.read_installations(
                client, product_id=product_id,
                read_inert_kinds=partial(
                    read_fenced_inert_data_kinds,
                    open_owner=lambda: open_preview_owner(
                        client.layout, workspace_guard=client.assert_workspace_current,
                    ),
                    artifact_kinds=artifact_kinds,
                    validate_artifact=validate_artifact,
                ),
            )
        else:
            discovery.diagnostics.add("local_discovery_product_not_fenced")
    except LocalDiscoveryEvidenceError as error:
        return blocked_local_plugin_discovery(product_id, error.code)

    receipt: ResourceCatalogInputReceipt | None = None
    try:
        disabled_skills, settings_revision = capture_settings(workspace)
        loader = create_catalog_loader(workspace_root=workspace)
        receipt = loader.prepare_catalog_input_receipt(workspace)
        _, projection = prepare_catalog(
            receipt, cwd=workspace, product_id=product_id, session_id="plugin-local-discovery",
            admission_now=None, disabled_skills=disabled_skills, source_policy=native_catalog_source_policy,
        )
        discovery.project_native_catalog(projection.catalog)
        discovery.owner_evidence["disabledSkillSettingsRevision"] = settings_revision
        _, after_settings_revision = capture_settings(workspace)
        if settings_revision != after_settings_revision:
            discovery.completeness["catalog"] = "partial"
            discovery.diagnostics.add("local_discovery_settings_stale")
    except (catalog_admission_error, TypeError, ValueError):
        return blocked_local_plugin_discovery(product_id, "local_discovery_catalog_authority_invalid")
    except (OSError, RuntimeError):
        discovery.completeness["catalog"] = "partial"
        discovery.diagnostics.add("local_discovery_catalog_unavailable")
        if receipt is not None:
            try:
                rows, diagnostics = read_local_native_fallback_metadata(
                    receipt, max_rows=max_rows, authority_error=_NativeFallbackAuthorityError,
                )
            except _NativeFallbackAuthorityError:
                return blocked_local_plugin_discovery(product_id, "local_discovery_catalog_authority_invalid")
            discovery.rows.extend(rows)
            discovery.diagnostics.update(diagnostics)
    try:
        discovery.recheck_installations(client)
    except LocalDiscoveryEvidenceError as error:
        return blocked_local_plugin_discovery(product_id, error.code)
    client.assert_workspace_current()
    return discovery.result(
        product_id=product_id, scope_id=client.scope_id,
        query=query, kind=kind, source=source, limit=limit,
    )


def read_fenced_inert_data_kinds(
    revisions: Mapping[str, PluginPackageRevisionRefV1],
    *,
    open_owner: Callable[[], AbstractContextManager[_PreviewOwner]],
    artifact_kinds: frozenset[str],
    validate_artifact: Callable[[str | Path], Mapping[str, object]],
) -> tuple[dict[str, tuple[str, ...]], dict[str, str], dict[str, str]]:
    """Classify installed data while the original read-only epoch is current."""
    if not revisions:
        return {}, {}, {}
    with open_owner() as owner:
        result = read_inert_data_kinds(
            owner.policy.bindings, revisions,
            artifact_kinds=artifact_kinds, validate_artifact=validate_artifact,
        )
        owner.epoch_runtime.assert_current()
        return result


def read_inert_data_kinds(
    bindings: Sequence[PackageProductLocalWheelBindingV1],
    revisions: Mapping[str, PluginPackageRevisionRefV1],
    *,
    artifact_kinds: frozenset[str],
    validate_artifact: Callable[[str | Path], Mapping[str, object]],
) -> tuple[dict[str, tuple[str, ...]], dict[str, str], dict[str, str]]:
    """Classify exact Product-bound data bytes regardless of enablement."""
    from loushang.harness.resources.packages.product_local_wheel_policy import (
        LEGACY_DATA_RESOURCE_KIND_BY_TRUST_CLASS,
        LOCAL_DATA_WHEEL_TRUST_CLASS,
    )

    kinds: dict[str, tuple[str, ...]] = {}
    diagnostics: dict[str, str] = {}
    evidence: dict[str, str] = {}
    for plugin_id, revision in revisions.items():
        matches = tuple(
            binding
            for binding in bindings
            if binding.plugin_id == plugin_id
            and binding.source_identity == revision.package_source_identity
            and binding.artifact_digest == revision.package_content_digest
        )
        if len(matches) != 1:
            diagnostics[plugin_id] = "local_discovery_binding_unavailable"
            continue
        binding = matches[0]
        legacy_kind = LEGACY_DATA_RESOURCE_KIND_BY_TRUST_CLASS.get(binding.source_trust_class or "")
        if legacy_kind is not None:
            kinds[plugin_id] = (legacy_kind,)
            evidence[plugin_id] = "product_binding"
            continue
        if binding.source_trust_class != LOCAL_DATA_WHEEL_TRUST_CLASS:
            continue
        report = validate_artifact(binding.source_identity)
        if (
            report.get("valid") is not True
            or report.get("pluginId") != plugin_id
            or report.get("version") != revision.plugin_version
            or report.get("sha256") != revision.package_content_digest
            or report.get("resourceKind") not in artifact_kinds
        ):
            diagnostics[plugin_id] = "local_discovery_artifact_metadata_unavailable"
            continue
        resource_kind = report["resourceKind"]
        assert isinstance(resource_kind, str)
        kinds[plugin_id] = (resource_kind,)
        evidence[plugin_id] = "inert_artifact"
    return kinds, diagnostics, evidence


def format_local_plugin_discovery(document: dict[str, object], output: str) -> str:
    if output == "json":
        return json.dumps(document, ensure_ascii=False, sort_keys=True) + "\n"
    if output != "text":
        raise ValueError("Local discovery format is invalid")
    lines = [
        f"Local discovery: {document['disposition']} "
        f"({document['totalMatchingRows']} matching; truncated={str(document['truncated']).lower()})"
    ]
    rows = document.get("rows")
    codes = document.get("diagnosticCodes")
    if not isinstance(rows, list) or not isinstance(codes, list):
        raise ValueError("Local discovery document is invalid")
    for row in rows:
        assert isinstance(row, dict)
        if row["identityKind"] == "plugin_installation":
            lines.append(
                f"plugin {row['name']} version={row.get('version') or 'unknown'} "
                f"scope={row['sourceScope']} source={row['sourceClass']} "
                f"availability={row['sourceAvailability']} "
                f"desired={row['desiredState']} "
                f"compatibility={row['productCompatibility']} "
                f"selection={row['productSelection']} "
                f"kinds={','.join(row.get('resourceKinds', [])) or 'unknown'}"
            )
        else:
            lines.append(
                f"native {row['resourceKind']} {row['name']} "
                f"scope={row['sourceScope']} source={row['sourceClass']} "
                f"enabled={row.get('enabled')} "
                f"catalog={row['nativeCatalogSelection']} "
                f"product={row['productSelection']}"
            )
        for code in row.get("diagnosticCodes", []):
            lines.append(f"  diagnostic: {code}")
    for code in codes:
        lines.append(f"diagnostic: {code}")
    return "\n".join(lines) + "\n"


def blocked_local_plugin_discovery(product_id: str, code: str) -> dict[str, object]:
    return {
        "discoveryVersion": 1,
        "productId": product_id,
        "scopeId": None,
        "disposition": "blocked",
        "sourceCompleteness": {"product": "blocked", "catalog": "blocked"},
        "truncated": False,
        "sourceTruncation": "unknown",
        "totalMatchingRows": 0,
        "totalMatchingRowsKnown": False,
        "rows": [],
        "diagnosticCodes": [code],
        "ownerEvidence": {},
    }


def _matches_kind(row: dict[str, object], kind: LocalKind) -> bool:
    if kind == "all" or row.get("resourceKind") == kind:
        return True
    kinds = row.get("resourceKinds")
    return isinstance(kinds, list) and kind in kinds
