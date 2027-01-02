"""Offline import benchmark for real legacy records in a private temporary workspace."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import shutil
import tempfile
from collections import Counter, defaultdict
from contextlib import nullcontext
from pathlib import Path
from time import monotonic, process_time
from typing import Literal
from unittest.mock import patch


def benchmark(
    root: Path,
    cycles: int,
    samples: int,
    active: int,
    *,
    paired_run: bool = False,
    catch_up: bool = False,
    pause_percent: int = 0,
    torn_tail: bool = False,
    continuous: bool = False,
    continuous_import: bool = False,
    pending: int = 0,
    trace_samples: int = 0,
    retirement_width: int = 0,
    owner_width: int = 0,
    settle: bool = False,
    settle_page_size: int = 0,
    foreground: bool = False,
    local: bool = False,
    trace_locks: bool = False,
    pair: int | None = None,
    measurements: list[dict] | None = None,
    seeded_layout=None,
) -> None:
    from benchmark_session_lifecycle import measure, paired

    from loushang.foundation.platform_paths import resolve_platform_paths
    from loushang.harness.package_product._coding_package_layout import (
        resolve_ephemeral_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.plugin_management.instance_records import (
        PluginInstanceLeaseFamilyV1,
        PluginInstanceRuntimeEventV1,
    )
    from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt
    from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
        build_coding_plugin_lifecycle,
    )
    from loushang.harness.session.plugin_lifecycle._coding_owner_generations import (
        CodingOwnerGenerationEvidenceEventV1,
    )
    from loushang.harness.session.plugin_lifecycle._membership import (
        encode_holder_reference,
    )

    if foreground and seeded_layout is not None:
        raise ValueError("Foreground measurement requires a private fixture")
    start = monotonic()

    def report(stage, **extra):
        print(
            json.dumps(
                dict(
                    stage=stage,
                    elapsed_s=monotonic() - start,
                    maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    **extra,
                )
            ),
            flush=True,
        )

    width = retirement_width or owner_width
    if cycles * (20000 + width * 2000) > shutil.disk_usage(root).free:
        raise OSError(
            "Choose a temporary directory with space for the journals and indexes"
        )
    if seeded_layout is None:
        measure(root, 1, 0, 0)
    elif not seeded_layout.instance_runtime.resolve().is_relative_to(
        (root / "home").resolve()
    ):
        raise ValueError(
            "Expected a seeded CLI workspace under the private benchmark home"
        )
    layout = seeded_layout or resolve_ephemeral_coding_plugin_lifecycle_state_layout(
        root / "state", cwd=root / "workspace"
    )
    lifecycle = build_coding_plugin_lifecycle(layout)
    try:
        # A CLI bootstrap registers process-local capabilities. The standalone
        # legacy fixture still explicitly persists one whole owner cycle.
        initial_owners = 0 if seeded_layout is not None else 3
        if seeded_layout is not None:
            revision = lifecycle.instances.prepare_session_index()
            if revision != 3 or layout.owner_generation_evidence.exists():
                raise ValueError(
                    f"Expected three initial instance events and no CLI owner journal, "
                    f"got {revision} and owner file={layout.owner_generation_evidence.exists()}"
                )
        key = lifecycle.installation_key("coding.base")
        desired = lifecycle.desired.snapshot()
        selection = desired.installation(key).selection
        ref = selection.instance_revision_ref
        if ref is None or selection.package_revision is None:
            raise ValueError("Expected an enabled instance and package")
        steps: tuple[Literal["prepared", "published", "retired"], ...] = (
            "prepared",
            "published",
            "retired",
        )
        policy = lifecycle._membership_policy
        # This generator is the sole writer to its disposable fixture. Emit
        # the original event types without paying one fsync per fixture row.
        from io import StringIO

        instance_tail, owner_tail = StringIO(), StringIO()
        with (
            layout.instance_runtime.open("a") as instances,
            layout.owner_generation_evidence.open("a") as owners,
        ):
            for n in range(cycles):
                tag = f"legacy-{n}"
                holder = encode_holder_reference(
                    tag,
                    tag,
                    (("commands.session", ("coding.standard",)),),
                    lifecycle.startup_id,
                    prefix=policy.holder_prefix,
                )
                family = PluginInstanceLeaseFamilyV1.create(
                    lease_kind="session_membership",
                    operation_id=tag,
                    idempotency_key=tag,
                    holder_reference=holder,
                    parent_family_id=None,
                    source_inventory_revision=desired.inventory_revision,
                    member_subjects=((key, ref, selection.package_revision),),
                )
                acquired = PluginInstanceRuntimeEventV1.family_acquired(
                    journal_revision=4 + 2 * n, family=family
                )
                released = PluginInstanceRuntimeEventV1.family_released(
                    journal_revision=5 + 2 * n, release=policy.family_release(family)
                )
                for event in (acquired, released):
                    (
                        instance_tail if catch_up and n == cycles - 1 else instances
                    ).write(json.dumps(event.to_dict(), separators=(",", ":")) + "\n")
                receipts = tuple(
                    OwnerGenerationRetirementReceipt(
                        owner_reference="commands.session",
                        owner_generation_reference=identity,
                        retirement_handle="handle-" + identity,
                        contribution_ids=("coding.standard",),
                    )
                    for identity in (
                        [tag] if not width else [f"{tag}-{i:04d}" for i in range(width)]
                    )
                )
                for step, kind in enumerate(steps):
                    record = CodingOwnerGenerationEvidenceEventV1.create(
                        journal_revision=initial_owners + 1 + 3 * n + step,
                        event_kind=kind,
                        family_id=family.family_id,
                        instance_revision_ref=ref,
                        receipts=receipts,
                        outcome_reference=f"{kind}-{tag}",
                    )
                    (owner_tail if catch_up and n == cycles - 1 else owners).write(
                        json.dumps(record.to_dict(), separators=(",", ":")) + "\n"
                    )
                if n % 10000 == 9999:
                    report("fixture", cycles=n + 1)
        report(
            "generated",
            source_bytes=layout.instance_runtime.stat().st_size
            + layout.owner_generation_evidence.stat().st_size,
        )
        if foreground:
            # Start without either checkpoint. Only invalidate disposable
            # fixture seals, leaving both authoritative journals untouched.
            with lifecycle.instances._session_index() as index:
                if index is None:
                    raise RuntimeError("Missing instance cache")
                index.seal.unlink(missing_ok=True)
            with lifecycle.owner_evidence._read_owner_index() as (_, index):
                if index is None:
                    raise RuntimeError("Missing owner cache")
                index.seal.unlink(missing_ok=True)
                owner_seal = index.seal
            owner_size = layout.owner_generation_evidence.stat().st_size
            owners = (("commands.session", ("coding.standard",)),)
            if trace_locks:
                from trace_session_lifecycle import instrument

            for n in range(samples):
                locks: defaultdict[str, Counter] = defaultdict(Counter)
                scope = (
                    instrument(locks, locks_only=True) if trace_locks else nullcontext()
                )
                started = monotonic()
                cpu = process_time()
                fresh = build_coding_plugin_lifecycle(layout)
                try:
                    assembled = monotonic()
                    with scope:
                        lease = fresh.acquire_session(
                            key,
                            session_id=f"foreground-{n}",
                            lease_attempt_id=f"foreground-attempt-{n}",
                            owner_contributions=() if local else owners,
                        )
                        if local:
                            lease._bind_local_registrations(owners)
                        opened = monotonic()
                        lease.close()
                    closed = monotonic()
                    cpu_s = process_time() - cpu
                    with fresh.instances._session_index() as index:
                        if (
                            index is None
                            or not index.current
                            or index.revision != (3 + 2 * (cycles + n + 1))
                        ):
                            raise RuntimeError("Unexpected instance revision")
                    if local:
                        if owner_seal.exists():
                            raise RuntimeError(
                                "Local release imported historical owners"
                            )
                    else:
                        with fresh.owner_evidence._read_owner_index() as (_, index):
                            if (
                                index is None
                                or not index.current
                                or index.revision != (initial_owners + 3 * cycles)
                            ):
                                raise RuntimeError("Unexpected owner revision")
                    if layout.owner_generation_evidence.stat().st_size != owner_size:
                        raise RuntimeError("Unexpected owner writes")
                    sample = dict(
                        pair=pair,
                        cold=n == 0,
                        local=local,
                        assembly_s=assembled - started,
                        acquire_s=opened - assembled,
                        close_s=closed - opened,
                        cpu_s=cpu_s,
                        total_s=closed - started,
                    )
                    if trace_locks:
                        report("foreground-locks", locks=locks, **sample)
                    else:
                        report("foreground", **sample)
                    if measurements is not None:
                        measurements.append(sample)
                finally:
                    fresh.release_owned_process_startup_lease()
            return
        imported = cycles - int(catch_up)
        staged_offsets = {}
        for name, ledger, expected in (
            ("instance", lifecycle.instances, 3 + 2 * imported),
            ("owner", lifecycle.owner_evidence, initial_owners + 3 * imported),
        ):
            if pause_percent:
                from loushang.harness.journal._lookup import journal_index

                # Close the importer between pages. The append below occurs
                # with no live database connection or in-memory cursor.
                target = ledger.path.stat().st_size * pause_percent // 100
                pages = 0
                while True:
                    done, revision = ledger.prepare_index_page(budget_bytes=262144)
                    pages += 1
                    if done:
                        raise ValueError("Increase --cycles or lower --pause-percent")
                    with (
                        lifecycle.instances._session_index()
                        if name == "instance"
                        else journal_index(ledger.path)
                    ) as index:
                        if index is None or index.current:
                            raise ValueError("Missing staged import")
                        if index.offset and index.offset >= target:
                            staged_offsets[name] = index.offset
                            report(
                                name + "-paused",
                                pages=pages,
                                revision=revision,
                                offset=index.offset,
                                source_bytes=ledger.path.stat().st_size,
                            )
                            break
                continue
            if continuous_import:
                timings: list[float] = []
                prepare = ledger._prepare_index_page

                def page_time(*args, prepare=prepare, timings=timings, **kwargs):
                    before = monotonic()
                    result = prepare(*args, **kwargs)
                    timings.append((monotonic() - before) * 1000)
                    return result

                before = monotonic()
                cpu = process_time()
                with patch.object(ledger, "_prepare_index_page", page_time):
                    revision = ledger.prepare_session_index()
                elapsed = monotonic() - before
                if revision != expected:
                    raise ValueError(
                        f"{name} revision mismatch {revision} != {expected}"
                    )
                timings.sort()
                report(
                    name + "-done",
                    revision=revision,
                    continuous_import=True,
                    pages=len(timings),
                    import_s=elapsed,
                    import_cpu_s=process_time() - cpu,
                    p95_page_ms=timings[(95 * len(timings) - 1) // 100],
                    max_page_ms=timings[-1],
                )
                continue
            pages = 0
            while True:
                done, revision = ledger.prepare_index_page(budget_bytes=1048576)
                pages += 1
                if pages % 50 == 0:
                    report(name, revision=revision, pages=pages)
                if done:
                    if revision != expected:
                        raise ValueError(
                            f"{name} revision mismatch {revision} != {expected}"
                        )
                    report(name + "-done", revision=revision, pages=pages)
                    break
        report(
            "staged" if pause_percent else "indexed",
            index_bytes=sum(
                f.stat().st_size
                for folder in (
                    resolve_platform_paths().cache,
                    resolve_platform_paths().state / "session-admission-v1",
                )
                for f in folder.rglob("*.sqlite")
            ),
        )
        if catch_up:
            from loushang.harness.journal import _lookup
            from loushang.harness.journal._lookup import JournalIndex

            page = JournalIndex.source_page
            hash_page = _lookup._hash_page
            for name, ledger, suffix, expected in (
                ("instance", lifecycle.instances, instance_tail, 3 + 2 * cycles),
                (
                    "owner",
                    lifecycle.owner_evidence,
                    owner_tail,
                    initial_owners + 3 * cycles,
                ),
            ):
                size = staged_offsets.get(name, ledger.path.stat().st_size)
                with ledger.path.open("a") as stream:
                    stream.write(suffix.getvalue())
                committed_size = ledger.path.stat().st_size
                if torn_tail:
                    with ledger.path.open("rb") as source:
                        expected_hash = hashlib.file_digest(source, "sha256").digest()
                    with ledger.path.open("ab") as tail:
                        tail.write(b'{"unfinished":')
                offsets: list[int] = []

                def observe(index, budget, offsets=offsets, **kwargs):
                    offsets.append(index.offset)
                    return page(index, budget, **kwargs)

                durations: list[float] = []
                hashes: list[float] = []
                commits = 0
                commit = JournalIndex._commit_and_seal
                run = ledger._prepare_index_page

                def hash_slice(*args, hashes=hashes):
                    before = monotonic()
                    result = hash_page(*args)
                    hashes.append((monotonic() - before) * 1000)
                    return result

                def count_commit(index, commit=commit):
                    nonlocal commits
                    commits += 1
                    return commit(index)

                def timed(*args, run=run, durations=durations, **kwargs):
                    before = monotonic()
                    result = run(*args, **kwargs)
                    durations.append((monotonic() - before) * 1000)
                    return result

                full_reader = (
                    "_load_unlocked"
                    if name == "owner"
                    else "_load_epoch_records_unlocked"
                )
                started = monotonic()
                with (
                    patch.object(
                        ledger,
                        full_reader,
                        side_effect=AssertionError(
                            "Unexpected complete journal replay during catch-up"
                        ),
                    ),
                    patch.object(_lookup, "_hash_page", hash_slice),
                    patch.object(JournalIndex, "source_page", observe),
                    patch.object(JournalIndex, "_commit_and_seal", count_commit),
                    patch.object(ledger, "_prepare_index_page", timed),
                ):
                    if continuous:
                        revision = ledger.prepare_session_index()
                    else:
                        while True:
                            done, revision = ledger.prepare_index_page()
                            if done:
                                break
                elapsed = monotonic() - started
                if torn_tail:
                    with ledger.path.open("rb") as source:
                        actual_hash = hashlib.file_digest(source, "sha256").digest()
                    if actual_hash != expected_hash:
                        raise ValueError(
                            f"Committed {name} bytes changed during repair"
                        )
                if (
                    revision != expected
                    or offsets[:1] != [size]
                    or (not pause_percent and len(offsets) != 1)
                    or any(a >= b for a, b in zip(offsets, offsets[1:]))
                ):
                    raise ValueError(f"Failed to resume {name} at {size}: {offsets}")
                report(
                    name + "-catch-up",
                    verified_bytes=size,
                    decoded_pages=len(offsets),
                    pages=len(durations),
                    continuous=continuous,
                    index_commits=commits,
                    hash_slices=len(hashes),
                    hash_ms=sum(hashes),
                    max_hash_ms=max(hashes),
                    max_page_ms=max(durations),
                    revision=revision,
                    suffix_bytes=ledger.path.stat().st_size - size,
                    recovery_s=elapsed,
                    repair_bytes=committed_size if torn_tail else 0,
                    torn_tail=torn_tail,
                )
    finally:
        lifecycle.release_owned_process_startup_lease()
    if retirement_width:
        from _session_retirement_benchmark import verify_retirement

        verify_retirement(
            root,
            layout,
            cycles * retirement_width + 1,
            samples,
            report,
            settle=settle,
            page_size=settle_page_size,
        )
        return
    if pending:
        from _session_pending import pending_fixture

        pending_fixture(root, pending, installed=layout)
        report("pending", count=pending)
    if seeded_layout is not None:
        return
    if paired_run:
        paired(
            root,
            0,
            active,
            samples,
            installed=layout,
            offset=cycles + 1,
            trace_samples=trace_samples,
            pending=pending,
            owner_width=owner_width,
        )
    else:
        measure(root, 0, active, samples, installed=layout, offset=cycles + 1)
    report("complete", cycles=cycles, active=active, samples=samples, pending=pending)


def compare_foreground(cycles: int, pairs: int, width: int) -> None:
    """One process, freshly generated private journals for every side of every pair."""
    import random

    from summarize_session_cli import paired_metrics

    rng = random.Random(42)
    groups: dict[str, list[dict]] = {"durable": [], "local": []}
    for pair in range(pairs):
        for name in rng.sample(list(groups), 2):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                with patch.dict(os.environ, LOUSHANG_HOME=str(root / "home")):
                    benchmark(
                        root,
                        cycles,
                        2,
                        0,
                        foreground=True,
                        local=name == "local",
                        pair=pair,
                        measurements=groups[name],
                        owner_width=width,
                    )
    for cold in (True, False):
        selected = {
            name: [row for row in rows if row["cold"] == cold]
            for name, rows in groups.items()
        }
        if any(
            [row["pair"] for row in rows] != list(range(pairs))
            for rows in selected.values()
        ):
            raise RuntimeError("Missing or reordered foreground pair")
        metrics = paired_metrics(
            selected,
            ("assembly_s", "acquire_s", "close_s", "cpu_s", "total_s"),
            names=("durable", "local"),
        )
        print(
            json.dumps(
                dict(stage="comparison", pairs=pairs, cold=cold, metrics=metrics)
            )
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paired", action="store_true")
    parser.add_argument(
        "--continuous-import",
        action="store_true",
        help="Measure each page of the initial --index import, including lock waits",
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Use the continuous --index importer for the catch-up phase",
    )
    parser.add_argument(
        "--catch-up",
        action="store_true",
        help="Append the final cycle after completing both imports",
    )
    parser.add_argument(
        "--owner-width",
        type=int,
        default=0,
        help="Retired receipts per cycle for paired or foreground measurement (1..1024)",
    )
    parser.add_argument(
        "--pause-percent",
        type=int,
        default=0,
        help="Pause paged initial imports at 1..99 percent before --catch-up",
    )
    parser.add_argument(
        "--retirement-width",
        type=int,
        default=0,
        help="Preflight retired generations with 1..1024 receipts each",
    )
    parser.add_argument(
        "--settle-page-size",
        type=int,
        default=0,
        help="Page offline outcomes with an intervening foreground Session",
    )
    parser.add_argument(
        "--settle",
        action="store_true",
        help="Measure one offline exact retirement after proof preflight",
    )
    parser.add_argument(
        "--torn-tail",
        action="store_true",
        help="Interrupt a legacy append and verify the exact repaired journal",
    )
    parser.add_argument("--cycles", type=int, default=2000)
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--active", type=int, default=0)
    parser.add_argument(
        "--pending",
        type=int,
        default=0,
        help="Add unrelated retirement intents after import",
    )
    parser.add_argument(
        "--trace-samples",
        type=int,
        default=0,
        help="Extra instrumented pairs after timing",
    )
    parser.add_argument(
        "--foreground",
        action="store_true",
        help="Time cold and warm lifecycle assembly, acquisition and close without pre-indexing",
    )
    parser.add_argument(
        "--local",
        action="store_true",
        help="Use the base compiler's process-local registration scope",
    )
    parser.add_argument(
        "--trace-locks",
        action="store_true",
        help="Trace lock scopes during foreground acquisition and release separately from timing",
    )
    args = parser.parse_args()
    if args.trace_locks and (not args.foreground or args.paired):
        parser.error("--trace-locks requires unpaired --foreground")
    if args.local and not args.foreground:
        parser.error("--local requires --foreground")
    if args.foreground and (
        args.samples < 2
        or args.active
        or (args.paired and args.local)
        or args.pending
        or args.trace_samples
        or args.catch_up
        or args.continuous_import
        or args.retirement_width
    ):
        parser.error(
            "--foreground requires >=2 samples, no extra work and at most one of --paired or --local"
        )
    if args.owner_width and (
        not (args.paired or args.foreground)
        or not 1 <= args.owner_width <= 1024
        or args.active
        or args.pending
        or args.cycles <= 0
    ):
        parser.error(
            "--owner-width requires --paired or --foreground, 1..1024 receipts, positive cycles and no active or pending work"
        )
    if (args.pending or args.trace_samples) and not args.paired:
        parser.error("--pending and --trace-samples require --paired")
    if (
        not 0 <= args.retirement_width <= 1024
        or args.retirement_width
        and (args.active or args.paired)
    ):
        parser.error(
            "Retirement mode requires 1..1024 receipts and no --active or --paired"
        )
    if args.settle_page_size < 0 or (args.settle_page_size and not args.settle):
        parser.error("Use a positive --settle-page-size with --settle")
    if args.settle and not args.retirement_width:
        parser.error("--settle requires --retirement-width")
    if args.pause_percent and (
        not 1 <= args.pause_percent <= 99 or not args.catch_up or args.continuous_import
    ):
        parser.error("--pause-percent needs 1..99, --catch-up and paged initial import")
    if args.torn_tail and not args.catch_up:
        parser.error("--torn-tail requires --catch-up")
    if args.continuous and not args.catch_up:
        parser.error("--continuous requires --catch-up")
    if args.catch_up and not args.cycles:
        parser.error("--catch-up requires a final cycle")
    if (
        min(args.cycles, args.samples, args.active, args.pending, args.trace_samples)
        < 0
    ):
        parser.error("Counts must be nonnegative")
    if args.foreground and args.paired:
        compare_foreground(args.cycles, args.samples, args.owner_width)
        raise SystemExit(0)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["LOUSHANG_HOME"] = str(Path(tmp) / "home")
        benchmark(
            Path(tmp),
            args.cycles,
            args.samples,
            args.active,
            foreground=args.foreground,
            local=args.local,
            trace_locks=args.trace_locks,
            paired_run=args.paired,
            catch_up=args.catch_up,
            pause_percent=args.pause_percent,
            torn_tail=args.torn_tail,
            continuous=args.continuous,
            continuous_import=args.continuous_import,
            pending=args.pending,
            trace_samples=args.trace_samples,
            retirement_width=args.retirement_width,
            owner_width=args.owner_width,
            settle=args.settle,
            settle_page_size=args.settle_page_size,
        )
