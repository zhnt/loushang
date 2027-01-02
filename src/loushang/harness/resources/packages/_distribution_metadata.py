"""Read the installed Python distribution set from one materialization target."""

from __future__ import annotations

import importlib.metadata
from pathlib import Path
from typing import TypedDict


class _PythonDistributionMetadata(TypedDict):
    name: str | None
    version: str | None
    distributions: tuple[str, ...]


def _python_distribution_metadata(
    target: Path, preferred_name: str
) -> _PythonDistributionMetadata:
    distributions: list[str] = []
    resolved_name: str | None = None
    resolved_version: str | None = None
    preferred_key = _normalize_dist_name(preferred_name)
    for distribution in importlib.metadata.distributions(path=[str(target)]):
        name = distribution.metadata["Name"] or distribution.name
        version = distribution.version
        if name and version:
            distributions.append(f"{name}=={version}")
        if name and _normalize_dist_name(name) == preferred_key:
            resolved_name = _normalize_dist_name(name)
            resolved_version = version
    return {
        "name": resolved_name,
        "version": resolved_version,
        "distributions": tuple(sorted(distributions)),
    }


def _normalize_dist_name(name: str) -> str:
    import re

    return re.sub(r"[-_.]+", "-", name).lower()
