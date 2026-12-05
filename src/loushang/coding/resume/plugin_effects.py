"""Shared Coding Resume Plugin admission checks, without UI construction."""

from __future__ import annotations

from collections.abc import Mapping

from loushang.coding.composition.capabilities import (
    CODING_LSP_CAPABILITY,
    coding_capability_mount_mode,
)
from loushang.coding.composition.capability_specs import CODING_CAPABILITY_PLUGIN_IDS
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.harness.approval._plugin_resume_parents import (
    require_absent_plugin_resume_effects,
)
from loushang.harness.approval._plugin_resume_parents import (
    require_receipt_without_plugin_effects as require_receipt_without_plugin_effects,
)
from loushang.harness.resume_effects import (
    require_exact_native_resume_effect_owners as require_exact_native_resume_effect_owners,
)
from loushang.harness.session.bootstrap_utils import NoToolsMode, normalize_no_tools
from loushang.harness.session.composition_evidence import (
    ResumeCapabilityStartup,
)

from .activation_attempt import CodingResumeRecoveryRequired
from .activation_attempt_v2 import CodingActivationAttemptV2
from .history import CodingResumeHistoryPreview

_RESUME_STARTUP = ResumeCapabilityStartup(
    historical_plugins={"coding.lsp.default": CODING_LSP_CAPABILITY},
    resolve_composition=resolve_coding_composition_set,
    minimal_set_id="coding-minimal",
    read_mode=lambda settings, capability: coding_capability_mount_mode(settings, capability),
    unsupported_composition="Coding Resume composition set is unsupported",
)


def _resume_capability_plugins_required(
    *,
    plan_set_id: str,
    settings_manager: object | None,
    no_tools: NoToolsMode | bool | None,
    history: CodingResumeHistoryPreview,
) -> bool:
    """Select owners for this activation using the displayed startup evidence."""
    return _RESUME_STARTUP.requires_effects(
        plan_set_id, settings_manager,
        tools_disabled=normalize_no_tools(no_tools) == "all",
        read_startup=lambda: history.startup,
    )


def _require_no_capability_plugin_effects(
    attempt: CodingActivationAttemptV2,
    receipt: Mapping[str, object],
    *,
    expected_set_id: str,
    allowed_owner_ids: frozenset[str] = frozenset(),
) -> None:
    require_absent_plugin_resume_effects(
        attempt, receipt, allowed_owner_ids=allowed_owner_ids,
        unsupported=lambda: CodingResumeRecoveryRequired("input.effect_owner_set_unsupported"),
        expected_set_id=expected_set_id,
        capability_plugin_ids=CODING_CAPABILITY_PLUGIN_IDS,
        unsettled=lambda: CodingResumeRecoveryRequired("input.effect_settlement_unknown"),
    )


# Existing private lookup routes retain callable identity at their old module.
_resume_capability_plugins_required.__module__ = "loushang.coding.embedded_resume"
_require_no_capability_plugin_effects.__module__ = "loushang.coding.embedded_resume"
resume_capability_plugins_required = _resume_capability_plugins_required
require_no_capability_plugin_effects = _require_no_capability_plugin_effects

__all__ = ["require_no_capability_plugin_effects", "resume_capability_plugins_required"]
