from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from loushang.apphost.integrations import _foreground_launch
from loushang.apphost.managed import coordinator
from loushang.coding.cli.mux import main
from loushang.coding.hosted.managed import service


class ServiceError(RuntimeError):
    pass


def test_web_follows_host_transitions_and_rejects_stale_stop(tmp_path, monkeypatch):
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path))
    calls = []

    async def host(action, expected):
        calls.append(("host", action, expected))
        return {"state": "running" if action != "stop" else "not_running", "instanceId": "current"}

    async def web(binary, action):
        calls.append(("web", action))
        return {"state": "unknown", "errorCode": "web_start_failed"} if action == "start" else {"state": "not_running"}

    monkeypatch.setattr(coordinator, "_run_installed_web", web)

    def control(action, expected=None):
        return asyncio.run(coordinator.control_installed_web_service(
            host, Path("/package/loushang-web"), action, expected,
            instance_changed=ServiceError,
        ))

    assert control("start") == {
        "state": "running", "instanceId": "current",
        "web": {"state": "unknown", "errorCode": "web_start_failed"},
    }
    assert calls == [("host", "start", None), ("web", "start")]
    calls.clear()
    with pytest.raises(ServiceError, match="instance_changed"):
        control("stop", "stale")
    assert calls == [("host", "status", None)]
    calls.clear()
    control("restart", "current")
    assert calls == [("host", "status", None), ("web", "stop"), ("host", "restart", "current"), ("web", "start")]
    calls.clear()
    control("stop")
    assert calls == [("host", "status", None), ("web", "stop"), ("host", "stop", "current")]


def test_installed_web_status_runs_through_mux_service_cli(monkeypatch, capsys):
    binary = Path("/package/loushang-web")

    async def host(operation, expected):
        assert (operation, expected) == ("status", None)
        return {"state": "running", "instanceId": "current"}

    async def web(executable, operation):
        assert (executable, operation) == (binary, "status")
        return {"state": "running"}

    monkeypatch.setattr(_foreground_launch.sys, "platform", "linux")
    monkeypatch.setattr(_foreground_launch, "_installed_web_executable", lambda: binary)
    monkeypatch.setattr(service, "control_managed_service", host)
    monkeypatch.setattr(coordinator, "_run_installed_web", web)

    assert main(["service", "status", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "state": "running", "instanceId": "current", "web": {"state": "running"},
    }
