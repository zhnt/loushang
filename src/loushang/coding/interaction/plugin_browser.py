"""Local selection browser. Actions only prepare editable commands."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Protocol

from loushang.harnesstui.surface.view import ScreenSurfaceView
from loushang.tui import (
    CommandSurface,
    InputEvent,
    InputIntent,
    RenderConstraints,
    RenderResult,
    SelectItem,
)

if TYPE_CHECKING:
    from loushang.harness.cli.plugin_listing import PluginComparison


class BrowserHost(Protocol):
    @property
    def current(self) -> object | None: ...
    def open(self, view: ScreenSurfaceView) -> None: ...
    def select_command(self, value: str, *, close_surface: bool) -> None: ...


def _actions(row: PluginComparison) -> list[SelectItem]:
    name = row.plugin_id
    actions = [
        SelectItem("Inspect", f"/plugins info {name}", "Package identity and selection"),
        SelectItem("Versions", f"/plugins versions {name}", "Observed instances and leases"),
    ]
    if row.needs_reload:
        actions.append(SelectItem("Reload session", "/reload session", "Reopen the saved conversation"))
    actions.append(SelectItem("Diagnose", f"/plugins doctor {name}", "Check selection and outstanding work"))
    if row.desired in {"installed_enabled", "installed_disabled"}:
        verb = "disable" if row.desired == "installed_enabled" else "enable"
        actions.extend((
            SelectItem(verb.title(), f"/plugins {verb} {name}", "Change workspace selection"),
            SelectItem("Remove", f"/plugins remove {name}", "Remove from this workspace"),
        ))
    actions.extend((
        SelectItem("Team details", f"/plugins manage detail {name}", "Project, trust and held commands"),
        SelectItem("Rollback options", f"/plugins rollbacks {name}", "Check retained versions before selecting"),
    ))
    actions.append(SelectItem("Back", "back", "Return to plugins"))
    return actions


class PluginBrowserContent:
    """Keep the filtered list while the operator explores an installation."""

    def __init__(
        self, rows: tuple[PluginComparison, ...], host: BrowserHost, check: Callable[[], None],
    ) -> None:
        self._host = host
        self._check = check
        self._rows = rows
        self._list = CommandSurface([
            *(SelectItem(row.plugin_id, str(index), row.summary) for index, row in enumerate(rows)),
            SelectItem("Install from Wheel", "/plugins install", "Enter a local .whl path"),
            SelectItem("Update from Wheel", "/plugins update", "The Wheel identifies the plugin"),
            SelectItem("Reload session", "/reload session", "Apply the current selection"),
            SelectItem("Diagnose plugins", "/plugins doctor", "Check workspace and Session"),
            SelectItem("Inspect Wheel", "/plugins inspect", "Check a local Skill or Prompt Wheel"),
            SelectItem("Team overview", "/plugins manage overview", "Compare project and Session offline"),
            SelectItem("Project plan", "/plugins project plan", "Review changes, may read configured repositories"),
            SelectItem("Local sources", "/plugins sources", "Review named folders"),
            SelectItem("Remote repositories", "/plugins remotes", "Review configured repositories"),
            SelectItem("Check updates", "/plugins check-updates", "Compare named local folders"),
        ], max_visible=10)
        self._list.show_search_when_empty = True
        self._list.search_placeholder = "Filter plugins or actions"
        self._list.primary_column_width = 25
        self._menu = self._list
        self.view = ScreenSurfaceView(
            title="Plugins", purpose="command", content=self,
            presentation="bottom-exclusive", preferred_height=18,
        )
        self._home()

    def _home(self) -> None:
        self._menu = self._list
        self.view.title = f"Plugins · {len(self._rows)}"
        self.view.subtitle = "Workspace and Session selections" if self._rows else "No plugins to display"
        self.view.footer = "↑↓ Navigate · Enter Details or draft · Esc Close"

    def _details(self, row: PluginComparison) -> None:
        self._menu = CommandSurface(_actions(row), max_visible=7)
        self._menu.primary_column_width = 20
        self.view.title = f"{row.plugin_id} · {row.desired}"
        self.view.subtitle = row.summary
        self.view.footer = "Enter Draft command · ← Back · Esc Close"

    def render(self, constraints: RenderConstraints) -> RenderResult:
        return self._menu.render(constraints)

    def handle_input(self, event: InputEvent) -> InputIntent[str] | None:
        if self._menu is not self._list and event.kind == "key" and event.key == "left":
            self._home()
            return None
        intent = self._menu.handle_input(event)
        if not isinstance(intent, InputIntent):
            return None
        if intent.kind != "command":
            return intent
        value = intent.text
        if self._menu is self._list and value.isdecimal():
            self._details(self._rows[int(value)])
        elif value == "back":
            self._home()
        elif self._host.current is self.view:
            try:
                self._check()
            except Exception:
                self.view.feedback = "Context changed. Close and reopen /plugins manage."
                return None
            self._host.select_command(value, close_surface=True)
        return None
