"""Bind the resume intent and its effect checks before Writer acquisition."""

from __future__ import annotations

from loushang.coding.composition import capability_plugins
from loushang.coding.composition.capabilities import (
    CODING_LSP_CAPABILITY,
    coding_capability_mount_mode,
)
from loushang.coding.composition.capability_specs import CODING_CAPABILITY_PLUGIN_IDS
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.harness.session._resume_continuation import bind_coding_first_resume_input
from loushang.harness.session.composition_evidence import ResumeCapabilityStartup

_STARTUP_POLICY = ResumeCapabilityStartup(
    historical_plugins={"coding.lsp.default": CODING_LSP_CAPABILITY},
    resolve_composition=resolve_coding_composition_set,
    minimal_set_id="coding-minimal",
    read_mode=coding_capability_mount_mode,
    unsupported_composition="Coding Resume composition set is unsupported",
)

prepare_first_input = bind_coding_first_resume_input(
    _STARTUP_POLICY,
    bind_plugin_owners=capability_plugins.prepare_coding_resume_plugin_effect_owners,
    capability_plugin_ids=CODING_CAPABILITY_PLUGIN_IDS,
    with_plugins=capability_plugins.require_coding_resume_plugin_effect_settlement,
)
