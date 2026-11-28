"""Coding's shared-store catalog; discovery scopes are views, not stores.

Explicit composition only: the caller supplies an admitted canonical Session
root and workspace. Construction and discovery create no directories. An
explicit first-initialization grant permits the original transcript writer to
prepare a new root; this module resolves no defaults and does not change
Embedded writer behavior.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import cast

from loushang.apphost.integrations._canonical_transcript_catalog import (
    CanonicalTranscriptScope,
    _ManagedCanonicalTranscriptCatalogMethods,
)
from loushang.appserver.protocol import SessionScopeV1
from loushang.coding.hosted.catalog import (
    _METADATA_KEY,
    CodingHostedScopeV1,
    CodingHostedSessionCatalogV1,
    _Candidate,
    _coding_hosted_record,
    _Record,
    _scope_fingerprint,
)
from loushang.coding.session.manager import (
    resolve_coding_session_binding_input as _resolve_coding_binding_input,
)
from loushang.coding.session.manager import (
    validate_coding_session_restored_header as _validate_coding_restored_header,
)
from loushang.harness.conversation import ConversationHeader
from loushang.harness.runtime import ResolvedRuntimeProfile, RuntimeProfileBinding

_MAX_STORE_OBSERVATIONS = 8


class CodingManagedSessionCatalogV1(
    _ManagedCanonicalTranscriptCatalogMethods[
        _Record, _Candidate, ResolvedRuntimeProfile, RuntimeProfileBinding
    ],
    CodingHostedSessionCatalogV1,
):
    """Reuse the existing owned lifecycle for two views of one physical root."""

    def _maximum_store_observations(self) -> int:
        return _MAX_STORE_OBSERVATIONS

    def __init__(self, *, session_root: Path, workspace: Path, initialize_session_root: bool = False,
                 store_state_root: Path | None = None, workspace_id: str | None = None,
                 historical_origin: bool = False) -> None:
        self._initialize_managed_store(
            store_state_root, initialize_session_root=initialize_session_root
        )
        super().__init__(tuple(
            CodingHostedScopeV1(scope, session_root, workspace, workspace_id=workspace_id, historical_origin=historical_origin)
            for scope in (SessionScopeV1.CWD, SessionScopeV1.USER_HOME)
        ), owned_transcripts=True, store_state_root=store_state_root, store_root_observed=self._root_observed)

    def _project_catalog_record(
        self,
        scope: CanonicalTranscriptScope,
        path: Path,
        before: str,
        header: ConversationHeader,
    ) -> _Record | None:
        scope = cast(CodingHostedScopeV1, scope)
        identity, compatibility, operation = self._managed_record_identity(
            scope, header, metadata_key=_METADATA_KEY,
            continuity_domain="coding.managed.continuity/v1",
            legacy_fingerprint=_scope_fingerprint,
            registered_fingerprint=(
                lambda original: replace(scope, scope=original).fingerprint
            ) if scope.workspace_id is not None else None,
        )
        compatible = True
        try:
            _validate_coding_restored_header(
                header, _resolve_coding_binding_input(True), True
            )
        except (TypeError, ValueError):
            compatible = False
        return _coding_hosted_record(
            scope, path, before, header, identity, compatibility, operation,
            compatible=compatible,
        )

__all__ = ["CodingManagedSessionCatalogV1"]
