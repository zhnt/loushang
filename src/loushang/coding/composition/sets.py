"""Coding-owned Product composition-set policy.

The records in this module are inert Product requests.  They neither mutate
Plugin desired state nor resolve, admit, mount, publish, or retire a Plugin.
Those effects remain with the existing management, selection, owner, Catalog,
and Session Graph authorities.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, cast

from loushang.coding.composition.capabilities import (
    CODING_ARCH_CAPABILITY,
    CODING_LSP_CAPABILITY,
)
from loushang.harness.config.agent import CapabilityMountMode
from loushang.harness.session.composition_evidence import (
    CompositionPluginKind,
    _CompositionPluginRequestRecord,
    _CompositionSetPlanRecord,
)

CODING_COMPOSITION_SET_PLAN_VERSION = 1
CODING_KERNEL_PROMPT_REVISION = "coding-kernel-prompt-v1"
_COMPOSITION_PLAN_DIGEST_DOMAIN = b"loushang.coding-composition-set-plan/v1\0"

CodingCompositionSetId = Literal[
    "coding-minimal",
    "coding-standard",
    "coding-architecture",
]
CodingCompositionPluginKind = CompositionPluginKind

_COMPOSITION_SET_IDS = frozenset(
    {"coding-minimal", "coding-standard", "coding-architecture"}
)


@dataclass(frozen=True, order=True, slots=True)
class CodingCompositionPluginRequest(_CompositionPluginRequestRecord):
    """One inert first-party Plugin request from a Coding composition set."""

    plugin_id: str
    plugin_kind: CodingCompositionPluginKind
    required: bool
    capability_id: str | None = None
    mount_mode: CapabilityMountMode | None = None

    _product_label = "Coding"


@dataclass(frozen=True, slots=True)
class CodingCompositionSetPlan(
    _CompositionSetPlanRecord[CodingCompositionSetId, CodingCompositionPluginRequest]
):
    """Canonical, flattened Product request with set-expansion provenance."""

    set_id: CodingCompositionSetId
    composition_chain: tuple[CodingCompositionSetId, ...]
    plugin_requests: tuple[CodingCompositionPluginRequest, ...]
    kernel_prompt_revision: str = CODING_KERNEL_PROMPT_REVISION
    plan_version: int = CODING_COMPOSITION_SET_PLAN_VERSION

    _product_label = "Coding"
    _set_ids = _COMPOSITION_SET_IDS
    _minimal_set_id = "coding-minimal"
    _request_type = CodingCompositionPluginRequest
    _schema_version = CODING_COMPOSITION_SET_PLAN_VERSION
    _digest_domain = _COMPOSITION_PLAN_DIGEST_DOMAIN


_CODING_BASE = CodingCompositionPluginRequest(
    plugin_id="coding.base",
    plugin_kind="resource",
    required=True,
)
_CODING_LSP = CodingCompositionPluginRequest(
    plugin_id="coding.lsp.default",
    plugin_kind="capability_provider",
    required=False,
    capability_id=CODING_LSP_CAPABILITY,
    mount_mode="on_demand",
)
_CODING_ARCH = CodingCompositionPluginRequest(
    plugin_id="coding.arch.default",
    plugin_kind="capability_provider",
    required=False,
    capability_id=CODING_ARCH_CAPABILITY,
    mount_mode="on_demand",
)

_PLANS: dict[CodingCompositionSetId, CodingCompositionSetPlan] = {
    "coding-minimal": CodingCompositionSetPlan(
        set_id="coding-minimal",
        composition_chain=("coding-minimal",),
        plugin_requests=(),
    ),
    "coding-standard": CodingCompositionSetPlan(
        set_id="coding-standard",
        composition_chain=("coding-minimal", "coding-standard"),
        plugin_requests=tuple(sorted((_CODING_BASE, _CODING_LSP))),
    ),
    "coding-architecture": CodingCompositionSetPlan(
        set_id="coding-architecture",
        composition_chain=(
            "coding-minimal",
            "coding-standard",
            "coding-architecture",
        ),
        plugin_requests=tuple(sorted((_CODING_BASE, _CODING_LSP, _CODING_ARCH))),
    ),
}


def resolve_coding_composition_set(
    set_id: str = "coding-standard",
) -> CodingCompositionSetPlan:
    """Resolve one exact Product-authored set without performing live effects."""

    if not isinstance(set_id, str):
        raise TypeError("Coding composition set id must be a string")
    if set_id != set_id.strip():
        raise ValueError(f"Unsupported Coding composition set: {set_id!r}")
    try:
        return _PLANS[cast(CodingCompositionSetId, set_id)]
    except KeyError as exc:
        raise ValueError(f"Unsupported Coding composition set: {set_id!r}") from exc


def infer_coding_composition_set(
    configured_capabilities: object,
) -> CodingCompositionSetId:
    """Preserve the ordinary CLI's historical Arch-key inference."""

    if isinstance(configured_capabilities, Mapping) and "coding.arch" in configured_capabilities:
        return "coding-architecture"
    return "coding-standard"


__all__ = [
    "CODING_COMPOSITION_SET_PLAN_VERSION",
    "CODING_KERNEL_PROMPT_REVISION",
    "CodingCompositionPluginRequest",
    "CodingCompositionSetId",
    "CodingCompositionSetPlan",
    "infer_coding_composition_set",
    "resolve_coding_composition_set",
]
