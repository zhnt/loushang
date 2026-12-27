"""Manual isolated project environment journeys, outside automatic test routes."""

import asyncio
import os
from unittest.mock import Mock

import pytest

from loushang.coding.ui.product_binding import build_coding_ui_controller
from loushang.harness.cli._discovery import registry
from loushang.harness.cli._discovery.project import documents
from tests.coding.probe_distribution import release, send, use
from tests.coding.probe_team import repo as repo
from tests.coding.test_package_external_data_wheel import _p2_session, _p2_workspace

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX Product")


def terminal(path):
    return build_coding_ui_controller(session=object(), plugin_workspace=path)


def transfer(author, world):
    for name in ("plugins.toml", "plugins.lock"):
        (world / ".loushang").mkdir(exist_ok=True)
        data = (author / ".loushang" / name).read_bytes()
        assert b"local-only-sentinel" not in data and bytes(author) not in data
        (world / ".loushang" / name).write_bytes(data)


def confirmation(ui):
    body = send(ui, "project plan")
    assert "/plugins project sync " in body, body
    return body.split("/plugins ")[-1]


@pytest.mark.parametrize("kind", ["prompt", "skill"])
def test_local(tmp_path, monkeypatch, kind):
    monkeypatch.setenv("HOME", str(tmp_path))
    world, _, settings = _p2_workspace(tmp_path, monkeypatch)
    ui = terminal(world)
    assert "No project" in send(ui, "project status")
    assert "project export" in send(ui, "help")
    store = tmp_path / "wheels"
    author = tmp_path / "author"
    wheel, digest = release(author, store, kind, "1", "TeamOne", lambda *_: None)
    send(terminal(author), f"project export local work {wheel}")
    send(terminal(author), f"project export local work {wheel}", error=True)
    transfer(author, world)
    assert digest in send(ui, "project status")
    send(ui, "project plan", error=True)
    send(ui, f"source-add work {store}")
    choice = confirmation(ui)
    config = world / ".loushang/plugins.toml"
    original = config.read_text()
    config.write_text(original + "\n")
    assert "Stale" in send(ui, choice, error=True)
    config.write_text(original)
    data = wheel.read_bytes()
    wheel.write_bytes(b"bad")
    send(ui, choice, error=True)
    wheel.write_bytes(data)
    assert "Confirmed" in send(ui, choice)
    assert "matching" in send(ui, "project status")
    with monkeypatch.context() as ctx:
        read = Mock(side_effect=AssertionError)
        ctx.setattr(registry, "read", read)
        parse = Mock(wraps=documents.decode)
        ctx.setattr(documents, "decode", parse)
        assert "No changes" in send(ui, "project plan")
        parse.assert_called_once()
        assert "Stale" in send(ui, choice, error=True)
        read.assert_not_called()
    old = _p2_session(world, settings, tmp_path / "old")
    try:
        assert "TeamOne" in use(old, kind)
        two = tmp_path / "two"
        wheel, _ = release(two, store, kind, "2", "TeamTwo", lambda *_: None)
        send(terminal(two), f"project export local work {wheel}")
        transfer(two, world)
        command = confirmation(ui)
        send(ui, "disable reviewpack")
        assert "Stale" in send(ui, command, error=True)
        send(ui, "enable reviewpack")
        config.write_text(original.replace("true", "false"))
        assert "disable → update" in send(ui, "project plan")
        send(ui, confirmation(ui))
        assert "matching" in send(ui, "project status")
        config.write_text(original)
        send(ui, confirmation(ui))
        assert "TeamOne" in use(old, kind)
        current = _p2_session(world, settings, tmp_path / "new")
        try:
            assert "TeamTwo" in use(current, kind)
        finally:
            asyncio.run(current.dispose())
        transfer(author, world)
        assert "downgrade" in send(ui, "project plan", error=True)
    finally:
        asyncio.run(old.dispose())


def test_remote_set(tmp_path, monkeypatch, repo):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from loushang.harness.cli._discovery.project import product
    from loushang.harness.cli._discovery.team import catalog
    from loushang.harness.package_product.release_trust.files import sidecar
    from loushang.harness.package_product.release_trust.statement import sign
    from loushang.plugin.authoring.coding.verification import check_project
    from tests.coding.probe_composite import project, use_all
    from tests.coding.probe_trust import credential, signed, write_policy
    from tests.coding.test_package_external_data_wheel import (
        PackageProductRetentionSettlementOwner,
    )

    key = Ed25519PrivateKey.generate()
    policy = credential(key)
    plugins = dict(toolkit="team", reviewpack="team")
    author = tmp_path / "maintainer"
    author.mkdir()
    monkeypatch.setenv("HOME", str(author))
    write_policy(author, policy, plugins=plugins)
    wheel, _ = signed(author, key, "1")

    def bundle(version):
        root = author / ("group" + version)
        project(root, version)
        report = check_project(root, lambda *_: None, author / "dist")
        sidecar(report.output).write_text(sign(key, "team", "toolkit", version, report.digest))
        return report.output

    first, second = bundle("1"), bundle("2")
    writer = terminal(author)
    send(writer, f"publish {repo.root} {wheel} {first} {second}")
    send(writer, f"project export remote team {wheel} {first}")
    assert not repo.calls

    monkeypatch.setenv("HOME", str(tmp_path))
    write_policy(tmp_path, policy, plugins=plugins)
    world, _, settings = _p2_workspace(tmp_path, monkeypatch)
    transfer(author, world)
    ui = terminal(world)
    assert "install" in send(ui, "project status") and not repo.calls
    repo.mode = "deny"
    assert "unavailable" in send(ui, "project plan", error=True)
    repo.mode = "ok"
    repo.calls.clear()
    choice = confirmation(ui)
    assert len(repo.calls) == 1
    index = repo.root / "index.json"
    body = index.read_bytes()
    index.write_bytes(body + b" ")
    assert "Stale" in send(ui, choice, error=True)
    assert len(repo.calls) == 2
    index.write_bytes(body)
    member = repo.root / first.name
    member.write_bytes(b"broken")
    assert "preflight" in send(ui, choice, error=True)
    assert "No installation" in send(ui, "info reviewpack")
    member.write_bytes(first.read_bytes())
    write_policy(tmp_path, dict(policy, revoked=True), plugins=plugins)
    assert "revoked_key" in send(ui, choice, error=True)
    write_policy(tmp_path, policy, plugins=plugins)
    repo.calls.clear()
    with monkeypatch.context() as ctx:
        parse = Mock(wraps=catalog.parse)
        ctx.setattr(catalog, "parse", parse)
        bindings = Mock(wraps=product.ReleaseBindings)
        ctx.setattr(product, "ReleaseBindings", bindings)
        real = product.FencedProduct.apply

        def interrupt(self, target, *args):
            if target.item.plugin_id == "toolkit":
                raise OSError
            return real(self, target, *args)

        ctx.setattr(product.FencedProduct, "apply", interrupt)
        result = send(ui, choice, error=True)
        assert "Confirmed: reviewpack install" in result and "toolkit install" in result, result
        parse.assert_called_once()
        assert bindings.call_count == 2
    assert [path for path, _ in repo.calls] == ["/team/" + n for n in ("index.json", wheel.name, first.name)]
    repo.calls.clear()
    send(ui, confirmation(ui))
    assert [path for path, _ in repo.calls] == ["/team/" + n for n in ("index.json", "index.json", first.name)]
    assert "No changes" in send(ui, "project plan") and len(repo.calls) == 3
    old = _p2_session(world, settings, tmp_path / "old")
    try:
        use_all(old, "1")
        revision = author / "group2"
        send(terminal(revision), f"project export remote team {second}")
        transfer(revision, world)
        with monkeypatch.context() as ctx:
            def stop_after_desired(*args, **kwargs):
                raise OSError("lost acknowledgement")

            ctx.setattr(PackageProductRetentionSettlementOwner, "settle", stop_after_desired)
            failure = send(ui, confirmation(ui), error=True)
            assert "/plugins explain " in failure and "uncertain" in failure, failure
        fresh = _p2_session(world, settings, tmp_path / "fresh")
        try:
            use_all(fresh, "2")
            use_all(old, "1")
            assert "No changes" in send(ui, "project plan")
        finally:
            asyncio.run(fresh.dispose())
        write_policy(tmp_path, dict(policy, revoked=True), plugins=plugins)
        assert "revoked_key" in send(ui, "project status")
        send(ui, "project plan", error=True)
    finally:
        asyncio.run(old.dispose())


def test_reject_invalid_inputs(tmp_path):
    from loushang.harness.cli._discovery.team import catalog

    config = b'schemaVersion=1\n[[plugins]]\nid="one"\nsource="local"\nname="work"\nenabled=true\n'
    lock = (b'{"schemaVersion":1,"releases":[{"id":"one","version":"1","sha256":"' + b"0" * 64
            + b'","publisher":null,"resources":[["skill","id","label"]]}]}')
    assert documents.decode((config, lock))[0].item.plugin_id == "one"
    other = catalog.decode(lock)["releases"][0]
    import json
    both = json.dumps(dict(schemaVersion=1, releases=[other, dict(other, id="two")])).encode()
    with pytest.raises(ValueError):
        documents.decode((config + config[16:].replace(b"one", b"two"), both))
    for cfg, data in (
        (config + b"private=1", lock), (config.replace(b"local", b"remote"), lock),
        (config.replace(b"true", b"1"), lock), (config.replace(b"work", b"../dir"), lock),
        (config, lock.replace(b'"one"', b'"two"')), (config, lock.replace(b'"id":', b'"id":"x","id":')),
        (config, lock.replace(b"null", b"false")), (config, lock.replace(b"skill", b"code")),
    ):
        with pytest.raises(ValueError):
            documents.decode((cfg, data))
    folder = tmp_path / ".loushang"
    folder.mkdir()
    (folder / "plugins.lock").write_bytes(lock)
    with pytest.raises(ValueError):
        documents.read(tmp_path)
    (folder / "plugins.toml").symlink_to(folder / "plugins.lock")
    with pytest.raises(OSError):
        documents.read(tmp_path)


@pytest.mark.parametrize("status", ["accepted", "running"])
def test_pending_is_not_completion(status):
    from types import SimpleNamespace

    from loushang.harness.cli.plugin_management import submit_observed_desired

    def submit(**kwargs):
        return {"operation": {"command": {"mutation": {"operationId": kwargs["operation_id"]}}, "status": status}}

    client = SimpleNamespace(layout=SimpleNamespace(scope_id="team"), submit_desired=submit)
    issued = []
    result = submit_observed_desired(client, "enable", "reviewpack", 9, product_id="coding",
                                     started=issued.append, require_terminal=True)
    assert issued[0] in result.error_message and not result.status_message
    old = submit_observed_desired(client, "enable", "reviewpack", 9, product_id="coding")
    assert issued[0] in old.status_message and not old.error_message
