"""Validated Wheel facts and signed author publication for terminal clients."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from loushang.harness.cli._plugin_selection import terminal_token


@dataclass(frozen=True, slots=True)
class WheelCandidate:
    plugin_id: str
    version: str
    digest: str
    kind: str
    contribution_id: str
    label: str
    resources: tuple[tuple[str, str, str], ...] = ()

    def __post_init__(self) -> None:
        if self.kind == "bundle" and 2 <= len(self.resources) <= 8:
            for kind, identity, label in self.resources:
                if kind not in {"skill", "prompt"}:
                    raise ValueError("Invalid resource")
                for token in (identity, label, self.plugin_id, self.version):
                    terminal_token(token)
            if not re.fullmatch("[a-f0-9]{64}", self.digest):
                raise ValueError("Invalid digest")
            return
        for token in (self.plugin_id, self.version, self.contribution_id, self.label):
            terminal_token(token)
        if self.kind not in {"skill", "prompt"} or not re.fullmatch("[a-f0-9]{64}", self.digest):
            raise ValueError("Invalid data Wheel")


InspectWheel = Callable[[Path], WheelCandidate | None]


def publish_signed(
    target: Path, sources: list[Path], inspect: InspectWheel, check: Callable[[], None]
) -> bool:
    """Keep proof validation and final publication with the team catalog writer."""
    from loushang.harness.cli._discovery.team import catalog

    return catalog.publish(target, sources, inspect, check, signed_author=True)
