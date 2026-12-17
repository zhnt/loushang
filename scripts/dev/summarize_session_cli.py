"""Summarize paired JSONL from benchmark_session_cli.py without dropping outliers."""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path
from statistics import median


def percentile(values: list[float], fraction: float) -> float:
    return sorted(values)[math.ceil(len(values) * fraction) - 1]


def shutdown_metrics(row: dict) -> dict[str, float]:
    """Report overlapping intervals separately. Times are relative to submitting /exit."""
    data = row["shutdown"]
    events = data["events"]
    end = row["exit_ms"]

    def one(label):
        [stamp] = [t for name, t, _ in events if name == label]
        if not 0 <= stamp <= end:
            raise ValueError(f"Out-of-range shutdown event {label}")
        return stamp

    def spans(*methods):
        elapsed = 0.0
        for method in methods:
            starts = sorted(t for name, t, _ in events if name == method + ".begin")
            stops = sorted(t for name, t, _ in events if name == method + ".end")
            for start, stop in zip(starts, stops, strict=True):
                if not start <= stop <= end:
                    raise ValueError(f"Invalid shutdown interval {method}")
                elapsed += max(0, stop - max(0, start))
        return elapsed

    main = one("main_exit")
    if main > one("last_registered_cleanup_done"):
        raise ValueError("Interpreter cleanup preceded main return")
    return {
        "summary_ms": spans(
            "AgentTranscriptSessionCatalog.publish_owned_summary",
            "AgentTranscriptSessionCatalog.stage_local_summary",
        ),
        "lease_ms": spans("_PluginSessionLease.close"),
        "dispose_ms": spans(
            "AgentSession.dispose", "AgentSession._dispose_after_session_shutdown"
        ),
        "fsync_ms": spans("os.fsync"),
        "terminal_observed_ms": data["terminal_observed_ms"],
        "main_return_ms": main,
        "post_main_cpu_ms": data["post_main_cpu_ms"],
        "post_main_wall_ms": end - main,
        "exit_ms": end,
    }


def startup_metrics(rows: list[dict]) -> tuple[str, ...]:
    """Old measurements predate the complete phase timeline."""
    if any("early_echo_ms" in row for row in rows):
        raise ValueError("Early input diagnostics cannot be timed")
    extra = ("before_runtime_ms", "runtime_ms", "interface_ms")
    timed = ("opening_ms", "ready_ms", "echo_ms", "exit_ms")
    if not any(key in row for row in rows for key in extra):
        return timed
    for row in rows:
        if any(
            not isinstance(row.get(key), (int, float))
            or not math.isfinite(row[key])
            or row[key] <= 0
            for key in extra + timed
        ):
            raise ValueError("Missing or invalid startup timing")
        if row["echo_ms"] < row["ready_ms"] or not math.isclose(
            sum(row[key] for key in (*extra, "opening_ms")), row["ready_ms"]
        ):
            raise ValueError("Inconsistent startup timeline")
    if any("loading_ms" in row for row in rows):
        for row in rows:
            value = row.get("loading_ms")
            if not isinstance(value, (int, float)) or not 0 < value <= row["ready_ms"]:
                raise ValueError("Missing or late loading frame")
        return timed + extra + ("loading_ms",)
    return timed + extra


def summarize(
    path: Path,
    *,
    samples: int,
    history: int,
    active: int = 0,
    pending: int = 0,
    transcripts: int | None = None,
    exchanges: int = 0,
    index_ids: bool = False,
    trace_final: bool = False,
    persist: bool = False,
    compat_transcripts: bool = False,
    populate_index: bool = False,
    index_prefix: int | None = None,
    shutdown: bool = False,
    combined: bool = False,
    independent: bool = False,
    git_project: bool = False,
) -> dict:
    if independent and (not combined or not 1 <= active <= 1000):
        raise ValueError("Invalid independent holder count")
    if index_prefix is not None:
        if not persist or transcripts is None or not 0 <= index_prefix < transcripts:
            raise ValueError("Invalid Session index prefix")
        populate_index = True
    if index_ids and (not transcripts or transcripts <= 4096 or not trace_final):
        raise ValueError("Expected a traced large Session ID index")
    if exchanges < 0:
        raise ValueError("Invalid exchange count")
    if exchanges and (transcripts is None or transcripts < 1):
        raise ValueError("Expected a positive historical conversation count")
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    # The generator can report progress on stderr before the PTY samples.
    while rows and rows[0].get("stage") in {
        "fixture",
        "id-index",
        "generated",
        "instance",
        "owner",
        "instance-done",
        "owner-done",
        "indexed",
        "pending",
    }:
        rows.pop(0)
    pairs = samples + int(trace_final)
    if samples < 1 or len(rows) != pairs * 2:
        raise ValueError("Incomplete sample pairs")
    groups: dict[str, list[dict]] = {"small": [], "large": []}
    track_owners = combined or any(
        row.get("combined_owner_events") is not None for row in rows
    )
    for i in range(pairs):
        pair = rows[2 * i : 2 * i + 2]
        if {row["workspace"] for row in pair} != set(groups):
            raise ValueError(f"Invalid pair {i + 1}")
        for row in pair:
            name = row["workspace"]
            large = name == "large"
            if row.get("git_project", False) != git_project:
                raise ValueError("Unexpected Git project fixture")
            if ("shutdown" in row) != shutdown or (shutdown and trace_final):
                raise ValueError("Shutdown diagnostics cannot be timed")
            if row.get("chat_only", False):
                raise ValueError("Cannot compare chat-only and full tool sessions")
            if row.get("profiled", False):
                raise ValueError("Diagnostic profile samples cannot be timed")
            if row.get("compat_transcripts", False) != compat_transcripts:
                raise ValueError("Unexpected transcript adapter")
            if row.get("persisted", False) != persist:
                raise ValueError("Unexpected transcript publication mode")
            if row.get("seeded_exchanges", 0) != (
                transcripts * exchanges if large and exchanges and transcripts else 0
            ):
                raise ValueError("Unexpected historical conversation content")
            if row.get("initial_id_rows", 0) != (
                transcripts if large and index_ids else 0
            ):
                raise ValueError("Unexpected initial Session ID row count")
            if index_ids and i == samples:
                tools = row.get("traced_tools")
                if (
                    not isinstance(tools, list)
                    or not {"read", "write"}.issubset(tools)
                    or tools != pair[0].get("traced_tools")
                ):
                    raise ValueError("Missing or inconsistent active tools")
            expected_rows = row["additional_transcripts"] if populate_index else None
            if index_prefix is not None:
                expected_rows = index_prefix if large else 0
                if row.get("published_index_state") != ("stale" if large else "fresh"):
                    raise ValueError(
                        "Expected a verified summary after unindexed growth"
                    )
            if row.get("initial_index_rows") != expected_rows:
                raise ValueError("Unexpected initial Session index row count")
            if row["full_reads"] != ({} if i == samples else None):
                raise ValueError(
                    f"Unexpected instrumentation or global work in pair {i + 1}"
                )
            if row.get("independent", False) != (independent and large):
                raise ValueError("Unexpected active process fixture")
            if (row.get("active", 0), row.get("pending", 0)) != (
                (active, pending) if large else (0, 0)
            ):
                raise ValueError("Unexpected active holder or intent count")
            if transcripts is not None and row["additional_transcripts"] != (
                transcripts if large else 0
            ):
                raise ValueError("Unexpected transcript count")
            if track_owners and (
                "combined_owner_events" not in row
                or row["combined_owner_events"]
                != (3 * history + 2 * active if large else None)
                or row.get("owner_bytes_added") != 0
            ):
                raise ValueError("Unexpected ownership history or CLI owner writes")
            if row["instance_events"] != 5 + 2 * i + (
                2 * history + active if large else 0
            ):
                raise ValueError(
                    f"Unexpected instance journal size for {name} pair {i + 1}"
                )
            if i < samples:
                groups[name].append(row)
    if shutdown:
        diagnostics: dict[str, dict] = {}
        for name, group in groups.items():
            observations = [shutdown_metrics(row) for row in group]
            diagnostics[name] = {}
            for metric in observations[0]:
                values = [item[metric] for item in observations]
                diagnostics[name][metric] = {
                    "median": median(values),
                    "max": max(values),
                }
        return {"diagnostic_pairs": samples, "shutdown": diagnostics}
    results = paired_metrics(groups, startup_metrics(rows))
    summary = {"pairs": samples, "additional_cycles": history, "metrics": results}
    if index_ids:
        summary["initial_id_rows"] = transcripts
        summary["traced_tools"] = rows[-1]["traced_tools"]
    if exchanges:
        summary["turns_per_session"] = exchanges
    if independent:
        summary["independent_holders"] = active
    if track_owners:
        summary["large_owner_events"] = 3 * history + 2 * active
        summary["owner_bytes_written_during_samples"] = 0
    return summary


def compare_sources(
    path: Path,
    *,
    samples: int,
    history: int,
    baseline_local_owners: bool = False,
    git_project: bool = False,
) -> dict:
    """Require equal seeded cycles and distinguish each version's own writes."""
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    if samples < 1 or history < 0 or len(rows) != samples * 2:
        raise ValueError("Incomplete source comparison")
    groups: dict[str, list[dict]] = {"baseline": [], "candidate": []}
    sources: dict[str, str] = {}
    track_writes = "owner_bytes_added" in rows[0]
    if baseline_local_owners and not track_writes:
        raise ValueError("Missing local owner write measurements")
    for i in range(samples):
        pair = rows[2 * i : 2 * i + 2]
        if {row["workspace"] for row in pair} != set(groups):
            raise ValueError(f"Missing source in pair {i + 1}")
        for row in pair:
            name = row["workspace"]
            if row.get("git_project", False) != git_project:
                raise ValueError("Unexpected Git project fixture")
            if "shutdown" in row:
                raise ValueError("Shutdown diagnostics cannot be timed")
            if sources.setdefault(name, row["source"]) != row["source"]:
                raise ValueError("Source changed during measurement")
            if ("owner_bytes_added" in row) != track_writes:
                raise ValueError("Mixed ownership measurement formats")
            # Both versions open one initial Session and seed exactly the
            # same durable cycles. Only legacy Sessions append owner triplets.
            local = track_writes and (name == "candidate" or baseline_local_owners)
            expected_owners = 3 * history if local else 6 + 3 * (history + i)
            if (
                row["instance_events"] != 5 + 2 * (history + i)
                or row["owner_events"] != expected_owners
                or (
                    track_writes
                    and (
                        row["owner_bytes_added"] != 0
                        if local
                        else row["owner_bytes_added"] <= 0
                    )
                )
                or row["full_reads"] is not None
                or any(
                    row[key]
                    for key in (
                        "persisted",
                        "profiled",
                        "compat_transcripts",
                        "additional_transcripts",
                        "active",
                        "pending",
                    )
                )
            ):
                raise ValueError(f"Unexpected fixture or tracing in pair {i + 1}")
            groups[name].append(row)
    if len(set(sources.values())) != 2:
        raise ValueError("Comparison requires distinct sources")
    return {
        "pairs": samples,
        "additional_cycles_each": history,
        "sources": sources,
        "owner_events_at_end": {
            name: group[-1]["owner_events"] for name, group in groups.items()
        },
        "owner_bytes_written_during_samples": {
            name: sum(row["owner_bytes_added"] for row in group)
            for name, group in groups.items()
        }
        if track_writes
        else None,
        "metrics": paired_metrics(
            groups,
            startup_metrics(rows),
            names=("baseline", "candidate"),
        ),
    }


def paired_metrics(
    groups: dict,
    metrics: tuple[str, ...],
    *,
    names: tuple[str, str] = ("small", "large"),
) -> dict:
    samples = len(groups[names[0]])
    results = {}
    rng = random.Random(42)
    for metric in metrics:
        values = [[row[metric] for row in groups[name]] for name in names]
        small, large = values
        ratios = [100 * (b / a - 1) for a, b in zip(small, large, strict=True)]
        estimates = [median(rng.choices(ratios, k=samples)) for _ in range(2000)]
        results[metric] = {
            f"{names[0]}_p50": median(small),
            f"{names[1]}_p50": median(large),
            f"{names[0]}_p95": percentile(small, 0.95),
            f"{names[1]}_p95": percentile(large, 0.95),
            "median_paired_percent": median(ratios),
            "bootstrap_95_percent_interval": [
                percentile(estimates, 0.025),
                percentile(estimates, 0.975),
            ],
        }
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--independent", action="store_true")
    parser.add_argument("--combined", action="store_true")
    parser.add_argument("--git-project", action="store_true")
    parser.add_argument("--compare-sources", action="store_true")
    parser.add_argument(
        "--baseline-local-owners",
        action="store_true",
        help="Require both compared versions to keep builtin ownership process-local",
    )
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--history", type=int, default=75)
    parser.add_argument("--active", type=int, default=0)
    parser.add_argument("--pending", type=int, default=0)
    parser.add_argument("--transcripts", type=int)
    parser.add_argument("--exchanges", nargs="?", type=int, const=1, default=0)
    parser.add_argument("--index-ids", action="store_true")
    parser.add_argument("--trace-final", action="store_true")
    parser.add_argument("--compat-transcripts", action="store_true")
    parser.add_argument("--shutdown", action="store_true")
    parser.add_argument("--persist", action="store_true")
    parser.add_argument("--populate-index", action="store_true")
    parser.add_argument("--index-prefix", type=int)
    args = parser.parse_args()
    if args.baseline_local_owners and not args.compare_sources:
        parser.error("--baseline-local-owners requires --compare-sources")
    if args.compare_sources:
        if any(
            (
                args.independent,
                args.combined,
                args.active,
                args.pending,
                args.transcripts,
                args.exchanges,
                args.index_ids,
                args.trace_final,
                args.compat_transcripts,
                args.shutdown,
                args.persist,
                args.populate_index,
                args.index_prefix is not None,
            )
        ):
            parser.error("Use --compare-sources with plain CLI timing only")
        comparison = compare_sources(
            args.results,
            samples=args.samples,
            history=args.history,
            baseline_local_owners=args.baseline_local_owners,
            git_project=args.git_project,
        )
        print(json.dumps(comparison, indent=2))
        raise SystemExit
    print(
        json.dumps(
            summarize(
                args.results,
                samples=args.samples,
                history=args.history,
                independent=args.independent,
                combined=args.combined,
                git_project=args.git_project,
                active=args.active,
                pending=args.pending,
                transcripts=args.transcripts,
                exchanges=args.exchanges,
                index_ids=args.index_ids,
                trace_final=args.trace_final,
                shutdown=args.shutdown,
                persist=args.persist,
                compat_transcripts=args.compat_transcripts,
                populate_index=args.populate_index,
                index_prefix=args.index_prefix,
            ),
            indent=2,
        )
    )
