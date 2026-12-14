"""Coding policy for the shared plain terminal session."""

from functools import partial

from loushang.coding.diagnostics.debug_status import debug_status_text
from loushang.coding.ui.product_binding import build_coding_ui_controller
from loushang.coding.ui.screen_input import CODING_CONVERSATION_INPUT_POLICY
from loushang.harnesstui.conversation.agent_plain_app import (
    build_agent_plain_session_app,
)

build_plain_coding_tui_app = partial(
    build_agent_plain_session_app,
    build_controller=build_coding_ui_controller,
    input_policy=CODING_CONVERSATION_INPUT_POLICY,
    debug_status=debug_status_text,
)
