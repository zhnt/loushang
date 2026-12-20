"""Coding LSP policy for an independently activated Session capability."""

from __future__ import annotations

from dataclasses import dataclass

from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.lsp._plugin_tool_owner import CodingLspToolOwner
from loushang.coding.lsp._provider_api import (
    CODING_LSP_CAPABILITY_DEFINITION,
    CODING_LSP_SESSION_REQUIREMENT,
    CODING_LSP_TOOL_RUNTIME_REQUIREMENT,
    CodingLspSessionCapabilityConsumer,
)
from loushang.harness.capabilities.graph_runtime import CapabilityFacetSet
from loushang.harness.session.plugin_lifecycle._composition_cleanup import (
    _PublishedCapabilityComposition,
)
from loushang.harness.session.tool_owner_binding import (
    _DeferredSessionCapabilityGeneration,
)
from loushang.harness.workspace.process.lsp_contracts import CodingLspSessionAccess


@dataclass(slots=True)
class CodingDeferredLspGeneration(
    _DeferredSessionCapabilityGeneration[
        _PublishedCapabilityComposition, CodingLspSessionAccess
    ]
):
    _product_id = CODING_PRODUCT_ID
    _plugin_id = "coding.lsp.default"
    _label = "LSP"
    _runtime_claim_prefix = "coding-session-runtime"
    _child_runtime_prefix = "coding-lsp"
    _capability = CODING_LSP_CAPABILITY_DEFINITION
    _tool_requirement = CODING_LSP_TOOL_RUNTIME_REQUIREMENT
    _session_requirement = CODING_LSP_SESSION_REQUIREMENT
    _tool_owner_type = CodingLspToolOwner

    @staticmethod
    def _access_from(capture: CapabilityFacetSet) -> CodingLspSessionAccess:
        return CodingLspSessionCapabilityConsumer(capture).access
