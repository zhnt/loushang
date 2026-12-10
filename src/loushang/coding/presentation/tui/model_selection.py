"""Compatibility entry point for terminal model selection."""

from loushang.harnesstui.selection.binding import (
    select_session_model_preference as select_available_model,
)
from loushang.harnesstui.selection.interaction import (
    ModelInteractionChooser as ModelPaletteChooser,
)

__all__ = ["ModelPaletteChooser", "select_available_model"]
