# 11J2a · lmux 首条消息与空界面

- Authority: scoped interaction design under [ARD-038](../decisions/accepted/ARD-038-harness-overall-architecture.md) and [ARD-040](../decisions/accepted/ARD-040-product-composition-selection.md)
- Design status: accepted · [评审记录](lmux-first-use-review.md)
- Implementation status: [本地验证](lmux-first-use-verification.md) · [失步恢复补充](lmux-refresh.md)
- Owner: Coding CLI、AppHost managed command、HarnessTUI Mux

后续 [11J2b 公共合同盘点](../harnesstui/hosted-contract-inventory.md)与 [ARD-049](../decisions/accepted/ARD-049-hosted-client-parity.md) 补充入口对照及差距归属，保留本文的原有范围。

## 意图和范围

用户在新建的空 Mux 中输入普通消息即可发起第一轮。只有发送动作表达了创建新标准会话并把输入交给该工作区的意愿。立即建 Tab 会破坏[空启动基线](../apphost/lmux-performance-acceptance-plan.md)和先恢复、选组合的路径。首屏明确提示直接输入或显式 /new cwd、/resume。此次只调整本地客户端交互及 new 的计划输出，[服务创建和恢复](../apphost/lmux-contract-m0.md)、存储、原操作、协议和[独占控制](../decisions/accepted/ARD-048-control-handoff.md)继续生效。原用户指南中必须先 /new 和默认输出 planned_creation 的说明同步修订。无新服务、后台查询、目录枚举、事件订阅或指令重放。

## 组件和时序

1. AppHost managed 命令解析 new 的 --empty（显式建会话模式），支持 new --json 及裸 lmux --json 选择原始创建计划。AppHost 保留唯一预留号，默认在预留前刷新简短创建提示和含原 serviceId、operationId 的可复制 create-status 只读命令。原 JSON 模式仍在预留前刷新完整 planned_creation。默认模式遇到可报告的创建失败或中断，输出原计划 JSON，保留 serviceId、operationId 和 create-status 查询。强杀后仍按此命令查询，ls 仅辅助核对，禁止仅凭名称认定原操作。预留调用前尚未登记本次 Mux 创建操作，命名空间和登记库可能已经初始化，沿用原恢复规则。不得将计划解释为成功、自动 continue 或重试。状态、恢复、关闭及非交互命令的输出不变。TTY 准入不变。
2. Coding 的 ManagedMuxCommand 仅在本次真实 new 或裸命令新建时选择自动首条消息。--empty、恢复创建、已有 Mux 的选择、attach、receive、foreground 和普通本地 Shell 均不启用。复用工厂传入的已注册工作区，仅限唯一 cwd 作用域，--workspace 仍指用户选定目录。关掉自动能力的空界面提示 /new cwd 或 /resume，绝不按重连时的当前目录猜测。旧客户端继续可手动建会话。
3. HarnessTUI 通过 launch 可选参数传入一次性能力，Shell 持有本次交互。只有初始空快照允许。帮助、浏览、空输入、命令、控制操作不触发隐式写入，显式成员变更后不再自动创建。普通 start 沿用输入路由和 // 转义，复用 /new cwd 的 SessionOpenSpecV1、随机 continuity、默认标题和既有标准组合。无活跃成员且不可自动创建时给出可执行提示，避免普通输入只显示笼统错误。
4. 使用原 ShellActions 有界队列和成员变更屏障。接纳后消费能力，等待期间不重复受理，抑制编辑和旧视图操作，允许退出。仅沿 HostedMuxController.open_member 一次，重新挂接后检查同一 Mux、唯一当前成员、产品、continuity、作用域及指纹，检查快照有效、未关闭、未退出。无歧义才把原草稿移交新编辑器，解除成员变更屏障后在同一事件循环步骤内经原 _turn 和 submit_hosted_conversation_action 提交一次。保留既有执行标识、容量、回执与草稿清除语义。禁止向其他会话自动投递。
5. 开会话或挂接结果未知时停止自动路径，不重送。给出 /refresh 或重新连接后核对指引，未提交的文本在原空编辑器可用时保留。接管、切换、断线、身份不符或关闭均不得向其他目标转移草稿。消息已提交但结果未知沿用原恢复路径，先查历史或原提交。清理仍由 Shell 和 AppHost 原调用方负责。撤回只需撤销本次终端策略与展示变更，已建会话使用原入口继续。

## 验证

固定空 Shell 的直接输入、重复 Enter、首条失败、目标漂移、显式路径和关闭。隔离的 Linux 真实终端检查创建提示、标准会话、一次首轮和重新挂接，沿用非 live 模型夹具。复测原显式 /new、恢复操作、参数及错误输出。只作本地验证，不改 PR 门禁。此工作只解决首次使用，不承诺完成跨入口工具、联网模型或桌面验收。
