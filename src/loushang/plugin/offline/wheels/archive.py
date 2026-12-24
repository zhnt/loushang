"""Encode deterministic Wheel archives and publish new author artifacts."""

from __future__ import annotations

import csv
import io
import re
import stat
import zipfile
from base64 import urlsafe_b64encode
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path
from typing import NamedTuple

_AUTHOR_PLUGIN_ID_PATTERN = r"[a-z][a-z0-9]*"
_AUTHOR_VERSION_PATTERN = r"[0-9]+(?:\.[0-9]+){0,2}"
_AUTHOR_PLUGIN_ID = re.compile(rf"{_AUTHOR_PLUGIN_ID_PATTERN}\Z")
_AUTHOR_VERSION = re.compile(rf"{_AUTHOR_VERSION_PATTERN}\Z")

AUTHORED_DATA_WHEEL_TAG = "py3-none-any"
AUTHORED_DATA_WHEEL_FILENAME_PATTERN = re.compile(
    rf"(?P<plugin>{_AUTHOR_PLUGIN_ID_PATTERN})-(?P<version>{_AUTHOR_VERSION_PATTERN})"
    rf"-{AUTHORED_DATA_WHEEL_TAG}\.whl\Z"
)
AUTHORED_DATA_WHEEL_FILENAME_LIMIT = 180
AUTHORED_DATA_WHEEL_MAX_BYTES = 2 * 1024 * 1024


def require_author_wheel_identity(plugin_id: str, version: str, *, label: str) -> None:
    """Validate the identifier and numeric version used by bounded author profiles."""
    if not isinstance(plugin_id, str) or _AUTHOR_PLUGIN_ID.fullmatch(plugin_id) is None:
        raise ValueError(f"{label} Plugin ID must be simple lowercase ASCII")
    if not isinstance(version, str) or _AUTHOR_VERSION.fullmatch(version) is None:
        raise ValueError(f"{label} version must be numeric")


def distribution_wheel_headers(
    generator: str | None = None, *, purelib: bool = True, tag: str = "py3-none-any"
) -> bytes:
    generator_line = "" if generator is None else f"Generator: {generator}\n"
    return (
        f"Wheel-Version: 1.0\n{generator_line}"
        f"Root-Is-Purelib: {str(purelib).lower()}\nTag: {tag}\n\n"
    ).encode("utf-8")


def pack_distribution_wheel(
    files: dict[str, bytes],
    *,
    distribution: str,
    version: str,
    wheel_metadata: bytes,
    dist_info: str | None = None,
    metadata_version: str = "2.1",
    metadata_encoding: str = "ascii",
    requires_dist: tuple[str, ...] = (),
    compression: int = zipfile.ZIP_STORED,
    tree_limit: tuple[int, str] | None = None,
    artifact_limit: tuple[int, str] | None = None,
    is_executable: Callable[[str], bool] | None = None,
) -> bytes:
    """Assemble a distribution's metadata and apply both budgets to the final members."""
    if dist_info is None:
        dist_info = f"{distribution}-{version}.dist-info"
    dependencies = "".join(f"Requires-Dist: {pin}\n" for pin in requires_dist)
    files[f"{dist_info}/METADATA"] = (
        f"Metadata-Version: {metadata_version}\nName: {distribution}\n"
        f"Version: {version}\n{dependencies}\n"
    ).encode(metadata_encoding)
    files[f"{dist_info}/WHEEL"] = wheel_metadata
    wheel = pack_wheel_archive(
        files,
        dist_info=dist_info,
        compression=compression,
        tree_limit=tree_limit,
        is_executable=is_executable,
    )
    if artifact_limit is not None and len(wheel) > artifact_limit[0]:
        raise ValueError(artifact_limit[1])
    return wheel


def pack_wheel_archive(
    files: dict[str, bytes],
    *,
    dist_info: str,
    compression: int = zipfile.ZIP_STORED,
    tree_limit: tuple[int, str] | None = None,
    is_executable: Callable[[str], bool] | None = None,
) -> bytes:
    """Add RECORD and encode the sorted members with stable times and modes."""
    record = io.StringIO(newline="")
    writer = csv.writer(record, lineterminator="\n")
    for name, body in sorted(files.items()):
        digest = urlsafe_b64encode(sha256(body).digest()).rstrip(b"=").decode("ascii")
        writer.writerow((name, f"sha256={digest}", str(len(body))))
    record_name = f"{dist_info}/RECORD"
    writer.writerow((record_name, "", ""))
    files[record_name] = record.getvalue().encode("utf-8")
    if tree_limit is not None and sum(map(len, files.values())) > tree_limit[0]:
        raise ValueError(tree_limit[1])

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=compression) as archive:
        for name, body in sorted(files.items()):
            executable = is_executable is not None and is_executable(name)
            member = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = (
                stat.S_IFREG | (0o755 if executable else 0o644)
            ) << 16
            member.compress_type = compression
            archive.writestr(member, body)
    return output.getvalue()


class AuthoredWheel(NamedTuple):
    """The exact filename and bytes selected by an authoring profile."""

    filename: str
    content: bytes

    def write(self, directory: str | Path) -> Path:
        return write_new_wheel(Path(directory), self.filename, self.content)


def write_new_wheel(directory: Path, filename: str, wheel: bytes) -> Path:
    """Publish prepared bytes using the author's exclusive-create contract."""
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / filename
    with target.open("xb") as output:
        output.write(wheel)
    return target
