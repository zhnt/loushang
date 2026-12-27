"""Opt-in composite archive and Product journeys."""

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from loushang.coding.ui.product_binding import build_coding_ui_controller
from loushang.harness.capabilities.consumer_requirements import ProductCompositionError
from loushang.harness.plugin_authoring._offline_smoke import (
    _latest_message,
    _UseRefusal,
)
from loushang.plugin.authoring.cli.product_check import (
    _observation,
    check_disposable_product,
)
from loushang.plugin.authoring.coding import bundle, verification
from loushang.plugin.authoring.coding.project import DataProject, ProjectError
from tests.coding.probe_distribution import release, send
from tests.coding.test_package_external_data_wheel import _p2_session, _p2_workspace

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX Product")


def project(root, version):
    group = bundle.DocumentGroup.parse({
        "schemaVersion": 2, "version": version, "pluginId": "toolkit",
        "resources": [{"kind": kind, "resourceName": name}
                      for kind in ("skill", "prompt") for name in ("alpha", "beta")],
    })
    group.create(root)
    for item in group.resources:
        path = root / item.member
        path.write_text(path.read_text() + f"\n{item.contribution_id} revision {version}\n")
    return group


def use_all(session, version):
    async def run():
        await session.prepare_model_call_runtime()
        for name in ("alpha", "beta"):
            skill = await session._preflight_user_input_async(f"/skill:{name}")
            assert f"{name}-skill revision {version}" in skill.loaded_skills[0].content
            prompt = await session._preflight_user_input_async(f"/{name} args")
            assert f"{name}-prompt revision {version}" in prompt.text
    asyncio.run(run())


def test_composite(tmp_path, monkeypatch):
    world, _, settings = _p2_workspace(tmp_path, monkeypatch)
    controller = build_coding_ui_controller(session=object(), plugin_workspace=world)
    dist = tmp_path / "dist"
    sessions = []
    try:
        for version, action in (("1", "install"), ("2", "update")):
            root = tmp_path / version
            group = project(root, version)
            with monkeypatch.context() as context:
                metadata = Mock(wraps=verification.read_metadata)
                context.setattr(verification, "read_metadata", metadata)
                compile_once = Mock(wraps=bundle.package)
                inspect = Mock(wraps=verification.inspect_coding_data_wheel)
                context.setattr(bundle, "package", compile_once)
                context.setattr(verification, "inspect_coding_data_wheel", inspect)
                report = verification.check_project(root, check_disposable_product, dist)
                assert report.output and report.proven == 4, report
                compile_once.assert_called_once()
                metadata.assert_called_once_with(root)
                inspect.assert_called_once()
            for cmd in (f"inspect {report.output}", f"browse {dist}"):
                text = send(controller, cmd)
                assert all(item.contribution_id in text for item in group.resources), text
            send(controller, f'apply {action} "{report.output}" {report.digest}')
            if version == "1":
                send(controller, "enable toolkit")
            current = _p2_session(world, settings, tmp_path / f"session{version}")
            sessions.append(current)
            use_all(current, version)
        root = tmp_path / "3"
        group = project(root, "3")
        (root / group.resources[-1].member).write_text("---\nname: mismatched\n---\nWrong")
        bad, _ = group.publish(dist, group.read_source(root))
        send(controller, f"update {bad}", error=True)
        assert "Selected version: 2" in send(controller, "versions toolkit")
        use_all(sessions[0], "1")
        use_all(sessions[1], "2")
        text = send(controller, "rollbacks toolkit")
        target, = [line.removeprefix("/plugins ") for line in text.splitlines() if line.startswith("/plugins rollback ")]
        send(controller, target)
        restored = _p2_session(world, settings, tmp_path / "restored")
        sessions.append(restored)
        use_all(restored, "1")
        use_all(sessions[1], "2")
        other, digest = release(tmp_path / "peer", dist, "prompt", "1", "Peer", lambda *_: None)
        send(controller, f"apply install {other} {digest}")
        send(controller, "enable reviewpack")
        peer = DataProject("prompt", "peer", "alpha", "1")
        peer.create(tmp_path / "conflict")
        wheel = verification.check_project(tmp_path / "conflict", lambda *_: None, dist)
        send(controller, f"apply install {wheel.output} {wheel.digest}")
        send(controller, "enable peer")
        with pytest.raises(ProductCompositionError, match="Multiple admissions claim the same exact owner identity"):
            _p2_session(world, settings, tmp_path / "ambiguous")
    finally:
        for session in reversed(sessions):
            asyncio.run(session.dispose())


def test_negative_proofs(tmp_path):
    root = tmp_path / "author"
    group = project(root, "1")
    body = {"role": "user", "content": "expected"}
    for messages in ([body], [body, dict(body, content="missing")], [body, dict(body, content="expected /alpha")]):
        with pytest.raises(_UseRefusal):
            _latest_message({"messages": messages}, "expected", "/alpha", 2)
    evidence = {"workspace": "disposable", "modelTransport": "offline", "status": "passed",
                "artifactSha256": "digest", **dict.fromkeys(verification.PRODUCT_STAGES, "passed")}
    items = [[item.kind, item.name] for item in group.resources]
    for wrong in ([], items[:-1], items[::-1], items + items):
        evidence["provenItems"] = wrong
        with pytest.raises(ProjectError):
            _observation(subprocess.CompletedProcess([], 0, json.dumps(evidence).encode()), "digest", items)
    metadata = group.metadata()
    metadata["resources"][-1] = metadata["resources"][0]
    (root / "loushang-plugin.json").write_text(json.dumps(metadata))
    check = Mock()
    report = verification.check_project(root, check, tmp_path / "output")
    assert report.failed_stage == "source" and not report.output
    check.assert_not_called()


def test_isolated_python():
    path = subprocess.check_output([sys.executable, "-I", "-B", "-c",
                                    "import loushang.plugin;print(loushang.plugin.__file__)"], text=True)
    assert Path(path.strip()).is_relative_to(Path(__file__).resolve().parents[2] / "src")


def test_last_invocation_refuses_export(tmp_path, monkeypatch):
    from loushang.coding.authoring import plugin_smoke
    from loushang.harness.package_product import _selected_plugin_revisions as revisions
    from loushang.harness.plugin_authoring import _offline_smoke as smoke

    root = tmp_path / "author"
    group = project(root, "1")
    session = Mock(wraps=plugin_smoke._build_authoring_session)
    selection = Mock(wraps=revisions.capture_external_data_declarations)
    original = smoke._latest_message
    monkeypatch.setattr(plugin_smoke, "_build_authoring_session", session)
    monkeypatch.setattr(revisions, "capture_external_data_declarations", selection)

    def verify(surface, expected, invocation, count):
        original(surface, expected, invocation, count)
        if count == 4:
            raise _UseRefusal("fourth body unavailable")

    monkeypatch.setattr(smoke, "_latest_message", verify)

    def check(wheel, facts):
        items = [[item.kind, item.name] for item in group.resources]
        data = plugin_smoke.smoke_coding_data_wheel(
            wheel, kind="bundle", plugin_id="toolkit", resource_name=json.dumps(items),
        )
        return _observation(subprocess.CompletedProcess([], 1, json.dumps(data).encode()), facts.identity.digest, items)

    result = verification.check_project(root, check, tmp_path / "dist")
    assert result.failed_stage == "productUse" and not result.output, result
    assert [item["productUse"] for item in result.item_reports()] == ["passed"] * 3 + ["failed"]
    session.assert_called_once()
    selection.assert_called_once()


def test_reject_executable_attribute(tmp_path, monkeypatch):
    from zipfile import ZipFile

    world, _, _ = _p2_workspace(tmp_path, monkeypatch)
    controller = build_coding_ui_controller(session=object(), plugin_workspace=world)
    root = tmp_path / "author"
    group = project(root, "1")
    path, _ = group.publish(tmp_path / "dist", group.read_source(root))
    with ZipFile(path) as archive:
        entries = [(info, archive.read(info)) for info in archive.infolist()]
    with ZipFile(path, "w") as archive:
        for info, data in entries:
            if info.filename.endswith(".md"):
                info.external_attr |= 0o111 << 16
            archive.writestr(info, data)
    assert not isinstance(verification.inspect_coding_data_wheel(path), verification.DataWheelFacts)
    send(controller, f"install {path}", error=True)
