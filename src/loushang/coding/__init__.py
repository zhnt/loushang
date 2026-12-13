"""Public Coding entrypoints without eager runtime imports."""

import sys as _sys
from contextlib import suppress as _suppress
from importlib import import_module as _import_module
from typing import Any as _Any
from typing import Literal as _Literal
from typing import get_args as _get_args

_CODING_PRODUCT_ID = "coding"
_CODING_ARCH_CAPABILITY = "coding.arch"
_CODING_LSP_CAPABILITY = "coding.lsp"
_CodingCompositionSetId = _Literal["coding-minimal", "coding-standard", "coding-architecture"]
_CODING_COMPOSITION_SET_CHOICES = _get_args(_CodingCompositionSetId)


class _DeferredComponentImports:
    _coding_import_bootstrap = True

    def find_spec(self, fullname: str, path: _Any = None, target: _Any = None) -> _Any:
        if not fullname.startswith("loushang.coding.") or fullname in {
            "loushang.coding._component_imports",
            "loushang.coding._compat",
            "loushang.coding._compat.root_names",
            "loushang.coding.cli",
            "loushang.coding.cli.__main__",
            "loushang.coding.package",
            "loushang.coding.plugin_manager",
        }:
            return None
        owner = _import_module("loushang.coding._component_imports").install()
        with _suppress(ValueError):
            _sys.meta_path.remove(self)
        return owner.find_spec(fullname, path, target)


_sys.meta_path.insert(0, _DeferredComponentImports())

# Preserve the public import order and resolve each symbol from its original owner.
_EXPORTS: dict[str, str | tuple[str, str]] = {
    "AgentSessionServices": 'loushang.coding.composition.bootstrap',
    "AgentSessionRuntime": "loushang.coding.runtime",
    "BootstrapServices": 'loushang.coding.composition.bootstrap',
    "CODING_BUILTIN_TOOL_NAMES": 'loushang.coding.resources.tool_pack',
    "CODING_BUILTIN_TOOL_PACK": 'loushang.coding.resources.tool_pack',
    "CODING_ARCH_CAPABILITY": 'loushang.coding.composition.capabilities',
    "CODING_ARCH_TOOL_PACK": "loushang.coding.arch",
    "CODING_LSP_CAPABILITY": 'loushang.coding.composition.capabilities',
    "CODING_TOOL_NAMES": 'loushang.coding.resources.tool_pack',
    "CapabilityMountMode": "loushang.harness.config.agent",
    "CodingCompositionSetId": 'loushang.coding.composition.sets',
    "CodingCompositionSetPlan": 'loushang.coding.composition.sets',
    "CompactionDecision": "loushang.harness.transcript",
    "ContextUsage": "loushang.harness.session.inspection",
    "ContextUsageSnapshot": "loushang.harness.transcript",
    "ControlConfig": "loushang.harness.config.agent",
    "CreateAgentSessionResult": 'loushang.coding.composition.bootstrap',
    "CwdBoundServicesAudit": 'loushang.coding.composition.bootstrap',
    "CwdBoundServicesAuditIssue": 'loushang.coding.composition.bootstrap',
    "DefaultResourceLoader": ("loushang.coding.resources.runtime", "CodingResourceLoader"),
    "ExtensionFlagValues": 'loushang.coding.composition.bootstrap',
    "HeadlessApprovalMode": "loushang.harness.config.agent",
    "INSPECT_IMPORT_GRAPH_TOOL_NAME": "loushang.coding.arch",
    "ImportGraphToolRuntime": "loushang.coding.arch",
    "ModelSelection": "loushang.ai.model",
    "ToolSettings": "loushang.harness.config.agent",
    "TreeNavigationResult": ("loushang.harness.transcript", "TranscriptNavigationResult"),
    "SessionManager": 'loushang.coding.session.manager',
    "SdkSurfaceCompatibilityReport": "loushang.coding.sdk_surface",
    "SdkSurfaceSnapshot": "loushang.coding.sdk_surface",
    "SettingsManager": "loushang.harness.config.agent",
    "SessionStats": "loushang.harness.session.inspection",
    "TokenUsageTotals": "loushang.harness.session.inspection",
    "assemble_system_prompt": "loushang.coding.prompt",
    "create_agent_session": 'loushang.coding.composition.bootstrap',
    "create_agent_session_from_services": 'loushang.coding.composition.bootstrap',
    "create_agent_session_result": 'loushang.coding.composition.bootstrap',
    "create_agent_session_services": 'loushang.coding.composition.bootstrap',
    "create_coding_tool_definition": 'loushang.coding.resources.tool_pack',
    "create_coding_tool_definitions": 'loushang.coding.resources.tool_pack',
    "create_coding_tools": 'loushang.coding.resources.tool_pack',
    "create_inspect_import_graph_tool_definition": "loushang.coding.arch",
    "create_agent_session_runtime": 'loushang.coding.composition.bootstrap',
    "create_services": 'loushang.coding.composition.bootstrap',
    "check_sdk_surface_compatibility": "loushang.coding.sdk_surface",
    "get_sdk_surface_snapshot": "loushang.coding.sdk_surface",
    "register_coding_arch_tools": "loushang.coding.arch",
    "resolve_coding_composition_set": 'loushang.coding.composition.sets',
}

def __getattr__(name: str) -> _Any:
    if name not in _EXPORTS:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from KeyError(name)

    from loushang.harness.sdk_surface import resolve_sdk_export

    return resolve_sdk_export(name, _EXPORTS, globals())


def __dir__() -> list[str]:
    return sorted({*globals(), *_EXPORTS})


__all__ = list(_EXPORTS)
