"""Explicit public Coding SDK types from their implementation owners."""

from typing import Literal

from loushang.ai.model import ModelSelection
from loushang.coding.arch import (
        CODING_ARCH_TOOL_PACK,
        INSPECT_IMPORT_GRAPH_TOOL_NAME,
        ImportGraphToolRuntime,
        create_inspect_import_graph_tool_definition,
        register_coding_arch_tools,
)
from loushang.coding.composition.bootstrap import (
        AgentSessionServices,
        BootstrapServices,
        CreateAgentSessionResult,
        CwdBoundServicesAudit,
        CwdBoundServicesAuditIssue,
        ExtensionFlagValues,
        create_agent_session,
        create_agent_session_from_services,
        create_agent_session_result,
        create_agent_session_runtime,
        create_agent_session_services,
        create_services,
)
from loushang.coding.composition.capabilities import (
        CODING_ARCH_CAPABILITY,
        CODING_LSP_CAPABILITY,
)
from loushang.coding.composition.sets import (
        CodingCompositionSetId,
        CodingCompositionSetPlan,
        resolve_coding_composition_set,
)
from loushang.coding.prompt import assemble_system_prompt
from loushang.coding.resources.runtime import (
        CodingResourceLoader as DefaultResourceLoader,
)
from loushang.coding.resources.tool_pack import (
        CODING_BUILTIN_TOOL_NAMES,
        CODING_BUILTIN_TOOL_PACK,
        CODING_TOOL_NAMES,
        create_coding_tool_definition,
        create_coding_tool_definitions,
        create_coding_tools,
)
from loushang.coding.runtime import AgentSessionRuntime
from loushang.coding.sdk_surface import (
        SdkSurfaceCompatibilityReport,
        SdkSurfaceSnapshot,
        check_sdk_surface_compatibility,
        get_sdk_surface_snapshot,
)
from loushang.coding.session.manager import SessionManager
from loushang.harness.config.agent import (
        CapabilityMountMode,
        ControlConfig,
        HeadlessApprovalMode,
        SettingsManager,
        ToolSettings,
)
from loushang.harness.session.inspection import (
        ContextUsage,
        SessionStats,
        TokenUsageTotals,
)
from loushang.harness.transcript import CompactionDecision, ContextUsageSnapshot
from loushang.harness.transcript import (
        TranscriptNavigationResult as TreeNavigationResult,
)

_CODING_PRODUCT_ID: str
_CODING_ARCH_CAPABILITY: str
_CODING_LSP_CAPABILITY: str
_CodingCompositionSetId = Literal["coding-minimal", "coding-standard", "coding-architecture"]
_CODING_COMPOSITION_SET_CHOICES: tuple[_CodingCompositionSetId, ...]

__all__ = [
    "AgentSessionServices",
    "AgentSessionRuntime",
    "BootstrapServices",
    "CODING_BUILTIN_TOOL_NAMES",
    "CODING_BUILTIN_TOOL_PACK",
    "CODING_ARCH_CAPABILITY",
    "CODING_ARCH_TOOL_PACK",
    "CODING_LSP_CAPABILITY",
    "CODING_TOOL_NAMES",
    "CapabilityMountMode",
    "CodingCompositionSetId",
    "CodingCompositionSetPlan",
    "CompactionDecision",
    "ContextUsage",
    "ContextUsageSnapshot",
    "ControlConfig",
    "CreateAgentSessionResult",
    "CwdBoundServicesAudit",
    "CwdBoundServicesAuditIssue",
    "DefaultResourceLoader",
    "ExtensionFlagValues",
    "HeadlessApprovalMode",
    "INSPECT_IMPORT_GRAPH_TOOL_NAME",
    "ImportGraphToolRuntime",
    "ModelSelection",
    "ToolSettings",
    "TreeNavigationResult",
    "SessionManager",
    "SdkSurfaceCompatibilityReport",
    "SdkSurfaceSnapshot",
    "SettingsManager",
    "SessionStats",
    "TokenUsageTotals",
    "assemble_system_prompt",
    "create_agent_session",
    "create_agent_session_from_services",
    "create_agent_session_result",
    "create_agent_session_services",
    "create_coding_tool_definition",
    "create_coding_tool_definitions",
    "create_coding_tools",
    "create_inspect_import_graph_tool_definition",
    "create_agent_session_runtime",
    "create_services",
    "check_sdk_surface_compatibility",
    "get_sdk_surface_snapshot",
    "register_coding_arch_tools",
    "resolve_coding_composition_set",
]
