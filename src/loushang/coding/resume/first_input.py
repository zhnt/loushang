"""Bind the resume intent and its effect checks before Writer acquisition."""

from __future__ import annotations

from functools import partial

from loushang.coding.composition import capability_plugins
from loushang.coding.resume.plugin_effects import (
    require_no_capability_plugin_effects,
    resume_capability_plugins_required,
)
from loushang.harness.approval._plugin_resume_parents import (
    coding_session_plugin_state_relative_path,
    prepare_coding_product_approval_state_root,
)
from loushang.harness.session._resume_continuation import (
    prepare_first_resume_input,
    select_resume_startup_effect_owners,
)
from loushang.harness.transcript._coding_resume_attempt import (
    CodingResumeRecoveryRequired,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    CodingActivationAttemptV2,
)

select_first_input_plugins = partial(
    select_resume_startup_effect_owners,
    requires_effects=resume_capability_plugins_required,
    relative_state_path=coding_session_plugin_state_relative_path,
    bind_owners=capability_plugins.prepare_coding_resume_plugin_effect_owners,
)

prepare_first_input = partial(
    prepare_first_resume_input,
    select_plugins=select_first_input_plugins,
    attempt_type=CodingActivationAttemptV2,
    recovery_error=CodingResumeRecoveryRequired,
    with_plugins=lambda attempt, receipt, *, state_root, clock, allowed_external_owner_ids: (
        capability_plugins.require_coding_resume_plugin_effect_settlement(
            attempt, receipt, state_root=state_root, clock=clock,
            allowed_external_owner_ids=allowed_external_owner_ids,
        )
    ),
    prepare_plugin_state_root=prepare_coding_product_approval_state_root,
    without_plugins=lambda attempt, receipt, set_id, external: require_no_capability_plugin_effects(
        attempt, receipt, expected_set_id=set_id, allowed_owner_ids=external,
    ),
)
