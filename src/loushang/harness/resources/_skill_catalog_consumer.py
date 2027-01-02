"""Exact-generation typed Skill projection over the Resource Catalog."""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Protocol

from loushang.harness.resources._catalog_projection import ResourceCatalogProjection
from loushang.harness.resources._catalog_records import (
    LoadedResource,
    ResourceCandidateSummary,
    ResourceCatalogDiagnostic,
    ResourceCatalogSnapshot,
    ResourceIdentity,
    ResourceLoadHandle,
    ResourceLoadReceipt,
)
from loushang.harness.resources._skill_action_authority import (
    _CatalogActionOwnerBinding,
    _CatalogActionOwnerCapability,
    _CatalogActionOwnerLiveness,
    _consume_catalog_action_owner_binding,
    _register_catalog_managed_skill_action,
)
from loushang.harness.resources._skill_catalog_status import (
    SkillCatalogStatusProjection,
    SkillCatalogStatusSummary,
)
from loushang.harness.resources._skill_discovery_evidence import SkillDiscoveryEvidence
from loushang.harness.resources.skill_actions import (
    MAX_SKILL_ACTION_SCRIPT_BYTES,
    CatalogManagedSkillAction,
    ManagedSkillActionDeclaration,
    SkillActionCatalogSelection,
    SkillActionSourceCapture,
    _catalog_action_binding_fingerprint,
    _CatalogActionOwnerSeal,
)
from loushang.harness.resources.types import (
    ResourceSourceKind,
    ResourceSourceScope,
    RevisionResourceRef,
    SkillDescriptor,
)

_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")


class SkillCatalogConsumerError(RuntimeError):
    """Fail-closed typed Skill projection or load failure."""


class _ResourceCatalogLoadConsumer(Protocol):
    @property
    def snapshot(self) -> ResourceCatalogSnapshot: ...

    @property
    def skill_projection(self) -> EffectiveSkillCatalogProjection: ...

    def load_handle(self, identity: ResourceIdentity) -> ResourceLoadHandle: ...

    async def load(self, handle: ResourceLoadHandle) -> LoadedResource: ...


@dataclass(frozen=True, slots=True)
class SkillCatalogSummary:
    """Body-free Skill metadata pinned to one exact Catalog generation."""

    catalog_generation: int
    catalog_snapshot_fingerprint: str
    activation_policy_fingerprint: str
    candidate_fingerprint: str
    identity: ResourceIdentity
    name: str
    canonical_name: str
    description: str | None
    enabled: bool
    model_invocable: bool
    media_type: str
    expected_content_digest: str
    expected_content_length: int
    source_path: Path
    source_root: Path | None
    source_kind: ResourceSourceKind
    source_scope: ResourceSourceScope
    source_root_order: int
    source: str
    diagnostics: tuple[ResourceCatalogDiagnostic, ...]
    declared_id: str | None
    revision_ref: RevisionResourceRef | None

    def __post_init__(self) -> None:
        if self.catalog_generation < 1:
            raise ValueError("Skill summary Catalog generation must be positive")
        if (
            not isinstance(self.activation_policy_fingerprint, str)
            or _SHA256_RE.fullmatch(self.activation_policy_fingerprint) is None
        ):
            raise ValueError(
                "Skill summary activation-policy fingerprint must be a digest"
            )
        if self.identity.resource_kind != "skill":
            raise ValueError("Skill summary identity must name a Skill")
        if self.identity.public_id == "":
            raise ValueError("Skill summary public id must not be empty")
        if not self.name or not self.canonical_name:
            raise ValueError("Skill summary names must not be empty")
        if self.expected_content_length < 0:
            raise ValueError("Skill summary body length cannot be negative")

    @property
    def id(self) -> str:
        return self.identity.public_id

    @property
    def disable_model_invocation(self) -> bool:
        return not self.model_invocable


@dataclass(frozen=True, slots=True)
class SkillCatalogActionSource:
    candidate_fingerprint: str
    skill_root: Path
    capture: SkillActionSourceCapture

    def __post_init__(self) -> None:
        if _SHA256_RE.fullmatch(self.candidate_fingerprint) is None:
            raise ValueError("Skill action source candidate must be a digest")
        if not isinstance(self.capture, SkillActionSourceCapture):
            raise TypeError("Skill action source requires a Resource capture")
        root = Path(self.skill_root)
        if not root.is_absolute() or not root.is_dir():
            raise ValueError("Skill action source root must be an absolute directory")
        object.__setattr__(self, "skill_root", root.resolve(strict=True))


@dataclass(frozen=True, slots=True)
class EffectiveSkillCatalogProjection:
    """Body-free effective Skill view owned by one Catalog generation."""

    catalog_generation: int
    catalog_snapshot_fingerprint: str
    skills: tuple[SkillCatalogSummary, ...]
    managed_action_sources: tuple[SkillCatalogActionSource, ...] = field(
        default=(),
        repr=False,
    )

    def __post_init__(self) -> None:
        if self.catalog_generation < 1:
            raise ValueError("Skill projection Catalog generation must be positive")
        if any(
            skill.catalog_generation != self.catalog_generation
            or skill.catalog_snapshot_fingerprint != self.catalog_snapshot_fingerprint
            for skill in self.skills
        ):
            raise ValueError("Skill projection summaries must share one Catalog")
        identities = tuple(skill.identity for skill in self.skills)
        candidates = tuple(skill.candidate_fingerprint for skill in self.skills)
        if len(set(identities)) != len(identities):
            raise ValueError("Skill projection identities must be unique")
        if len(set(candidates)) != len(candidates):
            raise ValueError("Skill projection candidates must be unique")
        action_candidates = tuple(
            item.candidate_fingerprint for item in self.managed_action_sources
        )
        if (
            any(
                not isinstance(item, SkillCatalogActionSource)
                for item in self.managed_action_sources
            )
            or len(action_candidates) != len(set(action_candidates))
            or not set(action_candidates).issubset(candidates)
        ):
            raise ValueError("Skill action sources must belong to this projection")


@dataclass(frozen=True, slots=True)
class SkillCatalogLoadHandle:
    """Skill-narrowed wrapper around one owner-minted Resource load handle."""

    catalog_generation: int
    catalog_snapshot_fingerprint: str
    candidate_fingerprint: str
    identity: ResourceIdentity
    resource_handle: ResourceLoadHandle

    def __post_init__(self) -> None:
        if self.identity.resource_kind != "skill":
            raise ValueError("Skill load handle must name a Skill")
        handle = self.resource_handle
        if (
            handle.catalog_generation != self.catalog_generation
            or handle.snapshot_fingerprint != self.catalog_snapshot_fingerprint
            or handle.candidate_fingerprint != self.candidate_fingerprint
            or handle.identity != self.identity
        ):
            raise ValueError("Skill load handle does not match its Resource handle")


@dataclass(frozen=True, slots=True)
class LoadedSkillBody:
    """Validated Skill bytes, UTF-8 content, and exact Resource receipt."""

    summary: SkillCatalogSummary
    receipt: ResourceLoadReceipt
    body: bytes
    content: str

    def __post_init__(self) -> None:
        if self.receipt.candidate_fingerprint != self.summary.candidate_fingerprint:
            raise ValueError("Loaded Skill receipt names another candidate")
        if self.receipt.catalog_generation != self.summary.catalog_generation:
            raise ValueError("Loaded Skill receipt names another generation")
        if (
            self.receipt.snapshot_fingerprint
            != self.summary.catalog_snapshot_fingerprint
        ):
            raise ValueError("Loaded Skill receipt names another Catalog snapshot")
        if (
            self.receipt.schema_id != self.summary.identity.schema_id
            or self.receipt.schema_version != self.summary.identity.schema_version
        ):
            raise ValueError("Loaded Skill receipt names another schema")
        if self.receipt.media_type != self.summary.media_type:
            raise ValueError("Loaded Skill receipt names another media type")
        if (
            self.receipt.content_digest != self.summary.expected_content_digest
            or self.receipt.content_length != self.summary.expected_content_length
        ):
            raise ValueError("Loaded Skill receipt names another body identity")
        if self.body.decode("utf-8") != self.content:
            raise ValueError("Loaded Skill content does not match its bytes")


class SkillCatalogConsumer:
    """Read-only Skill view derived from one captured Resource generation."""

    def __init__(self, catalog: _ResourceCatalogLoadConsumer) -> None:
        self._initialize(catalog)
        if self._managed_action_sources:
            raise TypeError(
                "Catalog managed actions require owner-constructed Skill consumer"
            )

    def _initialize(self, catalog: _ResourceCatalogLoadConsumer) -> None:
        snapshot = catalog.snapshot
        projection = catalog.skill_projection
        if not isinstance(snapshot, ResourceCatalogSnapshot):
            raise TypeError("Skill Consumer requires a Resource Catalog snapshot")
        if not isinstance(projection, EffectiveSkillCatalogProjection):
            raise TypeError("Skill Consumer requires a body-free Skill projection")
        evidence = getattr(catalog, "discovery_evidence", None)
        if evidence is not None:
            if not isinstance(evidence, SkillDiscoveryEvidence):
                raise TypeError("Invalid Skill discovery evidence")
            evidence.validate_for(snapshot)
        if evidence is None and (
            not snapshot.complete or snapshot.catalog_contract_version != 2
        ):
            raise SkillCatalogConsumerError("Skill Consumer Catalog is incomplete")
        self._discovery_evidence = evidence
        if (
            projection.catalog_generation != snapshot.catalog_generation
            or projection.catalog_snapshot_fingerprint != snapshot.snapshot_fingerprint
        ):
            raise SkillCatalogConsumerError(
                "Skill projection belongs to another Catalog generation"
            )
        self._catalog = catalog
        self._catalog_snapshot = snapshot
        self._skill_projection = projection
        self._catalog_generation = snapshot.catalog_generation
        self._snapshot_fingerprint = snapshot.snapshot_fingerprint
        self._skills = projection.skills
        self._candidates = _bind_projection_to_snapshot(
            snapshot=snapshot,
            projection=projection,
        )
        self._managed_action_sources = {
            item.candidate_fingerprint: item
            for item in projection.managed_action_sources
        }
        status_projection = getattr(catalog, "skill_status_projection", None)
        if status_projection is None:
            self._skill_statuses: tuple[SkillCatalogStatusSummary, ...] | None = None
        else:
            if not isinstance(status_projection, SkillCatalogStatusProjection):
                raise TypeError(
                    "Skill Consumer requires a body-free Skill status projection"
                )
            self._skill_statuses = _bind_status_projection_to_snapshot(
                snapshot=snapshot,
                effective_projection=projection,
                status_projection=status_projection,
            )
        self._managed_action_owner_identity: object | None = None
        self._managed_action_owner_capability: _CatalogActionOwnerCapability | None = (
            None
        )
        self._managed_action_owner_liveness: _CatalogActionOwnerLiveness | None = None

    @classmethod
    def _from_resource_owner(
        cls,
        catalog: _ResourceCatalogLoadConsumer,
        *,
        _action_owner_binding: _CatalogActionOwnerBinding | None = None,
    ) -> SkillCatalogConsumer:
        consumer = cls.__new__(cls)
        consumer._initialize(catalog)
        if consumer._managed_action_sources:
            if type(_action_owner_binding) is not _CatalogActionOwnerBinding:
                raise TypeError(
                    "Catalog managed actions require owner construction evidence"
                )
            owner_identity, capability, liveness = (
                _consume_catalog_action_owner_binding(
                    _action_owner_binding,
                    projection=consumer._skill_projection,
                )
            )
            consumer._managed_action_owner_identity = owner_identity
            consumer._managed_action_owner_capability = capability
            consumer._managed_action_owner_liveness = liveness
        elif _action_owner_binding is not None:
            raise TypeError("Read-only Skill consumer received action owner evidence")
        return consumer

    @property
    def catalog_generation(self) -> int:
        return self._catalog_generation

    @property
    def catalog_snapshot_fingerprint(self) -> str:
        return self._snapshot_fingerprint

    def list_effective_skills(self) -> tuple[SkillCatalogSummary, ...]:
        """Return only Catalog-effective Skills from this first read slice."""

        return self._skills

    def discovery_report(self) -> dict[str, object]:
        if self._discovery_evidence is None:
            return {
                "version": 1,
                "complete": self._catalog_snapshot.complete,
                "roots": [],
            }
        self._discovery_evidence.validate_for(self._catalog_snapshot)
        report = self._discovery_evidence.report()
        report["diagnostics"] = [
            item.to_payload()
            for item in self._catalog_snapshot.diagnostics
            if item.code != "skill_discovery_coverage"
        ]
        return report

    def list_skill_statuses(
        self, *, include_suppressed: bool = False
    ) -> tuple[SkillCatalogStatusSummary, ...]:
        """Return every Catalog Skill candidate from an exact-v4 capture."""

        statuses = self._skill_statuses
        if statuses is None:
            raise SkillCatalogConsumerError(
                "Skill status projection is not available from this Catalog capture"
            )
        return (
            statuses
            if include_suppressed
            else tuple(
                item for item in statuses if item.status != "suppressed_incomplete"
            )
        )

    def unavailable_reason(self, name: str) -> str:
        for status in self.list_skill_statuses(include_suppressed=True):
            if name in {
                status.name,
                status.id,
                status.canonical_name,
                str(status.source_path),
            }:
                return status.status_reason
        if self._discovery_evidence is not None:
            if any(
                item.status != "complete_within_policy"
                for item in self._discovery_evidence.coverage
            ):
                return "discovery_incomplete"
            if any(item.pruned for item in self._discovery_evidence.coverage):
                return "not_discovered_within_depth"
        return "not_discovered"

    def get_effective_skill(self, name: str) -> SkillCatalogSummary | None:
        if not isinstance(name, str) or not name:
            raise ValueError("Skill lookup name must not be empty")
        matches = tuple(
            skill
            for skill in self._skills
            if name
            in {
                skill.name,
                skill.id,
                skill.canonical_name,
                str(skill.source_path),
            }
        )
        if len(matches) > 1:
            raise SkillCatalogConsumerError("Skill lookup is ambiguous")
        return matches[0] if matches else None

    def load_handle(
        self,
        skill: SkillCatalogSummary | str,
    ) -> SkillCatalogLoadHandle:
        summary = self._resolve_owned_summary(skill)
        candidate = self._candidate_for_summary(summary)
        handle = self._catalog.load_handle(summary.identity)
        _validate_resource_handle(summary, candidate, handle)
        return SkillCatalogLoadHandle(
            catalog_generation=summary.catalog_generation,
            catalog_snapshot_fingerprint=summary.catalog_snapshot_fingerprint,
            candidate_fingerprint=summary.candidate_fingerprint,
            identity=summary.identity,
            resource_handle=handle,
        )

    async def load(self, handle: SkillCatalogLoadHandle) -> LoadedSkillBody:
        if not isinstance(handle, SkillCatalogLoadHandle):
            raise TypeError("Skill Consumer requires a Skill load handle")
        if (
            handle.catalog_generation != self._catalog_generation
            or handle.catalog_snapshot_fingerprint != self._snapshot_fingerprint
        ):
            raise SkillCatalogConsumerError(
                "Skill load handle belongs to another Catalog generation"
            )
        summary = self._summary_by_candidate(handle.candidate_fingerprint)
        if summary.identity != handle.identity:
            raise SkillCatalogConsumerError(
                "Skill load handle identity is inconsistent"
            )
        candidate = self._candidate_for_summary(summary)
        _validate_resource_handle(summary, candidate, handle.resource_handle)
        canonical_handle = self._catalog.load_handle(summary.identity)
        _validate_resource_handle(summary, candidate, canonical_handle)
        if canonical_handle != handle.resource_handle:
            raise SkillCatalogConsumerError(
                "Skill load handle is not the owner-minted exact handle"
            )
        loaded = await self._catalog.load(handle.resource_handle)
        _validate_loaded_resource(summary, handle.resource_handle, loaded)
        try:
            content = loaded.body.decode("utf-8")
        except UnicodeDecodeError as error:
            raise SkillCatalogConsumerError("Skill body is not valid UTF-8") from error
        return LoadedSkillBody(
            summary=summary,
            receipt=loaded.receipt,
            body=loaded.body,
            content=content,
        )

    def capture_managed_actions(
        self,
        skill: SkillCatalogSummary | str,
    ) -> tuple[CatalogManagedSkillAction, ...]:
        """Mint per-action evidence only from this captured Catalog projection."""

        summary = self._resolve_owned_summary(skill)
        source = self._managed_action_sources.get(summary.candidate_fingerprint)
        if source is None:
            return ()
        owner_capability = self._require_managed_action_owner_capability()
        owner_identity = self._managed_action_owner_identity
        assert owner_identity is not None
        actions: list[CatalogManagedSkillAction] = []
        for item in source.capture.actions:
            declaration = item.declaration
            script_body = item.script_body
            if not isinstance(declaration, ManagedSkillActionDeclaration):
                raise SkillCatalogConsumerError(
                    "Catalog action source contains an invalid declaration"
                )
            declaration = replace(declaration)
            if (
                not isinstance(script_body, bytes)
                or len(script_body) > MAX_SKILL_ACTION_SCRIPT_BYTES
                or hashlib.sha256(script_body).hexdigest() != declaration.script_digest
            ):
                raise SkillCatalogConsumerError(
                    "Catalog action source contains invalid script evidence"
                )
            selection = object.__new__(SkillActionCatalogSelection)
            object.__setattr__(
                selection,
                "catalog_generation",
                summary.catalog_generation,
            )
            object.__setattr__(
                selection,
                "catalog_snapshot_fingerprint",
                summary.catalog_snapshot_fingerprint,
            )
            object.__setattr__(
                selection,
                "candidate_fingerprint",
                summary.candidate_fingerprint,
            )
            object.__setattr__(
                selection,
                "skill_content_digest",
                summary.expected_content_digest,
            )
            object.__setattr__(selection, "source_kind", source.capture.source_kind)
            object.__setattr__(
                selection,
                "source_revision",
                source.capture.source_revision,
            )
            object.__setattr__(selection, "_owner_identity", owner_identity)
            selection._validate()
            binding_fingerprint = _catalog_action_binding_fingerprint(
                selection=selection,
                declaration=declaration,
                action_document_digest=source.capture.action_document_digest,
            )
            resolved_root = source.skill_root.resolve(strict=True)
            root_metadata = os.stat(resolved_root, follow_symlinks=False)
            root_identity = (root_metadata.st_dev, root_metadata.st_ino)
            action = object.__new__(CatalogManagedSkillAction)
            object.__setattr__(action, "selection", selection)
            object.__setattr__(action, "declaration", declaration)
            object.__setattr__(
                action,
                "action_document_digest",
                source.capture.action_document_digest,
            )
            object.__setattr__(action, "skill_root", resolved_root)
            object.__setattr__(
                action,
                "binding_source_fingerprint",
                binding_fingerprint,
            )
            object.__setattr__(action, "_script_body", bytes(script_body))
            object.__setattr__(
                action,
                "_source_capture_fingerprint",
                source.capture.capture_fingerprint,
            )
            object.__setattr__(action, "_owner_identity", owner_identity)
            object.__setattr__(action, "_skill_root_identity", root_identity)
            seal = object.__new__(_CatalogActionOwnerSeal)
            object.__setattr__(seal, "_action", action)
            object.__setattr__(seal, "_owner_identity", owner_identity)
            object.__setattr__(
                seal,
                "_binding_source_fingerprint",
                binding_fingerprint,
            )
            object.__setattr__(seal, "_script_digest", declaration.script_digest)
            object.__setattr__(
                seal,
                "_source_capture_fingerprint",
                source.capture.capture_fingerprint,
            )
            object.__setattr__(seal, "_skill_root", resolved_root)
            object.__setattr__(seal, "_skill_root_identity", root_identity)
            object.__setattr__(action, "_owner_seal", seal)
            _register_catalog_managed_skill_action(
                action,
                owner_capability=owner_capability,
            )
            action.verify()
            actions.append(action)
        return tuple(actions)

    def _require_managed_action_owner_capability(
        self,
    ) -> _CatalogActionOwnerCapability:
        capability = self._managed_action_owner_capability
        if capability is None:
            raise SkillCatalogConsumerError(
                "Catalog managed actions require Resource owner evidence"
            )
        return capability

    def _resolve_owned_summary(
        self,
        skill: SkillCatalogSummary | str,
    ) -> SkillCatalogSummary:
        if isinstance(skill, str):
            summary = self.get_effective_skill(skill)
            if summary is None:
                raise KeyError(skill)
            return summary
        if not isinstance(skill, SkillCatalogSummary):
            raise TypeError("Skill load requires a Skill summary or name")
        owned = self._summary_by_candidate(skill.candidate_fingerprint)
        if owned != skill:
            raise SkillCatalogConsumerError(
                "Skill summary belongs to another Catalog projection"
            )
        return owned

    def _summary_by_candidate(self, fingerprint: str) -> SkillCatalogSummary:
        for summary in self._skills:
            if summary.candidate_fingerprint == fingerprint:
                return summary
        raise SkillCatalogConsumerError("Skill candidate is not selected")

    def _candidate_for_summary(
        self,
        summary: SkillCatalogSummary,
    ) -> ResourceCandidateSummary:
        try:
            return self._candidates[summary.candidate_fingerprint]
        except KeyError as error:
            raise SkillCatalogConsumerError(
                "Skill candidate is not bound to the captured Catalog"
            ) from error


def build_effective_skill_catalog_projection(
    *,
    snapshot: ResourceCatalogSnapshot,
    projection: ResourceCatalogProjection,
    discovery_evidence: SkillDiscoveryEvidence | None = None,
) -> EffectiveSkillCatalogProjection:
    if not isinstance(snapshot, ResourceCatalogSnapshot):
        raise TypeError("Skill projection requires a Resource Catalog snapshot")
    if not isinstance(projection, ResourceCatalogProjection):
        raise TypeError("Skill projection requires a compatibility projection")
    if discovery_evidence is not None:
        discovery_evidence.validate_for(snapshot)
    if discovery_evidence is None and (
        not snapshot.complete or snapshot.catalog_contract_version != 2
    ):
        raise SkillCatalogConsumerError("Skill projection Catalog is incomplete")
    if (
        projection.catalog_generation != snapshot.catalog_generation
        or projection.catalog_snapshot_fingerprint != snapshot.snapshot_fingerprint
    ):
        raise SkillCatalogConsumerError(
            "Skill compatibility projection belongs to another Catalog generation"
        )
    effective_by_identity = {
        entry.identity: entry
        for entry in snapshot.effective_entries
        if entry.identity.resource_kind == "skill"
    }
    summaries: list[SkillCatalogSummary] = []
    managed_action_sources: list[SkillCatalogActionSource] = []
    for binding in projection.selected_bindings:
        if binding.resource_kind != "skill":
            continue
        descriptor = binding.descriptor
        if not isinstance(descriptor, SkillDescriptor):
            raise SkillCatalogConsumerError("Skill projection descriptor is invalid")
        candidate = snapshot.candidate_by_fingerprint(binding.candidate_fingerprint)
        effective = effective_by_identity.get(candidate.identity)
        if (
            effective is None
            or candidate.candidate_fingerprint
            != effective.primary_candidate_fingerprint
            or candidate.candidate_fingerprint not in effective.candidate_fingerprints
        ):
            raise SkillCatalogConsumerError(
                "Skill projection is not effective in its Catalog"
            )
        if (
            candidate.expected_content_digest is None
            or candidate.expected_content_length is None
        ):
            raise SkillCatalogConsumerError("Selected Skill has no body identity")
        summaries.append(
            SkillCatalogSummary(
                catalog_generation=snapshot.catalog_generation,
                catalog_snapshot_fingerprint=snapshot.snapshot_fingerprint,
                activation_policy_fingerprint=(snapshot.activation_policy_fingerprint),
                candidate_fingerprint=candidate.candidate_fingerprint,
                identity=candidate.identity,
                name=descriptor.name,
                canonical_name=(descriptor.canonical_name or descriptor.name),
                description=descriptor.description,
                enabled=effective.enabled,
                model_invocable=effective.model_invocable,
                media_type=candidate.media_type,
                expected_content_digest=candidate.expected_content_digest,
                expected_content_length=candidate.expected_content_length,
                source_path=descriptor.source_path,
                source_root=descriptor.source_root,
                source_kind=descriptor.source_kind,
                source_scope=descriptor.source_scope,
                source_root_order=descriptor.source_root_order,
                source=descriptor.source,
                diagnostics=candidate.diagnostics,
                declared_id=descriptor.declared_id,
                revision_ref=descriptor.revision_ref,
            )
        )
        if descriptor.managed_action_source is not None:
            expected_action_source_kind = (
                "package" if candidate.source_class == "external_package" else "native"
            )
            if (
                descriptor.managed_action_source.source_kind
                != expected_action_source_kind
            ):
                raise SkillCatalogConsumerError(
                    "Skill action source class does not match its Catalog candidate"
                )
            managed_action_sources.append(
                SkillCatalogActionSource(
                    candidate_fingerprint=candidate.candidate_fingerprint,
                    skill_root=descriptor.source_path.parent,
                    capture=descriptor.managed_action_source,
                )
            )
    if len(summaries) != len(effective_by_identity):
        raise SkillCatalogConsumerError(
            "Catalog Skill selection and projection do not match"
        )
    return EffectiveSkillCatalogProjection(
        catalog_generation=snapshot.catalog_generation,
        catalog_snapshot_fingerprint=snapshot.snapshot_fingerprint,
        skills=tuple(summaries),
        managed_action_sources=tuple(managed_action_sources),
    )


def _validate_resource_handle(
    summary: SkillCatalogSummary,
    candidate: ResourceCandidateSummary,
    handle: ResourceLoadHandle,
) -> None:
    if (
        handle.catalog_generation != summary.catalog_generation
        or handle.snapshot_fingerprint != summary.catalog_snapshot_fingerprint
        or handle.candidate_fingerprint != summary.candidate_fingerprint
        or handle.identity != summary.identity
        or handle.schema_id != summary.identity.schema_id
        or handle.schema_version != summary.identity.schema_version
        or handle.media_type != summary.media_type
        or handle.expected_content_digest != summary.expected_content_digest
        or handle.expected_content_length != summary.expected_content_length
        or handle.source_generation_ref != candidate.source_generation_ref
        or handle.opaque_locator != candidate.opaque_locator
    ):
        raise SkillCatalogConsumerError(
            "Resource load handle does not match the selected Skill"
        )


def _bind_projection_to_snapshot(
    *,
    snapshot: ResourceCatalogSnapshot,
    projection: EffectiveSkillCatalogProjection,
) -> dict[str, ResourceCandidateSummary]:
    effective_by_identity = {
        entry.identity: entry
        for entry in snapshot.effective_entries
        if entry.identity.resource_kind == "skill"
    }
    candidates: dict[str, ResourceCandidateSummary] = {}
    for summary in projection.skills:
        try:
            candidate = snapshot.candidate_by_fingerprint(summary.candidate_fingerprint)
        except KeyError as error:
            raise SkillCatalogConsumerError(
                "Skill projection names a foreign Catalog candidate"
            ) from error
        effective = effective_by_identity.get(summary.identity)
        if (
            effective is None
            or effective.primary_candidate_fingerprint != summary.candidate_fingerprint
            or candidate.identity != summary.identity
            or candidate.canonical_name != summary.canonical_name
            or candidate.description != summary.description
            or candidate.media_type != summary.media_type
            or candidate.expected_content_digest != summary.expected_content_digest
            or candidate.expected_content_length != summary.expected_content_length
            or candidate.source_class != summary.source_kind
            or candidate.scope_id != summary.source_scope
            or candidate.source_root_order != summary.source_root_order
            or candidate.diagnostics != summary.diagnostics
            or effective.enabled != summary.enabled
            or effective.model_invocable != summary.model_invocable
        ):
            raise SkillCatalogConsumerError(
                "Skill projection facts do not match the captured Catalog"
            )
        candidates[candidate.candidate_fingerprint] = candidate
    if len(candidates) != len(effective_by_identity):
        raise SkillCatalogConsumerError(
            "Skill projection does not cover the effective Catalog Skills"
        )
    return candidates


def _bind_status_projection_to_snapshot(
    *,
    snapshot: ResourceCatalogSnapshot,
    effective_projection: EffectiveSkillCatalogProjection,
    status_projection: SkillCatalogStatusProjection,
) -> tuple[SkillCatalogStatusSummary, ...]:
    if (
        status_projection.catalog_generation != snapshot.catalog_generation
        or status_projection.catalog_snapshot_fingerprint
        != snapshot.snapshot_fingerprint
    ):
        raise SkillCatalogConsumerError(
            "Skill status projection belongs to another Catalog generation"
        )
    skill_candidates = {
        candidate.candidate_fingerprint: candidate
        for candidate in snapshot.candidate_summaries
        if candidate.identity.resource_kind == "skill"
    }
    decisions_by_candidate = {
        fingerprint: decision
        for decision in snapshot.merge_decisions
        if decision.identity.resource_kind == "skill"
        for fingerprint in decision.candidate_fingerprints
    }
    effective_by_identity = {
        entry.identity: entry
        for entry in snapshot.effective_entries
        if entry.identity.resource_kind == "skill"
    }
    seen: set[str] = set()
    for status in status_projection.skills:
        candidate = skill_candidates.get(status.candidate_fingerprint)
        decision = decisions_by_candidate.get(status.candidate_fingerprint)
        if candidate is None or decision is None:
            raise SkillCatalogConsumerError(
                "Skill status projection names a foreign Catalog candidate"
            )
        effective = effective_by_identity.get(candidate.identity)
        expected_effective = (
            status.candidate_fingerprint in decision.effective_candidate_fingerprints
        )
        expected_primary = (
            status.candidate_fingerprint == decision.winner_candidate_fingerprint
        )
        expected_model_invocable = bool(
            expected_effective and effective is not None and effective.model_invocable
        )
        if (
            status.identity != candidate.identity
            or status.canonical_name != candidate.canonical_name
            or status.description != candidate.description
            or status.declared_enabled != candidate.invocation_policy.enabled
            or status.declared_model_invocable
            != candidate.invocation_policy.model_invocable
            or status.effective != expected_effective
            or status.primary != expected_primary
            or status.model_invocable != expected_model_invocable
            or status.status_reason != decision.reason
            or status.media_type != candidate.media_type
            or status.expected_content_digest != candidate.expected_content_digest
            or status.expected_content_length != candidate.expected_content_length
            or status.source_kind != candidate.source_class
            or status.source_scope != candidate.scope_id
            or status.source_root_order != candidate.source_root_order
            or status.diagnostics != candidate.diagnostics
        ):
            raise SkillCatalogConsumerError(
                "Skill status facts do not match the captured Catalog"
            )
        seen.add(status.candidate_fingerprint)
    if seen != set(skill_candidates):
        raise SkillCatalogConsumerError(
            "Skill status projection does not cover the Catalog candidates"
        )
    effective_candidates = {
        status.candidate_fingerprint
        for status in status_projection.skills
        if status.effective and status.primary
    }
    if effective_candidates != {
        summary.candidate_fingerprint for summary in effective_projection.skills
    }:
        raise SkillCatalogConsumerError(
            "Skill status and effective projections do not select the same Skills"
        )
    return status_projection.skills


def _validate_loaded_resource(
    summary: SkillCatalogSummary,
    handle: ResourceLoadHandle,
    loaded: LoadedResource,
) -> None:
    receipt = loaded.receipt
    if (
        receipt.catalog_generation != handle.catalog_generation
        or receipt.snapshot_fingerprint != handle.snapshot_fingerprint
        or receipt.candidate_fingerprint != handle.candidate_fingerprint
        or receipt.source_generation_ref != handle.source_generation_ref
        or receipt.schema_id != handle.schema_id
        or receipt.schema_version != handle.schema_version
        or receipt.media_type != handle.media_type
        or receipt.content_digest != handle.expected_content_digest
        or receipt.content_length != handle.expected_content_length
    ):
        raise SkillCatalogConsumerError(
            "Loaded Resource receipt does not match the owner-minted Skill handle"
        )
    if (
        receipt.content_digest != summary.expected_content_digest
        or receipt.content_length != summary.expected_content_length
    ):
        raise SkillCatalogConsumerError(
            "Loaded Resource receipt does not match the selected Skill body"
        )


__all__ = [
    "LoadedSkillBody",
    "EffectiveSkillCatalogProjection",
    "SkillCatalogConsumer",
    "SkillCatalogConsumerError",
    "SkillCatalogLoadHandle",
    "SkillCatalogSummary",
    "build_effective_skill_catalog_projection",
]
