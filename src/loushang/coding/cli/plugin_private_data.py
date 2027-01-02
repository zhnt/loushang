"""Explicit local-operator command for Coding Arch Installation data."""

from __future__ import annotations

from collections.abc import Sequence

from loushang.harness.cli.package_lifecycle import run_coding_arch_private_data_operator


def _load_clients():
    from loushang.coding.package import product_runtime

    return (
        product_runtime.open_coding_arch_private_data_backup_client,
        product_runtime.open_coding_windows_arch_backup_candidate_client,
        product_runtime._FRESH_BOOTSTRAP,
    )


def main(argv: Sequence[str] | None = None) -> int:
    return run_coding_arch_private_data_operator(argv, load_clients=_load_clients)


if __name__ == "__main__":
    raise SystemExit(main())
