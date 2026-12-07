"""Bind the resume intent and its effect checks before Writer acquisition."""

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING

from loushang.coding.composition import capability_plugins
from loushang.coding.resume.plugin_effects import (
    require_no_capability_plugin_effects,
    resume_capability_plugins_required,
)
from loushang.harness.approval._plugin_resume_parents import (
    coding_session_plugin_state_relative_path,
    prepare_coding_product_approval_state_root,
)
from loushang.harness.session._resume_continuation import prepare_first_resume_input
from loushang.harness.session.composition_evidence import (
    select_resume_startup_effect_owners,
)
from loushang.harness.transcript._coding_resume_attempt import (
    CodingResumeRecoveryRequired,
)
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    CodingActivationAttemptV2,
)

if TYPE_CHECKING:
    from loushang.coding.resume.activation_plan import SessionActivationPlanV1
    from loushang.harness.session._coding_resume_history import (
        CodingResumeHistoryPreview,
    )
    from loushang.harness.session._resume_continuation import FirstResumeInput
    from loushang.harness.session.bootstrap_utils import NoToolsMode
    from loushang.harness.transcript._coding_resume_attempt import (
        CodingActivationAttemptV1,
    )
    from loushang.harness.transcript._coding_resume_attempt_v2 import (
        CodingResumeEffectOwnerV1,
    )

    CodingFirstResumeInput = FirstResumeInput[CodingActivationAttemptV1, CodingActivationAttemptV2]


prepare_first_input = partial(
    prepare_first_resume_input,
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


def select_first_input_plugins(
    plan: SessionActivationPlanV1,
    *,
    history: CodingResumeHistoryPreview,
    session_dir: Path,
    settings_manager: object | None,
    no_tools: NoToolsMode | bool | None = None,
) -> tuple[Path, tuple[CodingResumeEffectOwnerV1, ...]]:
    """Select the effect owners and identity before reserving an input ID."""
    return select_resume_startup_effect_owners(
        session_dir, plan.session_id,
        requires_effects=partial(
            resume_capability_plugins_required,
            plan_set_id=plan.composition_comparison.candidate_set_id,
            settings_manager=settings_manager, no_tools=no_tools, history=history,
        ),
        relative_state_path=coding_session_plugin_state_relative_path,
        bind_owners=lambda session_id, state_root: capability_plugins.prepare_coding_resume_plugin_effect_owners(
            session_id=session_id, state_root=state_root,
        ),
    )
