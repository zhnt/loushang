"""SQLite index lifecycle and paged import projection for the Plugin Instance ledger."""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from typing import TYPE_CHECKING

from loushang.harness.journal import (
    DURABLE_LOCKED_JOURNAL,
    SORTED_UNICODE_JSONL_FORMAT,
    append_jsonl_record,
    journal_file_lock,
)
from loushang.harness.journal._lookup import (
    GrowthVerification,
    JournalAppends,
    JournalIndex,
    JournalIndexRequired,
    complete_import,
    decode_index_record,
    journal_index,
    update_index,
)
from loushang.harness.plugin_management.instance_records import (
    PLUGIN_INSTANCE_RUNTIME_EVENT_CODEC,
    PluginInstanceLeaseFamilyV1,
    PluginInstanceRuntimeEventV1,
)
from loushang.harness.plugin_management.ledger import PluginDesiredStateLedger
from loushang.harness.plugin_management.retirement import (
    PluginRetirementIntentLedger,
    PluginRetirementIntentV1,
)
from loushang.harness.plugin_management.retirement_sets import PluginRetirementSetLedger

if TYPE_CHECKING:
    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeLedger,
        _InstanceImport,
        _SourceEvidence,
    )


class PluginInstanceIndexProjection:
    """Own session-index setup, paged import transactions, and post-commit index advance."""

    def __init__(self, ledger: PluginInstanceRuntimeLedger) -> None:
        self._ledger = ledger

    def session_index(
        self, *, existing_only: bool = False
    ) -> AbstractContextManager[JournalIndex | None]:
        ledger = self._ledger
        # A read-only management binding cannot create or repair a cache.
        if not ledger._load_policy.create_lock:
            return nullcontext(None)
        from loushang.harness.plugin_management.instance_runtime import (
            _INSTANCE_INDEX_SCHEMA,
        )

        return journal_index(
            ledger._path,
            ledger._desired_state.path,
            ledger._retirement_intents.path,
            ledger._retirement_sets.path,
            gate=ledger._gc_gate,
            schema=_INSTANCE_INDEX_SCHEMA,
            existing_only=existing_only,
            admission=True,
        )

    def advance_management_append(
        self, batch: JournalAppends, intent: PluginRetirementIntentV1 | None
    ) -> None:
        """Called with the operation lock held, after the durable terminal record."""
        from loushang.harness.plugin_management.instance_runtime import _ref_key

        ledger = self._ledger
        try:
            if not ledger._path.exists():
                return
            with (
                journal_file_lock(
                    ledger._path,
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
                            json.dumps(installation.to_dict(), sort_keys=True),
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
                ledger._path,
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
        from loushang.harness.plugin_management.instance_runtime import _InstanceImport

        ledger = self._ledger
        if budget_bytes <= 0:
            raise ValueError("Expected a positive import budget")
        batch = progress if isinstance(progress, _InstanceImport) else None
        with journal_file_lock(
            ledger._operation_path,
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
        from loushang.harness.plugin_management.instance_runtime import _empty_replay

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
                replayed = ledger._controls(index) if index.offset else _empty_replay()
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
        from loushang.harness.plugin_management.instance_runtime import _InstanceImport

        ledger = self._ledger
        reusable = (
            type(ledger._desired_state) is PluginDesiredStateLedger
            and type(ledger._retirement_intents) is PluginRetirementIntentLedger
            and type(ledger._retirement_sets) is PluginRetirementSetLedger
            and ledger._retirement_sets._retirement_intents
            is ledger._retirement_intents
        )
        return complete_import(
            self.prepare_index_page, progress=_InstanceImport() if reusable else None
        )

    def append_indexed_event(
        self,
        index: JournalIndex,
        event: PluginInstanceRuntimeEventV1,
        *,
        released: PluginInstanceLeaseFamilyV1 | None = None,
    ) -> None:
        from loushang.harness.plugin_management.instance_runtime import (
            _index_operation,
            _installation_key,
            _ref_key,
        )

        ledger = self._ledger
        append_jsonl_record(
            ledger._path,
            event,
            record_codec=PLUGIN_INSTANCE_RUNTIME_EVENT_CODEC,
            format_profile=SORTED_UNICODE_JSONL_FORMAT,
            durability=ledger._unlocked_durability,
        )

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
