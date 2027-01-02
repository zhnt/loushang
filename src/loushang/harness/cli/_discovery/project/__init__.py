"""Explicit terminal requests for a shared project declaration and release lock."""

from __future__ import annotations

import json
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from typing import Protocol

from loushang.harness.cli._discovery import team
from loushang.harness.cli._discovery.project import documents, sources
from loushang.harness.cli._discovery.project.planning import (
    Row,
    View,
    compare,
    verified,
)
from loushang.harness.cli._discovery.team import transport
from loushang.harness.cli._plugin_diagnostics import InspectWheel
from loushang.harness.host.types import HostActionResult
from loushang.harness.package_product import release_trust
from loushang.harness.package_product.release_trust.statement import (
    TrustError,
    hexadecimal,
)


class Product(Protocol):
    def read(
        self, keys: frozenset[str] | None, policy: release_trust.Policy, *, inspect: InspectWheel | None = None,
    ) -> View: ...

    def apply(
        self, target: documents.Target, action: str, path: Path | None, prior: View, check: Callable[[], None],
        started: Callable[[str], None],
    ) -> HostActionResult: ...


def _token(pair: documents.Pair, view: View, rows: tuple[Row, ...], choices: dict[str, sources.Input]) -> str:
    evidence = {
        "files": [sha256(body).hexdigest() for body in pair],
        "scope": view.identity, "revision": view.revision,
        "rows": [asdict(row) for row in rows], "history": sorted(view.signed), "retained": view.retained,
        "inputs": {key: (item.base, item.pin, item.proof) for key, item in choices.items()},
    }
    return sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()


def _submit(
    product: Product, rows: tuple[Row, ...], view: View, choices: dict[str, sources.Input],
    inspect: InspectWheel, guard: Callable[[], None], reader: release_trust.PolicyReader,
) -> HostActionResult:
    keys = frozenset(view.installed)
    todo = [(row.target, step) for row in rows for step in row.steps]
    done: list[str] = []
    issued: list[str] = []
    stage = "preflight"
    try:
        captured = {
            row.target.item.plugin_id: choices[row.target.item.plugin_id].capture(row.target, view, inspect, guard)
            for row in rows if row.pending
        }
        guard()
        policy = release_trust.observe(reader)
        for row in rows:
            if row.pending:
                choices[row.target.item.plugin_id].require(row.target, view, policy)
        for target, action in todo:
            key = target.item.plugin_id
            issued.clear()
            stage = f"{key} {action}"
            choice = choices[key] if action in ("install", "update") else None
            staging = team._stage(
                choice.base, target.filename, captured[key], guard, choice.proof, local=choice.endpoint is None,
            ) if choice else nullcontext()
            with staging as path:
                guard()
                policy = release_trust.observe(reader)
                if product.read(keys, policy) != view:
                    raise ValueError("Stale Product")
                if choice:
                    choice.require(target, view, policy)
                result = product.apply(target, action, path, view, guard, issued.append)
                if result.error_message or not result.status_message:
                    raise ValueError("Submission incomplete")
                guard()
                current = product.read(keys, release_trust.observe(reader))
                if not verified(view, current, target, action):
                    raise ValueError("Unconfirmed")
                view = current
                done.append(stage + " " + " ".join(issued))
                stage = "staging cleanup"
    except Exception as exc:
        reason = str(exc) if isinstance(exc, TrustError) else "check source, trust, current state and staging"
        hint = f"/plugins explain {issued[0]}" if issued else "/plugins list"
        remaining = ", ".join(f"{t.item.plugin_id} {a}" for t, a in todo[len(done):])
        return HostActionResult(error_message=(
            f"Stopped at {stage} · {reason}. Confirmed: {', '.join(done) or 'none'}.\n"
            f"Outstanding or uncertain: {remaining or 'none'}. Check {hint} and repair before /plugins project plan. "
            "Signed capture can prevent unsigned use even after failure."
        ))
    return HostActionResult(status_message="Confirmed changes\n" + "\n".join(done) + "\nRunning Sessions unchanged.")


def execute(
    args: list[str], workspace: Path, check: Callable[[], None], inspect: InspectWheel, bind: Callable[[Path], Product],
) -> HostActionResult:
    failure = "Use /plugins help."
    try:
        token = None
        match args:
            case ["export", ("local" | "remote") as source, name, *files]:
                failure = "Check explicit Wheels and restore any incomplete file pair. Export never overwrites."
                documents.export(workspace, source, name, files, inspect, check)
                return HostActionResult(status_message="Review .loushang/plugins.toml and .loushang/plugins.lock together.")
            case ["status"] | ["plan"]:
                pass
            case ["sync", raw]:
                token = hexadecimal(raw)
            case _:
                raise ValueError
        failure = "Invalid project. Restore .loushang/plugins.toml and plugins.lock together."
        pair = documents.read(workspace)
        if pair is None:
            return HostActionResult(status_message="No project plugin environment configured.")
        targets = documents.decode(pair)
        failure = "Check fenced POSIX workspace and /plugins status."
        product = bind(workspace)
        reader = release_trust.PolicyReader()
        policy = release_trust.observe(reader)
        view = product.read(frozenset(t.item.plugin_id for t in targets), policy)
        rows = tuple(compare(target, view) for target in targets)
        report = "\n".join(row.render() for row in rows)
        report += "\nProject claims and local selections only. Session use unverified."
        if args == ["status"]:
            return HostActionResult(status_message=report)
        if any(row.blocked for row in rows):
            return HostActionResult(error_message=report)
        failure = report + "\nMissing or changed input. Check named sources and exact release files."
        choices = sources.resolve(workspace, rows, view, policy, inspect, check, submitting=token is not None)
        expected = _token(pair, view, rows, choices)

        def guard() -> None:
            check()
            if documents.read(workspace) != pair:
                raise ValueError("Stale project")

        failure = "Stale choice. Repeat /plugins project plan."
        guard()
        if token is not None and token != expected:
            raise ValueError
        if not any(row.steps for row in rows):
            return HostActionResult(status_message=report + "\nNo changes.")
        if token is None:
            return HostActionResult(status_message=(
                report + "\nInstalls start disabled. Running Sessions unchanged. Verify the source before confirming. "
                "Repository freshness unknown. Signed capture can bar unsigned rollback even on failure. "
                "Each step commits separately.\n/plugins project sync " + expected
            ))
        return _submit(product, rows, view, choices, inspect, guard, reader)
    except TrustError as exc:
        failure = f"Release trust refused · {exc}"
    except (transport.Denied, transport.Unavailable):
        failure = "Repository unavailable. Check access or retry online."
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, RecursionError):
        pass
    return HostActionResult(error_message=failure)
