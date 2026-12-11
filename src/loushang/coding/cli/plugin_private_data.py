"""Explicit local-operator command for Coding Arch Installation data."""

from __future__ import annotations

from collections.abc import Sequence
from importlib.metadata import version

from loushang.coding.package.product_runtime import (
    _FRESH_BOOTSTRAP,
    open_coding_arch_private_data_backup_client,
    open_coding_windows_arch_backup_candidate_client,
)
from loushang.harness.cli.package_lifecycle import run_coding_arch_private_data_operator
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
)


def main(argv: Sequence[str] | None = None) -> int:
    return run_coding_arch_private_data_operator(
        argv,
        resolve_layout=resolve_coding_plugin_lifecycle_state_layout,
        open_posix=open_coding_arch_private_data_backup_client,
        open_windows=open_coding_windows_arch_backup_candidate_client,
        windows_runtime_version=lambda: version("loushang"),
        product_bootstrap=_FRESH_BOOTSTRAP,
    )


if __name__ == "__main__":
    raise SystemExit(main())
