"""Shared Coding Resume Plugin admission checks, without UI construction."""

from __future__ import annotations

from collections.abc import Mapping

from loushang.coding.composition.capabilities import (
    CODING_ARCH_CAPABILITY,
    CODING_LSP_CAPABILITY,
    coding_capability_mount_mode,
)
from loushang.coding.composition.capability_specs import CODING_CAPABILITY_PLUGIN_IDS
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
    select_workspace_capability_startup,
)

from .activation_attempt import CodingResumeRecoveryRequired
from .activation_attempt_v2 import CodingActivationAttemptV2
from .history import CodingResumeHistoryPreview


def _resume_capability_plugins_required(
    *,
    plan_set_id: str,
    settings_manager: object | None,
    no_tools: NoToolsMode | bool | None,
    history: CodingResumeHistoryPreview,
) -> bool:
    """Select owners for this activation, not all enabled capabilities."""
    mode = normalize_no_tools(no_tools)
    if mode == "all":
        return False
    if plan_set_id == "coding-minimal":
        return False
    lsp_plugin_id = "coding.lsp.default"
    lsp = coding_capability_mount_mode(settings_manager, CODING_LSP_CAPABILITY)
    startup = select_workspace_capability_startup(
        requested=(lsp_plugin_id,),
        modes={lsp_plugin_id: lsp},
        allow_workspace_tools=True,
        excluded=(),
        may_defer=(lsp_plugin_id,),
        legacy_disabled=(),
        # Activation records an intent before startup, even for empty history.
        has_history=True,
        read_startup=lambda: history.startup,
    )
    eager_lsp = bool(startup.eager)
    if plan_set_id == "coding-standard":
        return eager_lsp
    if plan_set_id == "coding-architecture":
        arch = coding_capability_mount_mode(
            settings_manager, CODING_ARCH_CAPABILITY
        )
        return eager_lsp or arch != "disabled"
    raise ValueError("Coding Resume composition set is unsupported")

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
