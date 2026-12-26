"""Manual HTTPS distribution probes. All sockets are local to this test."""

import asyncio
import json
import os
import socket
import ssl
import threading
import time
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519

from loushang.coding.ui.product_binding import (
    _inspect_wheel,
    build_coding_ui_controller,
)
from loushang.harness.cli._discovery import team
from loushang.harness.cli._discovery.team import catalog, transport
from loushang.harness.package_product.release_trust.files import sidecar
from loushang.harness.package_product.release_trust.statement import sign
from loushang.plugin.authoring.coding.verification import check_project
from tests.coding.probe_composite import project, use_all
from tests.coding.probe_distribution import release, send
from tests.coding.test_package_external_data_wheel import _p2_session, _p2_workspace

pytestmark = pytest.mark.skipif(os.name != "posix", reason="POSIX Product")
_SECRET = "local-only-sentinel"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    config = tmp_path / ".loushang-plugin-repositories.json"
    root = tmp_path / "snapshot"
    state = SimpleNamespace(root=root, config=config, calls=[], mode="ok", hold=threading.Event())

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            state.calls.append((self.path, self.headers.get("Authorization")))
            name = self.path.split("/")[-1]
            if self.path != "/team/" + name or not (root / name).is_file():
                self.send_error(404)
                return
            data = (root / name).read_bytes()
            mode = state.mode
            if mode == "deny":
                self.send_error(403, _SECRET)
                return
            self.send_response(302 if mode == "redirect" else 200)
            if mode == "redirect":
                self.send_header("Location", "/team/other")
            if mode == "gzip":
                self.send_header("Content-Encoding", "gzip")
            size = len(data) if mode != "oversized" else 3000000
            self.send_header("Content-Length", str(size))
            self.end_headers()
            if mode == "stall":
                state.hold.wait(4)
                return
            self.wfile.write(data[:-1] if mode == "cut" and name.endswith(".whl") else data)

        def log_message(self, *args):
            pass

    host = "repo.test"
    key = ed25519.Ed25519PrivateKey.generate()
    identity = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, host)])
    now = datetime.now(UTC)
    cert = (x509.CertificateBuilder().subject_name(identity).issuer_name(identity).public_key(key.public_key())
            .serial_number(1).not_valid_before(now - timedelta(minutes=5)).not_valid_after(now + timedelta(hours=2))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(host)]), critical=False).sign(key, None))
    pem = tmp_path / "test.pem"
    pem.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    secret = tmp_path / "test.key"
    secret.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                         serialization.NoEncryption()))
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(pem, secret)
    server.socket = ctx.wrap_socket(server.socket, server_side=True)
    state.url = f"https://{host}:{server.server_port}/team"
    config.write_text(json.dumps({"team": {"url": state.url, "token": _SECRET}, "open": {"url": state.url}}))
    config.chmod(0o600)
    original = socket.getaddrinfo

    def local(hostname, *args, **kw):
        assert hostname in {host, b"repo.test", "127.0.0.1"}
        return original("127.0.0.1", *args, **kw)

    monkeypatch.setattr(socket, "getaddrinfo", local)
    client = httpx.AsyncClient
    trust = ssl.create_default_context(cafile=str(pem))
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: client(verify=trust, **kw))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield state
    finally:
        state.hold.set()
        server.shutdown()
        server.server_close()
        thread.join()


def setup(tmp_path, monkeypatch, repo):
    author = tmp_path / "author"
    author.mkdir()
    writer = build_coding_ui_controller(session=object(), plugin_workspace=author)
    files = []
    for version in ("1", "2"):
        project(author / version, version)
        files.append(check_project(author / version, lambda *_: None, author / "dist"))
    single, _ = release(author / "single", author / "dist", "skill", "1", "Sample", lambda *_: None)
    key = ed25519.Ed25519PrivateKey.generate()
    policy = tmp_path / ".loushang-plugin-trust.json"
    policy.write_text(json.dumps(dict(schemaVersion=1, plugins={"reviewpack":"local", "toolkit":"local"},
                                      unsignedLocal=[], keys=[dict(publisher="local", notBefore=0, expires=4000000000,
                                      revoked=False, publicKey=key.public_key().public_bytes_raw().hex())])))
    policy.chmod(0o600)
    for wheel in [file.output for file in files] + [single]:
        item = _inspect_wheel(wheel)
        sidecar(wheel).write_text(sign(key, "local", item.plugin_id, item.version, item.digest))
    send(writer, f'publish "{repo.root}" "{files[0].output}" "{files[1].output}" "{single}"')
    assert not repo.calls
    world, _, settings = _p2_workspace(tmp_path, monkeypatch)
    controller = build_coding_ui_controller(session=object(), plugin_workspace=world)
    return controller, files, world, settings


def test_distribution(repo, tmp_path, monkeypatch):
    controller, files, world, settings = setup(tmp_path, monkeypatch, repo)
    assert "team" in send(controller, "remotes") and not repo.calls
    with monkeypatch.context() as patch:
        observe = Mock(wraps=team.query._index)
        patch.setattr(team.query, "_index", observe)
        text = send(controller, "remote team")
        observe.assert_called_once()
    assert repo.calls == [("/team/index.json", "Bearer " + _SECRET)]
    assert "reviewpack" in text and "toolkit" in text and "unverified" in text
    pin = text.split()[-2]
    assert _SECRET not in text
    assert "Installed toolkit" in send(controller, f"remote-apply install team {pin} {files[0].digest}")
    assert len(repo.calls) == 3 and repo.calls[-1][0].endswith(files[0].output.name)
    send(controller, "enable toolkit")
    old = _p2_session(world, settings, tmp_path / "old")
    held = [old]
    try:
        use_all(old, "1")
        assert len(repo.calls) == 3
        assert "newer" in send(controller, "remote open")
        assert repo.calls[-1][1] is None
        assert "Updated toolkit" in send(controller, f"remote-apply update team {pin} {files[1].digest}")
        repo.config.unlink()
        current = _p2_session(world, settings, tmp_path / "new")
        held.append(current)
        use_all(current, "2")
        use_all(old, "1")
        command, = [line[9:] for line in send(controller, "rollbacks toolkit").splitlines()
                    if line.startswith("/plugins rollback ")]
        send(controller, command)
        restored = _p2_session(world, settings, tmp_path / "restored")
        held.append(restored)
        use_all(restored, "1")
    finally:
        for session in held:
            asyncio.run(session.dispose())
    assert len(repo.calls) == 6
    assert not list((tmp_path / ".loushang-plugin-stage").iterdir())


def test_faults(repo, tmp_path, monkeypatch):
    controller, files, _, _ = setup(tmp_path, monkeypatch, repo)
    pin = send(controller, "remote team").split()[-2]
    command = f"remote-apply install team {pin} {files[0].digest}"
    for mode in ("deny", "redirect", "oversized", "gzip", "cut"):
        repo.mode = mode
        count = len(repo.calls)
        error = send(controller, command, error=True)
        assert _SECRET not in error and ("denied" in error if mode == "deny" else "incomplete" in error)
        assert len(repo.calls) - count == (2 if mode == "cut" else 1)
    repo.mode = "ok"
    index = repo.root / "index.json"
    body = index.read_bytes()
    old = json.loads(body)
    old["schemaVersion"] = 1
    for row in old["releases"]:
        row.pop("proof")
    index.write_text(json.dumps(old))
    old_pin = send(controller, "remote team").split()[-2]
    before = len(repo.calls)
    assert "signature_required" in send(controller, command.replace(pin, old_pin), error=True)
    assert len(repo.calls) == before + 1
    count = len(repo.calls)
    index.write_bytes(body + b" ")
    count = len(repo.calls)
    assert "changed" in send(controller, command, error=True) and len(repo.calls) == count + 1
    index.write_bytes(body)
    path = repo.root / files[0].output.name
    index.write_bytes(body.replace(b'"alpha"', b'"wrong"'))
    changed = send(controller, "remote team").split()[-2]
    assert "changed" in send(controller, command.replace(pin, changed), error=True)
    index.write_bytes(body)
    path.write_bytes(b"replacement")
    assert "changed" in send(controller, command, error=True)
    assert "No installation" in send(controller, "info toolkit")
    for url in ("http://repo.test", "https://user:pass@repo.test", "https://repo.test?a", "https://repo.test/..",
                "https://127.0.0.1", "https://repo.test/%2f"):
        repo.config.write_text(json.dumps({"team": {"url": url}}))
        with pytest.raises(ValueError):
            transport.endpoints()
    for invalid in (b'{"schemaVersion":1,"schemaVersion":1}', body.replace(b'"skill"', b'"exec"'), body * 300):
        with pytest.raises(ValueError):
            catalog.parse(invalid)


def test_transport(repo, monkeypatch):
    repo.root.mkdir()
    (repo.root / "index.json").write_bytes(b"{}")
    endpoint = transport.endpoints()["team"]
    repo.config.chmod(0o644)
    with pytest.raises(ValueError):
        transport.endpoints()
    repo.mode = "stall"
    monkeypatch.setattr(transport, "_DEADLINE", 0.5)
    with pytest.raises(transport.Unavailable):
        transport.fetch(endpoint, "index.json", 256)
    monkeypatch.setattr(socket, "getaddrinfo", Mock(side_effect=socket.gaierror()))
    with pytest.raises(transport.Unavailable):
        transport.fetch(endpoint, "index.json", 256)
    stalled = threading.Event()
    start = time.monotonic()
    monkeypatch.setattr(socket, "getaddrinfo", lambda *_: stalled.wait(4))
    try:
        with pytest.raises(transport.Unavailable):
            transport.fetch(endpoint, "index.json", 256)
        assert time.monotonic() - start < 3
    finally:
        stalled.set()


def test_staging(repo, tmp_path):
    data = b"wheel"
    root = tmp_path / ".loushang-plugin-stage" / team._pin(repo.url, data)
    root.mkdir(mode=0o700, parents=True)
    root.parent.chmod(0o700)
    path = root / "test.whl"
    path.write_bytes(b"different")
    path.chmod(0o600)
    with pytest.raises(ValueError), team._stage(repo.url, path.name, data, lambda: None):
        pytest.fail()
    path.write_bytes(data)
    for _ in range(2):
        with team._stage(repo.url, path.name, data, lambda: None) as actual:
            assert actual == path and actual.read_bytes() == data
        assert not path.exists()


def test_single_and_partial(tmp_path):

    single, _ = release(tmp_path / "one", tmp_path / "dist", "prompt", "1", "Single", lambda *_: None)
    inspect = Mock(wraps=_inspect_wheel)
    target = tmp_path / "release"
    catalog.publish(target, [single], inspect, lambda: None)
    inspect.assert_called_once()
    assert catalog.parse((target / "index.json").read_bytes()).rows == {single.name: _inspect_wheel(single)}
    partial = tmp_path / "partial"
    with pytest.raises(FileExistsError):
        catalog.publish(partial, [single, single], inspect, lambda: None)
    assert not (partial / "index.json").exists()
