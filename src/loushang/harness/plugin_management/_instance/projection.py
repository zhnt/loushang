"""SQLite index lifecycle and paged import projection for the Plugin Instance ledger."""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from typing import Protocol

from loushang.harness.journal import (
    DURABLE_LOCKED_JOURNAL,
    journal_file_lock,
)
from loushang.harness.journal._lookup import (
    GrowthVerification,
    JournalAppends,
    JournalIndex,
    JournalIndexRequired,
    complete_import,
    decode_index_record,
    update_index,
)
from loushang.harness.plugin_management._instance.identity import (
    _index_operation,
    _installation_key,
    _ref_key,
)
from loushang.harness.plugin_management._instance.records import (
    PluginInstanceLeaseFamilyV1,
    PluginInstanceRuntimeEventV1,
)
from loushang.harness.plugin_management._instance.replay import (
    _InstanceImport,
    _ReplayedInstanceRuntime,
    _SourceEvidence,
)
from loushang.harness.plugin_management.state.retirement import PluginRetirementIntentV1
from loushang.harness.sdk_surface import _restore_module_identities


class _IndexHost(Protocol):
    """Ledger operations needed under the projection's lock and page scopes."""

    @property
    def path(self) -> Path: ...

    @property
    def management_operation_journal_path(self) -> Path: ...

    def _session_index(
        self, *, existing_only: bool = False
    ) -> AbstractContextManager[JournalIndex | None]: ...

    def _can_reuse_import(self) -> bool: ...

    def _load_sources(self) -> _SourceEvidence: ...

    def _refresh_dependencies(
        self, index: JournalIndex, sources: _SourceEvidence
    ) -> None: ...

    def _page_controls(self, index: JournalIndex) -> _ReplayedInstanceRuntime: ...

    def _stage_page(
        self,
        index: JournalIndex,
        sources: _SourceEvidence,
        replayed: _ReplayedInstanceRuntime,
        budget: int,
        *,
        continued: bool = False,
    ) -> None: ...

    def _append_event_unlocked(self, event: PluginInstanceRuntimeEventV1) -> None: ...


class PluginInstanceIndexProjection:
    """Coordinate paged imports and advance the index after durable appends."""

    def __init__(self, ledger: _IndexHost) -> None:
        self._ledger = ledger

    def session_index(
        self, *, existing_only: bool = False
    ) -> AbstractContextManager[JournalIndex | None]:
        return self._ledger._session_index(existing_only=existing_only)

    def advance_management_append(
        self, batch: JournalAppends, intent: PluginRetirementIntentV1 | None
    ) -> None:
        """Called with the operation lock held, after the durable terminal record."""
        ledger = self._ledger
        try:
            if not ledger.path.exists():
                return
            with (
                journal_file_lock(
                    ledger.path,
                    "exclusive",
                    lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
                    blocking=False,
                ),
                self.session_index(existing_only=True) as index,
            ):
                if index is None or not index.dependencies_changed:
                    return

                def advance(target: JournalIndex) -> None:
                    if not target.follows_appends(batch, target.revision):
                        return
                    if intent is not None and target.contains(
                        "active", _ref_key(intent.instance_revision_ref)
                    ):
                        installation = (
                            intent.source_transition.mutation.installation_key
                        )
                        target.put(
                            "predecessor",
                            _installation_key(installation),
                            json.dumps(intent.to_dict()),
                        )
                    target.checkpoint(target.revision)

                update_index(index, advance)
        except OSError:
            # The command already committed. A busy or unavailable cache will
            # be revalidated under the ordinary reader's locks.
            return

    @contextmanager
    def locked_import_index(self) -> Iterator[JournalIndex]:
        ledger = self._ledger
        with (
            journal_file_lock(
                ledger.path,
                "exclusive",
                lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
            ),
            self.session_index() as index,
        ):
            if index is None:
                raise JournalIndexRequired("Instance journal checkpoint unavailable")
            yield index

    def prepare_index_page(
        self, budget_bytes: int, progress: GrowthVerification | None
    ) -> tuple[bool, int]:
        ledger = self._ledger
        if budget_bytes <= 0:
            raise ValueError("Expected a positive import budget")
        batch = progress if isinstance(progress, _InstanceImport) else None
        with journal_file_lock(
            ledger.management_operation_journal_path,
            "exclusive",
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            # Verify an old prefix without rereading management history.
            with self.locked_import_index() as index:
                if index.current:
                    return True, index.revision
                if not index.resume_growth(budget_bytes, progress):
                    return False, index.revision
                stamp = index.source_stamp()
                if (
                    batch is not None
                    and batch.stamp == stamp
                    and batch.sources is not None
                ):
                    return self.commit_import_page(
                        index, batch.sources, budget_bytes, batch
                    )

            # Respect the original source-before-instance lock order. A
            # source reader may repair its tail, invalidating the prior stamp.
            sources = ledger._load_sources()
            with self.locked_import_index() as index:
                if index.source_stamp() != stamp:
                    return False, 0
                if index.current:
                    return True, index.revision
                if not index.resume_growth(budget_bytes, progress):
                    return False, index.revision
                if batch is not None:
                    batch.controls = batch.position = None
                    batch.stamp, batch.sources = stamp, sources
                return self.commit_import_page(index, sources, budget_bytes, batch)

    def commit_import_page(
        self,
        index: JournalIndex,
        sources: _SourceEvidence,
        budget_bytes: int,
        batch: _InstanceImport | None,
    ) -> tuple[bool, int]:
        ledger = self._ledger
        if index.dependencies_changed:
            ledger._refresh_dependencies(index, sources)
        else:
            # A competing importer can advance an unchanged source. Only reuse
            # controls at the exact cursor sealed by our previous page.
            if (
                batch is not None
                and batch.controls is not None
                and batch.position == (index.offset, index.revision)
            ):
                replayed = batch.controls
                continued = True
            else:
                replayed = ledger._page_controls(index)
                continued = False
            if batch is not None:
                # Applying a page mutates controls even if sealing later fails.
                batch.controls = batch.position = None
            update_index(
                index,
                lambda target: ledger._stage_page(
                    target, sources, replayed, budget_bytes, continued=continued
                ),
            )
            if batch is not None and index.offset:
                batch.controls = replayed
                batch.position = index.offset, index.revision
        if not index.current and not index.offset:
            raise JournalIndexRequired("Instance journal checkpoint unavailable")
        return index.current, index.revision

    def prepare_session_index(self) -> int:
        return complete_import(
            self.prepare_index_page,
            progress=_InstanceImport() if self._ledger._can_reuse_import() else None,
        )

    def append_indexed_event(
        self,
        index: JournalIndex,
        event: PluginInstanceRuntimeEventV1,
        *,
        released: PluginInstanceLeaseFamilyV1 | None = None,
    ) -> None:
        self._ledger._append_event_unlocked(event)

        def advance(target: JournalIndex) -> None:
            _index_operation(target, event, target.appended_span(), released=released)
            if event.activation is not None:
                target.put(
                    "active-installation",
                    _installation_key(event.activation.installation_key),
                    _ref_key(event.activation.instance_revision_ref),
                )
                target.put(
                    "active",
                    _ref_key(event.activation.instance_revision_ref),
                    json.dumps(event.activation.to_dict()),
                )
            elif event.retirement_intent is not None:
                key = _ref_key(event.retirement_intent.instance_revision_ref)
                target.remove("active", key, 0)
                target.put("draining", key, "")
                installation = (
                    event.retirement_intent.source_transition.mutation.installation_key
                )
                target.remove("active-installation", _installation_key(installation), 0)
                target.remove("predecessor", _installation_key(installation), 0)
            elif event.revocation is not None:
                key = _ref_key(event.revocation.instance_revision_ref)
                target.remove("active", key, 0)
                target.remove("draining", key, 0)
                installation = event.revocation.installation_key
                predecessor = _installation_key(installation)
                if target.get("active-installation", predecessor) == [key]:
                    target.remove("active-installation", predecessor, 0)
                for raw in target.get("predecessor", predecessor):
                    if (
                        PluginRetirementIntentV1.from_dict(
                            decode_index_record(raw)
                        ).instance_revision_ref
                        == event.revocation.instance_revision_ref
                    ):
                        target.remove("predecessor", predecessor, 0)
            elif event.completion is not None:
                target.remove(
                    "draining", _ref_key(event.completion.instance_revision_ref), 0
                )
            target.checkpoint(event.journal_revision)

        update_index(index, advance)


_restore_module_identities(
    globals(), __name__, "loushang.harness.plugin_management.instance_index_projection"
)
