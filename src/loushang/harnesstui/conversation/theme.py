"""Shared transcript presentation defaults; no Product or terminal discovery."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, Generic, Literal, Protocol, TypeVar

from loushang.harness.resources.theme_document import (
    ThemeDocumentError,
    parse_theme_document_v1,
)
from loushang.harness.resources.types import ResourceBundle, ThemeDescriptor
from loushang.tui.theme import ThemeResolver, ThemeStyle

_THEME_NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
ThemeDisposition = Literal["builtin", "selected", "unavailable"]


class _PluginThemeSelection(Protocol):
    @property
    def disposition(self) -> ThemeDisposition: ...
    @property
    def transcript_theme(self) -> ThemeResolver: ...
    @property
    def welcome_theme(self) -> ThemeResolver: ...


_SelectionT = TypeVar("_SelectionT", bound=_PluginThemeSelection)


@dataclass(frozen=True, slots=True)
class PluginThemeBinding(Generic[_SelectionT]):
    """Apply one Catalog-selected package theme to independent screen defaults."""

    label: str
    make_welcome_theme: Callable[[], ThemeResolver]
    make_selection: Callable[[ThemeDisposition, str | None, ThemeResolver, ThemeResolver], _SelectionT]
    error: type[ValueError]
    report_unavailable: Callable[[], None]

    def parse(self, content: str | None) -> dict[str, ThemeStyle]:
        try:
            return parse_theme_document_v1(content)
        except ThemeDocumentError as exc:
            raise self.error(str(exc)) from exc

    def select(self, setting: str | None, bundle: ResourceBundle | None) -> _SelectionT:
        transcript = terminal_transcript_theme()
        welcome = self.make_welcome_theme()
        if setting is None or not setting.startswith("plugin:"):
            return self.make_selection("builtin", None, transcript, welcome)
        name = setting.removeprefix("plugin:")
        if _THEME_NAME.fullmatch(name) is None or len(name) > 64:
            raise self.error(f"{self.label} Plugin Theme selection is invalid")
        matches = tuple(
            item for item in (() if bundle is None else bundle.themes)
            if isinstance(item, ThemeDescriptor)
            and item.enabled
            and item.name == name
            and item.source == "product_selected_snapshot"
            and item.source_kind == "external_package"
            and item.revision_ref is not None
        )
        if not matches:
            return self.make_selection("unavailable", name, transcript, welcome)
        if len(matches) != 1:
            raise self.error(f"{self.label} Plugin Theme selection is ambiguous")
        tokens = self.parse(matches[0].content)
        transcript.update_overrides({
            key: value for key, value in tokens.items() if not key.startswith("welcome.")
        })
        welcome.update_overrides({
            key: value for key, value in tokens.items() if key.startswith("welcome.")
        })
        return self.make_selection("selected", name, transcript, welcome)

    def apply_to_screen(self, app: Any, current: object) -> None:
        settings_manager = getattr(current, "settings_manager", None)
        get_theme = getattr(settings_manager, "get_theme", None)
        setting = get_theme() if callable(get_theme) else None
        if not isinstance(setting, str) or not setting.startswith("plugin:"):
            return
        selection = self.select(setting, getattr(current, "resource_bundle", None))
        app.transcript_theme = selection.transcript_theme
        app.welcome_theme = selection.welcome_theme
        if selection.disposition == "unavailable":
            self.report_unavailable()

    def prove(self, expected_body: str, settings: object, bundle: ResourceBundle) -> None:
        """Verify the admitted theme through the same screen consumer used at runtime."""
        expected_tokens = self.parse(expected_body)
        app = SimpleNamespace(transcript_theme=None, welcome_theme=None)
        self.apply_to_screen(app, SimpleNamespace(
            settings_manager=settings, resource_bundle=bundle,
        ))
        for token, style in expected_tokens.items():
            resolver = app.welcome_theme if token.startswith("welcome.") else app.transcript_theme
            applied = resolver.resolve(token)
            if any(applied.get(key) != value for key, value in style.items()):
                raise RuntimeError(f"Screen did not apply Theme token {token}")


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


__all__ = ["PluginThemeBinding", "terminal_transcript_theme"]
