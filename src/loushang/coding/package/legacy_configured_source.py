"""Strict frozen-settings match for installed local data Plugin Sources."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .source_snapshot import _source_projection

CodingLegacySourceScope = Literal["global", "project"]


@dataclass(frozen=True, slots=True)
class CodingLegacyLocalConfiguredSourceV1:
    scope: CodingLegacySourceScope
    path: str


def match_coding_legacy_local_skill_configured_source(
    projection: object,
    *,
    source_identity: str,
    installed_source_identities: tuple[str, ...] | None = None,
) -> CodingLegacyLocalConfiguredSourceV1 | None:
    """Match one old data Source within the complete installed local set.

    This is an inert assessment. It does not consume settings or authorize a
    first fence; the caller must supply the verified frozen projection.
    """

    identities = (
        (source_identity,)
        if installed_source_identities is None
        else installed_source_identities
    )
    if type(source_identity) is not str:
        raise ValueError("Legacy local data Source set is invalid")
    configured = _source_projection.index_configured_local_sources(
        projection, identities, required_identity=source_identity
    )
    path = source_identity.removeprefix("local:")
    scope = configured.get(path)
    return None if scope is None else CodingLegacyLocalConfiguredSourceV1(scope, path)


__all__ = [
    "CodingLegacyLocalConfiguredSourceV1",
    "CodingLegacySourceScope",
    "match_coding_legacy_local_skill_configured_source",
]
