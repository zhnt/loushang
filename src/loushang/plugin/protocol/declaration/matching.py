from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from loushang.plugin.protocol.contribution_types import (
    PLUGIN_DECLARATION_IR_VERSION,
    plugin_contribution_schema_for_index,
)
from loushang.plugin.protocol.declaration.envelopes import PluginDeclaration
from loushang.plugin.protocol.declaration.reservations import (
    PluginContributionReservation,
)

DeclarationKey = tuple[str, str]


def matches_reservation(
    declaration: PluginDeclaration,
    plugin_id: str,
    reservation: PluginContributionReservation,
) -> bool:
    """Compare one envelope without interpreting payload or granting authority."""
    schema = plugin_contribution_schema_for_index(reservation.index_version)
    return (
        schema is not None
        and declaration.ir_version == schema.declaration_ir_version
        and declaration.plugin_id == plugin_id
        and declaration.contribution_id == reservation.contribution_id
        and declaration.kind == reservation.kind
        and declaration.owner == reservation.owner
        and declaration.reservation_fingerprint == reservation.fingerprint
        and declaration.source_descriptor_fingerprint
        == reservation.source_descriptor_fingerprint
        and declaration.source_kind == reservation.declaration_source.kind
        and (
            declaration.ir_version == PLUGIN_DECLARATION_IR_VERSION
            or declaration.contribution_execution_model
            == reservation.contribution_execution_model
        )
        and declaration.worker_configuration == reservation.worker_configuration
    )


@dataclass(frozen=True, slots=True)
class DeclarationComparison:
    declarations: Mapping[DeclarationKey, PluginDeclaration]
    local_counts: Mapping[str, int]
    exact_keys: bool
    mismatches: frozenset[DeclarationKey]


def compare_declarations(
    declarations: tuple[PluginDeclaration, ...],
    reservations: Iterable[tuple[str, PluginContributionReservation]],
) -> DeclarationComparison:
    """Check cardinality before allowing keyed access to establish agreement."""
    pairs = tuple(reservations)
    expected = {(plugin, item.contribution_id): item for plugin, item in pairs}
    actual = {(item.plugin_id, item.contribution_id): item for item in declarations}
    return DeclarationComparison(
        MappingProxyType(actual),
        MappingProxyType(dict(Counter(item.contribution_id for item in declarations))),
        len(expected) == len(pairs) == len(actual) == len(declarations)
        and expected.keys() == actual.keys(),
        frozenset(
            key
            for key, reservation in expected.items()
            if key in actual
            and not matches_reservation(actual[key], key[0], reservation)
        ),
    )
