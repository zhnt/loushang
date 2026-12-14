"""Coding screen consumer for one selected, Catalog-admitted Theme document."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from loushang.foundation.observability import get_log
from loushang.harnesstui.conversation.plugin_theme import PluginThemeBinding
from loushang.tui import loushang_welcome_theme
from loushang.tui.theme import ThemeResolver

log = get_log(__name__).bind(component="CodingPluginTheme")


class CodingPluginThemeError(ValueError):
    """An explicitly selected Theme cannot be safely applied."""


@dataclass(frozen=True, slots=True)
class CodingPluginThemeSelectionV1:
    disposition: Literal["builtin", "selected", "unavailable"]
    theme_name: str | None
    transcript_theme: ThemeResolver
    welcome_theme: ThemeResolver


def _report_unavailable() -> None:
    log.problem(
        "coding_plugin_theme_unavailable",
        source="tui",
        message="Selected Plugin Theme is unavailable; using Coding defaults",
        recoverable=True,
    )


_THEME_BINDING = PluginThemeBinding(
    label="Coding",
    make_welcome_theme=loushang_welcome_theme,
    make_selection=CodingPluginThemeSelectionV1,
    error=CodingPluginThemeError,
    report_unavailable=_report_unavailable,
)
select_coding_plugin_theme = _THEME_BINDING.select
apply_coding_plugin_theme_to_screen = _THEME_BINDING.apply_to_screen
parse_coding_plugin_theme_document = _THEME_BINDING.parse
prove_coding_plugin_theme = _THEME_BINDING.prove


__all__ = [
    "apply_coding_plugin_theme_to_screen",
    "CodingPluginThemeError",
    "CodingPluginThemeSelectionV1",
    "parse_coding_plugin_theme_document",
    "select_coding_plugin_theme",
]
