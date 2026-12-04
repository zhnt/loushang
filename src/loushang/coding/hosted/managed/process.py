"""Installed Coding entry for an AppHost managed child."""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from loushang.apphost.managed.bootstrap import (
    ManagedChildApplicationPreparation,
    run_managed_child_entry,
)
from loushang.apphost.managed.bootstrap import (
    ManagedChildBootstrapV1 as ManagedChildBootstrapV1,
)
from loushang.apphost.managed.invocation import (
    ManagedChildInvocationV1,
    build_managed_child_launch_request,
)
from loushang.hosting.contracts import ProcessLaunchRequest
from loushang.hosting.service_windows import WindowsServiceLaunchRequestV1

APPLICATION_ID = "coding.default"
ENDPOINT = "workspace"


def check_coding_managed_start(host_root: str) -> None:
    """Require the previous Coding launchd job to be gone before a new launch."""
    if sys.platform == "darwin":
        from loushang.coding.hosted.macos_service import require_legacy_job_stopped

        require_legacy_job_stopped(Path(host_root))


def coding_managed_process_request(
    invocation: ManagedChildInvocationV1, descriptor: int, *, executable: str,
    environment: Mapping[str, str], session_root: Path | None = None,
) -> ProcessLaunchRequest | WindowsServiceLaunchRequestV1:
    return build_managed_child_launch_request(
        invocation,
        descriptor,
        product_id="coding",
        module="loushang.coding.hosted.managed.process",
        executable=executable,
        environment=environment,
        session_root=session_root,
        default_session_directory="data/sessions",
    )


def _load_application() -> ManagedChildApplicationPreparation:
    from loushang.apphost.local_application import _prepare_managed_local_child
    from loushang.coding.hosted.managed.bootstrap import (
        CodingManagedApplicationLaunchV1,
    )
    from loushang.coding.hosted.managed.local import (
        CodingManagedLocalCommandV1,
        CodingManagedLocalLaunchV1,
    )

    return _prepare_managed_local_child(
        product_id="coding", application_id=APPLICATION_ID, endpoint=ENDPOINT,
        make_application=CodingManagedApplicationLaunchV1,
        make_launch=CodingManagedLocalLaunchV1,
        make_command=CodingManagedLocalCommandV1,
        legacy_root=_legacy_root,
    )


def _legacy_root(home: Path, managed: Path) -> Path | None:
    from loushang.coding.hosted.macos_service import legacy_application_root

    return legacy_application_root(home, managed)


def main(argv: Sequence[str] | None = None) -> int:
    """Dedicated-process entry; never expose untrusted argument/exception text."""
    try:
        return run_managed_child_entry(
            sys.argv[1:] if argv is None else argv,
            product_id="coding",
            load_application=_load_application,
        )
    except Exception:
        print("managed_process_failed", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["check_coding_managed_start", "coding_managed_process_request"]
