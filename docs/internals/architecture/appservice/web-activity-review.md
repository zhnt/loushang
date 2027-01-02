# 11I7 · WebUI 架构与详设评审

- Authority: acceptance evidence
- Design status: accepted
- Implementation status: not-started at acceptance
- Owner: 应用架构与 HarnessGUI

2027-01-02，独立上下文只读评审相同不可变版本，方法 master e3eee9793c5eb572191bbf88a777b464b7eeb649。GUI 基线 87d7c5e75。首轮 bf3bbc9c1301cf64f82aff6aa3b5129ea7b8c788，复审 7296275810ae28704847af1f196cbeb85614b7b0。两轮均覆盖 [ARD-047](../decisions/accepted/ARD-047-web-activity.md)和[组件设计](web-activity-design.md)。

| 独立评审 | 首轮架构 / 详设 | 修改与依据 | 复审架构 / 详设 |
| --- | --- | --- | --- |
| kowner 职责 | 接受 / 阻塞 | 保留只读发现，区分 Web 文档身份和桌面连接选择器 | 接受 / 接受 |
| kdeps 内聚与依赖 | 接受 / 阻塞 | 连接上限无法约束后台调用，分派许可跟随执行至结清，并在原锁后复核 | 接受 / 接受 |
| kcompat 兼容与恢复 | 接受 / 阻塞 | Web 原生同源直发，单独选择本机注册，覆盖断线、刷新和历史恢复 | 接受 / 接受 |

执行代理 Codex 对照 Web HTTP、Backend 与 LocalHostGate 接受第二版。原阻塞关闭后进入实施。此处仅记录技术设计接受，运行证据另列。
