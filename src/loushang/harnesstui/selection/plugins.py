"""Keyboard interaction for Session plugin requests, independent of transport."""

from __future__ import annotations

from collections.abc import Mapping

from loushang.tui import InputEvent, InputIntent, RenderConstraints, RenderResult
from loushang.tui.cell_width import strip_control_sequences, truncate_to_width
from loushang.tui.core import RenderLine


class SessionPluginPicker:
    def __init__(self, states: Mapping[str, str], details: Mapping[str, str]) -> None:
        self.states = states
        self.details = details
        self.index = 0
        self.expanded = False
        self.feedback = ""

    def handle_input(self, event: InputEvent) -> InputIntent[str] | None:
        if event.event_type == "release":
            return None
        key = event.key if event.kind == "key" else ""
        if key in {"up", "down"}:
            self.index = (self.index + (1 if key == "down" else -1)) % len(self.states)
            self.feedback = ""
        elif key == "enter":
            self.expanded = not self.expanded
        elif event.event_type == "press" and (key == "space" or (event.kind == "text" and event.text == " ")):
            name = tuple(self.states)[self.index]
            if self.states[name] == "available":
                return InputIntent(kind="select", text=name)
            self.expanded = True
        return None

    def render(self, constraints: RenderConstraints) -> RenderResult:
        lines = ["Session plugins    ↑↓ Move · Space Activate · Enter Details · Esc Close"]
        for index, (name, state) in enumerate(self.states.items()):
            lines.append(f"{'›' if index == self.index else ' '} {name.upper():8} {state}")
            if index == self.index and (self.expanded or state == "excluded"):
                lines.append("  " + self.details.get(name, ""))
        lines.append(self.feedback or "Activation applies only to this Session. Tool permissions still apply.")
        return RenderResult.from_lines([
            RenderLine(truncate_to_width(strip_control_sequences(line), max_width=constraints.width))
            for line in lines[:constraints.max_height]
        ], constraints=constraints)


def plugin_picker(data: Mapping[str, object]) -> SessionPluginPicker | None:
    states, details = data.get("sessionPlugins"), data.get("sessionPluginDetails")
    if not isinstance(states, dict) or not isinstance(details, dict) or not 0 < len(states) <= 24:
        return None
    for name, state in states.items():
        if (not isinstance(name, str) or not name.isascii() or not name.isalpha() or len(name) > 24
                or not isinstance(state, str) or state not in {"active", "available", "unavailable", "excluded"}
                or not isinstance(details.get(name), str)):
            return None
    return SessionPluginPicker(states, details)
