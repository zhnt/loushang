# Session 生命周期方案三视角评审

- Authority: descriptive — independent review evidence
- Design status: not-applicable
- Implementation status: not-applicable
- Owner: Harness Session / Plugin Management / Coding 协调 agent
- 日期 2026-12-15。[方案及验证明细](2026-12-15-session-lifecycle-cost.md)所列本地源码和方法版本为两轮共同基线。

三个独立 AI 评审者分别在新上下文只读审查固定 R1 和源码，未交换初评。协调 agent 合并修订后交原评审者分别复核 R2。SHA-256 如下。

| 修订 | 摘要 |
| --- | --- |
| R1 | `173638278ba0767013ff9b4738ce8144cdf25c541a2960b642173f536f1428d0` |
| R2 | `6e37736677a70cda93da233248e8e25a636ddaec4e34f869897de0547baa3e90` |

## 发现与处理

下列位置相对 src/loushang，除 A1 外均位于 harness。每项的故障场景及通过条件见方案同编号。

| 编号与评审者 | 当前依据 | 对方案的修改 |
| --- | --- | --- |
| A1 cost | harnesstui/conversation/startup_host.py:229,317,517,555 | 分开 Opening、可提交与回显，退出计至终端恢复 |
| A2 cost | session/_plugin_retirement.py:85–134 | 加入单实例百万目标、争锁、内存和断点续跑 |
| A3 cost | transcript/directory.py:563–614，cli/session_resolution.py:257–282 | 测实际读取分页与索引异常，分离列表交付 |
| B1 safety | plugin_management/instance_runtime.py:561–583，security_acceptance.py:223–245 | 幂等结果不续期授权 |
| B2 safety | plugin_management/instance_runtime.py:677–710,921–929 | 保留普通切换前的合法家族，子代优先恢复 |
| B3 safety | plugin_management/package_gc_reservation.py:539–584 | 删除预留独立于任务租期，禁止按路径盲重试 |
| C1 migration | package_product/product_root_gc_runtime.py:301–303，session/plugin_lifecycle/_owner_evidence.py:390–449 | 导入只演练，全部写者可隔离后再切换 |
| C2 migration | plugin_management/ledger.py:255–268,455–478，package_lifecycle.py:589–596 | 迁移双键、请求、结果及未完成步骤 |
| C3 migration | session/plugin_lifecycle/_membership.py:334–369，package_product/product_root_gc_runtime.py:286–314 | 区分认领超时与死亡，保留离线 GC |

## 复核结论

cost、safety、migration 分别复核 A1–A3、B1–B3、C1–C3，均报告方案层面无剩余阻断。migration 按 Git blob `a3a5df99b379828e81fd74612368efe302253c87` 核对，协调 agent 对同一文件同时计算 Git blob 和 SHA-256，确认与 R2 一致。

协调 agent 接受 R2 作为进入基准和原型阶段的工作方案。架构协议仍为提案。尚需冻结测量预算、证明旧写者隔离、双键重试、旧执行者隔离和同路径重建安全，并以竞态和规模证据选定存储。若不能证明，保留原安全路径，记录未达标范围。本轮不包含产品实现、数据切换、性能达标声明或 PR 门禁变更。
