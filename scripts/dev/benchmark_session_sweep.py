"""Isolated proof scheduler stress. This does not authorize or test actual removal."""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path
from time import monotonic

from _session_pending import pending_fixture
from _session_proof_sweep import proof_status, sweep_proofs


def benchmark(root: Path, count: int, limit: int) -> None:
    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )
    from loushang.harness.runtime.registration import OwnerGenerationRetirementReceipt
    from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
        build_coding_plugin_lifecycle,
    )

    layout = pending_fixture(root, count)
    lifecycle = build_coding_plugin_lifecycle(layout)
    try:
        ledger = PluginRetirementIntentLedger(layout.retirement_intents)
        if ledger.prepare_intent_index() != count:
            raise RuntimeError("Unexpected task count")
        ordered = sorted(ledger.snapshot().intents, key=lambda item: item.retirement_id)
        owner = lifecycle.owner_evidence
        state = root / "proof-state.sqlite"

        # Seed exact owner records directly. There is no external resource
        # or instance to remove. The first intent deliberately stays live.
        def evidence(index):
            tag = f"proof-{index}"
            return dict(
                family_id=tag,
                instance_revision_ref=ordered[index].instance_revision_ref,
                receipts=(
                    OwnerGenerationRetirementReceipt(
                        owner_reference="commands.session",
                        owner_generation_reference=tag,
                        retirement_handle="handle-" + tag,
                        contribution_ids=("coding.standard",),
                    ),
                ),
            )

        for i in range(count):
            owner.prepare(**evidence(i), preparation_reference=f"prepared:{i}")
            if i:
                owner.retire(**evidence(i), outcome_reference=f"retired:{i}")

        def run_round(number):
            visited = processed = batches = 0
            start = monotonic()
            while True:
                result = sweep_proofs(
                    lifecycle, state, limit=limit, budget_ms=1000, budget_bytes=1048576
                )
                if not 0 < result["visits"] <= limit or result["processed"] > limit:
                    raise RuntimeError("Invalid page or no forward progress")
                visited += result["visits"]
                processed += result["processed"]
                batches += 1
                if result["completed_passes"] == number:
                    break
                if visited >= count:
                    raise RuntimeError("Cursor did not finish a round")
            status = proof_status(state)
            print(
                json.dumps(
                    dict(
                        phase=number,
                        elapsed=monotonic() - start,
                        visited=visited,
                        processed=processed,
                        batches=batches,
                        status=status,
                    )
                ),
                flush=True,
            )
            if visited != count or status["next"] is not None:
                raise RuntimeError("An intent was missed or repeated")
            return processed, status["observed_pending"]

        if run_round(1) != (count - 1, {"owner_pending": 1}):
            raise RuntimeError("Live generation starved unrelated targets")
        owner.retire(**evidence(0), outcome_reference="retired:0")
        if run_round(2) != (1, {}) or run_round(3) != (0, {}):
            raise RuntimeError("Unexpected retry or incomplete proof")
    finally:
        lifecycle.release_owned_process_startup_lease()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=int, default=100)
    parser.add_argument("--limit", type=int, default=64)
    args = parser.parse_args()
    if args.tasks < 1 or not 1 <= args.limit <= 1024:
        parser.error("Expected positive task count and a limit from 1 to 1024")
    with tempfile.TemporaryDirectory() as directory:
        os.environ["LOUSHANG_HOME"] = str(Path(directory) / "home")
        benchmark(Path(directory), args.tasks, args.limit)
