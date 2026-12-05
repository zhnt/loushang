"""Native indexed transcript operations for a bound Continuity provider."""

from __future__ import annotations

import asyncio
import os
from collections import OrderedDict
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Protocol, cast

from loushang.foundation.platform_paths import resolve_platform_paths
from loushang.harness.continuity.activation import CallbackPreparedActivationLease
from loushang.harness.continuity.composition import canonical_session_directory
from loushang.harness.continuity.import_provider import ContinuityActivationPayload
from loushang.harness.continuity.types import (
    ContinuityArtifactReference,
    ContinuityDiagnostic,
    ContinuityPreview,
    ContinuityPreviewSection,
    ContinuityProviderSourceDescriptor,
    ContinuitySummary,
    ContinuityTarget,
    ProviderPage,
    ProviderPageItem,
    ProviderQuery,
)
from loushang.harness.conversation import IndexedProjection
from loushang.harness.journal._owned_io import settled_io
from loushang.harness.runtime import SessionOperationResult
from loushang.harness.session.composition_evidence import _CompositionChoice
from loushang.harness.transcript import (
    AgentTranscriptSessionCatalog,
    SessionAssetHealthSummary,
    SessionIndexPage,
    SessionQuery,
    SessionSummary,
    same_agent_transcript_session_path,
    session_summary_authority_is_current,
    session_summary_revision,
)
from loushang.harness.transcript.interaction import readonly_transcript_history_text
from loushang.harness.transcript.session_catalog import (
    _PreviewHistory,
    _ResumeHistoryHeader,
    observe_transcript_history,
    read_transcript_history_or_recent,
)

if TYPE_CHECKING:
    from loushang.harness.continuity._binding_lifetime import (
        _ContinuityCompositionLifetime,
    )
    from loushang.harness.continuity._payload_staging import _ContinuityPayloadStaging


class _IndexedHistoryHeader(_ResumeHistoryHeader, Protocol):
    @property
    def product_identity(self) -> str: ...

    @property
    def composition(self) -> _CompositionChoice | None: ...


class _PreviewSnapshotReader(Protocol):
    def __call__(self, path: Path, /, *, max_bytes: int) -> _PreviewHistory: ...


class _PreviewHistoryRuntime(Protocol):
    async def preview_resume_history(
        self, path: str | Path, /, *, max_bytes: int,
    ) -> _PreviewHistory: ...

    async def preview_resume_recent_page(self, path: str | Path, /) -> _PreviewHistory: ...


class _SelectedHistory(_PreviewHistory, Protocol):
    @property
    def selected_records(self) -> Sequence[object]: ...


class _PreparedIndexedSession(Protocol):
    async def consume(self) -> object: ...

    async def abort(self) -> None: ...

    async def close(self) -> None: ...


class _IndexedSessionRuntime(Protocol):
    session_dir: Path

    def try_query_session_index_page(
        self,
        query: SessionQuery | None = None,
        *,
        cursor: str | None = None,
        limit: int = 25,
        ignore_authority: str | Path | None = None,
    ) -> SessionIndexPage: ...

    def request_session_index_refresh(self, *, all_sessions: bool = False) -> None: ...

    def request_session_index_repair(self) -> None: ...

    def request_bounded_session_index_refresh(self) -> None: ...

    def get_current_session(self) -> object | None: ...

    def get_current_session_ref(self) -> str | None: ...

    async def delete_session(self, session_id: str | Path) -> bool: ...

    async def prepare_restore_session_operation(
        self,
        session_id: str | Path,
        *,
        fallback_cwd: str | Path | None = None,
        missing_cwd: str = "error",
    ) -> _PreparedIndexedSession: ...


class _StagedSessionContinuityActivation:
    """Hand a provider's private payload to the original Session restore route."""

    _payload_staging: ClassVar[_ContinuityPayloadStaging]
    _maximum_import_bytes: ClassVar[int]
    _settlement_error_label: ClassVar[str]

    def __init__(
        self,
        runtime: _IndexedSessionRuntime,
        *,
        temporary_root: str | Path | None,
        fallback_cwd: str | Path | None,
        max_bytes: int,
    ) -> None:
        label = self._payload_staging.label
        if isinstance(max_bytes, bool) or not isinstance(max_bytes, int):
            raise TypeError(f"{label} import limit must be an integer")
        if not 1 <= max_bytes <= self._maximum_import_bytes:
            raise ValueError(f"{label} import limit is invalid")
        self._runtime = runtime
        temporary_path = Path(
            temporary_root
            if temporary_root is not None
            else resolve_platform_paths().temporary / "continuity-import"
        ).expanduser()
        # Leave the final component unresolved so staging can reject a symlink.
        absolute = Path(os.path.abspath(temporary_path))
        self._temporary_root = absolute.parent.resolve(strict=False) / absolute.name
        self._fallback_cwd = canonical_session_directory(fallback_cwd)
        self._max_bytes = max_bytes

    async def prepare(
        self,
        target: ContinuityTarget,
        payload: ContinuityActivationPayload,
        source: ContinuityProviderSourceDescriptor,
    ) -> CallbackPreparedActivationLease:
        staging = self._payload_staging
        label = staging.label
        if not isinstance(target, ContinuityTarget):
            raise TypeError(f"{label} activation target is invalid")
        if not isinstance(payload, ContinuityActivationPayload):
            raise TypeError(f"{label} activation payload is invalid")
        if not isinstance(source, ContinuityProviderSourceDescriptor):
            raise TypeError(f"{label} activation source is invalid")
        if source.provider_id != target.provider_id:
            raise ValueError(f"{label} activation source does not own target")
        if payload.byte_size > self._max_bytes:
            raise ValueError(f"{label} activation exceeds Product limit")
        return await CallbackPreparedActivationLease._from_staged_payload(
            target=target,
            payload=payload,
            staging=staging,
            root=self._temporary_root,
            prepare=lambda path: self._runtime.prepare_restore_session_operation(
                path,
                fallback_cwd=self._fallback_cwd,
                missing_cwd="fallback" if self._fallback_cwd is not None else "error",
            ),
            settlement_error_label=self._settlement_error_label,
        )


class _IndexedSessionContinuity:
    """Own the original indexed identity through preview, activation and deletion."""

    _provider_id: ClassVar[str]
    _domain_id: ClassVar[str]
    _conflicted_target_error: ClassVar[type[RuntimeError]]
    _product_label: ClassVar[str]
    _max_preview_cache: ClassVar[int]
    _requires_messages: ClassVar[bool]
    _stale_target_error: ClassVar[type[RuntimeError]]
    _index_status_diagnostics: ClassVar[Mapping[str, tuple[str, str]]]
    _preview_history_bytes: ClassVar[int]
    _preview_recent_type: ClassVar[type[_PreviewHistory]]
    _preview_runtime_type: Callable[[], type[_PreviewHistoryRuntime]]
    _read_preview_header: Callable[[Path], _IndexedHistoryHeader]
    _read_preview_snapshot: _PreviewSnapshotReader
    _read_preview_recent: Callable[[Path], _PreviewHistory]

    def __init__(
        self,
        runtime: _IndexedSessionRuntime,
        *,
        cwd: str | Path | None,
        all_sessions: bool,
    ) -> None:
        self._runtime = runtime
        self._cwd = canonical_session_directory(cwd)
        self._all_sessions = all_sessions
        self._index_refresh_requested = False
        self._preview_items: OrderedDict[str, IndexedProjection[SessionSummary]] = (
            OrderedDict()
        )

    def _summarize(self, indexed: IndexedProjection[SessionSummary]) -> ContinuitySummary:
        summary = indexed.projection
        return ContinuitySummary(
            target=ContinuityTarget(
                provider_id=self._provider_id,
                opaque_id=summary.session_id,
                revision=session_summary_revision(summary, indexed.source_revision),
            ),
            domain_ids=(self._domain_id,),
            primary_domain_id=self._domain_id,
            title=_summary_title(summary),
            updated_at=summary.updated_at,
            created_at=summary.created_at,
            subtitle=_session_subtitle(summary),
            excerpt=summary.last_message_preview or summary.first_message,
            status=_session_status(summary),
            actions=(
                ("activate", "delete")
                if summary.discovery is None or summary.discovery.mode == "canonical"
                else ("activate",)
            ),
        )

    def _discovery_diagnostics(self, page: SessionIndexPage) -> list[ContinuityDiagnostic]:
        return [
            ContinuityDiagnostic(
                code=f"{self._domain_id}_session_discovery_{issue.code}",
                message=f"Ignored Session source {issue.source_id}: {issue.detail}.",
                provider_id=self._provider_id,
            )
            for issue in page.discovery_issues
        ]

    def _require_summary_allowed(self, summary: SessionSummary, *, deleting: bool) -> None:
        discovery = summary.discovery
        if discovery is None:
            return
        if not discovery.resumable:
            raise self._conflicted_target_error(
                "This Session ID has different transcripts in multiple discovery "
                "sources. Select an exact path or resolve the conflict before resume."
            )
        if deleting and discovery.mode != "canonical":
            raise RuntimeError(
                "Compatibility Sessions are read-only; resume them before deletion."
            )

    async def _preview_history(
        self, summary: SessionSummary, path: Path, rows: list[tuple[str, str]],
    ) -> tuple[str | None, bool]:
        """Use the original reader custody and observe the same transcript authority."""
        runtime = self._runtime
        max_bytes = self._preview_history_bytes

        async def read_history() -> _PreviewHistory:
            runtime_type = self._preview_runtime_type()
            if isinstance(runtime, runtime_type):
                return await read_transcript_history_or_recent(
                    partial(runtime_type.preview_resume_history, runtime, path, max_bytes=max_bytes),
                    lambda: runtime_type.preview_resume_recent_page(runtime, path),
                )
            return await read_transcript_history_or_recent(
                partial(settled_io, self._read_preview_snapshot, path, max_bytes=max_bytes),
                lambda: settled_io(self._read_preview_recent, path),
            )

        recent_page_type = self._preview_recent_type
        history, observed, changed = await observe_transcript_history(
            session_id=summary.session_id,
            authority_fingerprint=summary.authority_fingerprint,
            read_header=lambda: settled_io(self._read_preview_header, path),
            read_history=read_history,
            recent_page_type=recent_page_type,
        )
        if history is None:
            rows.append(("History identity", "Changed; refresh" if changed else "Unavailable"))
            return None, changed

        identity = (
            self._product_label if history.product_identity == self._domain_id else "Unverified"
        )
        rows.append(("History identity", identity))
        composition = history.composition
        rows.append((
            "Historical composition",
            composition.set_id if composition is not None else "Legacy unknown",
        ))
        if isinstance(observed, recent_page_type):
            text = readonly_transcript_history_text(observed.records)
            rows.append(("Recent history", "Unverified tail preview"))
            return text, changed
        if observed is None:
            if not changed:
                rows.append(("Recent history", "Bounded preview unavailable"))
            return None, changed

        text = readonly_transcript_history_text(cast(_SelectedHistory, observed).selected_records)
        start_planning = getattr(self._runtime, "start_configured_resume_planning", None)
        if callable(start_planning):
            try:
                planning_started = await start_planning(observed)
            except (OSError, RuntimeError, TypeError, ValueError):
                rows.append(("Resume preparation", "Unavailable"))
            else:
                if planning_started is True:
                    rows.append(("Resume preparation", "In progress"))
        return text, changed

    async def preview(self, target: ContinuityTarget) -> ContinuityPreview:
        indexed = self._cached_target(target)
        summary = indexed.projection
        history_changed = False
        history_text: str | None = None
        rows = [
            ("Session ID", summary.session_id),
            ("Workspace", summary.cwd or "Unknown"),
            (
                "Messages",
                str(summary.message_count)
                if summary.counts_exact
                else f"at least {summary.message_count}",
            ),
            (
                "Entries",
                str(summary.entry_count)
                if summary.counts_exact
                else f"at least {summary.entry_count}",
            ),
        ]
        discovery = summary.discovery
        if discovery is not None:
            mode = "canonical" if discovery.mode == "canonical" else "compatibility"
            rows.extend(
                (
                    ("Storage", f"{discovery.origin.capitalize()} {mode}"),
                    ("Health", discovery.health.replace("_", " ").title()),
                )
            )
            if discovery.aliases:
                rows.append(("Compatible copies", str(len(discovery.aliases))))
            if discovery.conflicts:
                rows.append(("Conflicting copies", str(len(discovery.conflicts))))
        if summary.session_file is not None:
            history_text, history_changed = await self._preview_history(
                summary, summary.session_file, rows
            )
        inspect_assets = getattr(
            self._runtime,
            "inspect_discovered_session_assets",
            None,
        )
        if callable(inspect_assets) and summary.session_file is not None:
            try:
                asset_health = await settled_io(
                    inspect_assets,
                    summary.session_file,
                )
            except (OSError, ValueError):
                asset_health = SessionAssetHealthSummary(state="unavailable")
            if isinstance(asset_health, SessionAssetHealthSummary):
                rows.append(("Assets", _asset_health_label(asset_health)))
        if summary.model:
            provider = summary.model.get("provider")
            model_id = summary.model.get("model_id")
            if provider and model_id:
                rows.append(("Model", f"{provider}/{model_id}"))
        if summary.authority_fingerprint is not None:
            history_changed = (
                not session_summary_authority_is_current(summary) or history_changed
            )
        artifacts = (
            (
                ContinuityArtifactReference(
                    label="Transcript",
                    reference=str(summary.session_file),
                ),
            )
            if summary.session_file is not None
            else ()
        )
        revision = session_summary_revision(summary, indexed.source_revision)
        return ContinuityPreview(
            target=target,
            revision=revision,
            heading=_summary_title(summary),
            sections=(
                ContinuityPreviewSection(
                    kind="text",
                    text=(
                        "History changed; refresh"
                        if history_changed
                        else history_text
                        or summary.last_message_preview
                        or summary.first_message
                    ),
                ),
                ContinuityPreviewSection(
                    kind="key_value",
                    title=f"{self._product_label} session",
                    rows=tuple(rows),
                ),
                ContinuityPreviewSection(
                    kind="artifacts",
                    artifacts=artifacts,
                ),
            ),
            stale=revision != target.revision or history_changed,
        )


    async def query(
        self, request: ProviderQuery
    ) -> ProviderPage:
        current_reference = self._runtime.get_current_session_ref()
        page = await asyncio.to_thread(
            self._runtime.try_query_session_index_page,
            SessionQuery(
                cwd=None if self._all_sessions else self._query_cwd(),
                text=request.text or None,
                sort_by="created" if request.sort_id == "created" else "recent",
                has_messages=self._requires_messages,
                source_mode="canonical" if "delete" in request.required_actions else None,
                exclude_session_file=current_reference,
            ),
            cursor=request.cursor,
            limit=request.limit,
            ignore_authority=current_reference,
        )
        items: list[ProviderPageItem] = []
        for page_item in page.items:
            indexed = page_item.item
            session_id = indexed.projection.session_id
            self._preview_items[session_id] = indexed
            self._preview_items.move_to_end(session_id)
            while len(self._preview_items) > self._max_preview_cache:
                self._preview_items.popitem(last=False)
            items.append(
                ProviderPageItem(
                    summary=self._summarize(indexed),
                    after_cursor=page_item.after_cursor,
                )
            )
        diagnostics = self._discovery_diagnostics(page)
        if page.restart_required:
            status = "expired"
        elif page.index_state != "fresh":
            if not self._index_refresh_requested:
                if page.bounded_fallback:
                    self._runtime.request_bounded_session_index_refresh()
                else:
                    self._runtime.request_session_index_repair()
                self._index_refresh_requested = True
            status = "bounded" if page.bounded_fallback else "unavailable"
        else:
            self._index_refresh_requested = False
            status = None
        if status is not None:
            code, message = self._index_status_diagnostics[status]
            diagnostics.append(
                ContinuityDiagnostic(
                    code=code,
                    message=message,
                    provider_id=self._provider_id,
                )
            )
        return ProviderPage(
            items=tuple(items),
            has_more=page.has_more,
            index_state=(
                "rebuilding" if page.index_state == "unavailable" else page.index_state
            ),
            index_generation=page.index_generation,
            query_snapshot=page.query_snapshot,
            diagnostics=tuple(diagnostics),
        )

    @classmethod
    async def resolve_bound_history_source(
        cls,
        composition: _ContinuityCompositionLifetime,
        target: ContinuityTarget,
        *,
        composition_type: type[_ContinuityCompositionLifetime],
    ) -> str | Path:
        """Resolve an exact native provider from the admitted bound composition."""
        label = cls._product_label
        if not isinstance(composition, composition_type):
            raise TypeError(f"{label} continuity composition is invalid")
        if not isinstance(target, ContinuityTarget):
            raise TypeError(f"{label} continuity target is invalid")
        if target.provider_id != cls._provider_id:
            raise RuntimeError(f"History-first Resume requires a native {label} session target")
        providers = tuple(
            bound.provider
            for bound in composition.hub.composition.continuity_providers
            if bound.provider.descriptor.provider_id == cls._provider_id
        )
        if len(providers) != 1 or type(providers[0]) is not cls:
            raise RuntimeError(f"Native {label} continuity authority is unavailable")
        return await cast("_IndexedSessionContinuity", providers[0]).resolve_history_source(target)

    async def resolve_history_source(
        self,
        target: ContinuityTarget,
    ) -> str | Path:
        """Resolve one current native transcript without preparing a Session."""

        indexed, reference = self._require_listed_source(target)
        await self._require_current_source(indexed)
        return reference

    async def prepare(
        self,
        target: ContinuityTarget,
    ) -> CallbackPreparedActivationLease:
        reference = await self.resolve_history_source(target)
        indexed = self._cached_target(target)
        summary = indexed.projection
        current = self._runtime.get_current_session()
        if current is not None and _same_session_reference(
            self._runtime.get_current_session_ref(),
            reference,
        ):
            return CallbackPreparedActivationLease(
                target=target,
                disposition="in_place",
                consume=lambda: SessionOperationResult(
                    previous=current,
                    current=current,
                    payload=None,
                    cancelled=False,
                ),
            )
        candidate = await self._runtime.prepare_restore_session_operation(reference)
        if (
            summary.authority_fingerprint is not None
            and not session_summary_authority_is_current(summary)
        ):
            await candidate.abort()
            raise self._stale_target_error(
                f"The selected {self._product_label} session changed while it was being prepared."
            )
        return CallbackPreparedActivationLease(
            target=target,
            disposition="in_place",
            consume=candidate.consume,
            abort=candidate.abort,
        )

    async def delete(
        self, target: ContinuityTarget
    ) -> bool:
        indexed, reference = self._require_listed_source(target, deleting=True)
        if _same_session_reference(
            self._runtime.get_current_session_ref(),
            reference,
        ):
            raise ValueError("Cannot delete the currently active session")
        await self._require_current_source(indexed)
        deleted = await self._runtime.delete_session(reference)
        if deleted:
            self._preview_items.pop(target.opaque_id, None)
        return deleted

    def _require_listed_source(
        self,
        target: ContinuityTarget,
        *,
        deleting: bool = False,
    ) -> tuple[IndexedProjection[SessionSummary], str | Path]:
        indexed = self._cached_target(target)
        summary = indexed.projection
        self._require_summary_allowed(summary, deleting=deleting)
        if target.revision != session_summary_revision(summary, indexed.source_revision):
            raise self._stale_target_error(f"The selected {self._product_label} session summary is stale.")
        # Index rows are advisory projections; use the original indexed identity.
        reference = (
            summary.session_id
            if summary.discovery is not None
            else summary.session_file or summary.session_id
        )
        return indexed, reference

    async def _require_current_source(
        self,
        indexed: IndexedProjection[SessionSummary],
    ) -> None:
        summary = indexed.projection
        if summary.authority_fingerprint is not None:
            if session_summary_authority_is_current(summary):
                return
        else:
            revision = await asyncio.to_thread(
                AgentTranscriptSessionCatalog(
                    self._runtime.session_dir
                ).load_authoritative_revision,
                indexed.locator,
            )
            if revision == indexed.source_revision:
                return
        raise self._stale_target_error(f"The selected {self._product_label} session changed after it was listed.")

    def _cached_target(
        self,
        target: ContinuityTarget,
    ) -> IndexedProjection[SessionSummary]:
        if target.provider_id != self._provider_id:
            raise ValueError("continuity target belongs to another Provider")
        try:
            item = self._preview_items[target.opaque_id]
        except KeyError as exc:
            raise self._stale_target_error(
                f"The selected {self._product_label} session is no longer in this query snapshot."
            ) from exc
        self._preview_items.move_to_end(target.opaque_id)
        return item

    def _query_cwd(self) -> str | None:
        if self._cwd is not None:
            return self._cwd
        try:
            value = getattr(self._runtime, "cwd", None)
        except Exception:
            return None
        if not isinstance(value, str) or not value:
            return None
        return canonical_session_directory(value)


def _same_session_reference(
    current: str | None,
    target: str | Path,
) -> bool:
    if current is None:
        return False
    target_text = str(target)
    if current == target_text:
        return True
    return same_agent_transcript_session_path(
        Path(current).expanduser(),
        Path(target_text).expanduser(),
    )


def _summary_title(summary: SessionSummary) -> str:
    for value in (summary.name, summary.first_message, summary.session_id[:8]):
        if isinstance(value, str) and (normalized := " ".join(value.split())):
            return normalized[:512]
    return summary.session_id[:8]


def _session_status(summary: SessionSummary) -> str | None:
    discovery = summary.discovery
    if discovery is None:
        return "Needs attention" if summary.has_diagnostics else None
    if discovery.health == "conflict":
        return "Conflict"
    if discovery.health == "needs_attention":
        return "Needs attention"
    if summary.has_diagnostics:
        return "Needs attention"
    if discovery.health == "legacy":
        return f"Legacy · {discovery.origin}"
    return None


def _session_subtitle(summary: SessionSummary) -> str | None:
    discovery = summary.discovery
    if discovery is None or discovery.mode == "canonical":
        return summary.cwd or None
    origin = discovery.origin.capitalize()
    return f"{summary.cwd or 'Unknown workspace'} · {origin} compatibility"


def _asset_health_label(health: SessionAssetHealthSummary) -> str:
    if health.state == "none":
        return "None"
    if health.state == "unavailable":
        return "Unavailable (preview budget or read boundary)"
    suffix = f" · {health.object_count} objects · {health.total_bytes} bytes"
    if health.state == "available":
        return f"Available{suffix}"
    if health.state == "partial":
        return f"Present (integrity checked on resume){suffix}"
    return (
        f"{health.state.title()}{suffix} · "
        f"{health.missing} missing · {health.corrupt} corrupt"
    )
