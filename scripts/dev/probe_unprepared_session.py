"""Offline PTY checks of workspace admission, plugin changes and conversation recovery."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from contextlib import ExitStack, redirect_stdout
from pathlib import Path
from unittest.mock import patch


def capture_admission(screen):
    """Observe a disposable child, after publication and before local input."""
    from loushang.coding.session.agent_session import AgentSession
    from loushang.harness.journal._lookup import requires_prepared_journal
    from loushang.harness.plugin_management import instance_runtime

    guarded = 0
    open_index = instance_runtime.journal_index

    def observe_index(path, *args, **kwargs):
        nonlocal guarded
        if (
            kwargs.get("admission")
            and not kwargs.get("existing_only")
            and requires_prepared_journal(path)
        ):
            guarded += 1
        return open_index(path, *args, **kwargs)

    instance_runtime.journal_index = observe_index

    messages = []
    sessions = []
    status = screen.add_status
    init = AgentSession.__init__

    def observe_status(self, message):
        messages.append(message)
        return status(self, message)

    def observe_init(self, *args, **kwargs):
        init(self, *args, **kwargs)
        sessions.append(self)

    screen.add_status = observe_status
    AgentSession.__init__ = observe_init

    def report():
        session = sessions[-1]
        manager = session.session_manager
        Path("admission-observation").write_text(
            json.dumps(
                dict(
                    id=manager.get_header().conversation_id,
                    messages=messages,
                    guarded=guarded,
                    review=[
                        item.description
                        for item in (session._effective_skill_summaries() or ())
                        if item.name == "review" and item.enabled
                    ],
                    active=session.get_active_tool_names(),
                    tools=sorted(t.name for t in session.get_all_tools()),
                    restored=any(
                        getattr(item.payload, "content", None) == "offline fixture"
                        for item in manager.get_entries()
                    ),
                )
            )
        )

    return report


def check_product_launch(attempt, calls):
    """A new Product workspace never needs old Session history."""
    if any(
        name.startswith(("PluginInstanceRuntimeLedger.", "_OwnerGenerationEvidenceLedger."))
        or name.endswith("._recover_inactive_session_families")
        for name in calls
    ):
        raise RuntimeError(f"Unexpected legacy Session work: {calls}")
    if attempt and sys.platform == "linux" and any(
        calls.get(name)
        for name in (
            "PackageRetentionHandoffJournal._load_unlocked",
            "PackageLifecycleJournal._load_unlocked",
            "PluginManagementService._load_and_replay_unlocked",
            "PluginDesiredStateLedger._load_and_replay_unlocked",
            "PluginRetirementIntentLedger._load_and_replay_unlocked",
            "PluginRetirementSetLedger._load_and_replay_unlocked",
        )
    ):
        raise RuntimeError(f"Replayed completed Product journals: {calls}")
    if attempt and calls.get("PackageEpochRuntimeLeaseRegistry._load_unlocked"):
        raise RuntimeError(f"Replayed epoch lease history on reopen: {calls}")
    if attempt and calls.get("PluginManagementService._load_and_replay_unlocked", 0) > 1:
        raise RuntimeError(f"Repeated management recovery on reopen: {calls}")


def check_product_journal_reads(paths):
    if sys.platform != "linux":
        return
    for name in ("root-settlements.jsonl", "gc-bindings.jsonl", "committed-sets.jsonl"):
        if paths.get(f"jsonl.calls.{name}"):
            raise RuntimeError(f"Replayed Product journal on reopen: {name}")
    if not 1 <= paths.get("jsonl.calls.epoch.jsonl", 0) <= 2:
        raise RuntimeError("Expected bounded Product epoch verification")


def check_product_lease_access(paths):
    if sys.platform == "linux" and (
        paths.get("epoch.other_checks") != 0
        or paths.get("epoch.lease_checks") != 2
        or paths.get("epoch.current_rows") != 3
    ):
        raise RuntimeError("Expected only two current lease checks and one release")


def seed_product_gc(owner, count, *, prepared, project):
    """Simulate a previous writer with closed reservations and one unrelated hold."""
    from loushang.harness.plugin_management import package_gc_reservation as gc
    from loushang.harness.plugin_management.package_lifecycle import (
        PluginPackageGcCandidateV1,
    )
    from loushang.harness.plugin_management.records import PluginPackageRevisionRefV1

    path = owner.control_root / "product-state" / "gc-reservations.jsonl"
    package = PluginPackageRevisionRefV1(
        "offline.unrelated", "1.0.0", "a" * 64, "b" * 64, "embedded:offline.unrelated"
    )
    candidate = PluginPackageGcCandidateV1.create(
        package_revision=package,
        desired_inventory_revision=3,
        instance_runtime_revision=2,
        package_journal_revision=1,
        recovery_barrier_id="c" * 64,
    )
    owner.assert_current()
    with path.open("x") as stream:
        for i in range(count + 1):
            key = f"reserve-{i}"
            reservation = gc._reservation_id(candidate, key, key)
            event = gc.PluginPackageGcReservationEventV1(
                2 * i + 1, "reserved", reservation, candidate, key, key
            )
            print(json.dumps(event.to_dict()), file=stream)
            if i == count:
                break
            cancel = f"cancel-{i}"
            event = gc.PluginPackageGcReservationEventV1(
                2 * i + 2, "cancelled", reservation, None, cancel, cancel, "probe"
            )
            print(json.dumps(event.to_dict()), file=stream)
    owner.assert_current()
    info = path.parent.stat()
    gate = gc.PluginPackageGcReservationJournal(path, parent_identity=(info.st_dev, info.st_ino))

    if prepared == "operator":
        result = subprocess.run(
            [sys.executable, "-m", "loushang.coding.cli.package_gc", "--workspace", ".", "prepare"],
            cwd=project,
            env=dict(os.environ, LANG="C.UTF-8", PATH=os.defpath,
                     PYTHONPATH=str(Path(__file__).resolve().parents[2] / "src")),
            text=True, capture_output=True, timeout=180,
        )
        if result.returncode or json.loads(result.stdout).get("disposition") != "prepared":
            raise RuntimeError(f"Offline GC preparation failed: {result.stderr} {result.stdout}")
        owner.assert_current()
    elif prepared:
        gate.prepare_session_index()

    def cancel_last():
        owner.assert_current()
        gate.cancel(
            reservation, operation_id="cancel-last", idempotency_key="cancel-last",
            reason_code="probe",
        )
        owner.assert_current()

    return cancel_last


def seed_closed_product_leases(registry, count):
    """Write a legacy closed history without touching its derived lookup."""
    from loushang.harness.resources.packages.plugin_lifecycle.lease_registry import (
        PackageEpochRuntimeLeaseRecordV1,
        PackageEpochRuntimeLeaseV1,
    )

    with registry._coordination("exclusive"):
        fence = registry.fences.current(registry.store_id)
        records, active = registry._load_unlocked()
        if active or fence is None:
            raise RuntimeError("Expected an idle Product fixture")
        revision = len(records)
        with registry.path.open("a") as stream:
            for i in range(count):
                lease = PackageEpochRuntimeLeaseV1.create(
                    runtime_id=f"runtime:closed-{i}", runtime_epoch=fence.epoch,
                    store_root_identity=fence.fenced_root_identity,
                    registration_receipt_id=f"{i + 1:064x}",
                )
                for kind in ("registered", "released"):
                    revision += 1
                    event = PackageEpochRuntimeLeaseRecordV1(revision, registry.store_id, kind, lease)
                    print(json.dumps(event.to_dict()), file=stream)
        with registry._lookup(existing_only=True) as index:
            if index is not None and index.current:
                raise RuntimeError("Expected stale lease checkpoint before preparation")
    return revision


def hold_product_leases(stack, root, project, count, gc_history=0, prepared=False, closed=0, lose_index=False):
    """Keep a separate process's real POSIX registrations through CLI shutdown."""
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_package_epoch_layout,
        resolve_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.resources.packages.product_epoch_guard import (
        PackageProductPosixFencedRuntimeOwner,
    )

    home = root / "home"
    stack.enter_context(patch.dict(os.environ, {
        "HOME": str(home), "LOUSHANG_HOME": str(home / ".loushang"),
        "LOUSHANG_RUNTIME_DIR": str(root / "runtime"),
    }, clear=True))
    epoch = resolve_coding_package_epoch_layout(
        resolve_coding_plugin_lifecycle_state_layout(project)
    )
    owner = stack.enter_context(
        PackageProductPosixFencedRuntimeOwner.open(**epoch.fenced_runtime_open_kwargs())
    )
    revision = seed_closed_product_leases(owner.registry, closed) if closed else None
    cancel = seed_product_gc(owner, gc_history, prepared=prepared, project=project) if gc_history else None
    if closed:
        # Offline transaction recovery acquires and releases its own lease.
        with owner.registry._lookup(existing_only=True) as index:
            if index is None or not index.current or index.revision != revision + 2:
                raise RuntimeError(f"Expected lease revision {revision + 2}, got {index and (index.current, index.revision)}")
            if lose_index:
                index.seal.unlink()
        if lose_index:
            with owner.registry._lookup(existing_only=True) as check:
                if check is None or check.current:
                    raise RuntimeError("Expected an unsealed lease index before reopening")
    if not count:
        return cancel
    fence = owner.registry.fences.current(epoch.store_id)
    for n in range(count):
        stack.enter_context(owner.registry.register_session(
            runtime_id=f"runtime:observer-{n}",
            runtime_protocol_epoch=fence.minimum_runtime_protocol_epoch,
        ))
    if len(owner.registry.snapshot(store_id=epoch.store_id).active_leases) != count:
        raise RuntimeError("Expected all fixture leases to be live")
    return cancel


def exercise_fresh(root, project, *, product=False, holders=0, gc_history=0, prepared=False, closed=0, lose_index=False):
    """Check consecutive launches with a legacy marker or entirely empty state."""
    from benchmark_session_cli import run

    with ExitStack() as stack:
        cancel = None
        for attempt in range(4 if gc_history else 3):
            if attempt == 1 and (holders or gc_history):
                cancel = hold_product_leases(stack, root, project, holders, gc_history, prepared, closed, lose_index)
            if attempt == 3:
                assert cancel is not None
                cancel()
            observation = project / "admission-observation"
            observation.unlink(missing_ok=True)
            run(
                root,
                120,
                project,
                trace=True,
                admission_probe="observe",
                fresh_product=product,
            )
            observed = json.loads(observation.read_text())
            calls = json.loads((project / "lifecycle-counts").read_text())
            if not {"read", "write"}.issubset(observed["active"]) or observed["messages"]:
                raise RuntimeError(f"Expected tools on launch {attempt + 1}: {observed}")
            if product:
                check_product_launch(attempt, calls)
                paths = json.loads((project / "lifecycle-paths").read_text())
                if attempt:
                    check_product_lease_access(paths)
                    check_product_journal_reads(paths)
                if gc_history and attempt:
                    expected = 2 * gc_history + 1 if attempt == 1 and not prepared else 0
                    if paths.get("gc.reservation_records", 0) != expected:
                        raise RuntimeError("Unexpected GC history read volume")
                    if not expected and calls.get("PluginPackageGcReservationJournal._replay_unlocked"):
                        raise RuntimeError("Repeated GC reservation replay")
                print(
                    json.dumps(
                        dict(
                            launch=attempt + 1,
                            holders=holders if attempt else 0,
                            gc_history=gc_history if attempt else 0,
                            closed_leases=closed if attempt else 0,
                            gc_cancelled=attempt == 3,
                            gc_prepared=prepared,
                            active=observed["active"],
                            calls=calls,
                            paths=paths,
                        )
                    ),
                    flush=True,
                )
                continue
            if attempt and not observed["guarded"]:
                raise RuntimeError("Prepared Session bypassed locked checkpoint guard")
            if attempt and calls:
                raise RuntimeError(f"Unexpected replay after installation {calls}")
            print(
                json.dumps(
                    dict(
                        launch=attempt + 1,
                        active=sorted(observed["active"]),
                        guarded=observed["guarded"],
                    )
                )
            )


def exercise_product_pairs(root, project, holders, samples):
    """Interleave independent processes in two identically initialized Product stores."""
    import io
    import random
    from statistics import median

    from benchmark_session_cli import run
    from summarize_session_cli import percentile

    workspaces = {}
    timings = {0: [], holders: []}
    tools = None

    def launch(n, stage, pair=None):
        nonlocal tools
        home, cwd = workspaces[n]
        trace = stage != "measure"
        result = cwd / "admission-observation"
        result.unlink(missing_ok=True)
        with redirect_stdout(io.StringIO()) as output:
            run(home, 120, cwd, trace=trace, fresh_product=True,
                admission_probe="observe" if trace else "timing")
        metrics = json.loads(output.getvalue())
        observed = json.loads(result.read_text())
        current = sorted(observed["active"])
        if tools is None:
            tools = current
        if current != tools or not {"read", "write"}.issubset(current) or observed["messages"]:
            raise RuntimeError("Product fixture changed tool selection")
        row = dict(stage=stage, group=n, pair=pair, tools=current, **metrics)
        if trace:
            paths = json.loads((cwd / "lifecycle-paths").read_text())
            calls = json.loads((cwd / "lifecycle-counts").read_text())
            check_product_launch(stage != "init", calls)
            if stage != "init":
                check_product_lease_access(paths)
                check_product_journal_reads(paths)
            row.update(calls=calls, epoch={k:v for k,v in paths.items() if k.startswith("epoch.")})
        else:
            timings[n].append(metrics)
        print(json.dumps(row), flush=True)

    with ExitStack() as stack:
        for n, name in ((0, "control"), (holders, "subject")):
            workspace = project / name
            workspace.mkdir()
            workspaces[n] = root / name, workspace
            launch(n, "init")
        hold_product_leases(stack, *workspaces[holders], holders)
        for n in timings:
            launch(n, "before")
        rng = random.Random(71)
        for pair in range(samples):
            order = list(timings)
            rng.shuffle(order)
            for n in order:
                launch(n, "measure", pair)
        for n in timings:
            launch(n, "after")
    summary = {}
    for key in ("opening_ms", "ready_ms", "echo_ms", "exit_ms"):
        small, large = ([row[key] for row in rows] for rows in timings.values())
        summary[key] = dict(
            p50=[median(small), median(large)],
            p95=[percentile(small, .95), percentile(large, .95)],
            paired_percent=100 * (median(y / x for x, y in zip(small, large, strict=True)) - 1),
        )
    print(json.dumps(dict(samples=samples, holders=holders, summary=summary)), flush=True)


def exercise(root, project, history, missing, previously_enabled):
    from benchmark_session_cli import run
    from benchmark_session_import import benchmark

    from loushang.foundation.platform_paths import resolve_platform_paths
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )

    if previously_enabled:
        run(root, 90, project, persist=True, admission_probe="observe")
        new = json.loads((project / "admission-observation").read_text())
        if not {"read", "write"}.issubset(new["active"]):
            raise RuntimeError(f"Missing original tools {new}")
    else:
        run(root, 90, project, seed=0)
    home = root / "home" / ".loushang"
    env = dict(
        HOME=str(home.parent),
        LOUSHANG_HOME=str(home),
        LOUSHANG_RUNTIME_DIR=str(root / "runtime"),
        PATH=os.defpath,
        LANG="C.UTF-8",
        PYTHONPATH=str(Path(__file__).resolve().parents[2] / "src"),
    )
    layout = resolve_coding_plugin_lifecycle_state_layout(
        project, platform_paths=resolve_platform_paths(environ=env)
    )
    with patch.dict(os.environ, env, clear=True), redirect_stdout(sys.stderr):
        benchmark(root, history, 0, 0, seeded_layout=layout)
    admission = home / "state" / "session-admission-v1"
    if missing == "changed":
        layout.instance_runtime.touch()
    elif missing == "corrupt":
        from loushang.harness.journal._lookup import _file_identity, _index_location
        from loushang.harness.plugin_management.instance_runtime import (
            _INSTANCE_INDEX_SCHEMA,
        )

        with patch.dict(os.environ, env, clear=True):
            target, _ = _index_location(
                layout.instance_runtime, _INSTANCE_INDEX_SCHEMA, True, True
            )
            target.write_bytes(b"damaged checkpoint")
            target.with_suffix(".stamp").write_text(
                json.dumps(_file_identity(target.stat()))
            )
    elif missing == "all":
        for directory in (home / "cache", admission):
            directory.rename(directory.with_name("seed-" + directory.name))
    else:
        from loushang.harness.journal._lookup import _index_location
        from loushang.harness.session.plugin_lifecycle._admission import (
            admission_status,
        )

        with patch.dict(os.environ, env, clear=True):
            if not admission_status(layout)["complete"]:
                raise RuntimeError("Expected fully indexed fixture")
            path = {
                "management": layout.management_operations,
                "desired": layout.desired_state,
                "migration": layout.enablement_migration,
            }[missing]
            target, _ = _index_location(path, b"", True, True)
            target.with_suffix(".stamp").unlink()
            if admission_status(layout)["incomplete"] != [missing]:
                raise RuntimeError("Unexpected admission fixture")

    def projections():
        if not admission.exists():
            return None
        return {file.name: file.stat().st_ctime_ns for file in admission.iterdir()}

    def journals():
        return {
            file.name: (
                file.stat().st_ino,
                file.stat().st_ctime_ns,
                file.stat().st_size,
            )
            for file in layout.root.glob("*.jsonl")
        }

    def launch(action):
        observation = project / "admission-observation"
        observation.unlink(missing_ok=True)
        run(
            root,
            90,
            project,
            trace=True,
            persist=action == "new",
            admission_probe=action,
        )
        result = json.loads(observation.read_text())
        calls = json.loads((project / "lifecycle-counts").read_text())
        if action == "resume":
            calls.pop("AgentTranscriptFileLayout.scan_candidate_path_snapshot", None)
        if calls:
            raise RuntimeError(f"Unexpected lifecycle work {calls}")
        return result

    before = journals()
    prior = projections()
    if not previously_enabled:
        new = launch("new")
        if not before or before != journals() or prior != projections():
            raise RuntimeError("Unprepared launch changed lifecycle state")
        if (
            new["tools"]
            or new["active"]
            or not any(
                "--session-maintenance prepare" in message
                for message in new["messages"]
            )
        ):
            raise RuntimeError(f"Expected a visible chat-only session {new}")
    pending = launch("resume")
    if (
        pending["id"] != new["id"]
        or not pending["restored"]
        or pending["tools"]
        or pending["active"]
        or not any("--session-maintenance prepare" in m for m in pending["messages"])
        or not before
        or before != journals()
        or prior != projections()
    ):
        raise RuntimeError(f"Unexpected resume before preparation {pending}")
    report = json.loads(
        subprocess.check_output(
            [
                sys.executable,
                "-m",
                "loushang.coding.cli",
                "--session-maintenance",
                "prepare",
                "--workspace",
                str(project),
            ],
            env=env,
            text=True,
            timeout=1800,
        )
    )
    if not report["complete"] or report["instance_revision"] != 3 + history * 2:
        raise RuntimeError(f"Unexpected maintenance result {report}")
    restored = launch("resume")
    if (
        restored["id"] != new["id"]
        or not restored["restored"]
        or not restored["guarded"]
        or not {"read", "write"}.issubset(restored["active"])
        or any("--session-maintenance prepare" in m for m in restored["messages"])
    ):
        raise RuntimeError(f"Expected restored message and current tools {restored}")
    print(
        json.dumps(
            dict(
                missing=missing,
                history=history,
                new=new,
                pending=pending,
                maintenance=report,
                resume=restored,
            )
        )
    )


def exercise_selection(root, project, route):
    """Exercise real console management and --resume in separate offline processes."""
    from benchmark_session_cli import run

    env = dict(
        HOME=str(root / "home"),
        LOUSHANG_HOME=str(root / "home" / ".loushang"),
        LOUSHANG_RUNTIME_DIR=str(root / "runtime"),
        LANG="C.UTF-8",
        PYTHONPATH=str(Path(__file__).resolve().parents[2] / "src"),
        PATH=os.defpath,
    )

    def command(*args, module="loushang.coding.cli"):
        subprocess.run(
            [sys.executable, "-m", module, *args],
            cwd=project,
            env=env,
            check=True,
            stdout=sys.stderr,
            timeout=180,
        )

    def wheel(version):
        skill = root / "skills" / "review" / "SKILL.md"
        skill.parent.mkdir(exist_ok=True, parents=True)
        skill.write_text(
            f"---\nname: review\ndescription: review files v{version}\n---\n# Review v{version}\n"
        )
        command(
            "build-coding-skill",
            str(skill),
            "--plugin-id",
            "reviewpack",
            "--version",
            version,
            "--output-dir",
            str(root),
            module="loushang.plugin",
        )
        return str(root / f"reviewpack-{version}-py3-none-any.whl")

    def launch(stage, *, base=True, review=None):
        result = project / "admission-observation"
        result.unlink(missing_ok=True)
        resume = stage != "start"
        run(
            root,
            180,
            project,
            trace=True,
            persist=not resume,
            admission_probe="resume" if resume else "observe",
            fresh_product=route == "product",
        )
        observed = json.loads(result.read_text())
        calls = json.loads((project / "lifecycle-counts").read_text())
        epoch = {}
        if route == "product":
            paths = json.loads((project / "lifecycle-paths").read_text())
            epoch = {k: v for k, v in paths.items() if k.startswith("epoch.")}
            if resume:
                check_product_lease_access(epoch)
        print(
            json.dumps(dict(stage=stage, route=route, observed=observed, calls=calls, epoch=epoch)),
            flush=True,
        )
        if resume and (observed["id"] != conversation or not observed["restored"]):
            raise RuntimeError("Lost conversation during plugin management")
        if any("session-maintenance" in m for m in observed["messages"]):
            raise RuntimeError("Unexpectedly fell back to chat only")
        for tools in (observed["active"], observed["tools"]):
            expected = {"read", "write", "bash", "edit", "ls", "grep", "find"}
            if expected.intersection(tools) != (expected if base else set()):
                raise RuntimeError("Unexpected base tool selection")
        if observed["review"] != (
            [] if review is None else [f"review files v{review}"]
        ):
            raise RuntimeError("Old or missing skill after plugin management")
        return observed

    initial = launch("start")
    conversation = initial["id"]
    command("--disable-plugin", "coding.base")
    launch("disabled", base=False)
    command("--enable-plugin", "coding.base")
    enabled = launch("enabled")
    if set(enabled["active"]) != set(initial["active"]):
        raise RuntimeError("Re-enabling changed the active tool set")
    if route == "product":
        command("--install-package", wheel("1"), "--package-scope", "project")
        command("--enable-plugin", "reviewpack")
        launch("installed", review="1")
        command("--update-package", wheel("2"), "--package-scope", "project")
        launch("updated", review="2")
        command("--disable-plugin", "reviewpack")
        launch("skill-disabled")
        command("--uninstall-package", "reviewpack", "--package-scope", "project")
        launch("removed")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-parent", type=Path)
    parser.add_argument("--history", type=int, default=1200)
    parser.add_argument(
        "--fresh", action="store_true", help="Launch three times with a legacy storage marker"
    )
    parser.add_argument(
        "--missing",
        choices=("all", "management", "desired", "migration", "changed", "corrupt"),
        default="all",
    )
    parser.add_argument(
        "--previously-enabled",
        action="store_true",
        help="Restore a conversation originally opened with tools enabled",
    )
    parser.add_argument(
        "--fresh-product",
        action="store_true",
        help="Exercise the native fresh storage selection without legacy configuration",
    )
    parser.add_argument("--current-plugins", choices=("legacy", "product"))
    parser.add_argument("--product-holders", type=int, default=0)
    parser.add_argument("--product-pairs", type=int, default=0)
    parser.add_argument("--product-gc-history", type=int, default=0)
    parser.add_argument("--closed-product-leases", type=int, default=0)
    parser.add_argument("--lose-lease-index", action="store_true")
    preparation = parser.add_mutually_exclusive_group()
    preparation.add_argument("--prepare-product-gc-index", action="store_true")
    preparation.add_argument("--prepare-product-gc", action="store_true")
    args = parser.parse_args()
    if args.lose_lease_index and (not args.closed_product_leases or args.product_holders):
        parser.error("--lose-lease-index requires closed leases and no active holders")
    if args.closed_product_leases and (args.closed_product_leases < 0 or not args.prepare_product_gc):
        parser.error("Positive --closed-product-leases requires --prepare-product-gc")
    if (args.prepare_product_gc_index or args.prepare_product_gc) and not args.product_gc_history:
        parser.error("GC preparation requires --product-gc-history")
    if args.product_gc_history and (
        not args.fresh_product or args.product_pairs or args.product_gc_history < 0
        or sys.platform != "linux"
    ):
        parser.error("Positive --product-gc-history requires standalone --fresh-product on Linux")
    if args.product_pairs and (args.product_pairs < 0 or not args.product_holders):
        parser.error("Positive --product-pairs requires --product-holders")
    if args.product_holders and (
        not args.fresh_product or args.product_holders < 0 or sys.platform != "linux"
    ):
        parser.error("Positive --product-holders requires --fresh-product on Linux")
    if args.fresh_product:
        if args.current_plugins or args.fresh:
            parser.error("Choose one startup probe")
        args.fresh = True
    if args.current_plugins and (
        args.fresh or args.previously_enabled or args.missing != "all"
    ):
        parser.error("Plugin management uses its own workspace fixture")
    if args.fresh and args.previously_enabled:
        parser.error("Cannot resume during fresh launches")
    if args.fresh and args.missing != "all":
        parser.error("Cannot remove an index during a fresh launch sequence")
    if args.history < 1:
        parser.error("Expected positive --history")
    with (
        tempfile.TemporaryDirectory() as tmp,
        tempfile.TemporaryDirectory(dir=args.workspace_parent) as work,
    ):
        if args.current_plugins:
            exercise_selection(Path(tmp), Path(work), args.current_plugins)
        elif args.product_pairs:
            exercise_product_pairs(Path(tmp), Path(work), args.product_holders, args.product_pairs)
        elif args.fresh:
            exercise_fresh(
                Path(tmp), Path(work), product=args.fresh_product,
                holders=args.product_holders, gc_history=args.product_gc_history,
                closed=args.closed_product_leases, lose_index=args.lose_lease_index,
                prepared="operator" if args.prepare_product_gc else args.prepare_product_gc_index,
            )
        else:
            exercise(
                Path(tmp),
                Path(work),
                args.history,
                args.missing,
                args.previously_enabled,
            )
