"""Private-directory chain preparation for Product-facing callers."""

from __future__ import annotations

from pathlib import Path

from loushang.harness.private_directory import create_private_directory_chain


def prepare_private_directory_chain(path: str | Path) -> Path:
    """Create ``path`` and every missing ancestor as a private directory.

    Thin Product-facing wrapper over :func:`create_private_directory_chain`,
    which owns the creation rule and the symlink and race-handling contract. This
    wrapper only fixes the entry contract -- an absolute, ``expanduser``-resolved
    target -- and returns it.

    Creating the chain is not an admission guarantee: an existing level is never
    rewritten or validated here. Callers that own a specific leaf remain
    responsible for tightening and validating that leaf.
    """

    target = Path(path).expanduser()
    if not target.is_absolute():
        raise ValueError("private directory target must be absolute")
    return create_private_directory_chain(target)


__all__ = ["prepare_private_directory_chain"]
