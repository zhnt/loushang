# 11H3 · 安装版 lmux 重连与结果核对

- Authority: descriptive — local Linux evidence
- Design status: not-applicable
- Implementation status: verified locally for the paths below
- Owner: HarnessTUI Mux
- 2027-01-01。11H2 基线 `58ec5a71f`，[设计 D2](lmux-reconnect-design.md) `e686a0678`，[技术接受](lmux-reconnect-review.md) `f018a9683`，实现 `b082e7f08`。[总体范围](hosted-execution-overview-r2.md) · [操作说明](../../../zh-CN/user-guide/lmux.md)

## 安装版证据

基线回放中，接入仍在生成的对话，放行后同一行出现 idle 和 running。再次连接有完整回复。另从源码发现刷新复用了旧提交方式。修复后窗口按本回合状态展示缺失的早期输出提示，提交方式取自新附件。只在同一 Mux、成员、会话编号和完整会话身份匹配时保留编辑器。

本机离线构建非 editable wheel，使用独立 Python 3.11 环境和仓库虚拟环境中的依赖。安装文件 SHA-256 为 `5e0496af632d6fcbd8488ea4b3848e69bd67809a7c050e9aa5b6c3d1cb406b75`。最终源码仅在 shell.py 的编辑器缓存推导式换行上有差别，逐文件核对 14 个 Mux 模块的 Python 语法树一致。

在隔离 HOME、平台目录和运行目录内，给服务根预建私有 lmux-test-observations/completion-gates。首次启动用[固定父入口](../../../../tests/coding/_lmux_product_entry.py)调用安装版 lmux，原参数为 `new -s perf`。[子进程夹具](../../../../tests/coding/_lmux_product_child.py)只替换模型装配，先绑定原启动请求构造函数，避免替换后递归。后续三次均直接调用安装的 `lmux attach -t perf`。每个终端使用独立 Linux PTY，按 Ctrl+B d 并等待原进程退出后再重连。

| 进程 | 操作和证据 |
| --- | --- |
| 1 | 工作目录内 `/new cwd FirstUse`，发送带一次性随机串的 gated 输入。收到首段 LMUX_REPLY 后离开。普通对话没有可抄录的提交编号 |
| 2 | 从另一个空目录连接，看到原输入和运行提示。按[夹具](../../../../tests/coding/_lmux_completion_gate.py)使用同一实例与随机串放行。回复出现，状态变为 idle，无残留运行提示 |
| 3 | 仍在第二目录连接，原回复完整可见。输入 `/rename Recovered`，抄录回执中的提交编号 `fc7307b7614fe4def5e1a2fbd2156d38` 后退出 |
| 4 | 原标签标题为 Recovered。输入 `/command-result` 加上述编号，读到 rename、Recovered、persisted 为真及状态 ok。未再次执行改名 |

服务实例 `a9c7ed709eaeb9b1fa2deae880730f06` 和 Mux 创建操作 `2ba8b65e05eea5399fd207f87ca391fc` 前后一致。固定模型记录一个 producer_started、一个 final_emitted 和一个 producer_settled，调用均为 lmux-call-1。第二个目录仍为空。独立实例停止后登记为 cleanlyStopped，固定产品退出码 0。此前一次候选启动报告 local_operation_failed，该次隔离服务也已停止，后续两次完整回放成功。两次早期夹具递归失败只留下临时目录中的 provisional 登记，无运行服务。

## 已停止服务的换代对照

确认 cleanlyStopped 后，在相同私有环境用固定父入口执行 `start -t perf`。服务 ID 相同，新实例为 `e94fa463209f5742bdf5de9f80b6180b`。第五个终端从第二目录重新连接，标题和带原随机串的历史回复都在。未发送新消息，直接按上一实例的改名提交编号查询，显示 `Command result unavailable for this Session and Host instance`。新实例的夹具记录只有产品选中和正常退出，无模型生产者。第二目录仍为空，新实例也已干净停止。

## 验证范围

[显式探针](../../../../tests/harnesstui/probe_lmux_reconnect.py)覆盖窗口及回合隔离、同编号不同作用域、未知提交降级拒绝、原执行编号与当前实例校验、游标缺口、切窗再切回、迟到正文、缺少编号和有参及无参导航。未增加默认收集、检查路由或门禁。通过原会话命令端口查询，不读会消费已有事件的执行快照，不为重连扫描历史或重建插件索引。

安装验证使用固定离线模型和正常分离，没有模拟 SSH 断网、主机崩溃或真实在线模型。旧控制方拒绝、事件缺口和查询中途换代由受管测试验证。普通对话只有会话快照与历史。只有原本带稳定编号的提交可按号查询，编号须由用户保存。跨进程裸编号只在当前实例及会话中查找，不证明跨实例连续性。查不到不能判定请求从未执行。结果状态不替代工具效果核对和 Goal 验收。

## 本地复验记录

使用仓库虚拟环境、工作树 src、工作区磁盘运行目录与受管 scripts/dev/run_pytest.py，保留 `-m "not live" --skip-host-runtime`。

- 基线相关用例 405 项通过。第一轮暴露独立 session_id 被替换时的编辑器缓存问题，已将其和完整会话身份共同纳入匹配。扩展回归曾有 G16 行数超限一行，合并同一条缓存推导式的换行后合计 1174 行，原上限 1175 行。未改任何限制。G11、G16、编辑器和显式探针复测 39 项通过。
- 最终组合 499 项全部通过，耗时 136.86 秒，含 19 项本轮探针。范围为 HarnessTUI 的 Hosted Mux、G11/G16、Coding 的 Hosted Session 命令与发现、lmux 夹具与帧、11H2 托管执行探针、旧工作区存储、AppServer 提交恢复和 AppService 的作用域、执行快照、注册表与执行服务。
- Mux 14 个源文件按仓库口径 mypy --follow-imports=silent 通过。Ruff 覆盖 Mux 和改动测试，文档脚本 9 项通过。未运行全仓 CI。
