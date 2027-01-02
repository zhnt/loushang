"""The Rust Web process uses the existing Host protocol and owns no executions."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import NAMESPACE_URL, uuid5

import pytest

pytestmark = [
    pytest.mark.requires_host_runtime,
    pytest.mark.skipif(sys.platform != "linux", reason="Linux managed lifecycle"),
]


def call(endpoint, operation, **request):
    message = Request(
        endpoint + "/api/loushang",
        data=json.dumps({"operation": operation, **request}).encode(),
        headers={"X-Loushang-Client": "1", "Content-Type": "application/json"},
    )
    try:
        with urlopen(message, timeout=20) as response:
            return json.load(response)["result"]
    except HTTPError as error:
        raise AssertionError((operation, error.read())) from error


@contextmanager
def web_server(binary, env, home):
    child = subprocess.Popen([str(binary)], env=env, stdout=subprocess.DEVNULL)
    endpoint = home / "state/web/endpoint.json"
    deadline = monotonic() + 15
    try:
        while monotonic() < deadline and child.poll() is None:
            if endpoint.exists():
                data = json.loads(endpoint.read_text())
                if data["pid"] == child.pid:
                    url = data["url"]
                    yield url
                    call(url, "shutdown-adapter")
                    assert child.wait(timeout=15) == 0
                    return
            sleep(.05)
        raise AssertionError("Rust Web did not start")
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=5)


def live(endpoint, path, action, **fields):
    return call(endpoint, "live", workspace=str(path), action=action,
                viewId=str(uuid5(NAMESPACE_URL, str(path))), **fields)


def snapshot(endpoint, path):
    return live(endpoint, path, "snapshot")


def test_rust_web_reconnect_preserves_managed_executions(tmp_path):
    root = Path(__file__).resolve().parents[2]
    manifest = root / "gui/web/Cargo.toml"
    subprocess.run(
        ["cargo", "build", "--locked", "--offline", "--manifest-path", str(manifest)],
        check=True, timeout=120,
    )
    target = Path(os.environ.get("CARGO_TARGET_DIR", manifest.parent / "target"))
    binary = target / "debug/loushang-web"
    home = tmp_path / "home"
    home.mkdir(mode=0o700)
    (home / "host.json").write_text('{"web":{"port":0}}')
    workspaces = [tmp_path / "a", tmp_path / "b"]
    for path in workspaces:
        path.mkdir()
        (path / "marker").write_text(path.name)
        (path / "gui").mkdir()
        (path / "gui/README.md").write_text(f"# {path.name} GUI", encoding="utf-8")
        (path / "README.zh-CN.md").write_text(f"# 工作区 {path.name}", encoding="utf-8")
    env = {
        **os.environ, "LOUSHANG_HOME": str(home),
        "LOUSHANG_RUNTIME_DIR": str(tmp_path / "runtime"),
        "LOUSHANG_TMPDIR": str(tmp_path / "temporary"),
        "LOUSHANG_GUI_PYTHON": str(tmp_path / "missing-python"),
    }
    manager = Path(__file__).with_name("_host_first_manager.py")

    def manage(request):
        result = subprocess.run(
            [sys.executable, str(manager)], input=json.dumps(request), text=True,
            capture_output=True, env=env, timeout=90, check=True,
        )
        return json.loads(result.stdout)

    def operate(endpoint, path, address, action, **fields):
        return live(endpoint, path, "session-operation", input={
            **address, "operation": {"action": action, **fields},
        })

    def settle(endpoint, path, address, submission):
        deadline = monotonic() + 5
        while monotonic() < deadline:
            receipt = operate(endpoint, path, address, "lookup", submissionId=submission)
            if receipt and receipt["state"]["outcome"] is not None:
                return receipt
            sleep(.05)
        pytest.fail(f"Session command did not settle: {submission}")

    host = manage({"action": "start"})
    assert host["state"] == "running", host
    env["LOUSHANG_APP_RECORD_ROOT"] = host["recordRoot"]
    try:
        executions = {}
        with web_server(binary, env, home) as endpoint:
            assert call(endpoint, "manage", action="connect")["serviceInstanceId"] == host["serviceInstanceId"]
            folder = tmp_path / "named-project"
            folder.mkdir()
            logical, = call(endpoint, "workspace", action="create-workspace", name="Named",
                            alias="main", path=str(folder))["workspaces"]
            workspace_id = logical["workspace"]["id"]
            call(endpoint, "workspace", action="open", path=logical["path"])
            assert call(endpoint, "environment")["workspace"] == workspace_id
            call(endpoint, "workspace", action="open", path=str(folder))
            assert call(endpoint, "environment")["workspace"] == workspace_id
            first_view = snapshot(endpoint, workspace_id)
            path_view = snapshot(endpoint, folder)
            assert path_view["connectionEpoch"] == first_view["connectionEpoch"]
            project = next(row for row in call(endpoint, "workspace", action="navigation")["projects"]
                           if row["id"] == workspace_id)
            chat, = project["sessions"]
            assert call(endpoint, "workspace", action="delete-chat", path=str(folder),
                        sessionId=chat["id"], scope=chat["scope"],
                        serviceInstanceId=first_view["serviceInstanceId"])["accepted"]
            live(endpoint, folder, "close")
            live(endpoint, workspace_id, "close")
            call(endpoint, "workspace", action="delete-workspace-with-history", workspaceId=workspace_id)
            scratch = call(endpoint, "workspace", action="create-chat", title="Temporary")
            assert scratch["workspace"] == "@temporary"
            assert len(snapshot(endpoint, "@temporary")["sessions"]) == 1
            # A second GUI view can keep this Mux attachment alive while
            # the frontend creating the next chat releases its own view.
            scratch = call(endpoint, "workspace", action="create-chat", title="Second temporary chat")
            assert scratch.get("workspace") == "@temporary", scratch
            temporary = snapshot(endpoint, "@temporary")
            assert len(temporary["sessions"]) == 2
            reply = live(endpoint, "@temporary", "submit", input={
                "sessionId": scratch["sessionId"], "submissionId": "temporary-first",
                "serviceInstanceId": temporary["serviceInstanceId"], "text": "Temporary conversation",
            })
            assert reply["accepted"], reply

            for path in workspaces:
                call(endpoint, "workspace", action="register", path=str(path))
                call(endpoint, "workspace", action="open", path=str(path))
                call(endpoint, "workspace", action="create-chat", path=str(path), title="Second Session")
                first = snapshot(endpoint, path)
                assert len(first["sessions"]) == 2
                if path == workspaces[0]:
                    projects = call(endpoint, "workspace", action="navigation")["projects"]
                    legacy_id = next(item["id"] for item in projects if item["path"] == str(path))
                    assert call(endpoint, "environment")["workspace"] == legacy_id
                    logical_info, = call(endpoint, "workspace", action="open", path=legacy_id)["workspaces"]
                    alias_view = snapshot(endpoint, legacy_id)
                    assert alias_view["connectionEpoch"] == first["connectionEpoch"]
                    created = call(endpoint, "workspace", action="create-chat", title="ID selection", path=legacy_id)
                    observed = snapshot(endpoint, legacy_id)
                    member = next(item for item in observed["muxSpace"]["members"]
                                  if item["session"]["sessionId"] == created["sessionId"])
                    assert member["session"]["scopeFingerprint"] == logical_info["scopeFingerprint"]
                    assert call(endpoint, "workspace", action="delete-chat", path=legacy_id, sessionId=created["sessionId"],
                                scope=f"mux:{observed['muxSpace']['muxSpaceId']}", serviceInstanceId=observed["serviceInstanceId"])["accepted"]
                    live(endpoint, legacy_id, "close")
                    first = snapshot(endpoint, path)
                    assert len(first["sessions"]) == 2
                scope = first["muxSpace"]["members"][0]["session"]["scopeFingerprint"]
                preview = dict(action="preview", path=str(path), fingerprint=scope,
                               serviceInstanceId=first["serviceInstanceId"], base="")
                assert call(endpoint, "workspace", **preview, reference="README.zh-CN.md") == {
                    "kind": "file", "path": "README.zh-CN.md", "text": f"# 工作区 {path.name}",
                }
                assert call(endpoint, "workspace", **preview, reference="gui/README.md")["text"] == f"# {path.name} GUI"
                assert call(endpoint, "workspace", **preview, reference="gui/")["entries"] == [
                    {"name": "README.md", "kind": "file"},
                ]
                assert call(endpoint, "workspace", **{**preview, "base": "gui"},
                            reference="../README.zh-CN.md")["text"] == f"# 工作区 {path.name}"
                with pytest.raises(AssertionError, match="instance_changed"):
                    call(endpoint, "workspace", **{**preview, "serviceInstanceId": "old-host"}, reference="README.zh-CN.md")
                with pytest.raises(AssertionError, match="permission_denied"):
                    call(endpoint, "workspace", **{**preview, "fingerprint": "0" * 64}, reference="README.zh-CN.md")
                executions[path] = {}
                for index, member in enumerate(first["muxSpace"]["members"]):
                    session = member["session"]["sessionId"]
                    label = f"{path.name}-{index}"
                    identity = {"sessionId": session, "submissionId": label,
                                "serviceInstanceId": first["serviceInstanceId"]}
                    unknown = {"accepted": False, "submissionId": label,
                               "reason": "submission_outcome_unknown"}
                    stale = {**identity, "serviceInstanceId": "replaced-instance"}
                    with pytest.raises(AssertionError, match="connection_failed"):
                        live(endpoint, path, "submit", input={**stale, "text": "stale request"})
                    reply = live(endpoint, path, "submit",
                                 input={**identity, "text": label})
                    assert reply["accepted"], reply
                    recovery_deadline = monotonic() + 5
                    while True:
                        recovered = live(endpoint, path, "find-submission", input=identity)
                        if recovered == reply:
                            break
                        assert monotonic() < recovery_deadline, (recovered, reply)
                        sleep(.05)
                    assert live(endpoint, path, "find-submission",
                                input=stale) == unknown
                    executions[path][session] = reply["executionId"]
            directory = call(endpoint, "workspace", action="navigation")
            assert {item["path"] for item in directory["projects"]} == {str(p) for p in workspaces}
            assert all(len(item["sessions"]) == 2 for item in directory["projects"])
            deadline = monotonic() + 20
            while not (home / "entered.jsonl").exists() or len((home / "entered.jsonl").read_text().splitlines()) < 4:
                assert monotonic() < deadline
                sleep(.05)

        assert manage({"action": "status"})["pid"] == host["pid"]
        with web_server(binary, env, home) as endpoint:
            assert call(endpoint, "manage", action="connect")["serviceInstanceId"] == host["serviceInstanceId"]
            for path, expected in executions.items():
                observed = {
                    session["source"]["source"]["identity"]["sessionId"]: session["executions"]["active"]["executionId"]
                    for session in snapshot(endpoint, path)["sessions"]
                }
                assert observed == expected
                attached = snapshot(endpoint, path)
                for session in expected:
                    assert operate(endpoint, path, {"sessionId": session,
                                          "serviceInstanceId": attached["serviceInstanceId"],
                                          "connectionEpoch": attached["connectionEpoch"]},
                                   "compact", submissionId="gui-busy-compact") == {"error": "execution_busy"}
            (home / "release").touch()
            for path in workspaces:
                while True:
                    sessions = snapshot(endpoint, path)["sessions"]
                    if all(item["executions"]["latestTerminal"] and
                           item["executions"]["latestTerminal"]["status"] == "succeeded"
                           for item in sessions):
                        break
                    assert monotonic() < deadline
                    sleep(.05)
                effects = [json.loads(row) for row in (path / "effects.jsonl").read_text().splitlines()]
                assert len(effects) == 2
                assert {row["marker"] for row in effects} == {path.name}
                assert {row["cwd"] for row in effects} == {str(path)}
                if path == workspaces[0]:
                    first = snapshot(endpoint, path)
                    session_a, session_b = [m["session"]["sessionId"] for m in first["muxSpace"]["members"]]
                    address = {"sessionId": session_a, "serviceInstanceId": first["serviceInstanceId"],
                               "connectionEpoch": first["connectionEpoch"]}
                    sibling = {**address, "sessionId": session_b}
                    response = operate(endpoint, path, address, "info")
                    assert "data" in response, response
                    info = response["data"]["session"]
                    assert info["session_id"] == session_a
                    assert operate(endpoint, path, address, "rename", submissionId="empty-title",
                                   name="   ") == {"error": "invalid_request"}
                    submitted = operate(endpoint, path, address, "rename", submissionId="gui-rename", name="  项目进度  ")
                    assert "executionId" in submitted, submitted
                    renamed = settle(endpoint, path, address, "gui-rename")
                    assert renamed["state"]["status"] == "succeeded"
                    assert operate(endpoint, path, address, "info")["data"]["session"]["session_name"] == "项目进度"
                    assert snapshot(endpoint, path)["sessions"][0]["source"]["source"]["title"] == "项目进度"
                    before = operate(endpoint, path, address, "tools")["data"]
                    tool = next(item for item in before["available_tools"] if item["name"] == "workspace_probe")
                    assert tool["allowed"] and tool["active"] and tool["description"]
                    with pytest.raises(AssertionError, match="instance_changed"):
                        operate(endpoint, path, {**address, "connectionEpoch": "0"}, "tools")
                    with pytest.raises(AssertionError, match="instance_changed"):
                        operate(endpoint, path, {**address, "serviceInstanceId": "stale"}, "tools")
                    disable = operate(endpoint, path, address, "setTool", submissionId="gui-disable",
                                      name="workspace_probe", active=False)
                    done = settle(endpoint, path, address, "gui-disable")
                    assert done["state"]["executionId"] == disable["executionId"]
                    assert done["state"]["status"] == "succeeded"
                    assert done["data"]["command"] == "tools"
                    assert "workspace_probe" not in operate(endpoint, path, address, "tools")["data"]["active_tools"]
                    # A scoped negative lookup is explicit. A missing bridge reply proves no isolation.
                    assert operate(endpoint, path, sibling, "lookup", submissionId="gui-disable") == {"notFound": True}
                    assert "workspace_probe" in operate(endpoint, path, sibling, "tools")["data"]["active_tools"]
                    operate(endpoint, path, address, "resetTools", submissionId="gui-reset")
                    assert settle(endpoint, path, address, "gui-reset")["state"]["status"] == "succeeded"
                    assert operate(endpoint, path, address, "tools")["data"]["active_tools"] == before["active_tools"]

        assert manage({"action": "stop", "instanceId": host["instanceId"]}).get("cleanlyStopped")
        previous = host["serviceInstanceId"]
        host = manage({"action": "start"})
        assert host["state"] == "running" and host["serviceInstanceId"] != previous
        env["LOUSHANG_APP_RECORD_ROOT"] = host["recordRoot"]
        with web_server(binary, env, home) as endpoint:
            for path, expected in executions.items():
                restored = {
                    item["source"]["source"]["identity"]["sessionId"]
                    for item in snapshot(endpoint, path)["sessions"]
                }
                assert restored == set(expected)
                if path == workspaces[0]:
                    titles = {item["source"]["source"]["identity"]["sessionId"]: item["source"]["source"]["title"]
                              for item in snapshot(endpoint, path)["sessions"]}
                    assert titles[session_a] == "项目进度"
                    assert titles[session_b] != "项目进度"
                assert len((path / "effects.jsonl").read_text().splitlines()) == 2
    finally:
        (home / "release").touch()
        if host.get("instanceId"):
            status = manage({"action": "status"})
            if status["state"] == "running":
                assert manage({"action": "stop", "instanceId": host["instanceId"]}).get("cleanlyStopped")
