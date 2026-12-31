# 11E1 · PackageProduct 评审与接受

- Authority: descriptive — review and acceptance evidence
- Design status: not-applicable
- Implementation status: not-applicable
- Owner: Harness PackageProduct

2026-12-31，基线 `fb398d31f9613be091409b0d7535f27f59c6a465`。本地架构方法 master 干净，提交 `e3eee9793c5eb572191bbf88a777b464b7eeb649` 与治理画像一致。三位非作者 agent 隔离上下文独立静态审阅同一份[整体设计](package-product-design.md)和[现状清单](package-product-inventory.md)。提交 `b9102fd7e54ee7b1494a1ee1bd644475eb82f92e`，tree `55cf835ecb1e76ec0b30a6ecd2e9692b5daf2d49`。

## 结论与处置

1. **职责与生命周期 · pp1_owner，接受。** 核对产品准入、原账本与物理操作的分工，以及首次接受的锁顺序、运行期移交和 GC 守卫。11E4 详设必须保留分阶段证明。已复核 [product_runtime](../../../../src/loushang/harness/package_product/product_runtime.py) 的普通预检取来源、租约和清理，暂存与已发布预检分别取 inspect_checkpoint 和 inspect_published_checkpoint。将 test_plc9b_adoption_transaction、test_plc9b_staging_set_runtime 纳入届时本地对照。
2. **内聚与依赖 · pp1_edges，接受。** 独立复算三种导入口径，确认 Harness 一级运行时无环。11E2 应逐操作核对 _coding_source_snapshot 的迁移依赖、_coding_wheel_sources 的装配和 _local_source_catalog 的发布写入。已复核 [候选读取](../../../../src/loushang/harness/package_product/product_worker_candidate.py) 的前后 assert_current、受限捕获、策略与 owner 校验。11E3–4 保留 Linux 日志装配、只读与启动权限差别、绑定精确类型、失败清理及 PLC9A2、PLC9C0 的原路径清单检查。
3. **兼容与恢复 · pp1_compat，接受。** 既有契约要求旧工作区、精确身份、撤销和不确定状态均可复核。11E2 详设逐项核对动态类、别名、注解与序列化，使用 [工作区兼容测试](../../../../tests/coding/test_workspace_storage_compatibility.py) 核对切换与拒绝。已经发布或损坏的 fence 不得回落旧写者。11E4 对照 [恢复探针](../../../../tests/coding/probe_recovery.py) 与[信任探针](../../../../tests/coding/probe_trust.py)，复核列出候选后信任撤销、预留或代次变化时的拒绝与结算。

三方意见收齐，无阻塞。上述复核点均为现有约束的验证细化，无语义修订。Codex 作为受委托的 Harness 架构及 PackageProduct 设计负责人，依据 ARD-008、038 与 039 接受该版整体设计、组件方向和迁移顺序。保留 [11D](resource-binding-review.md) 与现有 PLC 契约。此次接受限于目标架构。各阶段详细设计、实现与交付分别验收。

## 基线核验与限制

- 全仓图同一结果复算 126 模块、11 组文件归属和出入度，核对 5 个运行时强连通分量、含类型边的变化和 10 条候选边的静态推演。图中没有放入未来接线。
- Linux 本地在未变更产品代码的候选上通过 17 项非联网用例。沿用受管 pytest 入口及 `-m "not live" --skip-host-runtime`。四个模块为 tests/coding 下的 test_package_source_snapshot、test_package_legacy_local_wheel、test_package_product_revision_recheck 与 test_package_product_worker_history_checkpoint。覆盖设置范围与锁、旧来源变化、固定字节与选择失效、历史检查点不一致。
- 当前只有基线证据。后续核对实际迁移后的包图、权限与性能，验证双向升级回退、原生 Windows、失败注入和完整交付检查。未添加门禁。
