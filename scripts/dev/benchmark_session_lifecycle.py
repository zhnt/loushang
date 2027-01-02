"""Offline managed Session lifecycle benchmark. Run with PYTHONPATH=src."""

from __future__ import annotations

import argparse
import json
import os
import random
import tempfile
from collections import Counter
from contextlib import ExitStack, contextmanager
from pathlib import Path
from time import perf_counter
from unittest.mock import patch


@contextmanager
def fixture(
    root: Path, history: int, active: int, *, installed=None, offset=0, startup_id=None
):
    from loushang.harness.package_product._coding_package_layout import (
        resolve_ephemeral_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt
    from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
        build_coding_plugin_lifecycle,
        package_revision_ref,
    )

    layout = installed or resolve_ephemeral_coding_plugin_lifecycle_state_layout(
        root / "state", cwd=root / "workspace"
    )
    lifecycle = build_coding_plugin_lifecycle(layout, startup_id=startup_id)
    key = lifecycle.installation_key("coding.base")
    if installed is None:
        lifecycle.bootstrap_first_party_default(
            key,
            package_revision_ref(
                plugin_id="coding.base",
                plugin_version="1.0.0",
                package_content_digest="a" * 64,
                dependency_lock_digest="b" * 64,
                package_source_identity="embedded:coding.base",
            ),
        )

    def acquire(i: int, *, instance_only=False):
        i += offset
        lease = lifecycle.acquire_session(
            key,
            session_id=f"session-{i}",
            lease_attempt_id=f"attempt-{i}",
            owner_contributions=(("commands.session", ("coding.standard",)),),
        )
        if instance_only:
            return lease.close
        receipts = (
            OwnerGenerationRetirementReceipt(
                owner_reference="commands.session",
                owner_generation_reference=f"generation:{i}",
                retirement_handle=f"retirement:{i}",
                contribution_ids=("coding.standard",),
            ),
        )
        lease.prepare_owner_generations(receipts)
        lease.publish_owner_generations(receipts)

        def close() -> None:
            lease.retire_owner_generations(receipts)
            lease.close()

        return close

    with ExitStack() as stack:
        stack.callback(lifecycle.release_owned_process_startup_lease)
        for i in range(history):
            acquire(i)()
        for i in range(history, history + active):
            stack.callback(acquire(i))
        yield lifecycle, acquire


def measure(
    root: Path,
    history: int,
    active: int,
    samples: int,
    *,
    installed=None,
    offset=0,
    trace_sample=None,
) -> None:
    with (
        fixture(root, history, active, installed=installed, offset=offset) as (
            lifecycle,
            acquire,
        ),
        ExitStack() as stack,
    ):
        counts: Counter[str] = Counter()

        def observe(obj, method):
            original = getattr(obj, method)

            def read(*args, **kwargs):
                result = original(*args, **kwargs)
                counts[method] += 1
                return result

            stack.enter_context(patch.object(obj, method, read))

        observe(lifecycle.management, "_load_and_replay_unlocked")
        observe(lifecycle._gc_reservations, "_replay_unlocked")
        observe(lifecycle.instances, "_load_sources")
        observe(lifecycle.instances, "_controls")
        observe(lifecycle.instances, "_load_epoch_records_unlocked")
        observe(lifecycle.instances, "_stage_page")
        observe(lifecycle.owner_evidence, "_stage_page")
        observe(lifecycle.owner_evidence, "_load_unlocked")
        observe(lifecycle.instances, "snapshot")
        observe(lifecycle.desired, "_load_and_replay_unlocked")
        observe(lifecycle.retirement_sets, "_load_and_replay_unlocked")
        for i in range(history + active, history + active + samples):
            counts.clear()
            if trace_sample is not None:
                trace_sample(acquire, i, counts)
                continue
            start = perf_counter()
            close = acquire(i)
            opened = perf_counter()
            close()
            end = perf_counter()
            print(
                json.dumps(
                    dict(
                        history=i - active + offset,
                        active=active,
                        open_ms=(opened - start) * 1000,
                        close_ms=(end - opened) * 1000,
                        reads=dict(counts),
                    )
                ),
                flush=True,
            )


def paired(
    root: Path,
    history: int,
    active: int,
    samples: int,
    *,
    installed=None,
    offset=0,
    pending=0,
    trace_samples=0,
    owner_width=0,
):
    """Compare two warm workspaces without monkeypatches or shared journals."""
    from summarize_session_cli import paired_metrics

    if not 0 <= active <= 1023 or samples <= 0 or history < 0:
        raise ValueError(
            "Expected 0..1023 holders, nonnegative history and positive samples"
        )
    groups: dict[str, list[dict]] = {"small": [], "large": []}
    rng = random.Random(42)
    with (
        fixture(root / "small", 1, 0) as small,
        fixture(
            root / "large", history, active, installed=installed, offset=offset
        ) as large,
    ):
        if small[0].instances.path == large[0].instances.path:
            raise ValueError("Workspaces must use separate ledgers")
        sides = {"small": small, "large": large}

        matched_cycles = offset - 1 if owner_width else 0
        for i in range(matched_cycles):
            small[1](i + 1, instance_only=True)()

        def validate_owners(completed):
            # Offline only. The index enforces unique receipt identities during
            # import. Check that all families reached their terminal state.
            for name, (lifecycle, _) in sides.items():
                extra = matched_cycles if name == "large" else 0
                expected = 1 + completed + extra * owner_width
                if lifecycle.instances.prepare_session_index() != 3 + 2 * (
                    matched_cycles + completed
                ):
                    raise ValueError(f"Unexpected instance history in {name}")
                with lifecycle.owner_evidence._proof_index() as index:
                    count = index.db.execute(
                        "SELECT count(*) FROM entries WHERE kind='receipt'"
                    ).fetchone()[0]
                    pending_owner = index.db.execute(
                        "SELECT 1 FROM entries WHERE kind='pending-owner' LIMIT 1"
                    ).fetchone()
                    if (
                        count != expected
                        or pending_owner
                        or index.revision != 3 * (1 + completed + extra)
                    ):
                        raise ValueError(f"Invalid retired owner fixture in {name}")
                    print(
                        json.dumps(
                            dict(
                                workspace=name,
                                completed=completed,
                                receipts=count,
                                extra_receipts=extra * owner_width,
                                owner_events=index.revision,
                                matched_cycles=matched_cycles,
                            )
                        ),
                        flush=True,
                    )

        if owner_width:
            validate_owners(0)

        def validate():
            for name, (lifecycle, _) in sides.items():
                expected = 0 if name == "small" else active
                if pending and len(lifecycle.management_retirement_intents()) != (
                    pending if name == "large" else 0
                ):
                    raise ValueError(f"Unexpected retirement intent count in {name}")
                page = lifecycle.instances.session_page(after="", limit=expected + 1)
                if len(page) != expected:
                    raise ValueError(f"Unexpected live usage count in {name}")
                key = lifecycle.installation_key("coding.base")
                selection = (
                    lifecycle.desired.session_selection((key,))
                    .installation(key)
                    .selection
                )
                if (
                    selection.desired_state != "installed_enabled"
                    or not lifecycle.instances.session_instance_active(
                        selection.instance_revision_ref
                    )
                ):
                    raise ValueError(f"Inactive fixture selection in {name}")

        # Both groups use the same length Session identifiers. Each side
        # completes another cycle after the last fixture mutation.
        first = 10**9 + history + active + offset
        for _, acquire in sides.values():
            acquire(first)()
        validate()
        for i in range(samples):
            order = list(sides)
            rng.shuffle(order)
            for name in order:
                acquire = sides[name][1]
                start = perf_counter()
                close = acquire(first + 1 + i)
                opened = perf_counter()
                close()
                end = perf_counter()
                row = dict(
                    pair=i,
                    workspace=name,
                    open_ms=(opened - start) * 1000,
                    close_ms=(end - opened) * 1000,
                )
                groups[name].append(row)
                print(json.dumps(row), flush=True)
        validate()
        print(
            json.dumps(
                dict(
                    pairs=samples,
                    pending=pending,
                    extra_cycles=history + offset - 1 - matched_cycles,
                    active=active,
                    metrics=paired_metrics(groups, ("open_ms", "close_ms")),
                )
            ),
            flush=True,
        )

        if trace_samples:
            from trace_session_lifecycle import trace_pair_member

            for i in range(trace_samples):
                for name, (lifecycle, acquire) in sides.items():
                    trace_pair_member(name, lifecycle, acquire, first + samples + i + 1)
            validate()
        if owner_width:
            validate_owners(1 + samples + trace_samples)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paired", action="store_true")
    parser.add_argument("--history", type=int, default=10)
    parser.add_argument("--active", type=int, default=0)
    parser.add_argument("--samples", type=int, default=3)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        os.environ["LOUSHANG_HOME"] = str(Path(directory) / "home")
        if args.paired:
            paired(Path(directory), args.history + 1, args.active, args.samples)
        else:
            measure(Path(directory), args.history, args.active, args.samples)
