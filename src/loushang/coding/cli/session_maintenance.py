"""Inspect or prepare legacy workspace admission outside interactive startup."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.harness.cli.session_maintenance import run_coding_session_maintenance


def main(argv: Sequence[str] | None = None) -> int:
    return run_coding_session_maintenance(argv)


if __name__ == "__main__":
    raise SystemExit(main())
