"""Local POSIX PTY benchmark. Only submits the local exit command into isolated workspaces."""

from __future__ import annotations

import argparse
import json
import os
import random
import select
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack, redirect_stdout
from pathlib import Path


def trace_lifecycle() -> None:
    import atexit
    from collections import Counter

    from loushang.foundation.observability import identity
    from loushang.harness.conversation.indexes.json_file import JsonConversationIndex
    from loushang.harness.package_product import _legacy_runtime
    from loushang.harness.plugin_management.enablement_migration import (
        PluginEnablementMigrationJournal,
    )
    from loushang.harness.plugin_management.execution import (
        capture as _enablement_capture,
    )
    from loushang.harness.plugin_management.instance_runtime import (
        PluginInstanceRuntimeLedger,
    )
    from loushang.harness.plugin_management.ledger import PluginDesiredStateLedger
    from loushang.harness.plugin_management.package_gc_reservation import (
        PluginPackageGcReservationJournal,
    )
    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentLedger,
    )
    from loushang.harness.plugin_management.retirement_sets import (
        PluginRetirementSetLedger,
    )
    from loushang.harness.plugin_management.security_acceptance import (
        PluginInstanceSecurityRetirementJournal,
    )
    from loushang.harness.plugin_management.service import PluginManagementService
    from loushang.harness.session.plugin_lifecycle._membership import (
        _PluginSessionLifecycle,
    )
    from loushang.harness.session.plugin_lifecycle._owner_evidence import (
        _OwnerGenerationEvidenceLedger,
    )
    from loushang.harness.transcript.jsonl_file import AgentTranscriptFileLayout
    from loushang.harness.transcript.session_catalog import (
        AgentTranscriptSessionCatalog,
    )

    calls: Counter[str] = Counter()
    paths: Counter[str] = Counter()
    collect_paths = os.environ.get("BENCH_PRODUCT_PATHS")
    manifest = Path("live-leases")
    if manifest.is_file():
        names = set(json.loads(manifest.read_text()))

        def observe_leases(event, args):
            if event not in ("open", "os.listdir", "os.scandir"):
                return
            target = args[0]
            if isinstance(target, int):
                if event == "open":
                    return
                try:
                    target = os.readlink(f"/proc/self/fd/{target}")
                except OSError:
                    return
            if isinstance(target, (str, bytes)):
                name = os.path.basename(os.fsdecode(target).rstrip("/"))
                if event == "open" and name in names:
                    calls["open.unrelated_lease"] += 1
                if event != "open" and (
                    name in {"process-startups", "session-owners"}
                    or name.startswith("pre-fence-registrations-")
                ):
                    calls["scan.lease_directory"] += 1

        sys.addaudithook(observe_leases)

    if Path("seed-header").is_file():
        sessions = json.loads(Path("seed-header").read_text())["root"]

        prefix_path = Path("seed-prefix")
        prefix = prefix_path.read_text() if prefix_path.exists() else None

        def observe_scan(event, args):
            if (
                event == "open"
                and prefix
                and isinstance(args[0], (str, bytes))
                and os.path.basename(os.fsdecode(args[0])).startswith(prefix)
            ):
                calls["open.seeded_transcript"] += 1
            if event not in ("os.scandir", "os.listdir"):
                return
            root = args[0]
            if type(root) is int and sys.platform == "linux":
                try:
                    root = os.readlink(f"/proc/self/fd/{root}")
                except OSError:
                    return
            if str(root) == sessions:
                calls[event + ".sessions"] += 1

        sys.addaudithook(observe_scan)

    local_leases: set[str] = set()

    def observe(owner, method):
        original = getattr(owner, method)

        def traced(*args, **kwargs):
            label = owner.__name__ + "." + method
            calls[label] += 1
            if collect_paths:
                frame = sys._getframe(1)
                callers = []
                while frame is not None and len(callers) < 10:
                    module = frame.f_globals.get("__name__", "")
                    if module.startswith("loushang."):
                        callers.append(
                            module.rsplit(".", 1)[-1] + "." + frame.f_code.co_name
                        )
                    frame = frame.f_back
                paths[" <- ".join([label, *callers])] += 1
            result = original(*args, **kwargs)
            if collect_paths and owner is PluginPackageGcReservationJournal:
                paths["gc.reservation_records"] += len(result[0])
            if collect_paths and owner is PackageRetentionHandoffJournal:
                paths["handoff.records"] += len(result[0])
            if collect_paths and owner is PackageLifecycleJournal:
                paths["lifecycle.records"] += len(result.records)
            if collect_paths and owner is PackageEpochRuntimeLeaseRegistry:
                if method == "_load_unlocked":
                    paths["epoch.records"] += len(result[0])
                elif method == "_current_unlocked":
                    paths["epoch.current_rows"] += len(result[1])
                elif method == "_require_live":
                    paths["epoch.lease_checks"] += len(args[1])
                    paths["epoch.other_checks"] += len(args[1].keys() - local_leases)
                elif method == "_append_unlocked":
                    event = args[1]
                    if event.kind == "registered":
                        local_leases.add(event.lease.lease_id)
                    else:
                        local_leases.discard(event.lease.lease_id)
            return result

        setattr(owner, method, traced)

    if collect_paths:
        from loushang.harness.journal import jsonl as journal_jsonl
        from loushang.harness.resources.packages.plugin_lifecycle.journal import (
            PackageLifecycleJournal,
        )
        from loushang.harness.resources.packages.plugin_lifecycle.lease_registry import (
            PackageEpochRuntimeLeaseRegistry,
        )
        from loushang.harness.resources.packages.plugin_lifecycle.retention_handoff import (
            PackageRetentionHandoffJournal,
        )

        decode = journal_jsonl._decode_jsonl

        def observe_decode(raw, *, target, **kwargs):
            result = decode(raw, target=target, **kwargs)
            name = Path(target).name
            frame = sys._getframe(1)
            callers = []
            while frame is not None and len(callers) < 6:
                callers.append(frame.f_code.co_name)
                frame = frame.f_back
            paths[f"jsonl.path.{name} <- " + " <- ".join(callers)] += 1
            paths[f"jsonl.calls.{name}"] += 1
            paths[f"jsonl.records.{name}"] += len(result.records)
            paths[f"jsonl.utf8_bytes.{name}"] += len(raw.encode("utf-8"))
            return result

        journal_jsonl._decode_jsonl = observe_decode
        observe(PackageRetentionHandoffJournal, "_load_unlocked")
        observe(PackageLifecycleJournal, "_load_unlocked")
        observe(PackageEpochRuntimeLeaseRegistry, "_load_unlocked")
        observe(PackageEpochRuntimeLeaseRegistry, "_current_unlocked")
        observe(PackageEpochRuntimeLeaseRegistry, "_require_live")
        observe(PackageEpochRuntimeLeaseRegistry, "_append_unlocked")
    observe(identity, "_git_worktree_dirty")
    observe(_enablement_capture, "decode_plugin_desired_state_snapshot")
    observe(_enablement_capture, "decode_plugin_enablement_migration_snapshots")
    observe(JsonConversationIndex, "_decode_state")
    observe(JsonConversationIndex, "_write_state")
    observe(AgentTranscriptFileLayout, "scan_candidate_path_snapshot")
    observe(AgentTranscriptSessionCatalog, "_validated_unique_authority_snapshot")
    observe(PluginManagementService, "_load_and_replay_unlocked")
    observe(PluginEnablementMigrationJournal, "_load_unlocked")
    observe(PluginInstanceSecurityRetirementJournal, "_load_unlocked")
    observe(PluginPackageGcReservationJournal, "_replay_unlocked")
    observe(PluginInstanceRuntimeLedger, "_load_sources")
    observe(PluginInstanceRuntimeLedger, "_controls")
    observe(PluginInstanceRuntimeLedger, "_load_epoch_records_unlocked")
    observe(PluginInstanceRuntimeLedger, "prepare_session_index")
    observe(PluginInstanceRuntimeLedger, "_stage_page")
    observe(PluginInstanceRuntimeLedger, "snapshot")
    observe(PluginInstanceRuntimeLedger, "session_page")
    observe(PluginRetirementIntentLedger, "_load_and_replay_unlocked")
    observe(_OwnerGenerationEvidenceLedger, "_stage_page")
    observe(_OwnerGenerationEvidenceLedger, "_load_unlocked")
    observe(PluginDesiredStateLedger, "_load_and_replay_unlocked")
    observe(PluginRetirementSetLedger, "_load_and_replay_unlocked")
    observe(_PluginSessionLifecycle, "_recover_inactive_session_families")
    observe(_PluginSessionLifecycle, "_advance_retirements")
    observe(_legacy_runtime, "_startup_lease_is_inactive")

    def finish_trace():
        for module in ("_coding_posix_private_sdk", "_coding_windows_private_sdk"):
            if f"loushang.harness.package_product.{module}" in sys.modules:
                calls[f"import.{module}"] += 1
        Path("lifecycle-counts").write_text(json.dumps(calls))
        if collect_paths:
            Path("lifecycle-paths").write_text(json.dumps(paths))

    atexit.register(finish_trace)


def startup_profiler(destination: Path, *, whole: bool):
    """Profile this startup thread and its executor jobs separately, outside timings."""
    import cProfile
    import itertools
    from concurrent.futures import ThreadPoolExecutor

    owner = cProfile.Profile()
    submit = ThreadPoolExecutor.submit
    counter = itertools.count()

    def profiled_submit(executor, fn, /, *args, **kwargs):
        def job():
            profile = cProfile.Profile()
            try:
                return profile.runcall(fn, *args, **kwargs)
            finally:
                profile.dump_stats(str(destination / f"worker-{next(counter)}.prof"))

        return submit(executor, job)

    def on_phase(value):
        if value == ("start" if whole else "opening session"):
            ThreadPoolExecutor.submit = profiled_submit
            owner.enable()
        elif value == ("ready" if whole else "opening interface"):
            owner.disable()
            ThreadPoolExecutor.submit = submit
            owner.dump_stats(str(destination / "startup.prof"))

    return on_phase


def observe_shutdown(startup_type, startup_event):
    """Watch calls after startup, including work on executor threads."""
    import inspect
    from functools import wraps

    from loushang.coding.session.agent_session import AgentSession
    from loushang.harness.session.plugin_lifecycle._session_lease import (
        _PluginSessionLease,
    )
    from loushang.harness.transcript.session_catalog import (
        AgentTranscriptSessionCatalog,
    )

    event = startup_event

    def watch(owner, name):
        original = getattr(owner, name)
        label = owner.__name__ + "." + name

        @wraps(original)
        async def waiting(*args, **kwargs):
            event(label + ".begin")
            try:
                return await original(*args, **kwargs)
            finally:
                event(label + ".end")

        @wraps(original)
        def direct(*args, **kwargs):
            event(label + ".begin")
            try:
                return original(*args, **kwargs)
            finally:
                event(label + ".end")

        setattr(
            owner, name, waiting if inspect.iscoroutinefunction(original) else direct
        )

    for owner, methods in (
        (startup_type, ("begin_cleanup",)),
        (AgentSession, ("dispose", "_dispose_after_session_shutdown")),
        (
            AgentTranscriptSessionCatalog,
            ("publish_owned_summary", "stage_local_summary"),
        ),
        (_PluginSessionLease, ("close",)),
        (os, ("fsync",)),
    ):
        for name in methods:
            watch(owner, name)
    event("observing")
    return event


def shutdown_recorder():
    # Keep the descriptor open until process death, including collections after
    # Python has started clearing module dictionaries.
    import atexit
    import gc

    fd = os.open("shutdown.jsonl", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    wall, cpu, write = time.monotonic, time.process_time, os.write

    def event(label):
        write(fd, f"{label} {wall()} {cpu()}\n".encode())

    def collection(phase, info):
        if info["generation"] == 2:
            event("gc." + phase)

    atexit.register(event, "last_registered_cleanup_done")
    gc.callbacks.append(collection)
    return event


def child() -> None:
    destination = os.environ.get("BENCH_OPENING_PROFILE")
    profile = None
    if destination:
        profile = startup_profiler(
            Path(destination), whole=bool(os.environ.get("BENCH_WHOLE_STARTUP"))
        )
        profile("start")
    recorder = shutdown_recorder() if os.environ.get("BENCH_SHUTDOWN") else None
    from loushang.coding.cli.__main__ import main
    from loushang.harnesstui.conversation.screen_app import ScreenConversationApp
    from loushang.harnesstui.conversation.startup_host import (
        ScreenConversationStartup,
        _StartupPhase,
    )

    if os.environ.get("BENCH_COMPARE"):
        expected = Path(os.environ["PYTHONPATH"]).resolve()
        for name in ("loushang.coding.cli.__main__", "loushang.harness"):
            source = sys.modules[name].__file__
            if source is None or not Path(source).resolve().is_relative_to(expected):
                raise RuntimeError(f"Unexpected source for {name}")

    compatibility = os.environ.get("BENCH_COMPAT_TRANSCRIPTS")
    if compatibility:
        from dataclasses import replace

        from loushang.coding.composition import bootstrap

        binding = replace(
            bootstrap._RUNTIME_STARTUP, use_owned_transcripts=lambda: False
        )
        bootstrap._create_agent_session_runtime = binding.build

    def install_probe(owner: type, method: str, probe):
        # The child exits after this one CLI invocation.
        setattr(owner, method, probe)

    persist = os.environ.get("BENCH_PERSIST")
    manager = None
    if os.environ.get("BENCH_SEED") or persist:
        from loushang.coding.session.manager import SessionManager
        from loushang.harness.conversation import ConversationJsonlHeaderCodec

        init = SessionManager.__init__

        def remember(self, *args, **kwargs):
            nonlocal manager
            init(self, *args, **kwargs)
            if compatibility and self._lifecycle_session.transcript_file_io is not None:
                raise RuntimeError("Expected the compatibility transcript adapter")
            if persist:
                manager = self
                return
            Path("seed-header").write_text(
                json.dumps(
                    {
                        "root": str(self.get_session_dir()),
                        "record": ConversationJsonlHeaderCodec().encode_header(
                            self.get_header()
                        ),
                    }
                )
            )

        install_probe(SessionManager, "__init__", remember)
    if os.environ.get("BENCH_TRACE"):
        trace_lifecycle()
    admission_probe = os.environ.get("BENCH_ADMISSION")
    if admission_probe:
        from probe_unprepared_session import capture_admission

        report = capture_admission(ScreenConversationApp)
    startup_init = ScreenConversationStartup.__init__
    startup = None

    def observe_startup(self, *args, **kwargs):
        nonlocal startup
        startup_init(self, *args, **kwargs)
        startup = self

    install_probe(ScreenConversationStartup, "__init__", observe_startup)
    phase = _StartupPhase.set
    notify = ScreenConversationApp.notify_session_ready

    def mark(name):
        with Path("marks").open("a") as stream:
            print(name, time.monotonic(), file=stream)

    def progress(self, value):
        mark(value.replace(" ", "_"))
        if profile:
            profile(value)
        phase(self, value)

    async def persist_local_message():
        from loushang.ai.types import UserMessage

        try:
            await manager.append_message(
                UserMessage(role="user", content="offline fixture", timestamp=1)
            )
            if not manager.is_persisted():
                raise RuntimeError("Expected a materialized local transcript")
            Path("fixture-id").write_text(manager.get_header().conversation_id)
            mark("persisted")
        except Exception as exc:
            Path("fixture-failed").write_text(repr(exc))
            raise

    tasks = []

    shutdown = None

    def ready(self):
        nonlocal shutdown
        if not self.state.startup_pending and not self._session_ready_notified:
            if (
                startup is None
                or startup.app is not self
                or not startup.attached
                or not startup.submission_armed
                or startup.closing
            ):
                raise RuntimeError("Premature Session readiness notification")
            if recorder is not None:
                shutdown = observe_shutdown(ScreenConversationStartup, recorder)
            if profile:
                profile("ready")
            if admission_probe and admission_probe != "timing":
                report()
            mark("ready")
            if admission_probe == "timing":
                report()
            if persist:
                import asyncio

                tasks.append(asyncio.create_task(persist_local_message()))
        notify(self)

    install_probe(_StartupPhase, "set", progress)
    install_probe(ScreenConversationApp, "notify_session_ready", ready)
    sys.argv = ["loushang"]
    if admission_probe == "resume":
        sys.argv.extend(["--resume", Path("fixture-id").read_text()])
    try:
        sys.exit(main())
    finally:
        if shutdown is not None:
            shutdown("main_exit")


def _exchange(project, header, turns):
    """Serialize a linear sequence of offline turns. Record IDs are scoped to a conversation."""
    from loushang.ai.types import AssistantMessage, TextPart, Usage, UserMessage
    from loushang.harness.transcript import (
        AGENT_MESSAGE_KIND,
        AgentTranscriptRecord,
        write_agent_transcript_export,
    )

    messages = (
        UserMessage(role="user", content="What is two plus two?", timestamp=1.0),
        AssistantMessage(
            role="assistant",
            content=[TextPart(type="text", text="Four.")],
            api="fixture",
            provider="offline",
            endpoint="test",
            model="fixture",
            response_id=None,
            usage=Usage(0, 0, 0, 0, 0, None),
            stop_reason="stop",
            error_message=None,
            timestamp=2.0,
        ),
    )
    entries = [
        AgentTranscriptRecord(
            record_id=str(i),
            parent_id=str(i - 1) if i > 1 else None,
            kind=AGENT_MESSAGE_KIND,
            payload_version=1,
            created_at=header.created_at,
            payload=message,
        )
        for i, message in enumerate(messages * turns, 1)
    ]
    template = project / "template.jsonl"
    write_agent_transcript_export(template, header, entries)
    return entries, template.read_text().split("\n", 1)[1]


def seed_transcripts(
    home: Path,
    project: Path,
    count: int,
    *,
    exchanges: int = 0,
    index_ids: bool = False,
    index_rows: int | None = None,
) -> None:
    """Use the actual workspace header, with fresh IDs and normal authority filenames."""
    from dataclasses import replace
    from uuid import UUID

    from loushang.harness.conversation import ConversationJsonlHeaderCodec
    from loushang.harness.transcript.jsonl_file import load_agent_transcript_file
    from loushang.harness.transcript.lifecycle import _default_session_filename

    source = json.loads((project / "seed-header").read_text())
    directory = Path(source["root"]).resolve()
    if not directory.is_relative_to(home.resolve()):
        raise ValueError("Expected the isolated transcript root")
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    record = source["record"]
    header = ConversationJsonlHeaderCodec().decode_header(record)
    entries, body = _exchange(project, header, exchanges) if exchanges else ([], "")
    if count:
        (project / "seed-prefix").write_text(
            _default_session_filename(header).split("_", 1)[0] + "_"
        )

    def build_index():
        from loushang.harness.transcript.session_catalog import (
            AgentTranscriptSessionCatalog,
        )

        catalog = AgentTranscriptSessionCatalog(directory)
        rows = catalog.refresh_index()
        if len(rows) != index_rows or len(catalog.load_index()) != len(rows):
            raise RuntimeError("Transcript index fixture is incomplete")
        (project / "index-size").write_text(str(len(rows)))

    if index_rows == 0:
        build_index()
    initial = sum(1 for _ in directory.glob("*.jsonl"))
    for i in range(1, count + 1):
        identifier = str(UUID(int=i))
        item = replace(header, conversation_id=identifier)
        target = directory / _default_session_filename(item)
        with target.open("x", encoding="utf-8") as stream:
            stream.write(
                json.dumps(dict(record, conversationId=identifier)) + "\n" + body
            )
        if i in (1, count) and load_agent_transcript_file(target, read_only=True) != (
            item,
            entries,
        ):
            raise RuntimeError("Invalid transcript fixture")
        if i == index_rows:
            build_index()
    if sum(1 for _ in directory.glob("*.jsonl")) != count + initial:
        raise RuntimeError("Transcript fixture count mismatch")
    if index_ids and count:
        from loushang.harness.transcript.session_catalog import (
            AgentTranscriptSessionCatalog,
        )

        catalog = AgentTranscriptSessionCatalog(directory)
        actual = catalog.rebuild_large_id_index()
        if actual != count:
            raise RuntimeError("Incomplete Session ID index")
        (project / "id-count").write_text(str(actual))
        print(
            json.dumps(dict(stage="id-index", rows=actual, turns=exchanges)),
            file=sys.stderr,
            flush=True,
        )


def run(
    root: Path,
    timeout: float,
    project: Path,
    *,
    seed: int | None = None,
    transcripts: int = 0,
    exchanges: int = 0,
    index_ids: bool = False,
    populate_index: bool = False,
    index_prefix: int | None = None,
    persist: bool = False,
    compat_transcripts: bool = False,
    profile_dir: Path | None = None,
    whole_startup: bool = False,
    shutdown: bool = False,
    trace: bool = False,
    stress=None,
    source: Path | None = None,
    admission_probe: str | None = None,
    type_early: bool = False,
    fresh_product: bool = False,
) -> None:
    import pty
    import termios

    settings = project / ".loushang" / "settings.json"
    if not fresh_product:
        settings.parent.mkdir(parents=True, exist_ok=True)
        if not settings.exists():
            settings.write_text('{"disabled_plugins":[]}')
    marks = project / "marks"
    marks.unlink(missing_ok=True)
    home = root / "home"
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    env = dict(
        HOME=str(home),
        LOUSHANG_HOME=str(home / ".loushang"),
        LOUSHANG_RUNTIME_DIR=str(root / "runtime"),
        LANG="C.UTF-8",
        PYTHONPATH=str(Path(__file__).resolve().parents[2] / "src"),
        TERM="xterm-256color",
        PATH=os.defpath,
    )
    if index_ids and trace and not admission_probe:
        admission_probe = "observe"
        (project / "admission-observation").unlink(missing_ok=True)
    if admission_probe:
        env["BENCH_ADMISSION"] = admission_probe
    if source is not None:
        env.update(PYTHONPATH=str(source.resolve(strict=True)), BENCH_COMPARE="1")
    from loushang.foundation.platform_paths import resolve_platform_paths
    from loushang.harness.package_product._coding_package_layout import (
        resolve_coding_plugin_lifecycle_state_layout,
    )

    layout = resolve_coding_plugin_lifecycle_state_layout(
        project, platform_paths=resolve_platform_paths(environ=env)
    )
    evidence = layout.owner_generation_evidence
    owner_bytes_before = evidence.stat().st_size if evidence.exists() else 0
    if not fresh_product and not layout.package_lockfile.exists():
        layout.package_root.mkdir(parents=True, exist_ok=True)
        layout.package_lockfile.write_text(
            '{"version":4,"packages":[],"pluginBindings":[],"pluginBindingHeads":[]}'
        )
    if seed is not None and (transcripts or populate_index):
        env["BENCH_SEED"] = "1"
    if compat_transcripts:
        env["BENCH_COMPAT_TRANSCRIPTS"] = "1"
    if persist and seed is None:
        env["BENCH_PERSIST"] = "1"
    if profile_dir is not None:
        directory = profile_dir.resolve() / root.name
        directory.mkdir(mode=0o700)
        env["BENCH_OPENING_PROFILE"] = str(directory)
        if whole_startup:
            env["BENCH_WHOLE_STARTUP"] = "1"
    timeline = project / "shutdown.jsonl"
    if shutdown:
        import resource

        usage_before = resource.getrusage(resource.RUSAGE_CHILDREN)
        timeline.unlink(missing_ok=True)
        env["BENCH_SHUTDOWN"] = "1"
    counts = project / "lifecycle-counts"
    if trace:
        env["BENCH_TRACE"] = "1"
        if fresh_product:
            env["BENCH_PRODUCT_PATHS"] = "1"
            (project / "lifecycle-paths").unlink(missing_ok=True)
        counts.unlink(missing_ok=True)
    master, slave = pty.openpty()
    termios.tcsetwinsize(slave, (40, 140))
    original = termios.tcgetattr(slave)
    start = time.monotonic()
    proc = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "--child"],
        env=env,
        cwd=project,
        stdin=slave,
        stdout=slave,
        stderr=slave,
    )
    probe = b"/exit"
    sent = False
    loading = None
    early_echo = None
    closing = None
    restored = None
    output = b""
    try:
        while proc.poll() is None:
            if (
                shutdown
                and closing is not None
                and restored is None
                and termios.tcgetattr(slave) == original
            ):
                restored = time.monotonic()
            if time.monotonic() - start > timeout:
                raise TimeoutError((sent, closing, output[-1200:]))
            if select.select([master], [], [], 0.02)[0]:
                output = (output + os.read(master, 65536))[-16384:]
                if loading is None and b"Loading session" in output:
                    loading = time.monotonic()
                    if type_early:
                        if termios.tcgetattr(slave)[3] & termios.ECHO:
                            raise RuntimeError(
                                "Cannot distinguish kernel echo from loading input"
                            )
                        output = b""
                        os.write(master, probe)
                if (
                    type_early
                    and loading is not None
                    and early_echo is None
                    and probe in output
                ):
                    early_echo = time.monotonic()
                if b"Session unavailable" in output:
                    raise RuntimeError(output[-500:])
            if persist and (project / "fixture-failed").exists():
                raise RuntimeError((project / "fixture-failed").read_text())
            trigger = "persisted " if persist and seed is None else "ready "
            if not sent and marks.exists() and trigger in marks.read_text():
                output = b""
                sent = True
                if type_early:
                    if early_echo is None:
                        raise RuntimeError(
                            "Loading frame did not echo the draft before Ready"
                        )
                else:
                    os.write(master, probe)
            if sent and closing is None and (probe in output or early_echo is not None):
                closing = time.monotonic()
                os.write(master, b"\r")
        end = time.monotonic()
        if proc.returncode or closing is None or original != termios.tcgetattr(slave):
            raise RuntimeError((proc.returncode, output[-500:]))
        times = {
            k: float(t)
            for k, t in (line.split() for line in marks.read_text().splitlines())
        }
        if type_early and (early_echo is None or early_echo >= times["ready"]):
            raise RuntimeError("Expected an echoed draft before Ready")
        if fresh_product:
            from loushang.harness.package_product._coding_package_layout import (
                coding_fenced_product_exists,
            )

            if not coding_fenced_product_exists(layout):
                raise RuntimeError("Expected fresh Product storage")
            if not admission_probe or seed is not None or stress:
                raise ValueError(
                    "Product diagnostics require an isolated admission probe"
                )
            print(
                json.dumps(
                    dict(
                        route="product",
                        opening_ms=1000
                        * (times["opening_interface"] - times["opening_session"]),
                        ready_ms=1000 * (times["ready"] - start),
                        echo_ms=1000 * (closing - start),
                        exit_ms=1000 * (end - closing),
                    )
                ),
                flush=True,
            )
            return
        if not layout.instance_runtime.is_file():
            raise RuntimeError("Expected one managed instance journal")
        if seed is not None:
            from unittest.mock import patch

            from benchmark_session_lifecycle import measure

            with patch.dict(os.environ, env, clear=True):
                if not stress:
                    measure(root, seed, 0, 0, installed=layout)
                if transcripts or populate_index:
                    seed_transcripts(
                        home,
                        project,
                        transcripts,
                        exchanges=exchanges,
                        index_ids=index_ids,
                        index_rows=min(transcripts, index_prefix)
                        if index_prefix is not None
                        else transcripts
                        if populate_index
                        else None,
                    )
            if stress:
                stress.seed(root, layout, env, project)
            return
        observed_state = None
        if persist and populate_index:
            from loushang.harness.transcript.session_catalog import (
                AgentTranscriptSessionCatalog,
            )

            directory = Path(json.loads((project / "seed-header").read_text())["root"])
            observed = AgentTranscriptSessionCatalog(
                directory
            ).try_query_index_snapshot()
            identifier = (project / "fixture-id").read_text()
            observed_state = observed.index_state
            expected = (
                "stale"
                if index_prefix is not None and transcripts > index_prefix
                else "fresh"
            )
            if observed_state != expected or not any(
                item.projection.session_id == identifier
                and item.projection.last_message_preview == "offline fixture"
                for item in observed.items
            ):
                raise RuntimeError(
                    f"Missing summary or unexpected Session index state ({observed.index_state})"
                )
        diagnostics = {}
        if shutdown:
            usage = resource.getrusage(resource.RUSAGE_CHILDREN)
            total_cpu = (
                usage.ru_utime
                + usage.ru_stime
                - usage_before.ru_utime
                - usage_before.ru_stime
            )
            events = [
                (name, float(stamp), float(cpu))
                for name, stamp, cpu in (
                    line.split() for line in timeline.read_text().splitlines()
                )
            ]
            main_cpu = next(cpu for name, _, cpu in events if name == "main_exit")
            diagnostics["shutdown"] = {
                "post_main_cpu_ms": 1000 * (total_cpu - main_cpu),
                "terminal_observed_ms": 1000 * ((restored or end) - closing),
                "events": [
                    (name, 1000 * (stamp - closing), 1000 * (cpu - main_cpu))
                    for name, stamp, cpu in events
                    if stamp >= times["ready"] or name == "observing"
                ],
            }
        print(
            json.dumps(
                dict(
                    **diagnostics,
                    workspace=root.name,
                    git_project=(project / ".git").is_dir(),
                    **(
                        dict(
                            source=env["PYTHONPATH"],
                            owner_events=len(evidence.read_bytes().splitlines())
                            if evidence.exists()
                            else 0,
                        )
                        if source is not None
                        else {}
                    ),
                    owner_bytes_added=(
                        evidence.stat().st_size if evidence.exists() else 0
                    )
                    - owner_bytes_before,
                    persisted=persist,
                    published_index_state=observed_state,
                    profiled=profile_dir is not None,
                    compat_transcripts=compat_transcripts,
                    full_reads=json.loads(counts.read_text()) if trace else None,
                    additional_transcripts=transcripts,
                    seeded_exchanges=transcripts * exchanges,
                    initial_id_rows=int((project / "id-count").read_text())
                    if index_ids and transcripts
                    else 0,
                    traced_tools=sorted(
                        json.loads((project / "admission-observation").read_text())[
                            "active"
                        ]
                    )
                    if index_ids and trace
                    else None,
                    initial_index_rows=int((project / "index-size").read_text())
                    if populate_index
                    else None,
                    combined_owner_events=stress.owner_revision() if stress else None,
                    **({"cold_owner": True} if stress and stress.cold_owner else {}),
                    **(
                        {"cold_instance": True, "chat_only": True}
                        if stress and stress.cold_instance
                        else {}
                    ),
                    **(
                        {"evicted_cache": True} if stress and stress.evict_cache else {}
                    ),
                    **(
                        {"prepared_upgrade": True}
                        if stress and stress.prepare_upgrade
                        else {}
                    ),
                    independent=bool(stress and stress.independent),
                    active=stress.active if stress else 0,
                    pending=stress.pending if stress else 0,
                    instance_events=stress.revision()
                    if stress
                    else len(layout.instance_runtime.read_bytes().splitlines()),
                    **(
                        {"early_echo_ms": 1000 * (early_echo - start)}
                        if early_echo is not None
                        else {}
                    ),
                    loading_ms=1000 * (loading - start)
                    if loading is not None
                    else None,
                    before_runtime_ms=1000 * (times["initializing_runtime"] - start),
                    runtime_ms=1000
                    * (times["opening_session"] - times["initializing_runtime"]),
                    interface_ms=1000 * (times["ready"] - times["opening_interface"]),
                    opening_ms=1000
                    * (times["opening_interface"] - times["opening_session"]),
                    ready_ms=1000 * (times["ready"] - start),
                    echo_ms=1000 * (closing - start),
                    exit_ms=1000 * (end - closing),
                )
            ),
            flush=True,
        )
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        os.close(slave)
        os.close(master)


class CombinedWorkspace:
    """Hold live roots in the parent while each CLI runs in a fresh process."""

    def __init__(self, stack, args):
        self.stack = stack
        self.independent = args.independent
        self.active = args.active
        self.pending = args.pending
        self.history = args.history
        self.prepare_upgrade = args.prepare_upgrade
        self.evict_cache = args.evict_cache
        self.cold_instance = args.cold_instance
        self.cold_owner = args.cold_owner
        self.owner_source = None
        self.instance_source = None

    def seed(self, root, layout, env, project):
        from unittest.mock import patch

        from benchmark_session_import import benchmark
        from benchmark_session_lifecycle import fixture

        # Match the private home during both lease acquisition and teardown.
        self.stack.enter_context(patch.dict(os.environ, env, clear=True))
        with redirect_stdout(sys.stderr):
            benchmark(
                root, self.history, 0, 0, pending=self.pending, seeded_layout=layout
            )
        active = self.active
        if self.independent:
            from _session_process_holders import independent_holders

            self.holders = self.stack.enter_context(ExitStack())
            self.holders.enter_context(
                independent_holders(root, project, layout, self.history + 1, active)
            )
            active = 0
        self.lifecycle, _ = self.stack.enter_context(
            fixture(root, 0, active, installed=layout, offset=self.history + 1)
        )
        self.cache = Path(env["LOUSHANG_HOME"]) / "cache"
        self.check(0)
        if self.cold_owner:
            owner = self.lifecycle.owner_evidence
            with owner._read_owner_index() as (_, index):
                if index is None or not index.current:
                    raise RuntimeError("Cannot invalidate private owner cache")
                self.owner_seal = index.seal
                self.owner_seal.unlink()
                self.owner_source = owner.path.stat()

        if self.prepare_upgrade:
            # Neither an in-memory handle nor a checkpoint from fixture
            # generation may be available to the independent upgrade process.
            self.cache.rename(self.cache.with_name("fixture-cache"))
            state = self.cache.parent / "state" / "session-admission-v1"
            state.rename(state.with_name("fixture-admission"))
            start = time.monotonic()
            raw = subprocess.check_output(
                [
                    sys.executable,
                    str(
                        Path(__file__)
                        .with_name("maintain_session_lifecycle.py")
                        .resolve()
                    ),
                    "--workspace",
                    str(project),
                    "--prepare-admission",
                ],
                env=env,
                text=True,
                timeout=1800,
            )
            result = json.loads(raw)
            print(
                json.dumps(
                    dict(
                        stage="admission", elapsed_s=time.monotonic() - start, **result
                    )
                ),
                file=sys.stderr,
            )
            if (
                not result["complete"]
                or result["instance_revision"] != 3 + 2 * self.history
            ):
                raise RuntimeError("Legacy preparation returned a stale revision")
            self.owner_revision()

    def recover_holders(self):
        self.holders.close()
        released = 0
        while released < self.active:
            page = self.lifecycle.sweep_sessions()
            if not page.released or page.released != page.examined or page.busy:
                raise RuntimeError(f"Independent recovery stalled {page}")
            released += page.released
        if released != self.active or self.lifecycle.instances.session_page(
            after="", limit=1
        ):
            raise RuntimeError("Independent recovery leaked memberships")
        with self.lifecycle.owner_evidence._read_owner_index() as (_, index):
            if (
                not index
                or not index.current
                or index.revision != 3 * (self.history + released)
            ):
                raise RuntimeError("Independent recovery leaked owner generations")
        print(json.dumps(dict(recovered=released)), file=sys.stderr)

    def invalidate_instance(self):
        """Simulate a legacy workspace without a trusted checkpoint before timing."""
        if self.instance_source is not None:
            self.revision()
            return
        with self.lifecycle.instances._session_index() as index:
            if index is None or not index.current:
                raise RuntimeError("Cannot invalidate private instance cache")
            self.instance_source = self.lifecycle.instances.path.stat()
            self.instance_revision = index.revision
            self.instance_seal = index.seal
            index.seal.unlink()

    def revision(self):
        if self.instance_source is not None:
            current = self.lifecycle.instances.path.stat()
            if (
                current.st_ino != self.instance_source.st_ino
                or current.st_size != self.instance_source.st_size
                or current.st_ctime_ns != self.instance_source.st_ctime_ns
                or self.instance_seal.exists()
            ):
                raise RuntimeError("Unprepared CLI changed or indexed instance history")
            return self.instance_revision
        # Post-exit observation must never load a million source lines per pair.
        with self.lifecycle.instances._session_index() as index:
            if index is None or not index.current:
                raise RuntimeError("Missing complete CLI instance checkpoint")
            return index.revision

    def owner_revision(self):
        if self.owner_source is not None:
            current = self.lifecycle.owner_evidence.path.stat()
            if (
                current.st_ino != self.owner_source.st_ino
                or current.st_size != self.owner_source.st_size
                or current.st_ctime_ns != self.owner_source.st_ctime_ns
                or self.owner_seal.exists()
            ):
                raise RuntimeError("CLI changed or indexed historical owner evidence")
            return 3 * self.history
        with self.lifecycle.owner_evidence._read_owner_index() as (present, index):
            if not present or index is None or not index.current:
                raise RuntimeError("Missing complete CLI owner checkpoint")
            if index.revision != 3 * self.history + 2 * self.active:
                raise RuntimeError("Unexpected owner writes during CLI session")
            return index.revision

    def check(self, runs):
        self.owner_revision()
        instance = self.lifecycle.instances
        if self.instance_source is not None:
            self.revision()
            # The unverified workspace stays untouched throughout timing.
            # Only explicit fixture teardown may rebuild before recovery.
            if self.active:
                instance.prepare_session_index()
            return
        if len(instance.session_page(after="", limit=self.active + 1)) != self.active:
            raise RuntimeError("CLI changed unrelated active memberships")
        if len(self.lifecycle.management_retirement_intents()) != self.pending:
            raise RuntimeError("Unexpected CLI retirement intent count")
        if self.revision() != 3 + 2 * (self.history + runs) + self.active:
            raise RuntimeError("Unexpected instance revision")
        key = self.lifecycle.installation_key("coding.base")
        selection = (
            self.lifecycle.desired.session_selection((key,)).installation(key).selection
        )
        if not instance.session_instance_active(selection.instance_revision_ref):
            raise RuntimeError("Inactive CLI selection")


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["--child"]:
        child()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-parent", type=Path)
    parser.add_argument(
        "--baseline-src",
        type=Path,
        help="Compare two CLI source trees on equal histories, using this interpreter",
    )
    parser.add_argument(
        "--candidate-src",
        type=Path,
        help="Compare matching exported source trees outside Git worktrees",
    )
    parser.add_argument(
        "--git-project",
        action="store_true",
        help="Initialize empty disposable Git projects for both CLI groups",
    )
    parser.add_argument("--trace", action="store_true")
    profiles = parser.add_mutually_exclusive_group()
    profiles.add_argument(
        "--profile-startup",
        type=Path,
        help="Profile CLI imports through Ready for one diagnostic pair",
    )
    profiles.add_argument(
        "--profile-opening",
        type=Path,
        help="Write diagnostic cProfile files for one pair to a new directory",
    )
    parser.add_argument(
        "--shutdown",
        action="store_true",
        help="Collect diagnostic exit events, excluded from timing comparisons",
    )
    parser.add_argument("--samples", type=int, default=1)
    parser.add_argument(
        "--type-early",
        action="store_true",
        help="Diagnostic only. Type /exit on the loading frame and submit after Ready.",
    )
    parser.add_argument("--transcripts", type=int, default=0)
    parser.add_argument(
        "--index-ids",
        action="store_true",
        help="Build the large ID lookup before timing",
    )
    parser.add_argument(
        "--exchanges",
        nargs="?",
        type=int,
        const=1,
        default=0,
        help="Number of complete offline turns per historical Session (default when present: 1)",
    )
    parser.add_argument(
        "--persist",
        action="store_true",
        help="Append one local message after Ready before exiting without calling a model",
    )
    parser.add_argument(
        "--populate-index",
        action="store_true",
        help="Build and verify the local Session list cache in both fixtures before timing",
    )
    parser.add_argument(
        "--compat-transcripts",
        action="store_true",
        help="Select and verify the non-owned transcript adapter without changing the OS",
    )
    parser.add_argument(
        "--index-prefix",
        type=int,
        help="Build the real index after N transcripts and leave later files unindexed",
    )
    parser.add_argument("--history", type=int, default=75)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument(
        "--combined",
        action="store_true",
        help="Import generated lifecycle history and hold live roots in the large workspace",
    )
    parser.add_argument(
        "--cold-owner",
        action="store_true",
        help="Invalidate the large fixture owner seal and require it to stay absent",
    )
    parser.add_argument(
        "--prepare-upgrade",
        action="store_true",
        help="Start from journals alone and run independent admission preparation before timing",
    )
    parser.add_argument(
        "--evict-cache",
        action="store_true",
        help="Move the private cache aside before every large CLI sample",
    )
    parser.add_argument(
        "--cold-instance",
        action="store_true",
        help="Remove the private instance seal before every large CLI sample",
    )
    parser.add_argument(
        "--independent",
        action="store_true",
        help="One Linux lock-holder process per active root",
    )
    parser.add_argument("--active", type=int, default=0)
    parser.add_argument("--pending", type=int, default=0)
    parser.add_argument(
        "--trace-final",
        action="store_true",
        help="Emit one extra traced pair after timing",
    )
    args = parser.parse_args()
    if args.independent and (
        sys.platform != "linux" or not args.combined or not 1 <= args.active <= 1000
    ):
        parser.error(
            "--independent requires Linux, --combined and 1 to 1000 active roots"
        )
    if args.prepare_upgrade and (not args.evict_cache or args.cold_instance):
        parser.error("--prepare-upgrade requires --evict-cache and no --cold-instance")
    if args.evict_cache and not args.cold_owner:
        parser.error("--evict-cache requires --cold-owner")
    if args.cold_instance and (not args.combined or args.history <= 0):
        parser.error("--cold-instance requires --combined and positive history")
    if args.cold_owner and (not args.combined or args.active or not args.history):
        parser.error(
            "--cold-owner requires --combined, positive history and no active roots"
        )
    profile_dir = args.profile_opening or args.profile_startup
    if args.shutdown and (
        args.trace or args.trace_final or profile_dir or args.baseline_src
    ):
        parser.error("Collect shutdown diagnostics in a separate run")
    if args.index_ids and (args.transcripts <= 4096 or not args.trace_final):
        parser.error("--index-ids needs >4096 historical Sessions and --trace-final")
    if args.exchanges < 0:
        parser.error("Invalid exchange count")
    if args.exchanges and not args.transcripts:
        parser.error("--exchanges requires a positive --transcripts count")
    if args.index_prefix is not None:
        if not args.persist or not 0 <= args.index_prefix < args.transcripts:
            parser.error("--index-prefix requires --persist and 0 <= N < --transcripts")
        args.populate_index = True
    if args.compat_transcripts and not (args.persist and args.populate_index):
        parser.error("--compat-transcripts requires --persist and --populate-index")
    if not args.combined and (args.active or args.pending):
        parser.error("--active and --pending require --combined")
    if (
        min(args.history, args.transcripts, args.active, args.pending) < 0
        or args.active > 1023
        or args.samples < 1
    ):
        parser.error("Invalid fixture counts")
    if args.trace and args.trace_final:
        parser.error("Use either --trace or --trace-final")
    if profile_dir:
        if args.samples != 1 or args.trace or args.trace_final:
            parser.error("Profiling requires one separate pair without tracing")
        profile_dir.mkdir(mode=0o700)
    sources = {}
    if args.candidate_src and not args.baseline_src:
        parser.error("--candidate-src requires --baseline-src")
    if args.baseline_src:
        if any(
            (
                args.combined,
                args.transcripts,
                args.trace,
                args.trace_final,
                profile_dir,
                args.populate_index,
                args.persist,
            )
        ):
            parser.error("Use --baseline-src with plain CLI timing only")
        sources = {
            "baseline": args.baseline_src.resolve(strict=True),
            "candidate": args.candidate_src.resolve(strict=True)
            if args.candidate_src
            else Path(__file__).resolve().parents[2] / "src",
        }
        if len(set(sources.values())) != 2 or any(
            not (src / "loushang/coding/cli/__main__.py").is_file()
            for src in sources.values()
        ):
            parser.error("Expected a separate baseline Python source tree")
    rng = random.Random(42)
    with (
        tempfile.TemporaryDirectory() as tmp,
        tempfile.TemporaryDirectory(dir=args.workspace_parent) as projects,
        ExitStack() as stack,
    ):
        root = Path(tmp)
        combined = CombinedWorkspace(stack, args) if args.combined else None
        histories = (
            dict.fromkeys(sources, args.history)
            if sources
            else {"small": 0, "large": args.history}
        )
        for group, seed in histories.items():
            if args.git_project:
                project = Path(projects) / group
                project.mkdir(mode=0o700)
                subprocess.run(
                    ["git", "init", "--quiet", "--template="],
                    cwd=project,
                    check=True,
                    env={
                        "HOME": str(root),
                        "PATH": os.defpath,
                        "GIT_CONFIG_NOSYSTEM": "1",
                    },
                )
            run(
                root / group,
                args.timeout,
                Path(projects) / group,
                seed=seed,
                source=sources.get(group),
                stress=combined if group == "large" else None,
                transcripts=args.transcripts if group == "large" else 0,
                exchanges=args.exchanges,
                index_ids=args.index_ids,
                populate_index=args.populate_index,
                index_prefix=args.index_prefix,
                compat_transcripts=args.compat_transcripts,
            )
        for i in range(args.samples + int(args.trace_final)):
            for group in rng.sample(list(histories), 2):
                if (
                    group == "large"
                    and combined
                    and combined.evict_cache
                    and combined.cache.exists()
                ):
                    combined.cache.rename(
                        combined.cache.with_name(f"evicted-cache-{i}")
                    )
                if group == "large" and combined and combined.cold_instance:
                    combined.invalidate_instance()
                run(
                    root / group,
                    args.timeout,
                    Path(projects) / group,
                    source=sources.get(group),
                    trace=args.trace or i == args.samples,
                    stress=combined if group == "large" else None,
                    transcripts=args.transcripts if group == "large" else 0,
                    exchanges=args.exchanges,
                    index_ids=args.index_ids,
                    populate_index=args.populate_index,
                    index_prefix=args.index_prefix,
                    compat_transcripts=args.compat_transcripts,
                    persist=args.persist,
                    type_early=args.type_early,
                    shutdown=args.shutdown,
                    profile_dir=profile_dir,
                    whole_startup=bool(args.profile_startup),
                )
        if combined:
            combined.check(args.samples + int(args.trace_final))
            if combined.independent:
                combined.recover_holders()
