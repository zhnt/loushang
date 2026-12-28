"""Manual offline distribution journeys through the managed pytest runner."""

import asyncio
import os
from unittest.mock import Mock

import pytest

from loushang.coding.ui import product_binding
from loushang.harness.cli._discovery import registry
from loushang.harnesstui.conversation.intents import PromptIntent
from loushang.plugin.authoring.cli.product_check import check_disposable_product
from loushang.plugin.authoring.coding.project import DataProject
from loushang.plugin.authoring.coding.verification import check_project
from tests.coding.test_package_external_data_wheel import _p2_session, _p2_workspace

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX local Product")


def send(controller, text, *, error=False):
    result = asyncio.run(controller.dispatch(PromptIntent("/plugins " + text)))
    message = result.error_message if error else result.status_message
    assert message, result
    return message


def release(root, dist, kind, version, marker, smoke=check_disposable_product):
    source = DataProject(kind, "reviewpack", "review", version).create(root)
    source.write_text(source.read_text() + f"\n{marker}\n")
    report = check_project(root, smoke, dist)
    assert report.output and report.digest, report
    return report.output, report.digest


def use(session, kind):
    async def run():
        await session.prepare_model_call_runtime()
        result = await session._preflight_user_input_async("/skill:review" if kind == "skill" else "/review change")
        return result.loaded_skills[0].content if kind == "skill" else result.text
    return asyncio.run(run())


@pytest.mark.parametrize("kind", ["skill", "prompt"])
def test_team_delivery(tmp_path, monkeypatch, kind):
    world, _, settings = _p2_workspace(tmp_path, monkeypatch)
    dist = tmp_path / "shared wheels"
    wheel, digest = release(tmp_path / "one", dist, kind, "1", "Original body")
    observe = Mock(wraps=registry.read)
    monkeypatch.setattr(registry, "read", observe)
    controller = product_binding.build_coding_ui_controller(session=object(), plugin_workspace=world)
    assert digest in send(controller, f'browse "{dist}"')
    observe.assert_not_called()
    send(controller, f'source-add team "{dist}"')
    body = wheel.read_bytes()
    wheel.write_bytes(b"replacement")
    command = f'apply install "{wheel}" {digest}'
    assert "Recheck" in send(controller, command, error=True)
    assert "No installation" in send(controller, "info reviewpack")
    wheel.write_bytes(body)
    assert "Installed reviewpack 1" in send(controller, command)
    send(controller, "enable reviewpack")
    observe.reset_mock()
    old = _p2_session(world, settings, tmp_path / "old")
    sessions = [old]
    try:
        assert "Original body" in use(old, kind)
        observe.assert_not_called()
        new, second = release(tmp_path / "two", dist, kind, "2", "Replacement body")
        text = send(controller, "check-updates")
        assert second in text and "newer" in text and "matching digest" in text, text
        observe.assert_called_once()
        assert "Updated reviewpack 2" in send(controller, f'apply update "{new}" {second}')
        assert "Original body" in use(old, kind)
        current = _p2_session(world, settings, tmp_path / "current")
        sessions.append(current)
        assert "Replacement body" in use(current, kind)
    finally:
        for session in reversed(sessions):
            asyncio.run(session.dispose())
    observe.assert_called_once()


def test_observation_limits(tmp_path, monkeypatch):
    from loushang.harness.cli._discovery import query

    workspace = tmp_path / "workspace"
    workspace.mkdir()
    first, second = tmp_path / "a", tmp_path / "b"
    for path in (first, second):
        release(tmp_path / ("author" + path.name), path, "prompt", "1", path.name, lambda *_: None)
    (second / "bad.whl").write_bytes(b"bad")
    (first / "nested").mkdir()
    (first / "nested" / "bad.whl").write_bytes(b"bad")
    for key, path in (("first", first), ("alias", first), ("second", second)):
        registry.edit(workspace, key, path, lambda: None)
    inspect = Mock(wraps=product_binding._inspect_wheel)
    read = Mock(return_value={"projectionVersion": 1, "installations": []})
    scan = Mock(wraps=os.scandir)
    with monkeypatch.context() as context:
        context.setattr(query.os, "scandir", scan)
        result = query.browse(registry.read(workspace), inspect, read)
    assert scan.call_count == 2 and inspect.call_count == 3
    read.assert_called_once()
    assert "CONFLICT" in result and "Incomplete" in result and "Alias" in result
    second.rename(tmp_path / "offline")
    assert "Incomplete" in query.browse(registry.read(workspace), inspect, read)
    registry.edit(workspace, "second", None, lambda: None)
    assert "second" not in registry.read(workspace)
    config = workspace / ".loushang/plugin-sources.json"
    for raw in (b'{"schemaVersion":1,"sources":{},"sources":{}}', b"invalid", b"x" * 32769):
        config.write_bytes(raw)
        with pytest.raises(ValueError):
            registry.edit(workspace, "another", first, lambda: None)
        assert config.read_bytes() == raw
    custom = product_binding.build_coding_ui_controller(session=object(), plugin_workspace=workspace, plugin_command=Mock())
    assert "unavailable" in send(custom, "browse .", error=True)


def test_pinned_custody(tmp_path, monkeypatch):
    from hashlib import sha256

    from loushang.harness.package_product._local_source_catalog import (
        _WheelSourceCatalog,
    )
    from tests.coding.test_package_external_data_wheel import (
        _SOURCE_CATALOGS as catalogs,
    )

    _, layout, _ = _p2_workspace(tmp_path, monkeypatch)
    wheel = tmp_path / "demo-1-py3-none-any.whl"
    wheel.write_bytes(b"selected")
    digest = sha256(wheel.read_bytes()).hexdigest()

    def capture(expected):
        return catalogs.capture_inert_posix(
            wheel, layout, catalog=catalogs.data.for_roots, expected_digest=expected,
        )

    publish = _WheelSourceCatalog._publish_controlled

    def replace_after_capture(owner, record, body):
        assert body == b"selected"
        wheel.write_bytes(b"replaced")
        return publish(owner, record, body)

    monkeypatch.setattr(_WheelSourceCatalog, "_publish_controlled", replace_after_capture)
    with pytest.raises((RuntimeError, ValueError), match="digest changed"):
        capture("0" * 64)
    record = capture(digest)
    assert record.original_source == str(wheel) and record.artifact_digest == digest
    with pytest.raises((RuntimeError, ValueError), match="digest changed"):
        capture(digest)
    wheel.write_bytes(b"selected")
    assert capture(digest) == record
