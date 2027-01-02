# 11I2 · 私有进程观察评审与接受

- Authority: technical acceptance evidence
- Design status: accepted
- Implementation status: tracked separately
- Owner: Loushang architecture, AppServer and AppService

2027-01-02，方法库本地 master 干净，e3eee9793c5eb572191bbf88a777b464b7eeb649。三位独立评审者分别核对同一固定版本 f7d5999c4a44573e76fc76f52166a9200eb3901e 的 [ARD-043](../decisions/accepted/ARD-043-local-mux-observation.md)（原 proposed，191d745dbbf0caab9c44821a6f9f4ab1a01b2b07）及[组件设计](mux-observation-design.md)（a1b5bb6efe243bce72898ce1fd2cab52a1bef8ef）。三方静态核对源码与测试。作者在实施前另行复测基线的 stdio、连接、11I1 探针、G11/G14/G16 及清单断言，62 项通过。

| 评审者 | 架构与详细设计 | 意见及采纳 |
| --- | --- | --- |
| jowner · 职责和寿命 | 均接受 | client_scope 保留原控制和授权，宿主选择进程。验证认领后握手前撤权及真实管道进程退出 |
| jdeps · 内聚和依赖 | 均接受 | framing 通用发送含异步写锁，最终取值与提交必须同步。保留同一 Protocol 和原导入，同步两处文件清单，标明前序有效范围 |
| jcompat · 兼容和恢复 | 均接受 | framing 首字节等待须有外层期限。覆盖无首帧、截断、限流、阻塞写入、取消和关闭重试。原 stdio 线程仍由进程生命周期回收 |

无阻塞。执行代理按本次任务承担技术接受责任，接受上述两份固定版本。仅更改状态、位置与导航。应用负责确保专用端点只交给获准实例。未授权监听器、任意存量客户端接入或默认入口变更。
