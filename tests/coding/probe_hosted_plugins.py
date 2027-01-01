"""Opt-in 11G checks for session-only discovery. No live model or management client."""

import asyncio
import sys
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from loushang.apphost.integrations._session_commands import (
    HostedSessionCommands,
    history_catalog,
)
from loushang.appserver.execution.model import ExecutionServiceErrorV1
from loushang.appserver.execution.session_commands import (
    SessionCommandInvocationV1,
    SessionCommandResultV1,
)
from loushang.appserver.protocol import AppServiceError, MuxAttachV1
from loushang.coding.hosted.plugin_status import plugin_status
from loushang.harness.commands import CommandDescriptor
from loushang.harness.session.plugin_lifecycle.selection import SessionPluginPins

from .probe_harness_consumers import _private_home
from .probe_plugin_selection import PACKAGE
from .test_hosted_interactive_goal import _chat, _managed


def test_projection_bounds_and_omissions():
    def skill(name, enabled=True):
        return SimpleNamespace(name=name, effective=enabled, model_invocable=False)

    refs = [replace(PACKAGE, plugin_id="a" * 94 + f"{i:02}", plugin_version="v" * 96)
            for i in range(27)]
    refs[0] = replace(PACKAGE, plugin_id="../private")
    refs[1] = replace(PACKAGE, plugin_version="/private")
    session = SimpleNamespace(
        observe_plugin_selection=Mock(return_value=SessionPluginPins(tuple(refs), True)),
        list_skill_statuses=Mock(return_value=[
            skill("../private"), skill("hidden", False), skill("s" * 97),
            *(skill("s" * 96) for _ in range(25)),
        ]),
        get_active_tool_names=lambda: [],
        get_tool_definition=lambda _: None,
    )
    result = SessionCommandResultV1.from_data(plugin_status(session))
    assert "private" not in result.data_json and "hidden" not in result.data_json
    for key in ("skills", "heldPlugins"):
        assert result.data[key]["omitted"] and len(result.data[key]["items"]) == 24
    assert result.data["heldPlugins"]["items"][0]["version"] is None
    assert result.data["skills"]["effectiveCount"] == 27
    session.observe_plugin_selection.assert_called_once_with()
    session.list_skill_statuses.assert_called_once_with()
    session.observe_plugin_selection.return_value = None
    session.list_skill_statuses.return_value = []
    snapshot = plugin_status(session)
    assert snapshot["heldPlugins"] == {"coverage": "unknown"}
    assert snapshot["skills"]["effectiveCount"] == 0


@pytest.mark.skipif(sys.platform != "linux", reason="Managed transcript fixture")
@pytest.mark.parametrize(("arch", "lsp"), [
    ("disabled", "disabled"), ("always", "disabled"), ("disabled", "always"),
    ("always", "always"), ("disabled", "on_demand"),
])
def test_session_observation(standalone_workspace, monkeypatch, arch, lsp):
    _private_home(standalone_workspace, monkeypatch)
    settings = {"capabilities": {"coding.arch": arch, "coding.lsp": lsp}}
    invoke = SessionCommandInvocationV1("plugins")
    change = SessionCommandInvocationV1("plugins", "install example")
    rejected = (AppServiceError, ExecutionServiceErrorV1)

    async def run():
        async with _managed(standalone_workspace, settings_data=settings) as managed:
            app, client, selector, address, hosted, adapter, _ = managed
            commands = hosted._require_session_commands()
            session = hosted._product_binding.control
            port = client.execution_client
            instance = port.service_instance_id
            assert HostedSessionCommands(session)._catalog().lookup("plugins") is None
            assert all(entry.name != "plugins" for entry in history_catalog("/").commands)

            def unexpected(*args, **kwargs):
                pytest.fail("unexpected discovery, activation or completion")

            with monkeypatch.context() as guard:
                for name in ("observe_plugin_selection", "list_skill_statuses",
                             "get_command_argument_completions"):
                    guard.setattr(session, name, unexpected)
                for suffix in ("", " ", " install example"):
                    catalog = await port.session_command_catalog(address, instance, "/plugins" + suffix)
                    entry, = (c for c in catalog.commands if c.name == "plugins")
                    assert entry.read_only and bool(entry.unavailable_reason) == bool(suffix.strip())
                    if suffix:
                        assert not catalog.completions
                with pytest.raises(rejected):
                    await port.read_session_command(address, instance, change)
                for key, request in (("observe", invoke), ("mutate", change)):
                    with pytest.raises(rejected):
                        await port.submit_session_command(address, instance, key, request)
                    with pytest.raises(AppServiceError):
                        await commands.execute(request)

            with monkeypatch.context() as guard:
                for item in (CommandDescriptor("other", "", "extension", aliases=("plugins",)),
                             CommandDescriptor("plugins", "", "builtin")):
                    guard.setattr(session, "list_commands", lambda item=item: [item])
                    assert commands._catalog().lookup("plugins") is item
                    with pytest.raises(AppServiceError):
                        await commands.read(invoke)
            with monkeypatch.context() as guard:
                guard.setattr(session, "observe_plugin_selection", Mock(side_effect=ValueError))
                with pytest.raises(rejected):
                    await port.read_session_command(address, instance, invoke)

            async def observe():
                previous = session.get_active_tool_names()
                with monkeypatch.context() as guard:
                    for name in ("_describe_deferred_tools", "prepare_model_call_runtime",
                                 "_load_effective_skill_body", "observe_plugin_diagnostics"):
                        guard.setattr(session, name, unexpected)
                    data = (await port.read_session_command(address, instance, invoke)).data
                    assert data == (await port.read_session_command(
                        address, instance, SessionCommandInvocationV1("plugins", "  "),
                    )).data
                assert previous == session.get_active_tool_names()
                assert data["workspaceInstallation"] == data["workspaceEnablement"] == "unknown"
                assert data["lspSessionEnabled"] == session.get_lsp_status().enabled
                for section in ("archTools", "lspTools"):
                    for name, facts in data[section].items():
                        assert facts["active"] == (name in previous)
                        assert facts["visible"] == (session.get_tool_definition(name) is not None)
                if lsp == "on_demand":
                    assert session._deferred_tool_slot.state == "dormant"
                    assert data["heldPlugins"]["coverage"] == "partial"
                return data

            cold = await observe()
            assert cold["skills"] == {"coverage": "unknown"}
            assert cold["lspSessionEnabled"] == (lsp == "on_demand")
            assert not adapter.chat_calls
            await _chat(client, address, "publish")
            await hosted._product_binding.wait_for_title()
            warm = await observe()
            assert warm["skills"]["effectiveCount"] == sum(s.effective for s in session.list_skill_statuses())
            assert warm["lspSessionEnabled"] == (lsp != "disabled")
            # Hosted opens coding-standard, even with an Arch mount preference.
            assert warm["archTools"]["inspect_import_graph"] == {"visible": False, "active": False}
            assert all(r["id"] != "coding.arch.default" for r in warm["heldPlugins"]["items"])
            assert warm["lspTools"]["document_outline"]["active"] == (lsp == "always")
            assert any(r["id"] == "coding.base" for r in warm["heldPlugins"]["items"])
            await client.close()
            second = app.open_client_scope()
            try:
                attached = await second.attach_mux(MuxAttachV1(selector))
                renewed = replace(address, attachment_id=attached.attachment_id,
                                  controller_generation=attached.controller_generation)
                with pytest.raises(rejected):
                    await second.execution_client.read_session_command(address, instance, invoke)
                result = await second.execution_client.read_session_command(renewed, instance, invoke)
                assert result.data == warm
            finally:
                await second.close()

    asyncio.run(run())


@pytest.mark.parametrize("lsp", ["disabled", "always"])
def test_explicit_arch_composition(tmp_path, lsp):
    from .arch.test_activation import _create_cli_session

    package = tmp_path / "pkg"
    package.mkdir()
    (package / "__init__.py").write_text("from . import child\n")
    (package / "child.py").write_text("VALUE = 1\n")
    session = _create_cli_session(tmp_path, mode="always", lsp_mode=lsp)
    assembly = session._coding_capability_plugin_assembly
    try:
        snapshot = plugin_status(session)
        assert snapshot["archTools"]["inspect_import_graph"] == {"visible": True, "active": True}
        assert snapshot["lspSessionEnabled"] == (lsp == "always")
        assert snapshot["lspTools"]["inspect_symbol"]["active"] == (lsp == "always")
        tool = next(t for t in session.agent.tools if t.name == "inspect_import_graph")
        for expected in (2, 2, 3):
            if expected == 3:
                (package / "added.py").write_text("from . import child\n")
            result = asyncio.run(tool.execute(
                "inspect", {"root": "pkg", "package_prefix": "pkg", "query": "summary"},
            ))
            assert result.details["nodes"] == expected
            assert plugin_status(session) == snapshot
    finally:
        asyncio.run(session.dispose())
    assert assembly._closed
