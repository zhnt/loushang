"""Product-neutral bounded regular-file capture below one trusted directory."""

from __future__ import annotations

import os
import stat
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


class ResourceReadBudgetExceeded(RuntimeError):
    """A discardable preview exceeded its byte budget; authority is unchanged."""

    reason_code = "resource.preview_byte_budget_exceeded"


class ContainedFileCaptureError(OSError):
    def __init__(self, message: str, *, code: str, path: Path) -> None:
        super().__init__(message)
        self.code = code
        self.path = path


@dataclass(frozen=True, slots=True)
class CapturedRegularFile:
    path: Path
    relative_path: str
    body: bytes
    device: int
    inode: int
    mtime_ns: int
    ctime_ns: int

    def is_current(self, path: Path) -> bool:
        """Check observable version facts without reading the file again."""
        try:
            current = path.lstat()
        except OSError:
            return False
        return (
            self.path == path
            and stat.S_ISREG(current.st_mode)
            and not _is_link_or_reparse(current)
            and self.device == current.st_dev
            and self.inode == current.st_ino
            and len(self.body) == current.st_size
            and self.mtime_ns == current.st_mtime_ns
            and self.ctime_ns == current.st_ctime_ns
        )


def _is_link_or_reparse(metadata: os.stat_result) -> bool:
    return stat.S_ISLNK(metadata.st_mode) or bool(
        getattr(metadata, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def capture_contained_directory_identity(base: Path, relative: Path) -> tuple[int, int]:
    """Pin the automatic namespace below its admitted base without following links."""
    canonical = _canonical_relative_path(relative.as_posix())
    if os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"):
        flags = (
            os.O_RDONLY
            | getattr(os, "O_DIRECTORY", 0)
            | getattr(os, "O_CLOEXEC", 0)
            | os.O_NOFOLLOW
        )
        opened: list[int] = []
        try:
            current = os.open(base, flags)
            opened.append(current)
            for part in canonical.parts:
                current = os.open(part, flags, dir_fd=current)
                opened.append(current)
            metadata = os.fstat(current)
            if not stat.S_ISDIR(metadata.st_mode):
                raise ValueError("Skill root is not a directory")
            return metadata.st_dev, metadata.st_ino
        finally:
            for descriptor in reversed(opened):
                with suppress(OSError):
                    os.close(descriptor)
    # Portable fallback pins each observed directory identity and validates again.
    current_path = base
    observed = []
    for part in ("", *canonical.parts):
        current_path = current_path / part
        metadata = current_path.lstat()
        if not stat.S_ISDIR(metadata.st_mode) or _is_link_or_reparse(metadata):
            raise ValueError("Skill namespace must contain directories without links")
        observed.append((current_path, metadata.st_dev, metadata.st_ino))
    for path, device, inode in observed:
        metadata = path.lstat()
        if (
            not stat.S_ISDIR(metadata.st_mode)
            or _is_link_or_reparse(metadata)
            or (metadata.st_dev, metadata.st_ino)
            != (
                device,
                inode,
            )
        ):
            raise ValueError("Skill namespace identity changed")
    return observed[-1][1:]


def capture_contained_regular_file(
    root: str | Path,
    relative_path: str | PurePosixPath,
    *,
    max_bytes: int,
    read_probe: Callable[[], None] | None = None,
    expected_file_identity: tuple[int, int] | None = None,
    expected_root_identity: tuple[int, int] | None = None,
    read_charge: Callable[[int], None] | None = None,
) -> CapturedRegularFile:
    """Open below ``root`` without following links and read at most limit+1."""

    if type(max_bytes) is not int or max_bytes < 1:
        raise ValueError("Contained file byte limit must be positive")
    if read_probe is not None and not callable(read_probe):
        raise TypeError("Contained file read probe must be callable")
    supplied_root = Path(root)
    _verify_root_identity(supplied_root, expected_root_identity)
    resolved_root = supplied_root.resolve(strict=True)
    _verify_root_identity(resolved_root, expected_root_identity)
    relative = _canonical_relative_path(relative_path)
    display_path = resolved_root / relative
    if os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"):
        return _capture_descriptor_relative(
            resolved_root,
            relative,
            display_path=display_path,
            max_bytes=max_bytes,
            read_probe=read_probe,
            expected_file_identity=expected_file_identity,
            expected_root_identity=expected_root_identity,
            read_charge=read_charge,
        )
    return _capture_portable(
        resolved_root,
        relative,
        display_path=display_path,
        max_bytes=max_bytes,
        read_probe=read_probe,
        expected_file_identity=expected_file_identity,
        expected_root_identity=expected_root_identity,
        read_charge=read_charge,
    )


def _verify_root_identity(root: Path, expected: tuple[int, int] | None) -> None:
    if expected is None:
        return
    metadata = root.lstat()
    if (
        not stat.S_ISDIR(metadata.st_mode)
        or _is_link_or_reparse(metadata)
        or (metadata.st_dev, metadata.st_ino) != expected
    ):
        raise ContainedFileCaptureError(
            "Contained root identity changed",
            code="contained_root_identity_changed",
            path=root,
        )


def _capture_descriptor_relative(
    root: Path,
    relative: PurePosixPath,
    *,
    display_path: Path,
    max_bytes: int,
    read_probe: Callable[[], None] | None,
    expected_file_identity: tuple[int, int] | None,
    expected_root_identity: tuple[int, int] | None,
    read_charge: Callable[[int], None] | None,
) -> CapturedRegularFile:
    directory_flags = (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_DIRECTORY", 0)
        | os.O_NOFOLLOW
    )
    file_flags = (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_BINARY", 0)
        | os.O_NOFOLLOW
    )
    opened: list[int] = []
    try:
        current = os.open(root, directory_flags)
        opened.append(current)
        root_metadata = os.fstat(current)
        if (
            expected_root_identity is not None
            and (root_metadata.st_dev, root_metadata.st_ino) != expected_root_identity
        ):
            raise ContainedFileCaptureError(
                "Contained root identity changed",
                code="contained_root_identity_changed",
                path=root,
            )
        for part in relative.parts[:-1]:
            current = os.open(part, directory_flags, dir_fd=current)
            opened.append(current)
        descriptor = os.open(relative.parts[-1], file_flags, dir_fd=current)
        opened.append(descriptor)
        metadata = os.fstat(descriptor)
        if (
            expected_file_identity is not None
            and (metadata.st_dev, metadata.st_ino) != expected_file_identity
        ):
            raise ContainedFileCaptureError(
                "Observed contained file identity changed",
                code="contained_file_identity_changed",
                path=display_path,
            )
        if not stat.S_ISREG(metadata.st_mode):
            raise ContainedFileCaptureError(
                "Contained path is not a regular file",
                code="contained_file_not_regular",
                path=display_path,
            )
        _verify_root_identity(root, expected_root_identity)
        body = _bounded_read(
            descriptor,
            max_bytes=max_bytes,
            path=display_path,
            read_probe=read_probe,
            read_charge=read_charge,
        )
        after = os.fstat(descriptor)
        if not _same_file_snapshot(metadata, after) or len(body) != metadata.st_size:
            raise ContainedFileCaptureError(
                "Contained file changed while being captured",
                code="contained_file_identity_changed",
                path=display_path,
            )
        return CapturedRegularFile(
            path=display_path,
            relative_path=relative.as_posix(),
            body=body,
            device=metadata.st_dev,
            inode=metadata.st_ino,
            mtime_ns=metadata.st_mtime_ns,
            ctime_ns=metadata.st_ctime_ns,
        )
    except ContainedFileCaptureError:
        raise
    except OSError as exc:
        raise ContainedFileCaptureError(
            "Contained regular file could not be opened",
            code="contained_file_permission_denied"
            if isinstance(exc, PermissionError)
            else "contained_file_unreadable",
            path=display_path,
        ) from exc
    finally:
        for descriptor in reversed(opened):
            with suppress(OSError):
                os.close(descriptor)


def _capture_portable(
    root: Path,
    relative: PurePosixPath,
    *,
    display_path: Path,
    max_bytes: int,
    read_probe: Callable[[], None] | None,
    expected_file_identity: tuple[int, int] | None,
    expected_root_identity: tuple[int, int] | None,
    read_charge: Callable[[int], None] | None,
) -> CapturedRegularFile:
    _verify_root_identity(root, expected_root_identity)
    before = _portable_path_metadata(root, relative, display_path=display_path)
    flags = (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_BINARY", 0)
    )
    descriptor: int | None = None
    try:
        descriptor = os.open(display_path, flags)
        metadata = os.fstat(descriptor)
        if (
            expected_file_identity is not None
            and (metadata.st_dev, metadata.st_ino) != expected_file_identity
        ):
            raise ContainedFileCaptureError(
                "Observed contained file identity changed",
                code="contained_file_identity_changed",
                path=display_path,
            )
        after_open = _portable_path_metadata(
            root,
            relative,
            display_path=display_path,
        )
        if (
            not stat.S_ISREG(metadata.st_mode)
            or (metadata.st_dev, metadata.st_ino) != (before.st_dev, before.st_ino)
            or (metadata.st_dev, metadata.st_ino)
            != (after_open.st_dev, after_open.st_ino)
        ):
            raise ContainedFileCaptureError(
                "Contained file identity changed while opening",
                code="contained_file_identity_changed",
                path=display_path,
            )
        _verify_root_identity(root, expected_root_identity)
        body = _bounded_read(
            descriptor,
            max_bytes=max_bytes,
            path=display_path,
            read_probe=read_probe,
            read_charge=read_charge,
        )
        after_read = os.fstat(descriptor)
        after_path = _portable_path_metadata(
            root,
            relative,
            display_path=display_path,
        )
        if (
            not _same_file_snapshot(metadata, after_read)
            or not _same_file_snapshot(before, after_path)
            or (metadata.st_dev, metadata.st_ino)
            != (after_path.st_dev, after_path.st_ino)
            or len(body) != metadata.st_size
        ):
            raise ContainedFileCaptureError(
                "Contained file changed while being captured",
                code="contained_file_identity_changed",
                path=display_path,
            )
    except ContainedFileCaptureError:
        raise
    except OSError as exc:
        raise ContainedFileCaptureError(
            "Contained regular file could not be opened",
            code="contained_file_permission_denied"
            if isinstance(exc, PermissionError)
            else "contained_file_unreadable",
            path=display_path,
        ) from exc
    finally:
        if descriptor is not None:
            with suppress(OSError):
                os.close(descriptor)
    return CapturedRegularFile(
        path=display_path,
        relative_path=relative.as_posix(),
        body=body,
        device=metadata.st_dev,
        inode=metadata.st_ino,
        mtime_ns=metadata.st_mtime_ns,
        ctime_ns=metadata.st_ctime_ns,
    )


def _portable_path_metadata(
    root: Path,
    relative: PurePosixPath,
    *,
    display_path: Path,
) -> os.stat_result:
    current = root
    final_metadata: os.stat_result | None = None
    for index, part in enumerate(relative.parts):
        current = current / part
        try:
            metadata = current.lstat()
        except OSError as exc:
            raise ContainedFileCaptureError(
                "Contained regular file could not be inspected",
                code="contained_file_unreadable",
                path=display_path,
            ) from exc
        attributes = getattr(metadata, "st_file_attributes", 0)
        reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        if stat.S_ISLNK(metadata.st_mode) or (attributes & reparse_flag):
            raise ContainedFileCaptureError(
                "Contained path must not traverse a link or reparse point",
                code="contained_file_link_rejected",
                path=display_path,
            )
        is_final = index == len(relative.parts) - 1
        if (is_final and not stat.S_ISREG(metadata.st_mode)) or (
            not is_final and not stat.S_ISDIR(metadata.st_mode)
        ):
            raise ContainedFileCaptureError(
                "Contained path is not a regular file below directories",
                code="contained_file_not_regular",
                path=display_path,
            )
        final_metadata = metadata
    assert final_metadata is not None
    return final_metadata


def _bounded_read(
    descriptor: int,
    *,
    max_bytes: int,
    path: Path,
    read_probe: Callable[[], None] | None,
    read_charge: Callable[[int], None] | None,
) -> bytes:
    chunks: list[bytes] = []
    remaining = max_bytes + 1
    while remaining:
        if read_probe is not None:
            read_probe()
        chunk = os.read(descriptor, min(64 * 1024, remaining))
        if not chunk:
            break
        if read_charge is not None:
            read_charge(len(chunk))
        chunks.append(chunk)
        remaining -= len(chunk)
    body = b"".join(chunks)
    if len(body) > max_bytes:
        raise ContainedFileCaptureError(
            "Contained regular file exceeds its byte limit",
            code="contained_file_too_large",
            path=path,
        )
    return body


def _same_file_snapshot(
    before: os.stat_result,
    after: os.stat_result,
) -> bool:
    return (
        stat.S_ISREG(before.st_mode)
        and stat.S_ISREG(after.st_mode)
        and before.st_dev == after.st_dev
        and before.st_ino == after.st_ino
        and before.st_size == after.st_size
        and before.st_mtime_ns == after.st_mtime_ns
        and before.st_ctime_ns == after.st_ctime_ns
    )


def _canonical_relative_path(value: str | PurePosixPath) -> PurePosixPath:
    if not isinstance(value, str | PurePosixPath):
        raise TypeError("Contained file path must be relative")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or not path.parts
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise ValueError("Contained file path must be canonical and relative")
    return path


__all__ = [
    "CapturedRegularFile",
    "ContainedFileCaptureError",
    "capture_contained_regular_file",
]
