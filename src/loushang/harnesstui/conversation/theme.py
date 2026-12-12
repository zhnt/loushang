"""Shared transcript presentation defaults; no Catalog discovery."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.tui.theme import ThemeResolver

if TYPE_CHECKING:
    from .plugin_theme import PluginThemeBinding


def terminal_transcript_theme() -> ThemeResolver:
    """Create an independent theme for one client composition.

    Terminal capabilities are supplied separately by the existing terminal
    owner. A theme enables Markdown; it grants no remote action capability.
    """
    return ThemeResolver(
        defaults={
            "markdown.heading": {"color": "yellow"},
            "markdown.link": {"color": "blue"},
            "markdown.link.url": {"color": "bright_black"},
            "markdown.code.inline": {"color": "cyan"},
            "markdown.code.block": {"color": "green"},
            "markdown.code.block.border": {"color": "bright_black"},
            "markdown.code.indent": {"text": ""},
            "markdown.quote.text": {"color": "bright_black"},
            "markdown.quote.border": {"color": "bright_black"},
            "markdown.hr": {"color": "bright_black"},
            "markdown.list.bullet": {"color": "green"},
            "transcript.divider": {"color": "bright_black", "dim": True},
            "transcript.error": {"color": "red"},
            "transcript.tool.action": {"color": "bright_cyan"},
            "transcript.tool.connector": {"color": "bright_black", "dim": True},
            "transcript.tool.error_marker": {"color": "red", "bold": True},
            "transcript.tool.flag": {"color": "bright_cyan"},
            "transcript.tool.marker": {"color": "bright_cyan", "bold": True},
            "transcript.tool.meta": {"color": "bright_black", "dim": True},
            "transcript.tool.verb": {"bold": True},
        }
    )


def __getattr__(name: str) -> object:
    if name == "PluginThemeBinding":
        from .plugin_theme import PluginThemeBinding

        return PluginThemeBinding
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["PluginThemeBinding", "terminal_transcript_theme"]
