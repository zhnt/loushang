"""Bounded author validation for inert data-resource Wheels."""

from __future__ import annotations

import zipfile
from collections.abc import Callable
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from re import Pattern
from typing import NoReturn, Protocol

from .input_capture import VISIBLE_REVISION, capture_authoring_input
from .resource_item import (
    ResourceItemDeclarationPayload,
    read_data_wheel_resource_declaration,
)


class _WheelMetadata(Protocol):
    @property
    def distribution(self) -> str: ...

    @property
    def version(self) -> str: ...

    @property
    def requires_dist(self) -> tuple[str, ...]: ...

    @property
    def provides_extra(self) -> tuple[str, ...]: ...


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
    inspect_wheel: Callable[[bytes, str], _WheelMetadata | str],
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
            source, maximum_bytes=maximum_bytes, checks=VISIBLE_REVISION,
            invalid_input=code, changed_before_read=code, changed_during_read=code,
            refusal=_ProfileRefusal,
        )
    except (OSError, _ProfileRefusal):
        return _failure(base, f"{error_prefix}_source_unsafe")
    digest = sha256(body).hexdigest()
    base.update(pluginId=match["plugin"], version=match["version"], sha256=digest)
    inspected = inspect_wheel(body, source.name)
    if isinstance(inspected, str):
        return _failure(base, inspected)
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
            files, match["plugin"], match["version"],
            supported_kinds=supported_kinds, error=f"{error_prefix}_profile_unsupported",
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
    files: dict[str, bytes], plugin_id: str, version: str,
    *, supported_kinds: frozenset[str], error: str,
) -> tuple[str, str]:
    root = plugin_id
    fixed = {f"{root}/plugin.json", f"{root}/declarations/resources.json"}
    metadata = {
        f"{root}-{version}.dist-info/{name}" for name in ("WHEEL", "METADATA", "RECORD")
    }
    if not fixed | metadata <= files.keys() or len(files) != 6:
        raise _ProfileRefusal(error)

    def reject() -> NoReturn:
        raise _ProfileRefusal(error)

    reservation, document = read_data_wheel_resource_declaration(
        files, root=root, plugin_id=plugin_id, version=version, reject=reject,
    )
    if len(document.declarations) != 1 or not document.matches_reservations(
        plugin_id, (reservation,)
    ):
        reject()
    declaration = document.declarations[0]
    payload = ResourceItemDeclarationPayload.from_dict(dict(declaration.payload))
    kind = payload.resource_kind
    if kind not in {"skill", "prompt"} or kind not in supported_kinds:
        reject()
    if kind == "skill" and (
        not payload.locator.startswith("skills/") or len(payload.locator.split("/")) != 2
    ):
        reject()
    expected_body = payload.require_data_wheel_body(root, files.keys() - fixed - metadata, reject=reject)
    files[expected_body].decode("utf-8")
    return kind, reservation.contribution_id


def _failure(base: dict[str, object], code: str) -> dict[str, object]:
    return {
        **base,
        "diagnostics": [{"code": code}],
        "valid": False,
        "validationResult": "failed",
    }
