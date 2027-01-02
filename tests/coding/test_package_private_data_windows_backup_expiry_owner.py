"""Portable archive-member checks before native Windows expiry deletion."""

from __future__ import annotations

import os
import stat
from hashlib import sha256
from pathlib import Path
from typing import cast

import pytest

import loushang.harness.resources.packages._private_tree_windows as native
from loushang.foundation.windows_private_acl import WindowsPrivateDirectoryAcl
from loushang.harness.package_product._coding_private_snapshot import (
    CodingArchPrivateDataMemberV1,
    CodingArchPrivateDataTargetSnapshotV1,
    _identity,
)
from loushang.harness.package_product._coding_windows_private_target import _native_io
from loushang.harness.plugin_management._arch_private_data_records import (
    CodingWindowsArchBackupArchiveSnapshotV1,
)
from loushang.harness.resources.packages.plugin_lifecycle.windows_quarantine import (
    open_windows_directory,
)


def test_expiry_manifest_must_keep_original_identity_and_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw = b'{"receipt":"bounded"}\n'
    path = tmp_path / "manifest.json"
    path.write_bytes(raw)
    member = CodingArchPrivateDataMemberV1(
        "manifest.json", "file", _identity(path.stat()), sha256(raw).hexdigest()
    )
    archive = CodingWindowsArchBackupArchiveSnapshotV1(
        root_path_digest=sha256(b"archive").hexdigest(),
        root_identity=(1, 3, stat.S_IFDIR | 0o700, 0, 1),
        files=CodingArchPrivateDataTargetSnapshotV1(
            root_path_digest=sha256(b"archive/files").hexdigest(),
            root_identity=(1, 2, stat.S_IFDIR | 0o700, 0, 1),
            members=(),
        ),
        manifest=member,
    )

    class FakeAcl:
        def validate(self, descriptor: int) -> None:
            return None

    monkeypatch.setattr(
        type(_native_io), "require_simple_metadata", lambda *a, **k: None
    )
    monkeypatch.setattr(
        native, "windows_regular_file_stream_names", lambda fd: ("::$DATA",)
    )
    monkeypatch.setattr(native, "windows_stat_at", lambda fd, name: path.stat())
    acl = cast(WindowsPrivateDirectoryAcl, FakeAcl())
    original = path.stat()
    parent_fd = (
        open_windows_directory(tmp_path)
        if os.name == "nt"
        else os.open(tmp_path, os.O_RDONLY)
    )
    try:
        descriptor = os.open(path, os.O_RDONLY)
        try:
            _native_io.require_expiry_manifest(
                descriptor,
                parent_fd,
                archive.manifest,
                acl,
                manifest_name="manifest.json",
            )
        finally:
            os.close(descriptor)
        path.write_bytes(b'{"receipt":"changed"}\n')
        os.utime(path, ns=(original.st_atime_ns, original.st_mtime_ns))
        assert _identity(path.stat()) == member.identity
        descriptor = os.open(path, os.O_RDONLY)
        try:
            with pytest.raises(ValueError, match="manifest changed"):
                _native_io.require_expiry_manifest(
                    descriptor,
                    parent_fd,
                    archive.manifest,
                    acl,
                    manifest_name="manifest.json",
                )
        finally:
            os.close(descriptor)
        replacement = tmp_path / "replacement"
        replacement.write_bytes(raw)
        os.replace(replacement, path)
        assert _identity(path.stat()) != member.identity
        descriptor = os.open(path, os.O_RDONLY)
        try:
            with pytest.raises(ValueError, match="manifest changed"):
                _native_io.require_expiry_manifest(
                    descriptor,
                    parent_fd,
                    archive.manifest,
                    acl,
                    manifest_name="manifest.json",
                )
        finally:
            os.close(descriptor)
    finally:
        os.close(parent_fd)
