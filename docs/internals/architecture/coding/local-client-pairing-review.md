# 11I3 · 双向配对技术接受

- Authority: technical acceptance evidence
- Design status: accepted
- Implementation status: tracked separately
- Owner: Application architecture, Coding, AppServer, HarnessTUI and HarnessGUI

2027-01-02。方法库 master 干净，e3eee9793c5eb572191bbf88a777b464b7eeb649。用户选择双向及独立启动后显式配对。[ARD-045](../decisions/accepted/ARD-045-local-client-pairing.md) 与[详细设计](local-client-pairing.md) 取代 [044 的专用程序方案](gui-lmux-observation-review.md)。两轮均由三位独立代理按同一固定提交静态评审，GUI 基线 ecba87528。

| 视角 | 2c01682d6c83002d7d99bc575739342330d85b5a | 9ac6658d3589a40bdf7af2809b94ee0dfd8e3c81 |
| --- | --- | --- |
| kowner · 职责和授权 | 两项接受，关注注册实例、空闲轮次和关闭 | 两项接受，绑定注册实例并禁止配对命令进入历史 |
| kdeps · 内聚和依赖 | 架构接受，详细设计阻塞。G11、G14、G16 把原生 I/O 限定于 local.py | 两项接受，端点移交 Coding CLI 适配器，lmux_command 组合既有协议，阻塞解除 |
| kcompat · 兼容和恢复 | 两项接受，要求验证空轮次与同名重建 | 两项接受，旧授权不可复用，错误输入只在本地处理 |

执行代理在授权范围内承担跨域技术接受，接受第二版架构与详细设计，移至 accepted 并同步导航。保留原检查。实现及验证另记。
