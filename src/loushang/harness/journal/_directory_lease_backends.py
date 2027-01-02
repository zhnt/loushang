"""Platform adapters for retained directory writer leases."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from pathlib import Path

    from ._directory_lease import DirectoryWriterLease
    from ._rooted_io import RootedFileIO


class DirectoryLeaseBackend(Protocol):
    """Platform-specific physical custody behind the neutral lease protocol."""

    supports_rooted_io: bool

    def check_supported(self, error_type: type[Exception]) -> None: ...
    def borrow_root_io(
        self,
        lease: DirectoryWriterLease,
        *,
        root: Path,
        owner_id: str,
        authority_id: str,
        directory_bindings: tuple[tuple[tuple[int, int], str, tuple[int, int]], ...],
        error_type: type[Exception],
    ) -> RootedFileIO: ...


class PosixDirectoryLeaseBackend:
    """POSIX ``flock`` + ``dir_fd`` backend (Linux and Darwin)."""

    supports_rooted_io = sys.platform.startswith(("linux", "darwin"))

    def check_supported(self, error_type: type[Exception]) -> None:
        if not sys.platform.startswith(("linux", "darwin")):
            raise error_type("unsupported")

    def borrow_root_io(
        self,
        lease: DirectoryWriterLease,
        *,
        root: Path,
        owner_id: str,
        authority_id: str,
        directory_bindings: tuple[tuple[tuple[int, int], str, tuple[int, int]], ...],
        error_type: type[Exception],
    ) -> RootedFileIO:
        if not self.supports_rooted_io:
            raise error_type("unsupported")
        from loushang.harness.journal._rooted_io import RootedFileIO

        lease._enter()
        try:
            if lease._closing or not lease._held or lease._claim_owner is not None:
                raise error_type("closed")
            if (
                lease._canonical != root
                or lease._owner_id != owner_id
                or lease._authority_id != authority_id
            ):
                raise error_type("conflict")
            return RootedFileIO(
                root,
                lease._fds["root"],
                directory_bindings=directory_bindings,
            )
        finally:
            lease._mutex.release()


class UnsupportedDirectoryLeaseBackend:
    """Fail-closed backend for platforms without a verified lease adapter."""

    supports_rooted_io = False

    def check_supported(self, error_type: type[Exception]) -> None:
        raise error_type("unsupported")

    def borrow_root_io(
        self,
        lease: DirectoryWriterLease,
        *,
        root: Path,
        owner_id: str,
        authority_id: str,
        directory_bindings: tuple[tuple[tuple[int, int], str, tuple[int, int]], ...],
        error_type: type[Exception],
    ) -> RootedFileIO:
        raise error_type("unsupported")


def default_directory_lease_backend() -> DirectoryLeaseBackend:
    if sys.platform.startswith(("linux", "darwin")):
        return PosixDirectoryLeaseBackend()
    return UnsupportedDirectoryLeaseBackend()
