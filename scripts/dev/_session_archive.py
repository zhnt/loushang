"""Offline, non-destructive audit export for legacy plugin journals."""

from __future__ import annotations

import json
import os
import stat
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def _identity(path: Path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"Unsafe journal: {path.name}")
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def export_archive(lifecycle, destination: Path) -> dict:
    """Publish a verified archive only for one stable set of regular files.

    The output is evidence for offline audit. It never changes which store is
    authoritative or grants permission to remove any live journal.
    """
    layout = lifecycle.layout
    journals = journal_sources(lifecycle)
    directory = destination.parent.resolve(strict=True)
    if any(
        directory.is_relative_to(root.resolve())
        for root in (layout.root, layout.package_root)
    ):
        raise ValueError("Keep archives outside plugin authority directories")
    target = directory / destination.name
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    before = {source: _identity(source) for source in journals}
    if before[layout.instance_runtime] is None:
        raise FileNotFoundError(layout.instance_runtime)
    entries = {}
    with tempfile.TemporaryDirectory(dir=directory) as private:
        archive = Path(private) / "journal.zip"
        with ZipFile(
            archive, mode="x", compression=ZIP_DEFLATED, compresslevel=3
        ) as output:
            for source, identity in before.items():
                if identity is None:
                    continue
                digest = sha256()
                remaining = identity[2]
                fd = os.open(
                    source,
                    os.O_RDONLY
                    | getattr(os, "O_NOFOLLOW", 0)
                    | getattr(os, "O_NONBLOCK", 0),
                )
                with (
                    os.fdopen(fd, "rb") as reader,
                    output.open(source.name, "w", force_zip64=True) as writer,
                ):
                    status = os.fstat(reader.fileno())
                    if (status.st_dev, status.st_ino) != identity[:2]:
                        raise RuntimeError("Journal was replaced before export")
                    while remaining:
                        block = reader.read(min(1 << 20, remaining))
                        if not block:
                            raise RuntimeError("Journal was truncated during export")
                        digest.update(block)
                        writer.write(block)
                        remaining -= len(block)
                entries[source.name] = dict(
                    bytes=identity[2], sha256=digest.hexdigest()
                )
            manifest = dict(version=1, scope=layout.scope_id, journals=entries)
            output.writestr("manifest.json", json.dumps(manifest, sort_keys=True))
        archive.chmod(0o600)
        if any(_identity(path) != identity for path, identity in before.items()):
            raise RuntimeError("Journal changed during export; retry in a quiet window")
        with ZipFile(archive) as check:
            if json.loads(check.read("manifest.json")) != manifest:
                raise ValueError("Archive manifest mismatch")
            for name, expected in entries.items():
                with check.open(name) as member:
                    digest = sha256()
                    while block := member.read(1 << 20):
                        digest.update(block)
                if (
                    check.getinfo(name).file_size != expected["bytes"]
                    or digest.hexdigest() != expected["sha256"]
                ):
                    raise ValueError("Archive verification failed")
        with archive.open("rb") as stream:
            os.fsync(stream.fileno())
        os.link(archive, target)
        if os.name == "posix":
            directory_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    return dict(path=str(target), journals=len(entries), bytes=target.stat().st_size)


def journal_sources(lifecycle):
    layout = lifecycle.layout
    journals = (
        layout.instance_runtime,
        layout.owner_generation_evidence,
        layout.desired_state,
        layout.enablement_migration,
        layout.management_operations,
        layout.retirement_intents,
        layout.retirement_sets,
        layout.package_lifecycle,
        layout.package_gc_reservations,
        lifecycle.security.path,
    )
    if any(source.parent != layout.root for source in journals):
        raise ValueError("Expected only direct lifecycle journal children")
    return journals
