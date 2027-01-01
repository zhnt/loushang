"""Opt-in 11H5 operation counts on real Session reads and Plugin descriptors."""

import asyncio
import json
import os
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import wraps
from inspect import iscoroutinefunction
from threading import Lock
from time import perf_counter

import pytest

from loushang.appserver.execution.model import ExecutionServiceErrorV1
from loushang.appserver.execution.session_commands import SessionCommandInvocationV1
from loushang.appserver.protocol import AppServiceError, MuxAttachV1
from loushang.harness.capabilities.graph_binding import RuntimeCapabilityGraphBinder
from loushang.harness.commands.descriptors import CommandCatalog
from loushang.harness.package_product.sources._manifest_reads import (
    catalog_manifest_reads,
    parse_selected_files,
)
from loushang.harness.package_product.sources.manifest import (
    PackageProductSelectedPluginManifestV1,
)
from loushang.harness.resources.packages.manifest import resolve_package_manifest
from loushang.harness.resources.plugins.manifest import (
    PluginManifestError,
    PluginManifestParser,
)
from loushang.harness.resources.plugins.resolver import PluginResolver
from loushang.harness.session.agent_product import AgentProductSession
from loushang.plugin.protocol.declarations import PluginContributionIndex

from .test_hosted_interactive_goal import _chat, _managed
from .test_hosted_interactive_goal import _private_home as _private_home
from .test_hosted_interactive_goal import tmp_path as tmp_path


@pytest.fixture
def measure(monkeypatch):
    counts = Counter()
    lock = Lock()

    def watch(owner, name, label):
        original = getattr(owner, name)

        def count():
            with lock:
                counts[label] += 1

        @wraps(original)
        def call(*args, **kwargs):
            count()
            return original(*args, **kwargs)

        @wraps(original)
        async def run(*args, **kwargs):
            count()
            return await original(*args, **kwargs)

        monkeypatch.setattr(owner, name, run if iscoroutinefunction(original) else call)

    # Count the shared base once even when the resume layer delegates to it.
    watch(AgentProductSession, "prepare_model_call_runtime", "prepare")
    watch(RuntimeCapabilityGraphBinder, "bind", "bind")
    watch(PluginManifestParser, "_resolve_directory", "directory")
    watch(PluginManifestParser, "parse_file_set", "files")
    watch(PackageProductSelectedPluginManifestV1, "verified_manifest", "verify")
    watch(PluginContributionIndex, "__post_init__", "index")
    watch(CommandCatalog, "__init__", "catalog")
    # POSIX package custody checks function identity. Preserve the host capability
    # only for wrappers around functions that already accept file descriptors.
    by_fd = {name for name in ("listdir", "scandir") if getattr(os, name) in os.supports_fd}
    watch(os, "listdir", "listdir")
    watch(os, "scandir", "scandir")
    monkeypatch.setattr(os, "supports_fd", os.supports_fd | {getattr(os, name) for name in by_fd})
    watch(subprocess.Popen, "__init__", "popen")
    for name in ("posix_spawn", "posix_spawnp"):
        if hasattr(os, name):
            watch(os, name, name)

    start = perf_counter()

    def sample(label):
        nonlocal start
        end = perf_counter()
        with lock:
            data = counts.copy()
            counts.clear()
        print(label, round(1000 * (end - start), 2), "ms", dict(data))
        start = perf_counter()
        return data

    return sample


async def _observe(port, address):
    scope = address, port.service_instance_id
    catalog = await port.session_command_catalog(*scope, "")
    assert {"tools", "plugins"} <= {entry.name for entry in catalog.commands}
    tools = await port.read_session_command(*scope, SessionCommandInvocationV1("tools"))
    plugins = await port.read_session_command(*scope, SessionCommandInvocationV1("plugins"))
    status = await port.interactive_goal_status(*scope)
    return tools.data, plugins.data, status.availability


@pytest.mark.skipif(sys.platform != "linux", reason="Managed transcript fixture")
def test_managed_observation_cost(tmp_path, measure):
    async def scenario():
        measure("setup")
        async with _managed(tmp_path) as (app, client, selector, address, hosted, adapter, sid):
            opening = measure("open")
            assert opening["files"] == opening["index"] == 1
            assert opening["verify"] == 7
            session = hosted._product_binding.control
            port = client.execution_client
            instance = port.service_instance_id

            async def reads(label, current, target, repeats):
                before = adapter.chat_calls, adapter.calls
                first = await _observe(current, target)
                for _ in range(repeats - 1):
                    assert await _observe(current, target) == first
                cost = measure(label)
                assert cost.pop("catalog") >= repeats
                assert not cost
                assert before == (adapter.chat_calls, adapter.calls)
                assert session.session_id == sid
                return first

            cold = await reads("cold x2", port, address, 2)
            assert cold[0]["toolsPending"] and cold[2] == "not_ready"
            assert adapter.chat_calls == 0
            await _chat(client, address, "original")
            await hosted._product_binding.wait_for_title()
            issued = measure("first execution")
            assert issued["prepare"] == issued["bind"] == 1
            assert adapter.chat_calls > 0
            warm = await reads("warm x10", port, address, 10)
            assert "toolsPending" not in warm[0] and warm[2] == "ready"
            assert any(p["id"] == "coding.base" for p in warm[1]["heldPlugins"]["items"])
            original_calls = adapter.chat_calls, adapter.calls
            await client.close()
            second = app.open_client_scope()
            try:
                attached = await second.attach_mux(MuxAttachV1(selector))
                renewed = replace(address, attachment_id=attached.attachment_id,
                                  controller_generation=attached.controller_generation)
                assert renewed.controller_generation != address.controller_generation
                current = second.execution_client
                assert current.service_instance_id == instance
                assert not measure("reattach")
                with pytest.raises((AppServiceError, ExecutionServiceErrorV1)):
                    await _observe(current, address)
                assert not measure("stale")
                assert await reads("renewed x10", current, renewed, 10) == warm
                owner = await second._session(
                    renewed.attachment_id, renewed.controller_generation, renewed.member_id,
                )
                assert owner._port._product_binding.control is session
                assert (adapter.chat_calls, adapter.calls) == original_calls
            finally:
                await second.close()

    asyncio.run(scenario())


def _write_manifest(tmp_path):
    root = tmp_path / "review"
    root.mkdir()
    provider = root / "provider.py"
    provider.write_text("raise AssertionError('inert declaration')\n")
    path = root / "plugin.json"
    manifest = {
        "name": "review",
        "version": "1.0.0",
        "contributionIndex": {
            "version": 2,
            "items": [{
                "id": "review-provider",
                "kind": "capability_provider",
                "owner": "coding.lsp",
                "contributionExecutionModel": "in_process",
                "declarationSource": {
                    "entrypoint": "provider.py:declare", "kind": "in_process", "sourceVersion": 1,
                },
                "requestedAuthorities": ["workspace.read"],
                "configuration": {"mode": "a"},
                "required": True,
            }],
        },
    }
    path.write_text(json.dumps(manifest))
    return root, manifest


def test_descriptor_reuse_and_invalidation(tmp_path, measure):
    root, manifest = _write_manifest(tmp_path)
    path = root / "plugin.json"
    provider = root / "provider.py"
    parser = PluginManifestParser()
    resolver = PluginResolver(manifest_parser=parser)
    measure("fixture")
    original = resolver.resolve_package(root)
    assert measure("parse") == {"directory": 1, "index": 1}
    for _ in range(10):
        assert resolver.project_package(original).resolved_package is original
        view = resolve_package_manifest(root, resolved_plugin_package=original)
        assert view.resolved_plugin_package is original
    assert not measure("reuse x10")

    size = path.stat().st_size
    manifest["version"] = "1.0.1"
    manifest["contributionIndex"]["items"][0]["configuration"]["mode"] = "b"
    path.write_text(json.dumps(manifest))
    assert path.stat().st_size == size
    with pytest.raises(PluginManifestError) as stale:
        parser.revalidate(original)
    assert stale.value.code == "plugin_package_changed"
    changed = resolver.resolve_package(root)
    assert changed.manifest.version == "1.0.1"
    assert changed.contribution_index.fingerprint != original.contribution_index.fingerprint
    assert measure("invalidate") == {"directory": 1, "index": 1}
    parser.parse_file_set(
        {"plugin.json": path.read_bytes(), "provider.py": provider.read_bytes()},
        manifest_logical_path="plugin.json",
    )
    assert measure("file set") == {"files": 1, "index": 1}
    path.write_text("{")
    with pytest.raises(PluginManifestError):
        resolver.resolve_package(root)
    assert measure("broken") == {"directory": 1}


def test_io_counters(tmp_path, measure):
    measure("fixture")
    os.listdir(tmp_path)
    with os.scandir(tmp_path) as entries:
        list(entries)
    subprocess.run([sys.executable, "-I", "-S", "-c", "pass"], check=True)
    counts = measure("io control")
    assert counts["listdir"] == counts["scandir"] == counts["popen"] == 1


def test_scoped_reads_do_not_trust_mutated_results(tmp_path, measure):
    root, _ = _write_manifest(tmp_path)
    files = tuple((p.name, p.read_bytes()) for p in root.iterdir())
    identity = object()

    def read():
        return parse_selected_files(identity, files, "plugin.json")

    measure("fixture")
    with catalog_manifest_reads():
        original = read()
        item, = original.contribution_index.items
        object.__setattr__(item.declaration_source, "entrypoint", "changed.py:declare")
        object.__setattr__(item, "owner", "changed")
        object.__setattr__(original, "name", "changed")
        current = read()
        assert current.name == "review"
        fresh, = current.contribution_index.items
        assert fresh.owner == "coding.lsp"
        assert fresh.declaration_source.entrypoint == "provider.py:declare"
        with pytest.raises(TypeError):
            fresh.configuration["mode"] = "changed"
        assert measure("independent values") == {"files": 1, "index": 1}
        with pytest.raises(RuntimeError, match="aborted"):
            with catalog_manifest_reads():
                assert read() == current
                raise RuntimeError("aborted")
        assert read() == current
        assert measure("nested failure") == {"files": 1, "index": 1}
        with ThreadPoolExecutor(max_workers=1) as pool:
            assert pool.submit(read).result() == current
        assert read() == current
        assert measure("other thread")["files"] == 1
    assert read() == current
    assert measure("outside") == {"files": 1, "index": 1}


def test_scoped_reads_invalidate_on_input_change_and_refusal(measure):
    identity = object()
    path = "plugin.json"
    files = ((path, b'{"name":"test","version":"1"}'),)
    changed = ((path, files[0][1].replace(b"1", b"2")),)
    with catalog_manifest_reads():
        measure("fixture")
        assert parse_selected_files(identity, files, path).version == "1"
        assert parse_selected_files(identity, changed, path).version == "2"
        assert parse_selected_files(object(), changed, path).version == "2"
        assert parse_selected_files(identity, changed, path).version == "2"
        assert measure("new inputs") == {"files": 3, "index": 3}
        with pytest.raises(PluginManifestError):
            parse_selected_files(identity, changed, "other/plugin.json")
        broken = ((path, b"{"),)
        for _ in range(2):
            with pytest.raises(PluginManifestError):
                parse_selected_files(identity, broken, path)
        assert parse_selected_files(identity, changed, path).version == "2"
        assert measure("recover") == {"files": 4, "index": 1}


def test_interleaved_roots_keep_only_bounded_independent_evidence(measure):
    path = "plugin.json"
    files = ((path, b'{"name":"test","version":"1"}'),)
    roots = [object() for _ in range(9)]

    def read(index, members=files):
        return parse_selected_files(roots[index], members, path)

    with catalog_manifest_reads():
        measure("fixture")
        for index in range(8):
            assert read(index).name == "test"
        assert read(0) == read(8)
        assert read(1) == read(0)
        # Reading 0 did not renew it. Reading it after eviction parsed it again.
        assert measure("fifo") == {"files": 10, "index": 10}
        with pytest.raises(PluginManifestError):
            read(0, ((path, b"{"),))
        assert read(8) == read(0)
        assert measure("one invalidation") == {"files": 2, "index": 1}
        large = (*files, ("extra.bin", bytes(1024 * 1024)))
        assert read(0, large) == read(0, large) == read(8)
        assert measure("oversize bypass") == {"files": 2, "index": 2}
