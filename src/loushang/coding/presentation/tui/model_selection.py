"""Coding persistence binding for the shared model-selection interaction."""

from __future__ import annotations

from collections.abc import Callable

from loushang.coding.interaction.model_selection import (
    apply_model_selection,
    persistence_warning_message,
)
from loushang.harness.session.model_selection import (
    reasoning_choices,
    reasoning_description,
    select_reasoning_level,
)
from loushang.harnesstui.selection.binding import select_session_model_with_reasoning
from loushang.harnesstui.selection.interaction import (
    ModelInteractionChooser as ModelPaletteChooser,
)


async def select_available_model(
    session: object,
    *,
    query: str = "",
    choose: ModelPaletteChooser | None = None,
    settings_manager: object | None = None,
    on_model_changed: Callable[[], None] | None = None,
) -> str:
    return await select_session_model_with_reasoning(
        session,
        apply_selection=lambda selection: apply_model_selection(
            session, selection, settings_manager=settings_manager,
        ),
        query=query,
        choose=choose,
        persistence_warning=persistence_warning_message,
        on_model_changed=on_model_changed,
        reasoning_choices=lambda: reasoning_choices(session),
        reasoning_description=lambda level: reasoning_description(session, level),
        apply_reasoning=lambda level: select_reasoning_level(session, level),
    )


__all__ = ["ModelPaletteChooser", "select_available_model"]
