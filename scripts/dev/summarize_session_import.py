"""Check and summarize paired import benchmarks and separate structural traces."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import median

from summarize_session_cli import paired_metrics


def work(rows, phase):
    phases = [row[phase] for row in rows]

    def distribution(values):
        return dict(min=min(values), median=median(values), max=max(values))

    metrics = {
        "sqlite_steps": [p["sqlite"]["vm_steps"] for p in phases],
        "sqlite_connections": [p["sqlite"]["connections"] for p in phases],
        "lookup_rows": [sum(p["rows"].values()) for p in phases],
        "journal_growth": [sum(p["source_growth"].values()) for p in phases],
        "lock_calls": [sum(p["locks"].values()) for p in phases],
        "lock_acquisition_ns": [sum(p["acquire_ns"].values()) for p in phases],
        # A Session owner lease intentionally spans both phases. Report it
        # separately from coordination locks that delay other Sessions.
        "longest_coordination_scope_ns": [
            max(
                ns
                for name, ns in p["max_hold_ns"].items()
                if not name.endswith(".lease")
            )
            for p in phases
        ],
    }
    for name in ("rchar", "wchar", "write_bytes"):
        if all(name in p["io"] for p in phases):
            metrics[name] = [p["io"][name] for p in phases]
    return {name: distribution(values) for name, values in metrics.items()}


def summarize(path: Path, trace_samples: int, *, owner_width: int = 0):
    with path.open() as stream:
        rows = [json.loads(line) for line in stream]
    if not rows or rows[-1].get("stage") != "complete":
        raise ValueError("Incomplete benchmark")
    end = rows[-1]
    samples = end["samples"]
    counts = [row for row in rows if "extra_receipts" in row]
    cycles = end["cycles"]
    if owner_width:
        if (
            not 1 <= owner_width <= 1024
            or cycles <= 0
            or end["active"]
            or end["pending"]
        ):
            raise ValueError("Invalid matched owner fixture")
        expected = [
            dict(
                workspace=name,
                completed=completed,
                receipts=1 + completed + extra * owner_width,
                extra_receipts=extra * owner_width,
                owner_events=3 * (1 + completed + extra),
                matched_cycles=cycles,
            )
            for completed in (0, 1 + samples + trace_samples)
            for name, extra in (("small", 0), ("large", cycles))
        ]
        if counts != expected:
            raise ValueError("Retired receipt counts or matched histories do not agree")
    elif counts:
        raise ValueError("Matched owner traces require --owner-width")
    timed = [row for row in rows if "pair" in row]
    if samples < 1 or len(timed) != 2 * samples:
        raise ValueError("Unexpected timing sample count")
    groups = {"small": [], "large": []}
    for i, row in enumerate(timed):
        name = row["workspace"]
        if name not in groups or row["pair"] != i // 2 or len(groups[name]) != i // 2:
            raise ValueError("Missing, duplicated or unordered pair member")
        groups[name].append(row)
    metrics = paired_metrics(groups, ("open_ms", "close_ms"))
    [reported] = [row for row in rows if "pairs" in row]
    if (
        reported["pairs"] != samples
        or reported["metrics"] != metrics
        or reported["active"] != end["active"]
        or reported["extra_cycles"] != (0 if owner_width else cycles)
        or reported["pending"] != end["pending"]
    ):
        raise ValueError("Sample summary does not match fixture or source samples")
    traced = [row for row in rows if row.get("stage") == "trace"]
    if trace_samples < 1 or len(traced) != 2 * trace_samples:
        raise ValueError("Unexpected trace sample count")
    if any(not row["calls"] or any(row["calls"].values()) for row in traced):
        raise ValueError("Empty trace or unexpected global work")
    summaries = {}
    for name in groups:
        side = [row for row in traced if row["workspace"] == name]
        if len(side) != trace_samples:
            raise ValueError("Unbalanced traces")
        summaries[name] = {phase: work(side, phase) for phase in ("opened", "closed")}
    if owner_width:
        reported.update(matched_cycles=cycles, extra_receipts=cycles * owner_width)
    return dict(**reported, trace_samples=trace_samples, work=summaries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--trace-samples", type=int, required=True)
    parser.add_argument("--owner-width", type=int, default=0)
    args = parser.parse_args()
    print(
        json.dumps(
            summarize(args.results, args.trace_samples, owner_width=args.owner_width),
            indent=2,
        )
    )
