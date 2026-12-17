"""Cooperative, resumable owner proof scheduling for the explicit maintenance host."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from time import monotonic, sleep, time

from loushang.harness.journal import JournalLockUnavailable
from loushang.harness.plugin_management.retirement import PluginRetirementIntentLedger


class ProofPacer:
    """Limit contention on a busy journal without treating activity as a lease."""

    def __init__(self, path: Path, *, interval: float = 0.5):
        self.path = path
        self.interval = interval
        self.last = self._version()
        # A newly launched worker has no previous stat sample. Treat a
        # recent write as a hint to start with a small page, never as a
        # reason to skip the first page of a short invocation.
        self.recent_start = (
            self.last is not None and 0 <= time() - self.last[1] / 1e9 < interval
        )
        self.next_start = monotonic()
        self.delay_seconds = 0.0
        self.busy = False

    def _version(self):
        try:
            stat = self.path.stat()
        except FileNotFoundError:
            return None
        return stat.st_size, stat.st_mtime_ns

    def allow(self, deadline: float) -> bool:
        # Foreground transactions advance the source, proof pages only change
        # the derived index. Never wait with an owner or management lock held.
        current = self._version()
        now = monotonic()
        self.busy = (
            self.recent_start
            or current != self.last
            or (self.busy and now < self.next_start)
        )
        if self.busy and self.next_start > now:
            if self.next_start >= deadline:
                return False
            self.delay_seconds += self.next_start - now
            sleep(self.next_start - now)
            current = self._version()
            self.busy = current != self.last
        now = monotonic()
        if now >= deadline:
            return False
        self.recent_start = False
        self.next_start = now + self.interval
        self.last = current
        return True


def _open(state: Path):
    if state.is_symlink() or (state.exists() and state.stat().st_nlink != 1):
        raise PermissionError(state)
    db = sqlite3.connect(state, timeout=0)
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute(
        "CREATE TABLE IF NOT EXISTS proof_pass (id INTEGER PRIMARY KEY, cursor TEXT, "
        "round INTEGER, updated REAL)"
    )
    db.execute(
        "CREATE TABLE IF NOT EXISTS proof_wait (intent TEXT PRIMARY KEY, "
        "reason TEXT, since REAL, verified INTEGER, round INTEGER)"
    )
    db.execute("CREATE INDEX IF NOT EXISTS proof_age ON proof_wait(since)")
    return db


def proof_status(state: Path) -> dict:
    """Report observed work only. Unvisited handoffs are not known to be settled."""
    with closing(_open(state)) as db:
        row = db.execute(
            "SELECT cursor,round,updated FROM proof_pass WHERE id=1"
        ).fetchone()
        cursor, rounds, updated = row or (None, 0, None)
        oldest = db.execute("SELECT min(since) FROM proof_wait").fetchone()[0]
        return dict(
            next=cursor or None,
            completed_passes=rounds,
            updated=updated,
            observed_pending=dict(
                db.execute("SELECT reason,count(*) FROM proof_wait GROUP BY reason")
            ),
            oldest_pending_seconds=None if oldest is None else max(0, time() - oldest),
        )


def sweep_proofs(
    lifecycle,
    state: Path,
    *,
    limit: int,
    budget_bytes: int,
    budget_ms: int,
    pacer: ProofPacer | None = None,
) -> dict:
    """Visit at most one page per intent per round, including blocked intents.

    The CLI owns the workspace maintenance lease. This database is only a
    scheduling hint. The owner ledger independently validates every prefix.
    """
    if not 1 <= limit <= 1024 or min(budget_bytes, budget_ms) <= 0:
        raise ValueError("Invalid proof sweep budget")
    deadline = monotonic() + budget_ms / 1000
    intents = PluginRetirementIntentLedger(lifecycle.layout.retirement_intents)
    owner = lifecycle.owner_evidence
    pacer = pacer or ProofPacer(owner.path)
    previous_delay = pacer.delay_seconds
    runnable = False
    processed = visits = payload_bytes = 0
    stopped = "budget"
    with closing(_open(state)) as db:
        row = db.execute("SELECT cursor,round FROM proof_pass WHERE id=1").fetchone()
        cursor, rounds = row or ("", 0)
        while visits < limit and processed < limit and payload_bytes < budget_bytes:
            if not pacer.allow(deadline):
                break
            try:
                found = intents.intent_page(after=cursor, limit=2, blocking=False)
            except JournalLockUnavailable:
                stopped = "intent_busy"
                break
            if not found:
                cursor = ""
                rounds += 1
                with db:
                    db.execute(
                        "INSERT OR REPLACE INTO proof_pass VALUES(1,?,?,?)",
                        (cursor, rounds, time()),
                    )
                stopped = "pass_complete"
                break
            intent = found[0]
            remaining_ms = int((deadline - monotonic()) * 1000)
            if remaining_ms <= 0:
                break
            try:
                page = owner.stage_retirement_page(
                    intent.instance_revision_ref,
                    limit=min(8 if pacer.busy else 128, limit - processed),
                    budget_bytes=budget_bytes - payload_bytes,
                    budget_ms=min(25, remaining_ms),
                    blocking=False,
                )
            except JournalLockUnavailable:
                # Even a busy second lock leaves the prefix uncommitted.
                stopped = "owner_busy"
                break
            processed += page.processed
            visits += 1
            payload_bytes += page.payload_bytes
            cursor = intent.retirement_id
            updated = time()
            runnable |= not page.complete and not page.blocked_family
            with db:
                if page.complete:
                    db.execute("DELETE FROM proof_wait WHERE intent=?", (cursor,))
                else:
                    reason = "owner_pending" if page.blocked_family else "partial"
                    db.execute(
                        "INSERT INTO proof_wait VALUES(?,?,?,?,?) ON CONFLICT(intent) DO UPDATE SET "
                        "reason=excluded.reason, verified=excluded.verified, round=excluded.round",
                        (cursor, reason, updated, page.verified, rounds),
                    )
                if len(found) == 1:
                    cursor = ""
                    rounds += 1
                db.execute(
                    "INSERT OR REPLACE INTO proof_pass VALUES(1,?,?,?)",
                    (cursor, rounds, updated),
                )
            if not cursor:
                if not runnable:
                    stopped = "pass_complete"
                    break
                runnable = False
        return dict(
            next=cursor or None,
            completed_passes=rounds,
            processed=processed,
            visits=visits,
            payload_bytes=payload_bytes,
            stopped=stopped,
            delay_seconds=pacer.delay_seconds - previous_delay,
            reconciled=False,
        )
