"""Compatibility entry for the standalone Repository Goal verifier."""

from __future__ import annotations

if __name__ == "__main__":
    from pathlib import Path
    from runpy import run_path

    run_path(
        str(Path(__file__).resolve().parents[2] / "harnesswork/integrations/_repository_verifier.py"),
        run_name="__main__",
    )
else:
    from loushang.harnesswork.integrations._repository_verifier import (
        __file__ as __file__,
    )
    from loushang.harnesswork.integrations._repository_verifier import (
        candidate_inventory as candidate_inventory,
    )
    from loushang.harnesswork.integrations._repository_verifier import main as main
    from loushang.harnesswork.integrations._repository_verifier import (
        terminate_group as terminate_group,
    )
