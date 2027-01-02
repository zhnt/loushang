"""Opt-in local checks for Session selection and Coding plugin actions."""

import asyncio
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from loushang.coding.interaction.plugin_browser import PluginBrowserContent
from loushang.coding.ui import product_binding
from loushang.harness.cli._plugin_selection import compare_plugins, read_pins
from loushang.harness.plugin_management import PluginPackageRevisionRefV1
from loushang.harness.session.plugin_lifecycle.selection import (
    SessionPluginPins,
    observe_pins,
)
from loushang.harnesstui.conversation.intents import PromptIntent
from loushang.tui import InputEvent, RenderConstraints

PACKAGE = PluginPackageRevisionRefV1("demo", "1", "a" * 64, "b" * 64, "/private/build")


def inventory(*packages, desired="installed_enabled"):
    return {
        "projectionVersion": 1,
        "ownerRevisions": {"desiredState": 2},
        "skew": [],
        "installations": [
            {
                "installationKey": {"pluginId": package.plugin_id},
                "selectedPackageRevision": package.to_dict(),
                "desiredState": desired,
                "convergence": "unknown",
                "unknownDimensions": ["instances"],
                "operations": [],
            }
            for package in packages
        ],
    }


def test_package_identity_and_coverage():
    document = inventory(PACKAGE)
    held = SessionPluginPins((PACKAGE,), True)
    empty = SessionPluginPins((), True)
    assert compare_plugins(document, held)[0].status == "Matched"
    assert compare_plugins(document, empty)[0].status == "Not selected"
    for incomplete in (None, replace(empty, complete=False),
                       replace(empty, excluded_ids=frozenset({"demo"}))):
        assert compare_plugins(document, incomplete)[0].status == "Unknown"
    for candidate in (
        replace(PACKAGE, package_content_digest="c" * 64),
        replace(PACKAGE, dependency_lock_digest="d" * 64),
        replace(PACKAGE, package_source_identity="/private/rebuilt"),
    ):
        row, = compare_plugins(inventory(candidate), held)
        assert row.status == "Update pending" and "private" not in repr(row)
        with pytest.raises(ValueError):
            compare_plugins(document, SessionPluginPins((PACKAGE, candidate), True))
    for state, expected in (("absent", "Removed"), ("installed_disabled", "Disabled")):
        changed = inventory(PACKAGE, desired=state)
        assert compare_plugins(changed, held)[0].status == "Still pinned"
        assert compare_plugins(changed, empty)[0].status == expected
    assert compare_plugins(inventory(), held)[0].status == "Unknown"
    with pytest.raises(ValueError):
        compare_plugins(inventory(PACKAGE, PACKAGE), held)
    for invalid in ("other", "demo /quit", "demo\n"):
        document["installations"][0]["installationKey"]["pluginId"] = invalid
        with pytest.raises(ValueError):
            compare_plugins(document, held)


def test_held_leases_and_deferred_observations():
    base = SimpleNamespace(package_revision=PACKAGE)
    lazy = replace(PACKAGE, plugin_id="lazy")
    generation = SimpleNamespace(assembly=SimpleNamespace(
        management_leases={"lazy": SimpleNamespace(package_revision=lazy)},
    ))
    selected = SimpleNamespace(runtime=None, manifests=tuple)
    args = dict(base_id="demo", base_lease=base, capabilities=None, deferred=True, deferred_id="lazy")
    partial = observe_pins(selected, active_generation=None, **args)
    assert not partial.complete and partial.revisions == (PACKAGE,)
    selected.runtime = object()
    document = inventory(lazy)
    pending = observe_pins(selected, active_generation=None, **args)
    assert pending.complete and compare_plugins(document, pending)[0].status == "Unknown"
    active = observe_pins(selected, active_generation=generation, **args)
    assert compare_plugins(document, active)[0].status == "Matched"
    args.update(capabilities=generation.assembly, deferred=False)
    assert observe_pins(selected, active_generation=None, **args).revisions == (PACKAGE, lazy)
    assert read_pins(SimpleNamespace(observe_plugin_selection=Mock(side_effect=ValueError))) is None


def test_one_snapshot_and_stale_workspace(tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    ports = Mock()
    ports.management_snapshot.return_value = inventory(PACKAGE, replace(PACKAGE, plugin_id="other"))
    monkeypatch.setattr(product_binding, "open_coding_plugin_management_read_client", lambda _: ports)
    observe = Mock(return_value=SessionPluginPins((PACKAGE,), True))
    session = SimpleNamespace(observe_plugin_selection=observe, settings_manager=object())
    present = Mock()
    controller = product_binding.build_coding_ui_controller(
        session=session, plugin_workspace=workspace, present_plugins=present,
    )
    for count, verb in enumerate(("list", "info demo", "manage"), start=1):
        result = asyncio.run(controller.dispatch(PromptIntent("/plugins " + verb)))
        assert not result.error_message, result
        assert len(ports.method_calls) == observe.call_count == count
        kwargs = ports.management_snapshot.call_args.kwargs
        assert kwargs["settings_manager"] is session.settings_manager
        assert kwargs["plugin_ids"] == (("demo",) if verb == "info demo" else ())
    present.assert_called_once()
    rows, check = present.call_args.args
    assert len(rows) == 2
    check()
    workspace.rename(tmp_path / "moved")
    workspace.mkdir()
    with pytest.raises(RuntimeError):
        check()
    intent = PromptIntent("/plugins manage")
    assert asyncio.run(controller.dispatch(replace(intent, images=(object(),)))).error_message
    session.list_commands = lambda: [SimpleNamespace(name="plugins")]
    assert asyncio.run(controller.dispatch(intent)).error_message
    assert len(ports.method_calls) == 3


def test_empty_and_filtered_browser():
    host = Mock()
    check = Mock()
    enter = InputEvent(kind="key", key="enter")
    host.current = PluginBrowserContent((), host, check).view
    host.current.handle_input(enter)
    host.select_command.assert_called_once_with("/plugins install", close_surface=True)
    host.reset_mock()
    rows = compare_plugins(inventory(PACKAGE, replace(PACKAGE, plugin_id="extra")), None)
    view = host.current = PluginBrowserContent(rows, host, check).view
    view.handle_input(InputEvent(kind="text", text="extra"))
    view.handle_input(enter)
    view.handle_input(InputEvent(kind="key", key="left"))
    view.handle_input(enter)
    assert "extra" in view.title
    assert len(view.render(RenderConstraints(width=28, max_height=4)).lines) <= 4
    host.select_command.assert_not_called()
    view.handle_input(enter)
    host.select_command.assert_called_once_with("/plugins info extra", close_surface=True)
