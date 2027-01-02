from __future__ import annotations

import ast
import inspect
import sys
import tomllib
from pathlib import Path


def test_G16_BOUNDARIES_owned_execution_stays_private_and_off_default_routes() -> None:
    source = Path("src/loushang/appservice/_operations.py")
    tree = ast.parse(source.read_text())
    imports = {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module
    }
    assert {name for name in imports if name.startswith("loushang.")} == {
        "loushang.appserver.protocol"
    }
    for facade in (
        "src/loushang/appservice/__init__.py",
        "src/loushang/coding/cli/__main__.py", "src/loushang/coding/cli/application.py",
        "src/loushang/coding/ui/cli.py",
    ):
        path = Path(facade)
        package = path.parent.relative_to("src").parts
        imported: set[str] = set()
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = package[: len(package) - node.level + 1] if node.level else ()
                module = ".".join((*base, node.module or "")).rstrip(".")
                imported.add(module)
                imported.update(f"{module}.{alias.name}" for alias in node.names)
        assert not any(
            name == "loushang.appservice._operations"
            or name.startswith("loushang.appservice._operations.")
            for name in imported
        )
    assert len(source.read_text().splitlines()) <= 250


def test_G16_BOUNDARIES_optional_scopes_have_separate_reviewable_budgets() -> None:
    for name in ("client_scope.py", "_scope_interactions.py"):
        source = Path("src/loushang/appservice") / name
        # HMW-001/HG-001 add scoped capability borrowing, not execution owners.
        # Retire the stale whole-facade line cap; retain its exact dependency
        # and default-dark checks below. See HG-002 implementation evidence.
        if name == "_scope_interactions.py":
            assert len(source.read_text().splitlines()) <= 220
        imports = {
            node.module for node in ast.walk(ast.parse(source.read_text()))
            if isinstance(node, ast.ImportFrom) and node.module
        }
        expected = {"loushang.appserver.protocol"}
        if name == "client_scope.py":
            expected.add("loushang.appserver.managed_mux")
            # LMUX §78: the same accepted-work scope owns optional close calls.
            expected.add("loushang.appserver.managed_mux_close")
        assert {name for name in imports if name.startswith("loushang.")} == expected
    # Explicit optional construction is not activation of G14 or a CLI.
    for name in (
        "src/loushang/appservice/__init__.py",
        "src/loushang/coding/cli/hosted.py",
    ):
        assert "client_scope" not in Path(name).read_text()


def test_G16_BOUNDARIES_authentication_is_stdlib_only_and_off_default_routes() -> None:
    from loushang.appserver.framing import AppFramedStreamV1

    source = Path("src/loushang/appserver/local_auth.py")
    assert len(source.read_text().splitlines()) <= 350
    for node in ast.walk(ast.parse(source.read_text())):
        if isinstance(node, ast.Import):
            assert all(alias.name.partition(".")[0] in sys.stdlib_module_names
                       for alias in node.names)
        if isinstance(node, ast.ImportFrom) and not node.level:
            assert node.module.partition(".")[0] in sys.stdlib_module_names
    assert set(inspect.signature(AppFramedStreamV1).parameters) == {
        "transport", "io_timeout"
    }
    for name in (
        "src/loushang/appserver/__init__.py",
        "src/loushang/appserver/framing.py",
        "src/loushang/appserver/protocol/stdio_profile.py",
        "src/loushang/apphost/foreground.py",
        "src/loushang/coding/cli/hosted.py",
    ):
        assert "local_auth" not in Path(name).read_text()


def test_G16_BOUNDARIES_native_record_is_one_optional_stdlib_component() -> None:
    root = Path("src/loushang/appserver")
    budgets = {
        # The reviewed optional managed-mux capability adds closed record fields;
        # keep the aggregate budget and native-only dependency fence unchanged.
        # LMUX §78 adds the closed mux_closure capability; aggregate unchanged.
        "local_record.py": 200, "_local_record_values.py": 201,
        "_local_record_files.py": 300, "_posix_local_record.py": 130,
        "_windows_local_record.py": 380,
    }
    assert sum(len((root / name).read_text().splitlines()) for name in budgets) <= 1100
    for name, limit in budgets.items():
        text = (root / name).read_text()
        assert len(text.splitlines()) <= limit
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Import):
                assert all(alias.name.partition(".")[0] in sys.stdlib_module_names
                           for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                assert node.level or node.module.partition(".")[0] in sys.stdlib_module_names
            elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                  and node.func.id == "import_module"):
                assert isinstance(node.args[0], ast.Constant)
                assert node.args[0].value in {"fcntl", "msvcrt"}
        assert "loushang.hosting" not in text
        assert "os.environ" not in text and "getenv(" not in text
        assert "Path.home(" not in text and "Path.cwd(" not in text
    for facade in (
        "src/loushang/appserver/__init__.py", "src/loushang/appserver/framing.py",
        "src/loushang/apphost/foreground.py", "src/loushang/coding/cli/hosted.py",
        "src/loushang/coding/cli/__main__.py", "src/loushang/coding/cli/application.py", "src/loushang/coding/ui/cli.py",
    ):
        assert "local_record" not in Path(facade).read_text()


def test_G16_BOUNDARIES_native_io_is_confined_to_explicit_local_adapter() -> None:
    from loushang.appserver.connection import AppServerConnectionV1
    from loushang.appserver.protocol.connection_profile import AppConnectionProfileV1
    from loushang.appserver.remote_client import StdioAppClientV1

    root = Path("src/loushang/appserver")
    source = (root / "local.py").read_text()
    # LMUX-M0 §17 reviewed two-stage owner delta from 0351f8b0: 392 -> 463.
    # Preserve the previous allowance; no other file or native boundary is exempt.
    # Host First checks empty scopes against the actual managed Mux factory.
    # The reviewed app-only forward adds 39 lines to the same listener owner.
    assert len(source.splitlines()) <= 450 + 71 + 1 + 39
    # LMUX §78 routes the close-control family through the original peer owner.
    assert len((root / "_local_peer.py").read_text().splitlines()) <= 244
    assert '_LOOPBACK = "127.0.0.1"' in source
    assert "MAX_LOCAL_CONNECTIONS = 8" in source
    assert "MAX_LOCAL_APP_CONNECTIONS = 7" in source
    assert "MAX_LOCAL_AUTHENTICATING = 8" in source
    assert "SO_EXCLUSIVEADDRUSE" in source
    assert "start_serving=False" in source
    assert "reuse_port=True" not in source
    for path in root.rglob("*.py"):
        if path == root / "local.py":
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                assert node.func.attr not in {"start_server", "open_connection", "sock_connect", "create_server", "create_connection"}
    assert set(inspect.signature(StdioAppClientV1).parameters) == {"stream", "phase_timeout"}
    assert inspect.signature(AppServerConnectionV1).parameters["profile"].default is AppConnectionProfileV1.STDIO
    for name in (
        "src/loushang/appserver/__init__.py", "src/loushang/apphost/foreground.py",
        "src/loushang/coding/cli/hosted.py", "src/loushang/coding/cli/__main__.py", "src/loushang/coding/cli/application.py",
        "src/loushang/coding/ui/cli.py",
    ):
        assert "LocalAppServerV1" not in Path(name).read_text()


def test_G16_BOUNDARIES_local_apphost_edge_uses_public_application_capabilities() -> None:
    source = Path("src/loushang/apphost/local.py")
    # LMUX-M0 §17 reviewed staged startup/synchronous fence: 247 -> 327.
    # A48 adds the reviewed outer application lifetime to this same owner.
    # Exact receiver cost: 380 -> 581; retain every dependency/native guard below.
    # Seven lines wire the optional app credential through this existing owner.
    assert len(source.read_text().splitlines()) <= 300 + 80 + 201 + 7
    tree = ast.parse(source.read_text())
    external = {
        node.module for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and not node.level
        and node.module.startswith("loushang.")
    }
    assert external == {
        "loushang.appserver.framing", "loushang.appserver.local",
        "loushang.appserver.local_record",
    }
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Attribute)
                and node.value.attr == "_application"):
            assert not node.attr.startswith("_")
        if isinstance(node, ast.Import):
            assert all(alias.name.partition(".")[0] in sys.stdlib_module_names
                       and alias.name not in {"socket", "subprocess"} for alias in node.names)
    for forbidden in ("Path(", "os.environ", ".retire(", "_service", "_lease"):
        assert forbidden not in source.read_text()
    for path in (
        "src/loushang/apphost/__init__.py", "src/loushang/apphost/runtime.py",
        "src/loushang/apphost/application.py", "src/loushang/apphost/continuity.py",
        "src/loushang/apphost/foreground.py", "src/loushang/coding/cli/hosted.py",
    ):
        assert "HostedLocalRuntimeV1" not in Path(path).read_text()


def test_G16_BOUNDARIES_product_bootstrap_is_shared_without_transport_or_default_activation() -> None:
    from loushang.coding.cli.hosted import CodingHostedLaunchV1 as LegacyLaunch
    from loushang.coding.hosted.bootstrap import CodingHostedLaunchV1

    assert LegacyLaunch is CodingHostedLaunchV1
    bootstrap = Path('src/loushang/coding/hosted/bootstrap.py').read_text()
    for forbidden in ("LocalAppServerV1", "InheritedStdioTransportV1", "HostedLocalRuntimeV1", "sys.argv", "import subprocess"):
        assert forbidden not in bootstrap
    command = Path("src/loushang/coding/cli/mux.py").read_text()
    client_control = Path(
        "src/loushang/apphost/integrations/_foreground_client_control.py"
    ).read_text()
    launch = Path("src/loushang/apphost/integrations/_foreground_launch.py").read_text()
    assert "build_local_mux_parser," in command and 'product_id="coding"' in command
    assert "return run_local_mux_entry(" in command
    assert "args = parser.parse_args(argv)" in client_control
    assert "_LocalMuxClientCommand[ShellT](" in client_control
    assert "expected_product_id=product_id" in client_control
    assert '"stop_requested"' in client_control and '"--yes"' in launch
    for source in ("src/loushang/coding/cli/__main__.py", "src/loushang/coding/cli/application.py", "src/loushang/coding/ui/cli.py",
                   'src/loushang/coding/composition/bootstrap.py', "src/loushang/coding/__init__.py"):
        text = Path(source).read_text()
        assert "hosted_bootstrap" not in text and "hosted_local" not in text
        assert "coding.cli.mux" not in text
    scripts = tomllib.loads(Path("pyproject.toml").read_text())["project"]["scripts"]
    assert scripts["loushang-mux"] == "loushang.coding.cli.mux:main"


def test_managed_staging_keeps_exact_optional_signatures_and_sync_fence():
    from loushang.apphost.local import HostedLocalRuntimeV1
    from loushang.appserver.local import LocalAppServerV1
    from loushang.coding.hosted.local import CodingLocalCommandV1

    for owner in (HostedLocalRuntimeV1, LocalAppServerV1, CodingLocalCommandV1):
        parameters = inspect.signature(owner.prepare).parameters
        assert set(parameters) == {"self", "deadline"}
        assert parameters["deadline"].kind is inspect.Parameter.KEYWORD_ONLY
        assert parameters["deadline"].default is None
        assert set(inspect.signature(owner.activate).parameters) == {"self"}
        assert set(inspect.signature(owner.start).parameters) == {"self"}
        assert inspect.iscoroutinefunction(owner.prepare)
        assert inspect.iscoroutinefunction(owner.activate)
    for owner in (HostedLocalRuntimeV1, CodingLocalCommandV1):
        assert set(inspect.signature(owner.fence).parameters) == {"self"}
        assert not inspect.iscoroutinefunction(owner.fence)


def test_G16_BOUNDARIES_shell_borrows_only_semantics_and_owns_no_native_connection():
    root = Path("src/loushang/harnesstui/mux")
    paths = [root / name for name in ("shell.py", "terminal.py", "_shell_tasks.py", "_shell_screen.py")]
    # LMUX reviewed capability help/completion and stale-result fencing:
    # shell +72, screen +22 versus da820585; same four owners and import guards.
    # R2.1 stable execution recovery and approval projection add 79 net lines.
    # Hosted Session commands (bb5ba7903/b74a99709) add 48 lines of
    # input routing, completion, read-only details and model picker presentation.
    # ARD-022 adds one refresh call, one help line and two footer lines.
    assert sum(len(path.read_text().splitlines()) for path in paths) <= 950 + 72 + 22 + 79 + 48 + 4
    assert len((root / "shell.py").read_text().splitlines()) <= 666 + 1
    assert len((root / "_shell_screen.py").read_text().splitlines()) <= 305 + 3
    picker = root / "session_picker.py"
    assert len(picker.read_text().splitlines()) <= 450
    paths.append(picker)
    # LMUX M3 reviewed action-port adapter; retain separate caps and apply
    # the same dependency prohibitions to the new, explicitly counted binding.
    binding = root / "conversation_binding.py"
    # R2.1 stable execution adds 95 net lines to the 118-line baseline,
    # consuming the retained 32-line margin and increasing the cap by 63.
    assert len(binding.read_text().splitlines()) <= 150 + 63
    paths.append(binding)
    for name in ("request_presentation.py", "theme.py", "jobs.py"):
        neutral = root.parent / "conversation" / name
        assert len(neutral.read_text().splitlines()) <= 60
        paths.append(neutral)
    for path in paths:
        source = path.read_text()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                assert all(alias.name not in {"socket", "subprocess", "os", "pathlib"} for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and not node.level:
                name = node.module or ""
                if name.startswith("loushang."):
                    assert name.startswith(
                        (
                            "loushang.tui",
                            "loushang.appserver.client",
                            "loushang.appserver.execution.client",
                            "loushang.appserver.execution.recovery",
                            "loushang.appserver.protocol",
                        )
                    )
        for forbidden in ("close_mux(", "LocalAppClientConnection", "stop_requested", "os.environ", "Path.home(", "Path.cwd("):
            assert forbidden not in source
