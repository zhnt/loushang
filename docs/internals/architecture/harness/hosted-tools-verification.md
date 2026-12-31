# 11F · Hosted Coding 工具与授权路径验证

- Authority: descriptive — local verification
- Design status: not-applicable
- Implementation status: local
- Owner: Harness Session、Coding Hosted、AppHost、GUI

Linux，2026-12-31。基线 11E9 `4d347c206`，实施 `97d180754`。见[设计](hosted-tools-design.md)、[两轮独立评审与技术接受](hosted-tools-review.md)、[历史基线](consumer-verification.md)。未修改 PR 选择器、命令路由、持久化或授权策略。

## 入口和状态

对 11E9 与 11F2 分别从提交构建 wheel，安装到独立环境，共用本机依赖。使用隔离 HOME、运行目录与空配置，不提供外部凭据。先等到终端就绪，使用安装脚本 loushang、lmux new -s dev，后者在 /new cwd Work 后连续查 /tools、/commands、/tools，随后分离并停止私有实例。

| 入口 | 11E9 | 11F2 |
| --- | --- | --- |
| Embedded | /tools 列出 14 个活动工具 | 相同，含七个工作区工具 |
| lmux | 两次均为 command unavailable | 两次均显示只读信息和 toolsPending，/commands 中出现 /tools |

首次基线在并行负载下返回 local_operation_failed，Embedded 首次输入时也未就绪。改用安装环境自身的 PATH 和就绪信号，基线独立复测成功。不能由此断定最初启动失败的原因。没有调整产品超时。

另一次 11F 安装版运行从首个工作区分离，终端正常退出。由另一空目录 lmux attach -t dev，复用 G18 观察器核对 serviceId、instanceId、muxId 和成员完全相同。再次读取 /tools 得到 toolsPending，第二个目录仍为空。再次分离后由安装命令停止该私有实例。

## 脚本模型和真实工作区

显式运行 [probe_harness_consumers](../../../../tests/coding/probe_harness_consumers.py)。使用受管的离线测试入口及私有目录，模型提供脚本事件。应用、附件、命令、审批、工具、写入者和会话记录沿用实际实现。

- Managed 冷态 8 个活动工具，首轮准备后为 15 个。读取和目录查询不触发模型调用或首次准备。冷态 read 拒绝参数，submit 拒绝空参和变更。注册生效后旧读取句柄失效，热态沿用标准命令。初次注册失败不会重新开放观察。
- 休眠 LSP 的描述工厂调用 0 次。核对注册定义、模拟单项 allowed=false、别名冲突及超限截断。热态重新出现休眠声明，LSP 仍保持休眠。GUI 冷态即使收到变更参数也禁用确认，刷新后按最新状态显示。
- 首轮读取、写入、列目录、文件与内容搜索、编辑、bash 的真实返回及最终字节一致。策略屏蔽 write 时模型仍可收到定义，返回错误且文件不存在。默认允许工作区内追加时不会产生该人工审批，故在隔离设置里明确指定 ask_tools 为 bash。
- 从客户端事件流取得真实审批请求。允许一次在文件中留下一个 x，拒绝和待审批时断开均无文件。成功与拒绝路径在工具结算后、模型结束前断开。新控制代拒绝旧回答和旧地址读取。用原 submission 查回同一 execution，核对工具结果和唯一一对对话。没有重交工作。未推断进程重启能继续未完成执行。

## 计数与兼容

两个版本各在独立进程对同一地址顺序执行 catalog('/tools') 和 command_read('tools')，旧版冷读返回不可用。首组和后 20 组分开计时。表中单位为毫秒。单核与其他回归共享运行，不能据此推断加速。

| 路径 | 首组 | 后 20 组中位数 | 后 20 组最大值 |
| --- | ---: | ---: | ---: |
| 11E 冷 | 4.671 | 2.838 | 8.415 |
| 11F 冷 | 6.269 | 2.066 | 6.273 |
| 11E 热 | 18.237 | 16.038 | 25.605 |
| 11F 热 | 11.106 | 8.390 | 14.549 |

每个状态另采 3 组调用。两个版本每组各构造 4 次 CommandCatalog，分别用于两次服务请求的基础目录和产品动作，解析 frontmatter 2 次。新增观察合入既有动作的目录构建。11F 冷读和两版热读各多于旧版拒绝路径一次 slash 解析，用于扩展冲突复核。Python 调用跟踪没有记录索引构建，审计未见 listdir、scandir、Popen、posix_spawn。每个状态采集前后打开描述符均为 36。上述计数只覆盖已打开会话上的读取，不涵盖启动、全部原生调用或整个工作区。

11E 在隔离目录创建持久会话并写入第一条消息。11F 恢复同一文件，确认第一条后写入第二条。11E 再开确认两条，三次实际 read 成功并完成运行时处置。禁用 Arch 与 LSP 时两者导入尝试为零，ProcessHost 启动为零。回退可撤回 Coding 选择和观察实现，无需恢复旧文件。

## 回归和限制

- 在 11F3 `f427028fb` 上按非 live 与 --skip-host-runtime 选择执行 182 项，全部通过。覆盖显式探针、Session 命令控制器、Hosted Session 命令、执行和清理、控制代、模型选择、交互目标、本地恢复、LSP 垂直路径、G11 和统一插件架构。包括首次准备失败、取消关闭、线程结束前不释放及结算重试不重放。Ruff 与受影响的 6 个产品文件 mypy 通过。
- GUI 通过 TypeScript、216 项 Vitest 和翻译资源完整性检查。另在隔离工作树用两项临时组件对照检查冷态禁用、刷新和超限。并行负载下已有工具页用例曾超过默认 5 秒。空闲时保持原限时复跑 15 项原用例与两项对照，17 项均通过。临时对照未加入 PR 门禁。
- 核对 GUI 既有 Web、Native 操作端口和 Rust attachment 中 Tools 到 command_read 的映射。未启动真实桌面窗口。安装版终端没有接入真实模型。审批与工具执行的证据来自脚本模型和实际 Managed 会话，不能推断所有远端模型、操作系统和终端的表现。
