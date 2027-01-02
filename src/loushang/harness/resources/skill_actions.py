"""Host-owned Skill action capture, selection and authority."""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from loushang.harness.resources._skill_action_authority import (
    _verify_catalog_managed_skill_action,
)
from loushang.harness.resources.plugins._strict_json import (
    StrictPluginJsonCodec,
)
from loushang.plugin.protocol.skill_actions import (
    MAX_SKILL_ACTION_DOCUMENT_BYTES,
    MAX_SKILL_ACTION_SCRIPT_BYTES,
    SKILL_ACTION_DECLARATION_VERSION,
    SKILL_ACTION_DOCUMENT_VERSION,
    ManagedSkillActionDeclaration,
    SkillActionCodecError,
    SkillActionCwdPolicy,
    SkillActionDocument,
    SkillActionDocumentCodec,
    SkillActionEffect,
    SkillActionEffectKind,
    SkillActionRuntime,
    require_digest,
)

SkillActionSourceKind = Literal["native", "package"]

@dataclass(frozen=True, slots=True, init=False)
class SkillActionCatalogSelection:
    """Resource-owner-minted facts for one exact Catalog Skill selection."""

    catalog_generation: int
    catalog_snapshot_fingerprint: str
    candidate_fingerprint: str
    skill_content_digest: str
    source_kind: SkillActionSourceKind
    source_revision: str
    _owner_identity: object = field(repr=False, compare=False)

    def __init__(self) -> None:
        raise TypeError("Skill action Catalog selections are Resource-owner-minted")

    def _validate(self) -> None:
        if type(self._owner_identity) is not object:
            raise ValueError("Skill action Catalog owner identity is invalid")
        if type(self.catalog_generation) is not int or self.catalog_generation < 1:
            raise ValueError("Skill action Catalog generation must be positive")
        require_digest(
            self.catalog_snapshot_fingerprint,
            name="Skill action Catalog snapshot fingerprint",
        )
        require_digest(
            self.candidate_fingerprint,
            name="Skill action Catalog candidate fingerprint",
        )
        require_digest(self.skill_content_digest, name="Skill content digest")
        if self.source_kind not in {"native", "package"}:
            raise ValueError("Skill action Catalog source kind is unsupported")
        require_digest(
            self.source_revision,
            name="Skill action Catalog source revision",
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "candidateFingerprint": self.candidate_fingerprint,
            "catalogGeneration": self.catalog_generation,
            "catalogSnapshotFingerprint": self.catalog_snapshot_fingerprint,
            "skillContentDigest": self.skill_content_digest,
            "sourceKind": self.source_kind,
            "sourceRevision": self.source_revision,
        }


@dataclass(frozen=True, slots=True, init=False, weakref_slot=True)
class CatalogManagedSkillAction:
    """Opaque Resource-owner evidence for one captured Catalog action."""

    selection: SkillActionCatalogSelection
    declaration: ManagedSkillActionDeclaration
    action_document_digest: str
    skill_root: Path
    binding_source_fingerprint: str
    _script_body: bytes
    _source_capture_fingerprint: str = field(repr=False, compare=False)
    _owner_identity: object = field(repr=False, compare=False)
    _owner_seal: _CatalogActionOwnerSeal = field(repr=False, compare=False)
    _skill_root_identity: tuple[int, int] = field(repr=False, compare=False)

    def __init__(self) -> None:
        raise TypeError("Managed Skill action evidence is Resource-owner-minted")

    def read_script(self) -> bytes:
        self.verify()
        return self._script_body

    def verify(self) -> None:
        _verify_catalog_managed_skill_action(self)
        seal = getattr(self, "_owner_seal", None)
        if type(seal) is not _CatalogActionOwnerSeal:
            raise ValueError("Catalog action owner evidence is invalid")
        seal.verify(self)
        self.selection._validate()
        require_digest(
            self.action_document_digest,
            name="Skill action document digest",
        )
        if not isinstance(self.declaration, ManagedSkillActionDeclaration):
            raise TypeError("Catalog action declaration is invalid")
        if (
            not isinstance(self._script_body, bytes)
            or len(self._script_body) > MAX_SKILL_ACTION_SCRIPT_BYTES
            or hashlib.sha256(self._script_body).hexdigest()
            != self.declaration.script_digest
        ):
            raise ValueError("Catalog action script evidence is invalid")
        if self.binding_source_fingerprint != _catalog_action_binding_fingerprint(
            selection=self.selection,
            declaration=self.declaration,
            action_document_digest=self.action_document_digest,
        ):
            raise ValueError("Catalog action binding evidence is invalid")
        root = Path(self.skill_root)
        if not root.is_absolute() or not root.is_dir() or root.resolve() != root:
            raise ValueError("Catalog action Skill root evidence is invalid")
        metadata = os.stat(root, follow_symlinks=False)
        if (metadata.st_dev, metadata.st_ino) != self._skill_root_identity:
            raise ValueError("Catalog action Skill root identity changed")


@dataclass(frozen=True, slots=True, init=False)
class _CatalogActionOwnerSeal:
    """Identity-bound Resource-owner capability for one exact action object."""

    _action: CatalogManagedSkillAction = field(repr=False, compare=False)
    _owner_identity: object = field(repr=False, compare=False)
    _binding_source_fingerprint: str
    _script_digest: str
    _source_capture_fingerprint: str
    _skill_root: Path
    _skill_root_identity: tuple[int, int]

    def __init__(self) -> None:
        raise TypeError("Catalog action owner seals are Resource-owner-minted")

    def verify(self, action: CatalogManagedSkillAction) -> None:
        if (
            action is not self._action
            or action._owner_identity is not self._owner_identity
            or action.selection._owner_identity is not self._owner_identity
            or action.binding_source_fingerprint != self._binding_source_fingerprint
            or hashlib.sha256(action._script_body).hexdigest() != self._script_digest
            or action._source_capture_fingerprint != self._source_capture_fingerprint
            or action.skill_root != self._skill_root
            or action._skill_root_identity != self._skill_root_identity
        ):
            raise ValueError("Catalog action owner evidence is invalid")


@dataclass(frozen=True, slots=True)
class CapturedSkillAction:
    declaration: ManagedSkillActionDeclaration
    script_body: bytes

    def __post_init__(self) -> None:
        if not isinstance(self.declaration, ManagedSkillActionDeclaration):
            raise TypeError("Captured Skill action requires a declaration")
        if not isinstance(self.script_body, bytes):
            raise TypeError("Captured Skill action script must be bytes")
        if len(self.script_body) > MAX_SKILL_ACTION_SCRIPT_BYTES:
            raise ValueError("Captured Skill action script exceeds the byte limit")
        if (
            hashlib.sha256(self.script_body).hexdigest()
            != self.declaration.script_digest
        ):
            raise ValueError("Captured Skill action script digest does not match")


@dataclass(frozen=True, slots=True)
class SkillActionSourceCapture:
    """Resource-source-owned action sidecar and exact script capture."""

    source_kind: SkillActionSourceKind
    source_revision: str
    action_document_digest: str
    actions: tuple[CapturedSkillAction, ...]
    capture_fingerprint: str

    @classmethod
    def capture(
        cls,
        *,
        source_kind: SkillActionSourceKind,
        source_revision: str,
        action_document: bytes,
        actions: tuple[CapturedSkillAction, ...],
    ) -> SkillActionSourceCapture:
        if not isinstance(action_document, bytes):
            raise TypeError("Skill action document capture must be bytes")
        if len(action_document) > MAX_SKILL_ACTION_DOCUMENT_BYTES:
            raise ValueError("Skill action document exceeds the byte limit")
        document_digest = hashlib.sha256(action_document).hexdigest()
        return cls(
            source_kind=source_kind,
            source_revision=source_revision,
            action_document_digest=document_digest,
            actions=actions,
            capture_fingerprint=_skill_action_source_capture_fingerprint(
                source_kind=source_kind,
                source_revision=source_revision,
                action_document_digest=document_digest,
                actions=actions,
            ),
        )

    def __post_init__(self) -> None:
        if self.source_kind not in {"native", "package"}:
            raise ValueError("Skill action capture source kind is unsupported")
        require_digest(self.source_revision, name="Skill action source revision")
        require_digest(
            self.action_document_digest,
            name="Skill action document digest",
        )
        require_digest(
            self.capture_fingerprint,
            name="Skill action source capture fingerprint",
        )
        if not self.actions:
            raise ValueError("Skill action source capture must not be empty")
        if any(not isinstance(item, CapturedSkillAction) for item in self.actions):
            raise TypeError("Skill action source capture contains invalid actions")
        identities = tuple(item.declaration.action_id for item in self.actions)
        if identities != tuple(sorted(identities)) or len(identities) != len(
            set(identities)
        ):
            raise ValueError("Captured Skill actions must be sorted and unique")
        if self.capture_fingerprint != _skill_action_source_capture_fingerprint(
            source_kind=self.source_kind,
            source_revision=self.source_revision,
            action_document_digest=self.action_document_digest,
            actions=self.actions,
        ):
            raise ValueError("Skill action source capture fingerprint does not match")


def _catalog_action_binding_fingerprint(
    *,
    selection: SkillActionCatalogSelection,
    declaration: ManagedSkillActionDeclaration,
    action_document_digest: str,
) -> str:
    return hashlib.sha256(
        StrictPluginJsonCodec.encode(
            {
                "action": declaration.to_dict(),
                "actionDocumentDigest": action_document_digest,
                "domain": "loushang.catalog-managed-skill-action/v1",
                "selection": selection.to_dict(),
            }
        )
    ).hexdigest()


def _skill_action_source_capture_fingerprint(
    *,
    source_kind: SkillActionSourceKind,
    source_revision: str,
    action_document_digest: str,
    actions: tuple[CapturedSkillAction, ...],
) -> str:
    return hashlib.sha256(
        StrictPluginJsonCodec.encode(
            {
                "actionDocumentDigest": action_document_digest,
                "actions": [item.declaration.to_dict() for item in actions],
                "domain": "loushang.skill-action-source-capture/v1",
                "sourceKind": source_kind,
                "sourceRevision": source_revision,
            }
        )
    ).hexdigest()


__all__ = [
    "CatalogManagedSkillAction",
    "CapturedSkillAction",
    "MAX_SKILL_ACTION_DOCUMENT_BYTES",
    "MAX_SKILL_ACTION_SCRIPT_BYTES",
    "SKILL_ACTION_DECLARATION_VERSION",
    "SKILL_ACTION_DOCUMENT_VERSION",
    "ManagedSkillActionDeclaration",
    "SkillActionCatalogSelection",
    "SkillActionCodecError",
    "SkillActionCwdPolicy",
    "SkillActionDocument",
    "SkillActionDocumentCodec",
    "SkillActionEffect",
    "SkillActionEffectKind",
    "SkillActionRuntime",
    "SkillActionSourceCapture",
    "SkillActionSourceKind",
]
