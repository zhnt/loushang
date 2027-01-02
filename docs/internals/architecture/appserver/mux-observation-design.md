# 11I2 · 私有观察通道组件契约

[11I3 · ARD-044 终端分享至 GUI](../decisions/accepted/ARD-044-gui-lmux-observation.md) · [详细设计](../coding/gui-lmux-observation.md) · [独立评审](../coding/gui-lmux-observation-review.md)

11I3 补充来源工厂与准备回调的适用范围，仅允许已控制的终端明确分享自身已见活动。原始 AppService 工厂及管道、协议、撤权规则保持有效。

- Authority: normative — component contract under [ARD-043](../decisions/accepted/ARD-043-local-mux-observation.md)
- Design status: accepted
- Implementation status: [local — private process pipes](mux-observation-verification.md)
- Owner: AppServer and AppService

## 组件与方向

- appserver.observation 的包接口承接已有 MuxObservationV1 同步 read、close Protocol。appservice.observation 原名重导出同一类型，保留原调用面。只移动定义，_ObservationGrants 及所有权留在 AppService。AppServer 不依赖 AppService、AppHost、Product、UI 或原生 I/O，包入口不导入传输实现。
- observation.server 接受宿主已经分配给指定本地进程的专用 AsyncioStreamTransportV1。用对象身份绑定同意。宿主创建单次 ObservationApprovalV1，捕获准确的服务端传输对象和无参数同步工厂，后者只为获准的原始 scope、attachment 调用 grant_mux_observation。禁止工厂惰性选择“当前”挂接。每一承诺仅供一个连接，不可复制重用。服务端认领时同步消费，缺失、错端、已撤销、重复均拒绝，绝不调用工厂。认领失败由调用方回收未接管通道，重复认领不得破坏已经运行的连接。宿主保存成功认领的连接用于撤权。宿主负责限制未授权和协商中的管道数量，无公共入口。
- observation.client 借助既有 AppByteTransportV1（包括独占继承的 stdio），提供异步 read、close。客户端单读在途，冲突本地拒绝，不排队。进程生命周期仍由宿主负责。所有操作限定各自所属事件循环。
- observation.wire 复用 framing 的 _SizedFramedStream 和 4 字节大端长度。收发载荷均限制 544 字节。服务侧用复用的帧编码及同步写入再异步 drain，确保取值和提交之间没有挂起点。原 framing 行为和默认上限不变。源文件清单按原等值检查同步路径。

## 严格独立的二进制 v1

1. 仅专用通道使用。客户端首次读先发 ASCII 字节串 loushang.mux-observation/v1，服务端只接受精确匹配后签发一次，回复单字节 H 加 16 字节随机回执。握手双方各限 5 秒。遇旧版本、未知操作或拒绝关闭，无降级、协议嗅探和错误详情。
2. 读请求为 R 加上次回执，响应为 D 加新 16 字节随机回执及 0 至 64 个无符号大端 64 位游标。游标必须是原生非负 int，不能截断。成员数固定，同位置不倒退。拒绝长度、前缀、数域、关联错误。回执只约束请求顺序与未确认响应，不能授予权限。授权和成员选择无 wire 字段。客户端只交付游标元组，关闭以通道结束表达。
3. 单连接串行，前份回执到达才处理下一份。每次实际数据提交后至少间隔 250 毫秒，先等待再取值。单次等待下一请求最多 30 秒，服务端发送及客户端单次交换最多 5 秒，关闭 I/O 同限。所有期限用单调时钟。无推送、后台采样、消息队列、重连或重试。慢读至多占一份未确认响应，不占控制操作或邮箱。

## 撤权和故障

连接单次 serve，应用明确交给连接的每份 view 只由该连接结清。应用显式撤权调用连接的同步 revoke，立即禁止取值、关闭 view、唤醒或取消进行中的服务 I/O。服务端每次取值均走原 read 校验，包括控制端刷新、邮箱落后、失联、成员变化及 managed 关闭。无缓存，只有读请求才查活动。上游静默失效时，下次读在提交前拒绝，空闲连接到期回收。控制面无须等观察端退出。

同步提交至宿主提供的独占、无重入 asyncio 写端即为交付点，随后等待 drain。撤权前已提交的字节无法撤回。客户端本地 close 后丢弃尚未交付给调用方的结果。单次连接遇 EOF、拒绝、超时、错误帧、取消、投影失败一律终止，客户端只见通用关闭或自身取消，并发调用为 OPERATION_UNAVAILABLE。两端 close 幂等，清理由保留任务结清，等待者取消不丢失责任，清理失败可观察且可重试。停机由宿主等待关闭并回收外部资源。失效后重新配对，不保存回执或授权。

## 验收

显式离线探针验证真实子进程的私有管道、原控制事件及审批排他、错误接收方、一次同意、版本与回执、上限、慢读、等待和写入时撤权、失联、取消及清理。复跑原协议、G16 与依赖边界，保持默认路由及 PR 门禁。
