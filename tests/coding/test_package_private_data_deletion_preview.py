from __future__ import annotations

import asyncio
import os
import sys
from functools import partial
from pathlib import Path

import pytest

from loushang.coding.package.installation_private_data import (
    _ROOTS,
    prepare_coding_product_arch_private_data_root,
)
from loushang.coding.package.pre_b_snapshot import (
    _FRESH_BOOTSTRAP,
)
from loushang.coding.package.private_data_backup_sdk import (
    open_coding_arch_private_data_backup_client,
)
from loushang.coding.package.private_data_deletion_preview import (
    CodingArchPrivateDataTargetSnapshotV1,
    _capture_target_snapshot,
)
from loushang.coding.package.product_runtime import (
    open_coding_fenced_product_application_owner,
)
from loushang.coding.plugin_manager.lifecycle import (
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.coding.session.manager import SessionManager
from loushang.harness.config.agent import SettingsManager
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeRequestV1,
)
from loushang.harness.plugin_management.records import PluginInstallationKeyV1


@pytest.mark.skipif(sys.platform != "linux", reason="Linux private-data SDK preview")
def test_product_arch_private_data_preview_is_fenced_and_detects_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir(mode=0o700)
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "private-home"))
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    settings = SettingsManager(
        global_settings_path=tmp_path / "global-settings.json",
        project_settings_path=workspace / ".loushang" / "settings.json",
    )
    _FRESH_BOOTSTRAP.first_cutover(
        layout,
        settings,
        workspace=workspace,
        namespace_id="a" * 64,
        runtime_version="2.0.0",
        runtime_protocol_epoch=2,
        windows_candidate=False,
    )
    owner = open_coding_fenced_product_application_owner(
        layout,
        workspace=workspace,
        runtime_version="2.0.0",
        runtime_protocol_epoch=2,
    )
    key = PluginInstallationKeyV1(
        product_id="coding",
        installation_scope="workspace",
        scope_id=layout.scope_id,
        plugin_id="coding.arch.default",
    )
    client = open_coding_arch_private_data_backup_client(workspace)
    offline = partial(_ROOTS.hold_posix_product, layout, owner.runtime_owner.product_owner)

    def snapshot_for(key: PluginInstallationKeyV1) -> CodingArchPrivateDataTargetSnapshotV1:
        with _ROOTS.hold_posix_target(layout, key, offline) as root:
            return _capture_target_snapshot(root, private_base=layout.private_data_base)

    absent = client.deletion_preview()
    assert absent.installation_key == key
    assert absent.target_id.startswith("absent:")
    absent_snapshot = snapshot_for(key)
    assert (
        CodingArchPrivateDataTargetSnapshotV1.from_dict(absent_snapshot.to_dict())
        == absent_snapshot
    )
    assert not (layout.package_root / "installation-private-data").exists()
    manager = asyncio.run(
        SessionManager.new(
            session_dir=tmp_path / "session", cwd=str(workspace), persist=True
        )
    )
    session_id = manager.get_header().conversation_id
    runtime = owner.factory_for_session(manager).create(
        PackageProductRuntimeRequestV1(
            product_id="coding", session_id=session_id, cwd=str(workspace)
        )
    )
    try:
        runtime.activate()
        private_root = prepare_coding_product_arch_private_data_root(
            layout, runtime, session_id=session_id
        )
        marker = private_root / "cache.json"
        marker.write_text('{"v":1}', encoding="utf-8")
        with pytest.raises(ValueError, match="runtime is active"):
            client.deletion_preview()
    finally:
        runtime.dispose_runtime()
    try:
        first = client.deletion_preview()
        assert first.target_id.startswith("present:")
        assert first.target_id != absent.target_id
        snapshot = snapshot_for(key)
        assert snapshot.target_id == first.target_id
        assert (
            CodingArchPrivateDataTargetSnapshotV1.from_dict(snapshot.to_dict())
            == snapshot
        )
        missing_parent = snapshot.to_dict()
        missing_parent["members"] = [
            member
            for member in missing_parent["members"]
            if member["relativePath"] != "sessions"
        ]
        with pytest.raises(ValueError, match="parent is missing"):
            CodingArchPrivateDataTargetSnapshotV1.from_dict(missing_parent)
        assert marker.read_text(encoding="utf-8") == '{"v":1}'
        marker.write_text('{"v":2}', encoding="utf-8")
        second = client.deletion_preview()
        assert second.target_id != first.target_id
        foreign = PluginInstallationKeyV1(
            product_id="coding",
            installation_scope="workspace",
            scope_id="workspace:" + "0" * 64,
            plugin_id="coding.arch.default",
        )
        with pytest.raises(ValueError, match="Installation key changed"):
            snapshot_for(foreign)
        (private_root / "unsafe").symlink_to(tmp_path)
        with pytest.raises(ValueError, match="member is unsafe"):
            client.deletion_preview()
        assert marker.read_text(encoding="utf-8") == '{"v":2}'
    finally:
        owner.close()


@pytest.mark.skipif(os.name != "posix", reason="POSIX private-data preview")
def test_arch_private_data_preview_rejects_foreign_product_owner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir(mode=0o700)
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "private-home"))
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    foreign_workspace = tmp_path / "foreign"
    foreign_workspace.mkdir(mode=0o700)
    foreign_layout = resolve_coding_plugin_lifecycle_state_layout(foreign_workspace)
    settings = SettingsManager(
        global_settings_path=tmp_path / "global-settings.json",
        project_settings_path=workspace / ".loushang" / "settings.json",
    )
    _FRESH_BOOTSTRAP.first_cutover(
        layout,
        settings,
        workspace=workspace,
        namespace_id="a" * 64,
        runtime_version="2.0.0",
        runtime_protocol_epoch=2,
        windows_candidate=False,
    )
    owner = open_coding_fenced_product_application_owner(
        layout,
        workspace=workspace,
        runtime_version="2.0.0",
        runtime_protocol_epoch=2,
    )
    try:
        with pytest.raises(ValueError, match="owner is not bound"):
            _ROOTS.require_posix_product(
                foreign_layout, owner.runtime_owner.product_owner
            )
        assert not (foreign_layout.package_root / "installation-private-data").exists()
    finally:
        owner.close()
