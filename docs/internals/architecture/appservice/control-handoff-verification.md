# 11I5–11I8 · 多客户端访问与控制移交验收

- Authority: descriptive — local implementation evidence
- Design status: accepted · [ARD-048](../decisions/accepted/ARD-048-control-handoff.md) · [组件设计](control-handoff-design.md) · [三视角复审](control-handoff-review.md)
- Implementation status: integrated in main (fe9354d08) · local verification · Linux
- Owner: AppService、AppServer、AppHost、Coding、AppClient 与 GUI

## 范围与职责

2027-01-02。设计接受提交 39f801eb3。验收时服务端、CLI 与 GUI 分属两条开发线。使用同一受管服务实测两棵工作树。不更改默认入口、原协议协商、门禁或工作区格式。操作见 [lmux](../../../zh-CN/user-guide/lmux.md)。

| 阶段 | 交付 | 范围与证据 |
| --- | --- | --- |
| 11I5 | 120c8c96f | [服务端](service-observation-verification.md) 独立观察连接、成员游标投影、租期与撤销 |
| 11I6 | fa22970be 与 87d7c5e75 | [客户端](../coding/service-client-verification.md) 桌面与终端双向配对、多端与直连共存 |
| 11I7 | 25162d573 与 3ecf2900d | [前台 Web](web-activity-verification.md) 单进程单页面、来源验证与失效回收 |
| 11I8 | 633574c96 与 315d7c8b3 | 双方显式同意、封闭原代、一次发布、丢失回应后显式恢复 |

AppServer 验证连接并转发意向。AppService 复用原控制槽、审批与任务所有者，管理流不能发业务请求。每个应用最多八份移交意向，发起时只保留对原槽的引用。收回原观察发生在旧代封闭时。清理失败时保留原槽，禁止新控制，原关闭路径仍负责结清。新挂接只产生一次快照，不重建索引，不扫描历史，不新建事件订阅。GUI 接收在视图表内预留一个名额，等待确认期间释放锁。临时视图只允许对已有会话操作。原桌面和前台 Web 在最终确认前记录目标和 Mux，最多 16 对，满额停止新增。成功后清除同一挂接的全部注册。旧 UI 即使换注册号也不能自动重新打开。

## 验收路径

- [服务端移交](../../../../tests/appservice/probe_control_handoff.py)覆盖单一赢家、多 Mux、八份意向上限、来源刷新、跨代观察与旧写失效、既有任务等待与只执行一次、原控制端同时关闭、未知批准、拒绝失败重试、快照异常与迟到、暂存挂接失效、错误选择和未完成授权。
- [进程断线](../../../../tests/appserver/probe_control_transfer.py)在真实本机连接上丢弃 K，接收者取得第二代后立即退出。原连接仍无法重新挂接。另一用例在快照暂存期间结束目标进程，服务感知 EOF 后不发送 K。两种情况下均回收原槽、意向和挂接，并允许新的普通连接显式接回。上述两个文件合计 13 个用例通过。
- [跨端联调](../../../../tests/coding/probe_control_clients.py)让同一个 Mux 从桌面到 Web、终端、桌面、终端、Web 再回到桌面。另一 Mux 全程独立并能继续轮询。前台 Web 使用真实 Chromium、独立登录和 React 面板，桌面使用相同 Rust Backend 与操作分派，终端使用真实命令、受管服务及 Shell，以管道和测试终端驱动确认。未做原生 Tauri 窗口人工走查。调试期间修正了测试子进程的导入与输出流。首次完整通过用时 48.56 秒。复测时在终端确认后仍驱动原轮询，验证不会因看到旧代失效而丢弃已发起的移交。

## 回归与复验

- 最终跨端组合包含 14 项，耗时 135.57 秒。六向移交再通过一次，同时覆盖旧直连、原注册失效、独立分享、终端与浏览器双向只读观察、旧版协商失败后零创建。测试使用独立的 Linux 本机客户端进程和现有受管测试服务，不访问真实账号，不提交模型任务。
- 本地验收分别在 harness/control-handoff-11i8 与 feature/gui-control-handoff-11i8 上完成。两端共同基线为 7f7d25717。用 Git merge-tree 对两端实现提交进行无分支变更的试合并，无冲突。后续交付经 [#1157](https://github.com/zhnt/loushang/pull/1157) 进入 lane/harness，再经 [#1158](https://github.com/zhnt/loushang/pull/1158) 合入 main。两次合并与联合候选 10c9de56a 的文件树相同。以下数字沿用原验收环境。
- AppServer 与 AppService 常规非联网回归 1220 通过，12 跳过。架构、协议与独立探针组合 121 通过。去掉一次重复挂接表查询后，受影响的活动、移交与 G16 验证再跑 51 项通过。旧终端与应用边界组合首次 124 通过、3 项依赖断言失败。修正装配后相关架构及移交探针 44 项全部通过。以上批次有重叠。
- GUI 首轮 npm run check:full 通过 215 项，一个未改的会话回放用例超出默认 5 秒。单独复跑曾用时 5109 毫秒。与相邻用例一起按原超时参数复跑 5 项全部通过。最后完整重跑 npm run check:full 成功，25 个文件、216 项全部通过，Vitest 阶段耗时 200.76 秒。TypeScript、生产构建、格式、两套 Rust 配置均通过。构建仍报告单个 JavaScript 文件大于 500 kB 的提示。
- AppClient 与 Web 的 Clippy、Web 原有九个用例、两个显式授权探针和八个界面探针通过。界面探针包含发出最终确认后遗失回复、迟到样本不恢复、一次确认只采用新注册。未修改测试路由或超时配置。
- Ruff、按仓库参数检查的 20 个 Python 源文件、当前包依赖图校验与九项文档校验通过。保留了 [11I5](service-observation-verification.md) 和 [11I6](../coding/service-client-verification.md) 记录的历史超时及扩展检查差距。

复验时先用 GUI 锁文件构建带 frontend 的 AppClient、Web 和静态资源。tests/control_handoff.rs、tests/web_fixture.rs、tests/observation_service.rs、tests/observation_view.rs 与 tests/observation_pipe.rs 是按需链接的 GUI 独立程序。将前两者输出为同一目录下的 handoff、fixture，设置 LOUSHANG_BROWSER_SETUP 指向 fixture。另用 LOUSHANG_WEB_BIN、LOUSHANG_BROWSER_PROBE、LOUSHANG_SERVICE_PROBE、LOUSHANG_VIEW_PROBE、LOUSHANG_OBSERVER_PROBE 分别指定 Web 二进制、GUI tests/web_activity.probe.mjs 和其余三个可执行文件。使用仓库非 live 测试入口单独选择上述探针和 tests/coding 下的 probe_web_activity、probe_service_clients、probe_activity_view、probe_gui_observation。前台测试要求本机有 Playwright Chromium，未增加 PR 运行要求。

## 结构与成本

单独复跑 [11I5 性能探针](../../../../tests/appserver/probe_service_activity.py)，普通和显式服务连接各五次，启动中位数分别为 2.974 和 2.508 毫秒。开启 Python 内存追踪后，40 次控制请求的中位数与 P95 在空闲时为 5.756 和 12.994 毫秒，在八对观察端各拉取一次时为 3.114 和 6.501 毫秒。八对连接分配差约 185186 字节，不含内核开销。采样量和本机负载不足以支持速度提升结论。空闲投影零次，满载每次请求只投影一次，控制挂接始终为一。

复用 scripts/arch/analyze_import_graph.py 的 module、all 和 edges，在各顶层包内部按有向模块对去重，度数统计本范围边界外的不同相邻模块。基线为设计接受时的 39f801eb3，行数含注释和空行。模块环按可达自身统计，包括类型依赖。

| 模块或包 | 行数 | 入度 | 出度 |
| --- | --- | --- | --- |
| appserver.handoff | 0 → 143 | 0 → 2 | 0 → 2 |
| appserver.observation | 763 → 778 | 2 → 2 | 2 → 4 |
| appservice.handoff | 0 → 121 | 0 → 1 | 0 → 0 |
| appservice.client_scope | 795 → 933 | 3 → 3 | 12 → 13 |
| coding.cli.handoff | 0 → 35 | 0 → 1 | 0 → 0 |
| coding.cli.observation | 595 → 635 | 1 → 1 | 0 → 0 |
| apphost.integrations._managed_mux_command | 1104 → 1122 | 0 → 0 | 22 → 22 |

AppServer、AppService、Coding CLI 和 AppHost 内部边数分别为 185 → 192、79 → 80、27 → 28、332 → 332。参与循环的模块仍分别为 4、8、3、25 个。新增模块不参与循环。AppService 的原子提交与控制槽操作保留在 client_scope，文件增长 138 行，是后续内聚治理的重点。试验版本的终端提示组件直接引用 AppHost 和 AppServer，三项架构断言发现问题，改回由 lmux_command 注入回调后复测通过。原精确源文件清单只同步列入新增模块。

Python 脚本不支持 Rust 或 TypeScript。手工核对新增原生传输 145 行，视图注册和保护 170 行。桌面与 Web 仍分别单向依赖 AppClient，在三者间 AppClient 入度 2、出度 0，两端各入度 0、出度 1，没有新 crate 或跨 crate 环。

## 使用边界

仅本机 Linux 同账户、同一应用实例和显式协商的客户端可用。普通 Web、隧道、任意远程进程、无人值守、多写均不在范围内。终端接收需要已有会话作用域。新端不保留旧端审批权限、目录授权或操作回执。双方对结果有疑问时应先复核当前状态，不能重发原输入或审批。跨平台、远端发布及受管环境外的安装未验证。
