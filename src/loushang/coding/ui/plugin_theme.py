"""Coding screen consumer for one selected, Catalog-admitted Theme document."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from loushang.foundation.observability import get_log
from loushang.harness.resources.types import ResourceBundle
from loushang.harnesstui.conversation.plugin_theme import PluginThemeBinding
from loushang.tui import loushang_welcome_theme
from loushang.tui.theme import ThemeResolver, ThemeStyle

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
prove_coding_plugin_theme = _THEME_BINDING.prove


def select_coding_plugin_theme(
    setting: str | None,
    bundle: ResourceBundle | None,
) -> CodingPluginThemeSelectionV1:
    return _THEME_BINDING.select(setting, bundle)


def apply_coding_plugin_theme_to_screen(app: Any, current: Any) -> None:
    _THEME_BINDING.apply_to_screen(app, current)


def parse_coding_plugin_theme_document(content: str | None) -> dict[str, ThemeStyle]:
    return _THEME_BINDING.parse(content)


__all__ = [
    "apply_coding_plugin_theme_to_screen",
    "CodingPluginThemeError",
    "CodingPluginThemeSelectionV1",
    "parse_coding_plugin_theme_document",
    "select_coding_plugin_theme",
]
