"""Resource and managed action intents."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from loushang.plugin.protocol.resource_item import ResourceItemLocatorKind
from loushang.plugin.protocol.skill_actions import (
    ManagedSkillActionDeclaration,
    SkillActionCwdPolicy,
    SkillActionEffect,
    SkillActionEffectKind,
    SkillActionRuntime,
)


@dataclass(frozen=True, slots=True)
class ResourceItemSpec:
    """Immutable author intent for one Resource Catalog item."""

    contribution_id: str
    locator: str
    locator_kind: ResourceItemLocatorKind
    media_type: str
    owner_namespace: str
    resource_kind: Literal["asset", "method", "prompt", "skill", "source", "theme"]
    schema_id: str
    schema_version: int
    actions: tuple[ManagedSkillActionDeclaration, ...] = ()

    def __post_init__(self) -> None:
        if type(self.owner_namespace) is not str:
            raise TypeError("Resource owner reference must be a string")
        actions = tuple(self.actions)
        if any(not isinstance(item, ManagedSkillActionDeclaration) for item in actions):
            raise TypeError(
                "Resource Skill actions must be managed action declarations"
            )
        identities = tuple(item.action_id for item in actions)
        if identities != tuple(sorted(identities)) or len(identities) != len(
            set(identities)
        ):
            raise ValueError("Resource Skill actions must be sorted and unique")
        if actions and self.resource_kind != "skill":
            raise ValueError("Only Skill Resources may declare managed actions")
        object.__setattr__(self, "actions", actions)


class _ResourceAuthoring:
    __slots__ = ()

    @staticmethod
    def theme(
        *,
        contribution_id: str,
        locator: str,
    ) -> ResourceItemSpec:
        """Declare one v1 JSON Theme for a Product with a Theme consumer."""

        return ResourceItemSpec(
            contribution_id=contribution_id,
            locator=locator,
            locator_kind="file",
            media_type="application/json",
            owner_namespace="resources.theme",
            resource_kind="theme",
            schema_id="loushang.resource.theme",
            schema_version=1,
        )

    @staticmethod
    def prompt(
        *,
        contribution_id: str,
        locator: str,
    ) -> ResourceItemSpec:
        """Declare one Markdown Prompt file for a Product that admits it."""

        return ResourceItemSpec(
            contribution_id=contribution_id,
            locator=locator,
            locator_kind="file",
            media_type="text/markdown",
            owner_namespace="resources.prompt",
            resource_kind="prompt",
            schema_id="loushang.resource.prompt",
            schema_version=1,
        )

    @staticmethod
    def skill(
        *,
        contribution_id: str,
        locator: str,
        owner_namespace: str = "resources.skill",
        media_type: str = "text/markdown",
        schema_id: str = "loushang.resource.skill",
        schema_version: int = 1,
        actions: Sequence[ManagedSkillActionDeclaration] = (),
    ) -> ResourceItemSpec:
        """Declare a ``SKILL.md`` directory as one Catalog Resource item."""

        return ResourceItemSpec(
            contribution_id=contribution_id,
            locator=locator,
            locator_kind="directory",
            media_type=media_type,
            owner_namespace=owner_namespace,
            resource_kind="skill",
            schema_id=schema_id,
            schema_version=schema_version,
            actions=tuple(actions),
        )


resource = _ResourceAuthoring()


def skill_action_effect(
    *,
    kind: SkillActionEffectKind,
    target: str,
) -> SkillActionEffect:
    """Declare one policy-visible effect beyond the implicit process launch."""

    return SkillActionEffect(kind=kind, target=target)


def skill_action(
    *,
    id: str,
    script: str,
    script_digest: str,
    runtime: SkillActionRuntime,
    argv: Sequence[str] = (),
    cwd: SkillActionCwdPolicy = "skill",
    environment: Sequence[tuple[str, str]] = (),
    effects: Sequence[SkillActionEffect] = (),
) -> ManagedSkillActionDeclaration:
    """Declare an exact, contained, approval-gated Skill script action."""

    return ManagedSkillActionDeclaration(
        action_id=id,
        script=script,
        script_digest=script_digest,
        runtime=runtime,
        argv=tuple(argv),
        cwd_policy=cwd,
        environment=tuple(environment),
        effects=tuple(effects),
    )
