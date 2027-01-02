# 11J2a · 首次使用评审与接受

[交互范围与组件设计](lmux-first-use.md) · [11J1 复审](../harness/cross-product-assessment.md)

2027-01-02。基线 0a3b5730d，方法 master 干净，采用版本 e3eee9793c5eb572191bbf88a777b464b7eeb649。三位非作者 Agent 各自核对同一不可变版本和源码，分两轮独立提交结论。首版 tree 3044b6e681ff3e21fbe1fa423d1b515a07fcb84e 未接受。第二版 tree e820f0ce8cff494b6dbaa48995465e9d36e947fc 通过。

| 视角 | 发现与复核 |
| --- | --- |
| 职责 · j1_owner | namespace_admission 可在预留前初始化，原文范围过宽。限定为本次名称预留，明确成员屏障退出与提交顺序。第二版接受 |
| 内聚依赖 · j1_edges | _bind_presentation 传入一次性策略，AppHost 不依赖终端，Shell 复用既有端口。两版接受 |
| 兼容恢复 · j1_compat | 初稿只提示 ls，名称重用无法确定原操作。预留前给出带两个原标识的只读查询，确认命名空间恢复边界。第二版接受 |

本次主 Agent 以 Coding 入口、AppHost 命令和 HarnessTUI 交互维护角色接受第二版，允许按该范围实施。既有协议、持久化、控制权和 PR 检查不变。此前必须先显式建会话的描述仍适用于重连、显式空模式及其他未启用此策略的空 Mux。

## 失步恢复补充

2027-01-02。[补充设计](lmux-refresh.md) 基于 5d12ccfe2，沿用上述方法版本。三位独立 Agent 评审同一 tree `28feb6b88817e7810f196151e77abfd244217b4d` 的架构适用性和组件细节。

| 视角 | 结论及落实点 |
| --- | --- |
| 职责 · j1_owner | 接受。保留 Controller 读取、Shell 成员屏障、Reducer 匹配身份。覆盖重绘前回车和缓存失效 |
| 内聚依赖 · j1_edges | 接受。复用 F5 解码和既有重挂路径，保留原提交编号 |
| 兼容恢复 · j1_compat | 接受。仅同一绑定保留编辑，旧审批展示失效，帮助页仍可核对提交编号 |

主 Agent 以 HarnessTUI 维护角色接受该版后实施。保持原控制移交合同和显式恢复策略。
