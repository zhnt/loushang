"""Coding model-policy adapter over AI values and Harness session operations."""

from __future__ import annotations

from loushang.ai.model import ModelSelection
from loushang.harness.session.model_preferences import (
    PreferredModel,
    ensure_preferred_session_model,
    persistence_warning_message,
)
from loushang.harness.session.model_preferences import (
    apply_session_model_preference as apply_model_selection,
)
from loushang.harness.session.model_selection import ModelSelectionApplyResult

PREFERRED_CODING_MODELS = (
    PreferredModel("kimi-code", "kimi-code-anthropic", "kimi-for-coding"),
)


async def ensure_usable_session_model(session: object) -> ModelSelection | None:
    return await ensure_preferred_session_model(session, preferred_models=PREFERRED_CODING_MODELS)

__all__ = [
    "ModelSelectionApplyResult",
    "PREFERRED_CODING_MODELS",
    "PreferredModel",
    "apply_model_selection",
    "ensure_usable_session_model",
    "persistence_warning_message",
]
