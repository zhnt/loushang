# 11F 设计评审与接受

- Authority: review evidence for [Hosted Coding 首轮工具发现与执行](hosted-tools-design.md)
- Design status: accepted
- Implementation status: local — [verification](hosted-tools-verification.md)
- Owner: Harness Session、Coding Hosted、AppHost 与 GUI

2026-12-31。方法依据为本地 master 的 e3eee9793c5eb572191bbf88a777b464b7eeb649，工作树干净。作者与内部技术接受者为本次执行的 Codex 主代理。三位评审在独立上下文中分别对下列相同版本的整体架构、11F2 组件详细设计及 11F3–4 验收和退出条件核对。未将技术接受归为用户签署。

| 版本及 tree | 职责 f_owner | 内聚与依赖 f_edges | 兼容和恢复 f_compat |
| --- | --- | --- | --- |
| dc9cd6ec4e34152c5d41ac0dd5c49b1da2778844 / afb162b763f64d665b509a20b7cebbdf8b7d7502 | 阻断。标准来源会补入未注册的 LSP，澄清 AppService 身份复核和截断 | 整体可接受，详细设计阻断。单独接入注册定义，保持对象身份和最终目录判断 | 无阻断。核对休眠项、超限与旧客户端，断开拒绝原审批 |
| 8698bc5de1b2cf8a80fcbf78499eb58f4dae52c4 / 3247e346207a40bd0e46b85a4eb03d7860a60ae2 | 核对 tool_controller、tool_runtime 与 G16，全部关闭，接受 | 核对最终目录、截断和 execution_service，接受。采用现行 SessionToolController 类名 | 核对首轮读取、执行复检、审批和恢复，全部关闭，接受 |

r1 未接受。session_composition_binding 的热态来源经 agent_product._get_command_tool_infos 补充休眠定义，LSP 垂直用例可区分该集合和注册定义。r2 改为 Session 直接提供已注册清单，保留标准空参投影。超限采用原错误路径。明确了 AppService、AppHost 和用户控制代的边界。三方复审后没有阻断。

接受 r2 作为上述范围的内部技术设计，授权进入既定实施，保持 ARD-038/039 及既有检查范围。正文仅更正具体类型拼写和状态。运行结果另记。
