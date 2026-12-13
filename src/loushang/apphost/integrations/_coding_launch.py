"""Admit Coding's explicit and managed Hosted launches using AppHost owners."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path

from loushang.apphost.integrations._coding_stdio_launch import CodingHostedLaunchV1
from loushang.apphost.integrations._foreground_launch import (
    validate_managed_application_launch,
)
from loushang.apphost.local_application import (
    _describe_explicit_local_launch,
    _explicit_local_scopes,
    _LocalApplicationStartup,
    _LocalLaunchFields,
    _prepare_managed_local_launch,
    _validate_explicit_local_launch,
    _validate_managed_local_launch,
    run_foreground_named_mux_application,
)
from loushang.apphost.managed.invocation import ManagedChildInvocationV1
from loushang.appserver.local_record import LocalConnectionRecordV1, LocalRecordScopeV1
from loushang.appservice.managed_mux import ManagedMuxServiceBindingV1
from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.sdk_surface import _restore_identity


@dataclass(frozen=True, slots=True)
class CodingManagedApplicationLaunchV1:
    """Explicit canonical Session launch, separate from legacy G16 roots."""

    host_root: Path = field(repr=False)
    application_root: Path = field(repr=False)
    application_id: str
    session_root: Path = field(repr=False)
    store_state_root: Path | None = field(default=None, repr=False, kw_only=True)

    def __post_init__(self) -> None:
        validate_managed_application_launch(
            self.application_id, self.host_root, self.application_root, self.session_root,
            self.store_state_root,
        )


@compatibility_record
class CodingLocalLaunchV1(_LocalLaunchFields):
    application: CodingHostedLaunchV1

    def __post_init__(self) -> None:
        _validate_explicit_local_launch(self, application_type=CodingHostedLaunchV1, product_id="coding")

    @property
    def scopes(self) -> tuple[LocalRecordScopeV1, ...]:
        return _explicit_local_scopes(self)

    def describe(self) -> dict[str, object]:
        return _describe_explicit_local_launch(self)


@compatibility_record
class CodingManagedLocalLaunchV1(_LocalLaunchFields):
    application: CodingManagedApplicationLaunchV1
    app_tunnel: LocalConnectionRecordV1 | None = field(default=None, repr=False, kw_only=True)
    instance_id: str | None = field(default=None, kw_only=True)
    managed_mux: ManagedMuxServiceBindingV1 | None = field(default=None, repr=False, kw_only=True)

    def __post_init__(self) -> None:
        _validate_managed_local_launch(
            self, application_type=CodingManagedApplicationLaunchV1, product_id="coding",
        )

    @property
    def scopes(self) -> tuple[LocalRecordScopeV1, ...]:
        # Workspace scopes are learned after authenticating the Host.
        return ()


def create_coding_managed_local_launch(
    invocation: ManagedChildInvocationV1, *, session_root: Path,
    application_id: str, endpoint: str, session_discovery: bool = False,
    store_state_root: Path | None = None,
    managed_mux: ManagedMuxServiceBindingV1 | None = None,
) -> CodingManagedLocalLaunchV1:
    """Derive neutral deployment paths; keep canonical Session selection Coding-owned."""
    return _prepare_managed_local_launch(
        invocation, product_id="coding", application_id=application_id, endpoint=endpoint,
        session_root=session_root, session_discovery=session_discovery,
        store_state_root=store_state_root,
        managed_mux=managed_mux,
        make_application=CodingManagedApplicationLaunchV1,
        make_local_launch=CodingManagedLocalLaunchV1,
    )


async def run_coding_foreground_named_mux(
    home: Path, *,
    load_command: Callable[[], Callable[[CodingManagedLocalLaunchV1], _LocalApplicationStartup]],
) -> None:
    await run_foreground_named_mux_application(
        home, home / "state/macos-host",
        application_id="coding.default", endpoint="workspace", session_root=home / "data/sessions",
        make_application=CodingManagedApplicationLaunchV1,
        make_launch=CodingManagedLocalLaunchV1, make_command=load_command(),
    )


def prepare_coding_foreground_local_mux(
    resolve_launch: Callable[[], tuple[Path, Path, str, Path, Path]],
    root: Path,
    endpoint: str,
    session_discovery: bool,
    *,
    make_command: Callable[[CodingLocalLaunchV1], _LocalApplicationStartup],
) -> tuple[Callable[[], dict[str, object]], Callable[[], _LocalApplicationStartup]]:
    """Admit launch facts once for both description and deferred startup."""
    launch = CodingLocalLaunchV1(
        CodingHostedLaunchV1(*resolve_launch()), root, endpoint,
        session_discovery=session_discovery,
    )
    return launch.describe, partial(make_command, launch)


_seen: set[int] = set()
for _launch_item, _legacy_module in (
    (CodingLocalLaunchV1, "hosted_local"),
    (CodingManagedLocalLaunchV1, "managed_local"),
    (create_coding_managed_local_launch, "managed_local"),
):
    _restore_identity(_launch_item, __name__, f"loushang.coding.{_legacy_module}", _seen)
