"""Coding screen and routing for a conversation displayed before bootstrap."""

from __future__ import annotations

from functools import partial

from loushang.coding.ui.screen_app import ScreenCodingTuiApp
from loushang.harness.cli.launch import (
    screen_startup_eligible as screen_startup_eligible,
)
from loushang.harnesstui.conversation.startup_host import (
    StartupOutput,
    run_bound_screen_first_cli,
)


def _load_cli():
    from loushang.coding.cli.application import run_cli

    return run_cli


def _load_tui():
    from loushang.coding.ui.mode import run_coding_tui

    return run_coding_tui


run_screen_first_cli = partial(
    run_bound_screen_first_cli,
    make_app=lambda cwd: ScreenCodingTuiApp(
        cwd=cwd, model_label=None, branch=None, session_label=None,
    ),
    load_cli=_load_cli,
    load_tui=_load_tui,
)


__all__ = ["StartupOutput", "run_screen_first_cli", "screen_startup_eligible"]
