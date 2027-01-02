"""Opt-in checks of the binding transaction and post-refresh lookup cost."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from loushang.harness.resources.packages.catalog import (
    PackageCatalogBuilder,
    PackageCatalogSources,
)
from loushang.harness.resources.packages.materializer import PackageMaterializer
from loushang.harness.resources.plugins.manifest import (
    PluginManifestError,
    PluginManifestParser,
)
from loushang.harness.resources.plugins.types import (
    PluginSourceBinding,
    PublishedPluginPackage,
    ResolvedPluginPackage,
)


@pytest.fixture
def owner(tmp_path: Path) -> PackageMaterializer:
    return PackageMaterializer(install_root=tmp_path / "installed")


@pytest.fixture
def package(
    owner: PackageMaterializer, tmp_path: Path
) -> Iterator[PublishedPluginPackage]:
    root = tmp_path / "sample"
    root.mkdir()
    (root / "plugin.json").write_text(
        '{"name":"sample","version":"1"}', encoding="utf-8"
    )
    [published] = owner.publish_plugin_packages((PluginManifestParser().parse(root),))
    try:
        yield published
    finally:
        published.revision_handle.close()


def _duplicate_revision(owner: PackageMaterializer) -> None:
    payload = json.loads(owner.lockfile_path.read_text(encoding="utf-8"))
    payload["pluginBindings"].append(payload["pluginBindings"][0])
    owner.lockfile_path.write_text(json.dumps(payload), encoding="utf-8")


def test_lookup_uses_refreshed_history_without_rescanning(
    owner: PackageMaterializer,
    package: PublishedPluginPackage,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    [bound] = owner.bind_plugin_packages((package,))
    original = owner._refresh_lockfile
    operations: list[str] = []

    class History(dict[str, PluginSourceBinding]):
        def values(self):
            pytest.fail("second history traversal after refresh")

        def get(self, key, default=None):
            operations.append("get")
            return super().get(key, default)

    def refresh() -> None:
        original()
        operations.append("refresh")
        owner._plugin_binding_history = History(owner._plugin_binding_history)

    def lookup() -> PluginSourceBinding | None:
        return owner.get_plugin_binding_by_revision(
            bound.source_identity,
            content_digest=package.content_digest,
            dependency_lock_digest=package.dependency_lock.digest,
        )

    monkeypatch.setattr(owner, "_refresh_lockfile", refresh)
    assert lookup() == bound
    _duplicate_revision(owner)
    with pytest.raises(PluginManifestError) as failure:
        lookup()
    assert failure.value.code == "plugin_binding_lock_invalid"
    assert operations == ["refresh", "get", "refresh"]


@pytest.mark.parametrize("operation", ["bind", "repair", "forget"])
def test_failed_write_restores_owner_state_and_allows_retry(
    operation: str,
    owner: PackageMaterializer,
    package: PublishedPluginPackage,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    if operation != "bind":
        owner.bind_plugin_packages((package,))
    if operation == "repair":
        _duplicate_revision(owner)
        owner._refresh_lockfile()
        assert owner._plugin_binding_lock_error is not None

    def change() -> None:
        if operation == "forget":
            owner.forget_plugin_binding(package.source)
        elif operation == "repair":
            owner.rebind_plugin_packages((package,))
        else:
            owner.bind_plugin_packages((package,))

    def fail() -> None:
        raise OSError("injected write failure")

    heads = owner._plugin_bindings
    history = owner._plugin_binding_history
    error = owner._plugin_binding_lock_error
    diagnostics = owner.get_lockfile_diagnostics()
    path = owner.lockfile_path
    before = path.read_bytes() if path.exists() else None
    with monkeypatch.context() as patch:
        patch.setattr(owner, "_write_lockfile_unlocked", fail)
        with pytest.raises(OSError, match="injected write failure"):
            change()
    assert owner._plugin_bindings is heads
    assert owner._plugin_binding_history is history
    assert owner._plugin_binding_lock_error == error
    assert owner.get_lockfile_diagnostics() == diagnostics
    assert (path.read_bytes() if path.exists() else None) == before

    change()
    owner._refresh_lockfile()
    assert owner._plugin_binding_lock_error is None
    assert (owner.get_plugin_binding(package.source) is None) == (operation == "forget")


def test_catalog_accepts_only_a_record_reader_and_binding_validator(
    tmp_path: Path, package: PublishedPluginPackage
) -> None:
    calls: list[str] = []

    class Reader:
        def get_record(self, source: str) -> None:
            calls.append(source)

        def validate_plugin_package(self, package: ResolvedPluginPackage) -> None:
            calls.append(package.manifest.name)

    remote = "https://example.invalid/missing.git"
    entries = PackageCatalogBuilder().collect(
        sources=PackageCatalogSources(
            plugin_sources=((str(package.source.path), "project"), (remote, "user"))
        ),
        cwd=tmp_path,
        materializer=Reader(),
    )
    assert len(entries) == 2
    assert calls == ["sample", remote]
