"""Bind the resume intent and its effect checks before Writer acquisition."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast as cast

from loushang.coding.composition.product_capability_plugins import (
    coding_session_plugin_state_relative_path,
    prepare_coding_product_approval_state_root,
)
from loushang.coding.resume.activation_attempt import CodingResumeRecoveryRequired
from loushang.coding.resume.activation_attempt_v2 import CodingActivationAttemptV2
from loushang.coding.resume.plugin_effects import (
    require_no_capability_plugin_effects,
    resume_capability_plugins_required,
)
from loushang.harness.resume_effects import (
    native_resume_effect_owner_ids as native_resume_effect_owner_ids,
)
from loushang.harness.session._resume_continuation import prepare_first_resume_input
from loushang.harness.session.composition_evidence import (
    select_resume_startup_effect_owners,
)

if TYPE_CHECKING:
    from loushang.coding.resume.activation_attempt import CodingActivationAttemptV1
    from loushang.coding.resume.activation_attempt_v2 import CodingResumeEffectOwnerV1
    from loushang.coding.resume.activation_plan import SessionActivationPlanV1
    from loushang.coding.resume.history import CodingResumeHistoryPreview
    from loushang.harness.session._resume_continuation import FirstResumeInput
    from loushang.harness.session.bootstrap_utils import NoToolsMode

    CodingFirstResumeInput = FirstResumeInput[CodingActivationAttemptV1, CodingActivationAttemptV2]


def require_first_input_plan(plan: SessionActivationPlanV1) -> None:
    if plan.status != "needs_final_validation" or plan.ancestry_digest is None:
        raise CodingResumeRecoveryRequired("input.plan_unavailable")


def require_first_input_attempt(
    observed: CodingActivationAttemptV1,
) -> CodingActivationAttemptV2:
    if type(observed) is not CodingActivationAttemptV2:
        raise CodingResumeRecoveryRequired("input.effect_owner_set_unsupported")
    return observed


def _settle_plugins(
    attempt: CodingActivationAttemptV2,
    receipt: Mapping[str, object],
    state_root: Path,
    clock: Callable[[], int],
    external: frozenset[str],
) -> None:
    from loushang.coding.composition.capability_plugins import (
        require_coding_resume_plugin_effect_settlement,
    )

    require_coding_resume_plugin_effect_settlement(
        attempt,
        receipt,
        state_root=prepare_coding_product_approval_state_root(state_root),
        clock=clock,
        allowed_external_owner_ids=external,
    )


prepare_first_input = partial(
    prepare_first_resume_input,
    make_attempt=CodingActivationAttemptV2,
    require_attempt=require_first_input_attempt,
    with_plugins=_settle_plugins,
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
    from loushang.coding.composition.capability_plugins import (
        prepare_coding_resume_plugin_effect_owners,
    )

    return select_resume_startup_effect_owners(
        session_dir, plan.session_id,
        requires_effects=partial(
            resume_capability_plugins_required,
            plan_set_id=plan.composition_comparison.candidate_set_id,
            settings_manager=settings_manager, no_tools=no_tools, history=history,
        ),
        relative_state_path=coding_session_plugin_state_relative_path,
        bind_owners=lambda session_id, state_root: prepare_coding_resume_plugin_effect_owners(
            session_id=session_id, state_root=state_root,
        ),
    )
