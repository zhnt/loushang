"""Bounded author validation for inert data-resource Wheels."""

from __future__ import annotations

import zipfile
from collections.abc import Callable
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from re import Pattern
from typing import NoReturn

from loushang.plugin.offline.input_capture import (
    VISIBLE_REVISION,
    capture_authoring_input,
)
from loushang.plugin.offline.wheels.inspection import (
    InspectionLimits,
    PackageWheelVerificationError,
    inspect_package_wheel_bytes,
)
from loushang.plugin.offline.wheels.resources import (
    data_wheel_required_files,
    read_data_wheel_resource_declaration,
)
from loushang.plugin.protocol.resource_item import ResourceItemPayload


class _ProfileRefusal(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def validate_author_data_wheel(
    path: str | Path,
    *,
    wheel_name: Pattern[str],
    filename_limit: int,
    maximum_bytes: int,
    supported_kinds: frozenset[str],
    error_prefix: str,
    profile_name: Callable[[str], str],
    install_command: Callable[[Path], list[str]],
    inspection_budget: InspectionLimits,
) -> dict[str, object]:
    """Check captured Wheel bytes against an authoring profile for Markdown Resources."""

    source = Path(path).expanduser().absolute()
    base: dict[str, object] = {
        "artifactPath": str(source),
        "productAdmission": "not_checked",
        "productSelection": "not_checked",
        "productUse": "not_checked",
    }
    match = wheel_name.fullmatch(source.name)
    if match is None or len(source.name) > filename_limit:
        return _failure(base, f"{error_prefix}_filename_unsupported")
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
        return _failure(base, f"{error_prefix}_source_unsafe")
    digest = sha256(body).hexdigest()
    base.update(pluginId=match["plugin"], version=match["version"], sha256=digest)
    try:
        inspected = inspect_package_wheel_bytes(
            body,
            wheel_filename=source.name,
            budgets=inspection_budget,
            max_artifact_bytes=maximum_bytes,
        )
    except PackageWheelVerificationError as error:
        return _failure(base, error.code)
    if (
        inspected.distribution != match["plugin"]
        or inspected.version != match["version"]
        or inspected.requires_dist
        or inspected.provides_extra
    ):
        return _failure(base, f"{error_prefix}_profile_unsupported")
    try:
        with zipfile.ZipFile(BytesIO(body)) as archive:
            files = {item.filename: archive.read(item) for item in archive.infolist()}
        kind, contribution_id = _check_data_profile(
            files,
            match["plugin"],
            match["version"],
            supported_kinds=supported_kinds,
            error=f"{error_prefix}_profile_unsupported",
        )
    except (ValueError, KeyError, TypeError, zipfile.BadZipFile, UnicodeError):
        return _failure(base, f"{error_prefix}_profile_unsupported")
    return {
        **base,
        "contributionId": contribution_id,
        "diagnostics": [],
        "profile": profile_name(kind),
        "resourceKind": kind,
        "targetInstallCommand": install_command(source),
        "valid": True,
        "validationResult": "passed",
    }


def _check_data_profile(
    files: dict[str, bytes],
    plugin_id: str,
    version: str,
    *,
    supported_kinds: frozenset[str],
    error: str,
) -> tuple[str, str]:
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
    expected_body = payload.require_data_wheel_body(
        root, files.keys() - fixed, reject=reject
    )
    files[expected_body].decode("utf-8")
    return kind, reservation.contribution_id


def _failure(base: dict[str, object], code: str) -> dict[str, object]:
    return {
        **base,
        "diagnostics": [{"code": code}],
        "valid": False,
        "validationResult": "failed",
    }
