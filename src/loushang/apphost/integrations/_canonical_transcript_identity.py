"""Canonical transcript scope, fingerprints, and identity records for AppHost."""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Protocol, cast

from loushang.apphost.contracts import (
    SessionCandidateMode,
    SessionCandidateRefV1,
    SessionCreateIntentV1,
    SessionCreateRequestV1,
    SessionDiscoveryScope,
    SessionIdentityEnvelopeV1,
    SessionIdentityProjectionV1,
)
from loushang.appserver.protocol import (
    SessionIdentityV1,
    SessionOpenSpecV1,
    SessionScopeV1,
)
from loushang.foundation.json import JSONValue
from loushang.harness.conversation import ConversationHeader


class CanonicalTranscriptScope(Protocol):
    @property
    def scope(self) -> SessionScopeV1: ...
    @property
    def session_dir(self) -> Path: ...
    @property
    def cwd(self) -> Path: ...
    @property
    def discovery_scope(self) -> SessionDiscoveryScope: ...
    @property
    def fingerprint(self) -> str: ...
    @property
    def source_id(self) -> str: ...
    @property
    def workspace_id(self) -> str | None: ...
    @property
    def historical_origin(self) -> bool: ...


def session_identity_matches_open(
    request: SessionOpenSpecV1, identity: SessionIdentityV1
) -> bool:
    return (
        identity.product_id == request.product_id
        and identity.continuity_id == request.continuity_id
        and identity.scope is request.scope
        and identity.scope_fingerprint == request.scope_fingerprint
        and (request.session_id is None or identity.session_id == request.session_id)
    )


def canonical_discovery_scope(scope: SessionScopeV1) -> SessionDiscoveryScope:
    return (
        SessionDiscoveryScope.CURRENT_DIRECTORY
        if scope is SessionScopeV1.CWD
        else SessionDiscoveryScope.USER_GLOBAL_CANONICAL
    )


def validate_canonical_transcript_scope(
    scope: SessionScopeV1, session_dir: Path, cwd: Path, *, historical_origin: bool,
) -> None:
    if type(scope) is not SessionScopeV1:
        raise ValueError("invalid hosted scope")
    for path in (session_dir, cwd):
        if not isinstance(path, Path) or not path.is_absolute():
            raise ValueError("hosted scope requires admitted absolute paths")
        if (path != cwd or not historical_origin) and path != path.resolve():
            raise ValueError("hosted scope paths must already be canonical")
    if not historical_origin and not cwd.is_dir():
        raise ValueError("hosted workspace must exist")


def canonical_transcript_scope_fingerprint(
    scope: SessionScopeV1, root: Path, cwd: str, *, namespace: str,
) -> str:
    parts = [namespace, scope.value, os.path.normcase(str(root))]
    if scope is SessionScopeV1.CWD:
        parts.append(os.path.normcase(cwd))
    return sha256("\0".join(parts).encode()).hexdigest()


def _registered_workspace_fingerprint(
    scope: SessionScopeV1, workspace_id: str, *, namespace: str,
) -> str:
    document = f"{namespace}\0{scope.value}\0{workspace_id}"
    return sha256(document.encode()).hexdigest()


def canonical_hosted_scope_fingerprint(
    scope: CanonicalTranscriptScope, *,
    path_fingerprint: Callable[[SessionScopeV1, Path, str], str],
    workspace_namespace: str,
) -> str:
    """Identify a registered workspace view or its original path-bound scope."""
    if scope.workspace_id is not None:
        return _registered_workspace_fingerprint(
            scope.scope, scope.workspace_id, namespace=workspace_namespace,
        )
    return path_fingerprint(scope.scope, scope.session_dir, str(scope.cwd))


def canonical_session_identity_from_envelope(
    envelope: SessionIdentityEnvelopeV1,
    *,
    discovery_scope: SessionDiscoveryScope,
    scope_fingerprint: str,
    product_id: str,
    label: str,
) -> SessionIdentityV1:
    """Project a path-free AppHost envelope at the Product service boundary."""
    if type(envelope) is not SessionIdentityEnvelopeV1 or envelope.product_id != product_id:
        raise ValueError(f"{label} hosted Session envelope is invalid")
    if type(discovery_scope) is not SessionDiscoveryScope:
        raise TypeError(f"{label} hosted discovery scope is invalid")
    scope = (
        SessionScopeV1.CWD
        if discovery_scope is SessionDiscoveryScope.CURRENT_DIRECTORY
        else SessionScopeV1.USER_HOME
    )
    return SessionIdentityV1(
        product_id=envelope.product_id,
        continuity_id=envelope.continuity_id,
        session_id=envelope.session_id,
        scope=scope,
        scope_fingerprint=scope_fingerprint,
    )


def canonical_create_session_id(request: SessionCreateRequestV1, *, namespace: str) -> str:
    parts = (namespace, request.product_id, request.creator_scope_id, request.operation_id)
    return sha256("\0".join(parts).encode()).hexdigest()


def project_canonical_transcript_identity(
    scope: CanonicalTranscriptScope, identity: SessionIdentityV1, revision: str, *,
    product_id: str, compatibility_id: str, format_id: str,
) -> SessionIdentityProjectionV1:
    envelope = SessionIdentityEnvelopeV1(
        product_id, compatibility_id, identity.continuity_id, identity.session_id,
        format_id, identity.session_id,
    )
    return SessionIdentityProjectionV1(
        SessionCandidateRefV1(scope.source_id, identity.session_id, revision),
        scope.discovery_scope, SessionCandidateMode.CANONICAL, envelope,
    )


def canonical_create_metadata(
    intent: SessionCreateIntentV1,
    scope: CanonicalTranscriptScope,
    session_id: str,
    *,
    compatibility_id: str,
) -> dict[str, JSONValue]:
    return {
        "version": 1,
        "compatibilityId": compatibility_id,
        "continuityId": intent.request.requested_continuity_id,
        "sessionId": session_id,
        "scope": scope.scope.value,
        "scopeFingerprint": scope.fingerprint,
        "operationId": intent.request.operation_id,
    }


def read_canonical_create_identity(
    header: ConversationHeader,
    *,
    scope: SessionScopeV1,
    fingerprint: str,
    product_id: str,
    metadata_key: str,
    create_identity: Callable[[SessionCreateRequestV1], str],
    error: type[RuntimeError],
) -> tuple[SessionIdentityV1, str, str]:
    """Authenticate versioned create metadata against its original catalog scope."""
    raw = header.metadata.get(metadata_key)
    if not isinstance(raw, Mapping) or set(raw) != {
        "version",
        "compatibilityId",
        "continuityId",
        "sessionId",
        "scope",
        "scopeFingerprint",
        "operationId",
    }:
        raise error()
    if type(raw["version"]) is not int or raw["version"] != 1:
        raise error()
    if any(type(value) is not str for key, value in raw.items() if key != "version"):
        raise error()
    if (
        raw["sessionId"] != header.conversation_id
        or raw["scope"] != scope.value
        or raw["scopeFingerprint"] != fingerprint
    ):
        raise error()
    operation_id = cast(str, raw["operationId"])
    continuity_id = cast(str, raw["continuityId"])
    request = SessionCreateRequestV1(
        product_id,
        fingerprint,
        operation_id,
        requested_continuity_id=continuity_id,
        requested_scope=canonical_discovery_scope(scope),
    )
    if create_identity(request) != header.conversation_id:
        raise error()
    identity = SessionIdentityV1(
        product_id, continuity_id, header.conversation_id, scope, fingerprint
    )
    return identity, cast(str, raw["compatibilityId"]), operation_id


@dataclass(frozen=True, slots=True)
class _CanonicalHostedIdentityPolicy:
    product_id: str
    compatibility_id: str
    metadata_key: str
    create_namespace: str
    workspace_namespace: str
    filename_prefix: str
    format_id: str

    def create_identity(self, request: SessionCreateRequestV1) -> str:
        return canonical_create_session_id(request, namespace=self.create_namespace)

    def filename(self, session_id: str) -> str:
        return f"{self.filename_prefix}{session_id}.jsonl"

    def session_path(
        self, root: Path, session_id: str, *, error: type[RuntimeError],
    ) -> Path:
        if len(session_id) != 64 or any(char not in "0123456789abcdef" for char in session_id):
            raise error()
        return root / self.filename(session_id)

    def header_identity(
        self, header: ConversationHeader, *, scope: SessionScopeV1,
        fingerprint: str, error: type[RuntimeError],
    ) -> tuple[SessionIdentityV1, str, str]:
        return read_canonical_create_identity(
            header, scope=scope, fingerprint=fingerprint,
            product_id=self.product_id, metadata_key=self.metadata_key,
            create_identity=self.create_identity, error=error,
        )

    def header_metadata(
        self, intent: SessionCreateIntentV1, scope: CanonicalTranscriptScope, session_id: str,
    ) -> dict[str, JSONValue]:
        return {self.metadata_key: canonical_create_metadata(
            intent, scope, session_id, compatibility_id=self.compatibility_id,
        )}
