# 11B 外部私有引用清单

- Authority: descriptive — [ARD-039](../decisions/accepted/ARD-039-harness-consumer-contracts.md) validation
- Design status: not-applicable
- Implementation status: partial
- Owner: Harness and consumers

## 口径

11A 提交 `995eaac8d` 与 11B 提交 `3ccae92c4` 对照。将[现有 Coding 检查](../../../../tests/architecture/test_coding_private_harness_imports.py) 的扫描根依次置为 src/loushang 下除 harness 外的一级包。对绝对导入按调用文件、目标模块、是否私有模块、私有符号集合去重。包含类型引用。表中路径省略 src/loushang/ 与 .py，目标省略 loushang.harness.。空符号列表示命中私有模块路径。动态导入、属性访问和运行时调用次数不在本口径内。

| 消费方 | 原记录 | 现记录 | 减少 |
| --- | ---: | ---: | ---: |
| apphost | 52 | 36 | 16 |
| coding | 35 | 33 | 2 |
| harnesstui | 4 | 3 | 1 |
| harnesswork | 4 | 3 | 1 |
| ppt | 0 | 0 | 0 |
| 总计 | 95 | 75 | 20 |

## 11C 复核

下表保留 11B 原始口径。[11C 整体验收](session-consolidation-verification.md)记录了后续三条迁出、关闭权和仍需原身份的调用。当前共 72 条，其中 Coding 32 条、HarnessTUI 1 条，其他消费方数量不变。

## 保留原因与下一次核对

- 历史身份由兼容模块维护。保留原类、pickle 路径及精确身份。
- 配置与文件涉及缺省值标志、稳定读取与原子写入。由设置和存储组件核对故障语义后再迁移。
- 写入及恢复证明涉及原记录类型、准入凭据、回合接续和持有者。11C 应区分可抽取的查询与不可替代的具体身份。
- 宿主执行与关闭包括原任务复用、尝试、Worker 接收与私有日志。11C 核对关闭权，11E 核对平台回执。
- 装配与代次保留基础包、发布与释放的现有继承关系。11C 按组装和生命周期边界复查。
- 审批与持久父记录关联原签发和日志顺序。插件消费方与审批组件在 11G 对照撤权与重放。
- 包与回执在 11E 检查旧路径、预览查询的隔离和原始证据。
- 命令与租约涉及 CLI 早期分派、委托、工作树和长命令。随对应调用方复核，不能把原始执行能力直接交给视图。

这些分类用于排查，不是永久豁免或增加合并条件。只有实际迁出的 Coding 项从原基线中删除。

## 按原调用点对照

| 调用文件 | Harness 模块 | 私有符号 | 迁出路径或保留组 |
| --- | --- | --- | --- |
| `apphost/client_preferences` | `config.store` | `_write_json_atomically` | 配置与文件 |
| `apphost/integrations/_canonical_transcript_catalog` | `journal._owned_io` |  | C1 清理、IO 与会话操作 |
| `apphost/integrations/_canonical_transcript_catalog` | `session._cleanup` |  | C1 清理、IO 与会话操作 |
| `apphost/integrations/_canonical_transcript_catalog` | `transcript` | `_canonical_header` | 写入及恢复证明 |
| `apphost/integrations/_canonical_transcript_catalog` | `transcript._canonical_header` | `_CanonicalTranscriptSourceMethods` | 写入及恢复证明 |
| `apphost/integrations/_canonical_transcript_catalog` | `transcript._resume_continuation` |  | 写入及恢复证明 |
| `apphost/integrations/_canonical_transcript_catalog` | `transcript._resume_continuation` | `_ResumeWriterHistory`、`_SourcedResumeHistory` | 写入及恢复证明 |
| `apphost/integrations/_canonical_transcript_catalog` | `transcript.store_admission` | `_TranscriptStoreCatalogObservations` | 写入及恢复证明 |
| `apphost/integrations/_coding_explicit_canary` | `worker._coding_canary_status` |  | 宿主执行与关闭 |
| `apphost/integrations/_coding_explicit_canary` | `worker._product_attempt_lifecycle` | `_NativeWorkerProbeAttempt` | 宿主执行与关闭 |
| `apphost/integrations/_coding_explicit_composition` | `sdk_surface` | `_restore_identity` | 历史身份 |
| `apphost/integrations/_coding_explicit_product` | `sdk_surface` | `_restore_identity` | 历史身份 |
| `apphost/integrations/_coding_explicit_product` | `worker._coding_canary_status` |  | 宿主执行与关闭 |
| `apphost/integrations/_coding_explicit_product` | `worker._product_attempt_lifecycle` | `_BoundProductWorkerAttempt` | 宿主执行与关闭 |
| `apphost/integrations/_coding_hosted_history` | `sdk_surface` | `_restore_identity` | 历史身份 |
| `apphost/integrations/_coding_hosted_history` | `session._coding_resume_history` |  | C2 恢复读取 |
| `apphost/integrations/_coding_hosted_history` | `session._coding_resume_model_outcome` |  | C2 恢复读取 |
| `apphost/integrations/_coding_hosted_history` | `transcript._coding_resume_input_lookup` |  | C2 恢复读取 |
| `apphost/integrations/_coding_hosted_identity` | `sdk_surface` | `_restore_identity` | 历史身份 |
| `apphost/integrations/_coding_launch` | `sdk_surface` | `_restore_identity` | 历史身份 |
| `apphost/integrations/_coding_stdio_launch` | `sdk_surface` | `_restore_identity` | 历史身份 |
| `apphost/integrations/_explicit_canary_state` | `journal._private_operations` | `_PrivateJournalOperations`、`_SelectionRecordMethods`、`_SelectionSnapshotMethods` | 宿主执行与关闭 |
| `apphost/integrations/_explicit_canary_state` | `journal._private_operations` | `_SELECTION_RECORD_VERSION` | 宿主执行与关闭 |
| `apphost/integrations/_explicit_canary_state` | `journal._private_operations` | `_SelectionOperation` | 宿主执行与关闭 |
| `apphost/integrations/_explicit_canary_state` | `journal._private_operations` | `_SelectionState` | 宿主执行与关闭 |
| `apphost/integrations/_explicit_canary_state` | `sdk_surface` | `_restore_identity` | 历史身份 |
| `apphost/integrations/_goal_commands` | `journal._owned_io` |  | C1 清理、IO 与会话操作 |
| `apphost/integrations/_session_projection` | `runtime._owned_tasks` | `_get_close_task` | 宿主执行与关闭 |
| `apphost/integrations/_session_projection` | `sdk_surface` | `_restore_identity` | 历史身份 |
| `apphost/integrations/_session_projection` | `session._coding_resume_history` |  | C2 恢复读取 |
| `apphost/integrations/_session_projection` | `session.bootstrap_construction` | `_AttachedWorkspaceExecutionRoots` | C3 工具声明与根 |
| `apphost/integrations/_session_projection` | `transcript._coding_resume_input_lookup` |  | C2 恢复读取 |
| `apphost/integrations/_session_projection` | `transcript._resume_continuation` |  | 写入及恢复证明 |
| `apphost/integrations/resource_tools` | `session.bootstrap_construction` | `_AttachedWorkspaceExecutionRoots` | C3 工具声明与根 |
| `apphost/integrations/session_control` | `config.agent._settings_patch` |  | 配置与文件 |
| `apphost/integrations/session_control` | `journal._owned_io` |  | C1 清理、IO 与会话操作 |
| `apphost/integrations/session_control` | `package_product._application_runtime` | `_HostedResumeWorkspace` | 包与回执 |
| `apphost/integrations/session_control` | `runtime._owned_tasks` | `_get_close_task` | 宿主执行与关闭 |
| `apphost/integrations/session_control` | `session._cleanup` |  | C1 清理、IO 与会话操作 |
| `apphost/integrations/session_control` | `session._resume_continuation` |  | 写入及恢复证明 |
| `apphost/integrations/session_control` | `session._resume_continuation` | `_PublishedResumeInput`、`_RecordedActivationPlan`、`_ResumeContinuationSession` | 写入及恢复证明 |
| `apphost/integrations/session_control` | `session.agent_product_runtime` | `_SessionPlanningConfiguration`、`_SessionPlanningSlot` | 写入及恢复证明 |
| `apphost/integrations/session_control` | `session.approval_interaction` | `_RootResumeApprovalPresentation` | C4 未激活权限 |
| `apphost/integrations/session_control` | `transcript._coding_resume_attempt` |  | C2 恢复读取 |
| `apphost/integrations/session_control` | `transcript._coding_resume_input_lookup` |  | C2 恢复读取 |
| `apphost/integrations/session_control` | `transcript._coding_resume_projection` |  | C2 恢复读取 |
| `apphost/integrations/session_control` | `transcript._resume_continuation` |  | 写入及恢复证明 |
| `apphost/integrations/session_control` | `transcript._resume_continuation` | `_ResumeContinuationTranscript`、`_ResumeInputQuery`、`_ResumePlanRead` | 写入及恢复证明 |
| `apphost/integrations/session_control` | `transcript._resume_continuation` | `_SourcedResumeHistory` | 写入及恢复证明 |
| `apphost/integrations/session_product` | `journal._private_operations` | `_PrivateJournalOperations`、`_SelectionSnapshotMethods` | 宿主执行与关闭 |
| `apphost/integrations/session_product` | `runtime._owned_tasks` | `_UnpublishedProductOwners`、`_get_close_task` | 宿主执行与关闭 |
| `apphost/integrations/session_product` | `worker._product_attempt_lifecycle` | `_BoundProductWorkerAttempt`、`_JoinedWorkerStatus`、`_NativeWorkerProbeAttempt`、`_NativeWorkerProbeRun`、`_ProbeReceiptBinding`、`_ProductWorkerRuntimeJoin`、`_require_worker_join_receipt`、`_require_worker_join_status` | 宿主执行与关闭 |
| `coding/adapters/agent_invocation` | `tools.agent_delegate` | `_CliAgentInvocationAdapter` | 命令与租约 |
| `coding/arch/_plugin_tool_owner` | `session.tool_owner_binding` | `_ReservedToolPackOwner` | C3 工具声明与根 |
| `coding/cli/__init__` | `host.product_host` | `_EarlyScreenRun` | 命令与租约 |
| `coding/cli/__main__` | `host.product_host` | `_EarlyCommand`、`_EarlyScreenWorkspace` | 命令与租约 |
| `coding/composition/base_owners` | `session.tool_owner_binding` | `_StandardCommandPackOwner`、`_WorkspaceToolPackOwner` | 装配与代次 |
| `coding/composition/base_plugin` | `plugin_management.assembly` | `_ManagedPluginErrors` | 装配与代次 |
| `coding/composition/base_plugin` | `session.product_composition_assembly` | `_PreparedBasePluginComposition` | 装配与代次 |
| `coding/composition/capability_plugins` | `approval._plugin_issuance` |  | 审批与持久父记录 |
| `coding/composition/capability_plugins` | `approval._plugin_resume_parents` |  | 审批与持久父记录 |
| `coding/composition/capability_plugins` | `approval._plugin_resume_parents` | `_PluginResumeParentMethods` | 审批与持久父记录 |
| `coding/composition/capability_plugins` | `plugin_management.assembly` | `_ManagedPluginErrors` | 装配与代次 |
| `coding/composition/capability_plugins` | `session.plugin_lifecycle._composition_cleanup` | `_PublishedCapabilityComposition` | 装配与代次 |
| `coding/composition/capability_plugins` | `session.product_composition_assembly` | `_PreparedCapabilityComposition` | 装配与代次 |
| `coding/composition/continuity` | `session.continuity_lifetime` | `_continuity_lifecycle_error` | 装配与代次 |
| `coding/composition/product_capability_plugins` | `approval._plugin_resume_parents` |  | 审批与持久父记录 |
| `coding/composition/sets` | `session.composition_evidence` | `_CompositionPluginRequestRecord`、`_CompositionSetPlanRecord` | 装配与代次 |
| `coding/lsp/_deferred_generation` | `session.plugin_lifecycle._composition_cleanup` | `_PublishedCapabilityComposition` | 装配与代次 |
| `coding/lsp/_deferred_generation` | `session.tool_owner_binding` | `_DeferredSessionCapabilityGeneration` | 装配与代次 |
| `coding/lsp/_plugin_tool_owner` | `session.tool_owner_binding` | `_ReservedToolPackOwner` | C3 工具声明与根 |
| `coding/package/product_preview` | `package_product._coding_package_layout` | `_workspace_scope_id` | 包与回执 |
| `coding/package/product_worker_query_consumer` | `worker.facet_proxy` | `_WorkerSymbolFacetConsumer` | 宿主执行与关闭 |
| `coding/package/product_worker_session_composition` | `package_product._worker_product_authority` |  | 宿主执行与关闭 |
| `coding/package/product_worker_session_composition` | `session._worker_provider` |  | 宿主执行与关闭 |
| `coding/package/product_worker_session_composition` | `session.product_composition_assembly` | `_WorkerOrdinarySessionBindingMethods` | 宿主执行与关闭 |
| `coding/plugin_manager/explanation` | `package_product._application_runtime` | `_FencedProductOperationExplanationQuery` | 包与回执 |
| `coding/plugin_manager/preview` | `plugin_management.current_preview` | `_FencedProductPreviewQuery` | 包与回执 |
| `coding/resume/activation_plan` | `session.agent_product_runtime` | `_SessionPlanningConfiguration`、`_SessionPlanningSlot` | 写入及恢复证明 |
| `coding/resume/activation_plan` | `session.resume` | `_ActivationOwnerInputRecord`、`_ActivationOwnerSelectionRecord`、`_SessionActivationPlanRecord` | 写入及恢复证明 |
| `coding/resume/continuation` | `approval._plugin_resume_parents` |  | 审批与持久父记录 |
| `coding/runtime/agent_session_runtime` | `session.agent_product_runtime` | `_ApplicationAgentRuntime`、`_CodingRuntimeResumeHistory`、`_ConfiguredSessionResumePlanning`、`_PreparedAgentProductResume` | 写入及恢复证明 |
| `coding/session/agent_session` | `session.resume` | `_ResumeContinuationSession` | 写入及恢复证明 |
| `coding/session/agent_session` | `session.tool_owner_binding` | `_SessionLanguageServerAccess` | 装配与代次 |
| `coding/session/manager` | `transcript._coding_resume_projection` | `_CodingResumeTranscript` | 写入及恢复证明 |
| `coding/session/manager` | `transcript._resume_continuation` | `_ResumeWriterPlanProof` | 写入及恢复证明 |
| `coding/workspace/worktree` | `multiagent.workspace` | `_ConfiguredGitWorktreeLeasePort` | 命令与租约 |
| `harnesstui/conversation/agent_application` | `session._resume_continuation` | `_DisplayedResumeHistory`、`_PublishedResumeInput`、`_ResumeContinuationSession` | 写入及恢复证明 |
| `harnesstui/conversation/agent_application` | `transcript._resume_continuation` | `_ResumeViewHistory` | 写入及恢复证明 |
| `harnesstui/conversation/controller` | `session.operations` | `_bind_session_operations` | C1 清理、IO 与会话操作 |
| `harnesstui/selection/binding` | `config.agent._settings_patch` |  | 配置与文件 |
| `harnesswork/integrations/goal_store` | `sdk_surface` | `_restore_identity` | 历史身份 |
| `harnesswork/integrations/goal_store` | `transcript.jsonl_file` | `_read_stable_regular_file` | 配置与文件 |
| `harnesswork/integrations/session_goal` | `journal._owned_io` |  | C1 清理、IO 与会话操作 |
| `harnesswork/integrations/verification` | `session.bash` | `_execute_bash_with_complete_error` | 命令与租约 |
