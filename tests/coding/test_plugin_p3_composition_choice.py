from __future__ import annotations

import asyncio
import json
import sys
from importlib.metadata import version
from io import StringIO
from types import SimpleNamespace

import pytest

from loushang.ai.model import Capabilities, Model
from loushang.ai.types import TextPart, UserMessage
from loushang.coding.cli import application
from loushang.coding.cli.args import parse_args
from loushang.coding.cli.package_cutover import main as cutover_cli_main
from loushang.coding.composition.bootstrap import (
    create_agent_session,
    create_agent_session_runtime,
    create_services,
    select_cli_composition_plan,
)
from loushang.coding.composition.capability_plugins import (
    CodingCapabilityPluginCompositionError,
)
from loushang.coding.composition.provenance import (
    CODING_COMPOSITION_HEADER_KEY,
    composition_header_metadata,
)
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.coding.control.settings_store import open_coding_workspace_settings
from loushang.coding.package.product_runtime import (
    CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    open_coding_fenced_product_application_owner,
)
from loushang.coding.plugin_manager.preview import CodingCurrentPreviewQuery
from loushang.coding.resources.tool_authority import (
    CODING_ARCH_EXACT_OWNER_TOOL_NAMES,
    CODING_LSP_EXACT_OWNER_TOOL_NAMES,
)
from loushang.coding.session.manager import SessionManager
from loushang.harness.cli import plugin_preview
from loushang.harness.config.agent import (
    ControlConfig,
    PermissionSettings,
    SettingsManager,
)
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.plugin_management import (
    PluginDesiredStateMutationV1,
    PluginManagementCommandV1,
)
from loushang.harness.session.composition_evidence import (
    CODING_COMPOSITION_STARTUP_EVIDENCE,
    read_coding_composition_provenance,
)
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry
from loushang.harness.transcript.types import ExtensionData


@pytest.mark.parametrize(
    ("explicit", "capabilities", "expected"),
    [
        ("coding-minimal", {"coding.arch": "always"}, "coding-minimal"),
        ("coding-standard", {"coding.arch": "always"}, "coding-standard"),
        ("coding-architecture", {}, "coding-architecture"),
        (None, {"coding.arch": "disabled"}, "coding-architecture"),
        (None, {}, "coding-standard"),
    ],
)
def test_cli_composition_choice_precedence(
    explicit: str | None, capabilities: dict[str, str], expected: str
) -> None:
    assert select_cli_composition_plan(explicit, capabilities) is resolve_coding_composition_set(expected)


def test_cli_exposes_new_session_choice_separately_from_preview_only_choice() -> None:
    default = parse_args([])
    selected = parse_args(["--composition-set", "coding-minimal"])
    preview = parse_args(
        [
            "--preview-current-plugins",
            "--preview-composition-set",
            "coding-architecture",
        ]
    )

    assert default.composition_set is None
    assert default.preview_composition_set is None
    assert selected.composition_set == "coding-minimal"
    assert selected.preview_composition_set is None
    assert preview.composition_set is None
    assert preview.preview_composition_set == "coding-architecture"


def test_cli_composition_choice_rejects_unknown_set() -> None:
    with pytest.raises(ValueError, match="Unsupported Coding composition set"):
        select_cli_composition_plan("user-profile", {})


def test_materialized_direct_session_pins_composition_before_header(tmp_path) -> None:
    async def journey() -> None:
        manager = await SessionManager.new_with_composition(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            composition_set="coding-standard",
            defer_materialization=False,
        )
        try:
            assert manager.is_persisted()
            assert CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(manager.get_header().metadata, resolve=resolve_coding_composition_set) is (
                resolve_coding_composition_set("coding-standard")
            )
            assert manager.bind_new_composition_plan(
                resolve_coding_composition_set("coding-standard")
            ) is resolve_coding_composition_set("coding-standard")
        finally:
            await manager.dispose_runtime_profile()

    asyncio.run(journey())


@pytest.mark.parametrize(
    ("extra", "expected"),
    [
        (["--composition-set", "coding-minimal"], "coding-minimal"),
        ([], "coding-architecture"),
    ],
)
def test_preview_uses_start_precedence_and_separates_requested_plan(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
    extra: list[str],
    expected: str,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "platform"))

    class Query:
        layout = resolve_coding_plugin_lifecycle_state_layout(tmp_path)

        def configured_capabilities(self) -> dict[str, str]:
            return {"coding.arch": "disabled"}

    monkeypatch.setattr(
        "loushang.coding.plugin_manager.read_sdk.CodingPluginManagementReadClientV1.bind_preview",
        lambda _client: Query(),
    )
    monkeypatch.setattr(
        plugin_preview,
        "project_plugin_current_preview",
        lambda _query, request: {
            "compositionSetId": request.composition_set_id,
            "compiledPluginIds": [],
            "scopeId": request.scope_id,
        },
    )
    out, err = StringIO(), StringIO()
    result = asyncio.run(
        application.run_cli(
            ["--preview-current-plugins", *extra], cwd=tmp_path, stdin=StringIO(), stdout=out, stderr=err,
        )
    )

    assert result == 0, err.getvalue()
    document = json.loads(out.getvalue())
    assert document["scopeId"] == Query.layout.scope_id
    assert document["compositionSetId"] == expected
    assert document["requestedComposition"]["setId"] == expected
    assert document["requestedComposition"]["planFingerprint"] == (
        resolve_coding_composition_set(expected).fingerprint
    )
    assert document["compiledPluginIds"] == []


def test_startup_and_preview_use_the_current_workspace_settings_paths(
    tmp_path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    shared = tmp_path / "shared.json"
    project = tmp_path / "project.json"
    shared.write_text('{"capabilities":{"coding.arch":"always","coding.lsp":"disabled"}}')
    project.write_text('{"capabilities":{"coding.arch":"on_demand"}}')
    monkeypatch.setattr(
        "loushang.coding.control.settings_store.default_global_settings_path", lambda: shared,
    )
    monkeypatch.setattr(
        "loushang.coding.control.settings_store.default_project_settings_path", lambda _: project,
    )
    query = CodingCurrentPreviewQuery(tmp_path, resolve_coding_plugin_lifecycle_state_layout(tmp_path))
    monkeypatch.setattr(CodingCurrentPreviewQuery, "_preview_is_fenced", staticmethod(lambda _: True))
    expected = {"coding.arch": "on_demand", "coding.lsp": "disabled"}
    assert open_coding_workspace_settings(tmp_path).get_settings().capabilities == expected
    assert query.configured_capabilities() == expected


def test_preview_rejects_settings_drift_before_publishing(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "platform"))

    class Query:
        layout = resolve_coding_plugin_lifecycle_state_layout(tmp_path)
        reads = 0

        def configured_capabilities(self) -> dict[str, str]:
            self.reads += 1
            return {} if self.reads == 1 else {"coding.arch": "disabled"}

    monkeypatch.setattr(
        "loushang.coding.plugin_manager.read_sdk.CodingPluginManagementReadClientV1.bind_preview",
        lambda _client: Query(),
    )
    monkeypatch.setattr(
        plugin_preview,
        "project_plugin_current_preview",
        lambda _query, _request: {"compiledPluginIds": []},
    )
    out, err = StringIO(), StringIO()
    result = asyncio.run(
        application.run_cli(
            ["--preview-current-plugins"], cwd=tmp_path, stdin=StringIO(), stdout=out, stderr=err,
        )
    )
    assert result == 1
    assert out.getvalue() == ""
    assert "plugin_preview_settings_stale" in err.getvalue()


@pytest.mark.parametrize(
    "set_id", ["coding-minimal", "coding-standard", "coding-architecture"]
)
def test_session_header_pins_canonical_composition_plan(set_id: str) -> None:
    plan = resolve_coding_composition_set(set_id)
    metadata = composition_header_metadata(plan)

    assert CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(metadata, resolve=resolve_coding_composition_set) is plan
    metadata[CODING_COMPOSITION_HEADER_KEY]["planFingerprint"] = "0" * 64
    with pytest.raises(ValueError, match="plan has changed"):
        CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(metadata, resolve=resolve_coding_composition_set)
    with pytest.raises(ValueError, match="malformed"):
        CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan({CODING_COMPOSITION_HEADER_KEY: None}, resolve=resolve_coding_composition_set)


def test_historical_composition_provenance_decodes_without_current_registry() -> None:
    historical = {
        CODING_COMPOSITION_HEADER_KEY: {
            "version": 1,
            "setId": "retired-coding-set",
            "planFingerprint": "a" * 64,
        }
    }

    evidence = read_coding_composition_provenance(historical)
    assert evidence is not None
    assert evidence.set_id == "retired-coding-set"
    assert evidence.plan_fingerprint == "a" * 64
    with pytest.raises(ValueError):
        CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(historical, resolve=resolve_coding_composition_set)


def test_historical_composition_provenance_preserves_legacy_and_rejects_bad_shape() -> None:
    assert read_coding_composition_provenance({}) is None
    with pytest.raises(ValueError, match="identity is invalid"):
        read_coding_composition_provenance({
            CODING_COMPOSITION_HEADER_KEY: {
                "version": 1,
                "setId": "retired-coding-set",
                "planFingerprint": "not-a-digest",
            }
        })


def test_fork_preserves_historical_composition_without_current_registry(
    tmp_path,
) -> None:
    historical = {
        "version": 1,
        "setId": "retired-coding-set",
        "planFingerprint": "a" * 64,
    }

    async def journey() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path,
            cwd=str(tmp_path),
            additional_header_metadata={CODING_COMPOSITION_HEADER_KEY: historical},
            defer_materialization=False,
        )
        try:
            leaf = await manager.append_custom_entry("test.marker", {"value": 1})
            forked = await manager.fork(leaf)
            try:
                assert forked.get_header().metadata[CODING_COMPOSITION_HEADER_KEY] == (
                    historical
                )
            finally:
                await forked.dispose_runtime_profile()
        finally:
            await manager.dispose_runtime_profile()

    asyncio.run(journey())


def test_new_session_persists_choice_and_resume_refuses_an_explicit_switch(
    standalone_workspace, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(standalone_workspace / "home"))
    workspace = standalone_workspace / "workspace"
    workspace.mkdir()
    session_dir = standalone_workspace / "home" / "data" / "sessions"

    async def journey() -> None:
        created_runtime = create_agent_session_runtime(
            session_dir=session_dir, composition_set="coding-minimal"
        )
        try:
            session = await created_runtime.create_session(cwd=str(workspace))
            assert CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(
                session.session_manager.get_header().metadata,
                resolve=resolve_coding_composition_set,
            ) is resolve_coding_composition_set("coding-minimal")
            startup = CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(session.session_manager.get_entries(), resolve=resolve_coding_composition_set)
            assert startup is not None
            assert startup["setId"] == "coding-minimal"
            assert startup["planFingerprint"] == (
                resolve_coding_composition_set("coding-minimal").fingerprint
            )
            assert session._get_builtin_session_info()["coding_composition"] == {
                "set_id": "coding-minimal",
                "plan_fingerprint": startup["planFingerprint"],
                "startup": startup,
            }
            await session.session_manager.append_message(
                UserMessage(
                    role="user",
                    content=[TextPart(type="text", text="p3-regression")],
                    timestamp=0.0,
                )
            )
            session_file = session.get_session_file()
            assert session_file is not None and session_file.is_file()
            forked = await session.session_manager.fork(
                session.session_manager.get_leaf_id() or ""
            )
            try:
                assert CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(forked.get_header().metadata, resolve=resolve_coding_composition_set) is (
                    resolve_coding_composition_set("coding-minimal")
                )
                assert CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(forked.get_entries(), resolve=resolve_coding_composition_set) == startup
                fork_file = forked.get_session_file()
                assert fork_file is not None and fork_file.is_file()
            finally:
                await forked.dispose_runtime_profile()
            reopened_fork = await SessionManager.load(fork_file)
            try:
                assert CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(reopened_fork.get_header().metadata, resolve=resolve_coding_composition_set) is (
                    resolve_coding_composition_set("coding-minimal")
                )
                assert (
                    CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(reopened_fork.get_entries(), resolve=resolve_coding_composition_set) == startup
                )
            finally:
                await reopened_fork.dispose_runtime_profile()
        finally:
            await created_runtime.dispose_session_runtime()

        resumed_runtime = create_agent_session_runtime(session_dir=session_dir)
        try:
            resumed = await resumed_runtime.restore_session(session_file)
            assert CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(
                resumed.session_manager.get_header().metadata,
                resolve=resolve_coding_composition_set,
            ) is resolve_coding_composition_set("coding-minimal")
            assert (
                CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(resumed.session_manager.get_entries(), resolve=resolve_coding_composition_set)
                == startup
            )
        finally:
            await resumed_runtime.dispose_session_runtime()

        switched_runtime = create_agent_session_runtime(
            session_dir=session_dir, composition_set="coding-architecture"
        )
        try:
            with pytest.raises(
                ValueError,
                match="pinned to coding-minimal; requested coding-architecture",
            ):
                await switched_runtime.restore_session(session_file)
        finally:
            await switched_runtime.dispose_session_runtime()

    asyncio.run(journey())


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="fenced Product route")
def test_resume_uses_current_model_permissions_and_resources_after_workspace_change(
    standalone_workspace,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(standalone_workspace / "home"))
    workspace = standalone_workspace / "workspace"
    workspace.mkdir()
    agents = workspace / "AGENTS.md"
    agents.write_text("Initial workspace instructions.\n", encoding="utf-8")
    skill = workspace / ".agents" / "skills" / "review" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(
        "---\nname: review\ndescription: Review code\n---\nReview carefully.\n",
        encoding="utf-8",
    )
    assert cutover_cli_main(["--workspace", str(workspace)]) == 0
    capsys.readouterr()
    session_dir = standalone_workspace / "session-domain" / "sessions"

    def model(model_id: str) -> Model:
        return Model(
            id=model_id,
            name=model_id,
            provider="test",
            endpoint="test",
            capabilities=Capabilities(context_window=128_000, max_tokens=4_096),
        )

    async def journey() -> None:
        initial_settings = SettingsManager(
            ControlConfig(permissions=PermissionSettings(profile="standard"))
        )
        initial = create_agent_session_runtime(
            session_dir=session_dir,
            model=model("model-before"),
            services=create_services(settings_manager=initial_settings),
        )
        try:
            session = await initial.create_session(cwd=str(workspace))
            await session.prepare_model_call_runtime()
            await session.session_manager.append_message(
                UserMessage(role="user", content="before", timestamp=0.0)
            )
            session_file = session.get_session_file()
            assert session_file is not None
        finally:
            await initial.dispose_session_runtime()

        agents.write_text("Updated workspace instructions.\n", encoding="utf-8")
        skill.write_text(
            "---\nname: review\ndescription: Updated review\n---\nUse new rules.\n",
            encoding="utf-8",
        )
        changed_settings = SettingsManager(
            ControlConfig(
                permissions=PermissionSettings(profile="cautious"),
                disabled_skills=("review",),
            )
        )
        resumed_runtime = create_agent_session_runtime(
            session_dir=session_dir,
            model=model("model-after"),
            services=create_services(settings_manager=changed_settings),
        )
        try:
            resumed = await resumed_runtime.restore_session(session_file)
            before_prepare = session_file.read_bytes()
            assert resumed.agent.model.id == "model-after"
            assert changed_settings.get_permission_profile_id() == "cautious"
            await resumed.prepare_model_call_runtime()
            assert session_file.read_bytes() == before_prepare
            skills = resumed._skill_catalog_consumer
            assert skills is not None
            assert "review" not in {
                item.name for item in skills.list_effective_skills()
            }
            await resumed.session_manager.append_message(
                UserMessage(role="user", content="after", timestamp=1.0)
            )
            assert resumed.session_manager.get_leaf_entry().payload.content == "after"
        finally:
            await resumed_runtime.dispose_session_runtime()

    asyncio.run(journey())


def test_direct_session_api_seals_choice_before_first_persisted_input(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()

    async def journey() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(workspace), persist=True
        )
        session = create_agent_session(
            session_manager=manager, composition_set="coding-minimal"
        )
        assert CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(manager.get_header().metadata, resolve=resolve_coding_composition_set) is (
            resolve_coding_composition_set("coding-minimal")
        )
        with pytest.raises(ValueError, match="startup is not prepared"):
            await manager.append_message(
                UserMessage(
                    role="user",
                    content=[TextPart(type="text", text="too-early")],
                    timestamp=0.0,
                )
            )
        await session.prepare_model_call_runtime()
        await manager.append_message(
            UserMessage(
                role="user",
                content=[TextPart(type="text", text="direct-p3")],
                timestamp=0.0,
            )
        )
        session_file = manager.get_session_file()
        assert session_file is not None and session_file.is_file()
        await session.dispose()
        restored = await SessionManager.load(session_file)
        resumed_session = create_agent_session(session_manager=restored)
        assert CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(restored.get_header().metadata, resolve=resolve_coding_composition_set) is (
            resolve_coding_composition_set("coding-minimal")
        )
        await resumed_session.dispose()

    asyncio.run(journey())


def test_sealed_legacy_transcript_without_provenance_refuses_reinterpretation(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()

    async def journey() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(workspace), persist=True
        )
        await manager.append_message(
            UserMessage(
                role="user",
                content=[TextPart(type="text", text="legacy-p3")],
                timestamp=0.0,
            )
        )
        with pytest.raises(ValueError, match="no proven composition choice"):
            create_agent_session(
                session_manager=manager, composition_set="coding-architecture"
            )
        before = tuple((tmp_path / "sessions").glob("*.jsonl"))
        assert len(before) == 1
        original = before[0].read_bytes()
        forked = await manager.fork(manager.get_leaf_id() or "")
        assert CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(forked.get_header().metadata, resolve=resolve_coding_composition_set) is None
        after_fork = tuple((tmp_path / "sessions").glob("*.jsonl"))
        assert len(after_fork) == 2
        assert before[0].read_bytes() == original
        with pytest.raises(ValueError, match="no proven composition choice"):
            create_agent_session(
                session_manager=forked, composition_set="coding-architecture"
            )
        assert tuple((tmp_path / "sessions").glob("*.jsonl")) == after_fork
        await forked.dispose_runtime_profile()
        await manager.dispose_runtime_profile()

    asyncio.run(journey())


@pytest.mark.parametrize(
    "mutation",
    [
        lambda value: value.update(version=True),
        lambda value: value.update(ownerGenerations="forged"),
        lambda value: value.update(secret="unreviewed"),
        lambda value: value.update(catalogSelectionFingerprint="invalid"),
    ],
)
def test_startup_receipt_rejects_malformed_or_extra_evidence(mutation) -> None:
    record = {
        "version": 1,
        "setId": "coding-minimal",
        "planFingerprint": resolve_coding_composition_set("coding-minimal").fingerprint,
        "productPolicyRevision": None,
        "catalogSelectionFingerprint": None,
        "selectedRevisions": [],
        "ownerGenerations": [],
    }
    mutation(record)
    entry = SimpleNamespace(
        payload=ExtensionData(
            extension_type="coding.composition-startup/v1", data=record
        )
    )
    with pytest.raises(ValueError, match="startup"):
        CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt([entry], resolve=resolve_coding_composition_set)


def test_historical_startup_receipt_decodes_without_current_registry() -> None:
    record = {
        "version": 1,
        "setId": "retired-coding-set",
        "planFingerprint": "b" * 64,
        "productPolicyRevision": None,
        "catalogSelectionFingerprint": None,
        "selectedRevisions": [],
        "ownerGenerations": [],
    }
    entry = SimpleNamespace(
        payload=ExtensionData(
            extension_type="coding.composition-startup/v1", data=record
        )
    )

    decoded = CODING_COMPOSITION_STARTUP_EVIDENCE.read_receipt([entry])
    assert decoded == record
    assert decoded is not record
    with pytest.raises(ValueError, match="startup set is unknown"):
        CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt([entry], resolve=resolve_coding_composition_set)


def test_current_composition_receipt_observes_owners_without_reading_or_writing_history(
    tmp_path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()

    async def journey():
        manager = await SessionManager.new_with_composition(
            session_dir=tmp_path / "sessions", cwd=str(workspace), persist=True,
            composition_set="coding-minimal", defer_materialization=False,
        )
        session = create_agent_session(session_manager=manager, composition_set="coding-minimal")
        try:
            await session.prepare_model_call_runtime()
            expected = CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(manager.get_entries(), resolve=resolve_coding_composition_set)
            assert expected is not None
            path = manager.session_file
            assert path is not None
            before = path.read_bytes()
            manager._resume_runtime_publication_pending = True

            def forbidden(*args, **kwargs):
                pytest.fail("current receipt construction accessed historical or executable state")

            with monkeypatch.context() as patch:
                patch.setattr(manager, "get_header", forbidden)
                patch.setattr(manager, "get_entries", forbidden)
                patch.setattr(manager, "append_custom_entry", forbidden)
                patch.setattr(session, "prepare_model_call_runtime", forbidden)
                receipt = session._build_resume_composition_receipt()
                assert receipt == expected
                receipt["ownerGenerations"].append({"unexpected": "caller mutation"})
                assert session._build_resume_composition_receipt() == expected
            assert path.read_bytes() == before
            assert manager.resume_runtime_publication_pending
            assert not session.execution_available
        finally:
            await session.dispose()

    asyncio.run(journey())


def test_concurrent_prepare_writes_only_one_startup_receipt(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()

    async def journey() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(workspace), persist=True
        )
        session = create_agent_session(
            session_manager=manager, composition_set="coding-minimal"
        )
        original = manager.append_custom_entry
        entered = asyncio.Event()
        release = asyncio.Event()

        async def delayed_append(custom_type: str, data: object | None = None) -> str:
            entered.set()
            await release.wait()
            return await original(custom_type, data)

        monkeypatch.setattr(manager, "append_custom_entry", delayed_append)
        first = asyncio.create_task(session.prepare_model_call_runtime())
        await entered.wait()
        second = asyncio.create_task(session.prepare_model_call_runtime())
        await asyncio.sleep(0)
        release.set()
        await asyncio.gather(first, second)
        assert (
            len(
                [
                    entry
                    for entry in manager.get_entries()
                    if isinstance(entry.payload, ExtensionData)
                    and entry.payload.extension_type == "coding.composition-startup/v1"
                ]
            )
            == 1
        )
        await session.dispose()

    asyncio.run(journey())


def test_schema_valid_foreign_startup_cannot_unlock_user_input(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()

    async def journey() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(workspace), persist=True
        )
        session = create_agent_session(
            session_manager=manager, composition_set="coding-minimal"
        )
        foreign = resolve_coding_composition_set("coding-standard")
        await manager.append_custom_entry(
            "coding.composition-startup/v1",
            {
                "version": 1,
                "setId": foreign.set_id,
                "planFingerprint": foreign.fingerprint,
                "productPolicyRevision": None,
                "catalogSelectionFingerprint": None,
                "selectedRevisions": [],
                "ownerGenerations": [],
            },
        )
        with pytest.raises(ValueError, match="differs from its header"):
            manager.mark_composition_startup_prepared()
        with pytest.raises(ValueError, match="startup is not prepared"):
            await manager.append_message(
                UserMessage(
                    role="user",
                    content=[TextPart(type="text", text="must not commit")],
                    timestamp=0.0,
                )
            )
        await session.dispose()

    asyncio.run(journey())


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="fenced Product route")
@pytest.mark.parametrize(
    ("set_id", "capabilities", "expected_plugins"),
    [
        ("coding-minimal", {"coding.arch": "always"}, set()),
        (
            "coding-standard",
            {"coding.lsp": "always"},
            {"coding.base", "coding.lsp.default"},
        ),
        (
            "coding-architecture",
            {"coding.lsp": "always", "coding.arch": "always"},
            {"coding.base", "coding.lsp.default", "coding.arch.default"},
        ),
        (
            "coding-architecture",
            {"coding.lsp": "disabled", "coding.arch": "disabled"},
            {"coding.base"},
        ),
    ],
)
def test_fenced_product_startup_records_effective_selection(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    set_id: str,
    capabilities: dict[str, str],
    expected_plugins: set[str],
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    # Fix the project-native Resource root independently of ancestor guidance.
    (workspace / "AGENTS.md").write_text("Test project guidance\n", encoding="utf-8")
    skill_root = workspace / ".agents" / "skills" / "review"
    skill_root.mkdir(parents=True)
    (skill_root / "SKILL.md").write_text(
        "---\nname: review\ndescription: Review code\n---\nReview carefully.\n",
        encoding="utf-8",
    )
    assert cutover_cli_main(["--workspace", str(workspace)]) == 0
    capsys.readouterr()

    async def journey() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(workspace), persist=True
        )
        session = create_agent_session(
            session_manager=manager,
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities=capabilities)
                )
            ),
            composition_set=set_id,
        )
        try:
            await session.prepare_model_call_runtime()
            record = CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(manager.get_entries(), resolve=resolve_coding_composition_set)
            assert record is not None
            assert record["setId"] == set_id
            assert isinstance(record["catalogSelectionFingerprint"], str)
            assert {item["pluginId"] for item in record["selectedRevisions"]} == (
                expected_plugins
            )
            tools = {item.name for item in session.get_all_tools()}
            assert ({"bash", "read"} <= tools) == ("coding.base" in expected_plugins)
            assert (set(CODING_LSP_EXACT_OWNER_TOOL_NAMES) <= tools) == (
                "coding.lsp.default" in expected_plugins
            )
            assert (set(CODING_ARCH_EXACT_OWNER_TOOL_NAMES) <= tools) == (
                "coding.arch.default" in expected_plugins
            )
            skills = session._skill_catalog_consumer
            assert skills is not None
            assert "review" in {item.name for item in skills.list_effective_skills()}
            command = await session.execute_command_async("session", "")
            if "coding.base" in expected_plugins:
                assert command is not None
                assert (
                    command.result["session"]["coding_composition"]["startup"] == record
                )
            else:
                assert command is None
            await manager.append_message(
                UserMessage(
                    role="user",
                    content=[TextPart(type="text", text="p3 product resume")],
                    timestamp=0.0,
                )
            )
        finally:
            await session.dispose()

        if set_id == "coding-standard":
            session_file = manager.get_session_file()
            assert session_file is not None
            restored = await SessionManager.load(session_file)
            same = create_agent_session(
                session_manager=restored,
                services=create_services(
                    settings_manager=SettingsManager(
                        ControlConfig(capabilities=capabilities)
                    )
                ),
            )
            try:
                await same.prepare_model_call_runtime()
                assert CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(restored.get_entries(), resolve=resolve_coding_composition_set) == record
            finally:
                await same.dispose()

            changed = await SessionManager.load(session_file)
            changed_session = create_agent_session(
                session_manager=changed,
                services=create_services(
                    settings_manager=SettingsManager(
                        ControlConfig(
                            capabilities={"coding.lsp": "disabled"},
                            disabled_skills=("review",),
                        )
                    )
                ),
            )
            try:
                before = session_file.read_bytes()
                await changed_session.prepare_model_call_runtime()
                assert session_file.read_bytes() == before
                assert (
                    CODING_COMPOSITION_STARTUP_EVIDENCE.read_receipt(changed.get_entries())
                    == record
                )
                assert not (
                    set(CODING_LSP_EXACT_OWNER_TOOL_NAMES)
                    & {item.name for item in changed_session.get_all_tools()}
                )
            finally:
                await changed_session.dispose()

    asyncio.run(journey())


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="fenced Product route")
def test_cli_builder_starts_explicit_minimal_and_inferred_architecture(
    standalone_workspace,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(standalone_workspace / "home"))
    workspace = standalone_workspace / "workspace"
    workspace.mkdir()
    assert cutover_cli_main(["--workspace", str(workspace)]) == 0
    capsys.readouterr()
    services = create_services(
        settings_manager=SettingsManager(
            ControlConfig(capabilities={"coding.arch": "disabled"})
        )
    )

    async def journey() -> None:
        for extra, expected in (
            (["--composition-set", "coding-minimal"], "coding-minimal"),
            ([], "coding-architecture"),
        ):
            session_parent = standalone_workspace / "home" / "data" / expected
            session_dir = session_parent / "sessions"
            for directory in (
                standalone_workspace / "home",
                standalone_workspace / "home" / "data",
                session_parent,
                session_dir,
            ):
                directory.mkdir(exist_ok=True, mode=0o700)
                directory.chmod(0o700)
            runtime = application.default_runtime_builder(
                args=parse_args(extra),
                cwd=workspace,
                session_dir=session_dir,
                services=services,
                tool_registry=WorkspaceToolRegistry(),
            )
            try:
                session = await runtime.create_session(cwd=str(workspace))
                assert CODING_COMPOSITION_STARTUP_EVIDENCE.resolve_pinned_plan(
                    session.session_manager.get_header().metadata,
                    resolve=resolve_coding_composition_set,
                ) is resolve_coding_composition_set(expected)
                startup = CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(
                    session.session_manager.get_entries(),
                    resolve=resolve_coding_composition_set,
                )
                assert startup is not None
                assert startup["setId"] == expected
            finally:
                await runtime.dispose_session_runtime()

        drift_parent = standalone_workspace / "home" / "data" / "drift"
        drift_dir = drift_parent / "sessions"
        drift_parent.mkdir(mode=0o700)
        drift_dir.mkdir(mode=0o700)
        drift_services = create_services(
            settings_manager=SettingsManager(ControlConfig())
        )
        runtime = application.default_runtime_builder(
            args=parse_args([]),
            cwd=workspace,
            session_dir=drift_dir,
            services=drift_services,
            tool_registry=WorkspaceToolRegistry(),
        )
        try:
            drift_services.settings_manager.update_settings(
                scope="session", capabilities={"coding.arch": "disabled"}
            )
            with pytest.raises(
                ValueError, match="settings changed before Session startup"
            ):
                await runtime.create_session(cwd=str(workspace))
            assert not list(drift_dir.glob("*.jsonl"))
        finally:
            await runtime.dispose_session_runtime()

    asyncio.run(journey())


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="fenced Product route")
def test_disabled_base_keeps_capability_and_catalog_evidence_exact(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    # Fix the project-native Resource root independently of ancestor guidance.
    (workspace / "AGENTS.md").write_text("Test project guidance\n", encoding="utf-8")
    skill_root = workspace / ".agents" / "skills" / "review"
    skill_root.mkdir(parents=True)
    (skill_root / "SKILL.md").write_text(
        "---\nname: review\ndescription: Review code\n---\nReview carefully.\n",
        encoding="utf-8",
    )
    assert cutover_cli_main(["--workspace", str(workspace)]) == 0
    capsys.readouterr()
    owner = open_coding_fenced_product_application_owner(
        resolve_coding_plugin_lifecycle_state_layout(workspace),
        workspace=workspace,
        runtime_version=version("loushang"),
        runtime_protocol_epoch=CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    )
    try:
        product = owner.runtime_owner.product_owner
        inventory = product.desired_state.snapshot()
        base = next(
            item
            for item in inventory.installations
            if item.installation_key.plugin_id == "coding.base"
        )
        changed = product.management.submit(
            PluginManagementCommandV1(
                action="disable",
                mutation=PluginDesiredStateMutationV1(
                    operation_id="p3:disable-base",
                    idempotency_key="p3:disable-base",
                    expected_inventory_revision=inventory.inventory_revision,
                    installation_key=base.installation_key,
                    desired_state="installed_disabled",
                    package_revision=None,
                    actor_id="operator",
                    policy_revision=product.desired_policy_revision,
                ),
            )
        )
        assert changed.result is not None
        assert changed.result.disposition == "succeeded"
    finally:
        owner.close()

    async def journey() -> None:
        for set_id, expected in (
            ("coding-standard", {"coding.lsp.default"}),
            ("coding-architecture", {"coding.lsp.default", "coding.arch.default"}),
        ):
            manager = await SessionManager.new(
                session_dir=tmp_path / set_id, cwd=str(workspace), persist=True
            )
            session = create_agent_session(
                session_manager=manager,
                services=create_services(
                    settings_manager=SettingsManager(
                        ControlConfig(
                            capabilities={
                                "coding.lsp": "always",
                                "coding.arch": "always",
                            }
                        )
                    )
                ),
                composition_set=set_id,
            )
            try:
                await session.prepare_model_call_runtime()
                record = CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(manager.get_entries(), resolve=resolve_coding_composition_set)
                assert record is not None
                assert {
                    item["pluginId"] for item in record["selectedRevisions"]
                } == expected
                assert session._coding_base_product_compilation is None
                assert not {"bash", "read", "write"} & {
                    item.name for item in session.get_all_tools()
                }
                assert set(CODING_LSP_EXACT_OWNER_TOOL_NAMES) <= {
                    item.name for item in session.get_all_tools()
                }
                assert (
                    set(CODING_ARCH_EXACT_OWNER_TOOL_NAMES)
                    <= {item.name for item in session.get_all_tools()}
                ) == (set_id == "coding-architecture")
                skills = session._skill_catalog_consumer
                assert skills is not None
                assert "review" in {
                    item.name for item in skills.list_effective_skills()
                }
            finally:
                await session.dispose()

        manager = await SessionManager.new(
            session_dir=tmp_path / "stale", cwd=str(workspace), persist=True
        )
        stale = create_agent_session(
            session_manager=manager,
            services=create_services(
                settings_manager=SettingsManager(
                    ControlConfig(capabilities={"coding.lsp": "always"})
                )
            ),
            composition_set="coding-standard",
        )
        owner = open_coding_fenced_product_application_owner(
            resolve_coding_plugin_lifecycle_state_layout(workspace),
            workspace=workspace,
            runtime_version=version("loushang"),
            runtime_protocol_epoch=CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
        )
        try:
            product = owner.runtime_owner.product_owner
            inventory = product.desired_state.snapshot()
            lsp = next(
                item
                for item in inventory.installations
                if item.installation_key.plugin_id == "coding.lsp.default"
            )
            changed = product.management.submit(
                PluginManagementCommandV1(
                    action="disable",
                    mutation=PluginDesiredStateMutationV1(
                        operation_id="p3:disable-lsp",
                        idempotency_key="p3:disable-lsp",
                        expected_inventory_revision=inventory.inventory_revision,
                        installation_key=lsp.installation_key,
                        desired_state="installed_disabled",
                        package_revision=None,
                        actor_id="operator",
                        policy_revision=product.desired_policy_revision,
                    ),
                )
            )
            assert changed.result is not None
            assert changed.result.disposition == "succeeded"
            with pytest.raises(
                CodingCapabilityPluginCompositionError,
                match="requires restart",
            ):
                await stale.prepare_model_call_runtime()
            assert CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(manager.get_entries(), resolve=resolve_coding_composition_set) is None
        finally:
            await stale.dispose()
            owner.close()

    asyncio.run(journey())


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="fenced Product route")
def test_resumed_session_rechecks_disabled_base_before_first_prepare(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    assert cutover_cli_main(["--workspace", str(workspace)]) == 0
    capsys.readouterr()

    def change_base(*, action: str, desired_state: str) -> None:
        owner = open_coding_fenced_product_application_owner(
            resolve_coding_plugin_lifecycle_state_layout(workspace),
            workspace=workspace,
            runtime_version=version("loushang"),
            runtime_protocol_epoch=CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
        )
        try:
            product = owner.runtime_owner.product_owner
            inventory = product.desired_state.snapshot()
            base = next(
                item
                for item in inventory.installations
                if item.installation_key.plugin_id == "coding.base"
            )
            changed = product.management.submit(
                PluginManagementCommandV1(
                    action=action,
                    mutation=PluginDesiredStateMutationV1(
                        operation_id=f"p3:resume-base:{action}",
                        idempotency_key=f"p3:resume-base:{action}",
                        expected_inventory_revision=inventory.inventory_revision,
                        installation_key=base.installation_key,
                        desired_state=desired_state,
                        package_revision=None,
                        actor_id="operator",
                        policy_revision=product.desired_policy_revision,
                    ),
                )
            )
            assert changed.result is not None
            assert changed.result.disposition == "succeeded"
        finally:
            owner.close()

    change_base(action="disable", desired_state="installed_disabled")

    async def journey() -> None:
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions", cwd=str(workspace), persist=True
        )
        original = create_agent_session(
            session_manager=manager,
            services=create_services(settings_manager=SettingsManager(ControlConfig())),
            composition_set="coding-standard",
        )
        try:
            await original.prepare_model_call_runtime()
            assert CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(manager.get_entries(), resolve=resolve_coding_composition_set) is not None
            await manager.append_message(
                UserMessage(
                    role="user",
                    content=[TextPart(type="text", text="resume disabled base")],
                    timestamp=0.0,
                )
            )
        finally:
            await original.dispose()

        session_file = manager.get_session_file()
        assert session_file is not None
        restored = await SessionManager.load(session_file)
        resumed = create_agent_session(
            session_manager=restored,
            services=create_services(settings_manager=SettingsManager(ControlConfig())),
        )
        try:
            change_base(action="enable", desired_state="installed_enabled")
            with pytest.raises(
                CodingCapabilityPluginCompositionError,
                match="requires restart",
            ):
                await resumed.prepare_model_call_runtime()
        finally:
            await resumed.dispose()

    asyncio.run(journey())
