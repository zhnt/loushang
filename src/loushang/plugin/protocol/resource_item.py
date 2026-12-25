"""Inert resource values shared by offline tools and host admission."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Literal, NoReturn, Self, cast

from loushang.plugin.protocol.declarations import (
    PluginDeclarationCodecError,
    document_digest,
    require_identifier,
)
from loushang.plugin.protocol.locators import canonical_plugin_relative_path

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
_MEDIA_TYPE = re.compile(r"[a-z0-9][a-z0-9!#$&^_.+-]*/[a-z0-9][a-z0-9!#$&^_.+-]*")


@dataclass(frozen=True, slots=True)
class ResourceItemPayload:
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
        require_identifier(self.owner_namespace, name="Resource owner namespace")
        if not isinstance(self.media_type, str) or not _MEDIA_TYPE.fullmatch(
            self.media_type
        ):
            raise ValueError("Resource Item media type must be canonical")
        require_identifier(self.schema_id, name="Resource Item schema id")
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
        self,
        root: str,
        members: set[str],
        *,
        reject: Callable[[], NoReturn],
    ) -> str:
        """Match the declared Resource to the wheel's sole content member."""
        kind = self.resource_kind
        if (
            self.owner_namespace != f"resources.{kind}"
            or self.schema_id != f"loushang.resource.{kind}"
        ):
            reject()
        if kind == "skill":
            path = f"{root}/{self.locator}/SKILL.md"
            valid = (
                self.locator_kind == "directory" and self.media_type == "text/markdown"
            )
        elif kind in {"prompt", "theme"}:
            suffix = ".md" if kind == "prompt" else ".json"
            media_type = "text/markdown" if kind == "prompt" else "application/json"
            path = f"{root}/{self.locator}"
            valid = (
                self.locator_kind == "file"
                and self.media_type == media_type
                and self.locator.startswith(f"{kind}s/")
                and len(self.locator.split("/")) == 2
                and self.locator.endswith(suffix)
            )
        else:
            reject()
        if not valid or members != {path}:
            reject()
        return path

    @property
    def fingerprint(self) -> str:
        return document_digest(self.to_dict())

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
    def from_dict(cls, value: object) -> Self:
        if not isinstance(value, dict):
            raise_resource_codec_error(
                "plugin_declaration_field_type_mismatch",
                "Resource Item declaration payload must be an object",
            )
        version = value.get("payloadVersion")
        if version is None:
            raise_resource_codec_error(
                "unsupported_resource_item_declaration_payload_version",
                "Resource Item declaration payload version is missing",
            )
        if not isinstance(version, int) or isinstance(version, bool):
            raise_resource_codec_error(
                "plugin_declaration_field_type_mismatch",
                "Resource Item declaration payload version must be an integer",
            )
        if version != RESOURCE_ITEM_DECLARATION_PAYLOAD_VERSION:
            raise_resource_codec_error(
                "unsupported_resource_item_declaration_payload_version",
                "Unsupported Resource Item declaration payload version",
            )
        resource_kind = value.get("resourceKind")
        if resource_kind is not None and not isinstance(resource_kind, str):
            raise_resource_codec_error(
                "plugin_declaration_field_type_mismatch",
                "Resource Item kind must be a string",
            )
        if isinstance(resource_kind, str) and resource_kind not in _RESOURCE_ITEM_KINDS:
            raise_resource_codec_error(
                "unsupported_resource_item_kind",
                "Unsupported Resource Item kind",
            )
        locator_kind = value.get("locatorKind")
        if locator_kind is not None and not isinstance(locator_kind, str):
            raise_resource_codec_error(
                "plugin_declaration_field_type_mismatch",
                "Resource Item locator kind must be a string",
            )
        if isinstance(locator_kind, str) and (
            locator_kind not in _RESOURCE_ITEM_LOCATOR_KINDS
        ):
            raise_resource_codec_error(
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
            raise_resource_codec_error(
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
            raise_resource_codec_error(
                "plugin_declaration_field_type_mismatch",
                "Resource Item string fields have an invalid type",
            )
        if not isinstance(resource_kind, str) or not isinstance(locator_kind, str):
            raise_resource_codec_error(
                "plugin_declaration_exact_field_mismatch",
                "Resource Item union tags are required",
            )
        if not isinstance(schema_version, int) or isinstance(schema_version, bool):
            raise_resource_codec_error(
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
            raise_resource_codec_error(
                "plugin_declaration_field_value_mismatch",
                f"Invalid Resource Item declaration payload: {exc}",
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


def raise_resource_codec_error(
    code: str,
    message: str,
    *,
    cause: BaseException | None = None,
) -> NoReturn:
    error = PluginDeclarationCodecError(message, code=code)
    if cause is None:
        raise error
    raise error from cause
