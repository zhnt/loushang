"""Bounded checks for inert data-resource Wheels."""

from __future__ import annotations

import zipfile
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from re import Pattern
from typing import NoReturn

from loushang.plugin.artifacts.files.input_capture import (
    VISIBLE_REVISION,
    capture_authoring_input,
)
from loushang.plugin.artifacts.wheels.inspection import (
    InspectionLimits,
    PackageWheelVerificationError,
    _inspect_bytes,
)
from loushang.plugin.artifacts.wheels.resources import (
    WheelResource,
    data_wheel_required_files,
    read_data_wheel_resource_declaration,
    read_document_group,
    require_data_wheel_body,
)
from loushang.plugin.protocol.resource_item import ResourceItemPayload


class _ProfileRefusal(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class DataWheelIdentity:
    plugin_id: str
    version: str
    digest: str


@dataclass(frozen=True, slots=True)
class DataWheelRefusal:
    code: str
    identity: DataWheelIdentity | None = None


@dataclass(frozen=True, slots=True)
class DataWheelFacts:
    identity: DataWheelIdentity
    kind: str
    contribution_id: str
    resource_name: str
    resources: tuple[WheelResource, ...] = ()


def check_data_wheel(
    source: Path,
    *,
    wheel_name: Pattern[str],
    filename_limit: int,
    maximum_bytes: int,
    supported_kinds: frozenset[str],
    error_prefix: str,
    inspection_budget: InspectionLimits,
) -> DataWheelFacts | DataWheelRefusal:
    """Capture once and preserve identity for every refusal after capture."""
    match = wheel_name.fullmatch(source.name)
    if match is None or len(source.name) > filename_limit:
        return DataWheelRefusal(f"{error_prefix}_filename_unsupported")
    try:
        code = f"{error_prefix}_source_unsafe"
        body = capture_authoring_input(
            source,
            maximum_bytes=maximum_bytes,
            checks=VISIBLE_REVISION,
            invalid_input=code,
            changed_before_read=code,
            changed_during_read=code,
            refusal=_ProfileRefusal,
        )
    except (OSError, _ProfileRefusal):
        return DataWheelRefusal(f"{error_prefix}_source_unsafe")
    digest = sha256(body).hexdigest()
    identity = DataWheelIdentity(match["plugin"], match["version"], digest)
    try:
        inspected = _inspect_bytes(
            body,
            wheel_filename=source.name,
            budgets=inspection_budget,
            collect=True,
            max_artifact_bytes=maximum_bytes,
        )
    except PackageWheelVerificationError as error:
        return DataWheelRefusal(error.code, identity)
    if (
        inspected.identity.distribution != match["plugin"]
        or inspected.identity.version != match["version"]
        or inspected.claims.requires_dist
        or inspected.claims.provides_extra
    ):
        return DataWheelRefusal(f"{error_prefix}_profile_unsupported", identity)
    try:
        def reject() -> NoReturn:
            raise _ProfileRefusal(f"{error_prefix}_profile_unsupported")

        if any(entry.is_directory for entry in inspected.entries):
            reject()
        files = inspected.members
        if files is None:
            with BytesIO(body) as stream, zipfile.ZipFile(stream) as archive:
                files = {item.filename: archive.read(item) for item in archive.infolist()}
        if len(files) > 6:
            if any(entry.executable for entry in inspected.entries):
                reject()
            items = read_document_group(
                files, plugin_id=identity.plugin_id, version=identity.version, reject=reject
            )
            if any(item.kind not in supported_kinds for item in items):
                reject()
            return DataWheelFacts(identity, "bundle", "", "", items)
        kind, contribution_id, resource_name = _check_data_profile(
            files,
            match["plugin"],
            match["version"],
            supported_kinds=supported_kinds,
            error=f"{error_prefix}_profile_unsupported",
        )
    except (ValueError, KeyError, TypeError, zipfile.BadZipFile, UnicodeError):
        return DataWheelRefusal(f"{error_prefix}_profile_unsupported", identity)
    return DataWheelFacts(identity, kind, contribution_id, resource_name)


def _check_data_profile(
    files: dict[str, bytes],
    plugin_id: str,
    version: str,
    *,
    supported_kinds: frozenset[str],
    error: str,
) -> tuple[str, str, str]:
    root = plugin_id
    fixed = data_wheel_required_files(root, version)
    if not fixed <= files.keys() or len(files) != 6:
        raise _ProfileRefusal(error)

    def reject() -> NoReturn:
        raise _ProfileRefusal(error)

    reservation, document = read_data_wheel_resource_declaration(
        files,
        root=root,
        plugin_id=plugin_id,
        version=version,
        reject=reject,
    )
    if len(document.declarations) != 1:
        reject()
    declaration = document.declarations[0]
    payload = ResourceItemPayload.from_dict(dict(declaration.payload))
    kind = payload.resource_kind
    if kind not in {"skill", "prompt"} or kind not in supported_kinds:
        reject()
    if kind == "skill" and (
        not payload.locator.startswith("skills/")
        or len(payload.locator.split("/")) != 2
    ):
        reject()
    expected_body = require_data_wheel_body(
        payload,
        root, files.keys() - fixed, reject=reject
    )
    files[expected_body].decode("utf-8")
    path = payload.relative_path
    return kind, reservation.contribution_id, path.name if kind == "skill" else path.stem
