# 11G 设计评审和技术接受

- Authority: review evidence for [Coding 的插件、Skill 与专业工具发现](product-adapters-design.md)
- Owner: Coding Hosted 与 AppHost Session commands
- Design status: accepted
- Implementation status: local — [verification](product-adapters-verification.md)

2026-12-31。使用本地干净 master 的方法版本 e3eee9793c5eb572191bbf88a777b464b7eeb649。Codex 主代理负责设计与本次授权范围内的内部技术接受。下列三位独立评审在分离上下文中逐版核对相同提交的整体架构、组件详细设计及验收退出。证据来自静态核对。

| 版本和文件树 | 职责与生命周期 g_owner | 内聚与依赖 g_edges | 兼容与恢复 g_compat |
| --- | --- | --- | --- |
| 05b714f22616fe1661c217f5cb2bf40a0756c2d7 / cecda3f69687b91d57dccf11a196fbbf21f8c848 | 架构可接受。阻断 LSP 配置推断和插件、Skill 验收缺项 | 架构可接受。阻断 LSP 语义。保留 Protocol 与惰性边界，区分输出上限和投影成本 | 无阻断。区分选择冲突拒绝与未知，验证同名换主和旧客户端 |
| c58db22a8cf55d7d7de7a1e0149267a68014f91e / fcb78a824368c9bc29ce8bb4956d769580d94841 | 两个阻断均关闭，三部分接受 | 复核读取次数、状态及关闭矩阵，三部分接受 | 复核身份、恢复和未捕获状态，三部分接受。区分发布失败与旧代释放重试 |

r1 未接受。tool_owner_binding.get_lsp_status 与 test_bootstrap、test_plugin_bootstrap_vertical_slice 表明，always 准备前可报告假，按需休眠可报告真。r2 仅报告会话状态，禁止配置推断。依据 test_resource_catalog_shadow 和 plugin_lifecycle.selection 补齐逐项验收与失败对照。三方均确认无剩余设计阻断。

接受 r2，在 ARD-038、039 既有边界内进入本地实现与验证。保持原本地管理、执行准入和门禁。实施结果另记。
