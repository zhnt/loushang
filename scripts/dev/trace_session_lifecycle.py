"""Trace real managed Session work separately from latency sampling.

Only instrument the requested cycles, excluding fixture setup and teardown.
Run with PYTHONPATH=src. Output is JSON Lines. Linux process I/O is optional.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import tempfile
from collections import Counter
from contextlib import ExitStack, contextmanager
from pathlib import Path
from time import perf_counter_ns
from unittest.mock import patch

import benchmark_session_lifecycle as benchmark


def process_io() -> Counter[str]:
    try:
        lines = Path("/proc/self/io").read_text().splitlines()
    except OSError:
        return Counter()
    return Counter({k: int(v) for k, v in (line.split(": ") for line in lines)})


@contextmanager
def instrument(metrics, *, locks_only=False):
    from loushang.harness.journal import jsonl
    from loushang.harness.journal._lookup import JournalIndex

    lock = jsonl.journal_file_lock
    connect = sqlite3.connect
    get = JournalIndex.get
    contains = JournalIndex.contains
    checkpoint = JournalIndex.checkpoint

    @contextmanager
    def timed_lock(path, mode, **kwargs):
        name = path.name
        started = perf_counter_ns()
        with lock(path, mode, **kwargs):
            entered = perf_counter_ns()
            metrics["locks"][name] += 1
            metrics["acquire_ns"][name] += entered - started
            try:
                yield
            finally:
                duration = perf_counter_ns() - entered
                metrics["hold_ns"][name] += duration
                longest = metrics["max_hold_ns"]
                longest[name] = max(longest[name], duration)

    def step():
        metrics["sqlite"]["vm_steps"] += 1
        return 0

    def traced_connect(*args, **kwargs):
        conn = connect(*args, **kwargs)
        conn.set_progress_handler(step, 1)
        metrics["sqlite"]["connections"] += 1
        return conn

    def traced_get(index, kind, key):
        rows = get(index, kind, key)
        metrics["lookups"][kind] += 1
        metrics["rows"][kind] += len(rows)
        metrics["returned_bytes"][kind] += sum(len(r.encode()) for r in rows)
        return rows

    def traced_contains(index, kind, key):
        metrics["existence_checks"][kind] += 1
        return contains(index, kind, key)

    def traced_checkpoint(index, *args, **kwargs):
        previous = index.source_size if index.current else None
        checkpoint(index, *args, **kwargs)
        if previous is not None:
            metrics["source_growth"][index.paths[0].name] += (
                index.source_size - previous
            )

    with ExitStack() as stack:
        for module_name, module in tuple(sys.modules.items()):
            if (
                module_name.startswith("loushang.")
                and vars(module).get("journal_file_lock") is lock
            ):
                stack.enter_context(
                    patch.object(module, "journal_file_lock", timed_lock)
                )
        if locks_only:
            yield
            return
        stack.enter_context(patch.object(sqlite3, "connect", traced_connect))
        stack.enter_context(patch.object(JournalIndex, "get", traced_get))
        stack.enter_context(patch.object(JournalIndex, "contains", traced_contains))
        stack.enter_context(patch.object(JournalIndex, "checkpoint", traced_checkpoint))
        yield


def trace_pair_member(name, lifecycle, acquire, identifier):
    """Measure real indexed work after uninstrumented paired timing."""
    from collections import defaultdict

    from loushang.harness.package_product import _legacy_runtime

    calls = {}
    metrics = defaultdict(Counter)
    with ExitStack() as stack:
        for owner, method in (
            (lifecycle.management, "_load_and_replay_unlocked"),
            (type(lifecycle._gc_reservations), "_replay_unlocked"),
            (lifecycle.instances, "_controls"),
            (lifecycle.instances, "_load_sources"),
            (lifecycle.instances, "_load_epoch_records_unlocked"),
            (lifecycle.instances, "_stage_page"),
            (lifecycle.instances, "snapshot"),
            (lifecycle.owner_evidence, "_load_unlocked"),
            (lifecycle.owner_evidence, "_stage_page"),
            (lifecycle.desired, "_load_and_replay_unlocked"),
            (lifecycle.retirement_sets, "_load_and_replay_unlocked"),
            (type(lifecycle), "_advance_retirements"),
            (type(lifecycle), "_recover_inactive_session_families"),
            (_legacy_runtime, "_startup_lease_is_inactive"),
        ):
            calls[
                owner.__name__ + "." + method
                if hasattr(owner, "__name__")
                else type(owner).__name__ + "." + method
            ] = stack.enter_context(
                patch.object(owner, method, side_effect=AssertionError(method))
            )
        with instrument(metrics):
            before = process_io()
            close = acquire(identifier)
            opened = dict(io=process_io() - before, **metrics)
            metrics.clear()
            before = process_io()
            close()
            closed = dict(io=process_io() - before, **metrics)
    print(
        json.dumps(
            dict(
                stage="trace",
                workspace=name,
                opened=opened,
                closed=closed,
                calls={k: v.call_count for k, v in calls.items()},
            )
        ),
        flush=True,
    )


def trace_switch(root, history, active):
    """Trace only the first acquire and release after a real change of selection."""
    from loushang.harness.plugin_management import (
        PluginDesiredStateMutationV1,
        PluginManagementCommandV1,
    )

    with benchmark.fixture(root, history + 1, active) as (lifecycle, acquire):
        key = lifecycle.installation_key("coding.base")
        initial = lifecycle.desired.session_selection((key,)).installation(key)
        previous = initial.selection.instance_revision_ref
        for action in ("disable", "enable"):
            identity = "trace-switch-" + action
            result = lifecycle.management.submit(
                PluginManagementCommandV1(
                    action=action,
                    mutation=PluginDesiredStateMutationV1(
                        operation_id=identity,
                        idempotency_key=identity,
                        expected_inventory_revision=lifecycle.desired.snapshot().inventory_revision,
                        installation_key=key,
                        desired_state="installed_disabled"
                        if action == "disable"
                        else "installed_enabled",
                        package_revision=None,
                        actor_id="fixture",
                        policy_revision="trace-v1",
                        approval_reference="fixture",
                    ),
                )
            )
            if result.result is None or result.result.disposition != "succeeded":
                raise RuntimeError("Invalid change of selection")
        trace_pair_member(f"switch-{active}", lifecycle, acquire, history + active + 1)
        # Full inspection is deliberately outside the measured interval.
        state = lifecycle.instances.snapshot()
        current = (
            lifecycle.desired.snapshot()
            .installation(key)
            .selection.instance_revision_ref
        )
        if (
            current == previous
            or state.instance(current).state != "ACTIVE"
            or state.instance(previous).state != "DRAINING"
            or state.instance(previous).open_lease_count != active + 1
        ):
            raise RuntimeError("Selection or predecessor holders changed unexpectedly")


def trace(root, history, active, samples, pending):
    from collections import defaultdict

    from _session_pending import pending_fixture

    layout = pending_fixture(root, pending)

    def trace_sample(acquire, i, counts):
        metrics = defaultdict(Counter)
        with instrument(metrics):
            before = process_io()
            close = acquire(i)
            opened = dict(phase="open", io=process_io() - before, **metrics)
            metrics.clear()
            before = process_io()
            close()
            closed = dict(phase="close", io=process_io() - before, **metrics)
        print(
            json.dumps(
                dict(
                    sample=i - history - active,
                    pending=pending,
                    history=i - active + 1,
                    active=active,
                    opened=opened,
                    closed=closed,
                    replays=dict(counts),
                )
            ),
            flush=True,
        )

    benchmark.measure(
        root,
        history,
        active,
        samples,
        installed=layout,
        offset=1,
        trace_sample=trace_sample,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--switch",
        action="store_true",
        help="One change of selection followed by the first new Session",
    )
    parser.add_argument("--history", type=int, default=0)
    parser.add_argument("--pending", type=int, default=0)
    parser.add_argument("--active", type=int, default=0)
    parser.add_argument("--samples", type=int)
    args = parser.parse_args()
    if args.switch and (args.pending or args.samples is not None):
        parser.error("--switch measures one change without synthetic pending tasks")
    if min(args.history, args.active, args.pending) < 0 or (
        args.samples is not None and args.samples < 1
    ):
        parser.error("Expected nonnegative counts and at least one sample")
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["LOUSHANG_HOME"] = str(Path(tmp) / "home")
        if args.switch:
            trace_switch(Path(tmp), args.history, args.active)
        else:
            trace(Path(tmp), args.history, args.active, args.samples or 3, args.pending)
