"""Compatibility surface for the canonical declaration types and helpers."""

from loushang.plugin.protocol.contribution_types import (
    PLUGIN_CONTRIBUTION_INDEX_VERSION as PLUGIN_CONTRIBUTION_INDEX_VERSION,
)
from loushang.plugin.protocol.contribution_types import (
    PLUGIN_CONTRIBUTION_KINDS as PLUGIN_CONTRIBUTION_KINDS,
)
from loushang.plugin.protocol.contribution_types import (
    PLUGIN_CONTRIBUTION_SCHEMAS as PLUGIN_CONTRIBUTION_SCHEMAS,
)
from loushang.plugin.protocol.contribution_types import (
    PLUGIN_CONTRIBUTION_SCHEMAS_BY_IR_VERSION as PLUGIN_CONTRIBUTION_SCHEMAS_BY_IR_VERSION,
)
from loushang.plugin.protocol.contribution_types import (
    PLUGIN_DECLARATION_DOCUMENT_VERSION as PLUGIN_DECLARATION_DOCUMENT_VERSION,
)
from loushang.plugin.protocol.contribution_types import (
    PLUGIN_DECLARATION_IR_VERSION as PLUGIN_DECLARATION_IR_VERSION,
)
from loushang.plugin.protocol.contribution_types import (
    PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION as PLUGIN_LOCAL_WORKER_CONTRIBUTION_INDEX_VERSION,
)
from loushang.plugin.protocol.contribution_types import (
    PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION as PLUGIN_LOCAL_WORKER_DECLARATION_DOCUMENT_VERSION,
)
from loushang.plugin.protocol.contribution_types import (
    PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION as PLUGIN_LOCAL_WORKER_DECLARATION_IR_VERSION,
)
from loushang.plugin.protocol.contribution_types import (
    PluginContributionExecutionModel as PluginContributionExecutionModel,
)
from loushang.plugin.protocol.contribution_types import (
    PluginContributionKind as PluginContributionKind,
)
from loushang.plugin.protocol.contribution_types import (
    plugin_contribution_schema_for_index as plugin_contribution_schema_for_index,
)
from loushang.plugin.protocol.contribution_types import (
    plugin_contribution_schema_for_ir as plugin_contribution_schema_for_ir,
)
from loushang.plugin.protocol.declaration.codec import (
    PluginDeclarationDocumentCodec as PluginDeclarationDocumentCodec,
)
from loushang.plugin.protocol.declaration.documents import (
    MAX_PLUGIN_DECLARATIONS_PER_DOCUMENT as MAX_PLUGIN_DECLARATIONS_PER_DOCUMENT,
)
from loushang.plugin.protocol.declaration.documents import (
    PluginDeclarationDocument as PluginDeclarationDocument,
)
from loushang.plugin.protocol.declaration.envelopes import (
    PluginDeclaration as PluginDeclaration,
)
from loushang.plugin.protocol.declaration.matching import (
    DeclarationComparison as DeclarationComparison,
)
from loushang.plugin.protocol.declaration.matching import (
    DeclarationKey as DeclarationKey,
)
from loushang.plugin.protocol.declaration.matching import (
    compare_declarations as compare_declarations,
)
from loushang.plugin.protocol.declaration.matching import (
    matches_reservation as matches_reservation,
)
from loushang.plugin.protocol.declaration.reservations import (
    PluginContributionIndex as PluginContributionIndex,
)
from loushang.plugin.protocol.declaration.reservations import (
    PluginContributionReservation as PluginContributionReservation,
)
from loushang.plugin.protocol.declaration.sources import (
    PLUGIN_DECLARATION_DOCUMENT_MEDIA_TYPE as PLUGIN_DECLARATION_DOCUMENT_MEDIA_TYPE,
)
from loushang.plugin.protocol.declaration.sources import (
    PLUGIN_DECLARATION_DOCUMENT_SCHEMA_ID as PLUGIN_DECLARATION_DOCUMENT_SCHEMA_ID,
)
from loushang.plugin.protocol.declaration.sources import (
    PLUGIN_DECLARATION_SOURCE_VERSION as PLUGIN_DECLARATION_SOURCE_VERSION,
)
from loushang.plugin.protocol.declaration.sources import (
    PLUGIN_LOCAL_WORKER_CONFIGURATION_VERSION as PLUGIN_LOCAL_WORKER_CONFIGURATION_VERSION,
)
from loushang.plugin.protocol.declaration.sources import (
    PluginDeclarationSource as PluginDeclarationSource,
)
from loushang.plugin.protocol.declaration.sources import (
    PluginDeclarationSourceKind as PluginDeclarationSourceKind,
)
from loushang.plugin.protocol.declaration.sources import (
    PluginLocalWorkerConfiguration as PluginLocalWorkerConfiguration,
)
from loushang.plugin.protocol.declaration.values import (
    MAX_PLUGIN_DECLARATION_DOCUMENT_BYTES as MAX_PLUGIN_DECLARATION_DOCUMENT_BYTES,
)
from loushang.plugin.protocol.declaration.values import (
    PluginDeclarationCodecError as PluginDeclarationCodecError,
)
from loushang.plugin.protocol.declaration.values import (
    document_digest as document_digest,
)
from loushang.plugin.protocol.declaration.values import exact_document as exact_document
from loushang.plugin.protocol.declaration.values import (
    freeze_json_mapping as freeze_json_mapping,
)
from loushang.plugin.protocol.declaration.values import (
    require_identifier as require_identifier,
)
from loushang.plugin.protocol.declaration.values import thaw_json as thaw_json
from loushang.plugin.protocol.locators import (
    canonical_plugin_relative_path as canonical_plugin_relative_path,
)
from loushang.plugin.protocol.locators import (
    parse_plugin_entrypoint as parse_plugin_entrypoint,
)
from loushang.plugin.protocol.strict_json import (
    PluginJsonCodecError as PluginJsonCodecError,
)
from loushang.plugin.protocol.strict_json import (
    StrictPluginJsonCodec as StrictPluginJsonCodec,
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
