"""Resolve the optional Web binary in the installed Full Linux layout."""

from __future__ import annotations

import sys
from pathlib import Path


def executable() -> Path | None:
    if sys.platform != "linux":
        return None
    # Installed runtime and both frontends are siblings in the Full payload.
    path = Path(sys.executable).parent.parent.parent / "bin/loushang-web"
    return path if path.is_file() else None
