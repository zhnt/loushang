"""Coding entry point for the shared import graph command."""

from __future__ import annotations

from argparse import ArgumentParser
from collections.abc import Sequence

from loushang.coding.arch.cache import default_import_fact_cache_path
from loushang.harness.cli.import_graph import (
    build_import_graph_parser,
    run_import_graph_cli,
)


def build_parser() -> ArgumentParser:
    return build_import_graph_parser()


def main(argv: Sequence[str] | None = None) -> int:
    return run_import_graph_cli(build_parser(), argv, cache_path=default_import_fact_cache_path)


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["build_parser", "main"]
