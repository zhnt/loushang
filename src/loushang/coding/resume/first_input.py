"""Bind the resume intent and its effect checks before Writer acquisition."""

from __future__ import annotations

from functools import partial

from loushang.coding.composition import capability_plugins
from loushang.coding.composition.capabilities import (
    CODING_LSP_CAPABILITY,
    coding_capability_mount_mode,
)
from loushang.coding.composition.capability_specs import CODING_CAPABILITY_PLUGIN_IDS
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.harness.approval._plugin_resume_parents import (
    coding_session_plugin_state_relative_path,
    prepare_coding_product_approval_state_root,
)
from loushang.harness.session._resume_continuation import prepare_first_resume_input
from loushang.harness.session.composition_evidence import ResumeCapabilityStartup
from loushang.harness.transcript._coding_resume_attempt import (
    CodingResumeRecoveryRequired,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    CodingActivationAttemptV2,
)

_STARTUP_POLICY = ResumeCapabilityStartup(
    historical_plugins={"coding.lsp.default": CODING_LSP_CAPABILITY},
    resolve_composition=resolve_coding_composition_set,
    minimal_set_id="coding-minimal",
    read_mode=coding_capability_mount_mode,
    unsupported_composition="Coding Resume composition set is unsupported",
)

prepare_first_input = partial(
    prepare_first_resume_input,
    startup_policy=_STARTUP_POLICY,
    relative_plugin_state_path=coding_session_plugin_state_relative_path,
    bind_plugin_owners=capability_plugins.prepare_coding_resume_plugin_effect_owners,
    capability_plugin_ids=CODING_CAPABILITY_PLUGIN_IDS,
    attempt_type=CodingActivationAttemptV2,
    recovery_error=CodingResumeRecoveryRequired,
    with_plugins=capability_plugins.require_coding_resume_plugin_effect_settlement,
    prepare_plugin_state_root=prepare_coding_product_approval_state_root,
)
