"""Fixed, immutable themes for native presentation output."""

from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True, slots=True)
class _Style:
    ink: str
    accent: str
    highlight: str
    paper: str
    steps: tuple[str, str, str]
    display_font: str
    body_font: str = "Aptos"


class Theme(Enum):
    LAGOON = _Style(
        "102D34",
        "00695F",
        "9AEACE",
        "F5F6F1",
        ("16535A", "19786E", "39AB93"),
        "Aptos",
    )
    INDIGO = _Style(
        "201D49",
        "5140A6",
        "FFBD87",
        "FAF8F4",
        ("393575", "685ABC", "B09DE2"),
        "Georgia",
    )
