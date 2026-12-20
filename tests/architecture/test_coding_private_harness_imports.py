"""Ratchet gate: Coding must not add private imports into Harness internals.

Existing debt is frozen in ``_coding_private_harness_imports.py``. New code
should consume Harness public contracts, profiles, or explicit ports instead
of importing ``_``-prefixed modules or symbols. Compatibility anchors under
``harness/.../_coding_*.py`` are governed separately by ARD-008.
"""

from __future__ import annotations

from pathlib import Path

from tests.architecture._coding_private_harness_imports import (
    CODING_PRIVATE_HARNESS_IMPORT_BASELINE,
)
from tests.architecture._source_imports import raw_import_facts

CODING_ROOT = Path("src/loushang/coding")


def _is_private_segment(segment: str) -> bool:
    return segment.startswith("_") and not (
        segment.startswith("__") and segment.endswith("__")
    )


def _current_private_imports() -> set[tuple[str, str, bool, tuple[str, ...]]]:
    found: set[tuple[str, str, bool, tuple[str, ...]]] = set()
    for path in sorted(CODING_ROOT.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        rel = path.as_posix()
        for level, module, names in raw_import_facts(path):
            if level != 0 or not module:
                continue
            if module != "loushang.harness" and not module.startswith(
                "loushang.harness."
            ):
                continue
            private_module = any(
                _is_private_segment(part) for part in module.split(".")[2:]
            )
            private_symbols = tuple(
                sorted(name for name in names if _is_private_segment(name))
            )
            if private_module or private_symbols:
                found.add((rel, module, private_module, private_symbols))
    return found


def test_coding_private_harness_imports_only_ratchet_down() -> None:
    baseline = set(CODING_PRIVATE_HARNESS_IMPORT_BASELINE)
    current = _current_private_imports()

    added = sorted(current - baseline)
    removed = sorted(baseline - current)

    assert not added, (
        "New Coding -> Harness private imports are forbidden. Consume public "
        "contracts/profiles or add a narrow port instead:\n"
        + "\n".join(
            f"  {file}: from {module} import {list(symbols)}"
            for file, module, _, symbols in added
        )
    )
    assert not removed, (
        "Removed private imports must also be deleted from "
        "tests/architecture/_coding_private_harness_imports.py:\n"
        + "\n".join(
            f"  {file}: {module} {list(symbols)}"
            for file, module, _, symbols in removed
        )
    )


def test_coding_private_harness_import_baseline_excludes_sibling_packages() -> None:
    for file, module, private_module, symbols in CODING_PRIVATE_HARNESS_IMPORT_BASELINE:
        assert module == "loushang.harness" or module.startswith("loushang.harness."), (
            f"Sibling package leaked into Harness baseline: {file} -> {module}"
        )
        assert not module.startswith(("loushang.harnesswork", "loushang.harnesstui"))
        assert not any(
            part.startswith("__") and part.endswith("__") for part in module.split(".")
        )
        assert all(not (s.startswith("__") and s.endswith("__")) for s in symbols)
        assert Path(file).is_file(), f"Stale baseline source path: {file}"
