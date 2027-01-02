# 11I3 · 双向配对组件与时序

[11I6 · GUI 与 lmux 服务端活动观察](../coding/service-client-adoption.md) · [独立评审](../coding/service-client-review.md) · [本地验证](service-client-verification.md)。

- Authority: normative — accepted for [ARD-045](../decisions/accepted/ARD-045-local-client-pairing.md)
- Design status: accepted
- Implementation status: [local](local-client-pairing-verification.md)
- Owner: Coding CLI, HarnessTUI, AppServer, HarnessGUI

## 接口与流程

Linux 观察端显式打开等待，绑定抽象 Unix stream 地址 loushang.activity.v1. 加规范十进制自身 PID、连字符、32 个小写随机十六进制字符，显示 PID 到末尾为配对码。仅一次，等待最多 120 秒。无文件、日志、密钥或目录遍历。发送端仅连接该固定格式地址，核验 SO_PEERCRED 的 PID 和有效 UID，接收端校验对端有效 UID 与正 PID，两端均拒绝自身进程，失败关闭。接收方首个连接即关监听。只接受直接复制的可信目标码。地址由接收端持有，失效后不重开。对端不可指定路径或发起控制。无自动重试。

配对后复用 11I2 HELLO、H/R/D、单次 16 字节回执、4 字节大端长度、544 字节上限、最多 64 个固定顺序单调 u64。一次在途，服务最小间隔 250ms，观察约每秒一次。握手和帧有界，等待新确认最多 4 秒，慢端只关闭自身。每次请求限流后才等待后续原控制轮询，空闲成功也确认。数据仅为控制端已见游标，状态改变到发现有传播时间，撤权前已提交的一份可能晚到。UI 只显示序号及变化提示，断开清除实时状态，配对状态和停止动作可见。收到数据不改变本地控制 UI 的输入目标。

## 职责归位

- AppServer observation 仅在已准入的独占传输上提供既有协议，不新增原生 I/O。终端本地配对与 SO_PEERCRED 验证归 Coding CLI 的 observation 本地适配器，与原 G16 控制端点分开。由现有 lmux_command 组合点注入读取和服务 Protocol 的工厂，保留原依赖清单和预算，服务加可选异步准备回调，保持同步读取到提交的屏障。Coding CLI 按需把本地活动命令绑定到已在运行的 lmux，/activity watch、/activity share PID-code、/activity stop 和 /activity 查状态。另有 lmux observe 可单独只读等待，无服务启动。HarnessTUI 只分发本地命令和原轮询成功或失效，不依赖传输或 Product。配对在输入循环之外，使用同一 loop 的原状态对象、attachment 与 generation 绑定。成员操作准入、刷新、快照失效、读失败、退出或停止同步禁止分享，观察对方不续租本地控制。任务保留到关闭，失败隔离。配对命令在本地优先分发，参数错误拒绝，不交给模型或输入历史。
- GUI app-client 负责 Linux 配对、只读协议和原始游标投影。普通桌面本地 Backend 只能按已有 viewId、工作区与当前 epoch 选择活动的 ViewRegistration。禁止创建、续期、重挂、重新扫描或选默认替代。原 ReadSession 每个成功完整轮次（含无变化）按需响应待确认请求，保持成员顺序，不复制正文。来源绑定确切注册实例和原 View 生命周期，同名重建和其他共享注册的续租均无效，关闭、过期、控制失效、成员变更、连接重建均不能转到新来源。最终同步提交与撤权互斥，只做有界非阻塞写，禁止持锁等待对端。原轮询不等待观察端。读取报错或游标溢出拒绝分享，不影响控制。
- 桌面 Tauri 仅向本机主窗口提供专门配对、状态和停止操作，无通用 Host 请求或浏览器映射。后台工作者拥有单对端，停止同步设屏障并唤醒或有界退出，清理完成前不允许复用，迟到结果按实例隔离。React 在本地 Host 设置提供临时配对面板，已连接工作区可分享，观察无需本地控制。面板关闭、切换、卸载停止，失去 UI 时由有限心跳租约兜底。配对码只作一次输入和显示，帧回执不进入 UI。中英文。禁止把观察内容注入会话或审批。
- 旧普通 GUI、非 Linux、旧命令、同 Mux 控制冲突和原私有管道均保持原行为。无默认额外 reader、轮询服务、索引、配置或后台进程。不引入 044 可执行文件或新启动选项。

## 验证与退出

显式跨语言双向实进程探针、终端已启动命令、桌面组件与本地 View 路径、无成员、拒绝和旧代次、断连、超时与慢端隔离、回收、既有本地检查。分别记录原生窗口和组件证据。关闭配对并移除两端可选接线即可回退。
