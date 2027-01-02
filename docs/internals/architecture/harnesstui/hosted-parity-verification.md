# 11J2b · 证据范围与复核

- Authority: descriptive — 设计阶段的基线证据
- Design status: not-applicable
- Implementation status: 基线 `9ffbcbf4592cce0fbf70937edffdc11b1258efec`，2027-01-02，Linux
- Owner: HarnessTUI、AppServer、AppService、Coding、GUI

[盘点](hosted-contract-inventory.md)记录静态计量口径和文件位置。此次没有修改运行时代码、依赖、旧工作区或 CI。未连接用户的后台应用、运行联网模型或修改正在执行的会话。

## 复核点

| 结论 | 交叉核对 | 限制 |
| --- | --- | --- |
| 执行层有 Goal 语义 | [协议往返](../../../../tests/appserver/test_execution_protocol.py)、[执行型](../../../../src/loushang/appservice/goal.py)与[交互型](../../../../src/loushang/appservice/execution_goal.py)服务、[工作区交互测试](../../../../tests/coding/test_hosted_interactive_goal.py)、[Embedded 对照](../../../../tests/coding/test_goal_entry_equivalence.py) | 没有在 lmux 发起交互 Goal。服务能力的存在不能证明 Python 远程适配已接通 |
| 消费副本有顺序约束 | [服务测试](../../../../tests/appservice/test_execution_service.py)、[快照测试](../../../../tests/appservice/test_execution_snapshot.py)、[旧附件与控制代次](../../../../tests/appservice/test_client_scope.py)、[客户端恢复](../../../../tests/appserver/test_execution_recovery.py) | 11J2a 的[终端证据](../coding/lmux-first-use-verification.md)另列，不能从人工跳号推断实际失步成因 |
| 工具管理与实际调用需要分别验收 | [会话命令测试](../../../../tests/coding/test_hosted_session_commands.py)、[GUI 操作](../../../../gui/tests/sessionControls.test.tsx)、[既有受管工具验证](../harness/hosted-tools-verification.md) | 目录和开关不证明工具调用事件完整，也不证明所有入口已读写同一份样本 |
| 客户端入口不同 | [GUI 投影](../../../../gui/tests/nativeLiveClient.test.ts)、[输入与队列](../../../../gui/tests/turnControls.test.tsx)、[输入历史](../../../../gui/tests/sessionHistory.test.tsx) | 前端组件测试不替代 Rust 集成、真实 Tauri、浏览器或端到端工具效果测试 |

## 本次执行

使用仓库 Python 虚拟环境、工作树 src 和受管 `scripts/dev/run_pytest.py`。保留 `-m "not live" --skip-host-runtime`，按工作区约定使用独立运行目录。测试集合如下。

```text
tests/appserver/test_protocol.py
tests/appserver/test_execution_protocol.py
tests/appserver/test_execution_recovery.py
tests/appservice/test_client_scope.py
tests/appservice/test_execution_service.py
tests/appservice/test_execution_snapshot.py
tests/coding/test_hosted_session_commands.py
tests/coding/test_hosted_interactive_goal.py
tests/coding/test_goal_entry_equivalence.py
tests/architecture/test_coding_private_harness_imports.py
```

首轮 231 通过，9 项会话不可用、2 项出现临时磁盘配额错误。11 项单独复测时，工作区祖先目录的权限触发存储准入拒绝。将这组测试的临时夹具切到磁盘上的 `TMPDIR=/var/tmp`，独立受管运行目录和原选择器不变，11 项均通过。合计覆盖 242 个不同用例。未分别证明首轮 9 项的根因。

原 GUI 工作树安装缺锁定的 `@noble/hashes`。从同一提交导出 GUI 至仓库外私有副本，`npm ci --offline --ignore-scripts --no-audit --no-fund` 按原锁安装。执行 `vitest run --maxWorkers=1`，选择表中四份 GUI 文件。36 项通过，3 项工具回读、权限及授权分页在并行负载下超时，空闲时仅复跑该三项，原 5000ms 时限全部通过。合计覆盖 39 项，不将第一次因缺依赖未加载的套件计为通过。未增减 PR 门禁。

使用[导入图脚本](../../../../scripts/arch/analyze_import_graph.py)一次扫描，复用同一输出计算所有区域。Python 文件行数包含注释、空行，根包与子模块按点边界筛选。合同计数采用 Python AST 读取枚举定义、静态比对远程实现中的枚举引用和 Rust 双引号字面量。静态差集需要人工沿调用链核查。后续用例由各入口独立执行，各取实际效果和拒绝证据，不按方法数换算功能完成率。
