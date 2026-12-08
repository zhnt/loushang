"""Canonical hosted transcript identity for the retained Coding format."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from loushang.apphost import SessionDiscoveryScope, SessionIdentityProjectionV1
from loushang.apphost.integrations._canonical_transcript_identity import (
    _CanonicalHostedIdentityPolicy,
    canonical_discovery_scope,
    canonical_hosted_scope_fingerprint,
    canonical_transcript_scope_fingerprint,
    validate_canonical_transcript_scope,
)
from loushang.appserver.protocol import SessionIdentityV1, SessionScopeV1
from loushang.harness.conversation import ConversationHeader
from loushang.harness.sdk_surface import _restore_identity

CODING_HOSTED_COMPATIBILITY_ID = "coding-hosted-v1"
_METADATA_KEY = "coding.hosted"
_HOSTED_IDENTITY = _CanonicalHostedIdentityPolicy(
    product_id="coding",
    compatibility_id=CODING_HOSTED_COMPATIBILITY_ID,
    metadata_key=_METADATA_KEY,
    create_namespace="coding.hosted.create/v1",
    workspace_namespace="coding.workspace.scope/v1",
    filename_prefix="hosted-",
    format_id="coding.jsonl",
)


class CodingHostedCatalogError(RuntimeError):
    def __init__(self) -> None:
        super().__init__("coding_hosted_candidate_unavailable")


@dataclass(frozen=True, slots=True)
class CodingHostedScopeV1:
    scope: SessionScopeV1
    session_dir: Path = field(repr=False)
    cwd: Path = field(repr=False)

    workspace_id: str | None = field(default=None, kw_only=True)
    historical_origin: bool = field(default=False, kw_only=True)

    def __post_init__(self) -> None:
        validate_canonical_transcript_scope(
            self.scope, self.session_dir, self.cwd, historical_origin=self.historical_origin,
        )

    @property
    def fingerprint(self) -> str:
        return canonical_hosted_scope_fingerprint(
            self, path_fingerprint=_scope_fingerprint,
            workspace_namespace=_HOSTED_IDENTITY.workspace_namespace,
        )

    @property
    def discovery_scope(self) -> SessionDiscoveryScope:
        return canonical_discovery_scope(self.scope)

    @property
    def source_id(self) -> str:
        return f"coding.hosted.{self.scope.value}.{self.fingerprint}"


def _scope_fingerprint(scope: SessionScopeV1, root: Path, cwd: str) -> str:
    return canonical_transcript_scope_fingerprint(
        scope, root, cwd, namespace="coding.hosted.scope/v1",
    )


def _session_path(root: Path, header: ConversationHeader) -> Path:
    return _hosted_session_path(root, header.conversation_id)


def _hosted_session_path(root: Path, session_id: str) -> Path:
    return _HOSTED_IDENTITY.session_path(root, session_id, error=CodingHostedCatalogError)


@dataclass(frozen=True, slots=True)
class _Record:
    projection: SessionIdentityProjectionV1
    identity: SessionIdentityV1
    scope: CodingHostedScopeV1
    path: Path = field(repr=False)
    operation_id: str
    header: ConversationHeader
    compatible: bool = True


_seen: set[int] = set()
for _value in (
    CodingHostedCatalogError,
    CodingHostedScopeV1,
    _Record,
    _scope_fingerprint,
    _session_path,
    _hosted_session_path,
):
    _restore_identity(_value, __name__, "loushang.coding.hosted_catalog", _seen)
