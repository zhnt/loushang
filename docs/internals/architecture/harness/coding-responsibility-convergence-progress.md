# COD-RESP-GOAL-002 执行记录（当前摘要）

- Status: historical ledger condensed; slice-by-slice logs retired from the
  working tree and remain recoverable from Git history if needed.
- Authority: descriptive progress summary for [COD-RESP-GOAL-002](coding-responsibility-convergence-goal.md).
- Current ownership authority: [Harness Current Owner Map](current-owner-map.md)
  and the component architecture documents, not individual historical entries.

## 1. 当前总账口径

- **起点基线**：原 Goal 冻结清单（1,845 份生产源码），系统合计 **634,794** 物理行
  （Coding 137,755；Harness 328,319；其余区域 168,720）。
- **A81 复核切点**（`5b6e702d5b514b0ad90e6e929ea2ea1ac16ba220`，1,967 份生产源码）：
  - Coding：114,179（**−23,576**）
  - Harness：359,514（**+31,195**，其中 Worker +17,502、Package Product +5,832、Session +3,760）
  - 系统合计：647,780（**+12,986**；扣除同期主线净增 3,583 后，重构与适配残差为 +9,403）
- **后续 A82–A146**：职责继续向 Harness/AppHost 归位，Coding 归属从约 112.7k
  继续下降（A146 记录 Coding 单切片减 45 行），但**职责迁移不等于系统净去重**；
  多轮切片存在 Code 减少、Harness/AppHost 等接收层增加的净增成本。
- **现行成本准则（2026-11-09 用户修订）**：以职责分明、高内聚低耦合、优先复用
  已有组件为先；允许必要薄适配带来系统总行数适度增加，不再把系统低于
  634,794 行作为硬性完成条件。所有接收与适配成本仍须全计账，不得把代码
  搬移宣称为系统去重。

## 2. 已确认收敛的边界

- 普通启动、显式 Canary、操作员查询的 Worker Provider 签发与选择已归并；
- 五类 Windows Worker 离线审阅共用静止锁与 GC 读锁，四类退休路径共用根删除
  意图、持久记录读取、冲突扫描与完成收据发布；
- Resume 首输入提交、live 恢复程序、builtin Plugin 启动、Goal/Work 来源冷读、
  规划 waiter/cache 寿命已归入 Harness / HarnessWork / AppHost 原 owner；
- 受管服务（`loushang-mux service`）与 `lmux` 共用同一份 AppHost 启动配置，
  Coding 仅保留产品标识与平台旧服务启动限制。

## 3. 未关闭项与验收限制

- **整体目标仍为 partial**：Coding 归属 ≤11,800 物理行、完整 P1–P4 端到端验收
  及最终归属复核尚未完成；
- **托管/受管启动环境限制**：部分 managed 部署 fixture 因祖先目录权限校验在
  setup 阶段失败（曾记录 17 项），不得放宽产品路径安全校验或改写为全绿；
- **历史回归失败需按切点核对**：多轮组合回归曾出现与已合并 main 对照一致的
  既有失败节点（如旧 C54/C50 消费者 Map 过时、原 7 项架构事实断言过时），
  修正后仅对受影响节点补验，不宣称全量批次全绿；
- **平台与原生验证缺口**：Windows 原生 LPAC/Job/崩溃恢复及 Darwin 原生子进程
  路径仍需按当前 HEAD 取得原生证据，离线合同或旧切点证据不能外推；
- **无消费者薄壳清理**：仅删除已退出主路且无消费者（含无反射/pickle 依赖）
  的私有转发；`_coding_*.py` 兼容锚点继续按 ARD-008 保留。

## 4. 后续记录规则

新的重构任务应使用独立专项文档或 PR 记录描述改动与验证结果；本文件只维护
最新总账与未关闭项，不再追加逐切片长日志。当前代码职责以
[Current Owner Map](current-owner-map.md) 为准。
