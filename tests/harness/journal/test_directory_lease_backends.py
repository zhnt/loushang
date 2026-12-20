"""Platform adapter selection for retained directory writer leases."""

from __future__ import annotations

import sys

import pytest

from loushang.harness.journal._directory_lease import (
    DirectoryWriterError,
    DirectoryWriterLease,
)
from loushang.harness.journal._directory_lease_backends import (
    PosixDirectoryLeaseBackend,
    UnsupportedDirectoryLeaseBackend,
)


def test_posix_backend_supports_rooted_io_on_linux_and_darwin() -> None:
    backend = PosixDirectoryLeaseBackend()
    assert backend.supports_rooted_io is sys.platform.startswith(("linux", "darwin"))


def test_unsupported_backend_fails_closed(tmp_path) -> None:
    backend = UnsupportedDirectoryLeaseBackend()
    assert backend.supports_rooted_io is False
    with pytest.raises(DirectoryWriterError, match="directory_writer:unsupported"):
        backend.check_supported(DirectoryWriterError)
    with pytest.raises(DirectoryWriterError, match="directory_writer:unsupported"):
        backend.borrow_root_io(
            DirectoryWriterLease(tmp_path, "owner", "authority"),
            root=tmp_path,
            owner_id="owner",
            authority_id="authority",
            directory_bindings=(),
            error_type=DirectoryWriterError,
        )
