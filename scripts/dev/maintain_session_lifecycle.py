"""Explicit maintenance for existing pre-fence Coding workspaces. No Package GC."""

from __future__ import annotations

import argparse
import json
import sqlite3
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from time import monotonic, time

from loushang.harness.cli.session_maintenance import maintenance_lock_path
from loushang.harness.journal import JournalLockUnavailable, journal_file_lock
from loushang.harness.journal._lookup import JournalIndexRequired
from loushang.harness.package_product._coding_package_layout import (
    coding_fenced_product_exists,
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.plugin_management.retirement import PluginRetirementIntentLedger
from loushang.harness.plugin_management.retirement_sets import (
    _OutcomeBudget,
    _OutcomePageFull,
)
from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
    build_coding_plugin_lifecycle,
)


def _open_state(state: Path) -> sqlite3.Connection:
    if state.is_symlink() or (state.exists() and state.stat().st_nlink != 1):
        raise PermissionError(state)
    db = sqlite3.connect(state, timeout=0)
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute(
        "CREATE TABLE IF NOT EXISTS retirement_pass (id INTEGER PRIMARY KEY, cursor TEXT,"
        " rounds INTEGER, waiting INTEGER, updated REAL)"
    )
    db.execute(
        "CREATE TABLE IF NOT EXISTS retirement_wait (intent TEXT PRIMARY KEY, since REAL)"
    )
    db.execute("CREATE INDEX IF NOT EXISTS waiting_since ON retirement_wait(since)")
    db.execute(
        "CREATE TABLE IF NOT EXISTS retirement_pause (intent TEXT PRIMARY KEY,"
        " reason TEXT, required_bytes INTEGER)"
    )
    return db


def _retirement_status(db: sqlite3.Connection, *, details: bool = False) -> dict:
    row = db.execute(
        "SELECT cursor,rounds,waiting,updated FROM retirement_pass WHERE id=1"
    ).fetchone()
    cursor, rounds, waiting, updated = row or ("", 0, 0, None)
    oldest = db.execute("SELECT min(since) FROM retirement_wait").fetchone()[0]
    report = dict(
        next=cursor or None,
        completed_passes=rounds,
        waiting=waiting,
        updated=updated,
        oldest_wait_seconds=max(0, time() - oldest) if oldest is not None else None,
    )

    if details:
        # Aggregate only on explicit status requests, never per scheduled page.
        report["waiting_by_reason"] = dict(
            db.execute(
                "SELECT coalesce(reason,'held'),count(*) FROM retirement_wait "
                "LEFT JOIN retirement_pause USING(intent) GROUP BY 1"
            )
        )
        report["max_required_bytes"] = db.execute(
            "SELECT max(required_bytes) FROM retirement_wait JOIN retirement_pause USING(intent)"
        ).fetchone()[0]
    return report


def reconcile_page(
    lifecycle,
    state: Path,
    *,
    limit: int,
    budget_ms: int,
    budget_bytes: int = 1_048_576,
    max_outcomes: int = 1024,
) -> dict:
    """Offline only. Bound new outcome writes across all handoffs in a page."""
    if not 1 <= limit <= 1024 or min(budget_ms, budget_bytes, max_outcomes) <= 0:
        raise ValueError("Invalid retirement page budget")
    deadline = monotonic() + budget_ms / 1000
    budget = _OutcomeBudget(max_outcomes, budget_bytes, lambda: monotonic() >= deadline)
    partial = None
    intents = PluginRetirementIntentLedger(lifecycle.layout.retirement_intents)
    with closing(_open_state(state)) as db:
        prior = _retirement_status(db)
        cursor = prior["next"] or ""
        rounds, waiting = prior["completed_passes"], prior["waiting"]
        examined = 0
        stopped = "deadline"
        while examined < limit and monotonic() < deadline:
            try:
                page = intents.intent_page(after=cursor, limit=2, blocking=False)
                if page:
                    if monotonic() >= deadline:
                        break
                    intent = page[0]
                    pending = lifecycle.reconcile_retirement(intent, budget=budget)
            except _OutcomePageFull as pause:
                stopped = str(pause)
                partial = intent.retirement_id
                pending = True
            except JournalLockUnavailable:
                stopped = "busy"
                break
            # No foreground lock is held across this checkpoint. A crash before
            # commit repeats the same authoritative, idempotent handoff.
            now = time()
            with db:
                if page:
                    key = intent.retirement_id
                    if pending:
                        waiting += db.execute(
                            "INSERT OR IGNORE INTO retirement_wait VALUES(?,?)",
                            (key, now),
                        ).rowcount
                    else:
                        waiting -= db.execute(
                            "DELETE FROM retirement_wait WHERE intent=?", (key,)
                        ).rowcount
                    if partial:
                        db.execute(
                            "INSERT OR REPLACE INTO retirement_pause VALUES(?,?,?)",
                            (key, stopped, budget.required_bytes),
                        )
                    else:
                        db.execute(
                            "DELETE FROM retirement_pause WHERE intent=?", (key,)
                        )
                        examined += 1
                # A fresh slice can resume a partial plan, unless even its next
                # single record cannot fit. In that case revisit next round.
                oversized = (
                    partial is not None
                    and budget.required_bytes is not None
                    and budget.required_bytes > budget_bytes
                )
                if not partial or oversized:
                    if len(page) < 2:
                        if not partial or cursor:
                            rounds += 1
                        cursor = ""
                    else:
                        cursor = key
                db.execute(
                    "INSERT OR REPLACE INTO retirement_pass VALUES(1,?,?,?,?)",
                    (cursor, rounds, waiting, now),
                )
            if partial:
                break
            if not cursor:
                stopped = "pass_complete"
                break
        else:
            if examined == limit:
                stopped = "limit"
        return dict(
            **_retirement_status(db),
            outcomes=budget.written,
            resumed_outcomes=budget.resumed,
            outcome_bytes=budget.written_bytes,
            required_bytes=budget.required_bytes,
            partial_intent=partial,
            examined=examined,
            stopped=stopped,
            busy=stopped == "busy",
            reconciled=False,
        )


def continuing_sweep(state: Path, args: argparse.Namespace, layout) -> dict:
    """Checkpoint after one page. Losing the cursor only repeats idempotent work."""
    with closing(_open_state(state)) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS sweep (id INTEGER PRIMARY KEY, cursor TEXT, started REAL, updated REAL, examined INTEGER, released INTEGER)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS blocked (family TEXT PRIMARY KEY, reason TEXT, since REAL)"
        )
        db.execute("CREATE INDEX IF NOT EXISTS oldest ON blocked(since)")
        row = db.execute(
            "SELECT cursor,started,updated,examined,released FROM sweep WHERE id=1"
        ).fetchone()
        cursor, started, updated, examined, released = row or (None, None, None, 0, 0)
        # A separate flag keeps checkpoints written by older tools readable.
        db.execute("CREATE TABLE IF NOT EXISTS sweep_busy (id INTEGER PRIMARY KEY)")
        busy = db.execute("SELECT 1 FROM sweep_busy WHERE id=1").fetchone() is not None
        page = None
        if not args.status:
            if cursor is None:
                started, examined, released = time(), 0, 0
            # Bound both sides of the merge. Many blocked roots may have
            # closed between passes, leaving no live root to stop this page.
            prior = [
                family
                for (family,) in db.execute(
                    "SELECT family FROM blocked WHERE family>? ORDER BY family LIMIT ?",
                    (cursor or "", args.limit + 1),
                )
            ]
            through = prior[args.limit - 1] if len(prior) > args.limit else None
            lifecycle = build_coding_plugin_lifecycle(layout)
            try:
                page = lifecycle.sweep_sessions(
                    after=cursor or "",
                    through=through,
                    limit=args.limit,
                    budget_ms=args.budget_ms,
                    budget_bytes=args.budget_bytes,
                )
            finally:
                lifecycle.release_owned_process_startup_lease()
            updated = time()
            examined += page.examined
            released += page.released
            with db:
                db.executemany(
                    "INSERT INTO blocked VALUES(?,?,?) ON CONFLICT(family) DO UPDATE SET reason=excluded.reason",
                    [(family, reason, updated) for family, reason in page.blocked],
                )
                # Only settle the range actually revisited. Rows behind the
                # cursor are retried on the next pass, including newly dead roots.
                busy = page.busy
                if busy:
                    db.execute("INSERT OR IGNORE INTO sweep_busy VALUES(1)")
                else:
                    db.execute("DELETE FROM sweep_busy WHERE id=1")
                high = page.next_cursor
                still = {family for family, _ in page.blocked}
                obsolete = [
                    (family,)
                    for family in prior
                    if (high is None or family <= high) and family not in still
                ]
                db.executemany("DELETE FROM blocked WHERE family=?", obsolete)
                cursor = page.next_cursor
                db.execute(
                    "INSERT OR REPLACE INTO sweep VALUES(1,?,?,?,?,?)",
                    (cursor, started, updated, examined, released),
                )
        reasons = (
            dict(db.execute("SELECT reason,count(*) FROM blocked GROUP BY reason"))
            if args.status
            else None
        )
        oldest = db.execute("SELECT min(since) FROM blocked").fetchone()[0]
        return dict(
            next=cursor,
            busy=busy,
            retirement_pass=_retirement_status(db, details=args.status),
            pass_started=started,
            updated=updated,
            examined=examined,
            released=released,
            blocked_by_reason=reasons,
            oldest_blocked_seconds=max(0, time() - oldest)
            if oldest is not None
            else None,
            blocked=page.blocked if page else (),
            payload_bytes=page.payload_bytes if page else 0,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--after", default="")
    parser.add_argument("--limit", type=int)
    parser.add_argument(
        "--max-outcomes",
        type=int,
        help="Maximum new outcome records per --reconcile-page (default 1024)",
    )
    parser.add_argument("--budget-ms", type=int, default=1000)
    parser.add_argument("--budget-bytes", type=int)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--archive",
        type=Path,
        help="Write a new verified audit ZIP outside the lifecycle roots",
    )
    mode.add_argument(
        "--prepare-admission",
        action="store_true",
        help="Prepare admission without importing owner history. Supply --budget-bytes to stop after one instance page.",
    )
    mode.add_argument(
        "--index-page",
        action="store_true",
        help="Import one bounded page of each legacy runtime journal",
    )
    mode.add_argument(
        "--index", action="store_true", help="Build or verify journal checkpoints"
    )
    mode.add_argument(
        "--rehearse-drain",
        action="store_true",
        help="Linux offline verification of CLI settings, Package files and journals with read leases and temporary Package and journal copies, no cutover",
    )
    mode.add_argument(
        "--verify-migration",
        action="store_true",
        help="Offline full replay and index comparison. Never switch authority.",
    )
    mode.add_argument(
        "--reconcile", action="store_true", help="Full offline recovery and retirement"
    )
    mode.add_argument(
        "--continue-sweep",
        action="store_true",
        help="Run one budgeted page and persist progress across invocations",
    )
    mode.add_argument(
        "--status",
        action="store_true",
        help="Report the last continuing sweep without opening a runtime",
    )
    mode.add_argument(
        "--retirements",
        action="store_true",
        help="List indexed retirement intents, including completed handoffs",
    )
    mode.add_argument(
        "--retirement-page",
        metavar="ID",
        help="Verify one bounded page of retired owner receipts without sealing a plan",
    )
    mode.add_argument(
        "--verify-retirements",
        action="store_true",
        help="Visit one page per indexed intent with a persistent round-robin cursor",
    )
    mode.add_argument(
        "--reconcile-page",
        action="store_true",
        help="Offline exact retirement. Time checked between intents and outcome batches. Byte cap covers new outcomes only.",
    )
    args = parser.parse_args()
    admission_budget = args.budget_bytes
    if args.budget_bytes is None:
        args.budget_bytes = 1_048_576
    if args.limit is None:
        args.limit = 1 if args.reconcile_page else 64
    if args.reconcile_page and args.after:
        parser.error("Offline retirement owns its cursor")
    if args.max_outcomes is not None and (
        not args.reconcile_page or args.max_outcomes <= 0
    ):
        parser.error("Use a positive --max-outcomes with --reconcile-page")
    if args.verify_retirements and args.after:
        parser.error("The proof sweep owns its cursor")
    if args.retirement_page is not None and (not args.retirement_page or args.after):
        parser.error(
            "Use a retirement ID without --after. Proof progress is automatic."
        )
    if args.retirements and (args.budget_ms != 1000 or args.budget_bytes != 1048576):
        parser.error("Use --limit and --after for retirement intents")
    if (args.continue_sweep or args.status) and args.after:
        parser.error("Continuing maintenance owns its cursor")
    if not 1 <= args.limit <= 1024 or min(args.budget_ms, args.budget_bytes) <= 0:
        parser.error("Expected limit 1..1024 and positive time and byte budgets")
    workspace = args.workspace.resolve(strict=True)
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    if not workspace.is_dir() or not layout.instance_runtime.is_file():
        parser.error(
            "Expected an existing managed workspace with a legacy instance journal"
        )
    if (args.index_page or args.prepare_admission) and (
        args.after or args.limit != 64 or args.budget_ms != 1000
    ):
        parser.error("Use --budget-bytes for a migration page")
    if (
        args.reconcile
        or args.index
        or args.status
        or args.archive
        or args.verify_migration
        or args.rehearse_drain
    ) and (
        args.after
        or args.limit != 64
        or args.budget_ms != 1000
        or args.budget_bytes != 1_048_576
    ):
        parser.error("Only the orphan sweep accepts paging options")
    lock = maintenance_lock_path(layout.instance_runtime)
    with journal_file_lock(lock, "exclusive", blocking=False):
        if coding_fenced_product_exists(layout):
            parser.error("Product fence present, legacy maintenance refused")
        if args.rehearse_drain:
            from _session_migration import rehearse_writer_drain

            try:
                result = rehearse_writer_drain(layout, workspace=workspace)
            except (OSError, RuntimeError, ValueError) as exc:
                parser.error(f"Writer drain rehearsal stopped: {exc}")
            print(json.dumps(result))
            return
        if args.continue_sweep or args.status:
            result = continuing_sweep(lock.with_suffix(".sqlite"), args, layout)
            if args.status:
                from _session_proof_sweep import proof_status

                result["retirement_proofs"] = proof_status(
                    lock.with_suffix(".proofs.sqlite")
                )
            print(json.dumps(result))
            return
        lifecycle = build_coding_plugin_lifecycle(layout)
        try:
            if args.reconcile_page:
                result = reconcile_page(
                    lifecycle,
                    lock.with_suffix(".sqlite"),
                    limit=args.limit,
                    budget_ms=args.budget_ms,
                    budget_bytes=args.budget_bytes,
                    max_outcomes=args.max_outcomes or 1024,
                )
                print(json.dumps(result))
                return
            if args.verify_retirements:
                from _session_proof_sweep import sweep_proofs

                print(
                    json.dumps(
                        sweep_proofs(
                            lifecycle,
                            lock.with_suffix(".proofs.sqlite"),
                            limit=args.limit,
                            budget_bytes=args.budget_bytes,
                            budget_ms=args.budget_ms,
                        )
                    )
                )
                return
            intents = PluginRetirementIntentLedger(layout.retirement_intents)
            if args.retirements:
                items = intents.intent_page(after=args.after, limit=args.limit)
                print(
                    json.dumps(
                        dict(
                            intents=[
                                dict(
                                    retirement_id=item.retirement_id,
                                    instance=item.instance_revision_ref.to_dict(),
                                )
                                for item in items
                            ],
                            next=items[-1].retirement_id
                            if len(items) == args.limit
                            else None,
                        )
                    )
                )
                return
            if args.retirement_page:
                intent = intents.indexed_intent(args.retirement_page, blocking=False)
                page = lifecycle.owner_evidence.stage_retirement_page(
                    intent.instance_revision_ref,
                    blocking=False,
                    limit=args.limit,
                    budget_bytes=args.budget_bytes,
                    budget_ms=args.budget_ms,
                )
                print(
                    json.dumps(
                        dict(
                            retirement_id=intent.retirement_id,
                            reconciled=False,
                            **asdict(page),
                        )
                    )
                )
                return
            if args.verify_migration:
                from _session_migration import verify_migration

                print(json.dumps(verify_migration(lifecycle)))
                return
            if args.archive:
                from _session_archive import export_archive

                print(json.dumps(export_archive(lifecycle, args.archive)))
                return
            if args.prepare_admission:
                from _session_migration import prepare_admission

                print(json.dumps(prepare_admission(lifecycle, admission_budget)))
                return
            if args.index_page:
                lifecycle.desired.session_selection(())
                instances, ir = lifecycle.instances.prepare_index_page(
                    budget_bytes=args.budget_bytes
                )
                owners, orr = lifecycle.owner_evidence.prepare_index_page(
                    budget_bytes=args.budget_bytes
                )
                print(
                    json.dumps(
                        dict(
                            complete=instances and owners,
                            instance_revision=ir,
                            owner_revision=orr,
                        )
                    )
                )
                return
            if args.index:
                lifecycle.desired.session_selection(())
                print(
                    json.dumps(
                        {
                            "instance_revision": lifecycle.instances.prepare_session_index(),
                            "owner_revision": lifecycle.owner_evidence.prepare_session_index(),
                            "intent_revision": intents.prepare_intent_index(),
                            "security_revision": lifecycle.security.prepare_acceptance_index(),
                        }
                    )
                )
                return
            if args.reconcile:
                lifecycle.complete_startup_recovery()
                print(json.dumps({"next": None, "reconciled": True}))
            else:
                sweep = lifecycle.sweep_sessions(
                    after=args.after,
                    limit=args.limit,
                    budget_ms=args.budget_ms,
                    budget_bytes=args.budget_bytes,
                )
                print(
                    json.dumps(
                        {
                            "next": sweep.next_cursor,
                            "busy": sweep.busy,
                            "reconciled": False,
                            "examined": sweep.examined,
                            "released": sweep.released,
                            "payload_bytes": sweep.payload_bytes,
                            "blocked": sweep.blocked,
                        }
                    )
                )
        finally:
            lifecycle.release_owned_process_startup_lease()


if __name__ == "__main__":
    try:
        main()
    except JournalLockUnavailable as error:
        raise SystemExit("Maintenance lock busy, retry this page") from error
    except JournalIndexRequired as error:
        raise SystemExit(str(error)) from error
