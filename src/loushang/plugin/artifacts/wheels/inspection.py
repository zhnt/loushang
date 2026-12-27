"""Bounded Wheel inspection without acquisition or extraction."""

from __future__ import annotations

import base64
import csv
import io
import os
import re
import stat
import struct
import time
import unicodedata
import zipfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from email.parser import BytesParser
from email.policy import compat32
from hashlib import new as new_digest
from hashlib import sha256
from typing import BinaryIO, Literal, NoReturn

PACKAGE_INSPECTION_BUDGET_VERSION = 1
InspectionStage = Literal["inspecting", "extracted"]

_EOCD = struct.Struct("<4s4H2LH")
_CENTRAL = struct.Struct("<4s6H3L5H2L")
_LOCAL = struct.Struct("<4s5H3L2H")
_SUPPORTED_COMPRESSION = {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}
_SUPPORTED_HASHES = {"sha256", "sha384", "sha512"}
_SAFE_WHEEL_PART = re.compile(r"[A-Za-z0-9_.!+]+\Z")
_SAFE_TAG_PART = re.compile(r"[A-Za-z0-9_.]+\Z")
_WINDOWS_RESERVED = {
    "aux",
    "con",
    "nul",
    "prn",
    *(f"com{index}" for index in range(1, 10)),
    *(f"lpt{index}" for index in range(1, 10)),
}


class PackageWheelVerificationError(RuntimeError):
    """Bounded, secret-free archive or wheel rejection."""

    def __init__(
        self,
        message: str,
        *,
        code: str,
        stage: InspectionStage,
        consumed_bytes: int = 0,
        rejection_code: str | None = None,
        rejection_stage: InspectionStage | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.stage = stage
        self.retryable = False
        self.consumed_bytes = consumed_bytes
        self.rejection_code = rejection_code
        self.rejection_stage = rejection_stage
        if (rejection_code is None) != (rejection_stage is None):
            raise ValueError("Cleanup debt must retain the complete rejection")
        if code == "package_quarantine_cleanup_retryable":
            if rejection_code is None or rejection_stage is None:
                raise ValueError("Cleanup debt requires its original rejection")
        elif rejection_code is not None or rejection_stage is not None:
            raise ValueError("Only cleanup debt may carry an original rejection")


@dataclass(frozen=True, slots=True)
class InspectionLimits:
    max_entries: int = 4096
    max_total_expanded_bytes: int = 512 * 1024 * 1024
    max_entry_expanded_bytes: int = 128 * 1024 * 1024
    max_path_length: int = 1024
    max_path_component_length: int = 255
    max_path_components: int = 64
    max_metadata_bytes: int = 4 * 1024 * 1024
    max_wall_time_ms: int = 30_000
    budget_version: int = PACKAGE_INSPECTION_BUDGET_VERSION

    def __post_init__(self) -> None:
        for value, name in (
            (self.max_entries, "entry budget"),
            (self.max_total_expanded_bytes, "total expansion budget"),
            (self.max_entry_expanded_bytes, "entry expansion budget"),
            (self.max_path_length, "path length budget"),
            (self.max_path_component_length, "path component length budget"),
            (self.max_path_components, "path component budget"),
            (self.max_metadata_bytes, "metadata budget"),
            (self.max_wall_time_ms, "inspection wall-clock budget"),
        ):
            require_positive(value, name=name)
        if self.budget_version != PACKAGE_INSPECTION_BUDGET_VERSION:
            raise ValueError("Unsupported Package inspection budget")


@dataclass(frozen=True, slots=True)
class WheelIdentity:
    distribution: str
    version: str
    dist_info: str
    filename_tags: frozenset[str]


@dataclass(frozen=True, slots=True)
class ArchiveEntry:
    name: str
    canonical_parts: tuple[str, ...]
    is_directory: bool
    compression: int
    crc32: int
    compressed_size: int
    expanded_size: int
    local_offset: int
    data_offset: int
    data_end: int
    executable: bool = False


@dataclass(frozen=True, slots=True)
class ContentEvidence:
    digests: Mapping[str, Mapping[str, bytes]]
    sizes: Mapping[str, int]
    metadata: Mapping[str, bytes]
    expanded_bytes: int


@dataclass(frozen=True, slots=True)
class PackageMetadataClaims:
    requires_dist: tuple[str, ...]
    requires_python: str | None
    provides_extra: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class InspectedWheelSourceV1:
    """Inert, complete archive proof before a Source is pinned to Product."""

    distribution: str
    version: str
    artifact_digest: str
    wheel_metadata_digest: str
    package_metadata_digest: str
    record_digest: str
    requires_dist: tuple[str, ...]
    requires_python: str | None
    provides_extra: tuple[str, ...]


def inspect_archive_stream(
    artifact: BinaryIO,
    *,
    identity: WheelIdentity,
    artifact_size: int,
    budgets: InspectionLimits,
    started_at: float,
    clock: Callable[[], float],
) -> tuple[
    tuple[ArchiveEntry, ...],
    tuple[str, str, str],
    ContentEvidence,
    PackageMetadataClaims,
]:
    """Inspect the borrowed stream without extracting or granting custody."""
    return _inspect_stream(
        artifact,
        identity=identity,
        artifact_size=artifact_size,
        budgets=budgets,
        started_at=started_at,
        clock=clock,
        members=None,
    )


def _inspect_stream(
    artifact: BinaryIO,
    *,
    identity: WheelIdentity,
    members: dict[str, bytes] | None,
    artifact_size: int,
    budgets: InspectionLimits,
    started_at: float,
    clock: Callable[[], float],
) -> tuple[
    tuple[ArchiveEntry, ...],
    tuple[str, str, str],
    ContentEvidence,
    PackageMetadataClaims,
]:
    """Inspect the borrowed stream without extracting or granting custody."""
    entries = _preflight_archive(
        artifact,
        artifact_size=artifact_size,
        budgets=budgets,
        started_at=started_at,
        clock=clock,
    )
    required = _required_metadata_entries(entries, identity)
    if (
        members is not None
        and sum(entry.expanded_size for entry in entries) > 1024 * 1024
    ):
        # Larger custom budgets retain the original second profile read.
        members = None
    content = _verify_archive_content(
        artifact,
        entries=entries,
        required_metadata=required,
        members=members,
        budgets=budgets,
        started_at=started_at,
        clock=clock,
    )
    claims = _verify_wheel_metadata(
        identity,
        wheel_bytes=content.metadata[required[0]],
        package_bytes=content.metadata[required[1]],
    )
    _verify_record(
        record_path=required[2],
        record_bytes=content.metadata[required[2]],
        entries=entries,
        content=content,
    )
    return entries, required, content, claims


def inspect_package_wheel_bytes(
    body: bytes,
    *,
    wheel_filename: str,
    budgets: InspectionLimits,
    max_artifact_bytes: int,
) -> InspectedWheelSourceV1:
    """Verify a bounded immutable Wheel without acquisition or extraction.

    Source custody does not decide whether the Wheel's tags are compatible
    with a later Product runtime. Transaction admission makes that decision.
    """

    verified = _inspect_bytes(
        body,
        wheel_filename=wheel_filename,
        budgets=budgets,
        max_artifact_bytes=max_artifact_bytes,
        collect=False,
    )
    identity, claims = verified.identity, verified.claims
    required, content = verified.required, verified.content
    return InspectedWheelSourceV1(
        distribution=identity.distribution,
        version=identity.version,
        artifact_digest=sha256(body).hexdigest(),
        wheel_metadata_digest=sha256(content.metadata[required[0]]).hexdigest(),
        package_metadata_digest=sha256(content.metadata[required[1]]).hexdigest(),
        record_digest=sha256(content.metadata[required[2]]).hexdigest(),
        requires_dist=claims.requires_dist,
        requires_python=claims.requires_python,
        provides_extra=claims.provides_extra,
    )


@dataclass(frozen=True, slots=True)
class _VerifiedArchive:
    identity: WheelIdentity
    entries: tuple[ArchiveEntry, ...]
    required: tuple[str, str, str]
    content: ContentEvidence
    claims: PackageMetadataClaims
    members: dict[str, bytes] | None


def _inspect_bytes(
    body: bytes,
    *,
    wheel_filename: str,
    budgets: InspectionLimits,
    max_artifact_bytes: int,
    collect: bool,
) -> _VerifiedArchive:
    if not isinstance(budgets, InspectionLimits):
        raise TypeError("Package inspection budgets are required")
    if type(max_artifact_bytes) is not int or max_artifact_bytes < 1:
        raise ValueError("Maximum Package artifact size is invalid")
    if not isinstance(body, bytes) or not body or len(body) > max_artifact_bytes:
        reject_limit()
    started_at = time.monotonic()
    try:
        identity = parse_wheel_filename(wheel_filename, None)
        members: dict[str, bytes] | None = {} if collect else None
        with io.BytesIO(body) as artifact:
            entries, required, content, claims = _inspect_stream(
                artifact,
                members=members,
                identity=identity,
                artifact_size=len(body),
                budgets=budgets,
                started_at=started_at,
                clock=time.monotonic,
            )
        # Verified archives always contain three metadata members.
        return _VerifiedArchive(
            identity, entries, required, content, claims, members or None
        )
    except PackageWheelVerificationError:
        raise
    except Exception as exc:
        raise PackageWheelVerificationError(
            "Package archive structure is malformed",
            code="package_archive_malformed",
            stage="inspecting",
        ) from exc


def parse_wheel_filename(
    filename: str,
    supported_tags: frozenset[str] | None,
) -> WheelIdentity:
    if (
        not isinstance(filename, str)
        or not filename.endswith(".whl")
        or filename != os.path.basename(filename)
        or "/" in filename
        or "\\" in filename
    ):
        _reject_artifact_type()
    parts = filename[:-4].split("-")
    if len(parts) == 5:
        distribution, version, python_tag, abi_tag, platform_tag = parts
    elif len(parts) == 6:
        distribution, version, build, python_tag, abi_tag, platform_tag = parts
        if not build or not build[0].isdigit() or not _SAFE_WHEEL_PART.fullmatch(build):
            _reject_artifact_type()
    else:
        _reject_artifact_type()
    if (
        not distribution
        or not version
        or not _SAFE_WHEEL_PART.fullmatch(distribution)
        or not _SAFE_WHEEL_PART.fullmatch(version)
        or not all(
            _SAFE_TAG_PART.fullmatch(value)
            for value in (python_tag, abi_tag, platform_tag)
        )
    ):
        _reject_artifact_type()
    filename_tags = frozenset(
        f"{python}-{abi}-{platform}"
        for python in python_tag.split(".")
        for abi in abi_tag.split(".")
        for platform in platform_tag.split(".")
    )
    if supported_tags is not None and not filename_tags & supported_tags:
        _reject_artifact_type()
    canonical_distribution = _canonical_distribution(distribution)
    canonical_version = version.replace("_", "-")
    return WheelIdentity(
        distribution=canonical_distribution,
        version=canonical_version,
        dist_info=f"{distribution}-{version}.dist-info",
        filename_tags=filename_tags,
    )


def _preflight_archive(
    artifact: BinaryIO,
    *,
    artifact_size: int,
    budgets: InspectionLimits,
    started_at: float,
    clock: Callable[[], float],
) -> tuple[ArchiveEntry, ...]:
    if artifact_size < _EOCD.size:
        reject_malformed()
    artifact.seek(artifact_size - _EOCD.size)
    eocd = _read_exact(artifact, _EOCD.size)
    (
        signature,
        disk_number,
        central_disk,
        disk_entries,
        total_entries,
        central_size,
        central_offset,
        comment_length,
    ) = _EOCD.unpack(eocd)
    if signature != b"PK\x05\x06":
        reject_malformed()
    if total_entries > budgets.max_entries:
        reject_limit()
    if (
        disk_number != 0
        or central_disk != 0
        or disk_entries != total_entries
        or total_entries in {0, 0xFFFF}
        or central_size == 0xFFFFFFFF
        or central_offset == 0xFFFFFFFF
        or comment_length != 0
        or central_offset + central_size + _EOCD.size != artifact_size
    ):
        reject_malformed()
    entries: list[ArchiveEntry] = []
    seen: dict[str, bool] = {}
    total_expanded = 0
    metadata_bytes = 0
    cursor = central_offset
    for _index in range(total_entries):
        check_time(started_at, budgets, clock)
        if cursor + _CENTRAL.size > central_offset + central_size:
            reject_malformed()
        artifact.seek(cursor)
        fixed = _read_exact(artifact, _CENTRAL.size)
        values = _CENTRAL.unpack(fixed)
        (
            central_signature,
            version_made,
            version_needed,
            flags,
            compression,
            modified_time,
            modified_date,
            crc32,
            compressed_size,
            expanded_size,
            name_length,
            extra_length,
            file_comment_length,
            start_disk,
            _internal_attributes,
            external_attributes,
            local_offset,
        ) = values
        variable_size = name_length + extra_length + file_comment_length
        cursor += _CENTRAL.size
        if (
            central_signature != b"PK\x01\x02"
            or name_length == 0
            or extra_length != 0
            or file_comment_length != 0
            or start_disk != 0
            or version_needed > 20
            or flags & ~0x800
            or compression not in _SUPPORTED_COMPRESSION
            or cursor + variable_size > central_offset + central_size
        ):
            reject_malformed()
        raw_name = _read_exact(artifact, name_length)
        cursor += variable_size
        metadata_bytes += _CENTRAL.size + variable_size
        if metadata_bytes > budgets.max_metadata_bytes:
            reject_limit()
        name = _decode_zip_name(raw_name, flags)
        canonical_parts, is_directory = _validate_archive_path(name, budgets)
        collision_key = "/".join(part.casefold() for part in canonical_parts)
        if collision_key in seen:
            _reject_collision()
        for depth in range(1, len(canonical_parts)):
            ancestor = "/".join(part.casefold() for part in canonical_parts[:depth])
            if ancestor in seen and not seen[ancestor]:
                _reject_collision()
        if not is_directory:
            prefix = collision_key + "/"
            if any(existing.startswith(prefix) for existing in seen):
                _reject_collision()
        seen[collision_key] = is_directory
        _validate_entry_type(
            name=name,
            is_directory=is_directory,
            version_made=version_made,
            external_attributes=external_attributes,
        )
        if (
            expanded_size > budgets.max_entry_expanded_bytes
            or total_expanded + expanded_size > budgets.max_total_expanded_bytes
        ):
            reject_limit()
        total_expanded += expanded_size
        artifact.seek(local_offset)
        local = _read_exact(artifact, _LOCAL.size)
        (
            local_signature,
            local_version,
            local_flags,
            local_compression,
            local_time,
            local_date,
            local_crc32,
            local_compressed_size,
            local_expanded_size,
            local_name_length,
            local_extra_length,
        ) = _LOCAL.unpack(local)
        local_name = _read_exact(artifact, local_name_length)
        if (
            local_signature != b"PK\x03\x04"
            or local_version != version_needed
            or local_flags != flags
            or local_compression != compression
            or local_time != modified_time
            or local_date != modified_date
            or local_crc32 != crc32
            or local_compressed_size != compressed_size
            or local_expanded_size != expanded_size
            or local_name != raw_name
            or local_extra_length != 0
        ):
            reject_malformed()
        data_offset = local_offset + _LOCAL.size + local_name_length
        data_end = data_offset + compressed_size
        if data_end > central_offset:
            reject_malformed()
        entries.append(
            ArchiveEntry(
                name=name,
                canonical_parts=canonical_parts,
                is_directory=is_directory,
                compression=compression,
                crc32=crc32,
                compressed_size=compressed_size,
                expanded_size=expanded_size,
                local_offset=local_offset,
                data_offset=data_offset,
                data_end=data_end,
                executable=bool((external_attributes >> 16) & 0o111),
            )
        )
    if cursor != central_offset + central_size:
        reject_malformed()
    expected_offset = 0
    for entry in sorted(entries, key=lambda value: value.local_offset):
        if entry.local_offset != expected_offset:
            reject_malformed()
        expected_offset = entry.data_end
    if expected_offset != central_offset:
        reject_malformed()
    return tuple(entries)


def _required_metadata_entries(
    entries: tuple[ArchiveEntry, ...],
    identity: WheelIdentity,
) -> tuple[str, str, str]:
    wheel_path = f"{identity.dist_info}/WHEEL"
    metadata_path = f"{identity.dist_info}/METADATA"
    record_path = f"{identity.dist_info}/RECORD"
    names = {entry.name for entry in entries if not entry.is_directory}
    if not {wheel_path, metadata_path, record_path} <= names:
        _reject_wheel_metadata()
    for entry in entries:
        for component in entry.name.rstrip("/").split("/"):
            if component.endswith(".dist-info") and component != identity.dist_info:
                _reject_wheel_metadata()
    return wheel_path, metadata_path, record_path


def _verify_archive_content(
    artifact: BinaryIO,
    *,
    entries: tuple[ArchiveEntry, ...],
    required_metadata: tuple[str, str, str],
    members: dict[str, bytes] | None,
    budgets: InspectionLimits,
    started_at: float,
    clock: Callable[[], float],
) -> ContentEvidence:
    artifact.seek(0)
    digests: dict[str, dict[str, bytes]] = {}
    sizes: dict[str, int] = {}
    metadata: dict[str, bytes] = {}
    expanded_total = 0
    try:
        with zipfile.ZipFile(artifact, "r") as archive:
            infos = archive.infolist()
            if len(infos) != len(entries):
                reject_malformed()
            raw_by_name = {entry.name: entry for entry in entries}
            if len(raw_by_name) != len(entries):
                _reject_collision()
            for info in infos:
                check_time(started_at, budgets, clock)
                entry = raw_by_name.get(info.filename)
                if (
                    entry is None
                    or info.compress_type != entry.compression
                    or info.CRC != entry.crc32
                    or info.compress_size != entry.compressed_size
                    or info.file_size != entry.expanded_size
                    or info.is_dir() != entry.is_directory
                ):
                    reject_malformed()
                if entry.is_directory:
                    continue
                hashers = {name: new_digest(name) for name in _SUPPORTED_HASHES}
                byte_count = 0
                is_metadata = entry.name in required_metadata
                captured = bytearray() if is_metadata or members is not None else None
                with archive.open(info, "r") as source:
                    while chunk := source.read(64 * 1024):
                        check_time(started_at, budgets, clock)
                        byte_count += len(chunk)
                        expanded_total += len(chunk)
                        if (
                            byte_count > budgets.max_entry_expanded_bytes
                            or expanded_total > budgets.max_total_expanded_bytes
                            or byte_count > entry.expanded_size
                        ):
                            reject_limit()
                        for hasher in hashers.values():
                            hasher.update(chunk)
                        if captured is not None:
                            if (
                                is_metadata
                                and len(captured) + len(chunk)
                                > budgets.max_metadata_bytes
                            ):
                                reject_limit()
                            captured.extend(chunk)
                if byte_count != entry.expanded_size:
                    reject_malformed()
                sizes[entry.name] = byte_count
                digests[entry.name] = {
                    name: hasher.digest() for name, hasher in hashers.items()
                }
                if captured is not None:
                    value = bytes(captured)
                    if is_metadata:
                        metadata[entry.name] = value
                    if members is not None:
                        members[entry.name] = value
    except PackageWheelVerificationError:
        raise
    except (OSError, EOFError, RuntimeError, zipfile.BadZipFile):
        reject_malformed()
    if set(metadata) != set(required_metadata):
        _reject_wheel_metadata()
    if sum(map(len, metadata.values())) > budgets.max_metadata_bytes:
        reject_limit()
    return ContentEvidence(
        digests=digests,
        sizes=sizes,
        metadata=metadata,
        expanded_bytes=expanded_total,
    )


def _verify_wheel_metadata(
    identity: WheelIdentity,
    *,
    wheel_bytes: bytes,
    package_bytes: bytes,
) -> PackageMetadataClaims:
    try:
        wheel = BytesParser(policy=compat32).parsebytes(wheel_bytes, headersonly=True)
        package = BytesParser(policy=compat32).parsebytes(
            package_bytes, headersonly=True
        )
    except (TypeError, ValueError):
        _reject_wheel_metadata()
    wheel_version = _one_header(wheel.get_all("Wheel-Version"))
    root_is_purelib = _one_header(wheel.get_all("Root-Is-Purelib"))
    wheel_tags = frozenset(wheel.get_all("Tag", []))
    if (
        wheel_version not in {"1.0", "1.1"}
        or root_is_purelib.lower() not in {"true", "false"}
        or wheel_tags != identity.filename_tags
    ):
        _reject_wheel_metadata()
    metadata_version = _one_header(package.get_all("Metadata-Version"))
    name = _one_header(package.get_all("Name"))
    version = _one_header(package.get_all("Version"))
    if (
        metadata_version not in {"1.2", "2.0", "2.1", "2.2", "2.3", "2.4"}
        or _canonical_distribution(name) != identity.distribution
        or version.replace("_", "-") != identity.version
    ):
        _reject_wheel_metadata()
    requires_dist = _normalized_metadata_headers(package.get_all("Requires-Dist", []))
    requires_python_values = package.get_all("Requires-Python")
    requires_python = (
        None if requires_python_values is None else _one_header(requires_python_values)
    )
    provides_extra = tuple(
        sorted(
            _canonical_distribution(value)
            for value in _normalized_metadata_headers(
                package.get_all("Provides-Extra", [])
            )
        )
    )
    if len(provides_extra) != len(set(provides_extra)):
        _reject_wheel_metadata()
    return PackageMetadataClaims(
        requires_dist=requires_dist,
        requires_python=requires_python,
        provides_extra=provides_extra,
    )


def _normalized_metadata_headers(values: list[str]) -> tuple[str, ...]:
    normalized: list[str] = []
    for value in values:
        if not isinstance(value, str) or "\x00" in value:
            _reject_wheel_metadata()
        item = re.sub(r"\r?\n[ \t]+", " ", value).strip()
        if not item or "\r" in item or "\n" in item:
            _reject_wheel_metadata()
        normalized.append(item)
    return tuple(sorted(normalized))


def _verify_record(
    *,
    record_path: str,
    record_bytes: bytes,
    entries: tuple[ArchiveEntry, ...],
    content: ContentEvidence,
) -> None:
    try:
        text = record_bytes.decode("utf-8", errors="strict")
        rows = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    except (UnicodeError, csv.Error):
        _reject_record()
    expected_files = {entry.name for entry in entries if not entry.is_directory}
    observed: set[str] = set()
    blank_allowed = {record_path, f"{record_path}.jws", f"{record_path}.p7s"}
    for row in rows:
        if len(row) != 3:
            _reject_record()
        path, encoded_hash, encoded_size = row
        if path not in expected_files or path in observed:
            _reject_record()
        observed.add(path)
        if not encoded_hash and not encoded_size:
            if path not in blank_allowed:
                _reject_record()
            continue
        if not encoded_hash or not encoded_size or not encoded_size.isascii():
            _reject_record()
        if not encoded_size.isdecimal() or str(int(encoded_size)) != encoded_size:
            _reject_record()
        algorithm, separator, encoded = encoded_hash.partition("=")
        if separator != "=" or algorithm not in _SUPPORTED_HASHES or not encoded:
            _reject_record()
        if "=" in encoded:
            _reject_record()
        try:
            padding = "=" * (-len(encoded) % 4)
            expected_digest = base64.b64decode(
                encoded + padding,
                altchars=b"-_",
                validate=True,
            )
        except (ValueError, TypeError):
            _reject_record()
        if (
            content.sizes.get(path) != int(encoded_size)
            or content.digests.get(path, {}).get(algorithm) != expected_digest
        ):
            _reject_record()
    if observed != expected_files:
        _reject_record()


def _validate_archive_path(
    name: str,
    budgets: InspectionLimits,
) -> tuple[tuple[str, ...], bool]:
    if (
        not name
        or "\x00" in name
        or "\\" in name
        or name.startswith("/")
        or name.startswith("//")
        or "//" in name
    ):
        _reject_path()
    is_directory = name.endswith("/")
    raw = name[:-1] if is_directory else name
    if not raw or raw.endswith("/"):
        _reject_path()
    raw_parts = raw.split("/")
    if len(raw_parts) > budgets.max_path_components:
        reject_limit()
    canonical: list[str] = []
    for index, component in enumerate(raw_parts):
        normalized = unicodedata.normalize("NFC", component)
        if (
            not normalized
            or normalized in {".", ".."}
            or normalized.endswith((".", " "))
            or ":" in normalized
            or (index == 0 and re.match(r"[A-Za-z]:", normalized))
            or normalized.split(".", 1)[0].casefold() in _WINDOWS_RESERVED
        ):
            _reject_path()
        if len(normalized) > budgets.max_path_component_length:
            reject_limit()
        canonical.append(normalized)
    canonical_path = "/".join(canonical)
    if len(canonical_path) > budgets.max_path_length:
        reject_limit()
    return tuple(canonical), is_directory


def _validate_entry_type(
    *,
    name: str,
    is_directory: bool,
    version_made: int,
    external_attributes: int,
) -> None:
    create_system = version_made >> 8
    if external_attributes & 0x400:
        _reject_entry_type()
    if create_system == 3:
        mode = external_attributes >> 16 & 0xFFFF
        file_type = stat.S_IFMT(mode)
        permitted = stat.S_IFDIR if is_directory else stat.S_IFREG
        if file_type not in {0, permitted}:
            _reject_entry_type()
    if name.endswith("/") != is_directory:
        _reject_entry_type()


def _decode_zip_name(raw_name: bytes, flags: int) -> str:
    try:
        return raw_name.decode("utf-8" if flags & 0x800 else "cp437", errors="strict")
    except UnicodeError:
        reject_malformed()


def _read_exact(handle: BinaryIO, size: int) -> bytes:
    value = handle.read(size)
    if len(value) != size:
        raise EOFError
    return value


def _one_header(values: list[str] | None) -> str:
    if values is None or len(values) != 1 or not values[0].strip():
        _reject_wheel_metadata()
    value = values[0].strip()
    if "\x00" in value or "\r" in value or "\n" in value:
        _reject_wheel_metadata()
    return value


def _canonical_distribution(value: str) -> str:
    result = re.sub(r"[-_.]+", "-", value).lower()
    if not result or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", result):
        _reject_wheel_metadata()
    return result


def check_time(
    started_at: float,
    budgets: InspectionLimits,
    clock: Callable[[], float],
) -> None:
    if (clock() - started_at) * 1000 > budgets.max_wall_time_ms:
        raise PackageWheelVerificationError(
            "Package inspection exceeded the wall-clock budget",
            code="package_resource_limit_exceeded",
            stage="inspecting",
        )


def reject_malformed() -> NoReturn:
    raise PackageWheelVerificationError(
        "Package archive structure is malformed",
        code="package_archive_malformed",
        stage="inspecting",
    )


def _reject_path() -> NoReturn:
    raise PackageWheelVerificationError(
        "Package archive path is not portable and rooted",
        code="package_archive_path_rejected",
        stage="inspecting",
    )


def _reject_collision() -> NoReturn:
    raise PackageWheelVerificationError(
        "Package archive names collide after platform normalization",
        code="package_archive_name_collision",
        stage="inspecting",
    )


def _reject_entry_type() -> NoReturn:
    raise PackageWheelVerificationError(
        "Package archive entry is not a regular file or directory",
        code="package_archive_entry_type_rejected",
        stage="inspecting",
    )


def reject_limit(*, stage: InspectionStage = "inspecting") -> NoReturn:
    raise PackageWheelVerificationError(
        "Package inspection exceeded a resource budget",
        code="package_resource_limit_exceeded",
        stage=stage,
    )


def _reject_artifact_type() -> NoReturn:
    raise PackageWheelVerificationError(
        "Package artifact is not a compatible wheel",
        code="package_artifact_type_rejected",
        stage="inspecting",
    )


def _reject_wheel_metadata() -> NoReturn:
    raise PackageWheelVerificationError(
        "Wheel metadata does not match the requested artifact",
        code="package_wheel_metadata_invalid",
        stage="inspecting",
    )


def _reject_record() -> NoReturn:
    raise PackageWheelVerificationError(
        "Wheel RECORD does not prove the complete artifact set",
        code="package_wheel_record_invalid",
        stage="extracted",
    )


def require_positive(value: int, *, name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be a positive integer")
