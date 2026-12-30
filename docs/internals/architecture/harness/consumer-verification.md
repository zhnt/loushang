# 11B 公共契约与工具基线

- Authority: descriptive — [ARD-039](../decisions/accepted/ARD-039-harness-consumer-contracts.md) implementation evidence
- Design status: not-applicable
- Implementation status: local verification
- Owner: Harness, AppHost and product consumers

[设计评审](consumer-review.md) · [95 条调用记录](consumer-inventory.md) · [11A 基线与后续验证](overall-roadmap.md)

## 迁移结果

2026-12-30，Linux，基线 `995eaac8d`，实现 `3ccae92c4`。静态私有导入记录从 95 减至 75，无新增。AppHost 减少 16，Coding 减少 2，HarnessWork 和 HarnessTUI 各减少 1。保留记录涉及身份恢复、写入证明、关闭权、代次和执行回执等，逐项归类。只有 Coding 既有检查清单随代码删去两项。未改变检查算法、工作流或合并条件。

| 路径 | 调用方现在能做什么 | 保持的约束 |
| --- | --- | --- |
| C1 | AppHost 取回与原 manager 匹配的清理操作，AppHost 和 HarnessWork 等待已派发的 IO，HarnessTUI 绑定当前 Session 操作 | 同值异对象不匹配，失败重试使用同一实例，并发结算不重复处置。原关闭和取消顺序由原实现负责 |
| C2 | AppHost 读取选定历史的预览、模型结果和恢复输入 | 在线使用原绑定，离线单次读取选定记录。复用原摘要、v2 投影和结果类型。保留冲突、未知和读取错误的区别 |
| C3 | Arch 和 LSP 各声明一份工具规格，AppHost 用只读 Protocol 取得工作区根 | 仍按原工具顺序、准入和具体产品类型注册。声明不授予执行许可。工具工厂在原时机取用 |
| C4 | 未激活的 AppHost 会话使用同一权限对象提供的快照与应用操作 | 活动态仍委托原 Session。保留 changeId、保存失败与拒绝路径 |

按 [11A 图口径](overall-roadmap.md#baseline) 复算。直接导入有 5,962 条模块边、221 条跨一级边，两层均无环。计入延迟导入，模块边从 6,222 变为 6,227，跨一级边仍为 227 且无环。内部仍有 18 个多模块强连通分量，涉及 93 个模块。私有 API 使用减少与模块边数下降是两个不同指标。

## 两类入口的可复验样本

### 安装入口，未提交模型请求

在隔离目录中用原安装脚本、空用户配置和独立运行目录，清除外部凭据，启动 150 × 55 终端。入口使用 11A 前的本地安装，源代码与 11A 相同。分别等待就绪后提交下表命令，读取屏幕内容，退出并停止该私有实例。Embedded 首次提早输入的观测未采用。受保护路径检查曾拒绝不合规的祖先目录，改用已有私有工作区夹具，保留原校验。

| 首轮前 | Embedded · loushang | lmux new -s dev → /new cwd Work |
| --- | --- | --- |
| /tools | 列出 14 个活动工具，包括下述 7 个工作区工具和 7 个代理工具 | command unavailable，/commands 也没有 tools |
| /lsp status | 就绪、启动中、失败各 0 | 状态 ok，服务器列表为空 |
| /plugins | 显示帮助入口 | command unavailable |

### Managed Hosted Coding，脚本模型与实际工具

使用 [Hosted 夹具](../../../../tests/coding/test_hosted_interactive_goal.py) 显式登记私有工作区。脚本提供模型事件，测试呈现器对请求给出单次许可。通过真实客户端查询命令目录，读取会话活动工具，捕获模型收到的定义与工具结果，再查磁盘。这个部署与上面的安装入口条件不同，不能推断安装版首轮后一定相同。

1. 基线冷态命令为 btw、lsp、shell、shell-context、standard。活动工具为 ask_user、session_files 和 6 个 resource_* 工具。查询前后集合相等，模型调用为 0。
2. 基线第一次请求可见 15 个工具，包括 write、read、ls、find、grep、edit、bash。允许时写入成功，策略屏蔽 write 时仍可见定义，文件未创建。首轮完成后目录出现 tools。
3. 迁移后[离线对照](../../../../tests/coding/probe_harness_consumers.py)在同一轮依次写入、读取、列目录、搜索文件和内容、替换文本，再用 bash 读取文件。核对结果消息及最终字节 `verified\n`。对照组仅请求 write，收到错误结果且没有文件。两组均观察到首轮前无 tools、首轮后有 tools。此拒绝来自工具策略，未模拟用户手工拒绝。

最早可见差异在冷态命令发布。11F 由 Coding、AppHost 与客户端核对相同授权和产品配置下的安装版首轮、恢复及断线效果。11G 核对插件管理命令路由与专业适配器的独立激活。11B 未提前发布标准命令包，也未新增远端操作或执行权限。

## 验证与限制

复验时在仓库根目录使用项目虚拟环境、独立运行目录及托管入口 scripts/dev/run_pytest.py。以下为显式离线样本，不加入 PR 路由。对选用项逐个启动新的解释器，避免模块缓存影响禁用判断。

```sh
.venv/bin/python scripts/dev/run_pytest.py --skip-host-runtime -m 'not live and not requires_host_runtime and not tui_render_contract' tests/coding/probe_harness_consumers.py
.venv/bin/python scripts/dev/run_pytest.py -c pyproject.toml -p tests.conftest --skip-host-runtime -m 'not live and not requires_host_runtime and not tui_render_contract' scripts/arch/ppt_workspace.py::test_selection
for mode in none arch lsp both
do
  .venv/bin/python scripts/dev/run_pytest.py -c pyproject.toml -p tests.conftest --skip-host-runtime -m 'not live and not requires_host_runtime and not tui_render_contract' -s "scripts/arch/programming_selection.py::test_selection[$mode]"
done
```

- PPT 的无能力、编辑、检查与组合四例通过。按需编辑一次读、一次写，获准检查启动一次，拒绝不启动。释放后旧租约被拒绝。未加载 Coding、Harness 编程适配器、导入图或 pptx。
- 新解释器核对 settled_io、Session 操作绑定、保留工具模板、Header、Query、Result 的原对象身份。导入审计未观察到写打开、创建目录、文件锁或进程启动，未加载 Coding、Arch 或 LSP 专业模块。
- 既有 make check-ai 通过，951 项通过，7 项排除，原三组覆盖率目标满足。
- Embedded 的 none、arch、lsp、both 四组各在独立解释器通过。调用真实 read 并重复查看工具列表，未尝试导入禁用实现，ProcessHost 启动 0 次。每组启动时 compose_resource_catalog 调用 4 次，随后增加 0 次。与[既有样本](programming-verification-review.md)一致，计数包含不同策略投影和验证，不能据此推算解析、目录扫描或索引重建次数。
- [构造清理探针](../../../../tests/coding/probe_session_construction_cleanup.py) 12 项通过，含取消、清理冲突、原资源顺序及双等待者。[工具兼容探针](../../../../tests/coding/probe_tool_pack_binding_compatibility.py) 27 项通过。探针改从规格读取工具名，在当前第二个 LSP 工厂和定义生成钩子注入故障或元数据变化，原有两份 JSON 预期未改。
- 改动文件 Ruff 与 18 个生产模块的 mypy（--follow-imports=silent）通过。以相同 18 个文件为入口检查传递依赖，在 11A 和 11B 均报告两条错误。harnesswork/integrations/agent_session.py 第 97 行的消息序列化器参数类型不兼容，coding/composition/runtime_admission.py 第 39 行无法推断 CODING_CAPABILITY_PLAN。两文件未改，两项仍待各自组件处理。
- 两批聚焦回归去重后 255 项通过，1 项跳过。覆盖 Session 构造、恢复预览和模型结果，旧工作区存储、命令与审批，Arch/LSP 工具注册、撤销与关闭，HarnessTUI 控制器、HarnessWork 集成及 AppHost 和 Harness 架构边界。第一批 170 项通过，4 个架构测试因独立工作树缺少 .venv/bin/python 无法启动。接入同一项目虚拟环境后第二批 87 项通过，包含该文件全部 6 项，与前批通过项重叠 2 项。加上以上独立的 12、27、4、4 项，共 302 项通过。AI 另计。

## 适用范围与回退

验证范围为本地 Linux。未跑真实模型、真实语言服务器、多客户端并发、GUI、非 Linux 平台、全量 PR 计划或远端 CI。没有逐一跟踪所有文件系统调用、所有索引或部署延迟分布。安装入口留作迁移前对照，迁移后执行证据来自工作树中的产品会话与测试夹具。

变更集中在 `3ccae92c4`。若发现恢复结论、授权、代次或清理有差异，先停止切换，沿原实例结算在途请求和 Writer，再一并撤回此提交内的调用方、契约与清单调整，按上述样本复验。保持工作区和持久记录原样，不重放已提交的操作。
