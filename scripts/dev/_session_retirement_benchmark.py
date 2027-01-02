"""Exercise bounded preflight while the foreground uses a different generation."""

import json
import os
import resource
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from statistics import median
from time import monotonic

from benchmark_session_lifecycle import fixture
from summarize_session_cli import percentile


def verify_retirement(
    root, layout, expected, samples, report, *, settle=False, page_size=0
):
    from loushang.harness.plugin_management import (
        PluginDesiredStateMutationV1,
        PluginManagementCommandV1,
    )

    with fixture(root, 0, 0, installed=layout, offset=10**9) as (lifecycle, acquire):
        key = lifecycle.installation_key("coding.base")
        old = (
            lifecycle.desired.snapshot()
            .installation(key)
            .selection.instance_revision_ref
        )
        for action in ("disable", "enable"):
            event = lifecycle.management.submit(
                PluginManagementCommandV1(
                    action=action,
                    mutation=PluginDesiredStateMutationV1(
                        operation_id=action,
                        idempotency_key=action,
                        expected_inventory_revision=lifecycle.desired.snapshot().inventory_revision,
                        installation_key=key,
                        desired_state="installed_enabled"
                        if action == "enable"
                        else "installed_disabled",
                        package_revision=None,
                        actor_id="benchmark",
                        policy_revision="v1",
                        approval_reference="fixture",
                    ),
                )
            )
            if event.result is None or event.result.disposition != "succeeded":
                raise RuntimeError("Plugin switch failed")
        acquire(0)()
        if lifecycle.instances.snapshot().instance(old).state != "DRAINING":
            raise RuntimeError("Expected previous revision to drain")

        def sample(index):
            started = monotonic()
            close = acquire(index)
            opened = monotonic()
            close()
            return (opened - started) * 1000, (monotonic() - opened) * 1000

        baseline = [sample(i + 1) for i in range(samples)]
        concurrent = []
        with subprocess.Popen(
            [sys.executable, __file__, str(root), str(expected)],
            text=True,
            stdout=subprocess.PIPE,
        ) as worker:
            if worker.stdout.readline().strip() != "ready":
                raise RuntimeError("Retirement worker did not start")
            for i in range(samples):
                if worker.poll() is not None:
                    break
                concurrent.append(sample(samples + i + 1))
            for line in worker.stdout:
                print(line.rstrip(), flush=True)
            if worker.wait():
                raise RuntimeError("Retirement worker failed")
        for phase, values in (("baseline", baseline), ("concurrent", concurrent)):
            if values:
                opened, closed = zip(*values)
                report(
                    phase,
                    count=len(values),
                    open_p95=percentile(opened, 0.95),
                    close_p95=percentile(closed, 0.95),
                    raw=values,
                )
        [intent] = lifecycle.management_retirement_intents()
        if (
            lifecycle.retirement_sets.snapshot()
            .retirement_set(intent.retirement_id)
            .plan
            is not None
        ):
            raise RuntimeError("Online proof sealed an offline plan")

        if settle and page_size:
            _settle_pages(lifecycle, root, intent, expected, page_size, sample, report)
        elif settle:
            _settle(lifecycle, intent, expected, report)


def _settle_pages(lifecycle, root, intent, expected, size, sample, report):
    from unittest.mock import patch

    from maintain_session_lifecycle import reconcile_page

    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )

    if (
        PluginRetirementIntentLedger(
            lifecycle.layout.retirement_intents
        ).prepare_intent_index()
        != 1
    ):
        raise RuntimeError("Expected a single indexed retirement")
    ledger = lifecycle.retirement_sets
    owners = lifecycle.owner_evidence
    total = 0
    pages = 0
    while total < expected:
        with (
            patch.object(
                ledger,
                "_load_and_replay_unlocked",
                wraps=ledger._load_and_replay_unlocked,
            ) as reads,
            patch.object(
                owners,
                "retired_families_for_instance",
                wraps=owners.retired_families_for_instance,
            ) as proofs,
        ):
            start = monotonic()
            page = reconcile_page(
                lifecycle,
                root / "maintenance.sqlite",
                limit=1,
                budget_ms=600000,
                budget_bytes=1 << 30,
                max_outcomes=size,
            )
            elapsed = monotonic() - start
        pages += 1
        if page["outcomes"] != min(size, expected - total):
            raise RuntimeError("Unexpected outcome page size")
        total += page["outcomes"]
        done = total == expected
        if page["stopped"] != ("pass_complete" if done else "outcomes"):
            raise RuntimeError("Unexpected retirement cursor")
        if (
            pages > 1
            and not done
            and (
                reads.call_count
                or proofs.call_count
                or page["resumed_outcomes"] != size
            )
        ):
            raise RuntimeError("Intermediate page rebuilt the exact plan")
        foreground = None if done else sample(10**7 + pages)
        report(
            "settlement_page",
            page=pages,
            duration_s=elapsed,
            ledger_reads=reads.call_count,
            owner_reads=proofs.call_count,
            foreground_ms=foreground,
            **page,
        )
    result = ledger.snapshot().retirement_set(intent.retirement_id)
    if (
        result.state != "succeeded"
        or len(result.latest_outcomes) != expected
        or lifecycle.instances.snapshot().instance(intent.instance_revision_ref).state
        != "RETIRED"
    ):
        raise RuntimeError("Incomplete paged settlement")


def _settle(lifecycle, intent, expected, report):
    from unittest.mock import patch

    from loushang.harness.session.plugin_lifecycle import _membership

    locks = []
    batches = []
    lock = _membership.journal_file_lock
    progress = lifecycle.management.retirement_progress
    ledger = lifecycle.retirement_sets

    @contextmanager
    def timed_lock(path, *args, **kwargs):
        with lock(path, *args, **kwargs):
            before = monotonic()
            yield
            if path == lifecycle.layout.coordination_lock:
                locks.append((monotonic() - before) * 1000)

    @contextmanager
    def timed_progress(**kwargs):
        before = monotonic()
        with progress(**kwargs):
            yield
        if kwargs.get("serialize"):
            batches.append((monotonic() - before) * 1000)
            with lock(lifecycle.layout.coordination_lock, "exclusive", blocking=False):
                pass

    start = monotonic()
    with (
        patch.object(_membership, "journal_file_lock", timed_lock),
        patch.object(lifecycle.management, "retirement_progress", timed_progress),
        patch.object(
            ledger, "_load_and_replay_unlocked", wraps=ledger._load_and_replay_unlocked
        ) as loads,
    ):
        if lifecycle.reconcile_retirement(intent):
            raise RuntimeError("Unexpected pending retirement")
    elapsed = monotonic() - start
    result = ledger.snapshot().retirement_set(intent.retirement_id)
    if (
        result.state != "succeeded"
        or len(result.latest_outcomes) != expected
        or lifecycle.instances.snapshot().instance(intent.instance_revision_ref).state
        != "RETIRED"
        or len(batches) != (expected + 127) // 128
        or len(locks) != 2
    ):
        raise RuntimeError("Incomplete retirement or unexpected lock scope")
    report(
        "settled",
        outcomes=expected,
        duration_s=elapsed,
        coordination_ms=locks,
        batch_count=len(batches),
        batch_max_ms=max(batches),
        batch_p95_ms=percentile(batches, 0.95),
        ledger_reads=loads.call_count,
        journal_bytes=ledger.path.stat().st_size,
    )


def verify_in_child(root, expected):
    from loushang.harness.package_product._coding_package_layout import (
        resolve_ephemeral_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
        build_coding_plugin_lifecycle,
    )

    layout = resolve_ephemeral_coding_plugin_lifecycle_state_layout(
        root / "state", cwd=root / "workspace"
    )
    priority = os.nice(12) if hasattr(os, "nice") else None
    start = monotonic()

    def report(stage, **values):
        print(
            json.dumps(
                dict(
                    stage=stage,
                    worker_s=monotonic() - start,
                    worker_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    priority=priority,
                    **values,
                )
            ),
            flush=True,
        )

    from _session_proof_sweep import ProofPacer, sweep_proofs

    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )

    previous = pages = total_bytes = 0
    durations = []
    worker = build_coding_plugin_lifecycle(layout)
    try:
        [intent] = worker.management_retirement_intents()
        old = intent.instance_revision_ref
        holds = []
        original = worker.owner_evidence._proof_index

        @contextmanager
        def observe(**kwargs):
            start = monotonic()
            try:
                with original(**kwargs) as index:
                    yield index
            finally:
                holds.append((monotonic() - start) * 1000)

        worker.owner_evidence._proof_index = observe
        intents = PluginRetirementIntentLedger(layout.retirement_intents)
        intents.prepare_intent_index()
        run_page = worker.owner_evidence.stage_retirement_page
        page = None

        def measured_page(*args, **kwargs):
            nonlocal page, previous, pages, total_bytes
            started = monotonic()
            page = run_page(*args, **kwargs)
            durations.append((monotonic() - started) * 1000)
            pages += 1
            if (
                page.blocked_family
                or not 0 < page.processed <= kwargs["limit"]
                or page.verified != previous + page.processed
            ):
                raise RuntimeError("Non-contiguous proof")
            previous = page.verified
            total_bytes += page.payload_bytes
            if pages % 500 == 0:
                report("proof-page", pages=pages, verified=previous)
            return page

        worker.owner_evidence.stage_retirement_page = measured_page
        pacer = ProofPacer(worker.owner_evidence.path)
        print("ready", flush=True)
        while page is None or not page.complete:
            sweep_proofs(
                worker,
                root / "proof-state.sqlite",
                limit=1024,
                budget_bytes=1024**2,
                budget_ms=1000,
                pacer=pacer,
            )
        worker.owner_evidence.stage_retirement_page = run_page
        if previous != expected:
            raise ValueError(f"Expected {expected} verified receipts, got {previous}")
        again = worker.owner_evidence.stage_retirement_page(old)
        if not again.complete or again.processed or again.digest != page.digest:
            raise ValueError("Completed proof was replayed or changed")
        report(
            "proof-done",
            verified=previous,
            delay_seconds=pacer.delay_seconds,
            digest=page.digest,
            pages=pages,
            total_bytes=total_bytes,
            page_p50=median(durations),
            page_p95=percentile(durations, 0.95),
            page_max=max(durations),
            lock_scope_max=max(holds),
            lock_scope_p95=percentile(holds, 0.95),
        )
    finally:
        worker.release_owned_process_startup_lease()


if __name__ == "__main__":
    verify_in_child(Path(sys.argv[1]), int(sys.argv[2]))
