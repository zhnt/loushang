"""Strict inert authoring codec for one Plugin-contributed Resource Item."""

from __future__ import annotations

import re
import zipfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import Generic, Literal, NoReturn, Self, TypeVar, cast

from loushang.harness.plugin_authoring.reservations import (
    _authoring_reservation_view,
    _PluginAuthoringReservationView,
)
from loushang.harness.resources.packages._wheel_archive import (
    _AUTHOR_PLUGIN_ID,
    _AUTHOR_VERSION,
    AUTHORED_DATA_WHEEL_FILENAME_LIMIT,
    AUTHORED_DATA_WHEEL_MAX_BYTES,
    AUTHORED_DATA_WHEEL_TAG,
    AuthoredWheel,
    distribution_wheel_headers,
    pack_distribution_wheel,
    require_author_wheel_identity,
)
from loushang.harness.resources.packages.product_legacy_source_wheel import (
    _LegacyLocalWheelFields,
)
from loushang.harness.resources.plugins.declarations import (
    PluginContributionReservation,
    PluginDeclaration,
    PluginDeclarationCodecError,
    PluginDeclarationDocument,
    _document_digest,
    _require_identifier,
)
from loushang.harness.resources.plugins.locators import (
    canonical_plugin_relative_path,
)
from loushang.harness.resources.plugins.revisions import (
    PluginRevisionError,
    VerifiedRevisionHandle,
)
from loushang.harness.resources.plugins.selection import (
    PluginContributionCandidate,
    PluginDeclarationSourceGroup,
)

RESOURCE_ITEM_DECLARATION_PAYLOAD_VERSION = 1

ResourceItemKind = Literal[
    "asset",
    "method",
    "prompt",
    "skill",
    "source",
    "theme",
]
ResourceItemLocatorKind = Literal["directory", "file"]

_RESOURCE_ITEM_KINDS = frozenset(
    {"asset", "method", "prompt", "skill", "source", "theme"}
)
_RESOURCE_ITEM_LOCATOR_KINDS = frozenset({"directory", "file"})
_MEDIA_TYPE = re.compile(
    r"[a-z0-9][a-z0-9!#$&^_.+-]*/[a-z0-9][a-z0-9!#$&^_.+-]*"
)


_AUTHOR_RESOURCE_NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")


def create_author_resource_source(
    destination: str | Path,
    *,
    plugin_id: str | None,
    resource_name: str | None,
    version: str,
    label: str,
    render: Callable[[str], tuple[Path, str]],
) -> tuple[Path, Path, str, str]:
    """Create a single declared Resource source in a new private directory."""
    root = Path(destination).expanduser().absolute()
    resolved_plugin_id = plugin_id if plugin_id is not None else root.name
    if _AUTHOR_PLUGIN_ID.fullmatch(resolved_plugin_id) is None:
        raise ValueError(f"{label} Plugin ID must be simple lowercase ASCII")
    name = resource_name if resource_name is not None else resolved_plugin_id
    if _AUTHOR_RESOURCE_NAME.fullmatch(name) is None:
        raise ValueError(f"{label} Resource name must be lowercase kebab-case")
    if _AUTHOR_VERSION.fullmatch(version) is None:
        raise ValueError(f"{label} version must be numeric")
    if root.exists() or root.is_symlink():
        raise FileExistsError(f"Author source directory already exists: {root}")
    relative_source, source_body = render(name)
    source = root.joinpath(*canonical_plugin_relative_path(relative_source.as_posix()).parts)
    root.mkdir(mode=0o700)
    source.parent.mkdir(parents=True)
    source.write_text(source_body, encoding="utf-8")
    return root, source, resolved_plugin_id, name


_ScaffoldKindT = TypeVar("_ScaffoldKindT", bound=str)


def author_resource_build_entry(product_id: str, kind: str) -> str:
    return f"build-{product_id}-{kind}"


@dataclass(frozen=True, slots=True)
class AuthoredResourceScaffold(Generic[_ScaffoldKindT]):
    """An editable Resource source with the commands for its exact author artifact."""

    kind: _ScaffoldKindT
    plugin_id: str
    version: str
    resource_name: str
    source_path: Path
    build_command: tuple[str, ...]
    smoke_command: tuple[str, ...]

    @classmethod
    def create(
        cls,
        destination: str | Path,
        *,
        kind: _ScaffoldKindT,
        plugin_id: str | None,
        resource_name: str | None,
        version: str,
        label: str,
        render: Callable[[str], tuple[Path, str]],
        product_id: str,
        author_program: str,
        smoke_program: str,
    ) -> Self:
        root, source, resolved_plugin_id, name = create_author_resource_source(
            destination, plugin_id=plugin_id, resource_name=resource_name,
            version=version, label=label, render=render,
        )
        output = root / "dist"
        wheel = output / _authored_resource_wheel_filename(resolved_plugin_id, version)
        return cls(
            kind=kind, plugin_id=resolved_plugin_id, version=version,
            resource_name=name, source_path=source,
            build_command=(
                author_program, author_resource_build_entry(product_id, kind), str(source),
                "--plugin-id", resolved_plugin_id, "--version", version, "--output-dir", str(output),
            ),
            smoke_command=(
                smoke_program, str(wheel), "--kind", kind,
                "--plugin-id", resolved_plugin_id, "--resource-name", name,
            ),
        )


def require_authored_resource_wheel(
    plugin_id: str,
    version: str,
    name: str,
    *,
    label: str,
    name_budget: tuple[int, str],
    filename_limit: int,
) -> None:
    """Check bounded data-Wheel paths before decoding the Resource body."""
    require_author_wheel_identity(plugin_id, version, label=label)
    if not isinstance(name, str) or _AUTHOR_RESOURCE_NAME.fullmatch(name) is None:
        raise ValueError(f"{label} name must be lowercase ASCII")
    if len(name) > name_budget[0]:
        raise ValueError(name_budget[1])
    if len(_authored_resource_wheel_filename(plugin_id, version)) > filename_limit:
        raise ValueError(f"{label} wheel filename exceeds Product limit")


def require_author_markdown_document(document: bytes, *, label: str) -> None:
    """Check byte form before authoring a raw Markdown Resource."""
    if not isinstance(document, bytes) or not document:
        raise ValueError(f"{label} document must be nonempty bytes")
    try:
        document.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{label} document must be UTF-8") from exc


@dataclass(frozen=True, slots=True)
class AuthoredResourceWheelProfile:
    """Product rules for compiling one inert Resource Wheel."""

    label: str
    name_limit: int
    locator_pattern: str
    compile_artifacts: Callable[[str, str, str, str], Iterable[tuple[str, bytes]]]
    body_suffix: str = ""
    name_limit_reason: str = "wheel path component budget"
    validate_document: Callable[[bytes], object] | None = None
    filename_limit: int = AUTHORED_DATA_WHEEL_FILENAME_LIMIT
    tree_limit: tuple[int, str] = (1024 * 1024, "1 MiB")
    artifact_limit: tuple[int, str] = (AUTHORED_DATA_WHEEL_MAX_BYTES, "2 MiB")

    def source_body_path(self, name: str) -> str:
        """Resolve the source document location used in this profile's Wheel."""
        return self.resource_locator(name) + self.body_suffix

    def resource_locator(self, name: str) -> str:
        return self.locator_pattern.format(name=name)

    def build(
        self, plugin_id: str, version: str, contribution_id: str,
        name: str, document: bytes,
    ) -> bytes:
        """Validate author input, compile the declaration, and pack the Wheel."""
        require_authored_resource_wheel(
            plugin_id, version, name, label=self.label,
            name_budget=(self.name_limit, f"{self.label} name exceeds {self.name_limit_reason}"),
            filename_limit=self.filename_limit,
        )
        if self.validate_document is None:
            require_author_markdown_document(document, label=self.label)
        else:
            self.validate_document(document)
        locator = self.resource_locator(name)
        return pack_authored_resource_wheel(
            self.compile_artifacts(plugin_id, version, contribution_id, locator),
            plugin_id=plugin_id, version=version,
            body_path=locator + self.body_suffix, body=document,
            tree_limit=(self.tree_limit[0], f"{self.label} extracted tree exceeds {self.tree_limit[1]}"),
            artifact_limit=(self.artifact_limit[0], f"{self.label} wheel exceeds {self.artifact_limit[1]}"),
        )


    def publish(
        self, directory: str | Path, plugin_id: str, version: str,
        contribution_id: str, name: str, document: bytes,
    ) -> tuple[Path, bytes]:
        """Publish a fresh Wheel and return the exact bytes written."""
        content = self.build(plugin_id, version, contribution_id, name, document)
        artifact = AuthoredWheel(_authored_resource_wheel_filename(plugin_id, version), content)
        return artifact.write(directory), artifact.content

    def write(
        self, directory: str | Path, plugin_id: str, version: str,
        contribution_id: str, name: str, document: bytes,
    ) -> Path:
        """Publish a fresh Wheel for callers that only need its path."""
        wheel, _ = self.publish(directory, plugin_id, version, contribution_id, name, document)
        return wheel


def _authored_resource_wheel_filename(plugin_id: str, version: str) -> str:
    return f"{plugin_id}-{version}-{AUTHORED_DATA_WHEEL_TAG}.whl"


@dataclass(frozen=True, slots=True)
class ResourceItemDeclarationPayload:
    """Owner-versioned Resource subtype over one immutable package locator."""

    locator: str
    locator_kind: ResourceItemLocatorKind
    media_type: str
    owner_namespace: str
    resource_kind: ResourceItemKind
    schema_id: str
    schema_version: int
    payload_version: int = RESOURCE_ITEM_DECLARATION_PAYLOAD_VERSION

    def __post_init__(self) -> None:
        if self.payload_version != RESOURCE_ITEM_DECLARATION_PAYLOAD_VERSION:
            raise ValueError("Unsupported Resource Item declaration payload version")
        if self.resource_kind not in _RESOURCE_ITEM_KINDS:
            raise ValueError("Unsupported Resource Item kind")
        if self.locator_kind not in _RESOURCE_ITEM_LOCATOR_KINDS:
            raise ValueError("Unsupported Resource Item locator kind")
        locator = canonical_plugin_relative_path(self.locator)
        _require_identifier(self.owner_namespace, name="Resource owner namespace")
        if not isinstance(self.media_type, str) or not _MEDIA_TYPE.fullmatch(
            self.media_type
        ):
            raise ValueError("Resource Item media type must be canonical")
        _require_identifier(self.schema_id, name="Resource Item schema id")
        if (
            not isinstance(self.schema_version, int)
            or isinstance(self.schema_version, bool)
            or self.schema_version <= 0
        ):
            raise ValueError("Resource Item schema version must be positive")
        _validate_locator_shape(
            self.resource_kind,
            locator=locator,
            locator_kind=self.locator_kind,
        )
        object.__setattr__(self, "locator", locator.as_posix())

    @property
    def relative_path(self) -> PurePosixPath:
        return PurePosixPath(self.locator)

    def require_data_wheel_body(
        self, root: str, members: set[str], *, reject: Callable[[], NoReturn],
    ) -> str:
        """Match the declared Resource to the wheel's sole content member."""
        kind = self.resource_kind
        if self.owner_namespace != f"resources.{kind}" or self.schema_id != f"loushang.resource.{kind}":
            reject()
        if kind == "skill":
            path = f"{root}/{self.locator}/SKILL.md"
            valid = self.locator_kind == "directory" and self.media_type == "text/markdown"
        elif kind in {"prompt", "theme"}:
            suffix = ".md" if kind == "prompt" else ".json"
            media_type = "text/markdown" if kind == "prompt" else "application/json"
            path = f"{root}/{self.locator}"
            valid = (
                self.locator_kind == "file" and self.media_type == media_type
                and self.locator.startswith(f"{kind}s/") and len(self.locator.split("/")) == 2
                and self.locator.endswith(suffix)
            )
        else:
            reject()
        if not valid or members != {path}:
            reject()
        return path

    @property
    def fingerprint(self) -> str:
        return _document_digest(self.to_dict())

    def to_dict(self) -> dict[str, object]:
        return {
            "locator": self.locator,
            "locatorKind": self.locator_kind,
            "mediaType": self.media_type,
            "ownerNamespace": self.owner_namespace,
            "payloadVersion": self.payload_version,
            "resourceKind": self.resource_kind,
            "schemaId": self.schema_id,
            "schemaVersion": self.schema_version,
        }

    @classmethod
    def from_dict(cls, value: object) -> ResourceItemDeclarationPayload:
        if not isinstance(value, dict):
            _raise_codec(
                "plugin_declaration_field_type_mismatch",
                "Resource Item declaration payload must be an object",
            )
        version = value.get("payloadVersion")
        if version is None:
            _raise_codec(
                "unsupported_resource_item_declaration_payload_version",
                "Resource Item declaration payload version is missing",
            )
        if not isinstance(version, int) or isinstance(version, bool):
            _raise_codec(
                "plugin_declaration_field_type_mismatch",
                "Resource Item declaration payload version must be an integer",
            )
        if version != RESOURCE_ITEM_DECLARATION_PAYLOAD_VERSION:
            _raise_codec(
                "unsupported_resource_item_declaration_payload_version",
                "Unsupported Resource Item declaration payload version",
            )
        resource_kind = value.get("resourceKind")
        if resource_kind is not None and not isinstance(resource_kind, str):
            _raise_codec(
                "plugin_declaration_field_type_mismatch",
                "Resource Item kind must be a string",
            )
        if isinstance(resource_kind, str) and resource_kind not in _RESOURCE_ITEM_KINDS:
            _raise_codec(
                "unsupported_resource_item_kind",
                "Unsupported Resource Item kind",
            )
        locator_kind = value.get("locatorKind")
        if locator_kind is not None and not isinstance(locator_kind, str):
            _raise_codec(
                "plugin_declaration_field_type_mismatch",
                "Resource Item locator kind must be a string",
            )
        if isinstance(locator_kind, str) and (
            locator_kind not in _RESOURCE_ITEM_LOCATOR_KINDS
        ):
            _raise_codec(
                "unsupported_resource_item_locator_kind",
                "Unsupported Resource Item locator kind",
            )
        expected_fields = {
            "locator",
            "locatorKind",
            "mediaType",
            "ownerNamespace",
            "payloadVersion",
            "resourceKind",
            "schemaId",
            "schemaVersion",
        }
        if set(value) != expected_fields:
            _raise_codec(
                "plugin_declaration_exact_field_mismatch",
                "Resource Item declaration payload fields do not match",
            )
        locator = value["locator"]
        media_type = value["mediaType"]
        owner_namespace = value["ownerNamespace"]
        schema_id = value["schemaId"]
        schema_version = value["schemaVersion"]
        if not all(
            isinstance(item, str)
            for item in (locator, media_type, owner_namespace, schema_id)
        ):
            _raise_codec(
                "plugin_declaration_field_type_mismatch",
                "Resource Item string fields have an invalid type",
            )
        if not isinstance(resource_kind, str) or not isinstance(locator_kind, str):
            _raise_codec(
                "plugin_declaration_exact_field_mismatch",
                "Resource Item union tags are required",
            )
        if not isinstance(schema_version, int) or isinstance(schema_version, bool):
            _raise_codec(
                "plugin_declaration_field_type_mismatch",
                "Resource Item schema version must be an integer",
            )
        try:
            return cls(
                locator=cast(str, locator),
                locator_kind=cast(ResourceItemLocatorKind, locator_kind),
                media_type=cast(str, media_type),
                owner_namespace=cast(str, owner_namespace),
                resource_kind=cast(ResourceItemKind, resource_kind),
                schema_id=cast(str, schema_id),
                schema_version=schema_version,
                payload_version=version,
            )
        except (TypeError, ValueError) as exc:
            _raise_codec(
                "plugin_declaration_field_value_mismatch",
                f"Invalid Resource Item declaration payload: {exc}",
                cause=exc,
            )

    @classmethod
    def from_candidate(
        cls,
        candidate: PluginContributionCandidate,
    ) -> ResourceItemDeclarationPayload:
        """Resolve payload against one evidenced package-bound Candidate."""

        if not isinstance(candidate, PluginContributionCandidate):
            raise TypeError("Resource Item codec requires a Plugin Candidate")
        declaration = candidate.declaration
        contributions = {
            item.contribution_id: item
            for item in candidate.package.contribution_index.items
        }
        contribution = contributions.get(declaration.contribution_id)
        if contribution is None:
            _raise_cross_field("Resource Item Candidate has no package reservation")
        if (
            declaration.plugin_id != candidate.package.manifest.name
            or declaration.kind != contribution.kind
            or declaration.owner != contribution.owner
            or declaration.reservation_fingerprint != contribution.fingerprint
            or declaration.source_descriptor_fingerprint
            != contribution.source_descriptor_fingerprint
            or declaration.source_kind != contribution.declaration_source.kind
        ):
            _raise_cross_field(
                "Resource Item Candidate does not match its package reservation"
            )
        payload = _payload_from_declaration(declaration)
        _validate_resource_item_contribution(
            payload,
            owner=contribution.owner,
            contribution_kind=contribution.kind,
            execution_model=contribution.contribution_execution_model,
            requested_authorities=contribution.requested_authorities,
        )
        _validate_published_locator(
            payload,
            entry_kind=_verified_entry_kind(
                candidate.package.revision_handle,
                payload=payload,
            ),
        )
        return payload

    @classmethod
    def from_reserved_declaration(
        cls,
        declaration: PluginDeclaration,
        *,
        source_group: PluginDeclarationSourceGroup,
    ) -> ResourceItemDeclarationPayload:
        """Resolve Builder output against its accepted executable reservation."""

        if not isinstance(declaration, PluginDeclaration):
            raise TypeError("Resource Item codec requires PluginDeclaration")
        if not isinstance(source_group, PluginDeclarationSourceGroup):
            raise TypeError("Resource Item codec requires one SourceGroup")
        reservations = {
            item.contribution.contribution_id: item
            for item in source_group.reservations
        }
        reservation = reservations.get(declaration.contribution_id)
        if reservation is None:
            _raise_cross_field("Resource Item declaration has no SourceGroup reservation")
        reservation_view = _authoring_reservation_view(source_group, reservation)
        contribution = reservation_view.contribution
        if (
            declaration.plugin_id != reservation_view.plugin_id
            or declaration.kind != contribution.kind
            or declaration.owner != contribution.owner
            or declaration.reservation_fingerprint != contribution.fingerprint
            or declaration.source_descriptor_fingerprint
            != contribution.source_descriptor_fingerprint
            or declaration.source_kind != contribution.declaration_source.kind
        ):
            _raise_cross_field(
                "Resource Item declaration does not match its SourceGroup reservation"
            )
        payload = _payload_from_declaration(declaration)
        _validate_resource_item_reservation(payload, reservation=reservation_view)
        _validate_published_locator(
            payload,
            entry_kind=_verified_entry_kind(
                source_group.package.revision_handle,
                payload=payload,
            ),
        )
        return payload


def _validate_resource_item_reservation(
    payload: ResourceItemDeclarationPayload,
    *,
    reservation: _PluginAuthoringReservationView,
) -> None:
    if not isinstance(payload, ResourceItemDeclarationPayload):
        raise TypeError("Resource Item declaration requires a typed payload")
    contribution = reservation.contribution
    _validate_resource_item_contribution(
        payload,
        owner=contribution.owner,
        contribution_kind=contribution.kind,
        execution_model=contribution.contribution_execution_model,
        requested_authorities=contribution.requested_authorities,
    )


def _payload_from_declaration(
    declaration: PluginDeclaration,
) -> ResourceItemDeclarationPayload:
    if declaration.kind != "resource_item":
        _raise_cross_field("Resource Item declaration kind does not match")
    payload = ResourceItemDeclarationPayload.from_dict(
        declaration.to_dict()["payload"]
    )
    if payload.owner_namespace != declaration.owner:
        _raise_cross_field(
            "Resource Item owner namespace does not match its Declaration owner"
        )
    return payload


def _validate_resource_item_contribution(
    payload: ResourceItemDeclarationPayload,
    *,
    owner: str,
    contribution_kind: str,
    execution_model: str,
    requested_authorities: tuple[str, ...],
) -> None:
    if (
        contribution_kind != "resource_item"
        or payload.owner_namespace != owner
        or execution_model != "data_only"
        or requested_authorities
    ):
        _raise_cross_field(
            "Resource Item payload does not match its inert reservation envelope"
        )


def _validate_published_locator(
    payload: ResourceItemDeclarationPayload,
    *,
    entry_kind: str,
) -> None:
    if entry_kind != payload.locator_kind:
        _raise_cross_field(
            "Resource Item locator kind does not match the verified package entry"
        )


def _verified_entry_kind(
    handle: VerifiedRevisionHandle,
    *,
    payload: ResourceItemDeclarationPayload,
) -> str:
    try:
        return handle.entry_kind(payload.locator)
    except PluginRevisionError as exc:
        if exc.code != "invalid_plugin_revision_path":
            raise
        _raise_codec(
            "plugin_declaration_cross_field_mismatch",
            "Resource Item locator does not exist in the verified package",
            cause=exc,
        )


def _validate_locator_shape(
    resource_kind: ResourceItemKind,
    *,
    locator: PurePosixPath,
    locator_kind: ResourceItemLocatorKind,
) -> None:
    if resource_kind == "skill":
        if locator_kind == "file" and locator.name != "SKILL.md":
            raise ValueError("Skill file locator must identify SKILL.md")
        return
    if resource_kind in {"prompt", "method"}:
        if locator_kind != "file" or locator.suffix != ".md":
            raise ValueError(f"{resource_kind.title()} locator must be a Markdown file")
        return
    if resource_kind == "theme" and (
        locator_kind != "file" or locator.suffix != ".json"
    ):
        raise ValueError("Theme locator must be a JSON file")


def _raise_cross_field(message: str) -> NoReturn:
    _raise_codec("plugin_declaration_cross_field_mismatch", message)


def _raise_codec(
    code: str,
    message: str,
    *,
    cause: BaseException | None = None,
) -> NoReturn:
    error = PluginDeclarationCodecError(message, code=code)
    if cause is None:
        raise error
    raise error from cause


__all__ = [
    "RESOURCE_ITEM_DECLARATION_PAYLOAD_VERSION",
    "ResourceItemDeclarationPayload",
    "ResourceItemKind",
    "ResourceItemLocatorKind",
]


_SKILL_PATH = re.compile("[A-Za-z0-9._-]+/skills/[A-Za-z0-9._-]+/SKILL\\.md\\Z")
_PROMPT_PATH = re.compile("[A-Za-z0-9._-]+/prompts/[A-Za-z0-9._-]+\\.md\\Z")
_THEME_PATH = re.compile("[A-Za-z0-9._-]+/themes/[A-Za-z0-9._-]+\\.json\\Z")


def _is_data_wheel_resource_reservation(reservation: PluginContributionReservation) -> bool:
    return (
        reservation.kind == "resource_item"
        and reservation.contribution_execution_model == "data_only"
        and reservation.declaration_source.kind == "document"
        and reservation.declaration_source.relative_path.as_posix() == "declarations/resources.json"
        and not reservation.requested_authorities
        and not reservation.configuration
        and reservation.worker_configuration is None
    )


def pack_authored_resource_wheel(
    artifacts: Iterable[tuple[str, bytes]],
    *,
    plugin_id: str,
    version: str,
    body_path: str,
    body: bytes,
    tree_limit: tuple[int, str],
    artifact_limit: tuple[int, str],
) -> bytes:
    """Package the compiled Plugin artifacts and its declared Resource body."""
    files = {f"{plugin_id}/{path}": content for path, content in artifacts}
    files[f"{plugin_id}/{body_path}"] = body
    return pack_distribution_wheel(
        files, distribution=plugin_id, version=version,
        wheel_metadata=distribution_wheel_headers(),
        tree_limit=tree_limit, artifact_limit=artifact_limit,
    )


def data_wheel_required_files(root: str, version: str) -> set[str]:
    """Return the manifest, declarations, and distribution metadata paths."""
    dist_info = f"{root}-{version}.dist-info"
    return {
        f"{root}/plugin.json",
        f"{root}/declarations/resources.json",
        f"{dist_info}/WHEEL",
        f"{dist_info}/METADATA",
        f"{dist_info}/RECORD",
    }


def read_data_wheel_resource_declaration(
    files: dict[str, bytes], *, root: str, plugin_id: str, version: str,
    reject: Callable[[], NoReturn],
) -> tuple[PluginContributionReservation, PluginDeclarationDocument]:
    """Read the inert resource declaration and match it to the manifest reservation."""
    from loushang.harness.resources.plugins.declarations import (
        PluginDeclarationDocumentCodec,
    )
    from loushang.harness.resources.plugins.manifest import PluginManifestParser

    manifest = PluginManifestParser().parse_file_set(
        files, manifest_logical_path=f"{root}/plugin.json"
    )
    if (
        manifest.name != plugin_id
        or manifest.version != version
        or len(manifest.contribution_index.items) != 1
    ):
        reject()
    reservation = manifest.contribution_index.items[0]
    if not _is_data_wheel_resource_reservation(reservation):
        reject()
    document = PluginDeclarationDocumentCodec.decode_bytes(
        files[f"{root}/declarations/resources.json"]
    )
    if not document.matches_reservations(plugin_id, (reservation,)):
        reject()
    return reservation, document


def _inspect_legacy_local_data_wheel(
    wheel: _LegacyLocalWheelFields,
) -> tuple[Literal["skill", "prompt", "theme"], str]:
    """Inspect inert legacy bytes using the existing Resource Item authoring codec."""
    from loushang.harness.resources._descriptor_parsing import (
        _prompt_descriptor_from_text,
        _skill_descriptor_from_text,
    )
    from loushang.harness.resources.plugins.declarations import (
        PluginDeclarationDocumentCodec,
    )
    from loushang.harness.resources.plugins.manifest import PluginManifestParser
    from loushang.harness.resources.theme_document import parse_theme_document_v1

    if (
        not isinstance(wheel.wheel_bytes, bytes)
        or sha256(wheel.wheel_bytes).hexdigest() != wheel.artifact_digest
    ):
        raise ValueError("Legacy data Wheel digest is invalid")
    root = wheel.plugin_manifest_path.removesuffix("/plugin.json")
    if (
        re.fullmatch("loushang_legacy_[0-9a-f]{24}", root) is None
        or wheel.filename != f"{root}-1-py3-none-any.whl"
        or wheel.requested_package != f"{root.replace('_', '-')}==1"
    ):
        raise ValueError("Legacy Skill Wheel identity is unsupported")
    fixed = data_wheel_required_files(root, "1")
    with zipfile.ZipFile(BytesIO(wheel.wheel_bytes)) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or len(names) != len(fixed) + 1:
            raise ValueError("Legacy Skill Wheel members are unsupported")
        [body_path] = tuple((name for name in names if name not in fixed))
        if _SKILL_PATH.fullmatch(body_path) is not None:
            resource_kind: Literal["skill", "prompt", "theme"] = "skill"
        elif _PROMPT_PATH.fullmatch(body_path) is not None:
            resource_kind = "prompt"
        elif _THEME_PATH.fullmatch(body_path) is not None:
            resource_kind = "theme"
        else:
            raise ValueError(
                "Legacy data Wheel contains unsupported Resource members"
            )
        if (
            not body_path.startswith(f"{root}/")
            or set(names) != fixed | {body_path}
            or any(
                (archive.getinfo(name).external_attr >> 16 & 73 for name in names)
            )
        ):
            raise ValueError("Legacy data Wheel contains unsupported members")
        files = {name: archive.read(name) for name in names}
    manifest = PluginManifestParser().parse_file_set(
        files, manifest_logical_path=wheel.plugin_manifest_path
    )
    if (
        manifest.name != wheel.plugin_id
        or manifest.version != "1"
        or len(manifest.contribution_index.items) != 1
    ):
        raise ValueError("Legacy Skill manifest is unsupported")
    reservation = manifest.contribution_index.items[0]
    if (
        reservation.owner != f"resources.{resource_kind}"
        or not _is_data_wheel_resource_reservation(reservation)
    ):
        raise ValueError("Legacy Skill contribution is unsupported")
    document = PluginDeclarationDocumentCodec.decode_bytes(
        files[f"{root}/declarations/resources.json"]
    )
    if len(document.declarations) != 1:
        raise ValueError("Legacy data declaration is unsupported")
    declaration = document.declarations[0]
    payload = ResourceItemDeclarationPayload.from_dict(dict(declaration.payload))

    def reject_payload() -> NoReturn:
        raise ValueError("Legacy data Resource payload is unsupported")

    if (
        not document.matches_reservations(wheel.plugin_id, (reservation,))
        or payload.resource_kind != resource_kind
        or payload.schema_version != 1
    ):
        reject_payload()
    payload.require_data_wheel_body(root, {body_path}, reject=reject_payload)
    logical_path = Path(body_path.removeprefix(f"{root}/"))
    content = files[body_path].decode("utf-8").strip()
    if not content:
        raise ValueError("Legacy data Resource content is empty")
    if resource_kind == "skill":
        descriptor, diagnostics = _skill_descriptor_from_text(
            parent_name=logical_path.parent.name,
            source_path=logical_path,
            content=content,
            canonical_name=logical_path.parent.name,
            source_kind="external_package",
            source_scope="package",
            source="legacy-local-reacquired",
            source_root=Path(root),
        )
        if descriptor is None or diagnostics:
            raise ValueError("Legacy Skill content is not Product admissible")
        return ("skill", descriptor.name)
    if resource_kind == "theme":
        parse_theme_document_v1(files[body_path])
        return ("theme", logical_path.name)
    prompt, diagnostics = _prompt_descriptor_from_text(
        name=logical_path.stem,
        source_path=logical_path,
        text=content,
        canonical_name=logical_path.name,
        source_kind="external_package",
        source_scope="package",
        source="legacy-local-reacquired",
        source_root=Path(root),
    )
    if prompt is None or diagnostics or prompt.diagnostics:
        raise ValueError("Legacy Prompt content is not Product admissible")
    return ("prompt", prompt.canonical_name or prompt.name)
