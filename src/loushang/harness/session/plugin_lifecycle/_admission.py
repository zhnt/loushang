"""Independent inspection and preparation of pre-fence Session admission."""

from __future__ import annotations

from collections.abc import Iterator
from functools import partial
from pathlib import Path
from typing import Protocol

from loushang.harness.journal import (
    DURABLE_LOCKED_JOURNAL,
    JournalLockUnavailable,
    journal_file_lock,
)
from loushang.harness.journal._lookup import (
    JournalIndexRequired,
    inspect_admission_index,
    require_prepared_journals,
)
from loushang.harness.journal._lookup import (
    admission_read_scope as admission_read_scope,
)
from loushang.harness.journal._lookup import (
    interactive_session_start as interactive_session_start,
)
from loushang.harness.plugin_management.instance_runtime import (
    _INSTANCE_INDEX_SCHEMA,
    plugin_instance_security_acceptance_journal_path,
)
from loushang.harness.plugin_management.package_gc_reservation import _SESSION_SCHEMA


class AdmissionLayout(Protocol):
    """Only journal paths participate in observation."""

    @property
    def instance_runtime(self) -> Path: ...

    @property
    def desired_state(self) -> Path: ...

    @property
    def management_operations(self) -> Path: ...

    @property
    def retirement_intents(self) -> Path: ...

    @property
    def retirement_sets(self) -> Path: ...

    @property
    def package_gc_reservations(self) -> Path: ...

    @property
    def enablement_migration(self) -> Path: ...


def legacy_admission_pending(layout: AdmissionLayout) -> bool:
    """Only a reason to withhold plugins. This observation never grants access."""
    if not layout.instance_runtime.is_file():
        return False
    for _, item in _observations(layout, foreground=True):
        if item["state"] in {"current", "sealed", "absent"}:
            continue
        if item["state"] == "stale" and item.get("dependencies_only"):
            continue
        # An unreadable checkpoint must not send startup through the
        # compatibility reader or quarantine a database in the foreground.
        return True
    require_prepared_journals(
        layout.instance_runtime,
        layout.desired_state,
        layout.management_operations,
        layout.enablement_migration,
        plugin_instance_security_acceptance_journal_path(layout.instance_runtime),
        layout.package_gc_reservations,
    )
    return False


def _observe(
    path: Path,
    *dependencies: Path,
    gate: Path | None = None,
    schema: bytes = b"",
    optional: bool = False,
    blocking: bool = False,
    seal_only: bool = False,
    seal_on_absence: bool = False,
) -> dict[str, str | int]:
    try:
        if optional and not path.exists() and not path.is_symlink():
            return {"state": "absent", "revision": 0}
        if path.is_symlink():
            return {"state": "unavailable"}
        with journal_file_lock(
            path,
            "shared",
            create=False,
            blocking=blocking,
            lock_suffix=DURABLE_LOCKED_JOURNAL.lock_suffix,
        ):
            return inspect_admission_index(
                path, *dependencies, gate=gate, schema=schema,
                seal_only=seal_only, seal_on_absence=seal_on_absence,
            )
    except JournalLockUnavailable:
        return {"state": "busy"}
    except OSError:
        return {"state": "unavailable"}


def _observations(
    layout: AdmissionLayout, *, foreground: bool
) -> Iterator[tuple[str, dict[str, str | int]]]:
    gate = layout.package_gc_reservations
    dependencies = (
        layout.desired_state,
        layout.retirement_intents,
        layout.retirement_sets,
    )
    # Only the instance journal supports partially committed import pages.
    # Check it first so an entirely unprepared workspace stops immediately.
    yield (
        "instance",
        _observe(
            layout.instance_runtime,
            *dependencies,
            gate=gate,
            schema=_INSTANCE_INDEX_SCHEMA,
            blocking=foreground,
        ),
    )
    observe = partial(_observe, blocking=foreground, seal_only=foreground)
    yield "management", observe(layout.management_operations, *dependencies, gate=gate)
    yield "desired", observe(layout.desired_state, gate=gate)
    # No migration journal is normal. Its guarded compatibility reader
    # distinguishes a verified empty binding from a deleted source.
    yield "migration", observe(layout.enablement_migration, seal_on_absence=True)
    yield (
        "security",
        observe(
            plugin_instance_security_acceptance_journal_path(layout.instance_runtime),
            optional=True,
        ),
    )
    yield "reservation", observe(gate, schema=_SESSION_SCHEMA, optional=True)


def admission_status(layout: AdmissionLayout) -> dict:
    """One observation per journal. An acquisition must still verify its own selection."""
    journals = dict(_observations(layout, foreground=False))
    incomplete = [
        name
        for name, item in journals.items()
        if item["state"] not in {"current", "absent"}
    ]
    return dict(complete=not incomplete, incomplete=incomplete, journals=journals)


def prepare_admission(lifecycle, budget_bytes: int | None = None) -> dict:
    """Stage admission separately from owner evidence, retirement, and package GC."""
    layout = lifecycle.layout
    gate = lifecycle._gc_reservations
    lifecycle.enablement_migrations._prepare_admission()
    lifecycle.desired.prepare_session_selection()
    if budget_bytes is None:
        revision = lifecycle.instances.prepare_session_index()
        done = True
    else:
        done, revision = lifecycle.instances.prepare_index_page(
            budget_bytes=budget_bytes
        )
    report = dict(complete=False, instance_revision=revision)
    if not done:
        return report

    # A recovery which settled a pending command leaves its snapshot stale.
    # Confirm the new head before reporting completion to the operator.
    lifecycle.management.recover(session_start=True)
    lifecycle.security.prepare_acceptance_index()
    with gate._session_guard():
        pass

    status = admission_status(layout)
    if not status["complete"]:
        raise JournalIndexRequired(
            "Incomplete admission checkpoints: " + ", ".join(status["incomplete"])
        )
    if status["journals"]["instance"]["revision"] != revision:
        raise JournalIndexRequired(
            "Instance changed during preparation, retry the page"
        )
    return {
        "complete": True,
        **{
            f"{key}_revision": row["revision"]
            for key, row in status["journals"].items()
        },
    }
