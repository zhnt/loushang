"""Strict frozen-settings match for installed local data Plugin Sources."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from loushang.harness.package_product._coding_source_snapshot import _source_projection
from loushang.harness.sdk_surface import _restore_identity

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

    if type(source_identity) is not str:
        raise ValueError("Legacy local data Source set is invalid")
    matched = _source_projection.index_configured_local_sources(
        projection,
        (source_identity,) if installed_source_identities is None else installed_source_identities,
        required_identity=source_identity,
    ).get(source_identity)
    return None if matched is None else CodingLegacyLocalConfiguredSourceV1(*matched)


__all__ = [
    "CodingLegacyLocalConfiguredSourceV1",
    "CodingLegacySourceScope",
    "match_coding_legacy_local_skill_configured_source",
]


_seen_exports: set[int] = set()
for _export in (
    CodingLegacyLocalConfiguredSourceV1,
    match_coding_legacy_local_skill_configured_source,
):
    _restore_identity(_export, __name__, "loushang.coding.package_legacy_configured_source", _seen_exports)
