"""Frozen Coding module routes for the SDK compatibility importer."""

from __future__ import annotations

from loushang.harness.sdk_surface import (
    SdkModuleFacade,
    SdkModuleImports,
    install_sdk_module_imports,
)

from ._compat.package_facades import PACKAGE_FACADES
from ._compat.plugin_facades import PLUGIN_LIFECYCLE_FACADE
from ._compat.root_names import ALIASES as _SOURCE_ALIASES
from ._compat.root_names import NAMES as _ROOT_NAMES
from ._compat.root_names import OWNERS as _CURRENT_OWNERS
from .package._legacy_names import NAMES as _PACKAGE_NAMES
from .plugin_manager._legacy_names import NAMES as _MANAGER_NAMES

_ROUTES = {
    **_ROOT_NAMES,
    **{
        f"loushang.coding.package_{name}": f"loushang.coding.package.{name}"
        for name in (*_PACKAGE_NAMES, *PACKAGE_FACADES)
    },
    **{
        f"loushang.coding.{old}": f"loushang.coding.plugin_manager.{new}"
        for old, new in _MANAGER_NAMES.items()
    },
    **_CURRENT_OWNERS,
}


_WORKER_CANARY_VALUES = SdkModuleFacade.with_compatibility_imports(
    "Historical readiness and fingerprint values for the Worker canary.",
    (
        ("loushang.harness.worker._coding_canary_status",
         ("CODING_PRODUCT_WORKER_CANARY_VERSION", "CodingProductWorkerCanaryStatusV1"),
         ("CodingWorkerCanaryReadiness",)),
        ("loushang.harness.package_product._worker_product_authority",
         ("coding_product_worker_session_fingerprint",), ()),
        ("loushang.harness.worker.product_activation",
         (("_POSIX_QUERY_CONTAINED_PROFILE_ID", "CODING_PRODUCT_WORKER_NATIVE_PROFILE_ID"),
          ("_WINDOWS_LPAC_PROFILE_ID", "CODING_PRODUCT_WORKER_WINDOWS_NATIVE_PROFILE_ID")), ()),
    ),
)


def install() -> SdkModuleImports:
    return install_sdk_module_imports(
        "loushang.coding",
        aliases=_ROUTES,
        source_aliases=_SOURCE_ALIASES,
        bootstrap_marker="_coding_import_bootstrap",
        facades={
            "loushang.coding._product_worker_canary": _WORKER_CANARY_VALUES,
            "loushang.coding.hosted._worker_canary": _WORKER_CANARY_VALUES,
            **{f"loushang.coding.package.{name}": facade for name, facade in PACKAGE_FACADES.items()},
            "loushang.coding.plugin_manager.lifecycle": PLUGIN_LIFECYCLE_FACADE,
            "loushang.coding.plugin_manager.command_sdk": SdkModuleFacade.from_owner(
                "Coding SDK names for the fenced Plugin command client.",
                "loushang.harness.cli._coding_plugin_management",
                ("CodingPluginManagementCommandClientV1", "CodingPluginManagementCommandSdkError",
                 "open_coding_plugin_management_command_client", "open_coding_plugin_management_tui_command_client"),
                compatibility_names=("CODING_WORKSPACE_PLUGIN_MANAGEMENT", "CodingPluginLifecycleStateLayout",
                                     "resolve_coding_plugin_lifecycle_state_layout"),
            ),
            "loushang.coding.adapters._goal_store": SdkModuleFacade.from_owner(
                "Compatibility imports for the shared Goal store.",
                "loushang.harnesswork.integrations.goal_store",
                ("_GOAL_STORE_OWNER_ID", "GoalJournal", "goal_journal_path",
                 "is_goal_journal_filename", "open_goal_transcript_reader"),
                exports=("GoalJournal", "goal_journal_path", "is_goal_journal_filename",
                         "open_goal_transcript_reader"),
                postponed_annotations=True,
            ),
            "loushang.coding.session.continuity": SdkModuleFacade.from_owner(
                "Coding SDK names for Harness Continuity.",
                "loushang.harness.session._coding_continuity_lifetime",
                ("CODING_CONTINUITY_IMPLEMENTATION", "CODING_CONTINUITY_IMPLEMENTATION_VERSION",
                 "CODING_CONTINUITY_PROVIDER_ID", "CODING_EXPERIENCE_ID",
                 "CodingContinuityComposition", "CodingContinuityActivationBridge",
                 "CodingContinuityProvider", "ConflictedContinuityTargetError",
                 "StaleContinuityTargetError", "bind_coding_continuity",
                 "bind_coding_plugin_continuity", "get_coding_continuity_composition",
                 "resolve_coding_continuity_history_source", "shutdown_coding_continuity",
                 "supports_coding_continuity_secure_staging"),
                compatibility_names=("CodingContinuityRuntimePort", "CodingPreparedSessionOperation",
                                     "_CodingContinuityBindingReservation"),
            ),
            "loushang.coding.resume.history": SdkModuleFacade.with_compatibility_imports(
                "Compatibility imports for the historical transcript readers.",
                (("loushang.harness.session._coding_resume_history", (
                    "CodingResumeHeaderPreview", "CodingResumeHistoryPreview", "CodingResumeRecentPage",
                    "MAX_CODING_RESUME_HISTORY_BYTES", "inspect_coding_resume_header",
                    "read_coding_resume_header", "read_coding_resume_recent_page", "read_coding_resume_snapshot",
                ), (
                    "CodingCompositionProvenanceV1", "CodingActivationAttemptV1", "CodingRuntimeBindingV1",
                    "CodingRuntimeBindingV2", "project_coding_activation_attempt_path_v2",
                    "Path", "Literal", "ConversationHeader",
                )),),
                postponed_annotations=True,
            ),
            "loushang.coding.hosted.user_choice": SdkModuleFacade.with_compatibility_imports(
                "Compatibility imports for Hosted user choice and transcript recovery.",
                (("loushang.apphost.integrations.user_choice", (
                    "ASK_USER", "HostedUserChoice", "HostedUserChoiceRuntime", "UserChoicePromptV1",
                    "AgentTranscriptRecord", "recover_pending_choice", "pending_choice_from_transcript",
                    "Sequence", "logging",
                ), ("_UnverifiableChoice",)),),
                postponed_annotations=True,
            ),
        },
    )
