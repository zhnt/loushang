"""Compatibility imports for the shared Plugin protocol."""

from __future__ import annotations

from collections.abc import Callable

from loushang.plugin.protocol.declarations import (
    MAX_PLUGIN_DECLARATION_DOCUMENT_BYTES,
    MAX_PLUGIN_DECLARATIONS_PER_DOCUMENT,
    PLUGIN_CONTRIBUTION_INDEX_VERSION,
    PLUGIN_DECLARATION_DOCUMENT_MEDIA_TYPE,
    PLUGIN_DECLARATION_DOCUMENT_SCHEMA_ID,
    PLUGIN_DECLARATION_DOCUMENT_VERSION,
    PLUGIN_DECLARATION_IR_VERSION,
    PLUGIN_DECLARATION_SOURCE_VERSION,
    PLUGIN_LOCAL_WORKER_CONFIGURATION_VERSION,
    PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION,
    PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION,
    PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION,
    PluginContributionExecutionModel,
    PluginContributionIndex,
    PluginContributionKind,
    PluginContributionReservation,
    PluginDeclaration,
    PluginDeclarationCodecError,
    PluginDeclarationDocument,
    PluginDeclarationDocumentCodec,
    PluginDeclarationSource,
    PluginDeclarationSourceKind,
    PluginLocalWorkerConfiguration,
    document_digest,
    exact_document,
    freeze_json_mapping,
    require_identifier,
    thaw_json,
)

_document_digest = document_digest
_exact_document = exact_document
_freeze_json_mapping = freeze_json_mapping
_require_identifier = require_identifier
_thaw_json = thaw_json


def admits_single_data_resource(
    declarations: tuple[tuple[PluginContributionReservation, PluginDeclaration], ...],
    trust_class: str,
    *,
    trust_classes: frozenset[str],
    resource_owners: frozenset[str],
    permits_owner: Callable[[str, str], bool],
) -> bool:
    """Check the single-Resource contract under the supplied Source policy."""
    if trust_class not in trust_classes or len(declarations) != 1:
        return False
    ((reservation, _),) = declarations
    return (
        permits_owner(trust_class, reservation.owner)
        and reservation.kind == "resource_item"
        and reservation.owner in resource_owners
    )


__all__ = [
    "MAX_PLUGIN_DECLARATIONS_PER_DOCUMENT",
    "MAX_PLUGIN_DECLARATION_DOCUMENT_BYTES",
    "PLUGIN_CONTRIBUTION_INDEX_VERSION",
    "PLUGIN_DECLARATION_DOCUMENT_MEDIA_TYPE",
    "PLUGIN_DECLARATION_DOCUMENT_SCHEMA_ID",
    "PLUGIN_DECLARATION_DOCUMENT_VERSION",
    "PLUGIN_DECLARATION_IR_VERSION",
    "PLUGIN_DECLARATION_SOURCE_VERSION",
    "PLUGIN_LOCAL_WORKER_CONFIGURATION_VERSION",
    "PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION",
    "PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION",
    "PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION",
    "PluginContributionExecutionModel",
    "PluginContributionIndex",
    "PluginContributionKind",
    "PluginContributionReservation",
    "PluginDeclaration",
    "PluginDeclarationCodecError",
    "PluginDeclarationDocument",
    "PluginDeclarationDocumentCodec",
    "PluginDeclarationSource",
    "PluginDeclarationSourceKind",
    "PluginLocalWorkerConfiguration",
]
