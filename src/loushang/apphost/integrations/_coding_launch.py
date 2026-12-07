"""Admit Coding's explicit and managed Hosted launches using AppHost owners."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from loushang.apphost.integrations._coding_hosted_identity import CodingHostedScopeV1
from loushang.apphost.integrations._foreground_launch import (
    _validate_application_launch_roots,
    describe_foreground_launch,
    prepare_foreground_session_roots,
    validate_managed_application_launch,
)
from loushang.apphost.local_application import (
    _describe_explicit_local_launch,
    _explicit_local_scopes,
    _LocalLaunchFields,
    _prepare_managed_local_launch,
    _validate_explicit_local_launch,
    _validate_managed_local_launch,
)
from loushang.apphost.managed.invocation import ManagedChildInvocationV1
from loushang.appserver.local_record import LocalConnectionRecordV1, LocalRecordScopeV1
from loushang.appserver.protocol import SessionScopeV1
from loushang.appserver.protocol.connection_profile import AppConnectionProfileV1
from loushang.appservice.managed_mux import ManagedMuxServiceBindingV1
from loushang.foundation.dataclass_records import compatibility_record
from loushang.harness.sdk_surface import _restore_identity


@dataclass(frozen=True, slots=True)
class CodingHostedLaunchV1:
    """Trusted launch facts, never decoded from a client or continuity record."""

    workspace: Path = field(repr=False)
    application_root: Path = field(repr=False)
    application_id: str
    cwd_sessions: Path = field(repr=False)
    home_sessions: Path = field(repr=False)

    def __post_init__(self) -> None:
        _validate_application_launch_roots(
            self.application_id, self.workspace, self.application_root,
            self.cwd_sessions, self.home_sessions,
            canonical_error="hosted paths must be explicitly canonical",
            missing_error="hosted workspace and application parent must exist",
            overlap_error="hosted application and Session roots must be separate",
        )

    @property
    def scopes(self) -> tuple[CodingHostedScopeV1, ...]:
        return (
            CodingHostedScopeV1(SessionScopeV1.CWD, self.cwd_sessions, self.workspace),
            CodingHostedScopeV1(
                SessionScopeV1.USER_HOME, self.home_sessions, self.workspace
            ),
        )

    def describe(
        self, *, profile: AppConnectionProfileV1 = AppConnectionProfileV1.STDIO
    ) -> dict[str, object]:
        return describe_foreground_launch(
            profile, product_id="coding", application_id=self.application_id,
            read_scopes=lambda: self.scopes,
        )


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


def prepare_coding_hosted_session_roots(launch: CodingHostedLaunchV1) -> None:
    """Prepare owned Session leaves only after an explicit startup is admitted."""
    if type(launch) is not CodingHostedLaunchV1:
        raise TypeError("invalid hosted launch")
    prepare_foreground_session_roots(scope.session_dir for scope in launch.scopes)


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


_seen: set[int] = set()
for _launch_item, _legacy_module in (
    (CodingHostedLaunchV1, "hosted_bootstrap"),
    (CodingManagedApplicationLaunchV1, "managed_bootstrap"),
    (CodingLocalLaunchV1, "hosted_local"),
    (CodingManagedLocalLaunchV1, "managed_local"),
    (prepare_coding_hosted_session_roots, "hosted_bootstrap"),
    (create_coding_managed_local_launch, "managed_local"),
):
    _restore_identity(_launch_item, __name__, f"loushang.coding.{_legacy_module}", _seen)
