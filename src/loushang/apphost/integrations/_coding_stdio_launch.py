"""Trusted Coding launch facts for the installed foreground stdio routes."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from loushang.apphost.integrations._coding_hosted_identity import CodingHostedScopeV1
from loushang.apphost.integrations._foreground_launch import (
    _validate_application_launch_roots,
    describe_foreground_launch,
    prepare_foreground_session_roots,
)
from loushang.appserver.protocol import SessionScopeV1
from loushang.appserver.protocol.connection_profile import AppConnectionProfileV1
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


def prepare_coding_hosted_session_roots(launch: CodingHostedLaunchV1) -> None:
    """Prepare owned Session leaves only after an explicit startup is admitted."""
    if type(launch) is not CodingHostedLaunchV1:
        raise TypeError("invalid hosted launch")
    prepare_foreground_session_roots(scope.session_dir for scope in launch.scopes)


_seen: set[int] = set()
for _value in (CodingHostedLaunchV1, prepare_coding_hosted_session_roots):
    _restore_identity(_value, __name__, "loushang.coding.hosted_bootstrap", _seen)
