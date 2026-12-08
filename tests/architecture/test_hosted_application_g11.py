from __future__ import annotations

import ast
import json
import sys
import tomllib
from pathlib import Path

from tests.architecture._source_imports import resolved_imports

APPSERVER = Path("src/loushang/appserver")
APPSERVICE = Path("src/loushang/appservice")
CODING_ADAPTER = Path('src/loushang/coding/hosted/service_adapter.py')
HARNESSTUI_MUX = Path("src/loushang/harnesstui/mux")
INVENTORY = Path(
    "docs/internals/architecture/appserver/"
    "hosted-application-g11-entrypoint-inventory.json"
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _imports(path: Path) -> set[str]:
    return resolved_imports(path, include_members=False, reject_invalid_relative=False)


def _package_imports(root: Path) -> set[str]:
    return {imported for path in root.rglob("*.py") for imported in _imports(path)}


def _imports_prefix(imports: set[str], prefix: str) -> bool:
    return any(item == prefix or item.startswith(f"{prefix}.") for item in imports)


def test_G17_controller_borrows_only_appserver_semantics() -> None:
    imports = _imports(HARNESSTUI_MUX / "controller.py")
    assert {name for name in imports if name.startswith("loushang.appserver")} == {
        "loushang.appserver.client",
        "loushang.appserver.execution.client",
        "loushang.appserver.execution.recovery",
        "loushang.appserver.protocol",
    }


def test_G11_DEPENDENCY_GRAPH_appserver_remains_contract_and_client_only() -> None:
    imports = _package_imports(APPSERVER)
    for forbidden in (
        "loushang.appservice",
        "loushang.apphost",
        "loushang.hosting",
        "loushang.harness",
        "loushang.coding",
        "loushang.harnesstui",
        "loushang.tui",
    ):
        assert not _imports_prefix(imports, forbidden)
    for path in (
        APPSERVER / "ports.py",
        APPSERVER / "managed_mux_close.py",
        *sorted((APPSERVER / "protocol").glob("*.py")),
    ):
        for imported in _imports(path):
            if imported == "loushang.appserver" or imported.startswith(
                "loushang.appserver."
            ):
                continue
            if path == APPSERVER / "protocol/model.py" and imported == "loushang.foundation.reasoning":
                continue
            assert imported.partition(".")[0] in sys.stdlib_module_names, (
                path,
                imported,
            )
    # G16 grants native IO to exactly its explicit local deployment adapter;
    # every contract, dispatcher, scope adapter and legacy route stays dark.
    combined = "\n".join(_read(path) for path in APPSERVER.rglob("*.py")
                         if path != APPSERVER / "local.py")
    for forbidden in ("socket", "subprocess", "listen(", "accept(", "connect("):
        assert forbidden not in combined


def test_G11_DEPENDENCY_GRAPH_appservice_is_product_and_process_neutral() -> None:
    imports = _package_imports(APPSERVICE)
    assert _imports_prefix(imports, "loushang.appserver")
    for forbidden in (
        "loushang.apphost",
        "loushang.hosting",
        "loushang.harness",
        "loushang.coding",
        "loushang.harnesstui",
        "loushang.tui",
    ):
        assert not _imports_prefix(imports, forbidden)
    combined = "\n".join(_read(path) for path in APPSERVICE.rglob("*.py"))
    for forbidden in ("socket", "subprocess", "listen(", "accept(", "connect("):
        assert forbidden not in combined


def test_G11_PRODUCT_ADAPTER_is_the_only_product_harness_bridge() -> None:
    imports = _imports(CODING_ADAPTER)
    assert not _imports_prefix(imports, "loushang.appservice")
    assert _imports_prefix(imports, "loushang.apphost")
    control_imports = _imports(Path("src/loushang/apphost/integrations/session_control.py"))
    assert "loushang.appserver.resume_model" in control_imports
    assert "loushang.harness.events" in control_imports
    assert "loushang.harness.session" in control_imports
    for forbidden in (
        "loushang.hosting",
        "loushang.harness.session.facade",
        "loushang.harness.session.runtime",
    ):
        assert not _imports_prefix(imports, forbidden)
    consumers = {
        path
        for path in Path("src/loushang").rglob("*.py")
        if not path.is_relative_to(APPSERVICE)
        and _imports_prefix(_imports(path), "loushang.appservice")
    }
    canonical_catalog = Path("src/loushang/apphost/integrations/_canonical_transcript_catalog.py")
    # A179's optional shared attempt retains the original Product instance.
    # Admit this consumer without requiring the optional module to exist.
    optional_shared = {
        Path("src/loushang/apphost/integrations/_continuity_preparation.py"),
        # The existing installed foreground factory binds AppService options.
        Path("src/loushang/apphost/integrations/_foreground_application.py"),
        # AppHost now provides the inherited Hosted Resume activation entry.
        Path("src/loushang/coding/hosted/resume.py"),
    }
    assert consumers - optional_shared == {
        Path("src/loushang/apphost/application.py"),
        Path("src/loushang/apphost/continuity.py"),
        Path("src/loushang/apphost/foreground.py"),
        Path("src/loushang/apphost/integrations/session_control.py"),
        Path("src/loushang/apphost/integrations/_session_projection.py"),
        Path("src/loushang/apphost/integrations/_foreground_launch.py"),
        Path("src/loushang/apphost/integrations/_coding_launch.py"),
        canonical_catalog,
        Path('src/loushang/coding/hosted/application.py'),
        Path('src/loushang/coding/hosted/continuity.py'),
        Path('src/loushang/coding/hosted/bootstrap.py'),
        Path('src/loushang/coding/hosted/execution.py'),
        Path("src/loushang/apphost/integrations/_session_commands.py"),
        # COD-KD-HMW-001: original guard/registry, no second execution owner.
        Path('src/loushang/coding/hosted/method.py'),
        Path('src/loushang/coding/hosted/goal.py'),
        Path("src/loushang/apphost/managed/bootstrap.py"),
        Path("src/loushang/apphost/managed/mux_creation.py"),
        Path("src/loushang/apphost/managed/mux_management.py"),
        Path("src/loushang/apphost/managed/mux_probe.py"),
        Path('src/loushang/coding/hosted/managed/local.py'),
        Path("src/loushang/apphost/local_application.py"),
        Path('src/loushang/coding/hosted/managed/bootstrap.py'),
    }
    assert {name for name in _imports(Path("src/loushang/apphost/managed/mux_probe.py"))
            if name.startswith("loushang.appservice")} == {"loushang.appservice.continuity"}
    catalog_ports = {
        name for name in _imports(canonical_catalog)
        if name.startswith("loushang.appservice")
    }
    assert "loushang.appservice.discovery_ports" in catalog_ports
    assert catalog_ports <= {
        "loushang.appservice.discovery_ports",
        "loushang.appservice.managed_mux",
    }
    commands = Path("src/loushang/apphost/integrations/_session_commands.py")
    assert {name for name in _imports(commands) if name.startswith("loushang.appservice")} == {
        "loushang.appservice.execution_guard",
        "loushang.appservice.execution_contract",
    }
    # The new capability is selected by its owner, never discovered by importing
    # a default Product or by altering the legacy Hosted Session port.
    for path in (
        CODING_ADAPTER,
        Path("src/loushang/coding/__init__.py"),
    ):
        assert "hosted_execution" not in _read(path)
    bootstrap = ast.parse(_read(Path('src/loushang/coding/hosted/bootstrap.py')))
    bootstrap_execution_imports = {
        node
        for node in ast.walk(bootstrap)
        if isinstance(node, ast.ImportFrom) and node.module == "loushang.coding.hosted.execution"
    }
    assert len(bootstrap_execution_imports) == 1
    # Stage 1A: managed and ordinary bootstrap select one configuration;
    # the original AppService still owns construction of its Registry.
    request_binding = next(
        node.value for node in bootstrap.body
        if isinstance(node, ast.AnnAssign)
        and ast.unparse(node.target) == "_INSTALLED_FOREGROUND"
    )
    assert isinstance(request_binding, ast.Call)
    assert ast.unparse(request_binding.func) == "_InstalledForegroundPreparation"
    assert any(
        isinstance(node, ast.Assign)
        and [ast.unparse(target) for target in node.targets] == ["_coding_foreground_request"]
        and ast.unparse(node.value) == "_INSTALLED_FOREGROUND.request"
        for node in bootstrap.body
    )
    loader_argument = next(item.value for item in request_binding.keywords
                           if item.arg == "load_default_execution")
    loader = next(node for node in bootstrap.body
                  if isinstance(node, ast.FunctionDef)
                  and node.name == ast.unparse(loader_argument))
    assert bootstrap_execution_imports <= set(ast.walk(loader))
    assert any(isinstance(node, ast.Return)
               and ast.unparse(node.value) == "create_coding_execution_service_binding"
               for node in loader.body)
    foreground = ast.parse(_read(Path("src/loushang/apphost/integrations/_foreground_application.py")))
    preparation = next(
        node for node in foreground.body
        if isinstance(node, ast.ClassDef) and node.name == "_InstalledForegroundPreparation"
    )
    prepare = next(
        node for node in preparation.body
        if isinstance(node, ast.FunctionDef) and node.name == "request"
    )
    factory_calls = [node for node in ast.walk(prepare)
                     if isinstance(node, ast.Call)
                     and ast.unparse(node.func) == "default_execution"]
    assert len(factory_calls) == 1
    assert any(isinstance(node, ast.Assign)
               and isinstance(node.value, ast.IfExp)
               and node.value.body is factory_calls[0]
               and [ast.unparse(target) for target in node.targets] == ["execution"]
               for node in prepare.body)
    request_return = next(node for node in prepare.body
                          if isinstance(node, ast.Return))
    assert isinstance(request_return.value, ast.Call)
    assert ast.unparse(request_return.value.func) == "self.make_request"
    execution = next(item.value for item in request_return.value.keywords if item.arg == "execution")
    assert isinstance(execution, ast.IfExp)
    assert ast.unparse(execution.body) == "execution"
    execution_source = ast.parse(_read(Path('src/loushang/coding/hosted/execution.py')))
    apphost_imports = [node for node in ast.walk(execution_source)
                       if isinstance(node, ast.ImportFrom)
                       and node.module and node.module.startswith("loushang.apphost")]
    assert [(node.module, [alias.name for alias in node.names])
            for node in apphost_imports] == [
        (
            "loushang.apphost.integrations._foreground_application",
            ["_bind_hosted_execution_profile", "_execution_port_selector"],
        ),
        (
            "loushang.apphost.integrations._session_projection",
            ["CodingHostedEventProjectionV1", "CodingHostedSnapshotProjectionV1"],
        ),
        (
            "loushang.apphost.integrations.session_control",
            [
                "CodingHostedSessionBindingV1",
                "CodingHostedSessionV1",
                "_ExecutionSessionServiceAdapter",
                "_ForegroundExecutionPublication",
            ],
        ),
        ("loushang.apphost.integrations.session_control", ["HostedResumeSubjectControl"]),
        ("loushang.apphost.integrations.session_control", ["HostedResumeSubjectScope"]),
        ("loushang.apphost.integrations.session_control", ["_HostedGoalInvocation"]),
        ("loushang.apphost.integrations.session_control", ["_HostedMethodInvocation"]),
        ("loushang.apphost.integrations.session_control", ["_HostedMethodPrompt"]),
        ("loushang.apphost.integrations.session_control", ["_require_current_coding_hosted_resume_subject"]),
        ("loushang.apphost.integrations.session_control", ["current_coding_hosted_resume_subject"]),
        ("loushang.apphost.integrations.session_control", ["current_coding_hosted_resume_submission_id"]),
        ("loushang.apphost.integrations.session_product", ["_owns_execution_projection"]),
    ]
    # The foreground owner may select the optional adapter, but only within
    # its explicit execution branch. Default construction must not import it.
    composition = ast.parse(_read(Path('src/loushang/coding/hosted/application.py')))
    execution_imports = {
        node for node in ast.walk(composition)
        if isinstance(node, ast.ImportFrom) and node.module == "loushang.coding.hosted.execution"
    }
    guarded_imports = {
        imported for node in ast.walk(composition)
        if isinstance(node, ast.If) and ast.unparse(node.test) in {
            "self._execution", "self.managed_selection and self.execution is not None",
        }
        for statement in node.body for imported in ast.walk(statement)
        if isinstance(imported, ast.ImportFrom) and imported.module == "loushang.coding.hosted.execution"
    }
    # AppHost now owns the execution branches and calls these lazy Product loaders.
    loader_imports = {
        imported for node in composition.body
        if isinstance(node, ast.FunctionDef) and node.name in {
            "_load_managed_execution_selector", "_load_execution_publisher",
        }
        for imported in ast.walk(node)
        if isinstance(imported, ast.ImportFrom) and imported.module == "loushang.coding.hosted.execution"
    }
    assert {tuple(alias.name for alias in node.names) for node in execution_imports} == {
        ("_select_coding_execution_port",),
        ("_EXECUTION_PUBLICATION",),
    }
    assert len(execution_imports) == 2
    assert execution_imports == guarded_imports | loader_imports


def test_G11_HOSTED_PROFILE_depends_on_client_contract_not_service_or_product() -> None:
    imports = _package_imports(HARNESSTUI_MUX)
    assert _imports_prefix(imports, "loushang.appserver.client")
    assert _imports_prefix(imports, "loushang.appserver.protocol")
    for forbidden in (
        "loushang.appservice",
        "loushang.apphost",
        "loushang.hosting",
        "loushang.harness",
        "loushang.coding",
    ):
        assert not _imports_prefix(imports, forbidden)


def test_G11_EMBEDDED_OMISSION_preserves_every_installed_current_route() -> None:
    scripts = tomllib.loads(_read(Path("pyproject.toml")))["project"]["scripts"]
    assert scripts["loushang"] == "loushang.coding.cli.__main__:main"
    assert scripts["loushang-tui"] == "loushang.coding.ui.cli:main"
    for path in (
        Path("src/loushang/coding/__init__.py"),
        Path('src/loushang/coding/composition/bootstrap.py'),
        Path("src/loushang/coding/cli/__main__.py"),
        Path("src/loushang/coding/cli/application.py"),
        Path("src/loushang/coding/ui/cli.py"),
        Path("src/loushang/harnesstui/__init__.py"),
        Path("src/loushang/harnesstui/conversation/application_host.py"),
    ):
        source = _read(path)
        assert "appservice_adapter" not in source
        assert "loushang.appservice" not in source
        assert "loushang.harnesstui.mux" not in source


def test_G11_INVENTORY_V4_is_source_backed_and_has_no_installed_hosted_route() -> None:
    inventory = json.loads(_read(INVENTORY))
    assert inventory["inventoryVersion"] == 4
    assert inventory["activation"] == "explicit-in-process-only"
    rows = {row["entrypointId"]: row for row in inventory["entries"]}
    assert set(rows) == {
        "appserver.client",
        "appserver.protocol",
        "appservice.runtime",
        "coding.apphost.canary",
        "coding.appservice-adapter",
        "coding.cli",
        "coding.sdk",
        "coding.tui",
        "harnesstui.embedded",
        "harnesstui.hosted-mux",
    }
    for row in rows.values():
        assert Path(row["source"]).is_file()
    for row_id in (
        "appserver.client",
        "appserver.protocol",
        "appservice.runtime",
        "coding.appservice-adapter",
        "harnesstui.hosted-mux",
    ):
        assert rows[row_id]["packagingBinding"] is None
    assert rows["coding.cli"]["omissionOwner"] == "current"
    assert rows["coding.tui"]["omissionOwner"] == "current"


def test_g11_package_budgets_keep_new_owners_reviewable() -> None:
    groups = {
        "appserver": tuple((APPSERVER / "protocol").glob("*.py"))
        + (APPSERVER / "client.py",),
        "appservice-core": tuple(
            APPSERVICE / name
            for name in ("__init__.py", "client.py", "ports.py", "runtime.py")
        ),
        "appservice-continuity": tuple(APPSERVICE.glob("continuity*.py")),
        "appservice-managed-contract": (APPSERVICE / "managed_mux.py", APPSERVICE / "managed_mux_close.py"),
        "appserver-close-values": (APPSERVER / "managed_mux_close.py",),
        "coding-adapter": (CODING_ADAPTER,),
        "harnesstui-mux": tuple(
            HARNESSTUI_MUX / name for name in
            (
                "__init__.py", "controller.py", "model.py", "profile.py",
                "projection.py", "reducer.py", "_session_commands.py",
            )
        ),
    }
    limits = {
        # G17's independently reviewed optional discovery algebra/codec adds
        # 271 lines to this exact group; all protocol modules still count.
        # See hosted-session-workflow-g17.md, Reviewability Budget Supplement.
        # GUI's attachment-scoped model control adds 121 net lines to the
        # existing protocol/client group (6 client, 6 exports, 49 codec, 60 model).
        # Optional Session reasoning adds 63 lines (2 exports, 31 codec, 30 model).
        # See Optional Session Reasoning in the AppServer architecture overview.
        # Host First adds the managed Workspace operation and profile validation.
        # GUI adds 126 net lines for business choices, Workspace model queries,
        # and history deletion on these same v1 owners (main: 2,360).
        # Read-only Workspace inspection extends the existing response and
        # codec by 20 lines (12 model, 8 codec). See the delivery review.
        # Workspace preview adds 140 net lines of closed request/result values,
        # errors and codec projection. Native file IO remains in AppHost.
        # Unified reasoning adds 9 lines across model and codec.
        # Logical Workspace routing and resource errors add 114 lines.
        # Shared foreground launch admission adds 11 lines of client
        # connection-profile validation in the existing protocol owner (d591c49de).
        "appserver": 2_360 + 126 + 20 + 140 + 9 + 114 + 11,
        # LMUX M0 §60 reviewed ManagedCreate adds 170 net lines for the same
        # state lock/atomic continuity authority; all four core files still count.
        # LMUX M0 §72 keeps close coordination on the same state/continuity
        # owner; reviewed core is 1876 lines, including original core files.
        # Hosted capability routing and attachment-scoped model control share
        # this existing AppService core owner.
        # Optional reasoning adds five lines to confirm the selected level.
        # Host First: typed Workspace port and membership admission on the owner.
        # Managed Workspace open provisions its Mux on the existing owner.
        # Workspace model queries and close/delete ordering add 48 lines
        # across runtime (+33), ports (+11), and the scoped client (+4).
        # Default and explicit Off projection adds two lines to the scoped runtime.
        # Logical Workspace routing adds 66 runtime and 5 port lines.
        "appservice-core": 1_961 + 5 + 54 + 18 + 48 + 2 + 71,
        # LMUX M0 §71 reviewed v3 close history adds 59 net lines to the
        # same continuity schema/recovery boundary; no owner split or activation.
        # LMUX M0 §73 reviewed recovery stays on the original Attempt/lease;
        # complete continuity group 1378 lines, two managed contracts 134.
        "appservice-continuity": 1_400,
        # The named Mux provisioning capability belongs to this contract.
        "appservice-managed-contract": 150 + 8,
        "appserver-close-values": 80,
        # Hosted execution plus redacted, session-local model control remain
        # isolated in the Coding AppService adapter.
        # Optional reasoning adds 28 lines to project and validate Coding levels.
        # Confirmed-model validation, serialized selection and persistence
        # failure handling add 12 lines. Reviewed in the AppServer overview.
        "coding-adapter": 470 + 28 + 12,
        # Stable execution recovery and explicit profile wiring from main.
        # Hosted command completion, invocation, and recovery add 572 lines
        # across the client-only command UI, controller, and model.
        "harnesstui-mux": 688 + 572,
    }
    for name, paths in groups.items():
        lines = sum(len(_read(path).splitlines()) for path in paths)
        assert lines <= limits[name], (name, lines, limits[name])
    # Terminal interaction retains its G16 budget. Launch only binds borrowed
    # ports and standard streams before interaction starts.
    assert {path.name for path in HARNESSTUI_MUX.glob("*.py")} == {
        *(path.name for path in groups["harnesstui-mux"]),
        "shell.py", "terminal.py", "_shell_tasks.py", "_shell_screen.py",
        "session_picker.py", "conversation_binding.py",
        "launch.py",
    }
