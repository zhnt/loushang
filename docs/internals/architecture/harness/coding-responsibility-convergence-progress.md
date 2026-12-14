# COD-RESP-GOAL-002 执行记录

## 受管服务与 lmux 共用启动配置

已安装的 `loushang-mux service` 与 `lmux server start/new` 从同一份 AppHost
配置读取应用标识、端点、子进程请求和启动前检查。AppHost 继续持有既有启动、
接回、状态发布和释放顺序。Coding 提供产品标识和 macOS 旧服务启动限制。
服务签名与完整子进程请求字段的迁前迁后比对一致，启动模块路径保留。

初轮本地迁后出现 3 项启动返回 `busy` 及 3 项关闭竞态探针仍注入旧私有入口。
`f55214fba` 将探针切到实际的子进程请求所有者。探针和请求合同组合回归
45 项通过，AppHost 架构检查 21 项通过。迁前在同一组 3 项受管启动用例均复现
`busy`，修正后的关闭竞态与原生平台待最终收取。
[准确候选 GitHub Quality](https://github.com/zhnt/loushang/actions/runs/48702430672)。

相对 `42e70b2c0`，Coding 减 17 行，AppHost 增 22 行，系统生产 Python 增
5 行。Coding 目录内 14,160 行，合计归属 14,935 行。

## Resume Plugin 账本义务绑定

Harness Approval 的原 Resume Parent 组件一次绑定 Plugin Definition 和 Activation
账本的义务生成及结算。Coding 继续提供 Plugin 集合、意图类型、产品标签和拒绝错误，
旧调用名继续指向原账本程序。Embedded 首输入、Root 路由与 Plugin Parent 的同组
迁前迁后各 67 项通过，定向 Ruff 和 mypy 通过。Coding 减 29 行，Harness 增 24 行，
生产 Python 净减 5 行，候选 Coding 归属 14,952 行。

组合候选的本地 Coding 主回归已结束，4,382 项通过，24 项跳过，11 项失败。
失败节点与已合并 main 的独立对照完全相同。原适用计划继续执行 HarnessTUI 等路线。
[该切片远端验证](https://github.com/zhnt/loushang/actions/runs/48697880029)。

## Resume 首输入提交结果

Harness 原 Session 事务在 Writer 提交、输入查询及运行时发布后直接创建交付记录。
Embedded Runtime 和托管 Session 继续调用同一入口，Coding 保留产品选择与组装。
旧结果类型导入继续解析，结果字段、公开调用入口和现行类型 pickle 往返已校验。
去掉未使用的历史导入与额外构造回调后，Coding 减 42 行，Harness 增 8 行，
全仓生产 Python 减 34 行。独立候选 Coding 归属 14,981 行，含目录外 775 行。

原首输入与恢复同组 46 项通过。迁后同组和冻结交接探针合计 83 项通过。
Ruff 和定向 mypy 通过。此前终端所有权修正的远端 Quality 为 55 项通过、6 项跳过。
[远端验证](https://github.com/zhnt/loushang/actions/runs/48695036585)。

## Transcript Profile 与分叉输入

Harness 的原 Resume Transcript 绑定直接提供 Profile 读取、能力读取与分叉绑定输入。
Coding SessionManager 继承这些操作，继续提供创建时的产品组成选择和会话头。
Coding 减 10 行，Harness 增 10 行，全仓生产 Python 行数持平。
创建、分叉、Profile、Resume 迁前迁后同组各 116 项通过。Coding 归属 15,023 行。

终端设置切片的远端组合回归有 1,603 项通过，源码边界两项还指向已退出的 Coding
实现。已更新现有断言、定向复测两项通过。
[修正后的远端验证](https://github.com/zhnt/loushang/actions/runs/48695036585)。

## Hosted Catalog 与实时设置装配

AppHost 的显式 Scoped Work 和普通 Continuity 共用同一个 Session Catalog 工厂。
既有 AppHost 组件读取发行版本，保留原目录准备与发布失败清理顺序，产品继续声明
发行包与精确 Launch 类型。改动减 Coding 2 行，增 AppHost 6 行。迁前 Hosted 36 项
通过、历史种子阶段 1 项本地超时。迁后原 Hosted 路线及 G11 架构合计 45 项通过。

HarnessTUI 从实时 Session 取得设置、用量和状态栏预览，并负责模型选择。
Coding 提供设置项、文案、输入和 Goal 表面的产品策略。改动减 Coding 16 行，
增 HarnessTUI 24 行。迁前 Coding 97 项通过，迁后含 HarnessTUI 同路线 99 项通过。
两项切片生产 Python 净增 12 行，Coding 归属共 15,033 行。
[代码提交的远端 Quality](https://github.com/zhnt/loushang/actions/runs/48693286132)。

## Hosted 执行与托管 CLI 启动接线

AppHost 的现有 Session 执行组件直接从同一 Hosted Session 取得可用状态和运行入口，
并连接 Calculator Goal、Repository Goal 的审阅和固定 Method 的 Work。Coding 保留
配置类型、准入和审阅策略。该切片 Coding 减 15 行、AppHost 增 15 行。
迁前迁后同组各 67 项通过，Repository Goal 撤销用例均在同一处等待 20 秒后超时。
G11 架构检查 8 项通过，补录审阅类型后两项依赖清单复测通过。
[49a596792 的远端 Quality](https://github.com/zhnt/loushang/actions/runs/48689329641)
55 项通过、6 项跳过，AppHost Windows 原生检查通过。

AppHost 继续持有启动请求、执行进程和故障清理。`lmux` 与托管服务控制现在
复用同一个已安装进程上下文绑定，并保留各自的环境来源和产品请求。
`c1274d9c4` 的父子入口迁前迁后各 44 项通过，实际冷启动、列举、重接与暖启动
样本两版各 1 项通过。该切片 Coding 减 14 行，AppHost 增 27 行，生产 Python 净增
13 行。Coding 归属 15,051 行，含目录外 775 行。
[该提交的远端 Quality](https://github.com/zhnt/loushang/actions/runs/48692407992)
使用既有验证路线。

对既有组合候选 `5a4fe1be4` 的本地整批回归，已从原选择器收集 4,417 项，
按运行次序定位 11 个失败节点。与已合并 `30441152b` 重新运行完全相同的 11 项，
两边失败集合相同。用例涉及原生管理进程启动、终端重接和工作区连续性。
本地整批验证仍在进行。

## Package 首轮围栏兼容导入退役

首轮围栏的证据异常、快照、分类、清单、来源及审阅确认共退役 34 条组件与平面
导入。现有 Harness Package Product 继续负责旧证据校验、确认回执和采用。旧导入
名写入的 Python pickle 随路径退出。三个切片共减 Coding 17 行、Harness 148 行，
生产 Python 净减 165 行。Coding 总归属在独立分支为 15,145 行。

异常导入退役前后各 28 项通过。快照和审阅迁前迁后各 32 项通过、53 项跳过，
另核对 170 项收集，修复共享回调序列化身份后定向 8 项通过。最后一组的旧
删除确认路径已早于此组退出，冻结探针曾在入口导入阶段失败。切换到实际
Harness Journal 后，回执字节、权限、释放顺序和故障优先级的 46 项冻结对照
通过。三组共 76 个现行类型或函数的 pickle 协议 4/5 往返通过。
较广回归在旧候选为 62 项通过、15 项因探针仍导入已退役模块而失败。
切到现行 Harness 入口后 77 项全部通过，覆盖原围栏审阅、拒绝和回执。
Windows 原生仍待核对。

## CLI 围栏 Package 路由与 Goal Work 输入

CLI 的原 Harness 应用入口持有 Wheel 预检。启动状态从同一个
`FencedPackageCliRoutes` 绑定只读管理和 Session 启动前操作。Coding 提供原
Package Profile、设置和 CLI 入口，冷版本及应用加载次序保持一致。
在 `5a4fe1be4` 与 `2c332f7c9` 上，同组各 10 项通过，覆盖移除参数优先级、
版本短路、工作区和 LSP 根命令，以及围栏拒绝无效 Wheel。Ruff 和 mypy 通过。
Coding 减 7 行，Harness 增 4 行，生产 Python 净减 3 行。

Calculator 的固定验证所有者接管 Method 选定、失败证据序列化、编译和 Work
绑定。Coding 提供 Method 能力、提示词和领域约束。迁前同入口 78 项通过，
迁后连同架构检查 80 项通过，另有 1 项跨进程冷读通过。Coding 减 24 行，
HarnessWork 增 25 行。

Repository 的计划 Work 与结清所有者构造任务输入、受限阶段路线和修复请求。
普通及结清计划、带额度及不带额度的修复共四种输出与迁前逐字节一致。
Repository 与 Hosted Goal 定向 40 项通过。Coding 减 31 行，HarnessWork 增 32 行。
两条 Goal 路线的定向 Ruff 和 mypy 均通过。

待交付组合 `5a4fe1be4` 归属 Coding 15,175 行，仍需 5,175 行和 P1–P4 最终验收。
该组合的远端 Quality 有 55 项通过，6 项按计划跳过。本地 GUI 默认回归
45 项失败，串行诊断剩余 2 项失败，后两项已在相同 GUI 源树的主分支用相同
配置复现。本地整批仍在运行。独立 CLI 候选再减 7 行，未计入待交付组合。

## Arch 与 LSP 内置 Plugin 生命周期

原 Component Host 仍从已验证 Plugin revision 解析 `definition.py:create_provider`
和 `definition.py:dispose_provider`，两个符号均直接绑定到原 Provider 工厂和
释放器。删除四个转发函数，保留 Provider 声明和既有 owner 校验。
迁前定向 31 项通过，迁后 108 项通过，覆盖已发布内置 Plugin、精确 generation
退休、失败后清理重试及恢复。Coding 与生产 Python 各净减 22 行，Harness 无增量。
组合候选 Coding 归属为 15,238 行，距 10,000 行上限差 5,238 行。

## Resume 原审批复核

Harness Session 持有已确认权限的复核，包括原入口、当前策略、执行范围和原
Approval owner。Coding 保留 Profile 和原确认类型。构造参数、字段顺序和
模块身份验证通过。迁前 53 项、迁后 142 项通过，覆盖 Embedded、Hosted、
首条输入和 Runtime 发布。定向 Ruff 与 mypy 通过。
Coding 减 30 行、Harness 增 44 行，生产 Python 净增 14 行。

## Package 修复入口与 Workspace Tool 文案

Package repair 的 CLI 和 RPC 直接绑定原共享修复客户端。CLI 的版本查询在原
Harness 命令操作中执行，解析后才读取版本，读取失败先于工作区准入。
迁前 12 项，迁后 23 项通过，覆盖已中断 handoff 的修复、终端和 RPC。
Coding 减 2 行，Harness 增 6 行，全仓生产 Python 增 4 行。

Workspace Tool 的描述和提示字段由原 Harness 工厂应用，Coding 保留 Bash 与
PowerShell 的文案。工具 Profile、公开工厂签名和执行绑定保持原样。定向工具与
架构 125 项通过，Linux 和模拟 Windows 的名称、参数和文案对照通过。
Coding 减 14 行，Harness 增 16 行，全仓生产 Python 增 2 行。

Compaction、Branch 和 turn-prefix 已由 Harness Transcript 执行，评估使用 Harness
Context。Coding 的 331 行目录包含 Profile、提示词和绑定，计入 Coding 归属。
当前组合候选的 Coding 归属为 15,317 行，距目标差 5,317 行。

## Worker Query 工具构造

Coding 的 Session 启动直接绑定 Harness 的 Worker Query 工具工厂。
只有显式启用 Query Tool 的已选 Worker 路径才构造工具并载入消费方。
旧构造函数和无调用方的私有回执、快照别名退出，原回执及恢复入口保留。
迁前 Worker 与回执同组 17 项通过，迁后加延迟导入及 Linux 架构共
41 项通过，定向 Ruff 和 mypy 通过。Coding 及生产 Python 各净减 11 行，
Harness 行数持平。按既有归属口径候选合计 15,333 行，距上限差 5,333 行。

## Hosted Goal 启动与 Plugin 旧导入退役

Calculator 与 Repository Goal 采用原 AppHost 启动操作的同一条路径。
工作区与记录根准入先于产品任务准备、策略构造和前台发布。
原 Repository 配置的独立准备入口仍先校验根目录。
迁前 73 项通过；第一次切换后同组加架构共 102 项通过；
最终直接绑定后，实际 Calculator、Repository 入口和架构共 33 项通过。
该切片 Coding 增 6 行、AppHost 增 8 行，生产 Python 净增 14 行。

Plugin 的四条中间组件导入退役。保留两个原始平面 SDK 导入及其序列化
身份，并把 CLI、TUI 回归导入切向 Harness 原实现。生产 Python 净减
13 行，另删 25 行类型存根，Harness 无增量。定向回归 81 项通过、
5 项跳过，原公开类型的 pickle 往返及依赖文档校验通过。

## Hosted 固定 Method 与记录重放

原公开 Hosted Method 入口仍由 AppHost 冻结描述符并约束 Work 回合，
固定描述符的选择、编译和回合准备统一进入 Method 的
`MethodDomainRuntime.prepare_fixed_turns`。已记录 Method 的重放也走该入口。
旧固定加载器和 Coding 的回合准备执行体退出，Coding 保留领域 Profile
和配置类型。此次 Coding 减 14 行，AppHost 减 10 行，Method 增 6 行，
生产 Python 净减 18 行。迁前 16 项 Hosted Method 通过；迁后同组、
Method 和架构共 82 项通过，另有定向类型和生成依赖校验通过。

## 候选 `6152eb4db` 的验收状态

Coding 目录内有 14,590 行，既有目录外归属口径另计 775 行，合计
15,365 行。较固定基线 `5d88cb405` 减 44,102 行，距 10,000 行
上限差 5,365 行。较当前已合并 `a03707f53`，生产 Python 的净变化为
Coding −1,562、Harness +55、HarnessTUI +352、AppHost +105、
HarnessWork +65、Method +10，全仓净减 975 行。Coding 删除 17 个
原 Python 文件。上述共享组件增量包含接收与兼容成本。

| 验收项 | 已取得的证据与待验证范围 |
|---|---|
| P1 Worker | 候选专用环境的 Worker、Session 启动和 Linux 架构回归 117 项通过。原生选用、查询、停止、重开恢复及结清仍需在同一最终交付源码上核对。 |
| P2 启动、Plugin、Session | 首次输入与 Plugin Journal 结清在迁前、迁后同组各通过 51 项。该证据覆盖此链路，完整构造、刷新、关闭及失败重试仍待汇总验收。 |
| P3 Hosted、Continuity、执行 | Hosted Goal 装配迁前、迁后各通过 38 项，根目录拒绝和真实执行的后续验证 4 项通过。仍需在同一交付源码核对全部托管与恢复路径。 |
| P4 入口与归属 | Goal 公开签名与存量回放 12 项通过。`c3e1232ac` 的冷启动集成远端通过。最终候选尚待所有入口复核、归属复核和数量达标。 |

Hosted Goal 的工作区策略和执行所有者从同一份已准入配置读取根目录，
不再通过重复参数传递。`85d4c7210` 的定向验证 4 项、Ruff 与 mypy
通过，Coding 行数持平，AppHost 增 6 行。

Resume Plugin 的两个恢复错误码由原审批 Journal 的结清操作生成。
`6152eb4db` 同组 51 项与静态检查通过。Coding 减 1 行，Harness
行数持平。原调用签名、原审批记录与阶段顺序保留。

在 `44082c808` 的源码树上，前序本地 Coding 整批中失败的 Lmux
观察不可用用例已单独复测通过。前序本地 AppHost 的 G17 兼容握手
用例亦在近期候选单独复测通过。整批源码与平台证据分别核对。

前序本地 AppService 的 18 项 G18 失败均来自探针导入已迁走的私有
Hosted 身份对象。`d7205982b` 将探针接到 AppHost 原对象，测试文件
整组复跑 252 项通过、4 项跳过。断言与生产源码没有变动。

同一退役私有路径也出现在 Hosted Catalog 冻结探针。`1dd8fabdc`
将该探针接到 AppHost 原对象，保留冻结期望。候选和 `main`
使用同一探针均为 24 项通过、7 项失败；失败用例相同，涉及反射、
作用域 source ID、Resume 来源和值、三种规范 Transcript 路线。
这些历史差异仍需独立核查，未计为本批行为等价证据。

逐字段核对后，三种规范 Transcript 路线的差异仅为作用域对象增加
`workspace_id=None` 和 `historical_origin=False`。恢复探针中的
Transcript 字节和身份值匹配原快照。作用域两个用例还观察到
`source_id` 追加 fingerprint。反射和 Resume 来源仍有继承签名、
字段及 Python pickle 差异，原快照继续保留供合同复核。

## Goal 工具策略与附着失败清理

Hosted Goal 使用 SDK 已有的执行 Profile 来构造文件和命令工具清单。
源码 `91945a197` 通过计算器与仓库 Goal 的 3 项实际执行回归，
Ruff 与 mypy 通过。Coding 增 1 行，AppHost 增 4 行。

Hosted 与终端附着失败时，HarnessWork 统一识别需保留的 Goal 所有者，
由原入口持有该所有者供关闭重试。Coding 原错误类型继续保留。
源码 `79791f7c4` 的构造失败、清理和 SDK 兼容回归共 13 项通过，
终端 `/goal` 和会话控制补充回归 11 项通过，Ruff 与 mypy 通过。
Coding 减 4 行，AppHost 减 1 行，HarnessWork
增 4 行，生产 Python 净减 1 行。候选归属 15,366 行，距目标 5,366 行。
该源码已提交[远端 Quality](https://github.com/zhnt/loushang/actions/runs/48653045418)。

## Goal Journal 私有旧入口

仓库内已无四条旧的 Journal 私有导入的调用方。删除 Coding 的转发
以及唯一经该路径暴露的无调用读取函数。公开 Goal 历史和 Work 证据
入口继续通过 HarnessWork 的原读取和清理流程。

源码 `964fc0c1b` 通过 12 项冻结公开签名、存量记录和批次回归，Ruff
通过。Coding 减 12 行，HarnessWork 减 14 行，生产 Python 净减 26 行。
候选归属 15,369 行，距目标 5,369 行。候选专用环境中的 Worker、
启动及 Linux 架构整组回归为 117 项通过。

## Hosted Goal 启动装配

计算器 Goal 和仓库 Goal 的现有入口把各自的 Setup 交给 AppHost，
由 AppHost 从同一 Setup 绑定模型调用额度及工作区工具策略，再经原
Scoped 发布流程准备客户端作用域。Coding 继续提供工作区准入、提示词
和工具清单。公开入口和关闭责任沿用原接口。

迁前、迁后同组各 38 项通过。源码 `34e010036` 的 Ruff 和四文件
mypy 通过。Coding 净变动 0 行，AppHost 增 22 行，
HarnessWork 增 1 行类型声明，生产 Python 净增 23 行。

## Worker 查询与回合 Tool

Harness Session 的 Worker Tool 从同一个 Session 消费者类型读取查询
契约。Coding 原来独立读取契约的路径退出，仍提供选用策略、Tool 名称
和说明。原 Session 继续绑定选中的代际并持有 Tool 生命周期。

迁前、迁后同组 3 项通过，覆盖查询转发、参数拒绝和选用准入。候选
`d4c98b59b` 的 Linux Worker 架构守卫 7 项通过，Ruff 和定向 mypy
通过。Coding 减 3 行，Harness 增 12 行，生产 Python 净增 9 行。
该源码树 Coding 归属 15,361 行。较广启动回归使用过另一工作区的
editable 安装，LSP 插件准入拒绝了源码与安装记录不一致的环境。
候选专用环境下，原失败用例与两项 Worker 查询复测均通过。

## 已安装 CLI 控制台

Harness 的现有 Product Host 负责控制台从取参数到退出的完整流程，
包括独立版本查询、冷启动分派和中断退出。普通 CLI 的版本操作复用同一
版本查询。Coding 保留原入口、早期路由加载、应用注入点及中断文案。

迁前和 `db19193e5` 迁后各通过同组 23 项用例，但远端的版本冷加载及
异步路由合同共 10 项失败。版本入口需要在加载 Harness 前完成，
异步路由仍需保留。`beb5c5bf3` 已回退该切片，其 20 行减量撤销。
当前候选 Coding 归属 15,381 行，距目标 5,381 行。
回退后，同一组 10 项冷启动合同全部通过。两份完整测试文件本地共
62 项通过，另 3 项 Python 冷导入探针在两次运行都达到 60 秒时限；
已在 `main` 用原时限复现其中的应用函数身份探针超时。回退源码的
[远端 Quality](https://github.com/zhnt/loushang/actions/runs/48646277460) 全部通过，
包含此前失败的两组集成作业。

前序 `2e4b5c7bc` 的[独立 Quality](https://github.com/zhnt/loushang/actions/runs/48633354535)
在 macOS 作业重跑后成功，覆盖该次运行的源码树。

## 终端 Session 与工作区命令

普通和恢复终端都由 HarnessTUI 控制器使用当前 Session 绑定本地命令。
会话切换后的结果检查、工作区插件分派及取消顺序沿用原共享实现，
Coding 提供 Goal 路由、错误文案和 Plugin 客户端配置。

迁前 81 项通过，迁后同组行为加导入架构守卫共 82 项通过。最终源码
`d65912272` 的 Ruff、定向 mypy 通过。Coding 减 8 行，HarnessTUI
增 16 行，生产 Python 净增 8 行，公开签名未改。候选 Coding 归属
15,384 行，距目标 5,384 行。P1–P4 整体验收仍待完成。

## 前台本地 Mux 启动

`coding.hosted.foreground` 与 `loushang-mux serve` 将前台运行和启动事实
装配交给现有 AppHost 所有者。Coding 提供已安装命令的产品工厂。描述与
实际启动共用已准入的 launch，命令创建仍延迟到实际启动，命名 Mux 的
发布、停止和重启恢复继续走原生命周期。

迁前 12 项通过。源码 `faa4912cb` 上组合回归 46 项通过，一项前台重启
测试在并行检查期间触发 20 秒启动时限，单独复跑通过。Ruff 与定向
mypy 通过。Coding 减 15 行，AppHost 增 41 行，兼容入口保留，生产
Python 净增 26 行。候选归属 15,392 行，距目标 5,392 行。

## Hosted stdio 启动参数

已安装 Hosted stdio 命令通过 AppHost 的 Coding 启动事实模块解析和准入
参数，再由原 AppHost stdio 所有者执行。Coding 入口保留惰性加载和原
`parse_launch` 接口。路径准入、描述模式、显式选择与清理走原流程。

迁前 14 项通过，最终候选 `8644a8acb` 的相同用例和相邻架构守卫共
30 项通过，Ruff、定向 mypy 通过。Coding 减 15 行，AppHost 增 23 行，
生产 Python 净增 8 行。候选归属 15,407 行，较 main 减 1,520 行，
距目标 5,407 行。

## CLI Work 宿主与日志

CLI 通过 HarnessWork 绑定可选日志、原有 Work Runtime、终端提交端口
和上一阶段的 Method 输入准备。Coding 继续提供 Work Profile 的工厂和
诊断来源。原 Harness CLI 持有宿主分派。

同一组 40 项 CLI 用例迁前迁后通过，另有三项相关架构守卫通过。
Ruff 与 mypy 通过。相对 `3f33e39f4`，Coding 减 7 行，HarnessWork
增 31 行，生产 Python 净增 24 行。累计候选 Coding 归属 15,422 行，
较 main 减 1,505 行，全仓生产 Python 净减 1,032 行。

上一组合候选固定源码 `c8359545a` 的本地 HarnessTUI/Coding UI 整条
路线通过 1,697 项，155 项被既有选择器排除，Ruff 与 mypy 同时通过。

## CLI Method 输入交接

普通命令、打印模式和显式提示走同一个 HarnessWork 输入入口。它从原
CLI 上下文读取 Method 选项和配置，交给 Method Runtime 解析并准备
回合，再复用 HarnessWork 的 Work 投影。Coding 提供领域工厂和错误
提示。未指定、配置默认、明确关闭、无效 Method 和多步执行均沿原入口。

同一组 CLI 用例迁前迁后各 17 项通过，两项既有架构检查、Ruff 和
三个生产文件的 mypy 通过。相对 `c8359545a`，Coding 减 19 行，
HarnessWork 增 32 行，Method 增 10 行，生产 Python 净增 23 行。
候选归属 15,429 行，较 main 减 1,498 行，距目标差 5,429 行。

## 组合候选远端验证与生产成本

组合候选 `f9756f207` 的[独立 Quality](https://github.com/zhnt/loushang/actions/runs/48630883913)
通过，包括 HarnessTUI、AppHost Windows 原生、Windows 平台验证和
macOS 恢复。工具包释放收敛后的 `2e4b5c7bc` 已单独派发
[同一路线](https://github.com/zhnt/loushang/actions/runs/48633354535)。

本地终端组合曾在测试进程存活期间切入新的屏幕绑定，引发新旧模块
混载。最终屏幕候选的定向组合通过 61 项。对照受影响文件的固定源码
复跑另通过 33 项。完整终端组合从固定源码重新执行。

以 `a03707f53` 为基线，`2e4b5c7bc` 的生产 Python 变化为 Coding
−1,479、Harness +43、HarnessTUI +336、AppHost +10、HarnessWork +11，
全仓净减 1,079 行。Coding 目录内 14,673 行，目录外归属 775 行。
原判定口径和完整 P1–P4 验收仍适用。

## Arch 与 LSP 工具包释放错误

两种现有产品工具包沿 Harness Session 的注册、发布和释放路径执行。
Harness 统一构造释放失败，Coding 提供原错误类型和代码。原代际、
权限边界和重试仍由原生命周期维护。相同的冻结探针及实际激活回归
迁前迁后各 53 项通过，Ruff 与三文件 mypy 通过。

相对 `f9756f207`，Coding 减 16 行，Harness 增 14 行，全仓生产 Python
净减 2 行。当前候选 Coding 归属 15,448 行，较 main 减 1,479 行，
距目标 5,448 行。源码提交 `2d5c89021`。

## 普通屏与恢复历史屏控制器绑定

Hosted 之外的普通终端和恢复历史屏现调用 HarnessTUI 的同一屏幕控制器
绑定。HarnessTUI 在创建控制器时接入当前屏幕的命令记录。Coding 保留
控制器工厂、环境和呈现策略。恢复屏仍在首次激活后构建实时宿主。

迁移前屏幕行为 18 项通过。候选 `9b7f7e616` 的同组屏幕行为及
架构检查合计 61 项通过，五个受影响文件的 mypy 与 Ruff 通过。此前
远端因普通终端完整装配改变而失败的架构断言已修正。定向组合 50 项
通过，远端 `c071a0021` 的 HarnessTUI 和 AppHost 均通过。

本轮 Coding 减 4 行，HarnessTUI 增 19 行，全仓生产 Python 净增 15 行。
候选 Coding 归属 15,464 行，较 main 减 1,463 行，距目标 5,464 行。

## Worker 两平台回执准备

普通 Session 启动的 Worker 配置向 Harness Package Product 提供同一个
Transcript 类型。Package Product 通过原平台工厂装配 POSIX 回执与启动
门禁、Windows 回执与清理证据，交给已有会话准备流程。两份原 Coding
模块从同一绑定取回对象，继续提供 Python 兼容身份。两份旧装配调用退出，
回执日志及底层原生生命周期沿用原实现。

迁前 187 项通过，迁后同组及架构检查共 214 项通过。冻结回执发放顺序
31 项通过，另有原生命令和 canary 42 项通过、2 项跳过。四个原导出类的
导入与 pickle 身份验证通过。Ruff 和四文件 mypy 通过。真实 Windows
执行仍需远端原生证据。

相对 `0f3133dc6`，Coding 减 4 行，Harness 增 33 行，系统生产 Python
净增 29 行。Coding 归属共 15,468 行，较 main 减 1,459 行，距目标
5,468 行。源码提交 `cdcf69d52`。

## Hosted 执行发布与服务绑定

已安装普通和 Managed 应用沿原 AppHost 构造与 Session 发布路径运行。
现有 AppHost 发布对象从实际适配器生成唯一的选择器，发布端口和配置
AppService 执行服务共用此选择器。Managed 准入继续核对对象身份。
Coding 保留适配器型号、LSP 命令配置和兼容工厂签名。限额、借用租约、
失败和取消清理沿用现有实现。

同一组 Hosted 和 Managed 行为测试迁前迁后各 55 项通过。首次架构检查
发现 G11 精确清单漏记了之前接入的 Hosted LSP 导入。修订提交
`2b37cb98e` 上三份架构检查全部通过，共 27 项。三份生产源码的
mypy 和本批 Ruff 通过。

相对 `02ea12253`，Coding 减 8 行，AppHost 增 20 行，生产 Python 净增
12 行，兼容入口继续由原工厂提供。候选归属 15,472 行，较 main 减
1,455 行，距目标 5,472 行。完整 P1–P4 与原生平台整项验收仍待完成。

## 普通终端完整会话装配

HarnessTUI 从注入的产品控制器构造普通终端，绑定命令记录、会话操作、
调试输出、键盘和模型、命令面板。Coding 模块收敛为输入策略、控制器
工厂和调试文案绑定。迁前迁后各 16 项通过，定向 mypy 两个文件通过。

装配迁移使 Coding 减 65、HarnessTUI 增 57，全仓生产 Python 净减 8 行。
同批删除仅供测试的 Coding 会话操作转发额外净减 20 行，生产控制器与
原 Harness 合同组成的 51 项验证全部通过。候选 `b144a764b` 归属
Coding 15,480 行，较 main 少 1,447 行，距目标 5,480 行。全仓生产
Python 较 main 减 1,133 行。

## 普通终端会话端口

普通终端从 HarnessTUI 的既有会话端口取得模型选择、热键和取消错误
处理。Coding 传入界面输入策略，已有可替换回调仍由共享构造接收。
原模型选择、命令选择、调试和提示验证合计 8 项通过。本项 Coding 减
13、HarnessTUI 增 12、生产 Python 净减 1 行。

候选 `1cb19ddc2` 归属 Coding 15,565 行，较 main 少 1,362 行，距目标
5,565 行。全仓生产 Python 较 main 减 1,105 行。

## 终端本地命令补全

HarnessTUI 衔接 Session 命令目录、保留命令冲突、模型补全和文件补全。
Coding Profile 提供本地命令与提示文案。迁前迁后同组各 23 项通过，
包含冲突与命令优先级、异步目录和递归工作区路径。此前设置页迁移的
mypy 检查 2 个文件通过，退出的两处模块清单断言也已独立复测通过。

本轮 Coding 减 17、HarnessTUI 增 30，生产 Python 净增 13 行。新增是
共享配置与输入框入口，旧产品包装退出。当前生产候选 `a0b0448fa`
归属 Coding 15,578 行，较 main 减 1,349 行，距目标差 5,578 行。
全仓生产 Python 较 main 减 1,104 行。

## 终端启动与 Session 设置页

终端启动直接调用 HarnessTUI 会话启动程序，产品只提供模型准备回调，
撤除旧启动包装，Coding 与全仓生产 Python 各减 19 行。启动、异常和架构
定向复测 6 项通过。

HarnessTUI 设置工作流构造页面并绑定模型切换。Coding 原设置页退出，
界面提供现有产品设置项和文案。迁前迁后行为对照各 19 项通过，另有
3 项既有架构检查通过。此项 Coding 减 45、HarnessTUI 增 29，
全仓生产 Python 净减 16 行。

生产候选 `e10ad8872` 的 Coding 归属是 15,595 行，较 main 减 1,332 行，
距目标 5,595 行。全仓生产 Python 较 main 减 1,117 行。

## Hosted LSP 命令工厂与 Plugin SDK 导入

真实 Hosted 命令从 Session Execution 直接构造 AppHost 原命令适配器。
Coding 提供命令名与禁用文案，删除独立子类模块。AppHost 继续负责命令
准入、读取、执行、取消与结果投影。迁前迁后同组各 6 项通过，三份原架构
检查共 29 项通过。此项 Coding 减 6、AppHost 增 4，系统净减 2 行。
Plugin 旧命令 SDK 合并到已有兼容表，冷导入测试 17 项及四个公开对象
pickle 身份通过。该项 Coding 和系统净减 10 行。

组合候选 `1a33f9a4e` 相对 main 减少 Coding 1,268 行、全仓生产
Python 1,082 行。Coding 归属 15,659 行，距目标 5,659 行。

## 固定候选的 SDK 与生产代码核算

组合回归 39 项通过，1 项失败。唯一失败是 SDK 冷进程超过 60 秒。
原用例独立复测，迁前与迁后各 1 项通过。该复测沿用原有时限。
修正后的 FIFO 和本地 Plugin 发现组合 11 项通过。

| 生产 Python | 固定基线 `5d88cb405` | main `a03707f53` | 候选 `7bdd574ce` | 候选较 main |
| --- | ---: | ---: | ---: | ---: |
| Coding 归属 | 59,467 | 16,927 | 15,675 | −1,252 |
| Coding 目录 | 58,232 | 16,152 | 14,900 | −1,252 |
| Harness | 419,327 | 455,409 | 455,405 | −4 |
| AppHost | 29,063 | 35,701 | 35,687 | −14 |
| HarnessWork | 10,640 | 15,763 | 15,774 | +11 |
| HarnessTUI | 30,595 | 32,142 | 32,331 | +189 |
| 全仓生产 Python | 659,024 | 665,952 | 664,882 | −1,070 |

按三个 Git 树逐文件统计，目录外归属继续计 775 行。最新源树的
[独立 Quality](https://github.com/zhnt/loushang/actions/runs/48615387150)
待完成，P1–P4 仍需整项验收。

## Plugin 预览冷加载

预览设置读入口原先提前加载 Package 预览所有者。FIFO 子进程的 20 秒
时限在旧候选与新候选均曾触发。冷导入一次对照从 21.0 秒降到 15.8 秒。
配置仍由 Harness 原读取实现以非阻塞方式打开。只有真正请求预览所有者才
导入 Package 工厂。Embedded 与 Continuity 清理后的定向组合回归 88 项通过。

修正 `e49717601` 增加 16 行 Coding 接线，全系统生产 Python 增 16 行。
Coding 归属回到 15,675 行，较 main 仍减 1,252 行，距目标 5,675 行。

## Plugin 管理旧模块

CLI 与终端旧入口沿已安装的 SDK 导入器引用 Harness CLI 和 Plugin Management
的原对象。删除两份物理 Python 转发模块，共 26 行。导入声明净增 14 行，
生产 Python 净减 12 行。为保留静态导入补充 22 行类型声明。冷进程验证旧
路径引用同一个模块，导出顺序和存量类型的 pickle 往返保持。文档检查 9 项通过。

当前候选 `0104fc44d` 比 main 少 1,268 行生产 Coding Python。目录内
14,884 行，目录外归属 775 行，归属合计 15,659 行，距目标 5,659 行。
[前一生产树的 Quality](https://github.com/zhnt/loushang/actions/runs/48611658453)
已通过，[当前生产树的 Quality](https://github.com/zhnt/loushang/actions/runs/48613874469)
已派发。

## LSP 公开函数身份与旧启动类型

目录快照和两个公开发现函数分别服从原 pickle 身份。直接绑定 Harness 实例
方法会改变编码对象类型，故公开函数保留原签名的薄入口，仍调用同一个
Harness Profile。迁前与迁后的公开签名和 pickle 报文逐字节一致，并补上
两个回归案例。清理已被同一 Harness 目标覆盖的 Plugin 旧映射，以及无调用的
Continuity 设置协议和 Embedded 启动封装，保留原首输入协调器。

相对 `116ef5fda`，兼容修正净增 Coding 20 行，旧启动类型退出减 24 行，
合计 Coding 与系统生产 Python 均净减 4 行。当前候选 Coding 归属
15,671 行，较 main 减 1,256 行，距目标 5,671 行。

## 组合候选交付验证

LSP 之前的固定生产树 `ad5ed2506` 的两项 macOS 任务首次调度被取消，
两项均无 runner 和已执行步骤。仅重试失败任务后，独立 Quality 总门槛通过。
含 LSP 迁移的 `116ef5fda` 已单独派发相同 Quality。
[前批 Quality](https://github.com/zhnt/loushang/actions/runs/48606532460) ·
[含 LSP 的 Quality](https://github.com/zhnt/loushang/actions/runs/48611658453)

原本地正式检查在 GUI 阶段退出。保持 5 秒用例时限和检查范围，仅将 Vitest
worker 改为 1 后再跑，候选通过 173 项、失败 13 项。相同 GUI 源树和相同
执行设置的 main 在其中三个文件通过 25 项、失败 14 项，复现了 Host 停启
保留草稿、桌面布局与面板恢复等超时。两次正式检查均未通过。用现有仓库脚本
继续收集最新候选的其他已选本地检查。

Worker 原生 CLI 的操作、历史和恢复已由现有 Harness 组件执行。Hosted
Method 和两类 Goal 试验会重复装配 AppHost 已持有的应用发布链。Embedded
首输入试验会扩大 Session 的转发接口。两项试验均撤回，仅保留原行为验证。

## LSP 发现与会话重载

生产 CLI 的状态和诊断命令、Session 的首次发现和按需配置重载均复用
Harness Workspace 的 Language Server Discovery。Coding Profile 只提供默认配置
路径、语言服务器清单和产品拒绝文案。删除旧目录构建包装和产品层发现工厂。
CLI 继续固定一次配置路径，Session 的延迟激活继续读取当前配置。保留 Session
发现注入，以及目录记录的已有序列化身份。

相对父候选 `f51dd5fb0`，Coding 净减 44 行、Harness 净增 23 行，
生产 Python 净减 21 行。没有新增 Coding 兼容适配，三个已有入口直接绑定
Harness Profile。组合候选相对 main 减少 Coding 1,252 行，Coding 目录内
14,900 行，目录外归属 775 行，归属合计 15,675 行，距目标 5,675 行。

迁前迁后同组各 33 项通过，覆盖配置优先级、项目命令与环境权限、CLI 状态和
诊断、Session 的按需启用以及激活失败清理。公开签名、目录摘要与 pickle 往返
一致。现有依赖和构造边界检查 3 项通过。新工作树借用父环境时出现插件来源
校验失败，使用该工作树自己的锁定环境后同组全部通过。未新增平台验证或发布
门槛。

## 组合候选交付账

固定候选 `ad5ed2506` 相对已合并 `a03707f53`，Coding 净减 1,208
行，Harness 净减 27 行、AppHost 净减 14 行、HarnessTUI 增 189 行、
HarnessWork 增 11 行，全仓生产 Python 净减 1,049 行。Coding 目录
14,944 行，目录外归属 775 行，归属合计 15,719 行，距目标 5,719 行。
分批的兼容和接收成本见下文。

固定候选的 [独立 Quality](https://github.com/zhnt/loushang/actions/runs/48606532460)
已派发，正式本地变更检查在同一生产树运行。较早 `253cef31b` 的
Linux targeted-4 原始 JUnit 中，Managed detached 九项全过。

## Continuity 与 Resume 历史导入

两组旧扁平路径和组件路径直接指向原 Harness Session 模块，撤除 Coding
生成的两个中转模块。原公开导出顺序与 Python 序列化身份保留。迁前迁后
同组各 41 项通过、1 项原有跳过，两个 Harness 模块还分别验证了 15 和 8
个导出的身份，公开可调用对象通过 pickle 往返。

相对 `344814afb`，Coding 减 25 行、Harness 增 31 行，生产 Python
净增 6 行，增量为接收模块显式导出清单。

## Hosted 模型服务

Hosted Session 启动与 AppHost Catalog 的模型发现直接使用同一现有
Coding workspace services 工厂。AppHost 继续拥有目录准入和发现响应，
Harness 执行模型解析。删除无独立消费者的 `coding.hosted.models`。
原启动入口及测试注入名称保持。

迁前迁后同组各 12 项通过，覆盖本地发现、恢复准入和模型分支。其余
8 项未在本次定向对照内运行。相对 `876ba5f9d`，Coding 与生产 Python
均净减 19 行，Harness 和 AppHost 的生产行数持平。

## 离线作者证明的会话回收

Extension 和 Plugin Wheel 的离线证明都使用 Harness 的同一个 Session
所有者。若产品工厂构造会话失败，Harness 现在释放尚未交付的 Transcript，
仍由原报告返回构造失败。使用原 Extension 命令注入构造失败，验证构造和
清理各执行一次。Coding 退出仅剩的无消费者证明转发。相对 `308b9a228`，
Coding 减 14 行、Harness 增 9 行，生产 Python 净减 5 行。

## Worker 回执所有者构造

POSIX 的回执、启动闸门与载荷恢复由现有 Harness Package Product 工厂
一起绑定。Windows 的回执、清理证据与原生预备由对应工厂一起绑定。
Coding 提供 Transcript 类型并导出原类型身份。

迁前迁后各 23 项通过，覆盖会话发现、记录重放与 Windows 清理合约。
C50 和 C51 架构检查 20 项通过。四个原回执及证据类型在两版使用相同
Python 模块名并通过 pickle 往返。Coding 减 12 行，Harness 增 20 行，
生产 Python 净增 8 行。最新变更的原生验证待复验。

此前 Managed 和 Arch 源树 `253cef31b` 的 [独立 Quality](https://github.com/zhnt/loushang/actions/runs/48601301486)
已通过，包含 Linux、Windows 和 macOS 指定任务。

## 本地 Mux 命令入口

AppHost 构造并解析现有 Mux 和 service 命令，负责客户端分派、前台执行
和清理。Coding 提供产品标识、启动工厂、服务入口和终端呈现。保留
`loushang-mux` 入口和 Python 调用签名。

迁前迁后同组各 20 项通过，覆盖只读描述、显式关闭确认、非终端拒绝、
管理状态、Web 状态和已有架构合同。相对 `cb550c4dd`，Coding 减 5 行、
AppHost 增 16 行，生产 Python 净增 11 行。

## CLI 委托工具注册

原 CLI 运行时建立工具注册表时，直接调用 Harness 的注册入口。Harness
构造 adapter、应用原进程时限与输出配额，并继续负责执行、拒绝、取消
和输出投影。Coding 保留原导入、只读角色、工具准入和提示词。

现有 Coding 委托与 CLI 路线 12 项通过，包含实际进程和取消。
Harness 工具的授权、拒绝和输出检查 10 项通过。相对 `8083094bb`，
Coding 减 44 行、Harness 增 22 行，生产 Python 净减 22 行。

## Arch 命令与缓存入口

仓库的分析脚本和原 `python -m loushang.coding.arch` 入口均直接调用
Harness CLI。现有解析器、分析器、错误输出和缓存存储继续承接整个命令；
Coding 删除旧 CLI 和缓存两个中转模块，保留模块命令及原缓存路径。

在相同 Foundation 源树上，两个入口的限量导入边 JSON 与迁前逐字节
一致。相同非法查询退出码仍为 2，错误 JSON 逐字节一致。迁后使用迁前
写入的同一磁盘缓存，命中 22 条且无遗漏。相对 `1a28586c9`，Coding
减 74 行，Harness 增 27 行，生产 Python 净减 47 行。两条旧模块
导入路径退役，现有用户命令继续可用。 Linux 上既有 Arch 回归 66 项通过。

## Managed 启动旧路径退役

Managed 本地命令已从 Coding 的产品 bootstrap 获取 attempt，进程启动和
受管发布由 AppHost 执行。删除旧嵌套模块和扁平别名，现有调用直接使用
AppHost 启动类型。向旧模块名序列化的 pickle 随旧导入退役，规范 AppHost
类型的 pickle 往返通过。本批 Coding 减 11 行、AppHost 减 1 行。

原启动参数和架构清单共 20 项通过。适配器构造故障后按原顺序释放租约和
Runtime，再打开同一持久会话的用例，在批量运行中曾收到
`runtime_unavailable`。在各自的工作树和虚拟环境单独复跑，迁前
`9f2ea3890` 与迁后 `f6be2a479` 同一用例均通过。较广回归中，detached 测试
在启动前触发 AppHost 目录权限校验，因为磁盘测试目录有组可写祖先。
测试已接入 Coding 现有独立工作区夹具，沿用原 Registry 校验和运行器。
九项 detached 用例均已进入进程启动，随后在等待测试子进程连接的原
15 秒时限内超时。此前 `bdb47ad5d` 的 GitHub Linux 同组九项均通过。
当前生产树的 [独立 Quality](https://github.com/zhnt/loushang/actions/runs/48601301486)
已派发，仍待取得原生结果。其余迁后组首次用独立环境验证为 67 通过，
另有 3 项模型或工作区恢复等待超时。

## 启动证据与工作区工具选择

`d987fd479` 将 Session、启动装配、Worker 和 Resume 对启动证据的读取接到
Harness Session。独立旧提交和候选分别通过同样的 11 项 Header、历史和收据测试。
Coding 与系统生产 Python 各减 37 行。Coding 仍提供 canonical composition
选择和首写 Header 的 Product 参数。

`c652731b2` 让主 Session 的默认 Tool 意图、子会话提示词和示例直接用
Harness 对同一主机事实解析工具名，删除 Coding 中一层等价转发。
公开工具构造入口仍使用 Coding Profile。Coding 与系统生产 Python 各减 14 行。
组合候选 Coding 归属 15,940 行，较已合并主线少 987 行。

HarnessTUI 的 Resume 历史定向 11 项通过，修正后的三项边界检查通过，
两份修改文件的隔离类型检查通过。终端组合运行的 66 项通过，唯一失败的旧
所有者文本断言已由上述定向运行复验。

## HarnessTUI 持有终端 Session 控制装配

`bd1769c61` 将终端动作、审批应答和模型切换后的 SDK 预热接到
HarnessTUI 的 `AgentScreenSessionBinding`。审批交互和预热从同一绑定
读取当前 Session。Coding 保留命令配置、本地调试策略及 Surface 展示。
本批 Coding −24、HarnessTUI +43、全系统生产 Python +19。

## 上批证据补记

Goal 规划、结清及冻结回放合计 117 项通过，1 项跳过。Hosted 父会话关闭
和命令结清定向复测通过。Hosted 审阅与同时关闭的场景在候选和已合并
`main` 均触发同一用例超时；其余 Hosted 组合结果仍需核对。
Package 修复、发现和收据测试共 19 项通过。C50/C54 联合运行的其余
15 项通过，C54 依赖允许清单保留公开协议所需的原生 closure 注解后，
原失败单项在 `73114fcc3` 复测通过。

## Package 状态和双平台 Worker 收据入口

`381ddc587` 移除 Coding Package 三个源文件中指向 Harness 的
18 个内部重复导出。冻结测试直接读取 Harness 的原生发布物、历史回放、
已选输入和 Windows 后端；Product 选择、会话绑定、公开错误和收据类型入口
继续由现有契约提供。没有改动收据签发、日志格式、恢复或清理实现。

历史收据探针此前引用已退役的 profile 常量，改为原常量所在的 Worker
激活模块后，原夹具 159 项全通过，冻结数据没有重录。生产修复、发现和收据
回归另行核验。Coding −54、Harness 无增量、全系统生产 Python −54。
累计候选 Coding 归属 16,015 行，比主线少 912 行。

## Goal 规划 Work 及报告发布绑定

`6e1a6c3cf` 将计算器、Repository 和交互式 Goal 的规划与修复 Work
直接接到 HarnessWork 的原 Session 占用、证据发布与释放实现。Coding
继续提供任务范围、提示词、模型额度及用于读写旧证据的 Profile。
原 Work 角色、报告封装、文件名和发布时序保持不变。删除私有模块
`coding.adapters._goal_planning_work`，其测试调用改为从真实所有者进入。

原冻结夹具的 29 个顺序用例在新所有者全部通过。另有迁移前对照
33 项通过，包含发布确认失败和历史夹具源路径检查。终端和 Hosted
生产入口的候选回归另行核验。

本批 Coding −60、HarnessWork +13、全系统生产 Python −47，
没有新增兼容转发。累计候选 Coding 归属 16,069 行，比主线少 858 行，
距离 10,000 行还差 6,069 行。

## 显式 AppHost Canary 运行与控制旧入口退出

`cf5d07d57` 删除两份旧 Coding 转发模块和两个扁平别名。显式
`loushang apphost canary` 延续原来对 AppHost 原生执行和控制日志的直接
调用，控制文件、记录编码和锁均由原 AppHost 所有者维护。当前 AppHost
类型通过 pickle 往返，使用旧 Python 模块名编码的 pickle 随旧入口退出。

使用工作树内安装脚本，迁前同组 27 项通过。迁后包含同组及受影响的架构
检查共 74 项通过，包括原生子进程、回滚互斥、控制日志与取消清理。
Coding 减 72 行、AppHost 减 34 行，生产 Python 净减 106 行。
AppHost 工作流和本地 Make 入口的 lint、类型检查移除了退役文件参数，
原 AppHost 目录已覆盖两个接管实现。工作流命令和本地 Make 目标均通过。
远端 `6f757e918` 的 [Linux AppHost](https://github.com/zhnt/loushang/actions/runs/48573296172/job/149249990035)
和 [Windows AppHost](https://github.com/zhnt/loushang/actions/runs/48573296172/job/149249990115)
原始 JUnit 显示 G10 分别通过 13 项和 15 项，均执行了真实原生 canary。
Windows G13 持久连续性另通过 45 项。远端完整 Linux AppHost 报告包含
2,771 项通过、21 项跳过，无失败。以上不替代独立的 Windows Worker
Session 恢复及结清路线。
候选归属 16,162 行，距 10,000 行还差 6,162 行。

## Session 清理私有转发退出

`4414b6fee` 删除 `coding._cleanup`，现有测试直接调用 Harness Session
清理程序。生产构造和 Plugin 关闭此前已使用该实现。清理失败后继续处理
其余所有者，并把错误附加到原异常的同一用例在迁前、迁后均通过。
此片仅删除六行私有转发，无新增接收方代码。候选归属 16,234 行，
较固定基线少 43,233 行，距 10,000 行还差 6,234 行。自已合并
`a03707f53` 起累计 Coding 减 693 行，全系统生产 Python 减 656 行。

## 叠加候选远端复核

`608faa59d` 的 [Change-aware Quality](https://github.com/zhnt/loushang/actions/runs/48568809977)
终态通过，共 55 项成功、6 项跳过，包含 macOS 安装与 Resume 续接。本次
补齐了上一轮两个 macOS 作业未启动就被平台终止的证据缺口。对当前候选
的后续生产源码差异仅为私有清理转发退出，已由单独的原入口对照验证。
Windows Worker 闭环仍按原有独立证据边界登记。

## 固定 Git 基线的生产 Python 成本

按提交树逐文件统计 `src/**/*.py` 的物理行。Coding 归属继续包括已记录的
目录外实现，这部分已包含在系统总行数中。

| 范围 | 基线 `5d88cb405` | 已合并 `a03707f53` | 候选 `608faa59d` | 候选较基线 | 候选较 main |
| --- | ---: | ---: | ---: | ---: | ---: |
| Coding 归属 | 59,467 | 16,927 | 16,240 | −43,227 | −687 |
| Coding 目录 | 58,232 | 16,152 | 15,465 | −42,767 | −687 |
| Harness | 419,327 | 455,409 | 455,285 | +35,958 | −124 |
| AppHost | 29,063 | 35,701 | 35,720 | +6,657 | +19 |
| HarnessWork | 10,640 | 15,763 | 15,761 | +5,121 | −2 |
| HarnessTUI | 30,595 | 32,142 | 32,286 | +1,691 | +144 |
| 全系统生产 Python | 659,024 | 665,952 | 665,302 | +6,278 | −650 |

表内变化来自提交树差异，包含同期主线变化。原 Goal 的 634,794 行基线是
包含当时未提交内容的四生产根多语言清单，继续单独核算，不能用本表替换。

## P1–P4 候选验收证据

对已合并 `a03707f53` 和候选 `e8320311c`，分别使用与本工作树绑定的
锁定环境及同一离线 selector 跑 Linux 生产入口，两边各 74 项通过、1 项
跳过。各用例断言保持一致，候选中两处测试文件调整了已迁移的导入路径。覆盖 Worker 选用查询、跨进程重开和空阶段恢复，
Session 首次续接与审批失效、Hosted Goal 权限及异常清理、Workflow 场景和
Plugin 终端命令的重试边界。该组是代表性回归，整项验收仍待完成。

较早的叠加生产提交 `8f56609db` 的 [Windows 续接报告](https://github.com/zhnt/loushang/actions/runs/48565415412/job/149219084557)
两项通过，覆盖会话工具持久化、续接与关闭，以及终端取消后的输入和退出。
同一提交的 [Windows 定向报告](https://github.com/zhnt/loushang/actions/runs/48565415412/job/149219086847)
为 50 项通过、10 项跳过。直接和 Hosted Worker 崩溃后重开、清理后重启、
Host 崩溃重开以及原生 C5 结清均在跳过项中，Windows Worker 原生闭环仍需
独立证据。当前 CI 选择器按既有决定暂停 `windows-shell` 和
`worker-reboot`。本批手动 Quality、当前合并后的 push 和同日主线定时作业
均未执行这两条路线。普通定向报告和原生闭环分别登记。

对 `a8b391739` 的显式 Embedded 历史屏与协调器回归另有 53 项通过。
默认 CLI 在 Harness 中配置 Root 的审批及规划输入；显式历史屏使用调用方
注入的当前准入和首条输入准备器，随后由 HarnessTUI 消费同一个生命周期。
Hosted 由 AppHost 串行持有首次输入与关闭，Embedded 由 Harness Session
持有当前 Root；两条路复用 `prepare_first_resume_input` 和
`ResumeContinuationBinding`。显式历史屏和 Embedded 协调器仍作为已有
契约保留。静态生产引用缺失不足以将两条入口标成死代码，现有用例覆盖
只读显示、首次输入、取消以及订阅失败后的清理。

## POSIX 私有数据执行类旧入口退役

`485dc5948` 退役删除与只读查询执行类的 Coding 扁平路径和子包路径。
调用与验证直接指向 Harness Package Product。原删除回执、归档和磁盘
恢复合同继续由该组件负责。当前类型支持 pickle 往返；仅含旧模块名的
Python pickle 随旧入口退出。迁前迁后同组各 16 项通过，覆盖删除准入、
中断后恢复、归档完整性和备份保留。

本片 Coding 减 2 行、Harness 减 8 行，生产 Python 合计净减 10 行。
叠加候选较 `a03707f53` 净减 Coding 687 行、全系统净减 650 行。
Coding 归属 16,240 行，距 10,000 行还差 6,240 行。

## Goal 存储私有导入退役

`7cd88dc07` 将冷读的现有验证调用切到 HarnessWork Goal Store，并移除
`coding.adapters._goal_store` 的私有兼容入口。Goal JSONL 文件、记录、Writer
锁及关闭责任继续由原 HarnessWork 实现负责。现行符号通过 pickle 往返；
引用退役模块名的 Python pickle 退出支持范围。迁前迁后各 12 项通过，
包括冻结的旧记录、公开签名和 Session 部分失败后的清理。

本片 Coding 减 9 行、HarnessWork 减 2 行，生产 Python 合计净减 11 行。
叠加候选较 `a03707f53` 减少 Coding 685 行、全系统生产源码净减 640 行，
Coding 归属为 16,242 行，距目标还差 6,242 行。

## CLI Worker 准入与 Hosted 工作区服务

Harness CLI 运行准备直接调用原 Worker 查询准入，统一平台检查、工具选择
与运行选项的写入。Coding 提供产品组合、工具名和错误文案。迁前迁后同组
各 11 项通过，两个 CLI 模块的类型检查通过。`88ea9c2dc` 的远端 Quality 通过。

CLI 和 Hosted 模型发现共用 Coding 的工作区设置装配，原 Harness services
构造继续持有默认模型注册表、资源加载、诊断和 Exec 服务。
`4bffaa20d` 的远端 Quality 有 55 项通过、6 项跳过，包含 Windows 定向
作业、AppHost 和 GUI。对 `f23e778b0` 与候选运行相同的 46 项本地
CLI/Hosted 入口用例，两边各 40 项通过，共有相同的 6 项超时，涉及冷启动
探针、托管模型恢复和跨平台续接。六项在候选单进程复测时通过四项；
托管模型恢复的 managed/deferred 两项在候选与迁前版本均在同一最终执行
断言收到 `session_unavailable`。跟踪原异常显示 editable 安装仍指向已清理
工作树，导致 Plugin 依赖证据拒绝。以候选工作树重建独立锁定环境后，
CLI/Hosted 入口组合复测 43 项通过；同两项 Hosted 完整场景触发 60 秒
时限。用候选自身锁定环境和安装入口单独运行这两个节点后全部通过
（46.59 秒），先前的组合结果仍记为失败。

相对 `f23e778b0`，Coding 净减 16 行、Harness 增加 9 行，生产源码净减
7 行。相对 `a03707f53`，叠加候选 Coding 减少 676 行，系统净减 629 行。
Coding 目录内 15,476 行，目录外归属 775 行，合计 16,251 行。内部显式
导入边由 103 降至 101，移除 Hosted → Control 和 Presentation → Interaction。

## Plugin 管理与模型选择交付候选

Coding 的终端 Plugin 操作直接调用 Harness CLI，保留原导入入口。只读
预览查询直接打开 Package 持有的 epoch，Harness Catalog 提供默认预览身份。
外部 Skill、发现和预览的较广回归发现 CLI Profile 多传了一个参数。删除该
参数后，相同入口及终端组 67 项通过。`3886f5f6a` 的独立 Quality 通过。

普通终端、会话屏和设置页使用 HarnessTUI 同一模型及推理选择流程，保留
原模型选择导入。前后同组各 55 项通过，四处绑定的定向类型检查通过。
CLI、Workflow 和终端启动把偏好模型名单交给 Harness Session；相同启动与
持久化用例在迁移前后各 22 项通过。`03e65508e` 的远端整批验证单列。

相对 `3886f5f6a`，模型选择两片 Coding 减少 51 行，生产源码净减 10 行。
叠加候选相对 `a03707f53` 的 Coding 减量为 660 行，生产源码净减 622 行，
总归属 16,267 行，距 10,000 行还有 6,267 行。P1–P4 端到端验收仍待完成。

## Hosted 用户选择与 Windows Worker 崩溃恢复入口退役

Hosted Session 已直接向 AppHost 的 `integrations.user_choice` 借用用户选择
和 transcript 恢复。删除两条旧 Python 导入，保留 `coding.user_choice/v1`
结果标签与原日志标识。旧版定向组 45 项通过、1 项跳过；新版 44 项通过、
1 项跳过，另外 1 项 GUI 首回复等待在 5 秒到时。该节点在两版串行单测均通过。

Windows Worker 崩溃恢复、清理审阅、租约修复和原生结清四组旧导入退出。
现有原生测试直接调用 Harness `package_product._coding_windows_worker_retirement`，
覆盖的锁顺序、恢复和日志格式沿用原生产实现。现有本地定向组 13 项通过。
退役路径也撤销了对应的 Python pickle 模块身份。Windows 原生证据由现有远端
Quality 验证 `f42e0863a`，这部分尚未计入已合并交付。

相对 `aa7b23846`，Coding 减少 14 行、AppHost 减少 6 行、Harness 减少
14 行，生产源码净减 34 行，移除的代码均为导入和身份适配。累计相对
`a03707f53`，Coding 减少 555 行、Harness 减少 153 行、AppHost 增加 19 行、
HarnessTUI 增加 115 行，生产源码净减 574 行。候选 Coding 目录 15,597 行，
目录外归属 775 行，合计 16,372 行，距 10,000 行还有 6,372 行。

## Worker Package 专用导入门面退出

POSIX 启动门禁、恢复、opt-in、Payload 修复及 Windows Payload、恢复
清单改走已有所有者。最后一组 POSIX Payload 入口退出后，删除了 Coding 的
专用 Package 门面。旧 Python 身份保存的 pickle 随对应导入退役。
Worker 原有记录格式、执行权威及锁仍由同一 Harness 组件维护。

本地迁前、迁后相同选择分别为 POSIX 门禁各 1 项、opt-in 各 10 项、
Windows Payload 与恢复各 47 项通过。C50 精确边界检查通过。
真实 Windows 原生验证单列，ConPTY 等待会话打开曾有一次远端超时。
整个 Worker 候选相对 `92eecad7a` 减少 Coding 170 行、
Harness 91 行，生产 Python 合计净减 261 行。叠加候选归属 16,386 行。

## Worker 清理、Provisioning 和激活状态入口收敛

Linux 清理证据和 Windows Provisioning 调用直接使用原 Harness Package
Product 所有者。两平台激活状态的调用分别切换到现有 CAS 存储。
六条旧 Python 导入退出，当前六个符号已通过 pickle 往返。以旧模块身份
保存的 pickle 会受影响。Worker 状态记录、锁、回执及存储执行沿用原实现。

清理与 Provisioning 的相同定向组迁前、迁后各 3 项通过。激活状态迁后
选择 1 项通过、1 项跳过，Windows 原生验证由现有远端路线执行。
相对 `92eecad7a`，Coding 净减 33 行，Harness 净减 32 行，
生产 Python 净减 65 行。候选 Coding 归属为 16,523 行。

## 普通屏与历史屏共用动作宿主

普通屏的 `run_coding_tui` 和历史屏的 `build_coding_resume_history_screen`
均调用 HarnessTUI 的 `build_agent_screen_action_host`。HarnessTUI 从同一个
动作宿主处理附件转换、意图分派、结果呈现与可选的调试动作。Coding 提供产品
命令与调试文案。普通屏直接将 SDK 等待任务绑定到原有 HarnessTUI 屏幕生命周期，
包括当前 Session 切换、取消等待和退出清理。原 Coding 动作宿主与预热子类已删除。

历史屏从同一入口迁前、迁后各 11 项通过。动作宿主与 SDK 定向 9 项通过，
另有 4 项覆盖结构化 Research 消费者和原有架构守卫。交付复核恢复了共享普通
终端接口的原签名。修订候选的远端 HarnessTUI 组合检查通过。

相对 `5a03e14b4`，Coding 净减 60 行、HarnessTUI 增加 58 行，生产 Python
净减 2 行。两批候选叠加后的 Coding 目录为 15,781 行，另有目录外归属 775 行。
合计 16,556 行，距 10,000 行目标尚有 6,556 行。

## Managed 候选交付复核

交付复核确认 Method 选择仍由 Coding 绑定，HarnessWork 继续负责已准备
回合的 Work 投影。保留现有依赖守卫。运行作用域的日志上下文及清理报告
归 Harness Diagnostics，HarnessTUI 通过原运行配置绑定回调。
能力投影用例随生产实现切换到 HarnessTUI。CLI 生命周期守卫检查原
Harness 宿主实际交给应用工厂的生命周期。

最终候选相对 `a03707f53` 的生产 Python 变化为 Coding −311 行、
Harness −48 行、AppHost +25 行、HarnessTUI +57 行，系统合计 −277 行。
Coding 目录内 15,841 行，加目录外归属 775 行，共 16,616 行，距目标
还差 6,616 行。以下各分片记录保留当时的候选统计。

## Managed 启动、Plugin 修复提示、Worker 旧入口与终端候选

以已合并的 `a03707f53` 为批次基线。原 Coding Managed 入口将启动请求、
固定子进程参数和原进程清理交给 AppHost `managed`。Coding 仍提供产品标识、
工作区准入和根路径。迁前迁后定向各 26 项通过，迁后原生相关选择另有 24 项通过。
Plugin 状态和操作解释通过 Harness `plugin_management` 共用按操作者选择修复
提示的规则。迁前迁后定向各 20 项通过。

Worker Resume 结清、POSIX opt-in 和 Windows 清理的六条旧导入路径退役。
生产调用者已走原有 owner，存量 Worker 日志及其读写未变。Worker 工作树原组
46 项通过，迁后同组加延迟导入共 63 项通过，两轮均有
63 项平台或宿主跳过、1 项按标记排除。另一次迁后 Resume、清理、延迟入口和
C51 原架构契约共 39 项通过。六个旧导入均不可解析，五个被验证类型可从
当前规范模块往返序列化。曾按旧路径持久化的 Python 类型身份随路径退役。
本地完整适用检查与原生平台验证仍须分别通过后才计入交付。

普通 CLI 的终端路由使用原 Screen runtime。HarnessTUI 在同一作用域内创建剪贴板
输入路由并记录扫描与回收诊断；Coding 保留 Goal 输入政策、日志标识和呈现文案。
直接调用的历史屏由原 HarnessTUI Resume workflow 检查未选会话、解析历史目标并
创建事件源，接管从只读历史到首个输入的行动宿主和关停。当前 CLI 不经这个直接
历史屏入口。普通终端与资源基线 56 项通过，直接历史屏基线 11 项通过；
合并两个选择并加现有探针，迁后共 95 项通过。历史屏和 UI 导入边界另一次
迁后共 54 项通过。四个生产源的定向类型检查、文档和依赖事实检查均通过。

| 生产 Python 行净差 | Coding | Harness | AppHost | HarnessTUI | 系统 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Managed 启动请求与子进程 | −15 | 0 | +25 | 0 | +10 |
| Plugin 修复提示复用 | −17 | +27 | 0 | 0 | +10 |
| Worker、Plugin 旧入口及身份适配退役 | −23 | −16 | 0 | 0 | −39 |
| 终端输入资源与直接历史屏 | −85 | 0 | 0 | +64 | −21 |
| 旧 Hosted、模型选择与产品计划导入 | −5 | 0 | 0 | 0 | −5 |
| 合计（进入 CLI Method 批次前） | −145 | +11 | +25 | +64 | −45 |

五个仅在文档中仍指向旧扁平路径的导入已退役；实际导入确认新路径可用。
Calculator、Repository Goal、Method 共 68 项原入口回归通过。尝试在 AppHost
统一两种 Goal 的启动装配时，原 AppHost 已持有预算、发布和清理，新方案只增加
37 行接线并引入额外提示词类型合同。该试装已完整回退，记录为候选筛选而非迁移量。

候选 Coding 目录 16,007 行，加目录外 Coding 归属 775 行，共 16,782 行。
距 10,000 行尚有 6,782 行。P1–P4 整体验收仍未完成。

## CLI Method 选择、回合准备与 Work 投影

实际 Coding CLI 入口以现有 Method domain profile 绑定
`harnesswork.cli.prepare_work_cli_session_input`。HarnessWork 沿用 Method
的 loader 和策略优先级，读取显式选择或设置、运行回合准备，再把同一批
回合投影到 CLI 与 Session Work。Coding 的 `_prepare_coding_host_input`
执行体退出，保留产品 Profile、错误文案和 Method 目录展示。迁前迁后同组
各 51 项通过，两端定向类型检查通过；前批 SDK 与延迟导入共 31 项通过。

本片 Coding −22、HarnessWork +14，生产 Python 系统 −8。
累计相对 `a03707f53` 的候选 Coding −167，生产 Python 系统 −53。
候选 Coding 归属 16,760 行，距 10,000 行尚有 6,760 行。

## Session 启动与 SDK 使用同一工作区服务审计

普通 Session 启动配置与 Coding SDK 的手动审计都调用原 Harness Session
`cwd_audit`。Harness 负责把设置目录和资源包解析为同一套路径输入，
再调用原校验，启动链继续由原端口记录诊断。Coding 保留 SDK 签名。
迁前、迁后同组各 15 项通过，Harness 两个生产源定向类型检查通过。
前一片 CLI 冷启动及架构定向共 34 项通过。

本片 Coding −7、Harness +11、生产 Python 净增 4 行。
累计候选较 `a03707f53` 的 Coding 减少 174 行，生产 Python 净减 49 行。
候选归属 16,753 行，距 10,000 行尚有 6,753 行。

## CLI 应用生命周期直接绑定

Coding CLI 直接配置标准 Harness CLI 应用工厂，原 Harness 宿主将同一个
生命周期与调用端口交给工厂，供普通和首屏入口共同使用。Coding 的
`build_application` 转发闭包退出。冷启动单次交接及两个宿主架构守卫
共 3 项通过，CLI 生产源定向类型检查通过。

本片 Coding 与生产 Python 系统各净减 10 行。累计候选较主线 Coding
减少 184 行，生产 Python 净减 59 行。候选归属 16,743 行，距目标
尚有 6,743 行。

## Windows Worker 审阅和退役旧路径退出

Windows Worker 的完整、未启动、崩溃阶段审阅和退役均直接使用原 Harness
Package Product owner。五组历史模块的组件名与扁平名共十条路径退役。
原操作、日志、路径检查和磁盘记录仍由同一组件执行。旧 Python 模块路径下的
pickle 身份随入口退役；现行五个类型的 pickle 往返已验证。五份固定观察
解压后逐字节对照，差异仅为 Python 类型的模块名。

原入口对照组 82 项通过、50 项跳过。迁后同组加原有冻结探针，共
619 项通过、50 项跳过。本地复核包含模拟 Windows 文件与失败恢复，
Windows 原生平台结果仍待交付时验证。

本片 Coding −61、Harness −25，生产 Python 系统净减 86 行。
累计候选较 `a03707f53` 的 Coding 减少 245 行，生产 Python 净减
145 行。候选归属 16,682 行，距 10,000 行尚有 6,682 行。

## Worker 查询与 Windows 日志入口收敛

Linux 查询使用当前 Worker Session composition 和 Harness 的 operator query。
Windows opt-in 和 receipt 使用现有 Worker History 日志与 Package Product 权威。
四组组件和扁平旧路径共八条已退役，原工作流及持久记录格式继续使用现行实现。
已验证四个当前类型的 pickle 往返；以退役模块名保存的 pickle 不在该验证范围。

本片 Coding −25、Harness −24，生产 Python 系统净减 49 行。
累计候选较 `a03707f53` 的 Coding 减少 270 行，生产 Python 净减
194 行。候选归属 16,657 行，距 10,000 行尚有 6,657 行。

## POSIX Worker 注册态审阅、无效果恢复与 payload 修复旧入口退出

生产执行和持久记录使用原 Harness Package Product 的 Linux Worker 恢复 owner。
组件名与扁平名共四条旧路径退役，十个现行类型或函数的 pickle 往返验证通过。
旧模块名下的 pickle 随路径退役；磁盘日志、审批门槛和操作体没有改动。

四个固定探针迁前、迁后均为 215 项通过、89 项失败，失败节点集合全等。
逐节点捕获的 247 份共享观察完全一致。另一个 API 反射用例在基线因旧模块
没有 `__all__` 中止；迁后按原冻结清单检查，仍与冻结期望有差异。哈希
夹具未重录。三项需要宿主的原生 Linux 验收在这次本地选择中均跳过。

本片 Coding −29、Harness −18、生产 Python 净减 47 行。累计候选较
`a03707f53` 的 Coding 减少 299 行，生产 Python 净减 241 行。
候选归属 16,628 行，距 10,000 行尚有 6,628 行。

## first-B 快照与旧 Skill 准入的历史导入退役

first-B 快照与旧 Skill 集合准入继续使用原 Package Product owner。
测试改为从现行 Product runtime 取得 bootstrap 与 cutover，并直接调用
Harness 的准入操作。两个组件路径与对应扁平路径已退役。三个现行 Python
身份通过 pickle 往返，旧路径保存的 pickle 会受影响。磁盘记录和
切换命令沿用原合同。迁后全部改动的测试模块收集了 712 项，
另有 1 项按标记排除。

本片 Coding −33、Harness −13，生产 Python 净减 46 行。累计较
`a03707f53` 的候选 Coding 减少 332 行，生产 Python 净减 287 行。
候选归属 16,595 行，距 10,000 行尚有 6,595 行。

## Windows Worker orphan 审阅旧入口退役

审阅记录类型从现有 Harness Package Product inventory 导入；两处原生测试
替身也切到实际读取 Windows Job 状态的恢复 owner。两条旧导入已退出，
当前类型的 pickle 往返通过。旧模块名下的 pickle 随路径退役。
相同定向组迁前、迁后各 60 项通过，原生 Windows 仍待验证。

本片 Coding −9、Harness −5，生产 Python 净减 14 行。累计候选较
`a03707f53` 的 Coding 减少 341 行，生产 Python 净减 301 行。
候选归属 16,586 行，距 10,000 行尚有 6,586 行。

## Hosted Goal、命令宿主与 Worker 查询交付候选

本轮以合并后的 `463c571b4` 为批次基线。已推送候选 `ffe5e82e2`
在 Coding 目录内有 16,152 行，目录外 Coding 归属仍计 775 行，合计
16,927 行。较批次基线减少 343 行，较固定基线 `5d88cb405` 减少
42,540 行，距 10,000 行剩 6,927 行。全系统生产 Python 净减 156 行。
以下数字是各生产包的物理行净差，含生产入口接线和兼容声明。

| 链路 | Coding | Harness | AppHost | HarnessWork | HarnessTUI | 系统 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 首轮合流 `d1afee531` | −113 | +32 | +18 | +13 | 0 | −50 |
| Hosted Goal 配额、策略与投影 `0922f9cc5` | −10 | 0 | +27 | 0 | 0 | +17 |
| CLI 冷分流到终端首帧 `067314e76` | −53 | +21 | 0 | 0 | +1 | −31 |
| LSP 会话命令 `eda98c917` | −46 | +55 | 0 | 0 | 0 | +9 |
| Workspace 和 LSP 独立 CLI `b4d56cc3f` | −38 | +12 | 0 | 0 | 0 | −26 |
| Worker 查询与 Session 准备 `dfdf7dcc9` | −8 | +6 | 0 | 0 | 0 | −2 |
| Multiagent 与 Workflow CLI `d252c99a1` | −75 | +2 | 0 | 0 | 0 | −73 |
| 合计 | −343 | +128 | +45 | +13 | +1 | −156 |

- 首轮合流把 Arch 检查与 Provider 解码、Plugin 前置扫描和终端状态、
  Workspace 工具构造与注册、Repository Goal 冷读关停分别交给原组件。
  旧的重复前置扫描和导出适配已退出。定向 53 项通过，
  [独立 Quality](https://github.com/zhnt/loushang/actions/runs/48499250453)
  通过的范围为 `d1afee531`。
- Hosted Goal 从原公开入口进入 AppHost。AppHost 负责以产品输入建立
  用量配额和工具策略、暂存 Goal 和独立评审，并负责私有投影与结清。
  Coding 保留配置类型、可见步骤、评审选择和公开入口。迁前、迁后同组
  各 20 项通过，定向架构 19 项通过。另有 7 项真实入口通过，覆盖工具、
  验证、评审、失败重试、记录不可用和租约撤销。
- 原 CLI 入口从 Harness 做冷 AppHost 分流，HarnessTUI 从产品工厂建立
  首帧。普通、冷启动两路共用已有应用绑定。迁前、迁后各 99 项通过，
  另有 3 项冷加载边界通过。Workspace 和 LSP 的独立命令把原 CLI 解析和
  运行绑定到现有组件，沿用原命令文本、工具参数和退出码，迁前 10 项、
  迁后加架构共 13 项通过。
- `/lsp` 对原 Session 的状态读取和显式停止均走 Harness。Coding 保留
  原命令名和禁用文案。迁前与迁后各 13 项通过，含 Plugin 注册、退役、
  恢复和持有原资源重试。迁前、迁后各使用其工作树的 editable 安装。
- Worker 查询与 Session 准备以同一个 Harness 工厂绑定原权限与准备。
  准确候选上的查询持有和释放测试通过。独立
  [Quality](https://github.com/zhnt/loushang/actions/runs/48498173283)
  覆盖原提交 `dfdf7dcc9`。
- Multiagent 的模型选用、会话创建和失败释放在 Harness CLI 执行，
  Coding 提供角色、提示及产品构造输入。Workflow 直接绑定 Scenario CLI。
  迁前、迁后各 18 项通过，另有 2 项 `--prompt-steps` 生产分流和定向
  类型检查通过。

组合候选的上一轮 AppHost 回归发现精确导入守卫缺少 `_HostedGoalSetup`
一条边，`ffe5e82e2` 更新原守卫。原失败检查与 Collaboration 归属检查
复跑通过。整批 [Quality 复验](https://github.com/zhnt/loushang/actions/runs/48506597858)
仍在运行，P1–P4 的整项验收未完成。

## Repository Goal 托管装配与历史证据

以合并后的 `463c571b4` 为批次基线。原 Hosted 入口保留任务准入、产品
Goal 类型、评审策略和公开投影。AppHost 的 `_HostedScopedGoalExecution`
从这些输入构造待挂载的 Goal 和评审绑定，随后沿同一执行守卫、原 Session
和结清路径运行。独立的 Repository Goal 冷读仍从原入口打开原记录，Reader
的打开、关闭及保留原 Owner 供重试由 HarnessWork Planning 一处负责。
规划重放复用原 Work 投影、失败识别及评审证据校验。

提交 `2da4f0ce4` 使 Coding 净减 22 行、HarnessWork 增 13 行、
AppHost 增 18 行，生产 Python 净增 9 行。候选 Coding 归属 17,248 行。
冻结 Goal 契约与定向架构检查 12 项通过。

提交 `bbd4dba67` 退役两条无调用方的 Plugin CLI 和 Windows Worker
provisioning 旧导入。检查了仓库源码、文档和冻结记录，并确认原 owner 的
规范导入正常。本批候选 Coding 归属降至 17,246 行，生产 Python 净增 7 行。

冷读保留原 Reader 并重试关闭的测试与规划重放检查共 3 项通过，
迁移涉及的 4 个源文件定向类型检查通过。独立 main 的原生产入口
捕获到完整 verifier stderr，确认受保护测试子进程触发任务原有的
20 秒时限。同配置候选捕获到同样的超时与退出码。候选关闭第三方 pytest
插件自动加载时，同一用例在原时限内通过。这个诊断配置与 PR 检查分别记录。

## Transcript 摘要文件证据与 Resource Catalog 准入

提交 `c84fe65dc`、`3a408f67b` 将工作区文件证据配置交给 Harness Transcript。
Compaction 和 Branch 从原入口复用同一个共享运行时。原提示词、Profile、
工具动作和输出字段沿用，Coding 保留原导出。

提交 `48cb24453` 让 Harness Catalog 校验来源策略记录。Coding 保留三个
准入 Profile 和类型身份。已核对构造签名、字段、序列化往返与错误文本。
本轮 Coding 净减 47 行，Harness 增 50 行，生产 Python 净增 3 行。
候选 Coding 归属 17,270 行，较已合并 main 减 517 行，较基线减 42,197 行。

## CLI Session host 接线与旧模块路径

提交 `757f3ced7`、`67e92782b`、`5d3653274` 让现有 Harness Agent CLI host
在预检通过后接好应用、终端流、会话 runner 和预备界面。Coding 提供
命令、Method 和产品输入。保留原 `--version` 冷启动和中断路径，定向
会话 host、架构和冷加载检查共 17 项通过。
另有 42 项接线与恢复检查、55 项 CLI 路线和定向 mypy 通过。较广的迁前
CLI 回归 300 项通过，3 个冷导入子进程触发既有 60 秒时限。

提交 `8ba8c515a` 删除 17 条无仓库调用方、文档和冻结记录引用的扁平导入，
并逐项核对规范路径可解析。相对 `da37af04a`，Coding 净减 11 行，
Harness 增 34 行，全系统生产 Python 增 23 行。候选 Coding 归属
17,317 行，较已合并 `c866a3d64` 减 470 行，距 10,000 行还差 7,317 行。

## 终端会话启动归 HarnessTUI，Hosted 旧导入退役

提交 `5e302f1d4` 让 Coding CLI 的现有 `run_coding_tui` 入口直连
HarnessTUI 的 Agent 会话应用。共享组件选择屏幕或纯文本，调用原会话
准备和运行机制，并沿用 Continuity 和 Approval 清理。Coding 提供主题、
命令、界面配置和纯文本呈现工厂。Coding 减 55 行，HarnessTUI 增 71 行，
生产 Python 净增 16 行。迁前迁后同组 40 项通过，扩展至外部 Wheel 场景
共 46 项通过，覆盖主题切换、会话恢复、审批拒绝和失败清理。既有架构检查
2 项通过，定向 mypy 通过。

提交 `e799770b2` 退役无仓库调用方和格式引用的 11 条 Hosted 扁平导入。
逐条核对原路由已退出，规范组件路径可解析。仍由文档或冻结身份使用的
Hosted 别名继续保留。Coding 和生产 Python 各再减 11 行。
既有 Hosted 启动、执行、服务及 SDK 惰性导入共 50 项通过。
候选目录内 16,553 行，加目录外归属 775 行共 17,328 行，较已合并
`c866a3d64` 减 459 行，较固定基线 `5d88cb405` 减 42,139 行。

## Harness Session 接管应用运行时的构造和释放

提交 `a43b45861`、`95a309daa` 将 Coding 会话运行时的依赖初始化和释放入口
归入 Harness Session。Coding 提供产品选择、Transcript 类型、恢复计划槽位和
Continuity 关闭绑定。生产入口保留 `AgentSessionRuntime`，构造与释放由 Harness
执行。Coding 净减 39 行，Harness 净增 18 行，生产 Python 净减 21 行。
候选 Coding 归属 17,394 行。迁前迁后同组各 5 项通过，覆盖会话创建、
切换、释放与 bootstrap，既有归属检查和定向 mypy 通过。

## 前台 Mux 原生接管入口退出测试适配

提交 `1dcd962b0` 删除仅测试使用的 Coding 命名 Mux 子类。前台启动
与测试统一使用现有 AppHost provisioner，保留工作区和命名 Mux 重启
记录。Coding 与生产 Python 均净减 10 行。候选 Coding 归属 17,433 行。
候选 8 项通过。迁前 7 项通过，一项重启用例的子进程收到 SIGTERM
后以 -15 退出。生产启动和信号处理路径在这次变更中沿用。

## Coding Session 和包清单共用 Harness 默认库存

提交 `6dabf2751` 移除不影响库存的 Coding profile 转发和测试专用列表
入口。生产 `AgentSession` 使用原 `PackageCatalogBuilder` 默认摘要。
过滤、已安装状态、清单错误和版本冲突仍由既有目录与投影组件处理。
Coding 与全系统生产 Python 均净减 36 行，Harness 无增量。
候选 Coding 归属 17,443 行。独立 main 的生产 Session 与目录投影
13 项通过，迁后同组及架构共 14 项通过。

## 已选 Package revision 只走 Store 捕获组件

提交 `d8fb0d29c` 删除无生产调用的两个 Coding revision 开启入口
及空句柄子类。Plugin 启动将产品批准、Wheel 和资源选用规则交给现有
Harness `ProductSelectedRevisions`，由其捕获、重检、关闭。
Coding 减 59 行，Harness 无增量，生产 Python 净减 59 行。
候选 Coding 归属 17,479 行，距 10,000 行上限还有 7,479 行。
冻结探针迁前和迁后失败清单一致，共 41 项，未重录。候选新增的
28 个真实 POSIX Store 组合参数全部通过。

## Plugin RPC 的 Desired State 和 Package 修复客户端归原组件

提交 `854625183` 让 Harness 的命令客户端在各自组件绑定 workspace
工厂。RPC 仍透过现有会话 witness 校验原 workspace identity。
Coding 提供客户端工厂、actor 和策略版本。Coding 减 13 行，
Harness 增 28 行，生产 Python 净增 15 行。

提交 `a111d6389` 删除七个 Plugin 管理旧平面导入。子包入口和
CLI/TUI 命令沿用。目录替换错误使用 Harness 模块名，冻结探针保留
原拒绝顺序和清理观察。Coding 减 7 行，Harness 减 3 行。
当前候选 Coding 归属 17,538 行，较 main 减 249 行。
本地发现及冻结探针迁前 253 项通过，迁后加入支持状态共 269 项通过。
RPC 工作区替换、命令与中断恢复两侧各 5 项通过。
三处 RPC 绑定的定向 mypy 通过。

## LSP 整组旧子模块与闲置声明 Codec 退役

提交 `51ba82195`、`46ad3f077`、`88857be66` 删除 12 条旧子模块路由、
Coding 入口的重复导入和已无运行时调用者的 Codec。生产声明读取仍用
Harness 的配置 Codec，进程及会话生命周期仍由原 Workspace 组件持有。
Coding 包入口保留模型、查询、工具和项目配置导出。指向已退役子模块的
Python pickle 随旧导入退出，冻结探针仅按新限定名比较结果。

本项 Coding 减 57 行，Harness 减 48 行，生产 Python 净减 105 行。
当前候选 Coding 归属 17,558 行，距目标 7,558 行。
迁前 LSP 与进程冻结探针 41 项通过。迁后移除包初始化中的旧动态导入，
同组加 11 项真实 Session 启动用例，共 52 项通过。

## Arch 私有缓存持久化由 Harness Provider 选择

提交 `75113a1c8` 将 Windows 私有缓存写入绑定归入现有 Import Graph
Provider，继续使用 Package 的 ACL、原子替换和失败清理。Coding
提供分析配置和 Workspace 能力要求。Coding 减 4 行，Harness 增 6 行，
生产 Python 净增 2 行。候选 Coding 归属 17,615 行。

启动后的 Package 权限清单经源码重扫为 142 个位置、162 次引用。
此前旧批失败的 Worker Capability 目录与 Session Work／RPC 架构
断言各 2 项通过。Arch Provider、私有缓存流与 Package 内核边界共
29 项通过，定向类型检查通过。

## HarnessTUI 接管屏幕 Session 启动

提交 `730803de1` 将启动视图、Continuity 获取、补全回退、控制绑定和
失败清理串入原 HarnessTUI Session 绑定。Coding 提供主题、控制、
命令与展示 Profile。初次启动与替换 Session 共用补全回退。

本项 Coding 减 15 行，HarnessTUI 减 29 行，生产 Python 净减 44 行。
候选 Coding 归属 17,619 行，较合并 main 减 168 行。
迁前生产入口定向 19 项通过，迁后含导入边界共 62 项通过，
定向类型检查通过。

## AppHost 直接构造 scoped 和 managed Session 目录

提交 `3f55c8b3d` 删除两个 Coding 目录构造转发器。AppHost 直接负责
scope 校验、共享物理目录观察、Writer 准入及后续目录清理。Coding 注入
转录管理器、产品 Header 和 Goal 日志过滤。

Coding 减 35 行，AppHost 增 22 行，生产 Python 净减 13 行。
按现有目录外归属口径，候选为 17,634 行，距目标 7,634 行。
同一组 Hosted 与 Managed 目录迁前、迁后各 79 项通过，两个公开
构造器的参数签名一致，构造实现位于 AppHost。
AppHost 相关架构检查 35 项通过。额外的冻结反射探针在 main 和候选均失败，
两者的差异是目录构造方法的限定名随实现切换到 AppHost。

## Worker 历史五个旧 Coding 导入入口退役

提交 `2f0df919f` 移除 prepared cutover、opt-in、receipt、start gate
和 supervisor 的旧 Coding 模块。生产读写与恢复沿用原 Harness 历史组件。
旧 Python 导入和依赖旧模块名的 pickle 随之退役。冻结样本仍保留，
探针用 Harness 类型验证现有序列化、字段、拒绝顺序和当前 pickle 往返。

本项 Coding 减 61 行，Harness 减 48 行，生产 Python 净减 109 行，
全部来自旧路由和类型身份适配。候选相对 main 累计 Coding 减 118 行，
Harness 减 23 行，生产 Python 净减 141 行。按原目录外归属口径，
候选 Coding 归属 17,669 行，距 10,000 行上限还有 7,669 行。
迁前定向 974 项通过。迁后同组与架构约束首轮 989 项通过，
余一项的冻结准备意图缺少测试专用导入映射。补齐后全量冻结值与发布
轨迹共 947 项通过，含发布重试、中断和丢失确认。
同组历史及架构复测 990 项通过。两套更早的整条证明与注册恢复探针
在 main 和候选失败用例一致，共 88 项。冻结摘要未重录。

## SDK、CLI 和子代理共用 Harness 的 Session Runtime 构造

提交 `dcaeb40c4` 和 `3a3f19761` 将普通及委托 Runtime 的默认服务、
Invocation Profile、Worker 准入、资源借用和 Transcript 交接归入既有
Harness Session 构造组件。Coding 绑定产品选择、错误类型和依赖入口。
SDK 公开签名、SessionManager 工作目录的动态分派和错误代码沿用。

本项 Coding 减 15 行，Harness 增 12 行，生产 Python 净减 3 行。
叠加下方 Continuity 后，相对 main 的 Coding 减量为 57 行，Harness
增 25 行，全系统净减 32 行。Coding 目录内剩 16,955 行，按现有目录外
归属 775 行合计为 17,730 行，距 10,000 行上限还有 7,730 行。

Ruff 和定向 mypy 已通过。迁前与迁后相同的 13 项定向检查各通过
12 项，剩余同一项均在 `/tmp` 追加 Package 日志时遇到磁盘配额。
使用工作区临时目录汇总的复测有 12 项通过，剩余一项触发目录安全校验。
将该项切换到磁盘 `/var/tmp` 独立复测通过，覆盖真实 Session 创建、
全局和旧来源发现、以及恢复。整批与原生验证待完成。

## CLI 与 TUI 的 Continuity 启动和重试共用 Harness 绑定

合并基线为 `c866a3d64`。提交 `782316aec` 让 CLI、TUI 和显式
重试直接调用原 Harness Session Plugin 生命周期组件。既有组件继续
持有配置读取、批准、发布及失败清理。提交 `d6871735a` 将原流程并入
该绑定，删除中间转发。Coding 提供产品政策、工作区类型及安装证据
解析，公开调用参数沿用。

Coding 目录减 42 行至 16,970，Harness 增 13 行，全系统生产 Python
净减 29 行。目录外已有 Coding 归属沿用 775 行，当前归属 17,745 行。
这部分减量来自两条转发路径和装配成本，未发现第二份生命周期实现。
迁前 40 项通过，迁后含 CLI 和 TUI 扩展入口共 43 项通过。合并原流程
后，Continuity 与两组架构回归共 53 项通过，定向 mypy 通过。

## Goal 冷读直连 HarnessWork 并修复交付文档（2026-12-10）

提交 `56ca35121` 将独立 Goal、当前 Session 和仓库 Goal 的冷读
共用入口直连既有 HarnessWork 组装。Coding 保留结果类型、视图字段和
公开参数。原日志、Work 记录和只读清理按原组件运行。
Coding 与系统各减 2 行，Harness 无增量。Coding 目录内 17,013 行，
归属合计 17,788 行，较固定基线减少 41,679 行，距目标 7,788 行。

首次迁前测试在工作区祖先权限校验拒绝公开会话，改用独立磁盘临时祖先后，
同组迁前与迁后各 9 项通过，覆盖冷读、清理债务及当前 Session 的历史。
提交 `2385b979d` 修复 12 处由候选迁移造成的失效源码链接。
文档、生成依赖图和 152 项 CI 自测均通过。变更检查的默认 GUI 全组
172 通过、14 失败。GUI 源码与 `origin/main` 一致，本地改用 60 秒
时限、单 worker 运行同一 Vitest 清单，24 文件 186 项全通过。
其余本地适用检查及原生验收尚待完成。

随后 AI 检查 946 项通过，覆盖率门槛通过。提交 `606b3490d` 修正两处
Continuity 测试导入排序，Harness lint 和 1,087 个源码文件的 mypy 均通过。
Coding 整包首轮使用的共享虚拟环境指向另一棵工作树，Arch 激活在候选和
`main` 都被已安装发行包来源校验拒绝。用当前候选自己的 editable 安装
并移走旧构建留下的重复发行包元数据后，发行证据解析及 Arch／LSP 定向
复测 5 项通过。Coding、Harness 整包改用这一环境复跑，结果待收取。

## Plugin RPC 由 Harness 直接构造会话作用域（2026-12-10）

提交 `60d9610bd` 将 CLI 的 JSONL RPC 插件入口直接接到现有
Harness 工作区作用域。读取、预览、解释、Desired State 和 Package
修复共用原会话工作区见证。Coding 保留产品客户工厂及权限标识，
原内部 Scope 子类退出，测试从同一工厂走生产绑定。

Coding 目录与全系统生产 Python 各减 15 行，Harness 无生产增量。
Coding 目录内 17,015 行，含目录外 775 行，归属 17,790 行。
较固定基线减少 41,677 行，距 10,000 行目标还有 7,790 行。

迁前同组 14 项通过。迁后扩展至 JSONL RPC 全组后 48 项通过，覆盖
工作区替换、写命令及失败后恢复。Ruff 与定向 mypy 通过。
候选仍需整批交付及原生验证。

## Plugin 预览、支持与操作解释共用工作区读客户端（2026-12-10）

提交 `4e6042d84` 将预览方法和支持状态的工作区守卫及证据读取
收归原 Harness 读客户端。SDK、CLI 和 RPC 沿同一已准入工作区绑定
预览及操作解释。两条旧直接查询绑定删除，SDK 公开调用参数及默认组合
继续可用。方法内省显示 Harness 的实现，产品默认值由 Coding 绑定。

Coding 减 57 行，Harness 增 14 行，生产 Python 净减 43 行。
Coding 目录 17,030 行，另计目录外归属 775 行，合计 17,805 行。
较固定基线减少 41,662 行，距 10,000 行目标还有 7,805 行。

迁前 SDK、RPC 和本地发现 19 项通过。迁后包含原组及扩展的预览、
解释和工作区替换故障回归，共 31 项通过。Ruff 与定向 mypy 通过。
候选仍需整批交付及原生验证。

## Hosted 前台与连续性直接使用 AppHost 构造（2026-12-10）

提交 `9c9d9b44c` 删除 Coding 的前台工厂、Session 解析器与连续性
Attempt 构造转发。AppHost 执行原准入、Session 配置、所有权登记和
清理，Coding 子类保留产品选择、错误语义与原可调用参数及默认值。
继承的构造器的声明注解采用 AppHost 的基础契约。

Coding 目录和系统生产 Python 各减 29 行，AppHost 净变化 0。
目录内 17,087 行，另计目录外 775 行，归属 17,862 行。较固定基线
减少 41,605 行，距 10,000 行目标还有 7,862 行。

迁前从 Method、Goal 与仓库 Goal 的生产入口复测 14 项，全部通过。
迁后包含该组并覆盖 Hosted 创建、恢复、关闭、清理及架构约束，
共 38 项通过。Ruff 与定向 mypy 通过。整批门槛与原生验证仍待完成。

## Worker 激活、启动门与监督日志旧入口退出（2026-12-10）

提交 `8156f2287` 移除四个旧 Package 门面。测试、故障探针和
历史值读取直接使用 Harness 的原激活记录、分段日志、启动门和
监督日志。原 Journal 文件格式与锁定、追加、重放流程继续沿用。
通过旧模块名引用这些类型的 Python pickle 一并退役。冻结证据仍保留，
探针按当前类型读取并验证当前 pickle 往返。

Coding 减 44 行，Harness 减 33 行，生产 Python 净减 77 行。
目录内 17,116 行，另计目录外归属 775 行，合计 17,891 行。
较固定基线减少 41,576 行，距 10,000 行还有 7,891 行。

迁前定向 22 项通过，迁后合计 985 项通过，含同组定向、冻结记录、
日志追加和两项架构文件。另直接对照历史证明操作轨迹，120 条迁前
迁后均一致，其中 44 条在迁前已偏离旧冻结摘要。未重录旧摘要。
完整 Worker 候选与原生 CLI 相关文件共收集 162 项。Windows 原生
和整批交付验证仍待完成。

## 普通与委托 CLI 共用 Harness Runtime 构造（2026-12-10）

提交 `e4cfc59c4` 让 Harness CLI 为普通与只读委托准备选项后，
直接调用同一 Runtime 构造。Runtime 使用现有委托 Profile 选择组合、
Catalog 来源及工作区写权限。普通 CLI 继续保留 Worker 选择校验、
会话发现与嵌入式 Resume 绑定。Coding 保留命令和 Profile 策略，
删除内部委托构造函数及其旧导入，公开 SDK 入口签名维持原合同。

Coding 目录减少 47 行至 17,160 行，Harness 增 8 行，生产 Python
净减 39 行。含目录外 Coding 归属 775 行，共 17,935 行。较固定
基线少 41,532 行，距 10,000 行目标还有 7,935 行。

原普通和委托专项 4 项迁前通过，涵盖同组的迁后专项共 10 项通过，
另外一项存量 Session 发现用例在迁前和迁后都被工作区祖先目录安全
校验拒绝。增加工作区上下文声明后，真实委托 CLI 的现有测试通过。
该测试覆盖命令携带显式模型、普通扩展可以加载、委托刷新后工具和
扩展仍隔离。显式模型现在由运行时构造接收。Ruff 与定向 mypy 通过。
Windows 原生和整批门槛仍待复验。

## 新建、Hosted 与 Resume 共用 Harness Session 构造入口（2026-12-10）

提交 `b0013c57c` 将原 Coding 私有构造体替换为 Harness
`PackageStartupProfile.construct_session` 的产品绑定。普通 SDK 和 CLI、
Hosted 与已准入 Resume 在此完成 Package 准入、Agent 输入组装，
再交原 `SessionStartupCustody` 准备、交付或清理。Coding 绑定产品
策略及 Catalog、LSP、Arch 和 Provider 配置。公开 SDK 入口保留原签名。
私有构造名仍可调用，运行时对象为绑定的 partial。

相对 `de1c91996`，Coding 目录减 68 行至 17,207 行，Harness 增 102 行，
生产 Python 净增 34 行。以往目录外归属 775 行继续计入，当前归属
17,982 行。这 102 行由 Harness 持有，包含通用运行参数和准入到 Catalog
的交接，产品绑定仍计在 Coding。较固定基线减少 41,485 行，距 10,000
行目标还有 7,982 行。

同一组新建、Resume、SDK 签名、Package 和 Plugin 恢复回归，迁前与
迁后均为 49 通过，一项都触发临时文件系统配额。将测试临时目录设到
磁盘后，该 Plugin 恢复用例在迁前与迁后均通过。真实 CLI 委托用例
最后的普通服务扩展标志断言，在同一磁盘条件下迁前迁后均失败。只读
委托 Profile 用例在候选单独通过。21 项现有架构检查、Ruff 和定向 mypy
通过。Windows 原生及整批回归仍待验收。

## Resume 首输入由 Harness Session Runtime 交接（2026-12-10）

提交 `e566663d8` 让原会话 Runtime 直接持有首输入候选的准入复核、
扩展 Host 交接、候选保留与失败清理。原调用可继续使用同一组关键字。
Coding 提供延迟读取的 continuation、清理异常及原交付类型。方法定义
与类型注解随执行入口移到 Harness，交付实例仍为原 Coding 类型。
原 Runtime 内仅由该入口调用的一层转接一起退出。

本批 Coding 目录减 42 行，Harness 增 40 行，生产 Python 净减 2
行。将 Harness 新增全计入目录外 Coding 归属后，目录内 17,275 行、
目录外 775 行，合计 18,050 行。较固定基线少 41,417 行，距 10,000
行还有 8,050 行。

迁前和迁后同一组 Embedded、首输入、候选交付共 85 项均通过。
扩展故障探针首轮有一项补丁仍挂在 Coding 导入别名上，改在实际
构造转换的组件注入后 37 项全部通过。Ruff 和定向 mypy 通过。
未复验 Windows 原生，未完成整批验收。

## Resume 计划和权限请求直连 Harness 原所有者（2026-12-10）

提交 `6b9481970` 使计划构建、同步读取、异步读取、源与 owner
输入核验及权限扩张请求直接使用现有 Harness 计划器和请求构造器。
Coding 保留计划类型、预算、命名空间和产品准入配置。去掉六个
转发函数，保留调用名、关键字和默认值。运行时反射显示 Harness
绑定方法及通用注解，原 Coding 函数的限定名不再是对象身份。

Coding 目录减 112 行，Harness 净变化 0，生产 Python 净减 112
行。目录内 17,317 行、目录外保守计 735 行，合计 18,052 行。
较固定基线少 41,415 行，距 10,000 行还有 8,052 行。

迁前计划、比较和调度 52 项通过。迁后含相同组、权限确认与
Writer 的 116 项通过。Ruff、三文件 mypy 和文档检查通过。
完整首输入端到端与 Windows 原生仍待复验。

## Worker POSIX 预检及 Windows 历史操作旧路径退出（2026-12-10）

提交 `910dab23d` 删除八组兼容路由定义及十五条旧导入路径。
运行及测试直接使用 Harness 的现有 POSIX 预检、GC 历史、Windows
历史源、准备、语义合并、切换记录和期满判断组件。原位移除了这些
路由的 Python 类型身份回写，其旧 pickle 路径随之退役。磁盘历史、
切换和检查点记录的编解码与操作顺序继续沿用原实现。

Coding 减 8 行，Harness 减 42 行，生产 Python 净减 50 行。目录内
17,429 行，目录外保守归属 735 行，合计 18,164 行。较固定基线少
41,303 行，距 10,000 行还有 8,164 行。

迁前定向 29 项通过，迁后扩展到 POSIX GC 与 Windows 历史合并后
46 项通过。历史源和封存探针 304 项通过，所有受影响标准测试文件
成功收集。Ruff 和旧路径缺失检查通过。Windows 原生待复验。

## 私有数据备份、归档、恢复及期满旧导入成组退出（2026-12-10）

提交 `37046330d` 删除七组门面及十四条旧导入路径，测试和探针
直连 Harness 的归档和记录定义。保留原备份、恢复、期满及事务机制。
旧 Python pickle 中引用已退役模块的身份随路径退出。冻结的磁盘记录
样本保持原内容，九项编解码契约检查通过。

Coding 减 89 行，Harness 减 36 行，生产 Python 净减 125 行。
目录内 17,437 行，目录外保守归属 735 行，合计 18,172 行，较固定
基线少 41,295 行，距 10,000 行还有 8,172 行。

迁前备份与日志定向 27 项通过。迁后扩展组 79 项通过；Windows 归档
探针改用真实所有者后，其替身污染了原记录解码，初次 12 项失败。
将故障注入限定在传入的归档投影类型后，该探针 20 项全部通过。
十四条旧路径缺失检查和 Ruff 通过。Windows 原生待复验。

## Worker 查询工具由 Harness Session 直接构造（2026-12-10）

提交 `fc741f754` 使用现有 Harness Session 查询工具类完成构造、绑定
及执行。Coding 提供工具名称、描述和查询 Profile。旧 Coding 类与
两条旧导入路径退出，工具定义与 Session 调用合同沿用。
Coding 减 24 行，Harness 增 9 行，生产 Python 净减 15 行。
保守归属为目录内 17,526 行、目录外 735 行，合计 18,261 行，
较固定基线少 41,206 行，距 10,000 行还差 8,261 行。

迁前 Worker 工具与 CLI 准入 2 项通过。迁后工具、注册准入和加载边界
定向复测 5 项通过，Ruff 和三源 mypy 通过。初次扩展发现一个仍读旧
生命周期路径的加载探针，已改验 Harness 定义和旧路径退役。另一项
冷加载超时也在同次定向复测通过。

纠正 editable 安装来源后，Plugin 组合回归为 116 通过、5 跳过、2 项
子进程握手超时，原来源错误退出。SDK、插件发现、外部依赖 Wheel
组合为 27 通过、3 失败，含 2 项 mypy 子进程超时和 1 项 transcript
目录祖先权限拒绝。Windows 原生待复验。
待交付候选 `c06f611d3` 的 GUI 源码树与 main 一致。本地以 60 秒
上限跑完整组为 185 通过、1 项托盘选择断言失败；该文件单独复跑
3 项全部通过。远端 Quality 已通过，尚未开启 PR。

## 退役 Plugin 生命周期旧导入组（2026-12-10）

提交 `839d21b4c` 删除旧 `coding.plugin_manager.lifecycle` 门面和
`coding._plugin_lifecycle` 别名。生产调用已经直连 Harness Session
Plugin Lifecycle、Package Product 布局与准入所有者。本批将测试和
子进程探针也切到这些定义。移除旧 Python 模块身份，当前三种类型的
pickle 往返通过，已有引用旧模块路径的 pickle 随旧入口退役。
事务、租约、持久文件格式与旧目录数据恢复代码沿用既有实现。

Coding 减 90 行，Harness 减 47 行，生产 Python 净减 137 行。
目录内 17,550 行，沿用目录外 726 行的保守归属账，总计 18,276 行，
较固定基线少 41,191 行，距 10,000 行还差 8,276 行。

受影响测试共收集 1,320 项，另有 24 项按原选择器排除。定向布局、
准入、登记和清理用例 7 项通过，Ruff、文档与生成依赖检查通过。
迁前和迁后组合回归均为 109 通过、9 失败、5 跳过，失败节点完全一致。
迁后失败涉及当前 worktree 的 editable 安装来源校验。Windows 原生待复验。

## CLI Channel、Prompt 和 Session Work 共用执行入口（2026-12-10）

提交 `f2b40c0c1` 切换 CLI Channel、Prompt 和普通启动的 Work 构造。
Channel 持有活动 Session 选择、协议循环和关闭，HarnessWork 持有 Work
复用、配置冲突检查和事件投影。Coding 直接绑定固定 Profile。两份旧
执行包装和私有运行时别名退出，公开调用名和历史转发路径保留。
导出的两个函数现在是偏函数，无法通过调用参数覆盖已绑定的产品
Profile，反射可观察到类型和签名来源变化。

Coding 目录减 53 行，HarnessWork 增 18 行，Channel 增 21 行，
系统生产 Python 净减 14 行。把全部接收成本暂计入 Coding 归属，
目录内为 17,640 行，目录外 726 行，归属 18,366 行。较固定基线少
41,101 行，距 10,000 行还有 8,366 行。

Channel、Work 兼容、Print、RPC 和 CLI 加载共 113 项通过，Ruff 与
四文件定向 mypy 通过。扩大 mypy 到 HarnessWork Agent Session 全文件时，
原消息序列化器的 Callable 类型存在基线不匹配，本批未修改该处。
两项借用 Goal 的迁前基线在打开 transcript 时因目录祖先权限失败，
该组未用于本批行为结论。

## Hosted stdio、可分离本地及托管启动共用 AppHost 绑定（2026-12-10）

提交 `7bd597c84` 将三个生产入口的启动准备直接接入原 AppHost
`_InstalledContinuityLaunch`。Coding 在同一处提供普通、历史只读和托管
目录配置。AppHost 负责目录选择、发现选项校验、Linux 写者判定和
创建原连续性 Attempt。Attempt 继续拥有连续性租约、发布和清理责任。
两个旧启动执行体退出，托管旧模块保留 10 行导入兼容。启动参数与默认值
继续可用，两个入口现在是绑定方法，内省显示 AppHost 方法身份和通用注解。

Coding 目录减 50 行，AppHost 增 15 行，生产 Python 净减 35 行。
保守计入接收成本后为目录内 17,693 行、目录外 687 行，归属 18,380 行。
较固定基线少 41,087 行，距 10,000 行还有 8,380 行。

迁前定向基线 23 项通过。迁后启用相同覆盖并扩到 stdio、本地 CLI 及
原生写者选择，共 34 项通过。真实创建、恢复、拒绝、关闭及清理债务
另有 6 项通过。Ruff 与 Git 差异检查通过。更广的 Managed 基线有
目录祖先权限拒绝，模型选择基线另有模型列表缺项。迁后 Managed
整组及 Windows 原生等待复验。

## Worker 候选准入与查询授权共用收据所有者（2026-12-10）

提交 `9cfa73eee` 在原 Harness Package 所有者一次绑定 Worker Provider
候选及查询授权。POSIX 与 Windows 的精确收据类型由同一个输入提供，
Coding 保留 Base 类型、查询 Profile 与 Session 入口。
旧两份装配模块及其导入退出。

Coding 减 109 行，Harness 增 50 行，全系统生产 Python 减 59 行。
将 Harness 增量全计入 Coding 归属后，目录内 17,743 行、目录外
672 行，合计 18,415 行。定向回归 110 项、Ruff 和 mypy 通过。
Windows 原生未复验。此批保留在独立后续分支。

## Worker 策略值及原生事实直连 Harness 所有者（2026-12-10）

提交 `a47940717` 将收据与 canary 读取直接接到既有 Harness 定义，
删除 Coding 策略转发及两条旧导入。历史 Python 模块身份随旧路径
退役。授权规则、记录编解码与 fingerprint 使用原实现。

Coding 目录减 44 行，Harness 减 20 行，生产 Python 净减 64 行。
在交付候选 `c06f611d3` 之上，目录内 17,852 行，计入目录外
622 行后为 18,474 行。定向回归 114 项通过，Windows 原生未复验。
本批在独立后续分支，已通过 Quality 的交付候选保持原提交。

## Worker 收据共用 Harness Transcript 发现绑定（2026-12-09）

提交 `30d017b41` 让 POSIX 和 Windows 收据都用 Harness Package 创建
原 Transcript 发现读取器。Coding 保留具体 SessionManager 类型。继续
核对原路径、GC 围栏和附着 transcript。旧发现模块及两条导入退出。

Coding 减 19 行，Harness 增 8 行，系统生产 Python 减 11 行。
保守计入 Harness 增量后，Coding 目录 17,895 行，归属 18,517 行。
Transcript 发现、收据读、Session 组合、架构和懒加载共 247 项通过。
Ruff、定向 mypy 通过，原生 Windows 未复验。

## Worker Provider 与 Session 准备共用 Harness 装配（2026-12-09）

提交 `853927a94` 让原 Worker Session 准备器直接绑定 Provider 类型，
共用同一份候选准入、普通 Session 组合和平台准备输入。Coding 保留
查询 Profile 和产品授权输入，旧 Provider Host 转发及两条导入退出。

Coding 净减 25 行，Harness 净增 2 行，系统生产 Python 净减 23 行。
保守计入 Harness 增量后，目录内 17,914 行，归属 18,528 行。
Session 组合、Provider 交接和懒加载共 71 项通过，Ruff 与定向 mypy
通过。原生 Worker 入口受既有 host-runtime 选择器排除，Windows 未复验。

## POSIX 与 Windows 私有数据接入原 Package 启动绑定（2026-12-09）

提交 `0e8c84df2` 让私有数据 CLI 和两套原生客户端复用同一 Product
bootstrap。Harness 持有工作区校验、只读和写入区分、备份、恢复和过期
操作。Windows 保留显式候选校验，POSIX CLI 保留原操作员提交路径。
两个 Coding 转发模块和相应旧导入退出。公开命令和持久格式沿用。

Coding 减 104 行，Harness 增 34 行，全系统生产 Python 净减 70 行。
保守计入 Harness 增量后，目录内 17,939 行、目录外 612 行，归属
18,551 行，距 10,000 行还差 8,551 行。

候选 47 项通过，覆盖真实 POSIX CLI 及 Windows 模拟的故障、取消和
释放顺序。首次基线有一个子进程读到编辑中的工作树，其余 29 项通过。
该用例在固定父提交重跑通过。Ruff、定向 mypy、文档与仓库依赖图
检查通过。Windows 原生未运行。本批临时基线工作树和工件已清理。

## CLI、RPC 与 TUI 共用原 Package 修复客户端（2026-12-09）

提交 `6d871cf31` 将三个生产入口切到 Harness 原 fenced 修复客户端。
Coding 提供启动配置，客户端从同一份 Product bootstrap 取得运行时版本、
协议 epoch 和应用打开器。精确操作校验、工作区围栏、失败恢复和关闭
继续由原 Package 所有者执行。两条旧 SDK 导入退出，CLI 命令与结果
字段沿用原合同。

Coding 目录减 79 行，Harness 净增 32 行，系统生产 Python 净减
47 行。将 Harness 增量全部保守计入 Coding 归属后，目录内 18,043 行，
目录外 578 行，合计 18,621 行，距 10,000 行还差 8,621 行。

基线定向 11 项通过，候选扩展为 29 项通过，另有 5 项真实更新中断
回放通过，覆盖 CLI、RPC、TUI、SDK 及启动恢复。Ruff、定向 mypy、
文档和生成依赖检查通过。Windows 原生未复验。

## Fenced Package 安装、更新和卸载共用 Harness 管理绑定（2026-12-09）

提交 `94deb0079` 将 Coding CLI 的前置准入和三组操作接到 Harness 现有
Plugin 管理绑定。CLI 命令、操作号派生、权限及恢复入口沿用原合同。
原 Coding Package CLI 装配和无生产调用的管理转发退出，两条旧管理
导入随之退役。原围栏检查函数使用实际定义模块。

Coding 生产 Python 净减 57 行，Harness 增 16 行并删 6 行旧兼容，
系统生产 Python 减 47 行。另删 3 行存根。目录内 18,122 行，保守计入
Harness 本次新增产品绑定 16 行后，目录外计 546 行，归属 18,668 行。

基线 7 项通过，候选 26 项通过，涵盖真实安装、更新、卸载、清单和
SDK 工作区替换拒绝。另有 6 项更新与卸载中断恢复通过。Ruff、定向
mypy、文档和仓库依赖图检查通过。未运行 Windows 原生或整批回归。

## 公开 Package 切换与回放共用 Harness 绑定（2026-12-09）

代码提交 `4d6932bb9`、`2ec847836`。公开切换仍沿原命令和输出运行。
Harness CLI 自行从传入的 Product bootstrap 和设置入口装配审查、安装、
采纳和回放。一次调用中的采纳和中断恢复使用同一个 Harness 回放对象。
退役两组历史安装和采纳导入及原对象的历史模块身份。持久记录、锁与事务
由原所有者读取和结清。

Coding 目录减 48 行，Harness 增 9 行并删除 12 行历史兼容，生产
Python 净减 51 行。保守计入新增的 9 行产品装配，Coding 目录内
18,179 行，目录外 530 行，归属合计 18,709 行。

隔离环境基线和候选各 9 项通过，覆盖公开命令拒绝、旧本地审查和中断
重放。另有公开重复切换、只读备份及懒加载共 19 项通过。较早两次验证
被系统临时文件配额中断。Ruff、定向 mypy 和文档检查通过。未运行
Windows 原生。临时基线工作树和隔离安装已清理。

已建立围栏的工作区由原 fenced Session 所有者打开。未切换且仍依赖旧
存储的工作区，以及 native Product Session 受限的平台，仍可进入旧
启动分支。下一批的旧物化与发布退出需覆盖这两个生产条件。

## Package 五组旧 Wheel 来源导入退出（2026-12-09）

提交 `1308598cc` 退役 Data、Dependency、Worker Wheel 和旧本地来源的
五组导入映射。生产路径继续使用原 Harness Package 来源所有者，测试
直接调用该所有者。五组类型使用实际定义模块。持久记录、轮包和公开切换
命令仍按原合同处理。

Coding 减 42 行、Harness 减 32 行、系统生产 Python 减 74 行。
Coding 目录内 18,227 行，含原目录外 521 行后为 18,748 行。
基线相同入口对照 9 项通过，候选扩展回归 116 项通过、7 项排除。
额外旧本地来源探针在隔离安装中 25 项通过。原虚拟环境中的两个
重开失败也在父提交复现。Ruff、文档与生成依赖检查通过。
Windows 原生未复验，临时基线工作树和本次隔离安装已清理。

## 本地 Plugin 发现使用原只读预览查询（2026-12-09）

提交 `aa8898f6e` 将 fenced Package 的惰性数据分类接到当前预览查询。
本地发现从同一个已绑定的读客户端取得查询，沿用预览和支持状态的工作区
校验及只读 epoch。Coding 提供数据类型及校验策略。原独立打开回调退出。

迁移前后各 79 项通过、5 项跳过。候选另有 10 项跨 CLI、RPC、TUI 与
工作区替换检查通过。Ruff 与定向 mypy 通过，原生 Windows 未复验。
Coding 减 4 行，Harness 减 9 行，系统生产 Python 减 13 行。
Coding 目录内 18,269 行，归属 18,790 行，距 10,000 行还差 8,790 行。

## Package 修复打开事务复核原工作区（2026-12-09）

提交 `3d077cfa2` 将同一工作区身份检查传给 Harness Package Product
的应用打开和状态恢复，从 CLI、RPC 和 TUI 共用的修复客户端进入。既有
打开前及打开后检查保留。未改变预览使用的独立只读路径。

11 项同组基线通过，候选加故障注入后 12 项通过。新增用例在父提交复现
工作区被替换后管理日志尾部被截断，候选返回原错误码且日志字节保持。
既有工厂失败释放、TUI/RPC 管理与只读预览同时复验。临时基线工作树已清理。

Coding 和目录外归属合计仍为 18,794 行，本批 Harness 和全系统生产
Python 各增 1 行。P1–P4 整体验收和当前批次合并仍未完成。

## Plugin RPC 与 TUI 直接打开原 fenced 命令客户端（2026-12-09）

提交 `868f05cf3` 将 Desired 命令 SDK 归入 Harness 中已有的 Coding
插件管理绑定。RPC 和 TUI 直接打开同一个 fenced 客户端，继续使用各自的
actor、policy revision、工作区见证和围栏。SDK 平面与组件路径由既有加载器
公开同一对象，保留四个导出的签名、名义归属及全部 pickle 协议。

退出 Coding 命令 SDK 文件 82 行，Coding 兼容声明增加 8 行，Harness
增加 65 行，系统生产 Python 净减 9 行。Coding 目录内 18,273 行。
沿用目录外 456 行并保守全计本批 Harness 接收的 65 行产品及兼容绑定，
Coding 归属 18,794 行，距 10,000 行还有 8,794 行。

相同定向组迁移前后各 87 项通过、5 项跳过、91 项排除。覆盖 CLI 预览与
说明、RPC 工作区更换拒绝、TUI 以及 fenced SDK 重试与拒绝。早期读端
试改出现 6 项失败，已撤回后按原组复验。Ruff、旧路径对照、文档与生成
依赖检查通过。原生 Windows 未复验。

## Hosted 执行准入与发布复用 AppHost 的绑定（2026-12-09）

前台和受管入口的执行能力准入使用 AppHost 发布对象中的同一个选择器。
原 Resolver 对借用 Profile 与发布路径使用同一精确 live Session 声明检查，
并且在原租约事务内检查并发布 scoped Goal 或 Method。Coding 保留选择的
类型、入口签名及产品准入。租约关闭、Runtime 关闭与重试沿原顺序。

本地代码提交 `bbbcc0391` 与 `8f03e4abd` 合计使 Coding 减 10 行、
AppHost 增 5 行、全系统生产 Python 减 5 行。Coding 目录内 18,347 行，
另计 456 行后为 18,803 行，离 10,000 行还差 8,803 行。

隔离并核对安装来源后的定向回归通过 98 项，含受管重开、构造失败后的原
租约释放、固定 Method、交互 Goal 与 G11 架构。Ruff、定向 mypy 和生成
依赖检查通过。原生 Windows 未复验。

## 无生产调用的 Worker canary 绑定退出（2026-12-09）

提交 `4caa4406c` 退役仅由测试装配调用的旧 Worker canary 绑定。
Harness Worker 继续持有启动、清理和恢复生命周期。测试装配随原断言移至测试目录。
两个旧模块名继续解析状态类型、指纹和平台常量，未保留旧执行入口。

相对 `8ee07053d`，Coding 目录增加 14 行，Harness 生产减少 197 行，
系统生产 Python 净减 183 行。Coding 目录内 18,357 行，另计目录外 456 行，
归属共 18,813 行。此处的 183 行来自测试专用生产接线退役。

本地定向回归 117 项通过、70 项跳过、7 项按选择器排除。
两个全新进程按不同顺序导入旧模块并核对保留符号和全部 pickle 协议。
Ruff 与文档检查通过，原生 Windows 未复验。

## Package 接管旧 Hosted Worker canary 绑定（2026-12-09）

旧 Hosted Worker canary 只有测试调用。现由原 Harness Package Product
读取收据所有者处已绑定的精确 POSIX 启动门，把原请求直接交给既有 Worker
启动、回滚、恢复和关闭程序。未选 Worker 仍使用 Current。两个旧导入路径
和原符号的 pickle 试验通过，保留同一状态类型、入口和错误代码。生产架构
检查随实际所有者移动，原生平台限制继续适用。

Coding 目录净减 186 行，Harness 增 197 行，系统生产 Python 净增 11 行。
目录内 18,343 行，原目录外归属 456 行，另暂将迁出的
197 行 Coding 专用兼容绑定全数计入归属，验收保守计 18,996 行。
本段兼容绑定成本单列，不计作系统去重。最终定向回归
101 项通过、28 项跳过，Ruff、mypy、文档检查通过。Windows 原生未复验。

## Worker 平台准备由 Package 收据绑定器安装（2026-12-09）

POSIX 绑定器将刚组装的启动门、原生证据和负载程序安装到原收据所有者，
Windows 绑定器同样安装原清理证据与 Windows 准备记录。普通 Session 和
操作员查询继续使用这一对收据类型。保留 Transcript 类型、产品政策、入口、
持久记录与原生 gate 的精确类型检查。旧 Hosted Worker canary 仅找到测试
调用，独立的 AppHost canary 仍由原 AppHost 实现执行。

相对 `77318f850`，Coding 减 2 行，Harness 增 4 行，系统生产 Python
净增 2 行。基线 74 项通过、28 项跳过，候选追加 Windows 清理证据和 Linux
操作员查询验证后 79 项通过、28 项跳过。Ruff 和定向 mypy 通过。
未运行 Windows 原生验证。Coding 归属 18,985 行。

## Hosted 发布、执行租约和关闭归原 AppHost（2026-12-09）

现有 AppHost resolver 直接创建原租约所有者，并用同一对象校验受管投影、
发布历史或执行端口及关闭 Runtime。删除 Coding 空租约子类和反向加载钩子。
旧私有名指向相同 AppHost 类，执行适配器的公开签名保持。

Coding 减 18 行，AppHost 减 7 行，系统生产 Python 减 25 行。Coding
目录内 18,531 行，另计目录外 456 行，归属 18,987 行。最终架构回归 24
项通过，Ruff 与 mypy 通过。最终行为定向覆盖真实发布、8 种受管投影替换拒绝，
以及关闭后重开。原虚拟环境将 editable 分发指向另一 worktree，基线和候选
都会在重开时拒绝。当前工作树离线安装后，该节点通过，保留错误脱敏和原断言。

## 原 Session 构造所有者接管已准入工作区的交付（2026-12-09）

普通新建、恢复与 Hosted 的共用构造入口将已准入记录交给 Harness
SessionStartupCustody。Harness 依原顺序准备工作区、选择启动参与者、绑定
工具和资源，交给已有构造与回滚。Catalog 的标准及禁用 Base 策略从
Package 准入记录读取。Coding 保留公开签名、领域配置及产品准入策略。

相对 `9f4ce880b`，Coding 减 6 行，Harness 增 51 行，生产净增 45 行。
Coding 目录内 18,549 行，目录外 456 行，归属 19,005 行。本次合并启动
编排入口，原构造与恢复机制已在 Harness，未发现可成块删除的第二套执行体。
固定基线定向 101 项通过，最终候选加跑 Hosted 后 132 项通过、1 项跳过。
检查覆盖 Package 路线拒绝、构造失败释放、Catalog 发布回滚、已有历史恢复
与 Hosted 关闭。Ruff 和定向 mypy 通过。

## Plugin 管理与 Package CLI 共用工作区装配（2026-12-09）

CLI、SDK、TUI 和 RPC 共用既有 Harness CLI 管理绑定。Package CLI 从同一份
绑定取得工作区布局、围栏判断和 CLI 操作身份。既有 Package Product 所有者
继续打开、恢复并释放原 epoch。保留 Coding SDK 的公开类型和入口，以及
Package CLI 运行前调度所用的布局方法。Coding 原两处装配只保留兼容导出。

Coding 减 58 行，Harness 增 61 行，系统生产 Python 增 3 行。当前 Coding
目录内 18,555 行，目录外 456 行，合计 19,011 行。基线与候选的同组回归
各 119 通过、5 跳过，其中 5 项从真实入口验证安装、更新、卸载、共享 Desired
状态、工作区替换和中断恢复。补回原布局入口后候选整组通过。Ruff、定向 mypy
和依赖图检查通过。

## Worker 历史入口直连现有所有者（2026-12-09）

Worker 激活基线、checkpoint anchor、删除账本、保留历史读取和退役预览的
五组旧导入直接解析到 Harness Worker History 原模块。原平铺和组件路径仍可
读取相同对象，原导出顺序、历史值的 nominal identity 与 pickle 保留。实际
读写、锁和退役仍由原所有者执行。源码清单删除相应的虚拟 Coding 实现项。

Coding 减 36 行、Harness 增 36 行，生产 Python 总量持平。基于候选
`7448cdaa2`，本地 Coding 归属 19,108 行。保存格式、pickle、实际读取、
退役和原架构回归共 964 项通过，另核对五组两条旧路径都返回同一 Harness 对象。
该批在独立分支，未计入已推送交付候选。

## Worker 快照、切换记录和无副作用归档直连原所有者（2026-12-09）

POSIX 五路历史快照、切换记录和无副作用归档沿原公开路径直接进入
Harness 的既有实现。归档仍沿原只读准备入口执行。保留原导出清单和
记录序列化，对架构检查列出新增的明确导入对象，原边界仍适用。

相对上段，Coding 减 39 行、Harness 增 34 行，生产净减 5 行。
累计相对交付候选，Coding 减 75 行，目录内 18,613 行，归属共
19,069 行。快照提交的组合回归通过 961 项并发现一项精确导入清单
出入。补录该对象后，整组受影响架构检查和无副作用归档共 17 项通过。

## Package 精确修复归原 fenced 应用（2026-12-09）

CLI、RPC 与 TUI 复用本地修复客户端。它固定工作区并在打开 fenced
应用前后校验身份。原应用执行精确检查、交接或重试，从自身 Product
所有者取身份；临时运行时和外层 epoch 仍按原顺序关闭。删除 Coding
同步转发和重复 Product ID，保留异步入口的原类型准入。

Coding 减 6 行、Harness 增 14 行、系统净增 8 行。Coding 目录内
18,678 行，目录外 456 行，合计 19,134 行。相同用例前后各 19 项通过，
覆盖三个入口的重试、工作区替换、工厂创建失败后的 lease 释放以及 RPC
和 TUI 错误投影。Ruff 与 mypy 通过。P1–P4 总体验收仍待完成。

## 受管与前台本地 Mux 共用 AppHost 启动所有者（2026-12-09）

受管子进程使用原 AppHost 本地启动工厂完成启动准入与构造，继续由原
bootstrap 持有输出捕获与发布。前台 Mux 的启动对象、Mux 所有权、就绪
发布和关闭归原 AppHost 本地应用组件。Coding 提供产品身份、路径和
命令工厂，原安装进程入口与 launchd 接续合同继续可用。

Coding 减 10 行、AppHost 增 6 行，生产净减 4 行。Coding 目录内
18,684 行，目录外 456 行，合计 19,140 行。原组迁移前 53 项通过、
3 项跳过。候选连同前台重启和架构检查共 72 项通过、3 项跳过。
受管 trace 测试注入点随调用切换到原共享工厂，断言保持。Ruff 和
mypy 通过。P1–P4 及原生平台总体验收仍待完成。

## 已安装 Hosted stdio 与终端启动归原 AppHost 所有者（2026-12-09）

stdio 命令直接绑定原 AppHost 继承式 stdio 启动类；该类持有运行时输入、
超时默认值、转交与关闭。Hosted TUI 同时把子进程选用、启动期限和所借用
会话的 scopes 交给原 AppHost 前台控制器。原命令名、解释器调用目标、产品
启动器和 HarnessTUI 呈现保持原合同。

相对 `4bd3d93c8`，Coding 减 36 行、AppHost 增 23 行，系统净减 13 行。
Coding 目录内 18,694 行，目录外 456 行，合计 19,150 行。
迁移前 53 项同入口回归通过，候选运行及架构对照 72 项通过，G17 的终端
类型导入沿用原呈现导出后失败项定向复测通过。实际 stdio 子进程启动、双
Writer 排斥与恢复共 5 项通过。Ruff、mypy 和仓库依赖图检查通过。
P1–P4 整体验收仍待完成。

## 删除 Arch 缓存和旧数据 Wheel 信任的兼容入口（2026-12-09）

删除两个没有生产调用方的 Coding Package 导入入口。Arch 缓存故障探针
及 Windows 测试直连现有 Harness 缓存写入者。旧数据 Wheel 信任仍由原
Harness Package 来源策略提供，删除其旧导入身份声明。持久格式无变化。

Coding 减 16 行，Harness 减 1 行，生产净减 17 行。目录内 18,730 行，
另有目录外归属 456 行，总计 19,186 行。相同定向用例前后各 18 通过、
49 个 Windows 原生跳过。仓库脚本刷新了依赖图，记录前序 Method CLI
输入切换引入的 HarnessWork 到 Method 的直接依赖。P1–P4 仍待验收。

## 已安装 Plugin 的配置 Source 投影归 Harness（2026-12-09）

Harness Plugin Management 的 configured_sources 同时持有配置读取、
Source 投影类型、settings 协议和原错误。Coding 通过同一个投影对象为
旧布局读取和已 fenced 管理入口提供配置证据，保留命令 Profile 与旧导出。
三个对象的原签名、历史模块名及 pickle 往返核对通过。

Coding 减 34 行，Harness 增 42 行，生产净增 8 行。目录内 18,746 行，
另有目录外归属 456 行，合计 19,202 行。Plugin 管理与架构对照两边各
63 通过、5 跳过；最终身份修正后直接受影响的 3 项通过。Ruff 和 mypy
通过。交付候选 758f006c3 的四个 GUI 超时定点复测为 1 通过、3 超时，
继续使用原 5 秒时限，未更改 GUI 代码或门槛。P1–P4 待完整验收。

## Workflow 执行绑定与 Hosted Work 私有导入退出（2026-12-09）

Harness Scenario CLI 自行绑定原会话 Exec Service，Coding 提供 shell 参数和
模型准备。CLI Workflow、取消、超时和 fake 路径对照前后各 8 项通过。
Hosted Method/Execution 的两个旧私有模块及平铺别名退出，探针直连 AppHost
原实现。对应的七个私有对象恢复 AppHost 模块身份，未改动持久数据格式。
Hosted 执行、Method 与边界探针共 43 项通过。

Coding 减 28 行，AppHost 减 11 行，Harness 增 4 行，生产净减 35 行。
最新 Coding 归属 19,236 行，距目标 9,236 行。交付分支 758f006c3 完整
本地检查仍停于 GUI，TypeScript 通过，Vitest 182 通过、4 个 5 秒超时。

## CLI Method 输入与 Work 投影归 HarnessWork（2026-12-09）

CLI 已通过原 HarnessWork 输入准备组件解析 Method 选项和设置，随后以
同一准备结果交给原 CLI turns 与 Session Work 投影。Coding 提供领域
turn 准备器、Method 目录入口及错误呈现。Harness CLI 的输入 turn
协议改为只读属性，与实际只读消费者及冻结 Method 记录一致。

本段 Coding 减 10 行，HarnessWork 增 29 行，Harness 增 7 行，系统
生产净增 26 行。最新归属 19,264 行，距 10,000 行目标 9,264 行。
迁移前后各 50 项通过，另有原 CLI Prompt 输入架构检查 1 项通过。
Ruff、mypy 均通过。待交付分支 758f006c3 的三个先前超时 GUI 节点在
默认 5 秒时限下单独均通过，完整门槛独立重跑。

交付复核恢复了 Method 产品策略的原边界。Coding 解析 Method 选项、设置和
领域请求；HarnessWork 继续接管已准备输入到 Session Work 的投影。
相对此前候选 Coding 增 10 行、HarnessWork 减 29 行，生产净减 19 行。
原架构断言仍禁止 Work 反向依赖 Method 产品层。

## 本地 Mux 服务命令归 AppHost（2026-12-09）

现有 AppHost 前台启动组件接管服务参数校验、日志分派、systemd
通知 socket 获取、主服务与可选 Web 前端启停以及状态呈现。Coding 保留
产品服务入口、安装版 Web 路径和日志绑定。服务进程、SQLite 锁和启停
顺序继续由原 Managed coordinator 执行。旧 Coding CLI 执行体退出。
Coding 减 42 行，AppHost 增 55 行，生产净增 13 行。目录内 18,818 行，
另有目录外归属 456 行，合计 19,274 行。

初版遗漏两个 CLI 导出，最终补齐后同一批次迁移前后各 13 项通过。
覆盖 CLI 参数与状态、Web 生命周期，以及原 Linux 进程和 systemd 通知。
Ruff 与 mypy 通过。P1–P4 总验收仍待完成。

## Worker 收据的启动门和清理绑定归 Package Product（2026-12-09）

POSIX 启动门、payload 和恢复日志绑定由原 Package Product 启动日志组件
创建。Windows 清理证据和 native preparation 复用同一个 receipt owner，
由原 Product 收据组件接线。Coding 提供各平台收据类型和 transcript 准入。
原构造签名、旧导入和 pickle 记录身份前后相同。Coding 减 21 行，
Harness 增 47 行，生产净增 26 行，Coding 归属合计 19,316 行。

收据签发顺序、Transcript 发现、Windows 收据和两条平台结清相关的离线
对照两边各 49 项通过。最终同组连同 C50 共 50 项通过，另外 C51/C54 两项
原架构检查通过。C50 旧清单同步到已实际接管的 AppHost Canary，交付分支
单独复测通过。Ruff 与 mypy 通过。Windows 原生验证和 P1–P4 完整验收待完成。

## Worker Provider 装配归 Harness Session（2026-12-09）

POSIX 和 Windows 的 Worker 会话装配与显式查询继续使用同一个
Harness Session Provider 准备和释放实现。Provider 的错误、指纹和
图发布绑定由原组件声明。Coding 提供两个具体收据所有者、Capability
authority 类型和产品候选读取函数，保留旧导入与 pickle 身份。
Coding 减 19 行，Harness 增 25 行，系统生产净增 6 行。
Coding 归属共 19,337 行，距目标 9,337 行。

切换前后各 51 项通过、7 项原主机运行时跳过；显式 Worker 路由与
C51 消费者边界共 2 项通过。Ruff、mypy 及原 Provider 类型身份通过。
原生 Worker 验收待完成。

## 普通和恢复 Worker 工厂归 Package Product（2026-12-09）

普通独立会话与恢复应用借用均使用 Harness Package Product 中的原工厂。
保持原平台工厂和会话租约判型，独立会话先释放原生绑定再关闭 Product
选用者，借用工厂只释放会话持有的绑定。Coding 保留工作区选择政策、
会话构造和两条旧导入。工厂构造参数名、旧 pickle 名称及往返检查一致；
selection 类型注解改为 Harness 所需的窄协议。

Coding 减 18 行，Harness 增 25 行，系统生产净增 7 行。兼容导入计入
Coding 成本。目录内 18,900 行，含目录外 456 行合计 19,356 行。本段
属于所有权收口，后续仍需核对 receipt、Provider 装配和结清的共同边界。

同一组 Linux 定向回归迁移前后各 72 项通过。最终候选的既有装配兼容探针、
普通启动准入和 Embedded 恢复定向回归共 92 项通过。Ruff 与 mypy 通过。
Windows 原生和 P1–P4 端到端验收仍待完成。

## Hosted 候选与原 Writer 的交接归 AppHost（2026-12-09）

普通与托管会话目录共享 AppHost 的精确候选校验和历史交接类型，历史读视图
和原 Writer 工厂由同一个候选交接持有。Coding 继续提供会话构造、选用策略
和兼容导出。删除 Coding 的历史结果查询转发，调用复用 AppHost 已有实现。
本段 Coding 生产 Python 净减 86 行，AppHost 增 96 行，生产代码净增 10 行。
目录内剩 18,918 行，目录外 Coding 归属 456 行，距 10,000 行上限 9,374 行。

迁移前后用现有冻结探针重跑 31 个观察，29 个完全一致，其余差异限于
Writer 类型注解泛化和继承方法的定义位置。已保留原类名、导入身份、参数
列表和序列化观察。历史金样与两个提交各有相同七处既有差异。广一点的
定向对照两边均复现 Managed 构造失败后重开返回 runtime_unavailable；
迁移前的独立用户选择用例超时在候选重跑中通过。生产 P1–P4 总验收仍待完成。
最终源码的目录、启动、Managed 重开和三个架构载体定向复测共 52 项通过。

已推送交付分支 611e7e49f。Canary 的三个 AppHost 静态清单精确登记原有延迟
入口，架构回归 33 项通过。该候选的 GUI 串行整批结果为 183 通过、3 个
5 秒超时。桌面载体用磁盘临时目录及命令行 60 秒时限诊断，8 项均通过；
同一临时目录恢复默认 5 秒时限后仍有 2 项超时。正式门槛未通过。

## 前台启动、Goal 生命周期和 Package 旧源文件退出（2026-12-09）

独立分支相对交付候选 `2a5162fc6` 的 Coding 生产 Python 净减 129 行，
AppHost 增 18 行，HarnessWork 增 37 行，生产代码净减 74 行。目录内剩
19,004 行，目录外归属 456 行，合计 19,460 行，距 10,000 行上限还有 9,460 行。

前台 stdio 和 TUI 的命令生命周期归既有 AppHost 入口；插件 CLI 读写分别
直连同一 Harness 工作区绑定。普通、附着及 Hosted Goal 的初始化使用同一个
HarnessWork 生命周期，冷读复用原写入配置。Windows Worker payload、provisioning
和 cleanup evidence，以及 Arch 缓存和 Wheel 信任策略的五份旧源文件退出，
保留导出和现行持久身份。

stdio、TUI、插件 CLI、Goal 冷读的前后对照分别各通过 12、35、16、15 项。
Hosted Goal 两边均为 61 通过和一项撤销路径超时；Windows Worker 的合成 I/O
及架构对照两边各 143 项通过，仍待 Windows 原生复核。缓存与 Wheel 信任的
定向验证通过 25 项。交付分支单独复测两个旧 Hosted Goal 冷读超时节点，均通过。

插件 CLI 的旧读写包装退出后，现有受影响回归 76 项通过，5 项跳过。
Continuity 和 Goal Store 的旧模块由原 SDK 加载器直接导出，前后签名、
Continuity 导出顺序和四个对象的 pickle 身份一致，定向回归 53 项通过。
交付候选的前台重启通过，三项 Harness 失败在单核串行复测中均通过。

## Hosted 启动与 Resume Writer 交付候选（2026-12-09）

已推送实现 `ef1bee7f8`，合并基准为 `f319a875a`。目录内 Python 实现 19,133 行，
目录外 Coding 归属 456 行，合计 19,589 行。相对本批基准 Coding 减 1,371 行，
Harness 增 636 行，AppHost 增 149 行，其他生产组件合计增 74 行，生产源码净减
512 行。其中 Coding 的 `_compat` 净减 186 行，属于上面的 Coding 减量。
距 10,000 行上限还有 9,589 行。

普通会话和恢复继续使用原 Transcript Writer。首输入冻结、摘要、版本校验与查询由
Harness Transcript 接管，`SessionManager.lookup_resume_input` 保留签名。Hosted
终端与 stdio 的安装入口直接使用 AppHost 命令，Coding 的旧命令包装已退出。
Managed 启动在 AppHost 的原命令实例接管输出捕获，原命令仍负责失败后的清理重试。
显式 Canary 与原 Coding 兼容导入共用 AppHost 执行函数。Linux 安装版 Web 服务管理
也由 AppHost 负责 SQLite 串行锁、子进程与启动停止顺序，Coding 提供安装路径和 CLI 呈现。

恢复 Writer 的前后定向对照各 76 项通过。终端离线回归和冻结探针 31 项通过，
stdio 12 项通过，Canary 10 项通过。Managed 实际输出捕获覆盖文本、二进制、容量
拒绝和溢出，4 项均通过。Managed 的准入与清理重试两项在 `main` 和候选均通过。
两边的执行注册表用例均在打开 Mux 成员时超时，尚未验证该用例后半段的执行和关闭。
上一批 AppHost 全量为 3,220 通过、41 失败、23 跳过。以上结果按各自的提交和
验证范围记账。最终候选仍待整批门槛、Windows 原生验证、P1–P4 验收和合并。

## 发布验证补丁：修正类型依赖与能力边界（2026-11-15）

整分支本地检查先取得GUI127、AI937及Agent167通过，Coding4240过/24原skip/76
deselect。HarnessTUI首轮1077过/1失败：原无环断言发现A199的PackageProduct→Config
和A182的PluginManagement→ResourceCatalog两条TYPE_CHECKING边。首次只修前者后，
原架构文件164过/1失败，保留第二个环的实证；未改扫描器、断言、选择器或门禁。

前者用消费owner私有7成员Settings端口替具体Manager注解，继续传原SettingsManager；
后者用2私有只读role的3属性复用原admission与PluginManagement RootSnapshot记录，
替上层Catalog输入注解。既有ResourceRootSettingsManager缺事务/path/分层读取和更新
合同，不能直接替代。无新adapter实例、状态、运行准入或IO，全部原操作体保留。
三独立实际源码视角有限接受；方法沿用clean local master
`0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`。逆AST与函数操作码核对不替代运行或全反射等价证明。
Settings私字段/生成构造和两私方法注解、Core公开投影函数一个参数的类型表达变化
如实保留；Code公开接口、原DTO与存量记录未改，不承诺任意resolved hints相同。

两源480→499（+19）、397→410（+13），合计生产+32，无Coding删行或迁移收益。
后续Harness6355过/110skip/4失败发现一处真实能力放置问题和三处陈旧事实清单。
A168完整legacy重捕获会调用RevisionStore.publish，不能进入capability-free kernel；
七函数、五预算与TypeVar整体迁到原Resources Packages的product_legacy_source_wheel，
正常绝对导入原打包器，保它的晚lstat、handle关闭和两层finally，不称纯函数。
materializer会拉入不相关网络冷依赖，source仅为locator，故采用同owner现有product_
实现格局；不建新组件/引擎，不留kernel转发壳。Code92行只改原局部import；kernel
590→375、新私实现232，净+17。私函数FQN/global归属、冷导入多一个模块，以及任意
后改kernel私packer热替换的观察差异披露；Code公开DTO/准入/签名保持。

发布修复合计生产+49，Coding0，无新增迁移收益。当前Code107998/Harness367497/
AppHost20629；2064源账本661437含31 GUI测试/support4524，生产2033源656913，15K差92998。
相对交付基线main，Coding−4141、Harness+5039、AppHost+1528、其余接收组件+262，
生产净+2688；职责收敛不冒称系统净精简。

五实际源码mypy/Ruff及包依赖文档新鲜度通过；Preview原合同/六冻结观察/真实Catalog
消费者9过；完整失败HarnessTUI重跑1078过/87deselect，原无环断言通过。原74项legacy
恢复验证全过（1490.54s），无fail/error/skip；来源与操作体证明单列，不冒称复用了旧SHA守卫。
类型解环阻断关闭。后续Source/Wheel原载体、23冻结观察、CLI/reopen联合34过；四处
Harness源契约失败所在载体重跑70过/1失败，剩余为main已有三个AppHost native IO
importer未登记。三文件及Hosting Windows Service逐字等main4de；只精确允许已被观察
的原生IO符号子集，不要求文件或符号存在。原禁发布依赖和default-dark断言不动。
Hosting原515过/56skip/2失败为文件清单陈旧；可选Windows模块仅在存在时纳入检查，
只对该完整路径放行原ACL模块。AppHost三个接收实现只从observed减去，原required
集合不增。修正后的原dark节点与两份Hosting载体13过，未新增门禁/扫描覆盖。
effect库存同扫描器事实重定为146行/163次，不冒称数学单调；四个新增提及是原factory
及类型/import引用，不是四次新发布。A204 consumer与旧/新Source sink按精确可选位置
协调，不新增required site/owner。三独立实际视角及实施owner有界接受。
AppHost3176过/23skip/1源清单失败：原可选Resume判据未含A216/A217两项控制类型；
仅该精确路径的允许集合加两精确成员，原required集合/断言不增，完整A0载体8过。
原G8/G9/G10证据各19/16/15过，原JUnit/manifest核验及已安装POSIX canary通过。
AppService98源静态检查过；与上述广组重叠路径复用，18个独有载体645过/4原skip。
原CI/Foundation/所选单元范围和两E2E smoke通过；本地原计划检查以完整广组与失败
载体重放闭合，不把首轮失败日志覆盖。重复路由保包含关系/严格收集与独有样例证据，
未改远端workflow。平台/原生项依既有Actions与暂停策略，未宣称原生Windows全绿。
复用此前Coding整组结果；unit_coding仅比同一命令多排除e2e，属已覆盖子集，不重复45分钟。
用户要求本次commit/push/PR/merge/sync local全部完成后暂停；完整P1–P4仍未完成。

## A219完整Windows payload试算：当前类型形状不采用（2026-11-15）

承接clean72af9c00f；三视角核POSIX payload789/receipt602/Windows payload498/recovery571
四源2460行池与真实上下游。POSIX物化/plan/bind、repair/storage与receipt authority已Core，
不重复迁益；Windows PE/ACL/stage IO、live-stage verifier、inventory join也已Core。

完整树外两源试型承接Windows plan58/materialize110/bind148、mint来源校验23及marker19
共358span，并纳唯一WeakKeyDictionary/Lock。Code保原DTO、精确名义/platform准入、
错误/namespace与late profile；Core直接持complete/verify/validate闭包，不将这些程序
回借Code。现58行retirement filter含四路线完成证明与实际IO，明确作为既有Product
恢复准入政策保Code，不称pure或计为已退出；它不是新materialize/bind阶段callback。

最终完整成本Code498→270（−228）、原_worker_windows_attempt1126→1577（+451），
系统+223 raw=uniform；8新Protocol、7T、17class facts/suppliers加1错误字段投影和全部
facade/registry aliases/导入已计。不是把358span当删行，亦不以无第二producer或正增长
本身否决。现有Core authority再描一层view、四参数generic profile与约18声明形成宽
适配面，未换得相称接口简化；本轮Root采纳运行/兼容两个视角整形不采建议。职责视角
支持有限old-first，真实custody/单registry收益有据；分歧保留，不写三方一致功能否决。
此判断不是永久Code领域下界，未来须从原owner更窄承接形状重新论证，不摘小叶救收益。

首不完整生成稿有缺名/重复import，已归档；首可typed稿Ruff/mypy绿仍有私marker双验证，
三源审查发现并修成唯一实际委托。两Code错误前缀改读同profile；identity helper从Core
顶层移到plan/bind局部，避免既有attempt用户新增POSIX payload闭包。局部import文本
替换曾误删缩进，构建阶段修正并保留失败件。最终两shadow项目mypy/完整Ruff通过，
有限源码检查（职责14项结构检查、运行18项逆绑定及兼容检查）通过；不冒运行或compiled行为证明。
最终候选SHA Code49949cb6/Corecf72eb04，较前sys218增加5行为局部import等完整成本。

未安装/import/运行候选，pytest0、无新probe/oracle/期待、无API/cold/原生Windows实验；
生产精简收益0，未拆marker/finally另采。2063源账本逐SHA/行保持A218，Code107998/
Harness367448/AppHost20629；账本661388含31GUI测试/support4524，生产2032源656864，
15K差92998，完整P1–P4仍partial。完整原件/两稿/失败/成本/三视角报告在树外
a219-worker-payload-receipt。按用户要求，本批记录收尾后交付已经接受的任务分支：
commit/push/PR/merge/sync local，全部完成后才暂停goal；不启动下一批，当前不提前宣称暂停。

## A218完整应用Transcript绑定归原Product owner（2026-11-15）

承接clean 08e792055，fresh fetch main仍4de7d9251且为祖先；方法仍clean local master
0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。三视角核SessionManager整783行及真实
new/open/resume/fork/replacement链：主CRUD、Resume Writer获取/投影失败/cancel custody
已由原ProductTranscriptSession、Transcript factory与Session owners执行，不重迁计益。
原97行_load_resume_writer含Code Plan/版本/历史选择政策，本批整AST保留；不重启A200/
A209高税外层回借形状，不将全文件当可删预算。

完整ApplicationSessionManager四方法（factory选择、owned rename、维护身份delete、
拒绝path-return fork）归原product_session固定私有基类。Code原local名义class以该基类
与原SessionManager继承，只绑定原两个实际factory引用；原transient/owned factory
构造和产品header/runtime/namespace/enroll配置留Code。无新factory实例、资源owner、
Task/锁/Protocol/TypeVar/callback；复用既有两个T。两个class refs替原closure refs全计。

_factory_for_persistence即使persist=False也先原application factory._accepting()；
rename直接原factory，原_owned_source内构造cls、append、取summary后才退出scope。
失败/cancel/close债仍原owner结清，不走legacy open/dispose。delete先原maintenance
identity校验再委托原factory删除，无pathname/blob fallback；path-return fork仍无条件
拒绝，继承的Session-return fork仍用原_creation_factory，不改变默认Product路径。

Code783→749（−34），Core917→969（+52），系统+18 raw=uniform；全部引用/继承/
类型/导入成本已计，属于完整职责收敛而非系统净精简。两shadow和两安装源mypy按项目
follow-imports=silent隔离cache均过，Ruff/依赖图检查过，无失败后改Product迎合测试。
旧/新同序111项全过（95原节点+16树外观察已含于111），不重复相加；原实际owned
create/restore/preview/maintenance/cleanup债、import、Resume、Product delivery/delete/
fork路径回归。16固定观察逐byte同，用controlled factory/context与原Code构造patch
核四方法全族，包含selfTask.cancel；不代真实Writer取消清理、完整error graph或native
平台证明。真实owner由另95项有限场景承载；error观察仅类型名/消息与事件顺序。

API七条有效方法记录（六公开+原私Writer）、class构造/FQN/doc、布局24/−48/16/
56/288及434组合导入名同。实际MRO保原Code constructor patch路径。私factory选择器
返回hints由具体Code类型变既有两个T，四方法origin/私MRO/两class facts代closure/
继承私注解自然演进，不宣称全部反射相等。未测pickle；API/probe未嵌同进程source/
compiled guard。Code公开__all__及显式Product reexport保；两无本地消费者的旧注解
import退出。无repository test/gate/route改动；observer88/API21行及其它树外工具另计。

2063源账本仅2变/2061同，账本661388含31 GUI测试/support4524，生产2032源656864；
Code434源107998、Harness367448、AppHost20629，C03为15源4098，15K差92998。
三独立实源视角及实施owner `/root` 作本族有界接受，未推送；整C03/P1–P4仍partial。
下一优先核C07 POSIX/Windows Worker payload、receipt与recovery输入完整族，先查既有
RecordSchema/PackageProduct owner；不把DTO/namespace/产品字段整搬或预记删行。
完整成本、旧新XML、原件/候选、冻结观察、API与三视角证据在树外a218-session-manager-ownership。

## A217两条Hosted审批展示程序去重（2026-11-15）

承接clean 9b8756250，fresh fetch main仍4de7d9251且为祖先；方法仍clean local
master0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。完整Real/Deferred binding与真实
Broker/Resolver/Session/AppService消费者经三视角源核：既有批准权威全部直接复用，
opaque interaction-ID→action展示映射不由Broker或AgentSessionApprovalRuntime代管。

原AppHost session_control新增固定同对象presentation基类，两条完整present/dismiss
程序归一。每个原binding仍持自己的唯一map；Code在原构造点分配、原reply点lookup、
原close成功末尾clear，这些薄接入未称迁出。五class profile事实与晚dispatcher getter
全计，不增加实例profile字段、Protocol/T/Task/锁/第二broker或决定存储。

Real插map后，在try内晚取dispatcher并发布，BaseException含取消回滚；Deferred原样
失败保map。dismiss保tuple快照、每项先pop再晚取dispatcher/await、首错停止、不补偿。
两reply保active优先/允许outcome与原不同短路顺序，Real经Session处理abort，Deferred
直接resolver；激活新Real仍有独立map，旧presenter可回到原Deferred map撤回，不转移。
close Task/重试、注册时点、Resume准入/epoch/effects/提交与资源关闭政策全部原AST同。

完整三源Code−58raw/−75uniform（Real696→659、Deferred711→690），AppHost700→772
加72，系统+14raw/−3uniform。17行差为旧Deferred排版差，不冒机制删行或raw系统净减。
两请求/撤回算法实际共用，接口成本相称；原已共享批准机制不重复计收益。

旧/新同序90节点均89过/1原Windows条件skip，含32树外冻结行为观察，不重复相加。
原Broker roundtrip/close、Hosted discovery/Resume/model与两架构门禁实际回归；probe用
空__new__及受控dispatcher/responder，覆盖容量、JSON、碰撞、lookup/发送错、真实
selfTask.cancel、重入dismiss、snapshot及两reply差异。取消不代表整个binding/native；
abort probe仅路由，不冒真实abort证明。32JSON逐byte同，异常仅比较类型名/消息；
freeze为assert-not-exists后write_bytes，非XB。两个record_property既有warning保留。

两class原18/22方法有效签名/默认/注解/hints/doc、空实例布局及995导入模块名清单同。
class pickle仅各phase当前roundtrip，不是旧method/instance pickle兼容证明。私MRO、
两继承方法origin/own-classdict/栈帧自然演进；Core共享RuntimeEvent cast对Real为新增
typing运算，不作逐instruction等价。API/probe自身未嵌source/compiled guard。

首直接mypy扩大检查导入依赖报256项/10文件（含本稿3个Callable绑定错误）；改为
type(self)读staticmethod class facts修正三项。并发另一mypy进程139退出无类型结论，
不推断原因；顺序隔离cache后，按项目follow-imports=silent三shadow及三安装源均过，
Ruff五文件过。没有通过新增cast/ignore/Any掩盖该错误。

A02/V1只在exact Resume既有观察减集增exact新member，原49/84assert、RHS/scanner
与其它路径逆AST同，测试净+6；单调放宽，无新gate/route/平台。observer118/API30行
另列支持成本，其它树外构建/证明工具另计。有限三实源视角接受不代全部选定CI或平台。

源码账本2063份仅3变/2060同；该继承口径包含31份GUI测试/support4524行，账本总
661370；分开后实际生产2032源656846行，不能称扣除全部GUI（GUI全体19274行）。
Coding434源108032、Harness367396、AppHost20629；C02为31源7925，15K差93032。
历史661356同样是含GUI测试的账本口径，不改写旧证据。P1–P4仍partial，完整Goal active。
后续核C03 new/resume/fork/reopen及replacement失败结清完整族，先复用现有Session/
Transcript owners，不重启A200/A209高税旧形，不把整文件行数当删行预算。
树外a217-hosted-approval-presentation保存三原件/候选/完整成本/旧新XML/冻结观察/API/
三独立设计与实源报告；本地提交交付，未推送。

## A216 deferred control完整生命周期归原AppHost（2026-11-15）

承接520ebcef5的clean树；本轮fresh fetch main仍4de7d9251且为祖先。方法为clean local
master0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。完整114行/22成员control原件及真实
binding/factory/service/execution消费者先经三视角核定，原A215五源形状不重启。

原apphost.integrations.session_control新增固定基类，原Code控制对象继承执行；delegate/
listeners/unsubscribe/closed四字段仍只在这个对象中，16个中性完整方法退出Code。
Code保构造binding、identity/settings/model五项政策成员；新增closed文本和晚CatalogError
工厂两项真实profile字段，全计且不称零新字段/零分配。身份仍晚读Code property，不复制
identity、包装第二controller、创建Task/锁/队列或移走整个Resume binding。

原ServiceAdapter的投影/异步关闭及Work观察不是直接替代，未复制或重计这些机制。
subscribe在delegate发布前，可重入activate/close，之后仍按原序写delegate/unsubscribe；
relay晚调用self.emit。emit无closed guard，快照set后逐一call/await，Exception删listener，
BaseException/真实Task.cancel外传不删。close先置closed、unsubscribe成功才清引用和set，
失败保原回调/listeners供重试；不因closed早退，不dispose delegate。abort/name/status/
thinking getter仍可在closed后查delegate，命令与setter才require-active。绑定上层原close
Task/activation/planning/source/批准与模型政策整AST未变，未顺带补旧失败回滚债务。

Code793→711（−82raw/−84uniform）、AppHost592→700（+108），系统+26raw/+24uniform；
两行格式差不作机制收益。0新Protocol/Generic、全部基类hook/构造/两profile/导入已计。
首空slots稿导致10项mypy属性写入错误，安装前归档并改普通基类，未加ignore/cast/Any；
实际Ruff及两源项目normal mypy过。普通Code实例继承单一dict/weakref，非双字典对象。

原38项107.56s、同序实际38项127.56s全过；八外部完整control观察原5s/实际16.56s逐byte
同，合46不同节点，无fail/error/skip。首probe8个async函数因无pytest-asyncio未执行，
原Model2过（重复不另计）；只改同步pytest入口→asyncio.run后8过、2原Model deselect，
未安装插件或改场景/期待。首载体/XML及空slots静态失败保留；全部固定期待XB且SHA不变。

22有效方法签名/default/注解/hints/doc、18旧class/method pickle解析、995导入名整表同；
实际24/−48/16布局、instance56/dict296同，五原dict key序列前缀同且另加两profile。
私MRO/16方法FQN/dict与weakref descriptor所属自然变；不伪装反射或承诺旧私control实例
pickle功能（旧实例无两profile）；src/tests未见该私实例持久消费者，存量记录未变。仅
实际__file__/diskSHA
守卫，无compiled guard；真实Task.cancel限listener端口，不冒完整binding/native取消证明。

A02/V1两既有门禁仅对exact hosted_resume观察集合减exact新member，合+14测试行；
原RHS/scanner/49与84个assert及其它路径/route整AST逆同，数学单调放宽、不要求新member
存在。没有新增PR gate、覆盖、平台或发现路线；外部315行observer与100行API脚本另计。

HEAD计划选docs/architecture/coding/hosting/apphost/host-runtime，本批只验所列46项与静态，
不充全部PR/原生平台通过。两份已安装源码经职责、运行、兼容三独立视角及API复核无阻断；实施owner `/root`
核终态作本族有界接受。
2063生产源仅2改/2061逐SHA/行同；Code434源108090、15K差93090，Harness367396不变，
AppHost20557；系统661356，排GUI独立4524后656832；C02为31源7983，P1–P4仍partial。
后续核C02/C03 detached Resume准备→首输入activation→binding-close完整状态与现有
Transcript/Resume/Session owners，原已共享引擎/本族不重计，不把整793行当删行预算。
树外a216-deferred-session-control保存原件/两稿/失败/46节点XML/API/八冻结观察/三视角；
设计证据同名文件碰撞已分离compatibility/runtime proof并说明重建，不伪称找回旧字节。

## A215完整捕获资源族五源试算：当前形状不采用（2026-11-15）

承接bc3006e27的clean树，fresh fetch main仍4de7d9251且为祖先；方法仍clean local master
0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。三视角已核原完整编译/捕获/Provider绑定链：
编译器、Provider resolver、批准/输入绑定、Catalog Source和A213/A214机制已有Core，
不得重迁计益。169行捕获族审查池包括Body验证、Compilation关系验证、预算读取、输入
转换及53行capture；相邻external-only输入和builtin/preview/Session实际消费者一起覆盖，
没有只摘read或53行循环。Code的根选择、信任/owner政策、名义字段和公共构造须保。

已实际生成完整五源树外原型：Records空slots body验证基类，Snapshot完整capture/read/
两种projection，Session完整编译关系验证；Code薄桥保原五/十字段、构造/错误工厂及晚读。
原早期弱capture与晚期严格ProductSelectedResourceInput时点分立；validator首匹配、
projection末项dict、external-only重复检查和budget先拒bool/越界合同保留。两projection
共用真正Input构造循环，没有全阶段IO/body回借、第二运行owner、Task或新数据副本。

完整成本Code−111（base618→512、external235→230），接收+276（Records+17/
Snapshot+147/Session+112），系统+165 raw=uniform。四个窄Protocol、一个bounded T、
所有Code getter/constructor/error适配全计；原API字段必要兼容不是独立否决理由。
首全format稿系统+178，恢复旧布局及保原操作体形式后为165；13行稿间差不计生产减量。
两新增仅注解依赖已归TYPE_CHECKING，Snapshot真实TypeVar bound仍runtime；未作cold实验。
最终五shadow项目normal mypy与Ruff过，未增加Any/cast/ignore、模块、gate或发现路线。

职责/复用与兼容两个独立视角建议整形不采，理由是四个跨模块类型/工厂桥和三个接收面
使有限关系契约更分散，276行接口/程序税未换得相称简化；不是要求第二引擎退出、不是
单因正增长或因为必须保Code字段。运行视角支持有限old-first，认为分阶段归属改善可值
必要增量；源码证明均无具体功能阻断。实施owner `/root`保留该分歧，按完整净值与依赖
简化优先接受前两项价值判断，正式不采用当前形状。不偷换为永久领域下界/单一DTO必要
条件，也不把更强Input提前调用或删兼容作为修复；新整族接缝有实证时可另核。

未安装候选、未import/运行候选、pytest0、无新probe/fixture；API布局/pickle/cold/runtime
均未实测，不称功能验证通过。独立证明为职责12/运行10/兼容18项有限源码检查，包含完整
程序逆AST、原Core声明/Code字段/签名/exports；证明器漏局部T或保留docstring的初false
已归档，修的是树外工具。静态证明与类型检查不能替代运行合同。

2063实际生产源逐SHA/行全同，新增生产收益0；Code108172/Harness367396/系统661330，
15K差93172，C01为22源12134，P1–P4仍partial。树外a215-product-compilation-binding
保存原件、完整两稿、全部成本/三源码报告/独立proof；先前A214225节点不重跑不重计。
下一完整调查转C02 deferred-control：订阅→emit→activate/handoff→委托控制→close/retry，
与实际CodingDeferredHostedSession消费者一起核；先复用原AppHost Session control owner，
Code保identity/settings/model政策，不用小字段/emit片替代完整状态寿命。

## A214 bootstrap全部共享root与preparation进度归原Construction（2026-11-15）

承接b242c6153的clean树；本轮fresh fetch main仍4de7d9251且为任务祖先，未远程发布。
方法为clean local master0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。本轮接通完整四字段
custody，包含legacy、Product base关闭/开启三路线及全部config/bind/outer失败消费者，
不把A212整个Catalog382或其余领域状态（含builtin）及adapter list称已迁出。

原Construction新增单一PreparationRootCustody，四旧闭包变量及全部引用退出；没有镜像
状态或第二清理器。原Prepared/Failure cleanup仍拥有runtime/lease/root退休，直接复用
run_cleanup_steps；Code保配置、选择、工厂/prefix/领域准备调用。根逐个发布，第二分配/
path/config失败仍能由outer找到第一根；legacy started只在原路线置位且失败不回退。
两Product先发布preparation再依次移交state/private回调，局部失败仍选已发布owner；
disabled裸顺序mask/skip与enabled预取两callback后notes/continue保持分立。outer保
retained Session早退及名义custodian优先，选择lookup与实际清理执行顺序各保原合同。

原20行无GC/可重试临时目录类整体归现有_cleanup，Code保真实晚绑定私有alias；原方法
整AST仅类名演进，未添finalizer/新flag。四字段共用一个真实holder，1T/0新Protocol；
原代码中性机制没有重计。独立全模块逆展开验证包括所有三root路线、移交和outer消费，
明确还原nonlocal、移除helper重复局部注解及交换两条无效果None赋值；不声称逐字相同。
证明器初次false源自duplicate annotation/Load-Store替换错误，修的是树外工具而非Product。

Code3626→3540（−86 raw/−84 uniform），原Construction872→987（+115），
_cleanup153→177（+24）；Harness+139，系统+53 raw/+55 uniform，含全部imports/
factory适配/字段/方法/原解释注释。2行排版差不作机制收益；属于完整职责收敛，非系统净精简。
源生成器保注释时误用修改后字节配原offset，在安装/运行前发现并改用immutable原件，
重建候选和成本；初错记录保留，没有把早期静态结果冒充错误稿通过。

原主组202过687.53s，共享Construction/边界14过4.72s。树外九观察先在真实public
create_agent_session/原nested callback/outer清理捕获，实际24过11.13s（9观察+14共享+
原GC交集1），九JSON逐byte同且原期待SHA不变。首轮9个teardown失败因探针错用close；
改dispose后8观察过、legacy计划输入提前拒绝，保两次失败XML；只修该case纯planner
名义marker后legacy+GC两过，未重录既有八期待。叶工厂/配置/manifest/编译与准备受控，
真实名义preparation.close/flags及outer执行；不充完整审批/native/Task.cancel或成功Session证明。

22原公开声明metadata、六Core dataclass布局、14旧函数/temp类/inert/method pickle兼容，
930导入模块名字同；私temp新module/qualname及新dump目标演进明确披露。仅源码diskSHA/
实际__file__断言，无compiled guard。实际三源Ruff及项目normal mypy过；额外strict泛型
基线原已有23项欠账，未用Any/ignore改public边界掩盖。没有新增/扩展gate或测试发现路线。

同一202项实际主回归全过709.59s，顺序/节点与原组完全同；与实际24交集GC1，
合计225不同节点全部通过，无fail/error/skip。原失败setup历史不改；没有重跑无关套件。
HEAD计划选择docs/architecture/coding/Harness及UI/host/native宽路线，本批只跑所列受影响
有限范围，不称全部PR/原生平台全绿。三份已安装源码与独立实际视角、API/旧观察及全帧
经实施owner `/root`核定，本批正式有界接受；完整Goal仍active，非整C01/P1–P4关闭。
2063生产源仅3改/2060逐SHA和行同；Code434源108172，15K差93172；Harness367396，
系统661330，排GUI独立4524后656806。C01为22源12134；P1–P4及完整C01仍开放。
树外a214-preparation-root-custody保原件/最终候选/成本/失败历史/九只读期待/API/三视角。
下一优先完整Product捕获资源族：正文捕获→编译关系校验→预算读取/输入转换，包含
external-only消费者；既有Provider解析/审批/绑定引擎已Core，不再造阶段回调池。
完整成本待试算，169行范围不作删行预算；不重迁Construction/Catalog/A213或既有cleanup。

## A213 两Product preparation的完整中性资源寿命归原PackageProduct（2026-11-15）

承接3a930afec的clean树，沿A211已fetch main4de7d9251祖先，不冒本轮再次fetch；方法仍
clean local master0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。细化A212判断：原Code open
只是集合/顺序政策接Core open_selected_resolution，_finalize_selection是Resume nominal
准入/政策接Core resolve_for_product；既有native/Journal/批准引擎不重计，调用IO服务
本身不等于厚阶段回调。见[完整Scope设计](key-designs/startup-session-assembly-convergence.md#31-a213两product-preparation的完整中性scope)。

完整审两public preparation143/110行及三个root入口。原selected-revision family的class-CM
直接拥有opener→第二独立capture→lineage/逐项verify→Code领域body→失败close或成功
handoff，另给只捕同runtime的晚packages recheck。Code body/nominal ctor与builtin replace
真实留with内，不回借完整bodycallback，也不称全部253领域行已迁出。Root/clock/准入
在open前保原体；opener在enter自身try外，capture/verify失败由enter自身close，body任意
BaseException由exit close，close可替换primary，成功不close。class避免generator-CM对
body StopIteration转换；capture原tuplegen的PEP479保原。recheck不持Scope/Product/
secondselected，不预绑handle/verify，保原runtime唯一freevar与每次晚读packages。

首外稿lazy ID先投影再查capture方法，三视角指出顺序风险；before-install改为items/id两口
及1个Generic T，在tuplegen内保持方法lookup→ID→max_files→max_bytes；预算每项晚读。
旧0T/系统57稿与proof归档first-id-projection-order，不冒修后身份/wholeAST。修后两shadow
54581终0，实际两源mypy silent-followimports/disallow-any-generics、Ruff/fullformat三文件
过；两个独立whole逆AST覆盖完整admission/领域体/lineage/handler，原Core与其余Code
声明、三root body不变。证明工具首次旧schema KeyError在树外修复，不当Product失败。

Code733→700（−33）、Harness428→522（+94）、系统+61，raw=uniform，无格式收益。
0新Protocol/1T、7policy fields+runtime、5个thin callables和validator兼容门面/所有imports
全计，+94含实际公共程序。两capture/close/recheck统一是中性责任改善，非系统净精简；
Source与Approval原引擎不算新增。A212九nonlocal/list与双临时root进度问题仍开放。

首次实际主组51636为128过/1原installed-second trace不符、2旧warnings/331.68s；原完整
差异因pytest截断未留，不假定其确切对象身份。单项6089为1过/3.06s，全原probe58638为
48过/7.18s，均未改期待但不足单独解释首次失败。原handle基类__del__虚调用当前close，
全局probe hook会记录外来前场景handle。控制见证62745的1诊断+原recheck共2过/3.48s：
唯一已注入closed foreign事件令55→56，其余所有字段同；这证明carrier串扰机制，不冒
首次未知diff的精确归因。probe加2行identity-current-handles guard，外来仍original_close，
只跳本case无权的trace/故障注入，当前list内全部原行为保。逆guard全旧module AST同，
fixtures/CASES/断言不改。修后同一受控见证56766为2过/7.60s且完整观察等原期待。
原主组旧129过/2旧warnings/281.41s；修正carrier范围后相同129过/2旧warnings/288.78s，
零fail/error/skip，与局部交集原recheck1，总141不同节点（129+12）。诊断节点另列不充收益。
局部12固定全场景+原recheck交集1共13，旧3.44s/实际8.83s全过、12JSON逐byte同。
含success不close/late recheck、open失败、capture/lineage/close mask、body/capture两类
StopIteration、方法/ID失败顺序、每项动态预算与末builtin ctor失败。真实2Code入口、Core
runtime.close/lineage与nominal preparation/close执行；root/open/capture/领域审批叶受控，
部分配置/编译输入用未初始化nominal marker，手动recheck/drain分列，非真实审批/Native
发布/完整Session lease/Task.cancel证明。树外375行观察另计，不进default发现或PRgate。

PLC9仅4旧assert同减精确文件/old-new validator各可选1；既有Builtin manifest2仍必需，
原required字面常量/scanner/155assert数/route保。逆投影后整旧module AST同，old A=E
必有A−C=E−C，不新增presence；duplicate/unknownscope/missingBuiltin仍拒。库存测试+34行、原probe隔离+2行，共36行。
HEAD plan-only选docs/architecture/coding/harness/host-runtime宽路线，本批只跑所列141
受影响节点/诊断/静态检查，不称所有PR或host-runtime/原生平台全绿。
API两public+三root+validator六fn签名/hints/annotation/doc/exports、六旧fn pickle identity
及两class构造/字段/slots/布局整JSON同；685冷模块名字列表同。仅实际__file__路径断言/
旧capture源diskSHA，未设percase compiled guard，不充子进程全来源或IO审计。

2063生产源仅2改/2061逐SHA/行同；Code434源108258、15K差93258，Harness367257/
AppHost20449/HarnessTUI29466/HarnessWork8332；系统661277，排GUI独立4524后656753。
当前434行与28组对齐，C01为22源12220；本批不关闭完整C01/P1–P4。下一复用已接Scope
处理双root→config/preparation→成功cleanup移交/outer失败消费的单一实际状态，包含legacy；
不重迁原open/approval引擎、不摘临时类或guard替代整族。树外a213-product-preparation保
原件/两个形状/全成本/XML/12不可覆写旧观察与三设计/源码/实际视角。

## A212 完整Product Catalog投影接缝核实（2026-11-15）

承接94704d4f9的clean树，沿A211已fetch的main4de7d9251祖先，不冒本轮再次fetch。
方法仍clean local master0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。完整核bootstrap的
_prepare_package_product_catalog_projection1469–1850共382行及两个真实Product preparation，
不是按长文件或局部except选迁移。见[接缝核实](key-designs/startup-session-assembly-convergence.md#30-a212完整product-catalog投影的前置接缝)。

现Construction已拥有runtime激活/外围结清，Catalog已拥有receipt输入后的发现、合并、
投影及后续联合发布，均不重计。剩余382把Product选择/配置/编译与临时root/preparation
寿命混合；九nonlocal及adapter list有失败前写入、外层读取/结清，不能只成功return tuple。
27freevars是耦合事实，不是领域保留成本或可删预算。逐字段作用域/读写坐标保留树外。

disabled先写selection/runtime，再external/capability准备后取receipt/新clock；enabled先
basecompile→receipt→capability准备，最终复用evaluated_at、成功投影后才发布base状态。
两个root及配置创建在inner try外；disabled裸顺序cleanup可替换primary并跳第二，enabled
run_cleanup_steps保primary/notes并继续。临时root/prep还被legacy与outer failure使用。
Code的prepare_coding_builtin_product_composition171–313与capability316–425真实执行
root/open/capture/Approval Journal/compile/close，不是纯领域投影；作为Core整阶段回调
仍回借旧effects，当前未找到满足薄领域口的完整接缝。三独立源码视角同意此处分。

本轮不造该形状原型，不摘临时目录类/guard/except代替整物，不挪A51历史成本；新完整
适配成本未知，生产与测试变更0、pytest0，源码全部2063逐SHA/行同A211。Code108291/
Harness367163/系统661216，排GUI独立4524后656692，15K差93291；P1–P4继续开放。
下一先完整核两Product preparation的原生解析/审批/close职责，以及双root→配置/prepare→
成功cleanup移交→outer消费/失败结清的一处实际custody，覆盖legacy共享字段；消除厚效果
阶段与状态副本后再做完整成本试算。不是永久判382不可迁或更改Goal完成条件。
树外a212-product-catalog-projection保整原体、27freevar/10字段读写账、现有owner及三报告。

## A211 完整managed Base／Capability装配归原PM（2026-11-15）

承接183448896的clean专用树，本轮fetch origin成功，main仍4de7d9251且为任务祖先；
控制/旧lane不改。方法复核仍clean local master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。
原208/198两程序及整Code源与A183同；A207默认CAS不是legacy migration的drop-in。
见[完整装配设计](key-designs/startup-session-assembly-convergence.md#29-a211两固定managed装配归原pm)。

原PM assembly直接拥有两完整snapshot/migration/publish/replay/revision/lease及失败交接
程序，不造Session新模块或模式框架。Base准入/环境在Code、seen迁移仍try外，fresh不多
reconcile；group每spec都reconcile。禁用Base原runtime/state关闭可在外catch再试；group
关闭当前handle后continue。lease必须local/map先持有再读；group先append包/clearcurrent
再project/binding/config，失败构造完整prefix交原nominal custodian，不提前close。
Code保领域plan/OwnerAuthority/assembly终投影（不是只有DTO）、错误内容及薄构造/贡献
绑定；source-location原严格resolve有作用，明确非pure且只fresh/unmanaged按旧点调用。
全部Code叶仍归Code；Core直接用原Resources/Materializer与原lifecycle，不重计旧机制。

三readonly角色（lease/lifecycle/spec）、四T、错误数据profile、所有imports/lazy source/
factory/facade都计。无Any/cast/ignore，无新authority/store/Task/锁；错误class仍Code，
原package_revision_ref公开入口保留，本程序改用其原Core DTO构造；privateglobal随意重绑
与额外frames不承诺。新Resources imports在函数内/TYPE_CHECKING，原PM默认入口不新增
Resources eager依赖。两原Code非import余体及全部原Core定义AST不变，两独立整逆AST核
包含全部With/Try/顺序与Code准入/spec前缀，不把406当删行预算。

首候选错误事实按同code合并，遗漏lookup ManifestError文案的binding lock；三视角发现后
独立kind修正，两消息同原code并存，未装Product/未捕获坏期待。坏稿和builder/facts保留
first-lazy-error-collision；外部生成器增加不同fact不得覆盖的断言，不入Product/gate。
首eager Core841、lazy855修前shadow检查过，不冒修后结果；修后18725三shadow终0，
实际22297三源mypy silent-followimports/disallow-any-generics亦过，Ruff/fullformat四文件过。
源码证明器首次工具自身替错prelude/漏类型反向替换曾false，修工具范围后whole AST真，
不作为Product修正。业务期待保持；源码库存的单调减集另列。

最终Base1082→977（−105）、Capability1780→1650（−130）、Core454→855（+401）；
Code−235/系统+166。统一格式Code−229/系统+172；6行原Base空白差不作机制退出。
Root按完整职责改善和适度增量准则接受有界实施，不因缺第二引擎机械否决，亦不把这批
说成系统精简。原A51/A183暂缓历史保留；这次位置、数据错误profile与接口形状不同。

原五载体旧139过/333.59s、实际同序139过/371.18s，零fail/error/skip；与局部交集原1，
总151不同节点（139+12），不计152，也不重计A51历史37场景。
局部12固定整场景+原managed禁用重叠1共13，旧3.60s/实际11.09s全过；12JSON逐byte同。
实际Code validation/errors、Core revision DTO/runtime.close与Code custodian执行，Source/
迁移/lease及domain finalizer受控；手动custodian drain明确独立于resolver，无native发布/
持久迁移/真实Session lease/Task.cancel证明。原主组另含真实legacy managed成功/更新/
并发/持久恢复，边界以实际139节点为准，不充全平台或全分支PR绿。

原PLC9只两assert同减可选集：原2Code路径+原PM路径、原2qualified+新2qualified各可选
减1；原required字面常量/scanner/其余断言/155总数/route不变。old A=E必有A−C=E−C，
没有新required存在条件，optional第2次和unknown scope仍拒；是scope reduction不扩门禁。
逆掉精确投影及optional常量后整旧module AST同。测试+34行、树外484行观察另计，无新
默认发现用例；不把外部12算现有PR覆盖增加。

两原函数signature/hints/ownannotations/doc/FQN和__all__整API JSON同，两个旧function
pickle identity同；634冷模块名字列表同，不充IO审计。
HEAD工作区plan-only选择docs/architecture/coding/harness与host-runtime宽路线，本批只跑
上述151节点和静态检查，不声称整分支全PR/host-runtime/所有平台路线已跑齐。API仅三__file__实际路径断言，旧
capture额外核三源disk SHA；无per-case compiled guard/子进程完整来源证明。生成依赖
freshness已过；所有observer期待均旧源xb捕获且不覆盖。

2063生产源仅3改/2060逐SHA与行同；Code434源108291、距15K93291，Harness367163/
AppHost20449/HarnessTUI29466/HarnessWork8332；系统661216，排GUI独立4524后656692。
434清单逐行和28组当前账同步，C01为22源12253。完整C01及P1–P4仍开放；本批不接受
保留成本下界或降低15K。树外a211-managed-assembly保三原件/候选/全部成本/XML/12冻结
观察/代码与文档三独立视角；下一按完整剩余装配/启动事务选现有owner接缝，不摘tiny guard。

## A210 完整Windows备份保留读事务归原Package Product（2026-11-15）

承接5e3df1452的clean专用任务树；沿A209已fetch的origin/main 4de7d9251祖先，
不声称本轮再次fetch。方法仍clean local master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。
当前两源逐字等A184 originals。此次按用户明确允许必要适度增长重审完整110行snapshot，
三设计视角支持完整试用；A184历史拒绝/首稿FD作用域错误保留，不重写成旧已采纳。
见[完整私有数据设计](key-designs/private-data-lifecycle-convergence.md#a210完整windows保留读事务接入)。

PackageProduct原backup family接初读权威→GC→Desired→ACL/借用FD→原Restore/Expiry
scan及finally-close→路径身份复核→Archive收据→保守status/trust→GC内摘要→末权威/DTO。
Code保原public method/两字段/三个懒导入、Installation、两个事务构造/一次原Core scan、
名字/路径/摘要五窄绑定；不是回借原110行协调体。四readonly角色、两新T及原R、tree/key/
prefix/label、全部imports/typed facade全计。既有Archive/Restore/Expiry/GC不重复计收益。

两生产源最终Code303→231（−72）、Harness103→254（+151），系统+79，raw=uniform。
同一原topology函数与Code其它三方法逐字不变；完整逆AST保所有With/Try/Finally嵌套。
初权威/GC entry不落catch，restore ctor仍在inner scan try外；只OS/ValueError保守降级，
摘要在catch后GC内，末权威在GC外，失败关闭替换原异常/不新增自动恢复或写入。
五个薄绑定只保具体名义类型和领域policy，不加新状态、存储、锁或授权。

原七载体旧91过/6.12s，实际同序91过/10.86s；原边界三载体旧71过/134.39s，实际71过/
196.18s；均零fail/error/skip。另31固定整场景观察+原projection重叠1共32，旧3.08s/实际
9.76s全过，31JSON逐byte同，总193不同节点而非194。涵盖状态/身份/暂存/重现、权威/
GC/ACL/原生打开/构造/scan/close/摘要故障及双故障替换、异常链和真实Linux FD结清。
原Key/Plan/Event/收据、canonical hash与结果DTO实际执行，Windows物理效果受控；
不充原生Windows、真实archive核验或Task.cancel证明。没有扩大平台/门禁。

首外部探针66455仅配置发现失败exit4（根目录选错，--skip-host-runtime未注册），无收集/
XML/捕获；补-c pyproject及原projection载体后复用同probe和原选择器，32正常完成。
原projection只精确迁ACL/路径身份/held身份三个实际挂点，逆还原后整module AST同，
9条assert不改；测试+4行，三原fixture SHA不变。树外429行观察、API脚本另计，不入gate。

实际mypy两源silent-followimports/disallow-any-generics、Ruff/fullformat三文件、生成依赖
freshness均过。公开ctor/四method signature+hints/两fields/ownannotations/slots/布局/
__all__整API JSON同，四旧method pickle identity同；冷加载506模块名字列表同。仅对
__file__路径作断言，没有同进程compiled guard，不把它冒为live Product可pickle或IO审计。

HEAD工作区plan-only选docs/architecture/coding/harness及host-runtime/Windows等宽路线；
本批执行上述受影响193节点与静态检查，不声称整分支全PR/原生平台检查已跑齐。

2063生产源仅2改、2061逐SHA/行同；Code434源108526、距15K93526，Harness366762，
AppHost20449/HarnessTUI29466/HarnessWork8332；系统661050，排GUI独立4524后656526。
434行逐文件当前列重核；清单汇总旧多计1116、剩余账汇总旧多计1872的滞后均纠正，
不另算生产精简。C08为31源6593。
本批是完整职责改善而非系统净减；C08其余以及完整P1–P4均开放。下一先核C01 managed
Base208+Capability198整装配与A207现有PM seam，不能照搬厚阶段callback或预报406可删。
树外a210-windows-backup-retention保原件、完整成本、31冻结旧观察、XML与三独立代码视角。

## A209 完整托管历史custody四源试算：当前形状不采用（2026-11-15）

上一轮A208为真实生产进展，本轮承接9ea66d058的clean任务树；fetch成功，origin/main仍
4de7d9251且为任务祖先。archmethod仍clean local master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。
完整三binding/source类104方法span与四catalog历史方法92span，连Code原snapshot reader一起
成四源树外原型，不只摘close或guard。见[完整历史试算](key-designs/canonical-transcript-catalog-custody-convergence.md#a209-complete-history-custody-trial-current-shape-not-adopted)。

既有AppHost catalog与Transcript源是正确owner，但现header/tail/revision API不能直接替整
snapshot。原型在Transcript固定执行fp→原只读digest loader→fp重核→同caller纯Code projection；
不把projection移loop改变settled_io取消/异常优先级，也不让Core回借原Code90行混合IO体。
AppHost承接完整transfer/preview/open/refresh/close，Code保原名义构造、历史语义与17公开
方法/属性入口。保三close区别、refresh先new后old/public preview虚调用与锁内复核；这些是
候选源码设计，不冒实际运行接受。五roles/五新T/三provenance或exact-type cast及全部typed
门面/纯factory/getter均计，不造新registry/manager或改用户历史格式。

全四源最终raw：hosted943→921（−22）、history233→235（+2）、AppHost885→1179（+294）、
Transcript101→146（+45）；Code−20/接收+339/系统+319。统一格式Code−38/系统+301。
初全format形状Code+15/系统+349；其后保51未改声明原排版，分隔空白修正保持同AST，
不计格式为机制收益。初四shadow mypy缺原self.manager_for_construction虚接口声明，补后
3615 terminal0四源silent-followimports过；首修脚本文本needle断言失败未改候选及重复静态
失败也留记录。最终Ruff四源过，不声称旧compact hosted整文件format过。

Root不采用完整形状：职责可归位，但仅20行Code减量不足以承担339行接收实现及兼容/typing
成本；其中含真实公共程序，不全是接口税，也不是因无第二引擎退出就机械拒绝。无Product源码/测试/fixture/gate更改、无pytest运行，
不做为换采用扩大实验，也不摘少数close/fence规避完整范围。旧values固定public fq/annotations，
原Code loader的真实append-after-read故障挂点若采用须精确迁位；本轮未改旧期待/载体。
三独立完整候选视角均支持不采用，四源SHA/成本独立复核一致；源码未发现新增合同阻断，
但静态原型可审查不等于用户能力/取消/元数据验证完成。candidate-responsibility-review、
candidate-runtime-review、candidate-compatibility-review与独立证明留在树外证据目录。

2063生产源逐SHA/行与A208帧全同；Code434源108598、距15K93598，Harness366611/
AppHost20449/HarnessTUI29466/HarnessWork8332；系统660971、排GUI独立4524后656447。
本轮生产精简与新增运行用例均0，完整P1–P4仍开放，不据此认定历史协议或17入口不可再缩。
证据树外a209-hosted-history-ownership。下一核C08 Windows retention完整原110程序在新
增长准则下的实际复用/全部成本；A184旧拒绝不改成旧已采纳，不机械重跑其它全部原型。

## A208 两完整reserved Tool owner适配归原Session（2026-11-15）

承接c68b98bd2的2063源clean任务起点；本轮沿前次已fetch的4de7d9251祖先，不假称再次fetch。
方法仍clean local master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。先对Code/Harness≥19行函数体
作exact AST导航，0同体组不充全局无重复；擦string/Coding类型名形状仅导航出三组，选实际
两Arch/LSP Tool owner完整3methods各64/62 span，非摘flag或字段。见[owner设计](key-designs/reserved-tool-owner-convergence.md)。

三共享固定程序归已有Session tool_owner_binding，Code保各5字段/slots/名义class、typed
bind/runtime薄入口、Domain Consumer与工具工厂。8个ClassVar事实仍Code；tool_pack为Core
固定契约，1同self writable-bound角色、0T，无额外owner实例/状态/锁/profile对象。原完整
stage/commit/rollback/dispose/receipt早已Core，本轮全文AST不动、不重计。两生产消费者真实
准入/绑定前置/capture校验重复归一，不借假想第三方或搬纯内容称迁移。

原bound guard→registration callable→flag=True→gate/binder顺序保，后续失败仍consumed。
Code纯getter在原参数点取各根family，不换type(self)/共同base；type(self)只读static error
factory，修首mypy的self-ClassVar callable绑定错误，不用cast/ignore。Core返原checkedcapture，
Code原Consumer(capture.facets).runtime晚调用；原binder仍绑定身份早快照、投影后读admission/
scope、逐tool读mode、receipt晚读contribution。同family跨scope可接，跨域family拒绝。

全成本raw=uniform：Arch150→113（−37）、LSP153→118（−35）、Core176→264（+88），
Code−72/系统+16。含8facts/typedfacades/纯getters与errorfactory/role/全部imports标注；共用
校验有真实重复退出，但仍非系统净精简。各5个私模块alias退役，Code class单份事实保；
_TOOL_NAMES实际factory/probe用继续保。私MRO/实现module/qualname/额外frames/继承ClassVar
hint视图变化披露，不承诺外部private import或任意hotswap；原ownannotations/字段则实际同。

原9载体96节点旧102.96s/实际同序96节点115.76s全过，0fail/error/skip。原固定binding/failure/
liveinput三fixture逐SHA不改，覆盖原stage失败rollback/投影先完成、dispose失败原scope重试、
活体field读取及family边界；真实Plugin/Session组合亦在原套件，不充nativeTool实际执行。
另26局部case+1原reservation重叠节点共27，旧5.74s/实际6.61s全过；26JSON逐byte同，含wrong
admission/foreignpack/gate、invalid/hashable与unhashable mode、scope、invalid port后仍可绑、
getter失败flagFalse、gate晚读失败flagTrue及capture错误。用真admission/gate+受控输入/getter，
非native故障/实际Task.cancel。主/local交集1，总122不同节点，不计123。

API四ctor（2owner/2slot）、六owner方法签名/hints、12 fields/ownannotations/slots/size-offset/
nodict/matchargs/__all__整record同；六旧methodpickle加载identity同，不充live owner可pickle。
组合冷import/metadata/pickle的441模块名列表同，非逐入口/IO审计。API每phase同进程guard
3modules/2checks，测试父guard旧/实际17/18声明程序，主各96nodes/192checks、局部各27/54，
19递归code字段不覆盖生成体/class-assignedlambda/allglobals/所有carrier/child来源。实际3源
Ruff/fullformat/mypy silent-followimports通过，不充全PR平台验证。六method回逆fact/纯callback/
capture前缀/同self alias后AST同，Code工具工厂/fields/decorators与原Core binder均同。

2063源仅3改/2060原同；Code434源108598、距15K93598，Harness366611/AppHost20449/
HarnessTUI29466/HarnessWork8332；系统660971，排GUI独立4524后656447，C13[21,5228]/
C14[13,3571]。Product test/fixture/gate无改；树外观察72行、API支持29行另计，复用guard不进PR。
三设计/候选及实际有限视角接受，原主组已terminal；最终metadata/docs另核。证据树外
 a208-complete-reuse-selection；完整P1–P4/KD003/KD011及≤15K仍开放，非整C13/C14完成。

## A207 完整公开default bootstrap归原PM（2026-11-15）

承接1a113f02c的2063源clean任务起点；本轮fetch成功后origin/main仍4de7d9251且为任务祖先。
archmethod仍clean local master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。先复读完整Base208/
Capability198与A51/A183证据，现仍多有效果的source/贡献/finalizer/custody接点，无新整owner
接口，不机械重造400池。另发现公开SDK首次default安装/启用3完整方法137span可归现PM，
不是缩成phase helper。见[default设计](key-designs/first-party-default-bootstrap-convergence.md)。

bootstrap、latest-own-install判定与command提交全在既有PM assembly执行，直接同一个实际
Code lifecycle对象的desired/management；不新增manager/锁/flags/writer/状态。Code保原12个
dataclass字段、构造/物理slots及8事实冻结profile；1readonly scope role、0T，原_lifecycle_error
纯构造Error，不是IO回借。self._submit_default与self._is_own…晚派发，原两inventory race
patch同名Code class入口仍实际运行。当前源码没有其它直接生产caller，Base已走migration；
本片是保留公开SDK及真实持久测试入口归位，不冒208/198装配整迁或C01完成。

保32次总budget、successful install也continue；第32次安装已持久仍busy。seen enabled早返
不比请求revision，removed墓碑不复活；own只读最后matching mutation的disabled/rev/actor/
policy/approval，不增加prefix/first/committedstate证明。缺result/falsey error原fallback，
其它BaseException原点传播；同步无新cancel/rollback/cleanup。PM Migration64次+专有journal/
锁与Product native bootstrap activation/handoff协议均非drop-in，底层引擎直接复用不重计。

全税raw=uniform：Code1163→1035（−128）/原Core273→454（+181）/系统+53。含8fact profile、
scope角色、导入、标注及3次policy读取，不称系统净精简。三整方法逆8facts/error call/常量
string替换后AST同；原Code其它members/模块声明、fields/decorators与Core旧code均同，
Core moduleDoc按新增固定程序职责更新。私MRO/实现globals/module/qualname/frame演进；
profile在import捕获private常量，不承诺任意private热换，实际原虚调用hooks则保留。

原8载体主119节点旧269.79s全过，实际同序119节点270.47s全过，两主组0fail/error/skip。树外16受控case+原revision拒绝节点
共17，旧9.97s/实际6.71s全过；16JSON逐byte同，原节点与主重叠一次。含全conflict、最后一次
install后busy部分commit、缺result/emptyerror/foreignerror、KeyboardInterrupt原identity、
already-enabled不同revision、removed、各lastmutation policy/actor/approval/revision、
无prefix旧own、own后operator与result getter失败。Ledger/command为受控模型，不充native
持久故障/真实Task.cancel；实际磁盘/crash/race由原套件的有限真实消费者提供。

API1constructor/3methods签名与resolved hints、12字段/slots/物理size-offset/nodict/match_args/
__all__同；3旧unboundmethod pickle加载identity同，不充live lifecycle可pickle。组合冷观察
341模块名列表同，非逐入口/IO审计。API每phase同进程guard2modules/2checks，测试guard旧/实际
各2modules50/51声明callables，主各119nodes/238checks、本地各17/34；主/local实际交集1节点，
共135不同节点。测试guard也
核路径/SHA/19递归code字段，仅声明程序，非生成体/allglobals/所有carrier/child来源。
实际两源Ruff/fullformat/mypy silent-followimports通过；不充全PR/native平台证明。

当前2063源仅2改/2061原同；Code434源108670，距15K93670；Harness366523/AppHost20449/
HarnessTUI29466/HarnessWork8332；系统660955，排GUI独立4524后656431，C01为22源12488。
原Product test/fixture/gate无改。树外额外case脚本116行、API支持31行另计，复用guard不进PR。
三设计/候选与实际有限视角接受，实际主组已terminal；证据a207-first-party-default-bootstrap。
完整P1–P4/KD003/KD011与≤15K仍开放，不将剩余SDK/装配政策判最终不可再缩下界。

## A206 完整Session Product factory/release归原Product（2026-11-15）

基于23d6f460c核2063源起点与clean任务树；控制主线仍4de7d9251，前A205 fetch已确认其为任务
祖先；本轮不假称再次fetch。archmethod仍clean local master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。
先核完整Selection388 class-span/373方法池：兼容输入/平台/历史/bootstrap政策仍Code；只迁scope/
close不足以称整选择退出。转入三factory/release名义类的完整create→交付→bound release及
unbound失败/重试程序。详见[工厂归属设计](key-designs/session-product-factory-ownership-convergence.md)。

原Package Product local Wheel runtime已有两实际native factory、lease/compose及Windows身份
检查，直接复用；三Code dataclass保原8字段、slots、构造、Lock defaultfactory与init/compare标志。
四无状态empty-slots基类接固定完整程序；两相同Worker owner lookup合一，原8method实例归
7实际执行体。Code保原3行late _dispose_binding构造原Code名义release；没有新manager/锁/Task/
状态容器。1label、2roles（selection lookup/close；仅bool可写slot）、0T税全计。

保持native create在try外；原binding dispose与selection close在同try内串行，先失败跳后者，
原error加固定note。仅replace/包装成功后交付issued=True；与底层create-issued各为原阶段权威，
不合并。release先原lease再selection close，后者失败仍保Binding disposed=False可重试；
unbound可重复且不置flag，app借用不关selection。Windows生产仍读on_dispose.__self__.registry，
实际construction probe仍可读该wrapper.release.__self__原lease，不换匿名closure。

raw与uniform均Code1713→1650（−63）、原Core2398→2512（+114）、系统+51。全量接口税含4base/
2role/标签/名义构造桥及slot alias；完整职责归位伴一处lookup重复退出，不是系统净精简。
初mypy拒empty-slot基类直接赋字段；改为明确单字段Protocol与同self typed alias，仍普通动态
attribute写原Code物理slot，不用Any/ignore/object.__setattr__/额外dict。原静态失败保留记录。

原主组142节点旧479.36s全过；实际同序142节点469.74s全过，两组0fail/error/skip。另14局部受控案例+原help
共15节点，旧24.53s/实际18.05s全过；14JSON逐byte同。help不在主组，非重叠。观察含innercreate、
no-release、wrap/replace及首/后cleanup失败、unbound重试/失败、release重试/失败、app借用和
nominal lookup。Binding/Factory为受控模型，缺native锁/实际Windows/Task.cancel证明，不泛化为
所有native组合退出。原消费者载体与config八份字节固定，不充运行时oracle/child来源守卫。

3名义ctor/8方法签名及resolved hints、8字段/slots/match_args/物理size及offset/no_dict同；
两旧inert值pickle加载同，正常带Lock factory仍原TypeError，不承诺live owner可pickle。组合
import/metadata/pickle模块计数651同，非逐入口/IO审计。私MRO/实现module/global/qualname/frame演进，
Code旧replace别名不再执行挂点，不保任意private热换。原8实例逆label/同self slot alias后AST同，
Code原构造桥/三类fields/decorators/其余类及Core旧声明同。实际Ruff/mypy两源通过，9改变声明
format通过；保旧紧凑layout，不声称整文件format。API artifact不含同进程来源pin；测试父守卫旧/实际各3模块184/186声明callables，
主各142nodes/284checks、局部各15/30，19递归code字段限定声明程序。两XML同序、主/局部
交集空，总157不同节点，不把help错减为重叠；不覆盖allglobals/生成/子进程来源。

当前2063源仅2改、2061原源同；Code434源108798、距15K93798，Harness366342/AppHost20449/
HarnessTUI29466/HarnessWork8332；系统660902，排GUI独立4524后656378，C10为12源5185。
无Product测试、门禁或fixture修改；树外观察150行、API支持28行、复用父guard每相位94行
另计，不进入默认PR。批次check plan仍选architecture/coding/harness/host_runtime/windows_shell；
本轮是上述有限本地验收，未运行所有PR scope/native平台检查，未声称可直接打开PR。三设计/候选及
三实际视角有界接受，主组已terminal；证据a206-product-application-selection。完整P1–P4和≤15K仍开放。

## A205 完整受管命令生命周期归原AppHost（2026-11-15）

承接8e759f34f的2062源起点；本轮fetch后origin/main仍4de7d9251且为任务祖先，
archmethod仍clean local master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。
原A193完整静态形状未采用历史保留；本轮按用户允许必要适度增量的准则重新接受完整职责。
详见[受管命令生命周期设计](key-designs/managed-command-lifecycle-convergence.md)。

八完整程序run、close、probe、pending/snapshot及native父资源退出归现有optional AppHost
integration家族。35中性状态与4Code绑定仍初始化在同一实际Code对象，无第二command、Task、
manager或状态索引。直接复用原namespace/service/journal/log/create/start/stop/batch/probe/
connection owner，不重计其能力。Code保12完整领域方法、准入/确认/选择、实际可失败的输出与
trace、两个延迟UI绑定和原31行Runner/exit政策；13端口、2结构role、2T全部计入成本。
现foreground terminal结清/setup合同不同，CloseGroup也会改异常与资源债务顺序，不能直接替换。

raw Code829→682（−147）、AppHost+439、系统+292；统一格式Code1310→1063（−247）、
Core439、系统+192，100行差为旧紧凑布局而非机制退出。属于完整职责迁移，非系统净精简。
原nested finally保留：shell/child退出异常会保active/native父资源债务，native_closed仍False；
close输出在record之前失败仍未记账，同permit正常重入读结果、不再发第二close RPC。

原276节点旧414.13s/实际403.24s全部通过。另两树外故障观察加原help重叠节点，旧3过9.75s、
实际3过11.01s、最终3过4.54s；共278不同节点。两JSON旧/实际/最终逐字同：受控close输出
失败后同permit重入，以及真实Task.cancel进入受控terminal await后shell/connection双退出失败。
后者是实际run加受控依赖，不充真实native cleanup故障或所有子进程来源证明。

如实保留导入格式过程：外部初稿Ruff认为接收模块未安装而要求加两空行；684行稿静态通过并
运行完整276。安装后Ruff要求删该两空行；该次shell整体0但Ruff失败，不能称全绿。待主测试
terminal后保存684稿，再删两空行到最终682稿。全module AST及项目Python3.11下42个code对象
16递归执行字段完全相同，仅排除firstlineno/linetable/lnotab。最终接口、3项观察、Ruff两源/
新Core format/mypy两源均通过。276并未在最终SHA重跑；用上述等价作明确受限推断，未隐藏失败。
Code原12紧凑方法未全量format，不能声称整个Code文件format检查通过。

6公开签名/resolved hints及39有序构造字段/绑定复制语义同；environment原本即dict复制，
不能称同对象。组合冷import/惰性构造模块249→251，仅新integration包及Core；非逐入口/IO审计。
私MRO、函数module/qualname、解析器frame与private hints演进，不保任意module别名热换或live pickle。
父来源守卫旧3/实际及最终4模块、62/90声明callables；主各276节点552checks、本地各3/6，
不覆盖所有globals、生成体、carrier或child来源。原8整操作及构造、12保留方法逆AST证明保留。

两现有架构库存仅optional精确新helper路径，各+1测试源行；无新presence、断言、路由、平台
或门禁条件。独立逆AST证明去这两项即旧module，原assert/test数不变。树外额外观察脚本140行、
API观察42行另计，不进入默认PR。三独立设计和实际视角有界接受；兼容观察者初误用系统Python
3.14的静态比较已保留并以项目3.11重核纠正，不当作Product失败。

全2063源中2061原源未变；Coding434源108861、距15K93861，Harness366228、AppHost20449、
HarnessTUI29466、HarnessWork8332；系统660851，排GUI独立4524后656327，C11为26源9215。
证据树外a205-managed-mux-command，完整P1–P4与≤15K仍开放，本批不推定领域下界。

## A204 完整Worker收据authority归原Package Product（2026-11-15）

承接010596449完整2061源起点，fetch后origin/main仍4de7d9251且为任务祖先，archmethod
仍clean local master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。按用户明确允许必要适度增量的新准则，复核原A178完整
静态R3；原−512/+944/系统+432未采用历史保留，不变造为旧已接受。旧original缺Linux
history快照，初False比较误判为漂移已撤回；从原Git补证12现行输入均原同，非后来schema冲突。

完整common/POSIX/Windows receipt及相邻Win opt-in current/allow/revoke执行归原Package
Product，实际Code对象/constructor/DTO/codec/领域policy/八公开名义门面保留。原ReceiptHistory、
WindowsRecords、GC/root/native/discovery/verifier直接复用不重计；无第二manager/state/Task/
阶段callback框架。五Code journal公开门面保签名/doc，实际接Core公共体，原validate/read/latest
退出Code，其他原private调用由Core执行。详见[完整authority设计](key-designs/worker-receipt-authority-convergence.md)。

全13源（12改/1新）raw Code−514/Harness+944/系统+430；uniform Code−514/Harness+946/
系统+432。4inert facts/3actual reader能力/6T、8必要Code公开typed facades及全部qualified
policy/DTO/History绑定均计。35/36整方法按明确绑定逆AST同；POSIX一处fresh-history转发的
Code factory/原public reader展开路径另核，不把其文本假称相等；三个完整constructor、五
DTO class除四base及Code exports/top-level程序保持。五journal facade展开后原程序同。
这属于完整职责归位，非系统净精简；Code Windows receipt直接Hosting依赖确已退出。

当前旧312节点185.94s全过；实际同312节点311过/1C50库存失败218.98s，0error/skip。
原256历史载体+40原A136 Windows allow固定观察+16原C50/C54架构节点，不借旧256记录
假称本轮运行。真实C0 Product/persistence场景实际构造五Code owner，旧/实际各自History
__init__恰一次；保strongref防id重用，spy在teardown来源守卫前恢复，不证明所有临时reader数。

失败为旧库存强制CodeWinReceipt仍直接依赖Hosting；仅将该exact path在hosting消费者两侧
投影为optional，原literal/scanner/assert保，原节点另1过5.77s，不称完整312最后重跑全绿。
另C50只optional精确新Coreconsumer、C54只将CodeWinReceipt两旧Worker边双侧optional；
均无新presence/check/route/platform/断言，unknown其它边与剩余required仍拒绝。Probe仅旧
p.PackagePhysicalStagingError挂点接同canonical类，cases/assert/oracles全保；三测试净+20行
另计（3/7/10），非生产减量。实际测试失败与该修正完整保留。

另27项树外边界观察+一个原checkpoint重叠：旧28过14.48s/实际28过37.51s；27JSON逐字
同，含完整有限error args/notes/cause/context/suppress与trace。18项Win current/revoke成功/
root/borrow/journal/compound退出及9项actual Code reader子类/material属性getter故障范围；
受控端口/注入CancelledError等不充native Windows/真正Task.cancel证明。初旧9项native夹具
未同时更新selected与allowed profile导致入场前失败（19过9败），只改树外夹具后重跑；
初XML保留，不改Product/旧期待。总339不同节点身份，重叠与focused不重复计。

父来源守卫旧14/实际15模块、192/225声明callables；主各312nodes/624checks，本地各
28/56，focused1/2另列；路径/SHA+19递归code字段只证父声明源，非全globals/生成/子进程
来源。40public signatures/resolved hints同，四旧值实际Code class/slots/字段/size/offsets/
defaultpickle同，不充所有codec证明；原fixtures字节与原完整观察另验。组合五入口及ledger
模块的import/metadata/pickle为632→633仅新Core，不称每入口cold或import IO审计。
私MRO、implementation/global/class profile绑定与frame演进披露，不保任意热换module别名。
实际13源mypy（follow-imports=silent）/Ruff/format全过，非全strict/native或全PR证明。

本地额外edge脚本115行、复用A136观察support192行/40case carrier12行、History spy31行、
API/pickle观察62行另计，不进入默认测试或PR gate。三独立设计与实际视角有界接受。
全2062源中2049原源SHA/行未变；Coding434源109008、距15K94008，Harness366228/
HarnessTUI29466/HarnessWork8332/AppHost20010；系统660559，排GUI独立4524后656035，
当前C07为112源20533。证据树外a204-worker-receipt-authority；完整P1–P4/KD003/KD011/
≤15K仍开放，不将本批剩余Code profile或整C07判最终领域下界。

## A203 完整共享连接配置归原AppHost（2026-11-15）

基于c0c012277核2061源起点，fetch后origin/main仍4de7d9251且为任务祖先。
五完整函数read/remember/mutate/write/list归现optional AppHost client_preferences，
直接复用原A149 Config atomic writer与SQLite锁，不新建manager/Role/T/DTO或callback配方。
原ClientPreferences类及独立偏好SQLite协议不改，连接JSON与其serialization锁仍各原格式。
Code保settings_request请求路由、Linux支持、@temporary/输入政策及五显式公开reexports。
完整owner、失败和计量见[连接状态设计](key-designs/client-connection-state-convergence.md)。

全税raw Code173→66（−107）、AppHost57→180（+123）、系统+16；uniform Code175→66
（−109）/AppHost+123/系统+14。没有第二算法退出，不重计原atomic writer或preference引擎；
这是对既有owner的完整职责归位。原五函数/dispatcher/偏好类AST相同，别名导出成本全计。
不将Python API称dead或Rust同流程；Rust前端仍独立，不在本批改动或收益中。

原六载体40节点旧29.60s/实际同40节点32.91s全过，0fail/error/skip；含原GUI4、Config2、
三个AppHost架构module及原A149树外writer五项byte/error对照。五仓库载体逐SHA不改；
A149树外oracle按既有文件复用，不充运行时carrier/oracle来源守卫。
另七项本地观察及一个原GUI重叠节点：旧8过1.04s/实际8过2.03s；总47不同节点，不计48。
七JSON相同，覆盖callback异常、atomic helper进入前拒绝、实际SQLite commit退出后注入
异常、事务内坏JSON、13种list/schema/raw-error投影、callback换home A→B及真实SQLite/
atomicwriter的12次并发修改。保原已发布后SQL错误/晚home与回调失败恢复顺序；未新增
事务回滚、native commit原子保证或取消框架。本流同步，无新增async/cancel程序。

SQL-exit是成功commit后受控注入，不是native SQLite commit故障证明；并发比语义结果，
不声称调度/插入顺序等价。异常对照含type/message/cause/context/suppress，不比identity/
notes/栈；list dict观察JSON排序不证key顺序，原AST及A149有限字节观察另列。
三源父来源守卫（Code/AppHost/原Config）各22声明callables，主各40nodes/80checks；
本地各8/16另列。路径/SHA+19递归code字段不充生成/子进程/所有nativeIO来源证明。
树外观察脚本153行及API/cold检查29行另计；产品test/fixture/gate零改动。

六公开signature/resolved hints相同；五旧默认协议生成的函数pickle（此机PROTO4）实际
loads is新Code同名alias，实际对象为Core函数。__module__/新pickle目标与内部global挂点
移AppHost，qualname保；不伪FQN或承诺任意私反射。fresh import+metadata/pickle观察13个
Loushang模块集合相同且ConfigStore未加载，不冒称动态执行所有只读查询的冷加载结果。
实际两源mypy（follow-imports=silent）/Ruff/format过；动态dict/callback不是fullstrict证明。
三独立设计/实际视角接受本批有限范围，native Windows与全PR/所有复合故障不在本地声明内。

2061源仅两原源变化，其余2059 SHA/行同；Coding434源109522、距15K94522，
Harness365284/HarnessTUI29466/HarnessWork8332/AppHost20010；系统660129，排GUI独立
4524后655605；当前C02为31源8065。证据保存树外a203-client-connections。完整P1–P4、
KD003/KD011及≤15K继续开放，不将66行当最终不可削减领域下界。

## A202 完整工作区集合协调归原AppHost（2026-11-15）

基于28e7696b2核对2061源起点；fetch后origin/main仍4de7d9251且已为任务祖先。
计算器/仓库验证driver实查为不同受限AST与pytest子进程合同，未假设重复或换目录计益。
本批选择managed bootstrap真实消费的完整workspace集合流程：原Registry持久化与child
Transcript engine已共享，原AppHost canonical integration接集合load/register/select/
unregister、发现/创建/恢复路由、限额、fence/gather/失败保留与registry最终关闭。
Code保实际名义class/原六字段构造、旧store/witness/Windows选择、open/history预算、
产品准入及薄workspace回复。无新manager/状态/Task/lock；详见[原Catalog设计A202](key-designs/canonical-transcript-catalog-custody-convergence.md#a202-complete-workspace-collection-coordination)。

全税raw Code183→98（−85）、原AppHost715→885（+170）、系统+85；uniform Code214→98
（−116）、AppHost717→885（+168）、系统+52。新增1Catalog T/1小Protocol直接复用现有
SessionIdentityCatalogPort与CanonicalScope，两个qualified Code政策口、薄回复和typing
全计，无cast/view池/第二状态权威。按用户最新准则，这是适度系统增量的完整职责归位，
不是系统净精简；没有第二套机制退出不再作为单独否决条件，原native IO不重计。

原七载体97节点：旧96过/1既有库存失败145.43s，实际同96过/同1失败150.54s；0error/skip。
失败是原expected inventory未豁免A179/A180已接受的两个optional文件，不是新模块。
随后仅在原LHS optional减集增加这两个确切路径，RHS/扫描/断言/route/门禁不增，
不要求两文件存在；原required缺失或未知文件仍失败。该范围缩减原节点单独1过3.88s，
不是声称完整97节点最后重跑全绿。初97/1失败完整保留，test成本净+4行另计。

另七项树外受控port故障观察及一项原真实持久化重叠节点：旧8过6.89s/实际8过18.74s；
七JSON错误/cause/context/suppress/group children、实例/registry状态、调用顺序及重试相同。
覆盖partial load、unregister child/registry失败、fence失败、child exception/cancel分组、
真实parent Task.cancel于gather及to_thread注册取消后native port完成而未发布child。
这是实际协调程序+受控边界观察，不是额外native Store/OS进程取消证明；重叠节点不重复计。
初旧观察6过2失败因stub fingerprint无效，改树外夹具为原合格64字符后重跑；初XML保留。
生产测试/fixture未加新场景；树外观察脚本168行及API/冷导入检查23行另计，不进入PR gate。

父来源守卫5模块：旧193/实际202声明callables，主各97nodes/194checks；本地各8/16另计，
scope缩减单节点1/2另计。路径/SHA+19递归code字段只覆盖父进程声明函数，不证子进程来源。
23逆AST核全部22旧方法及旧Core非import体；三个独立视角另核实际代码/成本/有限证据。
16公开signature/resolved hints和cold530个模块名集合相同；私MRO/qualname/async帧及class
annotations演进，不承诺任意私global或class-wide反射。mypy两源follow-imports=silent及
Ruff/格式通过；原动态方法未全部严格类型检查。旧root缺目录但存witness、Windows
native分支按源码保持，本地Linux证据不充native Windows覆盖。

全2061源仅两原源变化，其余2059 SHA/行同；Code434源109629、距15K94629；
Harness365284/HarnessTUI29466/HarnessWork8332/AppHost19887；系统660113，排GUI独立
4524后655589；C02为31源8172。三视角与实施owner接受本批有限范围，完整P1–P4、
KD003/KD011及≤15K仍开放。证据保存树外a202-workspace-catalog；不将98判永久保留下界。

## A201 完整private Journal持锁/存储scope归原Journal（2026-11-15）

原G10 Code Journal保持唯一选择权威、原Record/Snapshot/Error/codec、状态/代际/历史/
准入/路径政策与八个名义返回入口。原Harness Journal扩一个same-self中性operations base，
持原三个mechanism字段，直接用原filelock/load/append与strict/no-nested-lock profiles，
拥有完整private检查、同步/异步snapshot/mutate/admitted scope、同线程deadline轮询及退出。
Code pure decision交record可空、late Snapshot factory及late旧error-context getter；
Core不读enabled/generation，不回借原IO程序，不新建selector/manager/Task或第二状态。
详见[完整Journal协议](key-designs/private-policy-journal-operation-scopes.md)。

全税raw=uniform：Code567→419（−148），Harness新增284，系统+136，属于完整职责归位，
不是系统净精简/第二算法去重。2T/0newRole/原3field、全部typed门面/纯policy/错误与profile
成本均计。原leaf native IO不重计；新private base/MRO、CM/property帧及profile纯值绑定
明确演进，不承诺任意私global/反射/栈等价；公开类型提示、名义记录字段/slots保持。

原六载体34项旧35.68s、实际同34项38.85s全过，0fail/error/skip；六原test源逐SHA未改。
含原installed native-run与注入BlockingHost的实际Task.cancel/真实control锁结清，两者不混
作native child取消证明。另补5个本地失败时序观察，先原5过2.86s、实际同5过5.81s，
五JSON含错误cause/context/suppress与持久wire SHA完全同：sync/async consumer OSError、
initial exists后进入私scope时注入FNF、append后Snapshot构造失败仍留原record。
这5项单独计，不充原34；外部支持脚本80行及有限API/冷导入观察21行另记，
未新增产品测试/fixture/PR gate。未覆盖Stop*/GeneratorExit或所有compound native close。

父进程来源守卫主套旧3/实际4模块、143/163声明callables、各34nodes/68前后checks；
补充套各5nodes/10checks另列，路径/SHA+19递归code字段不覆盖生成方法或installed子进程。
另进程有限检查10个公开signature/resolved hints、2DTO fields/slots/FQN相同，源路径/SHA
独立记录；cold11→12仅新Core模块，不称所有导入effect等价。实际mypy两源/Ruff/格式通过。
G10原四文件1767→1619，原1800门禁及依赖/路由/断言不变；实际政策仍归Code。

2061源仅一原Code改及一新Core，其余2059 SHA/行同；当前source660028，排GUI独立4524
后655504。Code434源109714、距15K94714，Harness365284/HarnessTUI29466/HarnessWork8332/
AppHost19717，C05为6源3417。三设计/实际视角按本批接受；完整P1–P4/KD003/KD011/15K
及C05其余领域/验证入口仍开放，不把3417或419判永久下界。

## A200 完整Resume外层交接原型按全成本不采用（2026-11-15）

已完成四源完整原型，不是397行导航估算：原Session continuation family固定操作接完整
phase、两settled屏障、原Core intent/parent/graph/input/commit/publication、once身份通知、
未知提交恢复query、原owner关闭/fence/债务raise-from；原Transcript增加11行fixed fence
方法；原三个失败site共享此Core程序：bootstrap/Root经Code薄retain，outer直接调用Core
方法及名义债务factory。无阶段表、额外Task、
manager或影子Writer；原97行owned Writer入口完整保Code，实际寿命已由原factory接管，
它是非pure领域构造口，不计迁益。原历史Header与新epoch区分及own classmethod保留。

全税raw：Code continuation486→468（−18），cleanup54→76（+22），合计Code+4；
Core Session485→751（+266）、Transcript890→901（+11），Core+277、系统+281。
统一Ruff格式后Code−54/Core+277/系统+223；差值来自原Code紧凑布局，不是另一机制退出。
九个具名适配+intent lambda共十个领域/creation绑定及原三callback、2个新Query/Result T、
实际5T Transcript/1T Session和必要名义窄cast均计；243行Core操作含74行/21kwarg签名。

完整current-src树外overlay的四源mypy（follow-imports=silent）及Ruff通过，16项来源/
完整outer逆AST/旧Core定义/public资格与fence程序对照通过，三视角核最终四SHA一致。
这是源码/静态证据，未安装或运行候选，不称实际取消/native/冷加载或整PR通过。

决定不采用整个形状：原Writer/graph/commit/parent机制早已Core，没有第二协调器或整依赖
退出，必要Code门面/版本codec/构造/错误绑定几乎抵消迁出，原始Coding反而增长。
不摘11行fence或小guard挽救，也不把300/97或C03判为不可迁的永久下界。
四Product源逐SHA未改，当前Code109862/Harness365000/source659892，新增源码收益0；
完整P1–P4/KD003/KD011/15K仍开放。

下一A201仅核C05控制Journal567行中的完整中性持锁/存储协议；[G10边界](../apphost/installed-explicit-canary-g10.md)
要求启停、selection-generation、历史政策和Product路径仍由Code拥有。sync/async缺失文件、
consumer异常与跨run保锁合同不同，不能用普通CM统一改义；未原型、未预支减量。

## A199 旧本地安装接受及来源消费完整事务归原Package Product（2026-11-15）

两固定私有协议直接使用原epoch、RootedFileIO、Desired decoder/codec与实际SettingsManager，
接管完整accept/reopen及consume/consumed、settled-sibling重验、live配置CAS、prepared/
settled重放、原子发布与FD关闭。Code保原公开记录/Error/签名、first-B分类、旧格式与
晚kind/review准入、真实accepted-record reopening；这些领域口会读证据，不冒称纯函数。
不回借锁/发布/消费体，不造manager、Task、自动重试或第二持久状态。已有catalog391行、
A168 Wheel重捕获不重计。详见[完整协议设计](key-designs/legacy-local-migration-transactions.md)。

全税raw=uniform：Code939→599（−340），Harness新增480，生产系统+140。这是完整
职责归位，不是系统净精简或第二引擎去重。1T/3只读role8属性、两短命recipe6+9引用字段、
原4字段事实对象及全部门面/兼容/typing均计。私有FrozenSources的FQN/readonly注解与
新帧演进披露；recipe入口捕获codec/error/预算，不承诺中途突变私有globals等价。

四个原测试载体（inventory、policy-reopen、PLC9 baseline及12个完整CLI函数含所有参数）
旧74过696.505s，实际同74过692.969s，0fail/error/skip；不累计覆盖，不改旧fixture/期待。
原os.link与两formatter中断口保持，支持skill/prompt/theme版本1/2/3、多来源消费、
commit后缺settled重开、源消失后接受记录重开与错误/CAS拒绝。父进程来源守卫旧5模块/
实际6模块，每节点前后核路径/SHA与19递归code字段；不称生成函数、所有native错误注入、
原生Windows或完整PR矩阵证明。三源实际mypy/Ruff及冷导入结果另记，无新test/gate。

2060源仅原两Code源改及新Core一源，其余2057 SHA/行同；当前source659892，排GUI独立
4524后655368。Code434源109862、距15K94862，Harness365000/HarnessTUI29466/
HarnessWork8332/AppHost19717；C09当前34源8925。三设计/实际视角按本批范围接受，
完整P1–P4/KD003/KD011仍开放，C09非整组完成。下一按大块队列进入C03 Resume整链，
不退回字段/薄adapter主线。

## A197 四类剩余记录的中性字段契约去重（2026-11-15）

Checkpoint、Windows history join、activation base V2及provisioning retained attempt四类
共44个有效字段，保7个Code名义类型覆写，删除37份中性重复声明。复用原Core方法基类的
标准schema-only dataclass，保持原空slots；Code仍持有原physical slots、生成构造函数、
FQN、profile、schema及原验证/codec方法。不引入新记录框架或执行机制。

全税raw=uniform：Code558→519（−39），Harness1073→1080（+7），系统−32。
必要运行时导入`_Record as _Record`计入成本：生成的Code构造函数须在Code globals中
解析继承的字符串注解。默认值未变，A196同模块的另两完整类定义逐字保护。
Code ownannotations缩减、继承字段表增加8个ClassVar pseudo-fields及Core dataclass/
frozen setter是明确元数据演进，不承诺原始反射信息全等。
详见[四契约设计](key-designs/remaining-semantic-record-field-contract-convergence.md)。

原10模块旧1138过149.06s，实际冻结八源后同1138过161.84s，0fail/error/skip；不累计覆盖。
原public-values939、checkpoint translation1、target/persisted/cutover15、wire/旧pickle12及
受控reader171，原fixture与断言未改，12份fixture逐SHA不变。旧pickle仅原观察覆盖的
protocol4范围；不称全部四类任意协议、原生Windows或全PR矩阵通过。
父进程来源守卫10模块（八改源加原codec/schema）、54声明callable、各1138nodes/
2276前后checks；路径/SHA与19递归code字段约束不覆盖生成函数或子进程。
四个构造函数的get_type_hints另进程有限检查解析结果相同，命令/PYTHONPATH/退出码
另记；该JSON不含模块路径/SHA，不用pytest守卫替它作同进程来源证明。
实际project mypy八源/Ruff通过；无新增test/probe/oracle/fixture/gate。

2059源仅八源变，其余2051 SHA/行同；当前source659752，排GUI独立4524后655228。
Code434源110202、距15K95202，Harness364520/HarnessTUI29466/HarnessWork8332/
AppHost19717；C07为112源21047。三设计/实际视角有界接受，完整P1–P4/KD003/KD011
仍开放。后续按用户要求重排大块完整职责；25类原ownannotations固定观察不硬套本形状。
A198对compaction四源440行仅源核：执行已Core，现保产品内容与公开绑定，不新增计益，
也不把440行认定为永久下界。

## A196 六流中性字段契约单一声明（2026-11-15）

六Windows semantic base原有46有效字段同时写在Code值类与Core方法基类。现复用原
Core typed contract：标准dataclass(frozen=True,init=False,repr=False,eq=False)，保持其
原__slots__=()，不提供新的记录构造/重放引擎。Code仍为原frozen/slots dataclass，自己
生成并持有全部原physical slots、构造/比较/hash/repr；名义FQN、profile、schema绑定、
验证/codec方法不动。保3个Code peer类型覆写，删除43份中性字段重复声明，默认version1
按原V1契约承接；没有生成DSL、反射注入、slots伪装、新Role/T或第二存储。

全税raw=uniform：Code651→605（−46，含声明段空行），Harness1154→1166（+12），
系统−34。Core直接slots=True的首形状会改变旧Code ownslots，已拒，不使用改期待救绿。
Core成为dataclass/schema基类、增加frozen setter，Code ownannotations缩减、继承
__dataclass_fields__增加15个ClassVar pseudo-fields是明确元数据演进；fields()/wire schema
排除这些pseudo-fields，不称所有反射元信息等价。详见[字段契约设计](key-designs/windows-semantic-base-field-contract-convergence.md)。

原11模块旧212过36.36s，实际冻结12源后同212过35.21s，0fail/error/skip；不累计为424覆盖。
其中原六流19+preparation6+persisted2+join2、原wire/旧pickle12及既有受控reader171。
原观察实际验证同typed ctor/有效fields/ownslots/frozen/noDict/wire及12份protocol4旧
pickle载入，三fixture逐SHA未改；不是nativeWindows权限证明、全pickle协议或新dump
字节相同证明。14模块来源守卫各212nodes/424前后checks、59声明callable，phase/PID
分立，比较路径/SHA/19递归code字段；不冒生成dataclass函数也由该源码守卫验证。
实际project mypy12源/Ruff通过，无新test/probe/oracle/fixture/gate，完整PR未运行。

2059源仅12变，其余2047 SHA/行同；当前source659784，排GUI独立4524后655260。
Code434源110241、距15K95241，Harness364513/HarnessTUI29466/HarnessWork8332/
AppHost19717；C07为112源21086。三设计/实际视角有界接受，完整P1–P4/KD003/KD011
仍开放。后续A197导航余29类253字段不是删除预算：其中25类209字段有原ownannotations
固定观察，不能直接套本形状；余4类44字段仍须逐契约/成本验证，不预支收益或声明下界。

## A195 四条完整工作区身份校验共用原Workspace路径组件（2026-11-14）

PM read/command SDK、Arch backup SDK三个18行guard与private read owner的12行guard
使用同一完整算法，共66方法span。原Workspace.paths扩充一个固定入口：lstat→strict
resolve先完成、仅OSError映射并from原异常、再原dir/path/devino短路；Code保原公开
wrapper和错误类型/消息/code工厂，工厂仅在失败点晚执行，不回借选择或IO程序。
原resolve/canonicalize接口不含同样身份/异常合同，不能直接代替。CLI captureNone与
Windows先dir再resolve/noCatch不同合同保原样，无新mode/Role/T/state或锁。

四原kernel归一留一份，退出三份实际重复；Code−29/Harness+21/系统−8，raw=uniform，
包含全部导入/lambda/typing/doc税。字段、dataclass基类/MRO、validators及wrapper签名
不改；普通frozen字段在入口取值，较原重复属性读取有时点差，不承诺任意副作用getter/
低层突变观测等价。错误global仍由lambda失败点lookup，额外函数/异常栈帧明示。
详见[完整协议设计](key-designs/workspace-directory-identity-convergence.md)。

五原模块限定真实SDK/CLI/离线读/路径节点：旧34过115.30s，实际同34过121.46s，
各142 deselected，0fail/error/skip；不累计为68覆盖。五源父进程守卫旧65/actual66
声明callable、各34nodes/68checks，phase/PID分立，核路径/SHA及19递归code字段；
不称child/native冷导入证明。实际project mypy五源与Ruff通过。无新增test/probe/oracle/
fixture/gate；真实原工作区替换、owner bind/开启后替换、pending恢复、只读缺失状态及
private读route有据，未逐点独立注入权限/自定义getter/Error构造失败或所有复合故障。

2059源仅五源变，其余2054逐SHA/行同；当前source659818，排GUI独立4524后655294。
Code434源110287、距15K95287，Harness364501/HarnessTUI29466/HarnessWork8332/
AppHost19717；C06为26源4444，C08为31源6665。三设计/实际视角有界接受，完整
P1–P4/KD003/KD011仍开放。下一A196先评六Windows semantic record中性字段单一声明，
原Core持有physical slots方案与旧ownslots观察冲突，不采用；保Core空slots、Code仍
生成原slots的标准schema-only dataclass配置仅树外试算，未接入/未计收益。

## A194 退役私有程序导航复查（2026-11-14）

对src/tests/scripts/examples的3876个Python文件收集Name/Attribute/import及字符串
identifier，导航Code顶层至少10行的私有完整函数。没有得到零名字引用候选；只是保守
导航，不是全限定可达性/递归SCC/配置入口证明，不能据此宣称无死代码或Code不可压缩。
无删除/生产收益/新测试，证据保树外a194-retired-private-programs；不伪造大块删除池。

## A193 ManagedMuxCommand完整驱动试算：当前形状不采用（2026-11-14）

整类692、21方法span668及39构造属性为审计范围，不是可删预算。完整试算接原run99、
close40、probe/未入Runner交接与native parents释放等八整程序及35同self资源/状态锚点；
Code留四输入绑定、prepare/确认/选择/输出/两UI绑定。Core直接执行workspace/RPC/
inspect/issue/verify/record和原清理，不用厚Code operation callback，不造Task/phase池。
旧13受保护端口、2UI roles/2T、product binding、public薄壳、trace/output全部成本计入。

正规全税Code829→682（−147）/新Core439/系统+292；统一格式1310→1063（−247）/
Core439/系统+192，差100仅旧长行格式，不作删除收益。八整程序及ctor逆绑定AST通过、
12留Code方法同、公开签名有据；外部overlay mypy两源/Ruff过，未见具体源码兼容阻断。
技术完整与不采用同时成立：外层custody改善真实，但原Core Tasks/许可/registry/lease/
create/stop执行机制及Code大部分依赖仍在，13适配口的税不足值。三视角据本次完整物
拒绝，不安装/不测/不录oracle，不摘finally/native-close helper救收益，新增生产收益0。

历史引用核正：A128实际是已接受Method提交/结清；其证据目录的
next-lmux-close-assessment.md是独立后续候选旁审，不称“A128拒绝close”。A193决定
只依当前冻源/全成本，不依该历史简称。候选/逆AST/原始与正规成本/三报告保树外
 a193-managed-mux-command；不把当前形状拒绝当整692行永久领域下界。

## A192 G11既有可选消费者库存修正（2026-11-14）

A190前后都失败的原G11精确集合遗漏A179已接受的AppHost optional
_continuity_preparation；其原四Continuity值及同Product实例闭包已源核，不是新Product
adapter。仅从observed consumers减去该唯一可选路径，保原25 required集合及43条断言。
不把路径加入右侧而新增“必须存在”条件，无新test/route/平台/trigger/PR gate。
这是旧通过域单调保持的scope reduction，不是放宽其它消费者或新批准架构边界。

原G11整模块8项实际通过20.72s；A190的129过/1旧失败历史不回写，也不称全CI通过。
新增optional赋值逆除、断言减集名逆回后整模块AST同原；测试353→358行（+5），
2059生产源逐SHA/行同A190，新增生产收益0。三独立视角复核实际diff、原owner依据及
单调缩scope；Ruff/文档/链接/diff检查过。证据在树外a192-g11-consumer-inventory。
当前Code110316/Harness364480/HarnessTUI29466、source659826不变，完整Goal仍开放。
下一按较大完整范围核ManagedMuxCommand692类的实际资源/失败寿命及Code选择政策，
不把整类行数预支为可迁量，不恢复已拒systemd小helper形状。

## A191 systemd两完整程序成本决策：不采用（2026-11-14）

cli/mux_service171整文件不是单个待迁事务；完整JSON控制/状态37与notify/SIGTERM
寿命33为本片实际70方法span，plain CLI control20及准入/输出另有合同留Code。
现AppHost LocalApplication已有真正run/fence/close，A156已接managed事务；二者不重计。
原local承诺不做native IO，managed._process的Runner/多signal/maintenance也非drop-in。
候选选择optional AppHost systemd adapter，复用实际LocalApplication类型而无新role/T/
manager，保80/10s、实例预读非CAS、通知/信号/异常恢复及Code薄profile/公开run_host。

完整正规两源raw Code171→115（−56）/新Core141/系统+85；统一格式212→138（−74）/
Core141/系统+67，18行差仅格式。原两程序的三整body逆profile AST同、五留Code函数同，
外部overlay mypy/Ruff通过，无明确源码兼容阻断。全部lazy导入/错误类/unit/路径/公开
门面/typing已计；不是首raw系统+51或错误口头统一基线189→115。

三视角据全成本不采用当前形状：完整native操作退出真实，但短单consumer平台外壳
没有第二机制/整体依赖退出，真正应用关闭权威原已Core；与A190整段持久屏幕状态/
Task/Timer决策权转交不同。本形状税不足值，不仅因系统为正，也不证明平台逻辑永久
应在Code。不安装/不测/不造镜像oracle，不拆socket/argv helper挽救；生产收益0。
树外a191-systemd-service-lifecycle留完整候选/逆AST/三报告/格式校正及拒绝依据。

## A190 屏幕SDK预热完整寿命归原Application Host（2026-11-14）

原116类/105方法范围中六完整程序84方法span及8字段归原HarnessTUI screen
application_host，同self拥有50ms timer、可见waiter Task、desired/active、completed/failed、
hint与close；Code保provider、原SDK选择/已载入/加载3叶、日志1叶及3文本绑定。
原attach与六公开签名保持，0新role/T/manager。实际AI共享importTask及pre-Session
startup settlement本来已共享，不计本批收益；同步close仍cancel waiter而不join导入。

全税raw Code184→101（−83）/HarnessTUI284→408（+124）/系统+41；uniform−85/+124/
系统+39，差2仅格式。原14Core定义、2Code政策及attach AST同，六整程序逆叶/数据AST同。
ctor最终九字段同值，provider私赋序、MRO/方法implementation owner及同步叶帧变化明示。
详见[完整寿命设计](key-designs/screen-sdk-preparation-lifetime-convergence.md)。

旧消费者83项为82过/1既有G11失败223.66s，旧screen44过17.95s及SDK loader3过2.41s；
实际同83为82过/同1失败213.35s，screen/SDK同47过19.83s。共130不同项，
129过/1既有失败；旧baseline不累加。G11集合遗漏原A179的AppHost optional
_continuity_preparation消费者，发生于两源安装前，测试/gate未改；不称全绿。
三模块父进程guard旧28/actual37声明、各130nodes/260checks，phase/PID分立（旧3进程、
actual2），不声称child/native cold来源验证。实际project mypy两源、Ruff及文档静态过。
无新增test/probe/fixture/gate；原hint/切换/loaded及UI/错误清理消费者有据，未独立逐点
覆盖notify-before-try、selector/log BaseException、失败缓存、timer人工observe及close
错误窗口，不强化原同步关闭合同。三设计/实际视角有界接受，不冒全失败矩阵或净精简。

当前2059源659826，排GUI独立4524后655302；Code434源110316、距15K95316，
Harness364480/HarnessTUI29466/HarnessWork8332/AppHost19717；C18为5源791。
完整P1–P4/KD003/KD011仍开放。下一A191先评估systemd JSON控制/状态37及notify/
SIGTERM寿命33两完整程序的全成本；plain CLI control20及领域准入不预搬，非whole171
或整个backend，A156 managed控制和原LocalApplication运行关闭不重计。

## A189 完整工作区文件观察归原Workspace Git（2026-11-14）

两条完整native程序退出Code：bounded workspace_snapshot64与repository inventory20。
原Harness workspace.git分别接固定observe_workspace_inventory/observe_git_inventory，
不合并不同Git字节/解码、fallback、预算、symlink和错误合同，不引mode或IO callback。
Code保公开签名、GoalError/预算/消息与薄profile；原repository digest另有用途，保持原样。
原Workspace.capture会写index/artifact，SnapshotEvidenceStore有不同准入，均非drop-in。

raw=uniform：Code−71（672→619、115→97）/Harness+102（170→272）/系统+31。
全部新增API/profile/导入均计入；单producer职责迁移，无第二算法退出，不称系统净精简。
详见[完整观察设计](key-designs/goal-workspace-observation-convergence.md)。

同四原消费者模块旧118过646.58s，冻结三实际源码后118过745.20s，均0fail/error/skip；
不累计旧基线为236覆盖。两phase父进程守卫各236checks，5模块声明旧48/actual50，
核路径/SHA及19递归code字段；不称子进程native审计。Ruff/project mypy三源通过。
原真实submodule/fallback/Goal worker与repository链保持；未逐点注入预算/编码/权限/
读写race及subprocess故障，不新增test/probe/fixture/gate，不承诺原本没有的原子快照。

当前2059源659785，排GUI独立4524后655261；Code434源110399，距15K95399；
Harness364480/HarnessWork8332/AppHost19717；C12为25源6858。三独立设计及实际视角
有界验收，完整P1–P4/KD003/KD011仍开放。下一大块A190为Screen SDK预热的
定时器/Task/切换/缓存/提示/关闭完整寿命；外部原型待评，不预支生产收益。

## A188 延迟LSP子图完整接缝复核（2026-11-14）

原generation331文件、230类、5方法span181（prepare116）及19 own slots逐项核准。
A171 transport/A181 supervisor在Provider内部，没有为本层Component/child graph/Tool
receipt/management退役增加完整替代入口。现Slot outer activation/取消/重试、Component
准入、Graph bind/dispose、owner stage/commit/dispose与assembly cleanup都已直接复用。

当前5关键整源与首次持久A38记载的throughA63生产checkpoint `9a5285723`逐字同；
CodeAssembly及本链ComponentHost方法AST同。只证明该生产切点至今的实物稳定，
不冒A38原型字节比较；旧树外原型现机有界搜索未找到，Code−164/Core306/系统+142
仅保KD009§16文档历史账，不当当前重算。新OwnerPublication语义也非drop-in：同步
publish、flag-before-close、close失败跳过starts、partial dispose/management与原parent
workspace dispose=None均须保留。一次owner.bind状态命令不能提前或当纯factory。

三视角据实际接口不重造旧mixin/小starts或_run_sync helper，不假整230可删或永久领域
下界；CLA0原constructor精确定位条件保持。无新原型/运行/生产/测试改动，完整Goal
不因旧artifact缺失阻塞。树外`a188-deferred-lsp-generation`保当前API/历史生产对照及
三报告；当前2059源仍同A187，Code110470/Harness364378/HarnessWork8332/全659754。
转不同完整实际IO：interactive Goal的bounded workspace_snapshot64和repository task
inventory20，先核原Workspace API与各自Git/fallback/hash/错误合同及全部适配成本，
不合并不同状态/不引mode parser或再计已共享snapshot store。


## A187 完整Goal资源寿命归原Session Goal（2026-11-14）

接A186领域门面审计的另一真实闭包：九个完整生命周期程序（方法span70）及18原字段
归原HarnessWork Session Goal固定same-self base，Scope仍own attached outer Task/stage，
Code保领域命令/构造catch、两个原SDK dispose叶及task名。0第二状态owner/phase表/T，
1窄Session role；retained fallbackTask、具体资源退役与原flag成功点一起退出Code。

raw Code−88/HarnessWork+138/系统+50，uniform−96/+138/+42，差8格式不作额外迁移。
Harness目录不增仍364378，HarnessWork单列8332。九body逆SDK/task名AST同，22原Code
方法与4原Core定义同；Ctor字段同值但聚合有私dict插序/分配时点/MRO/实现owner/异步
帧变化，未假全ctor/layout同。详见[寿命设计](key-designs/goal-session-lifetime-custody-convergence.md)。

旧三个原模块163过143.97s/7deselect，实际冻结两源后同163过143.17s/7deselect，
0fail/error/skip；151shell+2entry+10frozen兼容，不累计旧163。5模块旧101/actual108
声明callable、各163nodes/326checks的phase/PID路径/SHA/19递归code字段守卫仅父进程。
无新增test/probe/oracle/fixture/gate；原writer/source/observer/取消/outer-finally/owned/
borrowed路线过，不冒逐点复合constructor/cleanup错误图覆盖。实际project mypy/Ruff过；
额外strict generic仍有Core两旧诊断（旧shadow三），不称全strict或全文件format通过。

三设计/实际视角有界接受。当前2059源659754，排GUI4524后655230；Code434源110470、
Harness364378/HarnessWork8332/AppHost19717，C12为25源6929，距15K95470。完整P1–P4、
KD003/KD011仍开放；下一大块先核C13 deferred LSP generation230类/181方法与原A38
处分及A171/A181新Core API，116行prepare和dispose完整寿命一起核，不重迁DeferredSlot
outer engine或原Supervisor，不按整331文件预支收益。


## A186 Repository Goal命令门面完整审计（2026-11-14）

核实际_RepositoryGoal类1192–1395共204行、7方法195行；源码文件1423行，
observations157另属repository政策，不相加预支减量。三个独立源视角确认执行/intent/
Work/cancel/reservation和delegated child release/retry/debt已由原GoalController、
SessionGoalCoordinator/Controller、Scope与Delegation承担。53/81行的大方法保trusted
host verification/review命名空间、内容/身份重放、fresh inventory/full pass、2slot/
closeout预算、pending政策注入口与finally清空；没有尚未共享的独立Task/IO/关闭链。

_repository_busy覆盖Core.advance前的query/准入和child release；Core._advancing/
scope.invoke检查区间、cached绕行及require_current时点不等价。整搬会带领域政策或
宽callback阶段口，busy小helper又不退出完整程序；据实际API不造相同调度包装原型。
A117 cold事实已有owner不重迁，A119是C50库存协调，A172是其它启动范围，不误当本
命令门面过去拒绝。真实取消/重放/未知append/评审冲突/child debt测试只作源导航，
本轮未运行、无新runtime通过或新成本；不是全部195行的永久领域下界或15K不可能证明。

当前生产逐SHA/行仍同A185：Code110558/Harness364378/AppHost19717，全2059源659704，
排GUI4524后655180，距15K95558；生产/测试增删0。树外`a186-repository-goal-command`
保实际owner/API/消费者/历史对照及三报告。完整C12/P1–P4仍开放，转同调用链上另一
真实闭包：CodingGoal未发布构造失败与attached关闭的progress/依赖结清寿命；不把
已共享Scope outer Task/stage或A117原source reader再计迁移收益。


## A185 完整POSIX删除检查点归原Journal（2026-11-14）

原Journal接管replay→start→借用原physical remove→receipt→completion完整27行程序，
原Code准入/offline/confirmation/Desired absent仍先于replay。POSIX完成用remove返回的
terminal renamed；Windows仍用original start，未并引擎/加flag。0新roles/T/状态/锁/catch，
3窄端点与两错误数据全计；CodeOwner−14加CodeJournal说明+1=Code−13/Core+41/系统+28，
raw=uniform，不称第二算法退出或新迁物理IO。完整逆AST及原4Code/13Core方法逐字证据齐。

旧原三模块14过23.54s；冻结3源接入后同14过23.69s，0fail/error/skip。不累计旧14；
原真实删除、absent、renamed/收据前中断后reopen retry、篡改拒绝、Journal阶段与Harness
confirmation/receipt场景覆盖；getter/receipt ctor/ID/compound exit未独立观察，不冒全窗口。
5源旧81/actual82声明callable、各14nodes/28checks，独立phase/PID源码及递归19code字段
守卫仅父进程。无新test/probe/oracle/fixture/gate；实际3源generic mypy/Ruff通过。
三设计/实际视角对相称的原phase权威接管有界接受，详见[私有数据设计](key-designs/private-data-lifecycle-convergence.md#a185-原journal拥有完整posix删除检查点程序)。

当前2059源659704，排GUI4524后655180；Code434源110558/Harness364378/AppHost19717，
C08为31源6678，距15K95558。树外`a185-posix-deletion-checkpoint`保原/冻源、全账、
完整控制流证明、两JUnit与逐PID守卫及三报告。完整P1–P4、KD003/KD011和15K仍开放。
下一候选先核C12 Repository Goal的204行command facade及真实Goal/Work既有owner：
其领域验证/review政策留Code，需找到完整寿命/协调接缝，不按1423整文件或157行
observations政策预支减量，不重迁A117已共享cold facts。


## A184 完整Windows保留快照原型与采用取舍（2026-11-14）

按队列完成110行完整读/状态程序的双源原型，接收候选为既有PackageProduct backup
家族的stateless入口，不给原ArchiveIO实例扩大Product权威。最终Code−72/Core+151/
系统+79，raw与统一格式同；4readonly角色、2新T+R、5窄绑定及全部兼容/格式税计入。
完整控制体退出候选Code成立，但原物理Archive/Restore/Expiry/GC已共享，Code其余
retain/verify/profile依赖仍在，无第二算法或实际依赖退出；三视角审查后Root不采用本形状。
这不是每片必须净减或C08领域下界，不摘status小helper/压行换采用。

首raw+81有scan/close提前退出借用FD的实质scope错误，检查发现后修正并保首稿。
最终整snapshot逆AST包含原With/Try嵌套同、其它三Code方法及原topology逐字同；
严格generic mypy两源、Ruff两源通过。重PM依赖已移新函数内或TYPE_CHECKING，缺省
仅增typing/collections源码边及四角色/两T分配；未测cold闭包。私有_directory_identity
挂点不承诺保持，若采用须把原测试挂到实际tree owner，本轮未改test或运行oracle。
未安装生产、未capture期待、未运行pytest/native，不以静态同态宣称运行接受。

完整成本/失败修正及拒绝理由见[私有数据设计](key-designs/private-data-lifecycle-convergence.md#a184-完整windows保留快照原型不采用)。
生产2059源全部SHA/行同A182/A183，Code110571/Harness364337/AppHost19717；全源
659676、排GUI4524后655152，距15K95571；本轮生产/测试增删0。树外
`a184-windows-backup-retention`保全候选/manifest/源码证明/三评审，方法仍clean local
master0f9bd3ff；fresh origin/main仍4de7d9251，无新增主线需同步。

下一整程序核POSIX delete_confirmed52的约30行checkpoint后缀：replay→start→已共享
physical remove→receipt→completion归原Journal的完整接口/成本。Code原confirmation/
Desired absent准入在replay前，present target完成必须保terminal renamed，不能直接套
Windows executor。不预支减量或把小物理helper当整C08；完整P1–P4、KD003/KD011仍开放。


## A183 managed装配完整接缝复核与下一工作件（2026-11-14）

按整物顺序核C01两实际入口和现有owner。208+198完整函数、两整文件与A112切点
`a5b59ddab`逐字同，相关Source/Materializer/spec/grant接口同；会员Core只多无退休
intents时早退，没有新selection/replay/lease整入口。当前Construction接已选资源，
PackageProduct bootstrap要求不同实际authority，不能冒直接替换。这是有原件对照的
不采用处置，不重做A51完整双程序系统+202（统一结构+208），也不摘helper换新编号。

三独立源码视角核准原try/migration、fresh显式reconcile、disabled关闭、异常翻译、
lease先local/map持有、即时notes与前缀retry custody及惰性源时点仍全部在。
底层IO、durable migration、family和cleanup本已Core；不是把406行判成领域下界。
完整证据与重开条件见[KD009 §28](key-designs/startup-session-assembly-convergence.md#28-a183以a112原件核对完整managed装配当前形状仍不采用)。

下一工作件转C08，31源6691行已按实际操作体盘点。549/510是三个owner合计：
Read195/172、Restore170/161、WindowsBackup184/177；数字仍有效，非单个549行类。
最大的操作体是Windows snapshot110，先作下一整候选的完整接口/成本核实；
expiry recovery102及preview91主要是产品授权join，底层复制/rename/收据事务已Core，
路径/身份读取仍在原点。POSIX delete52中
另有约30行checkpoint调度，排其后；Windows/POSIX的恢复terminal事件不同，不能直接
套原Windows执行入口。restore83已直接调用Core恢复，不重算已有archive/restore。
当前bootstrap实数3626，旧队列2210只是旧范围，不据其整文件承诺可删预算。

生产2059源逐SHA/行同A182，Code110571/Harness364337/AppHost19717；全源659676，
排GUI独立测试4524后655152，距15K95571。生产/测试增删0，未新造候选或执行运行
测试；历史37观察不当本轮新增。树外`a183-managed-assembly`保source/API/历史对照及
三报告；方法clean local master0f9bd3ff。完整P1–P4、KD003/KD011及15K仍开放。


## A182 Catalog只读证据投影归既有Preview模块（2026-11-14）

按整物排序审计原preview271/open122及462方法行，原capture、严格Store与Catalog
已经归Core。只有84行Catalog身份连接及admission/bundle证据投影可完整下沉；
两段直接扩充既有current_preview，使用原实际类型，无新状态、回调、Protocol或框架。
Code保选择、编译、信任政策、open/close寿命、中间after-read/currentness/evidence屏障、
最终DTO与原晚clock/metadata读取；不是whole preview/open或整C10完成。
原七个Code其它方法及原七个Core定义逐字保留，逆展开后非import AST同。

最终Code661→585（−76）/Harness282→397（+115）/系统+39；统一格式为−79/+115/
系统+36，差3行是保留旧Code格式，不能宣称全文件format绿。新增实际类型、导出与
全部适配均已计入。新运行时类型import只在对应投影内，原顶层模块import集合不增；
这是源码事实，不是实测cold加载或IO成本。单producer没有第二算法退出，不称净精简。

改后两项精确source-locator测试先在旧生产运行：原消费者及RCP0/1共26过181.26s。
六项旧观察先capture再fresh只读重放（0.43/0.39s），原期待10789B SHA
`856d4a67061b7dfe2350d8fba3fa247f9cea7a40622fa0e7b8f47cda3ed37115`
冻结后才装候选。覆盖完整投影、三类身份不匹配、after-read失败和admission构造失败；
使用真实Catalog/DTO及受控叶、显式seeded名义Store字段，不称真实Store authority。
currentness/evidence各自失败未独立观察，以原代码保留与逆AST限定证据。

实际原26+旧6共32过224.77s；原Core合同与PLC9另3过47.17s，总35不同项，
0fail/error/skip。仓库显式probe482行、5声明函数，gzip1797B逐字封装原10789B；
Repo6过10.33s是同覆盖复验，不重复计数，受控POSIX模型不冒全平台native证明。
两source-locator净增29测试行，旧pass状态/原assert及其它callable保持，整个测试源码
另计511行、夹具另计字节。没有新CI route、required presence、平台或PR gate。

五actual源103声明callable、六portable源108声明callable均用独立phase/PID的
path/SHA及递归19个code字段守卫；只证明父进程，不替child/native/whole PR。
实际生产mypy、相关Ruff及新区域格式检查过；三独立设计/实际视角有界接受。
树外证据`coding-convergence-resumed-20261114/a182-readonly-product-preview`保留
冻结原件、两稿全成本、操作体退出证明、旧观察、JUnit、逐进程守卫和三评审。

当前2059源659676行（独立GUI测试4524，排除后655152），Code434源110571、
Harness364337、AppHost19717；距15K仍95571。C10为12源5248行；完整P1–P4、
KD003/KD011及15K仍未完成。下批先核C01 managed Base/Capability两完整装配
208+198行及A51/A112原阻断，须有不同且有据的完整接缝，再核C08残留事务。


## A181 完整LSP Supervisor实例寿命归Process（2026-11-14）

完成按key共享启动、实际authorized launch/handle/client、单次协议初始化交接、发布或
失败回滚、stop和retained dispose的完整程序替换，归既有Workspace Process显式
`supervision`子模块。原ProcessHost、AuthorizedProcessLauncher及A171 transport直接
复用，不另计为新收益。Code保实际公开Handle、定义/环境/请求与Client构造、单次
LspClient.initialize、状态/诊断counter及文档退休政策；初始化是实际IO端点，不冒纯函数。
Core没有回借整条_start_runtime，不新增Host/backend/授权、后台restart或通用池配置。

同实例Base.__init__一次拥有原连续10字段，Code在原位置调用super后接其余领域字段，
展开后整个原constructor AST同。完整七程序按实际Code端点逆展开后AST同；6个领域
方法及Handle类逐字同，公开4签名及继承dispose签名同。未声称Supervisor MRO/方法
归属或任意私有热patch不变；实际公开名义类及调用/返回类型保留，Handle仍原3slots。
先解析definition/copy环境再进入try、请求构造仍try内，task name第二次读取仍原点。
保初次waiter取消不丢共享start、stop不阻挡新ensure、只抑制abort/handle close错误而
不抑制后续domain release、全部关闭完成后按原stop-before-runtime顺序报首错，以及
失败dispose仍保原Task/原异常不自动重试。状态128为保护active key的软预算，不改硬限额。

完整正规及统一格式均Code441→325（−116）/Harness新268/系统+152，AppHost0。
4个TypeVar、2个readonly角色、10个protected域hook、晚task-name supplier、实际launcher、
3个文本绑定及公开门面全部计入；Core是protocol-specific owner基类，不是无配置独立服务。
首压长行raw系统+93不是最终收益；Base普通初始化替代原暗中依赖子类初始化的草稿。
单一真实消费者，没有第二FSM退出；本片是完整职责迁移，不声称系统净精简。
A38原件实为另一类CodingDeferredLspGeneration，已澄清其不是本Supervisor既有拒绝。

实际旧LSP目录88过125.08s；恰6个补充观察capture及去capture后fresh重放分别6过
0.45/0.43s，原10070B期待SHA
`6c65c2a9373206048af240787df3efb15594247330d2c16d3241737651f54360`
先冻再装，未用候选生成期待。观察首waiter取消/peer、无client的launch失败、initialize/
abort/文档release错误覆盖、多shutdown错误选择/失败dispose保留、状态软cap和pending
start被stop；公开Handle/签名metadata只附第一例，不计第7例。使用真实原控制/Task和
受控叶，cap例直接布置受控active maps，非129个真实进程或pickle/native证明。

最终实际原88+旧6共94过154.88s，原Process类型及H1/H2/H3边界另9过7.10s：
103个不同用例、0fail/error/skip。显式仓库probe380行，gzip1548B逐字封装原10070B；
Repo6最终过2.04s，不重复累计覆盖。无capture/环境开关/工作区绝对路径或新CI route；
受控POSIX模型仅在Linux运行。新增测试源码380行/夹具字节独立于生产增量。

外部载体放入仓库后Ruff将Code识别为first-party，首次I001只修import分组，
由379→380行；4函数/断言/CASES整AST同，原JSON/两生产SHA均不动，只重放载体6例。

旧5源、actual6源和portable7源分别用phase/PID独立path/SHA/递归19个code字段守卫，
actual94及9的188/18checks核102声明callable，portable6的12checks核106个，回执未并写。
这些只证明各父进程，不替isolated child、全平台native/wheel或全PR。实际两源project/
严格generic mypy、Ruff及全格式均过；旧真实Harness进程/协议/Plugin/Session消费者直接复用。
三独立实际视角对本片有界接受；完整P1–P4、KD003/KD011及≤15K仍未完成。

树外证据`coding-convergence-resumed-20261114/a181-lsp-supervisor-custody`保原源、完整
首稿/正规冻结两源、全税/逆AST、原JSON/capture/readonly、分进程守卫、JUnit及三报告。
当前帧2059源659637（独立GUI测试仍4524，排除后655113），Code434源110647、
Harness364222、AppHost19717，距15K仍95647。C13为21源5263行，非整组最终保留成本。
下一整物为C10只读Product preview，先核已有capture/catalog复用及剩余完整政策适配，
不把462方法行承诺为可删除预算，也不重迁已共享IO。


## A180 完整前台客户端控制及Runner恢复归AppHost（2026-11-14）

按已提交的整物顺序完成G17客户端启动、Mux单次读取/必要创建、UI交接、保留关闭任务、
显式重试及外层Runner/SIGINT/物理债务控制。实际接收者为既有AppHost optional integrations，
复用原HostedForegroundClient进程/协议owner和原terminal runner；没有再建进程管理器，
Mux仍只借client。Code保实际argv/全环境、原stat单次准入、产品scope/theme、ProcessHost
构造政策、公开名义类及薄run/close/execute。两个UI resolver只在原时点导入并返回原
组件/纯Shell构造，不回借Code的启动、关闭或恢复程序。

唯一prefix状态归Core；Code只持有control，不复制Task/Lock/关闭标记。原两个sleep(0)、
30秒原始clock和loop deadline转换、close-before-publication屏障、普通close的同Task/
同deadline/同异常、仅显式retry续预算及public close原两处晚lookup保留。新增Core模块
在首clock/preflight之后、Host构造之前导入；原constructor Shell导入仍在owner之后。
初稿的擦型Shell/cast/终端wrapper、正规化误删Shell导入及Core晚导入窗口均在源码复核
中修正；16行无已证公开ABI的private生产代理也退出，真实测试挂点精准跟到control。

完整生产计量Code377→261（−116）/AppHost新275/系统+159，Harness0；统一格式为
Code428→290（−138）/Core275/系统+137。所有3协议、2个Shell variance变量、factory
别名、两resolver、原始clock预检与公开门面均计入。首未展开稿系统+98、正规早稿+153
及含private代理稿+175均非最终收益。没有第二套运行算法退出，本片是完整职责迁移，
不是系统净精简；Code专属内容未换目录逃避归属计量。

原Code5个领域定义逐字/AST同，5公开签名及原类doc保留。Root另核21项：Core原关闭、
恢复和execute整body同；prepare/run仅两个UI绑定及public close接缝归一化后整AST同。
原19个测试/helper在3个私字段真实owner迁位后整AST同，参数、嵌套体及断言不变。
G17仅容许旧/新精确import组合，450/550预算、stdlib顶层与禁止方向不变；A03只容许
该实际optional consumer，无新required文件、断言覆盖、CI route、平台或阻断条件。

改后消费者在旧生产源码上96过44.94s。6个补充旧观察capture及去capture后fresh重放
各6过（0.22/0.25s），不是12个不同场景。使用真实Code API、真实异步Task和受控
Host/UI叶；假identity/绝对模型路径及一次startup哨兵不冒真实准入/重用/平台证明。
观察原导入调用与受控clock，不称全部cold加载耗时。原11708B JSON SHA
`0f46764e36f75926aee6594b8d29956bec6c76601cbc6c7aeec21adbb211d413`
先冻再装；显式portable载体350测试行无capture/环境开关/工作区绝对路径，gzip999B
逐字封装原期待。消费者另11测试行，总测试源码+361，独立于生产增量；未进自动gate。

最终actual原96+旧观察6共102过65.96s，另原A0/A02/G12/G14/G15/Wave-A及focused
C50架构39过31.79s；141个不同用例、0fail/error/skip。原真实SIGINT、child物理债务、
取消后晚Mux响应和terminal结清测试直接复用。实际两源mypy、7源Ruff通过；外部路径
首Ruff将未安装Core误分third-party，两I001仅要虚假空行，实际包overlay及安装后原
配置均通过，不为外部分类改错导入顺序。旧定义保持逐字，不冒全文件格式绿。

两actual命令都启用五模块path/SHA及递归19个code字段的90声明callable守卫。两个
并行进程写同JSON回执，保留39nodes/78checks只代表最后架构进程，不能充作141项
合计回执；各JUnit独立要求hook通过。portable6另用独立六源/fixture回执6过2.11s，
12checks核94声明callable，不计新增6覆盖。新增定义格式正规，Code五原领域定义保持
旧文本；三独立实际视角确认本片有界收敛，不据此声称native、wheel或全PR通过。

证据在树外`coding-convergence-resumed-20261114/a180-foreground-client-control`，含
原源/旧JSON、全阶段两源、完整成本、旧/新JUnit、消费者逆AST、两次import修正及三报告。
当前帧2058源659485；Code434源110763、Harness363954、AppHost19717，距15K仍95763。
独立GUI测试目录共4524行（gui/tests4271另加gui/web/tests253），排除后654961；
前帧同口径654802，系统仍+159。此前只扣4271的口径少扣253，纠正不计删除收益，
原历史报告保留。C11为26源9362行，整CLI、KD003/KD011及完整P1–P4均仍开放。
下一完整接缝为C13 Supervisor实例寿命，不重迁A171已共享传输，不把384方法行当可删量。


## A179 完整Hosted准备/失败清理归AppHost，共享两attempt控制（2026-11-14）

完成原176行prefix owner及26行construction cleanup的整物替代。Code只留exact请求
准入、实际Product factory绑定、Workspace加载资格、两个领域构造器及admit后sessions
晚投影。加载hook调用已有Catalog.load，并非纯函数；没有回借整段Code构造/清理程序。
AppHost的固定lifecycle实际供prefix与原inner两owner共用，退出两套cleanup_pending/
open/close操作体；两资源scope、各自原Task/Lock和失败债务仍分开。inner保runtime缓存
快返与原发布写入，prefix仍只复用openTask，不把continuity runtime写成AppHostRuntime。

完整“runtime或catalog→始终尝试factory→聚合失败→owned Task结清”归现Core
`_ownership`，G12薄调用和prefix共用。Core保标准库依赖；两个optional caller显式提供
原同一Foundation failure-first join能力，资源操作及Task创建不回借Code。新close-only
typing角色不前取factory.close，原晚lookup保留；不改CloseGroup/DependentCloseChain
不同的failure合同。5字段readonly request/1 ForegroundT、close口/join能力及全部profile
均计成本，没有新状态对象、phase语法、manager、queue或第二authority。
采用范围保实际稳定primitive，不承诺任意私joinalias热替换或effectful类描述符的额外时点。

最终R6 Code−128/AppHost+224/生产系统+96；统一格式Code−129/AppHost+224/系统+95。
六目标源中application逐字恢复原553行；新增一个private integrations实现，另四源变，
其余2052源SHA同。完整准备scope/5字段view/ForeT进`integrations/_continuity_preparation`，
cont只保实际Runtime/inner及共享控制，无回导Prep，也没有第三owner实例或新状态。
Code旧私join操作体及绑定不再执行而退出；初搜索漏掉Foundation probe的动态tuple
消费者，已更正。仅exact旧label解析到真实Core join，HELPERS/CASES/nodeid/原fixture/
断言全保，另6测试行，不冒称零消费者。新显式probe460行含原22模型及原Corecached
检查1项；gzip1805B逐字封装旧38984B期待，raw SHA `03be6abb…ce2b031e`，无capture/
环境切换/绝对路径/新CI route。G13原lease-before-catalog断言另12行仅保旧Code优先、迁位真实Prep查找，全部原assert不变；
测试源码合478行，独立于生产增量。Core旧_void实为13行完整等待循环，并非薄wrapper；
Foundation循环仅多保存/返回结果，sharedclose仍丢弃TaskNone返回，完整逆AST同。该重复
在本完整路径退出，不改A29历史或再计早已共享的runtime/report aliases。

旧22捕获及去capture后重放各22过；旧cached1另过。22用exact CodeRequest类型的
受控字段/NS foreground绕过post-init，检查真实control和完整cleanup，资源leaf受控，
不冒请求校验/平台IO；原78消费者互补实际请求/持久恢复与managed路径。两caller.cancel
真实触达，覆盖失败、重试、并发open、close拒绝发布、lease-last及三cleanup分支。
R3实际79+22+10过后原架构15过/1失败（application587>566）；R4移到ownership仍
101+10过，但原架构15过/1失败（Core引入Foundation）。这两次实质失败均保留；R5
显式join口通过原16项后，补齐直接G13检查又7过/2失败：cont805>675及旧Code方法
source定位失效。R6按原scope拆implementation，使用既有optional integrations包保持
A0根库存；仅迁旧断言的owner查找，原675/566预算、依赖与全部断言均不改。

最终R6原78+portable23共101过，JUnit64.159s；既有join10过1.111s；
原A0/G12/G13/G14全部33架构项过44.855s。合144个不同用例、0fail/skip，
前阶段重复运行不累计。六源与第7repo载体逐case代码字段守卫、两actual类
原14slots/128字节basic size/dict0/weakref0、公开签名及resolved hints按旧metadata对照；
join身份、required kw-only绑定及原Core完整loop等价分别核验。
首次actual carrier因pytest断言重写与plain compile不一致在0测试时退出3，保留记录，
仅用--assert=plain后守卫通过，旧期待/观察未改。literal-empty-slots首次mypy23错误
亦保留；typed empty tuple只表达无存储mixin，布局由上述actual证据证明，非mypy保证。

六实际源mypy、Ruff及新增区域正规格式通过；未改旧定义保持逐字，旧整体格式差异
不冒全format绿。R4→R5 fresh import闭包Code477/Corecontinuity42同集，单独Ownership
移除Foundation两模块回7；仅模块集合，不是IO审计。源与数据schema/公开入口不变，
三独立实际视角及实施owner `/root`作本片有界接受；无native、全PR或完整Goal完成声明。

证据在树外`coding-convergence-resumed-20261114/a179-hosted-continuity-prefix`，含R3/R4/R5
原阶段、预算/依赖/source定位失败、旧源/期待/重建脚本、R6六源清单、终态JUnit和三报告。
历史源帧增一个private module至2057源659326（含GUI测试4271，排除后655055）；
Code434源110879、Harness363954、AppHost19442，距15K仍95879。C02为31源8257行，仍非整组完成；KD003/KD011与
完整P1–P4保持开放。下一完整工作件见优先队列，不以本片代替15K验收。

## A178 Worker完整authority不同接缝原型拒绝，生产不接入（2026-11-14）

按A177大块首位完成四类authority的整物比较，覆盖原892类行/803方法行，未摘局部helper。
先校正旧假设：A169最终原型早已继承ReceiptHistory，直接继承本身不是本片新复用。
新方案保原Code构造与一次History初始化、实际RecordT；改用真实WindowsRecords公共
操作，复用原CurrentOptIn、保3个真实reader契约；4个empty-slots事实基类不搬Code字段、
validator、schema或存量数据。原native/discovery及Windows kwargs读取时序保留；新鲜
历史仍按原Product准入/path/access另构造，不能换成self.read_records。

三版完整文本和SHA均留存。R1 Code−576/Core+949/系统+373；R2单policy hook及领域
product_id/预算数据归位后−592/+944/+352。R3补齐8项真实公开返回注解的原签名/doc
与薄super门面（80行），最终Code−512/Core+944/系统+432，统一格式口径+434。
13源中2份原journal源逐字未变，实际11份修改/新增；所有profile、类型、门面与新API
均计。相对A169+580只降148，不能把14结构端口变3 reader等同为全部适配税消失。

R3全部13实际overlay源project mypy、Ruff及格式通过，可从保留R1逐字重建。
初构建器误读Assign.decorator_list、首mypy的7个搭建错误保留，包括未绑定R及把实际
nominal检查误换成参数化Protocol；均在树外修正，未污染Product或改变旧期望。
静态逆绑定36个原程序，35整body同，1新鲜历史读取展开纯转发后同；3原构造整AST同，
5个Code DTO的字段/方法/schema除4事实基类外同。8个公开返回签名finding已用门面关闭。
原5个Core源71函数/方法AST同，另1个CurrentOptIn方法原AST移位，新增5个Records公共
桥及1个native事实方法；不能将仍被Code兼容override遮住的公共桥计为运行重复退出。

Root在完整原型前保存4个合法旧公开值的wire/字段/签名/slots及pickle；隔离4源value
profile的mypy、旧pickle读取/重编码和wire对照通过，仅为局部数据证据，不证明完整
authority或平台运行。首布局observer遗漏原future annotations编译flag导致字段比较失败，
修正observer后同，未改Product。历史256项仅核原XML及三authority原SHA仍同，不冒新绿。
Windows owner current/revoke及native/borrow退出后复核仍需成本接受后补少量完整事务观察；
没有为被拒形状启动authority行为矩阵，也没有Windows/native或全PR验证声明。

职责和运行视角均确认完整边界改善真实，但4事实契约/6TypeVar/8公开门面及双侧
profile使原892类行变Core752+Code385=1137行；没有另一state authority或运行重复退出。
兼容视角源码层无具体新增阻断不等于运行接受。实施owner `/root`据完整成本决定不采用，
不因已付原型成本接入、不单摘facts/公共桥冒精简。下一项按队列回到完整prefix202行。

树外证据`coding-convergence-resumed-20261114/a178-worker-receipt-authority`保13源R1/R2/R3、
构建器、初错/修正、成本、原值及三独立报告。历史2056源帧仍659230行（含GUI测试
4271行，排除后654959），Coding434源/111007行、Harness363954行、AppHost19218行，
实际新增源码收益0、距15K仍96007行；原型+432均在生产Python中，不受上述测试口径影响。
C07、完整P1–P4、KD003/KD011保持开放，本次拒绝不是不可压缩领域下界或15K冲突证明。

## A177 大块职责重新排序，候选未接入（2026-11-14）

按用户要求重排[实施队列](coding-responsibility-priority.md)，先比较尚在Code的完整
程序、已有owner复用及全成本，不用目录总量或已共享IO作迁移预算。A171/A173/A174/A176
合计Code−680、生产系统+422，主要是职责归位；本次不把这些历史数重复记为新收益。

跨簇比较将Worker四类收据authority的整物设计/成本验证排首：892行类范围、803行方法
定义只是审计范围。新接缝须比较真实ReceiptHistory与Windows Records的直接复用，
连同构造、journal、facade和保留政策计量；A169的14结构端口及系统+580形状仍拒绝。
尚未证明新方案能退出这些成本，不接受新authority、不宣布迁移或净减803行。

Hosted Continuity外层176行owner及26行失败清理列为次项，准备流程由三个真实入口
共用；原AppHost inner attempt与outer catalog准备作用域不同，不能直接合并恢复/关闭。
共享open/close控制的外部草案仅供成本比较，未安装、未完成新旧差分、无新oracle或READY。
旧7文件78项基线通过20.74s；首跑44过/34项托管目录fixture错误保留，原托管准入拒绝
workspace的非私有祖先，使用既有private tmp fixture后同范围通过，未改Product规避校验。

prefix四源外部全文草案实际Code−41/AppHost+213/系统+172；其整文件格式化触及既有
布局，统一格式基线比较为−121/+195/+74，不能将后者称当前生产净值。草案仅Ruff与
格式检查通过，尚无mypy、结构对照或运行验证；保WIP、不安装、不增加源码收益。

本次生产源码保持A176的2056源/659230行，Coding434源/111007行、Harness363954行、
AppHost19218行，距15K仍96007行。树外调查、旧源/SHA与测试记录保存在
`coding-convergence-resumed-20261114/a177-cross-entry-control`；候选不计生产收益，
无新PR gate。完整P1–P4、KD003/KD011及15K目标继续开放。

## A176 完整Session profile退休归原AgentProductSession（2026-11-14）

按优先队列完成原Code113行关闭程序的完整替代，而非分段close helper。新protected
`AgentProductSession._retire_session_profile_owners`保同self，复用实际RegistrationLease、
两类OwnerPublication、PublishedCompositionCleanup、Graph/Sandbox及DeferredCapabilitySlot。
仅BaseAssembly的management_lease存在性/close用1只读小Protocol；6字面字段名映射原位置，
1诊断prefix、2个纯状态clear/read hook，无新Task/锁/实例/TypeVar/phase对象或阶段回调池。
Core调用原management cleanup，Code不回借通用IO程序。BaseAssembly.close19行仍Code
现有依赖，本批不计已迁，不据此关闭C01/C15整组；A174原收益不重复计。

完整body逆字段名/diagnostics/casts/hook/原callee后AST同，Code其余48方法及Core原83方法
（含constructor和原profile atomic wrapper）均同；class bases/公开SDK入口不变。Deferred泛型
cast仅局部读取close，未读/写CandidateT、activate或修改shared泛型方差，未新增nominal检查。
Code2016→1921（−95）、Core2904→3068（+164）、生产系统+69，raw/统一Ruff同值，所有
接口、参数、标签、typing与hooks均计；属完整职责归位，非系统净精简。

新Core helper显式晚调用原AgentProductSession._dispose_session_runtime_profile(self)。
原Code super当前解析正是该方法；新词法super会错误跳过它去Adapter，self虚调用则递归。
原Core方法仍创建owned-model-call Task并atomic join，defaultCore路径/constructor不变，
仅显式绑定profile用新helper。当前MRO/实际classpatch挂点保持，不保证任意注入MI/私反射。
两字段清点分开：child.close成功才清access并晚读management cleanup（其失败仍停后序）；
cap证据/退休/资格确认/management/private cleanup全成功才清capture与access。首child/management
错误立即停；worker/原Core错误聚首错但仍尝试证据/base/Sandbox，不放宽发布退休资格。
Parent classmethod和cap publication等仍在原点读，kwargs顺序、Sandbox重复direct读取、
错误identity/cause/context/notes及原错误覆盖行为不加修复或新guard。

R1/R2外部拼接中曾出现hook返回未使用、读取不存在字段的类型错误，已修且保原件/log，
未装入Product。正规两actual-module路径project mypy、显式Product pyproject Ruff及新增区域
正规格式通过后freeze。旧原消费者8文件301过/371.88s，含原56项receipt发布冻结probe，
36原warnings/0skip。新旧观察先119捕获，首observer错误将Base.close合法2次lease读取混同
资格读取，初118过/1fail保留；区分实际close作用域后原119过/25.75s，再单独加晚parent
替换1项/3.61s，原119期待不重录，最终120无capture旧源重放过/14.42s。
逐case旧两路径/SHA与3函数编译字段守卫核同，明确READY才接入；误猜期待文件名曾令
Root安装脚本在任何写入前FileNotFound，改为实际文件验SHA后才写，未污染生产。

120场景含28故障点及精确retry、早停/后续继续/短路、2clear点、晚字段/parent替换、
真实Task.cancel与notes顺序；Base/Cap原cleanup方法、CorePublication与Receipt/Disposal DTO真，
effect leaves及parent受控。新120两pub均装tuple receipts，只验证本程序的方法/flags/顺序，
不冒cap分组wire；原56互补实际group合同。actual联合421过/501.21s（301+120）、同原36warnings/0skip；
持久120再过/12.40s，不累计为541不同覆盖。既有模型关闭/依赖无环等12架构项过/220.01s。
源码/期待/载体保在树外
`coding-convergence-resumed-20261114/a176-session-profile-retirement`，完整Runtime/native/
全部调度交错不由这些受控对照证明。

持久625行显式probe、13190B gzip另计，不改默认发现、门禁或平台。解压899712B逐字旧
SHA1fc0ec6b32cd…期待，helpers/classes/120cases/分类与完整断言AST保；仅去oldguard/capture、
改gzip读取与正规import/格式。两实际源同进程路径/SHA/递归17code字段及typed constants
由外置guard核；probe只记磁盘SHA配AST，非编译载体身份保证，private实现globals/frame位置会变。
实际两源project mypy、3Python Ruff、Code与probe整格式通过，Core旧主体布局保留。
6文档相对链接、9项文档检查和依赖freshness通过；无PR门禁/默认发现/平台变化。
新进程模块集Code1168→1168同集、Core952→953仅多原composition_cleanup，
仅模块集合事实，不冒无导入IO/冷启动耗时结论。

2056原生产源帧仅两源改、2054其余SHA同，434Code111007，Harness363954（Python363605+
原资源349），AppHost19218，历史系统659230，剔GUI测试4271后654959；C15为2源1947。
距≤15K仍96007。完整profile链已迁，领域与BaseAssembly依赖未冒成迁移/下界；C01/C15、
KD003/KD011与全P1–P4仍open，完整Goal active。A175的model-only authority提议未采用。
三独立设计/实际视角均无剩余具体阻断，实施owner核最终源码帧、精确421节点并集、
原期待与受保护lane状态后有界接受本批并作本地交付。完整PR矩阵未跑。

## A174 根运行时关闭与Continuity完整绑定寿命归原owner（2026-11-14）

沿大块优先队列核113/75两链，未用统一CloseGroup/phase框架掩盖不同失败屏障。
本批接原Root75完整关闭及两drain进既有AgentProductSessionRuntime：原fields同self，
直接复用实际TranscriptFactory、准备ledger、history settlement、planning与selection；
仅2窄关闭Protocol、0新TypeVar/状态/Task/manager。Code保公开入口、原lazy import及
error profile。Core默认public dispose/constructor及其余原方法不变，protected程序只给
已绑定原owner fields的profile；原当前MRO解析super与新程序解析到同一ProductSessionRuntime
方法，不承诺任意MI/私热替换/traceback frame位置。原完整程序与公开签名逆AST同。

进一步关闭实际依赖接缝：Continuity composition.dispose/shutdown、reservation.retry_cleanup、
外层atomic retry/shutdown/identity-delete共6段完整程序，归原Continuity私有binding lifetime。
Code两dataclass保12/5个实际字段、构造签名与class FQN；本六程序的Code适配仅留slot名/
actual nominal types/error和base cleanup code政策。原类型全为实际Core Hub/Publication/binder/binding/generation/
pending-cleanup，未回借Code Task/slot程序。2普通方法基类无ctor/第二state；原Code非slots，
新旧单dict/weakref布局同，实际数据-only pickle roundtrip与字段/flags由固定观察复核。
继承后的实现method.module/qualname/私globals会变，不声称全反射/任意方法pickle ABI相同。

Root raw Code780→713（−67）、Core636→754（+118），系统+51；Continuity Code1298→1212
（−86，含1行导入布局）、Core新增183，系统+97。合计Code−153/Core+301/生产系统+148，适配/类型/政策均计。
统一Ruff两边口径为Code−162/Core+301/系统+139；9行差为旧布局，未增记删量。属完整寿命
权威归位，非系统净精简或第二引擎去重。原6body逆政策后同、其余25顶层定义同；普通base
是R1空slots的7项写field类型错误后的修正，不以cast/ignore隐藏类型或增加状态视图池。

Root selection.fence/factory._on_loop/准备drain仍在聚错catch外；factory.fence错误可由drain
失败覆盖。super失败立即保留全部后续依赖，成功后planning/history/factory/Continuity/
selection按原顺序继续且保首异常identity与notes。Composition仅Hub/Publication和binder
成功才记_core_shutdown，owned cleanup成功才记后两flag；reservation逐BaseException记codes
并继续，只清成功引用。外取消仅owned Task实成功/空codes才按当前slot identity删binding；
unknown/foreign仍按actual Code类型拒绝，不用新base放宽。Task-creation拒绝旧quirk保，未测。

原9文件基线265过/511.61s、36原warnings、0skip；原实际程序另冻结55项，逐case pin旧
路径/SHA/9callables编译字段。Capture55过/11.33s后无capture只读旧replay55过/4.90s，
明确READY后才安装。R2 actual联合320过/465.48s（265+55）、同36warnings/0skip。收尾actual项目Ruff发现外置
默认配置的import分组差异，按项目isort修正；nonimport整AST/导入成员同，−1行只计排版。
R2原物/manifest/320/55/guard另存历史，R3 final相同320过/462.20s（JUnit462.190s），
仍同36warnings/0skip，不把前后640累计为不同覆盖。
23 Root、9composition、8reservation、15outer固定场景含10项真实Task.cancel/11次调用、
错误identity/cause/context/notes、早停/尾部继续/重试、3flags/清引用、slot替换和删除错误。
依赖/super受控，实际FS/原owner由265项互补，不外推完整Graph/native/所有调度交错。

持久663行显式probe+2586B gzip另列，不加入默认发现/门禁。解压35820B逐字原SHA
3d2e1b90de74…期待；55cases/完整断言保，仅正规import/格式及删1条未读空dict局部，逆插后
nonimport AST同。R2持久55通过，R3最终同55再次通过（日志0.40s/JUnit7.786s），不重复累计为375独立覆盖。
同进程守卫核4实际模块路径/SHA/递归17code字段；probe只记磁盘SHA配AST证明，不称编译
载体身份守卫。新进程模块集Root1174→1174同、Continuity658→659仅新lifetime模块，
仅模块集合事实，不扩成导入IO审计。初守卫因未unwrap标准contextmanager在sessionstart退出3/0tests，修观察器后
通过，Product/期待未改，失败日志保。原两Runtime全文件额外泛型严格检查2项旧缺参前后同；
项目配置4源mypy及5源Ruff检查通过；Continuity两源/探针3文件整格式通过，原两Runtime
保既有主体布局。相关既有架构12项通过/65.20s，无约束或门禁更改。最初Root extra-strict新增Factory非导出root导入已改为真实子模块
TYPE_CHECKING来源；探索失败保留，不冒全项目strict通过或用无关类型修复粉饰。

2056生产源帧核：仅3旧源改/1新Core，2052其余原源SHA同，子Session113原源同仍开放。
434 Code111102，Harness363790（Python897源363441+资源349），AppHost19218；历史系统
659161，剔GUI测试4271后654890。C04为2源2809、C17为3源837，距≤15K仍96102。
[优先队列](coding-responsibility-priority.md)将本两整块列完成，剩113链继续设计；KD003/
KD011不变，C04/C17及P1–P4没有整体关闭，未建立不可压缩领域下界。

树外证据`coding-convergence-resumed-20261114/a174-session-retirement`保完整原型/成本/
Source帧/旧观察/探索失败/联合JUnit/三独立设计与实际报告。原Session及Continuity边界
同步记录真实owner；本地方法仍master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。
完整PR矩阵未跑，Goal active；本批经三视角及实施owner有界接受后本地交付。

## A173 完整配置兼容发布authority归Config；按真实程序重排（2026-11-14）

A173核实HostedCatalog943行：canonical list/open/create/discovery与candidate custody已
在A80–A85的AppHost/Transcript，不能整搬重计或用摘要替严格读取。按真实可迁移性，
本批接入完整Legacy compatibility authority：cache/global bind锁、issuer身份、writer与
projection注册、跨workspace聚合、Condition/deque、逐请求receipt/等待/BaseException及
失败后继续drain，统一归原Config agent LegacyProjection owner，仍同一个registry self。
Code私有typed profile只给writer构造、layout读取、既有领域guard；保公开Writer/Error、
迁移准入、领域capture/projection及原缺fence政策。回调不是全部纯函数，已共享的IO不重计。

直接复用原Config SettingsManager fence/publisher与typed LegacyProjection；普通Config
通知队列的origin drainer/Exception/BaseException合同不同，未代换或加入新queue mode。
新私有模块只扩原owner，无第二状态/日志/DTO、0Protocol/2TypeVar。Code317→159（−158），
Core新增246，系统+88，raw与统一Ruff同值；所有profile/hook/error/fallback适配已计。
收益是完整权威与线程寿命归位，不宣称系统去重。原Writer/Error定义及cache常量/exports
逐字不变，公开binder参数/返回AST同，5方法及完整binder逆hook/label后body同，原字段/
default factory/顺序同；不保证继承方法的私global、frame或任意私反射位置不变。

旧5文件初始134过/5平台skip/1原continuity prepare失败；同原源码使用既有私有tmp fixture
focused1过，再建立整组135过/5skip的相同fixture基线14.85s，保留初失败不改Product。
原实际程序另捕获29项并冻结：真实Condition/Event/Thread、多caller等待与同error对象、
BaseException不丢tail、revision单侧退回/聚合、不rollback、writer身份、guard snapshot、
cache冲突/占用与rollback；真实SettingsManager通知重入配受控领域capture。原source/
递归编译函数守卫通过。旧JSON数组与运行tuple的载体差异曾使只读replay13失败，修输出
JSON往返规范化后原期待字节不变，旧29过2.60s。晚启动的一次旧守卫在安装后拒绝29项，
均未进入observe，单独保留，不能计旧或新行为失败/成功；不覆盖有效旧记录。

actual联合163过/5skip/1旧完整errorcode字面量定位失败15.77s；相同原失败节点按Code
prefix与Core suffix实际位置协调后1过。合计164独立通过节点，未假称重跑整组全绿。
原另一个registry位置断言也仅跟随整物接收源；旧pass形态先短路，不读新Core，保持原
10节点/91assert和route/scanner，未增加required文件或PR gate。默认probe发现不变。
持久457行显式probe与1859B gzip另列；解压37743B逐字原da420a34932e…期待。原观察/
分类/比较保，去capture/old路径；显式29项通过（日志0.39s/JUnit2.423s），不与前后29重复计数。同进程守卫
pin两实际模块路径/SHA/递归编译函数及fixture/probe身份；冷启动模块集只多新registry，
仅模块集合事实，不扩大为导入IO审计。Error.code额外断言只有旧静态及actual运行支持，
不称旧29已含。真实journal/FS仍由原消费者回归覆盖，受控对照不是全平台/native证明。

2055生产源全SHA核仅Code兼容模块改变、新增Core1，其余2053原源不变。Code434源
111255，Harness363489（Python363140+原资源349），AppHost19218，历史系统659013，
剔除GUI测试4271后654742；C01为22源12616行，距≤15K仍96255。新测试另计不混生产量。
[优先队列](coding-responsibility-priority.md)已将A171/A173列完成，下一整块为两条关闭
失败保留链，再核跨入口未共享协调；A169当前shape拒绝放后，A170/Hosted已共享池不再
整搬。没有可删量承诺，不据这批建立领域下界，P1–P4及完整Goal仍active。

证据在树外`coding-convergence-resumed-20261114/a173-hosted-catalog-compatibility`，含整物、
全源码帧、旧观察/失败/来源、实际测试、成本与三独立设计/实际评审；本地架构方法仍为
master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e，不宣称upstream同步。完整PR矩阵未跑。
三独立设计/实际视角无剩余阻断；实施owner核完整帧、真实JUnit与保留边界，有界接受本批。
实际两源mypy、4Python Ruff/format、9项文档、6文档相对链接与依赖freshness通过。

## A171 完整进程传输归Process；A170/A172整池实查（2026-11-14）

按实际可迁移性推进完整工作件：A170调查inventory/snapshot712及邻接证据19源，确认原
SnapshotEvidenceStore已own root/bundle/member/list/recheck/finally；Code剩存量支持政策、
错误先序及薄fence绑定，无新FD envelope。A172逐查C01/C15/C17的27源15720行，与
A168源同；主构造/Task/Slot机制已共享，两段113/75行关闭协调与兼容发布队列仍明确
open，现有关闭组/队列不等价。两调查不造新框架、不把712/15720整组判永久保留，收益0。

真正可迁移的A171整块为原LspClient的stream buffer、唯一write/lifecycle锁、pending
Future与ID、reader Task、request metrics、framing、response correlation、timeout/cancel、
abort/shutdown/reader与handle结清。归原`harness.workspace.process`中具体
`ContentLengthJsonRpcProcessTransport`，仍同一个LspClient self，没有第二状态或新
manager。直接复用原ProcessHandle和A154 exit waiter，旧waiter不重计；0新Protocol/
TypeVar/DTO，1具体owner。Code保初始化、诊断、配置/服务器请求、ContentModified
重试、LSP shutdown/exit握手及公开错误类/接口；三个窄domain hooks不回借通用IO循环。

最终Code510→236（−274）、Core新增391，系统+117，统一Ruff同值。初R1+112保历史；
R2多5行使Code显式绑定`$/cancelRequest`，Core仅声明所需peer convention，不把LSP
extension称JSON-RPC标准；另明确基类供协议子类使用，没有standalone public request/
start或RPC服务声称。无root-package reexport，独立public json_rpc模块是有据的技术
边界扩充；[Process边界](process-hosting-boundary.md)明确细化原H1/H3 deferral，Host/
spawn/Sandbox/launch权限及原root exports不变，LSP语义仍Code。不改门禁或默认发现。

接入前原非live/非host-runtime LSP88过/116.86s。旧实际client另冻结35项/1.18s：
fragment/concat/budget/invalid帧、correlation、Future状态、timeout、写阶段及wait阶段
真实Task.cancel、reader取消、EOF/错误、closed-abort与close/settle复合异常。IO handle
受控；只将实际_request函数globals.time替为FakeClock，不改stdlib或loop clock。
原有header cap/重复Length语法、EOF不主动close、settle异常覆盖且跳过末state更新等
行为均保，不在迁移中修旧quirk。未穷举重复cancel/taskfactory异常/全部帧组合，非native
子进程与全平台证明；原88覆盖完整LSP上层互补，不将35当全套协议验证。

实际联合126过/124.79s（88+35+原3个Process边界）；before/after/持久35均为同覆盖，
不重复累计。342行显式probe与1859B gzip另列，解压逐字等原28431B观察，主程序/
CASES/断言同，观察后的自有资源teardown等价改suppress；无capture模式。15项public
接口（解析继承）静态shape保，19body逆变换、ctor4赋值组及时序/start helper展开同。
正规strict mypy old1/actual2、Ruff与整两源format通过；来源守卫pin实际task路径/两SHA
及递归code字段。不是候选完整ABI/pickle实证，也未运行完整PR矩阵。

old clean41b worktree与actual各新进程冷模块集合：Process root118→118同集，client
268→269只多json_rpc；仅模块集合事实，不扩大为无任何导入IO的审计结论。Code真实
class/FQN/错误类型保，继承方法的私定位/traceback frames及私global别名不承诺不变。
三设计/实际视角分别核ownership、失败与数据/接口，实施owner有界接受本批。

2054生产源码帧（原2053+新Core1）全SHA核：仅client改变并新增json_rpc，其余2052原源
不变。434 Code清单全行重核；Code111413，Harness363243（Python362894+原资源349），
AppHost19218，历史系统658925，剔除GUI测试4271后654654；C13为21文件5379行。
距≤15K仍96413，完整P1–P4及Goal active。A169整authority+580拒绝保持，不预支其
−543；本批虽Code薄化，也不称系统净精简。树外a170/a171/a172保存调查、整物、旧观察、
源码帧、类型检查及独立评审；架构方法仍本地master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。

## A169 完整Worker authority原型拒绝；转第二大块（2026-11-14）

按大块优先队列，已对整个两平台receipt authority与Windows opt-in邻接133行构建
完整外部原型，非A166四读方法mixin。保同一个self，接签发、witness、payload/native/
manifest读取、撤销、admission、两个异序derive、Windows opt-in读写及open/history尾部；
原ReceiptHistory/WindowsRecords/native custody直接复用。现有Code领域policy及其一个
窄Runtime currentness检查保原时点，不拆多阶段框架；所有Code DTO与政策仍计Code。

完整三Code原1497→954（POSIX889→580、Windows475→253、WinOptIn133→121），
Code−543、新Core1123，**系统+580**，raw与统一Ruff口径同。14个结构端口、3 TypeVar、
4个实现基类加必要Code名义类型/构造桥，仍带来显著接口税。已移除无依据的标准Core
返回own-method反射壳，改直接继承真实ReceiptHistory/typed类绑定后依旧如此。
虽然完整职责位置改善，却没有新重复算法或第二持久/状态机制退出，也无足够实际依赖
简化抵消成本；三独立视角及实施owner拒绝当前shape，不安装、不以局部helper救活。
此拒绝不证明整个authority不能下沉，也不关闭C07或完整Goal。

候选四源正规Ruff与mypy（follow-imports=silent、disallow-any-generics）通过；35项
逆binding body对照、9项显式特殊边界与13个未改定义有静态证据。未运行候选，未声称
cold/MRO/pickle/完整ABI通过；不把类型通过当架构价值通过。原型、全部接口成本、
脚本与三评审保树外`a169-worker-product-authority/whole-prototype/`，拒绝收益0。

迁移前基线发现旧A165显式kill-switch探针在A167之后仍patch已退出的Windows.sha256
私有alias，原206组合160过/46项setup失败；原失败保留。现在只对选中owner实际
_latch_kill_switch.__globals__取原canonical/hash并setitem注故障，避免两模块别名假设。
兼容复核确认逆掉两hook绑定块后整probe AST同、assert序列及46项gzip期待字节同，
未恢复生产无用import或放宽期待。修后原206过/26.76s；额外原签发排序/真实rooted
access/checkpoint/V2路线50过/5.50s，256独立node无交叠，不把原失败计成功覆盖。
这是解除大块验证阻断的载体修复，不计为生产精简；默认发现/门禁/路由不变。

2053份生产源逐SHA核对与A168完全相同；当前Code111687/Harness362852/AppHost19218、
历史系统658808，Code距≤15K仍96687。本批生产变化0，不预支候选−543收益。保完整
P1–P4、C07及待确认边界；按[优先队列](coding-responsibility-priority.md)转向第二工作件
inventory/snapshot完整证据链，先核真实通用程序与原owner，不整搬Code存量分类政策。

## A168 完整Legacy Source custody归Resources；三seed泛化拒绝（2026-11-14）

用户进一步要求优先大块可迁移职责；已建立[实施优先队列](coding-responsibility-priority.md)。下一主工作件为完整Worker Product收据authority，不以局部helper去重替代；涉及行数不预支为可删量。

大职责实查未发现bootstrap/C10选择可直接替代的新大入口：构造、租约、普通恢复、修复与
Plugin审批/清理机制已经共享，不重记收益。三条完整inert seed构造原型为保原求值顺序，
需18个惰性generator；Code+24/Core+36/系统+60，虽静态通过仍拒绝。未接入、不计收益；
不据本次未找到drop-in就把整簇认定为不可精简的领域下界。

实际接入完整原Source重捕获→bounded scan→Parser→RevisionStore→同handle验证/读取→
Wheel→末verify→Code值构造→handle.close→stage chmod/remove程序，归已有Resources
`plugin_lifecycle._exact_product_source`。Code仍保POSIX/ID/digest/dependency closure准入、
公开签名与原九字段DTO；选择、信任、审批和Product发布仍由原调用者负责。Core不回调
Code IO，在原两层finally保护的try内通过准确8str+bytes tuple交一次末端值构造。

同一原owner内，installed与legacy两个真实Wheel builder共用RECORD/ZIP序列化；
保原CSV行序/编码/空self行/固定ZIP时间、ZIP_STORED及mode。installed全0644；legacy
仍在各member写入前才lstat自身prefix成员的执行位。record-name getter使installed原
spec.dist_info在hash行循环后读取，legacy仍先在原点构字符串。没有新class/Protocol/
状态机，只有1 TypeVar及两个窄末端投影；未把Parser/RevisionStore原复用重计新收益。
原legacy namespace/固定安全预算是支持的Source artifact格式，非Coding选择政策。

Code273→92（−181）、Core356→590（+234），系统+53，统一Ruff口径亦+53；是职责
归位兼双核去重，**不是系统源码精简**。初A稿+36、严格tuple B稿+50均保历史，不拿
较低成本当最终值；3个only-recapture imports局部化避免installed冷依赖。三个冷入口
（仅loushang模块集合）Code2、legacy module52、exact source63前后同集。新增显式
probe与两个gzip另列，不混入2053生产源码帧或声称原Wheel全字节已保存。

接入前原真实local_wheel7过，旧完整IO管线20项冻结（3成功、17阶段/复合故障）1.15s，
installed三种原artifact的长度/SHA冻结。接入后联合138过/144.13s，包含这23项、原
local/builtin Wheel、inventory/lock/policy reopen/binding四真实消费者文件与原架构检查。
模型使用真实filesystem/Parser/RevisionStore/ZIP，published handle和stdlib/constructor
端口注故障；记录FQN/notes/cause/context、先错、handle关闭及stage状态。注入的自身
泄漏在观察后显式结清。取消是writestr端口抛CancelledError，非Task.cancel；非所有
stream-exit/Zip.exit/lstat竞态/电源失败穷举，也非Windows原生验证。持久23重放属于
相同覆盖，不与before/隔离/包装重复累计。新probe限定POSIX，未加入默认发现或PR路由。

隔离首轮90过/1失败，失败仅通用架构扫描已发现的新verified_open_file:handle位置
未登记。第一版全局必需行虽focused通过，评审指出它新增必需存在条件，未接任务树。
最终沿同检查已有模式：仅精确新site实际存在时局部登记已有ExactProductSourceFiles
owner/count1；缺site时旧expected完全原样，原owner全集、scanner、断言及路由均不改。
它增加精确允许范围，不增加merge阻断条件；mandatory实验保为拒绝证据，不当采用。

正规两源mypy before/isolated/actual通过，Ruff与来源守卫核实际task路径、两SHA及递归
compiled code字段；shadow-file mypy曾进程139无诊断，保为工具失败，未反复重试，
改真实隔离路径取得有效结果。原完整PR矩阵未运行。公开DTO定义、wire字段和返回
身份保留；helper栈帧/私有函数归属改变，不承诺任意旧私有alias猴补或逐字traceback。

三设计/实际视角核资源寿命、复用、数据兼容与门禁范围后有界接受；沿本地方法master
`0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`，不复制方法或声称上游同步。
2053源帧仅2源变化；434 Code清单全行重核，当前Code111687、Harness362852
（Python362503+原资源349）、AppHost19218、历史系统658808，剔除GUI测试4271后
654537；C09为34文件/9265行。距≤15K仍96687，完整P1–P4/Goal active，剩余选择、
分类、授权及恢复合同继续逐路径处置。树外`coding-convergence-resumed-20261114/`
下`a168-large-owner-paths/`保完整候选/原始期望、失败、清单、cold与独立评审。

## A167 读取族重复程序归一；A166泛型移入拒绝（2026-11-14）

A166曾把四个Linux读取操作移入新Core mixin，并让Windows复用capture；全部适配计入后
Code−149/Core+283/系统+134。三个设计视角认为主要是操作体迁移，新增4协议、2mixin与
类型绑定未换来足够实际共享。隔离原型mypy还发现reader被放宽为object的1项错误；
未运行或接受该原型，核清仅自身3文件后正常移除隔离worktree/branch。主任务未采用，收益0。

A167直接扩充既有owner：Linux reader/receipt前置检查与GC内native读取各共用一份；
原Code authority承接Windows原capture程序，供两Linux位置及Windows复用；Core原
PackageProduct candidate增加`_read_product_selected_worker_payload_facts`，供3处取得
已验证candidate/configuration/entrypoint/body。没有新class/Protocol/generic/MRO或状态。
Code原authority共用顺序`!=`比较；前两项if取truth，末项bool取truth，保持各一次，
不改成相反比较。Core仍只供事实，不接管GC、receipt、opt-in或native授权。

原公开流程继续决定guard/重验/错误顺序及payload构造：Linux payload保4次witness、
runtime binding保2次且在payload校验前读opt-in；Windows原两流程及公开backend读取不改。
公开签名/doc/DTO/导出不变。helper增加栈帧，私有capture方法改为继承；verifier/hash
实际调用点归各自新owner，不承诺任意旧私有alias猴补或逐字traceback兼容。

最终POSIX896→889（−7）、Windows511→475（−36）、Core375→397（+22），
Code−43/Core+22/系统−21。初始候选原始−36含15行排版压缩，已展开受影响span，
不计作精简收益；三模块AST与初候选相同，同Ruff格式计量亦−21。Windows原两处
无关格式债务净0保留，不宣称整文件format全绿。新显式probe360行与fixture3330B
另外列示，不混入2053生产源码帧的净值；gzip解压逐字等原132650B观察JSON。

接入前实际旧七公开flow冻结159项（152单项加7复合），另真实Product valid事务1过/25s。
各单项覆盖每次witness失效、嵌套GC、native/三capture错误、取消、pin变化、候选/manifest/
configuration/body、hash/config/artifact、opt-in与DTO构造拒绝。复合项固定opt-in提前读取、
constructor与末witness、native/catalog/capture等首错。真实receipt/policy/config/payload DTO，
但GC/runtime/native/verifier/current_witness等边界受控；Windows非原生验证，取消为端口
抛CancelledError；富比较single-truth仅有静态语义证据，动态模型使用普通字符串。

最终联合160过（159固定观察+原真实Product1），旧期待未重录；before/after与显式probe
159复验均为相同覆盖，不累加。三源scoped mypy before/after、Ruff及静态AST逆展开通过。
来源守卫pin实际taskroot下3模块path/SHA，递归比较实际callable代码字段与常量（含line/
exception table）。首轮新增守卫错用marshal字节，因字符串驻留编码误拒未变Protocol，
在收集前停止；保原失败，改为字段比较，未改Product/旧期待。格式成本脚本最初假定
raw/uniform净值相同的断言亦保为工具错误，现记录真实计量。完整PR矩阵未运行。

三设计/实际视角分别核职责复用、运行失败、数据兼容；本批有界接受，根owner仍承担
合并前最终验证。架构方法查本地干净master `0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`，
只本地查阅，不声称上游同步。未改默认发现/PR gate/workflow/platform matrix。
现有显式probe可复验，不以放宽既有期待换绿。

2053源码帧仅3源改变，其余2050源SHA原样；434份Code清单全行重核。当前Code111868、
Harness362618（Python362269+原资源349）、AppHost19218、历史系统658755，剔除GUI
测试4271后654484；C07为112文件/21132行。完整P1–P4及≤15K仍未完成，差96868行；
A167消除真实重复但不声称整receipt读取族已下沉，A166不能借改名再次当成果。
树外`coding-convergence-resumed-20261114/a167-worker-read-kernels/`保候选/原件、旧观察、
源码帧、格式成本、失败及修正和评审。当前仍需核定完整receipt authority与平台政策边界，
并继续处理其余职责簇；已有共享直接复用，不重复开发或计入收益。

## A165 两平台完整kill-switch事务去重（2026-11-14）

A164找到两份真实重复：POSIX与Windows receipt owner均执行expected-generation
准入→GC写guard/根currentness→current decision→精确revoke重放→CAS→同canonical
hash operation ID→撤销→返回kill generation。现整段只留在原Coding receipt authority。
Code产品政策继续归Code，不为这条单域政策增加Core框架、profile或状态机。

两公开方法保签名、docstring及各自ValueError文案，只传原末端mutation：POSIX
change(action="revoke", opt_in=None)，Windows revoke。lambda是原effectful写口，
不称pure，也不参与选择/读取/循环/清理。传raw decision以保mutation method lookup
之后才读generation；不提前绑定_opt_in或预取generation。with范围、短路首错、
opID及失败后同操作重试保持。增加helper/lambda内部frame；Windows原实现使用的
canonical_json_bytes进口退出，不承诺任意私有alias反射或单点monkeypatch保持。

实际POSIX880→896（+16）、Windows542→511（−31），Code/系统净−15、Core0；
包括全部typing、lambda和import清理。统一同一Ruff格式后的净值也为−15，不将
原40行操作体当净删除预算。2053源帧仅两Code源变，其余2051源SHA原样；434份
当前Code清单逐项核对。Code111911、Harness362596、AppHost19218，历史系统658776，
剔除GUI测试后654505；C07当前21175行，距15K仍96911，完整Goal未完成。

原真实Product valid事务先1过/22.02s；修改前从实际两平台方法冻结46观察，每平台
23项。含严格整数/invalid-before-guard、absent/replay/stale、GC/根/read/hash/mutation
故障、提交后报错/guard退出报错再重试只写一次、mutation查找优先于generation getter。
正常记录用原真实DTO/create/hash，GC和journal effects受控；“提交”是模型状态更新，
不当成真实磁盘断电恢复，Windows模型不当native验证，取消是端口抛CancelledError。

实际联合127过：原Product1、原OptIn持久日志7、原Activation73、冻结观察46；
before1/46不重复累计。两个actual module路径/SHA、三个函数编译代码对象和line/
exception table、公开签名及异常类型identity守卫通过。固定JSON SHA未改，显式
持久probe移除capture后46过/0.59s，为相同覆盖复验；gzip解压逐字等原71530B。
Ruff及两源scoped mypy before/after通过。POSIX与新函数片段格式通过；Windows
原整文件两处格式债务保留，统一格式计量不等于全文件format检查绿。未改测试断言、
默认发现、workflow或平台矩阵，未运行完整Coding/Harness PR矩阵。

三设计与实际视角对本片有界接受，实施owner `/root`核源码、原期待、JUnit和当前
清单后接受。树外`coding-convergence-resumed-20261114/a165-worker-kill-switch/`
保存原件/候选、固定观察、frame、成本、来源守卫及评审；本片不关闭C07读取族。

## A164 普通Worker完整路径复核（2026-11-14，无源码收益）

基于`2afde2ce1`沿bootstrap→receipt→provider→ordinary Session→准备/停止/重开
核实三视角实物。native准备/释放/C5/Resume已归原worker._ordinary_prepare，
grant/renewal/facet/graph/abort/commit已归Session._worker_provider；A135/145/146
已共享部分不重复迁移或记收益。Provider及Session输入剩真实产品准入/信任/授权join，
未发现能直接退出大段旧体的现成API，不新造ordinary总控或厚callback池。

剩余具体窗口是完整receipt-read family。candidate verifier只返inert候选事实，
Core payload authority是消费者协议，不是完整selected/native/opt-in/witness捕获
实现。未来完整接管应归原Package Product；Linux selected-payload四次witness及
嵌套GC，与runtime-binding两次witness/末opt-in不可互换；Windows先后和catch集
也不同。尚无完整替代diff/全成本，不以方法跨度承诺减量，不宣布整文件必须保留或
15K不可达。原A159整policy/receipt拒绝结论保留，完整读取族仍open。
树外`a164-worker-path-audit/`保存三实查与九源SHA/range。该审计明确下一候选及
已共享边界，收益0；真正实施收益仅记A165完整kill-switch去重。

## A163 SDK模型政策公开边界修复（2026-11-14）

A162原SDK检查失败来自`d84d7a19d`将Hosted内部_use_default_model开关加到公开
create_agent_session。真实直接调用者只有Hosted.created路线；原SDK合同是28个
显式参数。不能删掉恢复会话的模型政策、绕过原factory失败清理，或修改SDK期待来报绿。

公开入口恢复pre-d84的28个实际Python参数和默认表达式，显式同序按名转发；旧29参
函数及其整段guard、factory选择、构造、异常/cleanup原样改名为同模块私有入口。
Hosted仅将其import为原本地create_agent_session，保原created参数、saved model、
Writer、manager交接和计时/故障hook。Core不变，不新增policy对象、全局context、
settings代理、locals/Any透传或__signature__伪装。原公开函数pickle仍解析公开入口。

有意修复边界：公开调用_use_default_model现在在绑定参数时TypeError、尚未进入body；
内部Hosted仍支持它。不能声称d84后所有曾可执行的kwargs均等价，未知外部使用不能
凭搜索排除。公开多一层转发frame，私有实现和Hosted本地别名反射名称改变，不承诺
traceback逐字同。全部28个参数元数据与原签名去内部flag后一致；新SDK参数以后须
显式维护两处声明和转发，不为此新增PR门禁。

实际bootstrap3561→3626（+65）、Hosted693→696（+3），Code/系统+68、Core0。
这是公开兼容边界的必要显式成本，不记精简或共享收益。434源Code111926，距15K
仍96926；Harness362596、AppHost19218、历史系统658791，剔除GUI测试后654520。
2053源帧仅两Code源变化，其余2051源SHA不变；C01当前12774、C02当前8385。

原Hosted managed/deferred模型测试先2过/35.25s。改动前从真实SDK程序冻结8项
边界观察：默认/显式输入身份、两类模型政策、未结清/Worker准入、构造失败及失败
清理note；底层构造与Product选择受控，不当成完整Agent/真实Writer执行。
首捕获含受控Factory地址、不能跨进程采用，保留原件；改为身份标签并加入阶段结果
守卫后才冻结8项。修正过程产品源码未改，不累计前后捕获为额外覆盖。

实际来源守卫核两module路径/候选SHA、三个真实代码对象及line/exception table；
核公开28参数元数据、27个默认对象身份、旧六protocol公开函数pickle和root export。
公开True/False内部开关在调用body前拒绝，Hosted仍绑定私有原程序。原期待只读
复验，不从新实现重录；两显式源mypy before/after按原silent规则通过，Ruff通过。
原两整文件已有格式欠账不在本片重排，新公开facade片段的Ruff格式检查通过。
实际联合58过/1原Windows skip（pytest254.74s、JUnit259.226s）：原完整SDK14、
Hosted23、真实模型2、原Bootstrap节点11和冻结边界观察8；before2/8不重复累计。
两个原record_property/xunit2 warning保留，不改断言、期待、测试路由或marker。
原签名失败节点现在通过；没有执行整个Coding/Harness PR矩阵，不宣称完整CI绿。
三视角设计及实际代码复核后，由实施owner `/root`核源码、固定期待、来源guard、
JUnit及当前清单作本片有界接受；旧A162基线失败记录保留，当前签名欠账关闭。
P1–P4及整个Goal仍未完成，原广域类型欠账不因本片scoped检查通过而关闭。
树外证据：`coding-convergence-resumed-20261114/a163-sdk-model-policy-boundary/`。

## A162 Continuity完整暂存到激活lease交接（2026-11-14）

接续[A68原owner](key-designs/continuity-payload-custody-convergence.md#a162-staged-payload-to-prepared-activation-handoff)：
原CallbackPreparedActivationLease增加私有factory，接管write→canonical prepare→
remove→settlement/lease及失败consume的abort程序；原lease FSM及staging实现不变。
Code保五个准入guard、root/cwd/限额政策和晚调用的原restore端口。此端口会执行
原prepare IO，不称纯函数；不回借扫描、清理、交付或状态机。新增两方法结构port，
无新manager/registry。实际单消费者，不把A68/A92既有共享再次计收益。

两实际源逐字等三视角设计候选。Code1359→1298（−61），Core168→258（+90），
系统+29；含所有port/import/label/适配。是完整资源交接职责迁移，不是去重或
系统净精简。2053源帧仅两源变化，其余2051源SHA不变；434份Code当前列逐份重核。
当前Code111858、Harness362596（Python362247）、AppHost19218，历史系统658723；
剔除GUI测试4271后654452，距15K仍96858。完整P1–P4及C04仍未完成。

原真实bridge先跑17过/1原skip。另在原源码改动前冻结17种复合失败的有序trace、
完整异常cause/context/notes和abort次数；source SHA守卫及阶段可达断言通过。
第一次观察器误用不存在的payload.sha256，capture虽17绿却只记录fake write属性错；
该记录明确拒绝并保留，修正digest及阶段守卫后才冻结采用，不计初轮为有效覆盖。
新17的取消是受控端口抛CancelledError，不冒称全部为真实Task.cancel或native IO。

实际联合126过/1原skip：17原bridge、43原FD custody、41原lease运行探针、4原
activation、4原import DTO、17新复合失败。四个实际函数代码对象、module路径及SHA
守卫通过。持久化显式probe移除capture分支、冻结JSON逐字保持后17过，是相同覆盖
复验，不累加独立数量。Code atomic别名保留，实际bridge故障hook指向原staging方法。

abort-cancel-retry原观察为底层abort一次、两次join均取消；该旧债务未修复。
Task factory拒绝、lease构造失败等旧清理限制也保留。KD003 bytes仍draft，未改变
真实Path、FileCopy、fingerprint、附件及非owned引用/rollback合同。Core冷导入
325→327，只增加payload staging及journal IO-loop模块；Code入口模块集合658不变。
模块名集合不是逐模块副作用、origin或性能证明，不称Core加载成本零增长。

Ruff及原规则的scoped mypy两源通过；首次未加follow-imports=silent的广域mypy
报告231错误/5份未改源；独立重构前`ed8ce6f3b`工作树同命令也为231/5。
未逐条宣称两次类型诊断完全等价，不称所有类型检查全绿。

额外九文件组合187过/1失败（242.24s）：含Continuity39、bootstrap30、Hub12、
Plugin63、SDK13及架构30项通过。唯一失败是SDK公开签名多出_use_default_model；
独立重构前工作树相同节点同样失败，追加实际bootstrap路径/SHA守卫后失败文本仍
逐字同候选组合。bootstrap源码和签名两进程一致；该基线欠账没有修复，完整SDK
验收仍未完成，不修改原断言或称整个组合通过。验证工作树干净、无独有提交后正常
remove并branch -d，旧长期lane未动。9项文档、Ruff格式及依赖事实freshness通过；
本片未运行整个Coding/Harness PR矩阵，不冒称完整CI完成。

三份实际review对已完成范围有界接受；实施owner `/root`核源码、固定期待、JUnit、
来源守卫及上述基线对照后接受本片职责迁移，保留SDK签名与类型欠账。
树外证据为`coding-convergence-resumed-20261114/a162-continuity-activation-handoff`，
含原件、拒绝捕获、固定观察、两实际源frame、source guard、JUnit与三设计/实际报告。

## A161 旧工作树交付对账（2026-11-14）

对旧 `harness/coding-responsibility-convergence` 工作树只读核对，以其
`2aa2f7deb` HEAD、主线 `4de7d9251` 和当前任务 `df092c8b2` 为固定起点。
默认 status 的483项展开未跟踪目录后为535文件（270 modified、265 untracked），
不是535份尚未交付的实现。逐文件字节与Git mode核对得到：

| 文件数 | 已核实的交付关系 | 接续处置 |
| --- | --- | --- |
| 361 | 同路径、内容及mode与主线完全一致 | 不重复移植或计收益 |
| 117 | 当前同路径内容不同；旧blob在主线祖先的同路径确实存在 | 保存具体holder提交，后续从当前实现接续，不覆盖后续重构 |
| 48 | 旧 `test_` 内容及mode与同目录现行 `probe_` 完全一致 | 保留显式探针形式，不恢复自动测试发现 |
| 9 | 有现行 `probe_`，内容已更新 | 逐份核对迁移后的绑定与旧期待；不直接复制旧测试 |

117份均验证了具体holder的同路径blob及其主线祖先关系；仅搜索到历史对象
不足以作此结论。九份probe差异涉及原owner接口、native IO绑定、repair journal
端口、共享函数进口及probe间import；九份全部测试函数（含decorator）、全部
assert及CASES的AST均未变。具体静态复核记录与限制保存在树外。
此对账证明旧文件的交付来源，不替代后续实现的运行、恢复或兼容验收。
职责复核独立确认117份blob/mode及51个holder祖先关系；兼容复核确认九份共15个
测试函数、32条assert及14份直接引用fixture保持原样；保存复核确认535份归档与
现状内容、大小、权限及原始status一致。实施owner `/root` 核三报告后有界接受。
没有重跑产品测试，不把fixture抽核扩称全部传递资源，也不声明默认gate覆盖相同。

树外 `coding-convergence-resumed-20261114/a161-old-worktree-reconciliation/`
保存逐文件manifest、原始NUL status、分类、117份同路径holder和差异、九份probe
差异及原件归档。归档SHA256为
`43b044d72d67377ac02c71f61ce4a705e81d1d1eca9c1a67b49a6c372dc78763`。
归档范围是535份非ignored脏文件，不是完整工作树、Git对象库或ignored运行数据备份。
旧lane、分支、用户改动均保留；本片不reset、不stash、不删除、不恢复旧test命名。

本片无生产源码变化，无新增测试或CI覆盖，不计精简收益。Coding仍111919行，
距15K仍96919行，P1–P4完整Goal未完成。旧工作树文件数不再作为未完成职责数量；
剩余实施继续以当前逐文件清单和28组职责审计为准。

## A160 Worker 记录直接复用现有字段遍历（2026-11-14）

OptIn的编码、exact-keyset和解码，以及NativeClosure编码直接用原RecordSchema；
仍是原Code实际类、字段、slots/frozen、validator、公开签名及原derive。编码metadata
保原getter/key序，解码保原kwargs序，子类仍由实际cls构造并只编码原基类字段。
不迁策略/生命周期，不增加Core实现或新抽象；导入时增加静态字段metadata编译工作。

旧源171实际记录观察与8个原持久节点通过；实际179=8原节点+171固定观察，逐node无
缺失或额外，全部通过。包含154个错误观察（141输入拒绝、12 getter故障、1构造故障）、strict dict、kwargs/子类/身份及
canonical policy hash；11份旧pickle均为OptIn，候选cross-load通过。NativeClosure有
字段/validator/getter/编码及hash覆盖，不写成其旧pickle已实测。source guard核实际路径、
SHA及3个方法/derive代码对象；原171期待SHA不变。Ruff/mypy、原175架构检查通过。
三独立设计/实际评审无新增阻断，实施owner有界接受；原非live/host选择与CI门禁不变。

本片335→317，Code/系统净−18、Core0。与A108的不同不是新API：旧A108同样使用
for_dataclass/排序schema/decode且Core0；旧六文件+17仍不采用。本片额外退出显式8-key表，
合并同文件Closure遍历，完整单源净−18，不重启其它五个增量候选。
for_dataclass绑定当前基类全部字段；未来增加字段会改变wire keys/构造/hash，应按既有
存量兼容原则显式处置版本或字段投影，不能当普通内部字段修改；不是本片新增PR门禁。

当前434源Code111919，Harness362506、AppHost19218，历史2053源658694；剔除GUI测试
4271后654423。距15K仍96919行，C07及P1–P4未完成。源码/旧期待/原pickle/来源与XML
保于树外`coding-convergence-resumed-20261114/a160-worker-record-schema`。

## A159 大职责候选评估（2026-11-14，缓存原型未采用）

C07整段policy/receipt重验没有等价现成替代：已共享candidate验证不重计；Code仍有产品
身份/profile/hash/准入政策，Linux与Windows的native/discovery顺序和stale异常集合不同。
原Package Product是后续正确候选owner，Worker Activation明确不拥有Product selection；
本轮不整迁，不将某个57行尾部或整个335行文件当可删/不可删下界，完整C07保持open。

C14完整缓存原型实际Code434→362（−72）、Core cache-publication38→195（+157），
系统净+85、函数净+11。它迁了真实state/安全读取，但唯一FSM消费者仍是ImportFactCache，
A111字节发布早已共享；新generic/Protocol/codec hooks和公私适配没有足够的新复用、
重复退出或依赖简化抵消成本。三个独立视角建议拒绝，实施owner不采用；原两生产源
保持，不为该原型改Windows probe或投入运行验证，不将Ruff静态通过当行为通过。
原型、全成本与拒绝依据在树外`coding-convergence-resumed-20261114/a159-cache-evaluation`；
收益0，C14仍待后续有实证的处置，不降格完整Goal。

## A157/A158 合成核验（2026-11-14）

两批分别形成`7e21e01c9`与`8eee954e4`本地提交，原434组合与9项持久代表均通过；
合成后五处源码逐字保持各自已接受候选。现统一重算434份Coding清单与28组，
Code111937、Harness362506（Python362157）、AppHost19218；距15K仍96937。
历史2053源658712，剔除GUI测试4271后654441。相对共同A156基线Code−106、
Harness+48、系统−58；含A156后相对主线`4de7d9251` Code−202/AppHost+117/Harness+48，
系统−37。其余2048源相对A156未变；不把独立帧或重复测试相加为新增覆盖。
同一合成源码下592项通过（3条真实持久路径+589固定观察，JUnit74.682s；日志66.57s）；
五源来源与入口代码守卫、依赖图及9项文档检查通过。fence与Desired提交各保原恢复边界。
三独立合成评审无新增阻断，实施owner `/root` 有界接受两片合成，
P1–P4仍partial，未关闭完整Goal。原证据与合成报告均保于树外
`coding-convergence-resumed-20261114/a157-a158-integration`。

## A158 四条评审入口共用准备/重开 fence 程序（2026-11-14）

POSIX builtin/removed/local与Windows builtin review在原CLI共用一份完整程序：
仅lstat的FileNotFoundError触发原prepare，version/protocol仍惰性读取；已有fence只重开
核namespace。原snapshot-admission会读取owner，本片仅透传其原端口，不新增IO回借。
disabled-only预检、fresh/bootstrap及Windows gate保持；没有新owner、状态或DTO。
新增私有helper栈帧及原lambda提前分配不承诺私有locals/逐指令ABI等价。

三独立设计和实际代码视角核完整逆AST与源码指纹，无本片新增阻断。旧/新296固定观察
均通过，200个模型边界故障全触达，总260故障场景；6条提交后失败重试均只prepare一次。
额外origin guard核实际模块路径/SHA及入口函数代码对象，原/新296重放通过，oracle不改；
此前capture仅核文件SHA的证据限制已补齐。模型Path/os/owners/准入均受控，不证明Windows native。
原141持久基线通过；实际9个原节点通过（397.55s），覆盖builtin/removed及skill/prompt/theme；
其余配置不重复累计覆盖。单源Ruff/mypy、原依赖图新鲜度通过，原CI门禁/平台/选择器不变。

完整单源946→917，Code/系统均−29，接收组件0；早期70–90粗估作废。
本片独立基于A156：Code434源/112014，Harness362458、AppHost19218、历史2053源658741；
剔除GUI测试4271后654470。距15K仍97014行，C11/P1–P4未完成。
本片独立接受时A157另树仍在运行；随后合成状态见本页首节，不以独立帧冒称联合通过。
证据保于树外`coding-convergence-resumed-20261114/a158-review-fence`。

## A157 三条迁移路径共用首次删除记录重放（2026-11-14）

builtin-only、removed-local与active-local三个真实入口的history-first删除程序合一，
归现有Package Product `_plugin_bootstrap`。Code保原hook、身份/key/操作编号与错误前缀，
外层epoch/currentness/close不动；没有新DTO、状态或回调。首记录证明后直接返回，
空历史才提交原V1 remove；保属性读取、失败覆盖与提交后报错的重试合同。
三独立设计/实际代码视角核完整逆AST及四源指纹，无本片新增阻断；实施owner有界接受本片，不关闭完整Goal。

旧源冻结293观察并只读重放通过，218个边界故障全部触达；共238故障场景，
五条提交后报错路径重试均不重复提交。它是同步受控Product模型，不能代替持久IO。
初次模型用了非法fence输入，15项失败；修正为合法SHA256后旧源完整通过，不改Product。
实际四源Ruff/mypy、175项原导入/架构检查通过；三个冷导入模块集合均不变且无禁用效果。
旧源141项持久迁移通过（2340.10s），实际141+293组合434项通过（2560.61s）；
逐node核组合恰为旧141与固定293的无交叠并集，原native/live排除保持。
补充origin guard逐模块核实际路径/SHA及入口代码对象；旧/新各293重放通过，oracle不改。

完整成本Code−77/Harness+48/系统−29，含三个薄入口及导入，是重复机制消除。
当前Code434源/111966行，Harness362506（Python362157）、AppHost19218；
历史2053源658741，剔除GUI测试4271后654470；其它2049源未变。距15K仍96966行，
完整P1–P4及C09未完成。源码/manifest/XML/限制保于树外
`coding-convergence-resumed-20261114/a157-tombstone-replay`。

## A156 托管服务完整控制归现有AppHost（2026-11-14）

PR #890已合入主线`4de7d9251`；前次交付后的暂停已履行，用户恢复后完整Goal继续active。
start/status/stop/restart及未知操作的原status回退归现有AppHost managed coordinator模块；
Coding保身份、端点、时限、延迟启动factory和公开错误薄适配。原Coordinator类整AST不变，
没有新manager、状态机或DTO，也不通过回调回借Coding IO。完整控制体退出Coding，
本片不代表C02或P1–P4完成，不把余下68行视为已证明的不可精简下限。

原源码冻结426份观察后只读重放，缺记录失败，全部manifest SHA保持；实际187场景触发
221次故障，24场景执行Task.cancel（16异步边界、6原线程结清、2重复取消）。
固定观察与原126项owner测试合计552通过、2项host-runtime排除；原导入/架构175项通过。
两源Ruff、限定mypy通过。外部测试首次未加载项目conftest导致参数拒绝、未执行测试，
改为显式项目配置及原conftest后通过；不改产品或门禁。

三个独立视角的设计和实际代码评审均有界接受。保CAS、缺失状态、restart部分成功、
属性读取、异常覆盖和LIFO清理次序；产品常量入口捕获不承诺运行中任意改写全局等价。
模型native owners受控，6线程场景不证明真实服务启动；2项真实Kernel-host测试未运行。
重复取消的遗留后台清理债务需模型手动drain，54项drain后active标记非空属于冻结的
旧构造/清理失败状态；本片未全面清债，也不承诺每次退出所有资源结清。
冷导入审计无文件写入/socket/subprocess尝试，但core模块292→296、mux创建312→316，
增加原discovery/namespace_admission/service_admission/stopper四模块；Coding入口394不变。
不将无副作用审计外推为零导入成本或启动性能证明。

两源成本Coding−96（164→68）、AppHost+117（272→389）、系统净增21，Harness不变；
这是职责迁移，不是净精简。当前Coding434源/112043行，AppHost19218、Harness362458
（Python362109），历史全帧2053源/658770行；剔除GUI测试4271行后654499。
距15K仍97043行，完整P1–P4未完成。全帧其余2051源未变。
源码、观察、manifest、JUnit及冷导入审计保于树外
`coding-convergence-resumed-20261114/a156-managed-service-control`。

## A147–A155本地交付核验（2026-11-13）

生产源码冻结于`4b3c2b1a5`，对主线`4bbf65da5`：Coding−250、Harness+234、
系统净−16行；其中A155独立为−93/+119/净+26，职责迁移不冒称去重。
本次只补交付证据及剩余审计的当前计量/历史标记，生产源码不变。

原change-aware计划选择Coding/Harness/Hosting离线清单、E2E和架构检查。
本地驱动未区分暂停workflow与checks标志，且会重复模块单测，故只停外层驱动，
保留当时Coding子进程；未执行暂停的native Make门禁，仓库CI配置保持原样。
Coding连续失败后主动中断取堆栈，原轮12失败/1404通过/7跳过只保留历史，
未把它计为正确环境通过。原因是本地私有pytest插件经PYTEST_ADDOPTS继承，
Repository verifier重写PYTHONPATH后找不到插件。最小实际嵌套对照复现该差异，
同一节点在主线/当前源码各单独通过；改为仅外层CLI加载插件，不改Product或超时。

正确环境下两模块56项通过；原前缀扣除这两模块后1372通过/7跳过；剩余部分
2824通过/17跳过。按原4264个nodeid逐条核三份JUnit，12个交叠只计一次，
最终**4240通过、24跳过，无缺失或额外节点**；错误环境1404通过完全不计入。
两批会话句柄更新后只读观察原PID到终态，未重启测试；不把observer退出码当测试结果。

Harness离线5939通过/110跳过，Hosting离线397通过/56跳过，选中E2E两项通过，
各自原报告校验通过；E2E与Coding有重叠，不累加跨套件独立总数。
A155的48项真实Product、268项固定对照/入口及175项最终架构检查另见原记录。
现有warning及平台/host-runtime/live排除保留；真实LSP与其它平台验证留原Actions路线。

434源/112139行清单保持，距15K仍97139行，完整P1–P4未完成。
剩余审计28组刷新到同一实物；A72合同/候选/语法窗口明确为历史，已共享闭包不再列为待开发。
原日志、环境反事实、完整节点清单与覆盖审计保于树外`a155-package-repair`。
本地验收通过后进入PR/CI/合并/控制main同步，再依用户要求暂停完整Goal。


## A155 完整Package修复执行归原ProductRuntime（2026-11-13）

11类inspect/repair的完整执行与runtime.dispose finally从Coding退出，归现有
PackageProductRuntime模块。Code保公开SDK/DTO、动作与workspace准入、owner/runtime
创建及外层owner.close。原runtime各阶段方法不能自行表达完整选择、结果投影和统一释放，
故在原owner模块最小增加一个执行函数；不扩runtime Protocol、不加manager或状态。
唯一result_factory只构造产品DTO，不回借Code IO；max_bytes保原2MiB产品政策。

三个独立职责/运行/兼容视角核实：纯参数逆绑定后完整try/finally AST与旧体相同，
Code及Core其余操作体保持。保handoff先于activate、inspect/prepare/execute顺序、
字段重复读取与dispose→parent.close清理覆盖关系；构造失败仍只关闭parent。
固定标量进入helper时捕获，不声称私有全局在运行中任意重写的反射等价。

原253受控观察及原3 SDK在保存旧源下256项通过；当前固定重放加SDK/UI/RPC共268项
通过（14.98秒）：253固定、3 SDK、6 UI、6 RPC。253原JSON的manifest SHA全部匹配，
重放缺记录直接失败；其中200场景真正触达故障注入，12场景执行实际inspect-await
Task.cancel。覆盖open/create、11动作、结果构造、dispose/owner错误组合及清理次序。
这是受控runtime/owner模型，不能代替11动作全部真实持久IO、native或全部取消交错。
原190项阶段性结果不重复累计。真实Product的43种重开/重绑定阶段及5种handoff恢复
入口共48项全部通过（1148.08秒），保原非live/host-runtime选择，覆盖实际持久事务与
CLI/SDK/RPC/UI入口；不外推Windows native或所有取消交错。A153诊断比较153项另列，不计本片独立覆盖。

两源Ruff及限定mypy、依赖图检查、9项纯文档检查通过；最终两源下原完整导入边界/
架构文档175项通过（339.97秒）。完整成本Coding−93、Harness+119、其它生产源0，系统净增26；
这是职责迁移，不是重复算法精简。全帧Coding112139、Harness362458、历史全帧658749，
距15K仍97139行。Harness包含349行既有导出HTML/CSS/JS，纯Python362109行。
历史全帧继承GUI树选定源码，其中gui/tests为4271行；剔除该测试目录后654478行。
本片两源差值+26在这两种全系统口径下相同，不把GUI测试计为生产精简。
完整P1–P4仍partial，≤15K未达；源码、固定观察、manifest、JUnit及验证限制保于树外
`coding-convergence-continue/a155-package-repair`。实施owner据三视角与上述最终结果
接受该完整修复执行片，不关闭整个C10或完整Goal。











## A153 read-short诊断差异闭环（2026-11-13）

对保存的迁前实际观察作原compact变换后逐字段核对，与原fixture仅repair.error.cause.message
一处不同：同JSONDecodeError、同line1/column158/char157的两条确定解析文案。
只在显式probe比较层的complete:read-short、该cause路径与精确type/当前完整文案匹配时，
将文案投影为原fixture旧文案。observe/error_graph/compact及原fixture字节均保持，原完整
字典比较继续检查所有字节/trace/hash、外层错误、context/notes与结果，不改Product。

两独立运行/兼容视角接受此受限诊断合同。原组153项全部通过（7.22秒）。纯比较层六项
反事实验证旧文案和已知文案都通过，偏移、错误类型和trace变化仍失败，其他case不受影响。
原迁前失败及保存raw继续保留；不把这项偶然诊断差异宣告为Product行为修复或生产精简。
本片不加gate/场景，生产增删0，测试净增12行，证据存树外a155-package-repair。

## A154后累计集成核对（2026-11-13）

重新fetch核远端main为`4bbf65da5`，任务树已包含该主线；控制main从`afdb439c3`
安全快进到同一远端。控制树原三处用户改动前后binary patch SHA均为
`98fbaa23c7d25c1f6c3eb333f8ce2b7107a7fe196e6da0d33f6fa1ad03a338f0`，未混入任务提交。

在任务源码`c7aa4ff4f`上，生成依赖图`--check`通过；既有完整import_boundaries及
architecture_documentation两模块合计175项通过（121.20秒），包含H3公开Process端口与
生成依赖事实检查。无门禁、阈值或测试触发修改，无生产源码增删。原A153旧fixture差异
仍保留，完整Goal/P1–P4与≤15K缺口未关闭。终态JUnit及日志保于树外
`a154-lsp-process-wait/integration-architecture.xml`；控制更新补丁证据在同树外父目录。

## A154 LSP进程退出waiter寿命归公开Process接口（2026-11-13）

原LspClient._wait_for_exit完整create_task→shield/wait_for→超时terminate/等待→异常
cancel/join程序由现有Harness workspace.process接管。新增公开wait_for_process_exit位于
轻量lifecycle模块，根门面明确导出；复用原ProcessHandle，不扩其Protocol方法、不持有
handle注册或关闭权。Code保LSP cancelRequest/shutdown/exit/close/reader/state次序及
timeout/task名/错误类与文案政策，仍只有原单个waiter。

最初将helper放私有host实现，独立审查发现违反原H3公开端口合同，未接受该形状。
实际host.py恢复原字节，改用明确公开API；lifecycle仅asyncio/contextlib/types依赖。
原wait/terminate/close及Foundation join均不等价，不能直接替换原取消策略。
root新增stdlib asyncio初始化，未加载私有host/local；首次冷导入探针漏PYTHONPATH读到
控制lane旧包的ImportError保留，正确指定本worktree src后探针通过。

三视角按五个纯policy绑定逆验完整Task操作AST相同；Code其它操作体/原Process DTO不变。
基线原37项过，最终公开形状原37+H3边界+树外旧源六场景共44过（3.18秒）。六场景为
正常、超时、wait错误、terminate错误、caller cancel、cancel清理错误；观察事件/错误类型
消息/cause相同，未据之覆盖重复取消或native平台资源。另中途形状扩大LSP/Process套件
103过（241.47秒），因运行期间完成公开边界修正，仅记补充结果，不冒称最终全源码帧验证。
最终三源mypy/Ruff及diff通过。公开函数新增调用帧，标量timeout/handle在进入helper前
绑定，原实际普通字段政策保持；不声称任意可变属性反射等价。

全成本Code−15/Core+45/系统+30（新lifecycle43行及root导出2行全计），是完整Task寿命
职责归位，非重复算法消除。全帧仅Code client、Process根及新lifecycle变化，
Coding112247→112232、Harness362294→362339、系统658693→658723。距15K仍97232行，
完整P1–P4继续。原源/全帧/JUnit/边界修正与冷导入限制见树外a154-lsp-process-wait。
实施owner据三视角与有限最终结果接受本片。

## A153 完整旧适配簇退出（2026-11-13）

筛查全src/tests/scripts私有单return转发后，经三独立视角核动态消费者，删除payload
empty/complete/unmarked九个命名/读/发布转发，以及native release验证、wheel reparse、
builtin bootstrap operation id三个已退出的旧薄壳。实际主路直接使用既有PayloadStorage/
RepairJournal、NativeReleaseVerifier、ExactProductSourceFiles及BootstrapPolicy，未新增
共享算法或改变其资源寿命。三prefix显式兼容alias及仍有消费者的native._read_member保留。

两个payload probe同步接原journal，保原tuple/参数形状、complete(plan,fingerprint)、故障
挂点和所有断言/fixture。原组158过/1skip/1旧complete:read-short fixture失败；新增树外
旧实际观察对照后最终159过/1skip/同1旧失败，该case完整观察与冻结旧源码逐值相同。
原fixture未更新，差异欠账保持。初probe适配局部journal遮原factory致9失败，经改名
repair_journal修正，初失败保留。额外bootstrap/native-release固定对照266过/1warning。
树外捕获首命令因单外部节点未加载仓库--skip-host-runtime选项exit4，加入原仓库节点
后7过，未将失败命令算运行验证。未据这些离线/受控观察宣称native Product或并发覆盖。

三视角实际AST逆验：删12def及三处无用import后四源其余执行体相同；probe断言/fixture
不变。四源mypy、Ruff及diff通过。Code/系统−75，Harness0，测试适配+13另计；
四源分别−59/−6/−6/−4，来源与全生产帧存于树外a153-obsolete-adapters。
Coding112322→112247、Harness362294保持、系统658768→658693；距15K仍97247行。
本片由实施owner核实独立审查及有限结果后接受，完整P1–P4/Goal继续。

## A151 Work证据归属候选未采用（2026-11-13）

完整私有_work_evidence的192行已核，字段/回放机制技术上中性，但全部真实消费者仍是
同一Coding Product。原HW-KD-002选择私有codec/query，共享提升尚缺明确边界依据；
迁往私有integration并不自动提供该依据，也没有第二套算法/IO/状态owner可删除。
此外旧delegation固定观察含EvidenceReplayError原FQN，简单reexport会改变该元数据。
不为迁移增加错误factory/mixin或Core→Code依赖，不改变原期待。三视角均指出这些
边界；本轮未采用该候选、生产精简0，未称元数据变化必然违反公开持久合同。

## A152 Registered恢复旧转发退出（2026-11-13）

生产恢复与history/GC/V2预检实际已直接消费_repair_journal，清除_read_intent、
_publish_intent及_settle_intent_stage三旧私有转发。初rg漏两份probe别名消费者，经
独立审查修正：read/publish并非全仓无消费者。先将payload profile适配及两个恢复setup
调用同步接到同一RepairJournal.read/publish，保原lambda参数形状、intent.attempt_id及
所有断言/固定fixture；settle未发现消费者。保原DTO、_names、codec与journal绑定。

旧126项完整固定对照过（20.96秒），新同126项过（20.38秒），未以之覆盖native Windows
或完整Linux Product host场景。生产非删除函数保持，probe无新增gate/场景。Ruff、源mypy
及diff通过，三视角核对实际调用链/消费者迁移后由实施owner作本片接受。
Coding/系统各−18，Harness0，无新共享机制收益。全生产帧仅一源变，Coding112340→112322、
Harness362294不变、系统658786→658768。测试适配5行净增另计；距15K尚97322行，完整
P1–P4继续。原源码/probe、全帧及JUnit保于树外`coding-convergence-continue/a152-repair-adapters`。

## A150 验证命令的完整Bash执行归Session（2026-11-13）

Verification中的累计preview、原SDK调用及完整结构化RuntimeError恢复程序接入既有
Session.bash，并直接使用原结果归一化。窄Session Protocol保持方法属性读取在原try内，
原Mapping/truth/kwargs求值顺序、精确标志与UTF8计数条件保持。普通成功结果原样返回，
无Task/shield/abort或新记录路径。Code保Work准入/options字段、返回后Session-current、
报告/Blob及判定政策。旧BashCommandExecutionRuntime有不同记录/重抛职责，不直接替换。

三独立设计与实际代码审查通过。展开helper及还原session绑定后，完整Code非import AST
与旧源一致；Core逆去新增Protocol/helper后其他执行体相同。原默认tmp布局13项Writer
unsafe失败保留，按既有私有嵌套tmp夹具，旧151过/7host排除（85.50秒），新同151过/
7排除（99.79秒）；接收Bash/CLI原11项过。未以这些结果宣称全部组合或原生平台覆盖。
两源mypy、Ruff及diff通过。私有调用帧/observer定义位置随owner改变，未更改持久格式。

Code−39/Core+53/系统+14，属于完整执行机制归位，非算法去重。全帧仅两生产源变化，
Coding112379→112340、Harness362241→362294、系统658772→658786。新增窄端口、签名和
局部调用成本全计，距15K仍97340行，完整P1–P4继续。原源/完整帧/JUnit及初失败证据
保存树外`coding-convergence-continue/a150-verification-bash`。实施owner核实有限证据后接受。

## A149 连接配置完整原子写归Config（2026-11-13）

原client_settings.write_connections的完整临时文件/文本流/JSON/flush/fsync/replace/
finally unlink程序由原Harness Config.store接管，无新增状态、回调或公开配置API。
原JsonConfigStore.save的固定临时名、JSON参数和无fsync语义不等价，故最小新增私有
原子writer。Code保路径、mkdir700、连接校验及整个SQLite BEGIN IMMEDIATE修改作用域。
共享函数局部导入，原只读列表入口不新增Config初始化；首次写入会初始化该包。

三独立设计/实际代码评审通过，按三个纯路径/前缀替换核原操作序列AST相同，其他
操作体不变。原GUI4项基线通过；最终GUI4+Config2+树外冻结旧源5场景共11项通过。
对照覆盖成功Unicode/tuple/NaN字节及dump/fsync/replace/unlink失败、目标字节、临时数量
和异常/context类型。未覆盖fdopen/flush/close故障、完整异常链、FD普查或native Windows。
SQLite与JSON文件的部分提交窗口保留。Ruff、两源mypy及diff检查通过。

Code−8、Harness+17、系统+9，属于完整IO职责迁移，未称重复消除。
同一全帧Coding112387→112379，Harness362224→362241，系统658763→658772；
除两源外生产帧逐SHA同，兼容局部导入成本全计。距15K尚97379行，完整P1–P4继续。
原源/完整前后帧及JUnit保存于树外`coding-convergence-continue/a149-connection-write`。
实施owner据实际源、三视角与有限验证作本片接受。

## A148 当前职责清单复核（2026-11-13）

按`481134a42`当前源码刷新逐文件清单，434个文件唯一覆盖，全部当前行数和SHA核验，
21行旧当前值更新，4个主线新增文件补入；原审计列和候选处置均保留。
当前Coding112387，距15K仍97387；本轮生产增删0，完整P1–P4未完成。
新增app_tunnel/client_settings/workspace_catalog归C02待核产品政策与通用持久化边界，
cli/mux_service归C11待核平台通知/关闭寿命，未据文件名宣告迁移接受。

三个独立视角重新核实已有A139–A144后的四类Windows退休完整入口，共398物理行。
现有Records/StageRetirement已经接管记录与物理IO，不能重复计收益。剩余四程序的
start/completed/root-intent读取顺序、历史证明时点、stage重复观测及launch-intent取得
时点不同；unlaunched还须保持native_revision==2、completed早返前的intent证明。
crash的外层ValueError与复用complete物理删除的StageRetirementError并存，不能统一
为单一route错误。yield内外删除/根意图及close异常覆盖顺序属于原恢复合同。
统一整runner仍至少需要四类效果端口及各route错误绑定，尚无替换完整证明程序的
共同合同，故不提出新flags框架或采用迁移原型。此处为有界否决记录，不证明永久
不可迁，也不将已共享机制或文档刷新计为源码精简。

## A147 双平台删除标记命名归一（2026-11-13）

恢复Goal后已读取完整用户目标，任务工作树快进到远端main `4bbf65da5`。
控制工作树原三处用户改动保留。原A1–A146作为既有成果，完整P1–P4及≤15K目标继续。

POSIX删除与Windows删除/恢复证明中的两份完全相同命名函数，统一由现有Coding
删除journal维护；两旧模块保留同名导入。原Coding专属hash域、ASCII/NUL/UTF8输入顺序、
惰性调用位置及持久化格式保持。原Harness物理删除与journal机制直接复用，本片为同域
重复退出，未新增通用owner、回调或状态。私有函数定义模块及traceback位置随归属改变。

三独立视角完成设计与实际代码核对。新函数与两旧函数完整AST相同，其余非import
操作体AST保持。改前12项原回归通过；改后12项及既有Windows效果/程序探针共59项通过。
另9项barrier探针因旧WindowsPrivateDirectoryAcl挂点不存在失败，冻结原三源复跑同9项
失败；本片未关闭该旧探针欠账。Windows验证为Linux受控端口，未运行native Windows。
三源Ruff、mypy及diff检查通过。

计量固定为生产源码物理行，完整src/gui源码帧只三源改变。
Coding 112389→112387（−2），Harness 362224→362224，全帧658765→658763（−2）。
接收journal+12，两旧模块各−7，兼容导入成本包含在内；无格式精简计益。
该帧纳入最新GUI/AppHost主线，不能将与A146差值都计为本Goal收益。
距离Coding≤15000仍有97387行。剩余启动装配、Session/插件寿命、Windows退休及其他
P1–P4职责簇继续待处置。可校验原源、全帧、JUnit及失败证据保存于树外
`coding-convergence-continue/a147-deletion-naming`。本片由实施owner核实三视角证据后有界接受。


### A147 验证欠账闭环

随后修复Windows deletion barrier既有probe的五个旧挂点，ACL/open/close/listdir
指向实际Resources模块，目录身份指向原IO实例所属类并保self。原9个CASE、4个断言及
2873字节固定fixture保持；独立逆变换整模块AST核对通过。9项原先在冻结旧源失败的
场景现全部通过（3.35秒），该项旧挂点欠账关闭。证据`barrier-fixed.xml/log`保留于
同树外目录。未添加gate或覆盖场景，生产源码和A147计量不变。

## PR #886交付核对

A146已验收源码进入交付。首轮 CI 发现 AppHost 历史源码清单、Wave A 旧单文件预算和
Windows 私有数据删除的旧中断挂点。清单仅放行实际共享实现，保留原必需路径和触发。
预算以主线2aa2f7deb的676行 Hosted Session、559行 execution总量及345行最大文件为基线，
当前实物分别为655、502和343行。Windows 中断挂点改为实际成员删除owner，断言保留。
35项相邻架构检查本地通过。生产源码及A146计量保持。A147仅做只读核对，尚未实施。


- Authority: descriptive progress；候选架构不因此成为已接受Target。
- Design status: partial；Goal已激活，波次设计逐项评审。
- Implementation status: partial（A82系统成本复核及私有适配退出、A81完整delegated Goal Work/Session轮次交接已接通获有界接受、P2/P3/A80完整canonical Catalog custody、P2/A79完整Product selected revision输入、P1/A78完整Linux恢复/evidence及A1–A71指定路径、A74三类payload恢复、A77完整Linux history proof、P2/A73审批协调及A75任务custody、P2/D3及D1/D2/startup接入、P3指定托管路径及A68临时载荷custody、P4指定入口及A76备份拓扑存储）；各切面真实接受及回归终态见下文，整个Worker、P2与完整Goal尚未完成。A18树外原型不计生产精简。
- Owner: Coding与各原接收组件；方法采用本地archmethod master `0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`。
- 目标：[完整Goal](coding-responsibility-convergence-goal.md)：Coding归属≤15,000行；按2026-11-09用户修订，优先复用并满足职责/架构准则时允许必要、适度的系统源码增加。保持完整成本计量，不缩成Worker或另减8K。以下历史快照中的严格净减要求不覆盖该新准则。

## A108候选处置（2026-11-10，未采用）

六个平面值类的完整RecordSchema复用原型已在树外完成并经三独立视角核实。
所有schema、独立编码顺序表和导入计入后，六文件分别+7/+6/+3/+5/−5/+1，
Coding及系统净+17、Core0；11个schema/encoder绑定没有替代额外的IO、状态或
资源寿命机制。因此不采用整批，不为单个−5行拆片，也不扩Core排序接口压成本。
候选保持属性读取顺序及OptIn原exact形状检查/实际cls，但未执行导入或运行验证；
拒绝依据是完整成本与职责收益，不是声称兼容测试失败。原型、完整旧源、成本及
三视角处置保存在树外`coding-convergence-continue/a108-flat-record-traversal`。
生产修改及精简收益均为0；完整Goal仍active/partial，下面A107数值保持。

## A110有界审计（2026-11-10，生产不变）

真实public构造的post-constructor selection读取受控失败，在sync/loop两模式核实；
强化观察显示原候选disposed/无pending retirement、同Transcript可在旧Session手工
dispose前立即重试，新租约不受旧Session关闭影响，最终租约/手工清理正常结清。
尚未证明该窗口需要新增custody包装，故不实施；不是全构造路径无缺陷或完整资源
普查结论。1968源/13资源SHA同A109，精简收益0，完整Goal保持active/partial。
详情及限制见[KD009 §25](key-designs/startup-session-assembly-convergence.md#25-a110构造后交接窗口的有界核实不新增清理机制)。

## A129外部原型未采用（2026-11-10，生产不变）

Windows四类退休的完整durable/review/history/admission原型虽11源类型检查通过，
但Code−877/Core+1815/系统+938及53绑定/38转发无足够简化收益；并发现unlaunched
START native_revision==2特殊校验在草稿中遗漏。未装Product，生产源码/精简收益0；
原42受控场景捕获与fresh旧重放不能证明未覆盖的数据条件。失败/拒绝与限制见
[A129](key-designs/worker-history-responsibility-convergence.md#a129完整windows退休闭包原型未采用)。
完整Goal仍active/partial；A129当时仍用A128已接受计量，不以树外原型报减少。

## A146共用Worker Provider签发与选择

普通 Worker 启动和操作员查询在原 Session 装配中共用单 Provider 选择。原 Capability
owner 负责资格和准入签发，Worker 续期复用同一程序。各入口保留原时钟、有效期与策略
读取，继续先完成选择计划，再读取 owner 快照并调用原 Resolver。

127条新旧对照逐字节一致，其中112次注入故障实际触达。对照用真实 owner、计划和
Resolver，控制时钟与故障端口。初版观察脚本误读选择结果的 fingerprint 属性，改为
对照原序列化值及 admission 指纹。69项回归、1项 Linux 离线 Product 事务和192项
架构检查通过。Windows 原生运行未覆盖。三项独立评审与验证记录
存于树外 `a146-provider-selection`。

Coding 减45行，Harness 增57行，系统净增12行。当前 Coding 111514行，系统648192行。
较 Goal 起点分别减少26241行和增加13398行，距15K还差96514行。P1–P4仍在进行。

## A145共用普通Worker能力绑定与准入投影

POSIX、Windows 待启动计划和操作员查询共用原 Worker Capability 的绑定构造。两个计划
与实际 adapter 用同一准入投影。产品策略修订仍在原字段位置读取，adapter 仍先验当前性
和健康状态再发布准入。两个待启动入口共用原 Coding Resume 配对，各平台的输入校验、
会话交接和原生准备继续按原顺序执行。

323条受控新旧对照逐字节一致，其中252次故障实际触达，覆盖字段顺序、拒绝、DTO 内容
及指纹。169项回归、1项 Linux 离线 Product 事务、5项 Graph 交接和192项架构检查通过。
1项按原非 live 选择规则排除。Windows 原生运行未覆盖。三项独立评审与验证记录存于树外 `a145-pending-worker`。

Coding 减41行，Harness 增34行，系统净减7行。当前 Coding 111559行，系统648180行。
较 Goal 起点分别减少26196行和增加13386行，距15K还差96559行。P1–P4仍在进行。

## A144共用Windows Worker离线审阅作用域

完整、部分、崩溃、预留和已结算未启动审阅，由原 Package Product 共用静止锁和 GC 读锁。
调用者在原位置读取租约代际，崩溃审阅继续使用同一个静止凭据。两种无副作用审阅共用
库存和 intent 读取、候选验证、证据捕获与权限复核。预留写入结算从已有写锁复用内层审阅。

345条受控新旧观察逐字节一致，覆盖锁顺序、232个实际触达的故障、异常抑制和多重退出
失败。初版净增26行，删除多余转发及部分审阅的外部包装后，最终系统净增4行。
173项既有回归、192项架构检查、类型检查、依赖图和文档检查通过。Windows 原生运行
未覆盖。三项独立评审与验证记录存于树外
`a144-reserved-review`。

Coding 减15行，Harness 增19行，系统净增4行。当前 Coding 111600行，系统648187行。
较 Goal 起点分别减少26155行和增加13393行，距15K还差96600行。P1–P4仍在进行。

## A143共用Windows Worker历史身份校验

审阅、退休验证和启动意图恢复共用原 Worker History 的原生指纹、启动指纹及无副作用
阶段校验。各入口继续按原顺序读取、验证根意图和完成收据、扫描冲突，并报告原错误。
既有依赖检查仅放行指定文件中的指定函数导入，原必需依赖、门禁触发和断言范围保留。

将20处调用逆向展开后，六个调用模块除导入外的 AST 与基线一致。138条受控对照一致，
涵盖字段访问、比较的短路、异常和兼容值。初版比较写法改为显式条件，保持自定义比较
结果只求值一次。159项既有回归、192项架构检查及最终两项依赖检查复验通过。
Windows 原生运行未覆盖。三项独立评审与验证
记录存于树外 `a143-retirement-history`。

Coding 减33行，Harness 增40行，系统净增7行。当前 Coding 111615行，系统648183行。
较 Goal 起点分别减少26140行和增加13389行，距15K还差96615行。P1–P4仍在进行。

## A142共用Windows根删除意图

四类 Windows Worker 退休在原 stage 作用域内共用根删除意图事务。首次读取缺失时才
求值写入路径并写入，随后重新读取并比对。崩溃入口仍传入预先求得的路径，沿用完整
退休的 stage 内错误。发生写入或比对错误时，仍保留根目录供重试。

200 条受控新旧观察逐字节一致，涵盖现有及缺失意图、写入确认丢失、清理异常和重试。
136 项既有回归、183 项架构检查、类型检查、依赖图和文档检查通过。两处 Windows
原生测试改为在实际删除方法注入中断，受控删除验证挂点生效，原脚本
可编译，原生运行未覆盖。三项独立评审与验证记录存于树外 `a142-root-delete-intent`。

Coding 减7行，Harness 增14行，系统净增7行。当前 Coding 111648行，系统648176行。
较 Goal 起点分别减少26107行和增加13382行，距15K还差96648行。P1–P4仍在进行。

## A141共用Windows退休记录与完成收据发布

四类 Windows Worker 退休通过原 Package Product 共用 START、根删除意图和完成收据
的路径构造与类型化读取。Coding 提供原命名、上限、DTO、错误和未启动修订检查。
完成收据共用写入、回读、比较和权限复核，均在原描述符借用内执行。根删除意图继续在
原 stage 作用域内执行，启动意图继续在归还外层描述符后复核权限。

302 条读取与168条公开入口受控新旧观察逐字节一致。公开入口对照覆盖写入确认丢失、
回读缺失或解码失败、权限及作用域退出失败、存储状态和重试。初版缺少私有 START
签名的 Path 导入，已补齐。136 项既有回归、183 项架构检查、类型检查、依赖图和文档检查通过。
Windows 原生运行未覆盖。
三项独立评审与验证记录存于树外 `a141-retirement-completion`。

Coding 减135行，Harness 增91行，系统净减44行。当前 Coding 111655行，系统648169行。
较 Goal 起点分别减少26100行和增加13375行，距15K还差96655行。P1–P4仍在进行。

## A140共用Windows退休冲突扫描

完整、部分、未启动和崩溃退休共用原 Package Product 的借用根枚举。描述符释放后，
Coding 按原顺序匹配其他三类退休的记录前缀，保留大小写折叠、暂存文件冲突和各入口
原错误。严格库存继续执行原正则与容量检查，收据写入完成后的读回保留独立权限复核。

580 条受控新旧观察逐字节一致，覆盖名称和后缀、短路、枚举和描述符退出失败。
初版留下的空 import 已删除，最终源码通过 Ruff 与类型检查。102 项既有回归、
183 项架构检查、依赖图和文档约束通过。Windows 原生运行未覆盖。三项独立评审及
运行记录存于树外 `a140-retirement-conflict-scan`。

Coding 减50行，Harness 增8行，系统净减42行。当前 Coding 111790行，系统648213行。
较 Goal 起点分别减少25965行和增加13419行，距15K还差96790行。P1–P4仍在进行。

## A139共用Windows退休记录读取

完整、崩溃、部分和未启动退休的12个读取入口由一个 Coding 读取配置接入原收据 IO。
原 Package Product 统一解码与 attempt ID 匹配。各入口保留原路径、字节上限、解码类型
和错误消息。未启动 START 先校验 attempt ID，再校验 native_revision == 2。
Launch intent 在归还状态根后调用同一解码器，并在成功或缺失时按原流程复核权限。

原 crash 恢复测试的收据读取挂点指向共享读取位置，保留原写入挂点与断言。
302 条新旧受控回放逐字节一致，使用原 DTO 与解码器。125 项既有回归、5 份改动源码的
类型检查、183 项架构检查、Ruff、依赖图和文档约束通过。Windows 原生运行未覆盖。
运行记录在树外 `a139-retirement-record-read`。

Coding 减36行，Harness 增22行，系统净减14行。当前 Coding 111840行，系统648255行。
较 Goal 起点分别减少25915行和增加13461行，距15K还差96840行。P1–P4仍在进行。

## A138统一Windows退休根校验

四条 Windows Worker 阶段退休和一条预留结算共用原 Package Product 的借用根校验。
原 Coding stage review 绑定目录检查策略，Harness 负责短时 ACL、直接目录校验及可见
根身份复核。各入口原错误类和文本、ACL 在后续读取前释放的边界、锁和描述符借用顺序保留。

外层锁封装草稿净增60行，未采用。A91 的多重清理失败对照也要求保留原词法退出范围。
预留结算继续先复核 review 和 intent，再借用根，并在归还后复核权限。
313 条受控新旧观察逐字节一致，覆盖五个实际入口到首个业务读取及多重退出异常。
既有 crash 恢复测试迁移挂点并保留原断言，37 项回归通过。Windows 原生运行未覆盖。
183 项架构检查、7 个改动模块的类型检查、Ruff、依赖图和文档约束通过。运行记录在
树外 `a138-windows-offline-stage-custody`。

Coding 净0行，Harness 和系统各增15行。当前 Coding 111876行，系统648269行。
较 Goal 起点分别减少25879行和增加13475行，距15K还差96876行。P1–P4仍在进行。

## A137共用Worker日志读取与追加

Windows 的授权、回执和原生发布审批日志共用绑定、解码、规范编码、字节容量检查、
初始化和追加后根复核。共享绑定在各自原有的 ExitStack 内调用，原资源 IO owner
继续提供 ACL、锁与比较追加。各日志在原位置判断重放、事件容量和记录构造。原根校验
文本及公开入口签名保留。

POSIX 两个当前授权入口共用根目录读取，保留各自的 GC guard 和原 V1/V2 来源。
POSIX 和 Windows 共用最新授权的反向查找。原 Windows IO 探针的挂点随 `os` 校验
移至实际 owner，继续使用原预期数据和断言。337 条受控新旧观察逐字节一致，396 项
既有回归、183 项架构检查、6 个改动模块的类型检查、Ruff、依赖图和文档约束均通过。
Windows 原生运行未覆盖。运行记录在树外 `a137-worker-journal-custody`。

Coding 减19行，Harness 增7行，系统净减12行。当前 Coding 111876行，系统648254行。
较 Goal 起点分别减少25879行和增加13460行，距15K还差96876行。P1–P4仍在进行。

## A136共用Worker授权重放与代次检查

两平台共用 Coding 的候选授权值判断。同一授权重放会把原 opt-in 对象交回原账本，
两平台继续从原 Product 选择和原生发布 owner 取证。Harness 原 Worker History
共用账本命令校验、首条匹配操作检查和代次校验。POSIX 保留退休操作 ID 的拒绝顺序，
Windows 保留根可见性复核、容量检查和描述符持有范围。锁、追加和编码继续由原 owner 执行。

重放匹配与代次检查分别传参的原型净增49行，未采用。实际共用五字段内部值。初版重复的
类型变量声明导致类型检查失败，已删除。179条受控新旧观察一致，涵盖重放对象、
追加字节、容量和退出异常。实际 V2 由既有回归验证。Windows 原生运行未覆盖。
最终源码的203项回归和11项 Worker 合同检查通过。165项导入边界、5个改动模块的
类型检查、Ruff、依赖图及文档约束通过。运行记录在树外 `a136-worker-opt-in`。

Coding 减9行，Harness 增15行，系统净增6行。当前 Coding 111895行，系统648266行。
较 Goal 起点分别减少25860行和增加13472行，距15K还差96895行。P1–P4仍在进行。

## A135两平台共用Worker回执复核

Coding 的两种回执 owner 共用见证复核和授权所有者 ID 查询。两平台各自读取原历史、
调用原策略推导，并保留各自的派生异常集合。POSIX 仍读 retained-only 历史；
Windows 仍核对当前 Session，并在归还借用描述符后选择记录。所有者 ID 查询继续
在同一外层 GC guard 下复核见证并重新读取 opt-in。原 Harness 锁、历史和描述符
owner 直接复用。

568项受控旧版与新版对照逐字节一致。对照覆盖成功与拒绝、资源归还、异常链、
注入的取消异常和同一次查询的第二次授权读取。继承改变方法的定义位置及 traceback，派生异常
集合在类初始化时绑定。原方法签名、实际绑定挂点与持久格式保留。
原消费者及冻结回放44项通过，7项按现有筛选未选。176项架构检查、两源码类型检查、
Ruff、依赖图和文档约束通过。Windows 原生运行未覆盖。
运行记录在树外 `a135-worker-receipt-current`。

Coding 和系统源码各减10行。当前 Coding 111904行，系统648260行，较 Goal 起点
分别减少25851行和增加13466行，距15K还差96904行。完整 P1–P4 仍在进行。

## A134 Windows切换目录库存协调

A115 的一处 Windows 临时目录读取点已登记。原库存检查和117项受控回放均通过，
生产源码增减为0。见[A134](key-designs/windows-cutover-temporary-custody-convergence.md#a134-架构库存协调)。

## A133共用GC与Desired账本装配

原 Plugin Management 装配先构造 GC 账本，再把同一实例绑定到 Desired。管理列表、
预览和 Arch 私有数据读取复用这段装配，各入口原有的严格读策略、目录检查、epoch
核对和关闭责任保留。需要在两个构造步骤之间完成备份准入的写路径仍按原顺序执行。

初版元组解包使现有单写者扫描器漏报。修订版使用具名绑定，原扫描器能在四个装配
调用方识别模拟的 commit 和 commit_update。构造位置断言接受原6处或合并后的3处
精确集合，单写者规则和原反例保持。三项独立复核通过。

Coding 减10行，Harness 增15行，系统净增5行。当前 Coding 111914行，系统648270行。
较 Goal 起点分别减少25841行和增加13476行，距15K目标还差96914行。完整 P1–P4
仍在进行。最终实现的11项既有回归、4个改动模块的类型检查、Ruff、依赖图和文档约束均通过。
回归覆盖无锁文件、部分写入尾部、工作区替换、未完成操作、GC 预留及旧运行时注册。
运行证据在树外 `a133-desired-ledger-binding`。

## A132共用fenced runtime布局映射

Coding 布局集中组装原 fenced runtime 的四个参数。19处 POSIX、3处 Windows 和3处
按平台选择的入口直接调用原 Harness owner。原打开方法、字段顺序、只读模式与调用方
的关闭责任都保留。通用校验、锁及句柄清理继续由原 Harness owner 执行。

三项独立源码复核以 A131 为基线。展开25处映射并去掉布局中的映射定义，11个模块的
语法树逐一与基线相等。曾试作 Harness 新入口，候选净减54行，另触发归属清单把委托
调用计作新 IO 点。现有 Harness 接口足以满足这批布局绑定，故采用净减76行的布局映射。

Coding 当前111924行，系统648265行。较 Goal 起点分别减少25831行和增加13471行，
距15K目标仍差96924行。完整 P1–P4 仍在进行。

启动及迁移7项、私有数据及管理10项、依赖及旧包迁移8项均通过。165项导入边界、
Ruff、11个改动模块的 mypy 复跑、依赖图及文档约束通过。Windows 原生运行未覆盖。
现有架构库存检查报告 A115 的 Windows 临时目录读取点缺项。A131 源码快照复现同一差异，
本批未改库存断言。mypy 普通模式跟随依赖时在6个未改文件报告247项错误，改动模块
以 `--follow-imports=silent` 独立复跑通过。运行记录在树外 `a132-posix-epoch-open`。

## A131历史交付（两平台备份记录共用）

两平台的备份清单字段校验、规范字节、回执和保留状态摘要归入同一个 Coding 记录模块。
Coding 和系统源码各减少16行。当前 Coding 112000 行，系统648341行。
较 Goal 起点分别减少25755行和增加13547行，距15K目标仍差97000行。
22项清单编码及解码观测与旧版逐字一致。组合回归49项通过，2项库存探针修复旧注入点后复跑通过。
另有42项 Windows 冻结探针和165项架构边界检查通过。
完整 P1–P4 仍在进行。见[A131](key-designs/private-data-lifecycle-convergence.md#a131两平台备份记录共用)。

## A130历史交付（2026-11-10，公开Codec入口直接复用）

九个单跳from_bytes方法退出，五个直接继承原BaseWire公开Self方法，四个复用原
StageWire解码器的具名公开classmethod。原Data/Schema/解码体及业务IO不变，Code−36/
Core+2/系统−34；当前Coding112016/系统648357，较Goal−25739/+13563，距15K97016。
原73过；实际116过/1旧capture skip/3setup deselect（73+42冻结场景+来源），九类
原字节/子类/公开patch及实例pickle观测一致。Ruff/mypy10/生成图及架构170过。
AI本批未选，既有覆盖率失败仍保留；A129原型拒绝不计精简。详见[A130](key-designs/worker-history-responsibility-convergence.md#a130九个公开codec入口直接复用)。
完整P1–P4仍active/partial；Hosting/构造、KD003未实施及KD011/A33待用户边界保持。

## A128历史交付（2026-11-10，Method提交与结清归位）

MethodInvocation保原构造/13状态字段、Method准备与AppService Outcome、原step/Session
清理尾段；提交Task、recording查证与同一operation的cancel/wait/settle整程序归原
HarnessWork Session集成。单实例，无新Task/manager/IO阶段回调；纯三值结果工厂
保原Outcome构造异常窗口。Code−79/Core+121/系统+42，是职责归位而非算法去重。
Coding112052/系统648391，较Goal−25703/+13597，距15K97052；完整Goal仍active/partial。
旧消费者76过/1skip与Work54过；30旧观察加来源fresh重放31过/1capture skip。
实际161过/2skip/3setup deselect，持久手动探针31过，架构191过；mypy3/Ruff/图通过，
三冷导入closure逐项同。AI935过但既有coverage89.87/runtime89.62未达90，逐行覆盖
与79源SHA同A126，门禁仍失败，未降阈值；三独立实际评审与限界见[A128](key-designs/method-plan-custody-convergence.md)。本批另修剩余审计表合计过期334行，
从430行逐文件当前SHA/实测重算，不将文档纠错记为源码精简。既有Hosting/构造及
KD003未实施、KD011/A33待用户未采用边界保留。

## A127历史交付（2026-11-10，托管Work共同机制归位）

原AppHost.session_control同实例私有Work实现共同Agent观察、两种具体Session分发、
turn清除/结清及subscription retirement；Code保原两run的try/title/cancel/直接activate。
Code−93/AppHost+118/系统+25，Coding112131/系统648349，较Goal−25624/+13555，
距15K97131。未造activate回调、Task、mode flags或第二state owner；非系统净精简。
原消费者76过/1skip；实际125过/2skip（76+48+origin）、持久48另通过，原/新真实
Deferred首输入各1过。架构批186过/1新消费者清单失败，精确可选减集后该原节点通过，
原23required/34assert保留；图新TYPE_CHECKING Agent边已更新验证。冷入口有明确
加载增长，见[A127](key-designs/hosted-work-custody-convergence.md)。AI本批未选中，A126覆盖率失败仍保留，不称全部门禁绿。
完整P1–P4仍active/partial；其它Hosting/构造与KD003/KD011/A33原边界保持。

## A126历史交付（2026-11-10，完整model Work配置寿命归位）

原HarnessWork.planning的私有Work适配执行同一实例的reservation/allowance/configure/
delegate/idle/release/fence/leave程序，直接用原Session/Allowance/Work owners；Code原
Scope类/FQN/构造形状与四caller保留，仅绑定phase、step-tools和错误纯值。Code−41/
Core+71/系统+30，Coding112224/系统648324，较Goal−25531/+13530，距15K97224；
非系统净精简。旧151 Work测试与29冻结观察接续，实际181过/1capture skip/7deselect，
持久29另通过。AI935过但旧coverage89.87/runtime89.62未达90，门禁仍失败；79源SHA
与每行coverage集合精确同A117，未降阈值。其它验证和限制见[A126](key-designs/planning-work-configuration-custody-convergence.md)。
A125+A126合计Code−65/系统+6，测试与文档另计。旧pretry失败及最后policy reset失败
可跳leave的优先级保持，不称全部清理失败修复。完整P1–P4仍active/partial，其它
Hosting/覆盖率/构造差距及KD003/KD011/A33原边界保持。

## A125历史交付（2026-11-10，两平台expiry命名去重）

完整相同的持久expiry命名程序共享既有Code records，两个expiry与两个backup snapshot
调用链接通，无新Core机制；Code/系统−24。Coding112265/系统648294，较Goal−25490/
+13500，距15K97265。原59个独立消费者与新59同集合通过；类型/格式/依赖/文档通过。
初四源候选漏Win snapshot旧import而会ImportError，未安装即拒；六源B纠正并计完整
成本。冷模块入口集合不变，调用期lazy import排序/初始化路线有变化，未冒称原序。
范围与限制见[A125](coding-convergence-system-cost-audit.md#a125两平台expiry命名同域去重)。较大配置寿命/托管程序仅在树外选题/原型，未计成果。
完整P1–P4仍active/partial；Hosting/AI覆盖率/构造及KD003/KD011/A33原边界保持。

## A124历史交付（2026-11-10，退出七个无消费者薄壳）

已共享主路直接执行Publication/History/PayloadStorage；删除Code七个未被消费的
旧转发和四个无用import，九个真实动态probe依赖及_unmarked_repair_fields保持。
Code/系统−63、Core0；Coding112289/系统648318，较Goal−25466/+13524，距15K97289。
原/新消费者均162过、同1项complete:read-short解析cause文案失败；全对象精确差分
同，未改fixture/断言或门禁。其它验证及边界见[A124](key-designs/worker-history-responsibility-convergence.md#a124七个已退出主路的私有薄壳)。
A123+A124合计Code−176/系统−18，未把旧机制再计去重。完整P1–P4仍active/partial，
原Hosting/AI覆盖率/构造及KD003/KD011/A33状态保持。

## A123历史交付（2026-11-10，完整settings快照读取归位）

原Config.store私有完整读取程序复用Resources.consume_file，保八字段身份、原
missing/EOF/latecap及FD→Windows parent关闭→strictJSON→rawSHA顺序；Code保
路径与Source政策/预算/诊断，普通JsonConfigStore不变。Code−113/Core+158/系统+45，
Coding112352/系统648381，较Goal−25403/+13587，距15K97352；不是系统净精简。
旧77固定观察与新77逐项一致，持久77另重放；现有消费者21/架构165通过。首轮目录
size失败来自临时测试根所在文件系统不同，保原记录后按原disk root重放通过，未改
字段/期望或Product。完整成本、三视角及限制见[A123](key-designs/settings-snapshot-read-custody-convergence.md)。
完整P1–P4仍active/partial；Hosting/AI覆盖率/构造及KD003/KD011/A33原边界保持。

## A122历史交付（2026-11-10，Windows持久base完整读取归位）

原PackageProduct driver执行完整current/ACL/root/names/checkpoint/六base/可选cutover
读取及有序复读；直接用原ReceiptIO/names，无新引擎、Protocol、状态或Code IO回调。
Code保入口/DTO/semantic与少量纯codec绑定。Code−58/Core+107/系统+49，Coding112465/
系统648336，较Goal−25290/+13542，距15K97465；非系统净精简。验证与限制见
[A122](key-designs/worker-history-responsibility-convergence.md#a122完整windows持久base读取与复读归原packageproduct)。完整P1–P4仍active/partial；Hosting/AI覆盖率/构造等旧差距及KD003未实施、KD011/A33待用户未采用保持。

## A121历史交付（2026-11-10，Windows live-stage完整验证归位）

原PackageProduct Windows attempt driver执行完整ACL/root/stage/children/executable/
marker验证与关闭；复用原Worker leaf与既有只读shape，无新Protocol/DTO/Code IO回调。
Code保GC/selection/currentness/bound-request及薄验证入口；三个无用私绑定退出。
Code−102/Core+111/系统+9，Coding112523/系统648287，较Goal−25232/+13493，距15K97523。
联合403过/1capture skip，持久124另重放过；具体范围及非native限制见[A121](key-designs/worker-history-responsibility-convergence.md#a121完整windows-live-stage验证归原packageproduct)。完整P1–P4仍active/partial；Hosting/AI覆盖率/构造等旧差距保持，KD003未实施、KD011/A33待用户未采用。

## A120历史交付（2026-11-10，Windows审批目录custody归位）

完整祖先查找/创建竞争/ACL/identity/created-only flush与原ExitStack关闭归原
Resources Windows IO；Code保原输入、product-private/max8/label及平台/POSIX政策。
Code−48/Core+59/系统+11，Coding112625/系统648278，较Goal−25130/+13484，距15K97625。
这是完整IO职责归位，非系统净减或三份算法去重；来源/验证/限制见[A120](key-designs/windows-approval-root-custody-convergence.md)。
完整P1–P4继续active/partial；Hosting/AI覆盖率/构造等欠账、KD003未实施和KD011/A33
待用户未采用保持。A119两C50库存失败已关闭，未重计精简收益。

## A119历史交付（2026-11-10，协调C50已接受owner库存）

A118发现的两项旧C50消费者清单失败，按A93 PackageProduct backend值依赖及A107
initial-seal薄入口已接受边界协调；仅精确可选path/member上界减集，原required/
scanner/74断言及路线保持，非新增门禁。生产净0；Coding112673/系统648267、距15K
97673不变。实际验证与范围见[A119](key-designs/worker-history-responsibility-convergence.md#a119协调两项c50旧消费者库存)。其它Hosting/AI覆盖率、构造等旧差距及完整P1–P4仍partial，KD003未实施、KD011/A33未采用。

## A118历史交付（2026-11-10，receipt持久事务归原history）

POSIX完整append-position锁内查latest→reuse或新sequence/nonce/receipt→append归
原ReceiptHistory，Code保GC/current/opt-in/derive权威准入；三个同义扫描复用原值
组件的一函数，Windows原平台事务保持。Code−45/Core+50/系统+5；Coding112673/
系统648267（含GUI），较Goal−25082/+13473，距15K97673。此为职责归位及扫描去重，
非系统净精简。验证与技术接受见[A118](key-designs/worker-history-responsibility-convergence.md#a118收据持久事务与同义扫描收敛)。
完整P1–P4仍active/partial；Hosting、AI覆盖率、构造等旧欠账以及KD003未实施、
KD011/A33待用户未采用保持，未用本批小切面替代全量验收。

## A117历史交付（2026-11-10，Goal/Work来源冷读归原集成）

完整owned Goal journal→Work facts/recording/handoffs→borrowed Transcript来源→同owner
close/custody归原GoalStore集成，Code保三policy/namespace/真实DTO/error及五个纯
惰性数据/codec/构造绑定；无新manager/Code IO-stage。Code−83/Core+140/系统+57，
当前Coding112718/系统648262，较Goal−25037/+13468，距15K97718。原9真实消费者
过，39旧观察/新回放过，联合240全过（原9+受控39+Work27+边界165）。测试挂点
迁位保原306断言/整模块逆AST；完整来源/限制见[A117](key-designs/goal-work-source-custody-convergence.md)。
HarnessWork未分类路径触发AI检查，补跑935过/2skip/7deselect；check-ai因原覆盖率
89.87%/runtime-core89.62%失败，与A101源/覆盖计数同，保留旧欠账，不称全门禁绿。
完整P1–P4保持active/partial；Hosting/AI覆盖率/构造等欠账与KD003/KD011/A33边界不变。

## A116历史交付（2026-11-10，规划waiter/cache归原Session）

原单槽对象继承Session内的完整Task/cache寿命，保原六字段与一请求factory，Code
留baseline/预算/弱引用key/当前source-owner判据；无新manager/调度/阶段回调。
Code−77/Core+98/系统+21，是职责迁移；当前Coding112801/系统648205，较Goal−24954/
+13411，距15K97801。固定源码后221过/1原Windows skip（32原消费者+165边界+
21旧观察+实际Hosted后台+peer2），两原warning保持；初安装交叠结果不计验收。
完整成本、来源、原观察和限制见[A116](key-designs/session-planning-slot-custody-convergence.md)。完整P1–P4保持active/partial；
Hosting/AI覆盖率/构造等欠账与KD003/KD011/A33原边界不变。

## A115历史交付（2026-11-10，Windows临时目录custody归位）

完整ACL/FD/identity/短写/flush/yield/清理程序归原Resources Windows cutover，Code
保原CM签名、enter guard及filename/错误政策；短写直接复用原write_all，无新状态/
manager/Code IO回调。Code−71/Core+91/系统+20，当前Coding112878/系统648184，
较Goal−24877/+13390，距15K97878。117旧观察/新同117过，持久同117在原实物及
候选重放；原消费者5过，候选165导入边界过，22原生项本机跳过。它是受控调用
模型而非Windows内核/FD普查。完整成本/限制及三视角见[A115](key-designs/windows-cutover-temporary-custody-convergence.md)。
完整P1–P4仍active/partial；Hosting/AI覆盖率/构造等欠账及KD003/KD011原边界保持。

## A114历史交付（2026-11-10，既有Catalog清单协调）

A113保留的3项RCP2失败已核实为已接受职责对应的过时依赖清单；精确可选例外
只缩减旧gate，保10节点/77断言/原扫描，原7过3失败→同模块10过。
1969生产源及13资源字节不变，Coding112949/系统648164，生产精简0；系统含GUI
Rust/TS，并非Python单一口径。其它欠账及完整Goal仍active/partial。
详情、限制和三视角见[KD009 §27](key-designs/startup-session-assembly-convergence.md#27-a114协调三项既有catalog依赖清单)。

## A113历史交付（2026-11-10，捕获声明证据投影归位）

captured Product声明→typed Resource/Tool/Command spec→成员资格→两hash→实际
OwnerCandidateEnvelope的完整投影已归原Session product_composition_assembly。
Code保信任/owner选择/内容及原四参数薄入口，3个错误标量与纯异常工厂；无新
manager/Protocol/IO回调。直接复用已有_digest_document；其余是一次职责迁移，
两调用点原已共用同一算法，不能算双程序去重或IO迁移。
Code−129/Core+157/系统+28；当前Coding112949/系统648164，较Goal−24806/+13370，
距15K97949。1969源中其余1967源/13资源SHA同。31旧观察和同2个真实fenced节点
在旧/新均过，持久同31回放过；边界172过，另3项与旧RCP2基线逐消息同的库存
失败保留，未改gate，不能称全绿。探针318+JSONL32行另计；完整来源/限制和
三视角接受见[A113](key-designs/product-selected-contribution-projection.md)。
完整P1–P4仍active/partial；旧Hosting/AI coverage/构造绑定及其它历史失败未关闭。
KD003未实施，KD011/A33待用户未采用。A112复核未发现替代A51双legacy程序的新能力，
不重启该形状，不预支其行数收益。

## A111历史交付（2026-11-10，两缓存发布程序合一）

Arch与Transcript index两份完整temp写入/flush/fsync/close/replace/清理程序，现复用
原Journal组件的一份38行私有无状态实现。仅两个原差异参数；目录sync仍留原
Transcript owner，Code保JSON/配额/Windows私写政策，无新manager或IO回调。
Code−20、原Transcript−21、Journal+38，Harness净+17、系统净−3；收益很小，不称
整体Goal已精简完成。当前Coding113078/系统648136，较Goal−24677/+13342，距15K98078。
1969源中其余1966源及13资源SHA同。原25回归及34旧观察接入联合59过；持久化同
34回放过，原导入边界165过。探针244/JSONL35行单列，不进默认PR gate。首轮观察器
错误和旧case修正均保留；三视角实际复核、成本及限制见[A111](key-designs/cache-publication-convergence.md)。
完整P1–P4仍active/partial，五项Hosting、AI coverage、其它早期构造/绑定及历史失败
未关闭。KD003未实施，KD011/A33待用户未采用；A110不新增推测性的custody包装。

## A109历史交付（2026-11-10，完整Worker预检归位）

checkpoint→逐attempt完整review→独立V1 histories→条件opt-in/借根重读intent→
proof/archive/anchor/prepared的有序读取协调已归原PackageProduct history owner。
Code保原Product/cutoff政策、错误身份、公开及under_guard薄入口和原锁顺序；
直接复用原绑定、Journal和prepared类型族，无新manager/Protocol/Code IO回调。
Code−121/Core+140/系统+19，是完整协调职责迁移，既有leaf IO不重复计收益。
当前Coding113098/系统648139，相对Goal−24657/+13345，距15K尚98098；其余1966源
及13资源SHA同。原21回归过，接入27过（含原21），同一12项旧冻结归档/V2重开观察
在旧/新实现均过；两原测试仅迁真实Core故障注入挂点，原断言与调用预期保留。
完整合同、类型成本及受控/原生限制见[A109](key-designs/worker-history-responsibility-convergence.md#a109完整-v2-预检复用原-packageproduct-history-协调)。
完整P1–P4仍active/partial，五项Hosting、AI coverage、早期构造/绑定及其它历史失败
未关闭。KD003未实施，KD011/A33待用户未采用。A108六值类原型因系统+17且收益不足拒绝。

## A107历史交付（2026-11-10，初始Worker封口归位）

初始V1五流封口的完整Rooted程序已归原HistoryPublication，直接复用原五锁循环；
默认False的commit/retire保持严格缺锁拒绝，合格empty-supervisor才走原恢复分支。
Code保Product/Linux/coding、quiescence/GC及checkpoint资格，无新manager/reader/IO回借。
Code−125/Core+164/系统+39；普通锁环合一，其余是职责迁移，非系统净精简。
当前Coding113219/系统648120，距15K尚98219，相对Goal−24536/+13326；其余1966源/13资源同。
候选44原验证过（含8既有固定对照），另273旧磁盘观察回放过；C54新增精确可选
消费者范围只缩减，原87成员/7节点49断言保持。详细成本、夹具修正、真实/受控范围
及未跑host-runtime限制见[KD004 A107](key-designs/worker-history-responsibility-convergence.md#a107初始-v1-封口复用原-historypublication)。
两源Ruff/限定mypy/依赖图通过；完整P1–P4仍active/partial，五项Hosting、AI coverage、
早期构造/绑定及其它历史失败不由本片关闭。KD003未实施，KD011/A33待用户未采用。

## A106历史交付（2026-11-10，历史读取任务归位）

历史读取的loop/容量/Task创建与失败close、保留/完成观察、shield/指纹/交付拒绝
和drain已归原Session runtime，直接复用原Transcript source/IO及settled_io；Code保
原领域reader/DTO、预算与错误政策、关闭顺序和薄入口。无新manager；原Catalog
TaskScope/join策略非等价，不强套。Code−49/Core+84/系统+35，职责归位而非算法去重。
当前Coding113344/系统648081，距15K尚98344，相对Goal−24411/+13287；其余1966源
及13资源SHA同。旧37回归过，候选扩大77过/36warning；旧21固定观察与候选21回放
均过（来源/SHA守卫），范围与限制见[A106](key-designs/resume-history-task-custody-convergence.md)。
另原UI/托管26项、导入边界165项及文档9项通过。两源Ruff/限定mypy/依赖图通过；
完整P1–P4仍active/partial，五项Hosting、AI coverage、
早期构造/Package绑定和其它历史失败未关闭。KD003未实施，KD011/A33待用户未采用。

## A105历史交付（2026-11-10，Catalog库存协调）

两项此前接受的原 Session/Catalog owner 现纳入旧消费者库存：只从已观察集合中
按精确路径和各自公共导入子集作可选减集。原7必需成员、PRIVATE存在条件、scanner
及3节点/8断言保持。76静态反事实与整模块逆AST证明未新增失败条件；无新PR gate。
原完整模块1失败/2通过，实际修正后3项通过，关闭A104观察到的这一个清单失配。
生产源码/兼容适配变更0，1968源及13资源SHA同；Coding113393/系统648046，距15K
尚98393，精简收益0。详见[KD009 §24](key-designs/startup-session-assembly-convergence.md#24-a105协调两项已接受-catalog-消费者库存)。
完整P1–P4仍active/partial；其它Catalog/Session历史失败、五项Hosting、AI coverage及
部分构造/绑定欠账不由本片关闭。KD003未实施，KD011/A33待用户且未采用。

## A104历史交付（2026-11-10，native fallback职责归位）

本地 native fallback 的整条固定深度 FD/根身份/枚举/关闭程序已归原 Resources
filesystem discovery，Code 保16键纯投影、正则/预算/诊断和原错误身份。直接使用
普通Source会读内容/递归/排序，故最小扩原 owner；两只读根属性 Protocol 保惰性
读取且不新增 Catalog 私有依赖。Code−110/Core+178/系统+68，属于职责归位，非
系统净精简。当前 Coding113393/系统648046，距15K尚98393；相对 Goal−24362/+13252。
其余1966源及13资源 SHA 同。原消费者5与243冻结观察联合248过，另 Loader39过；
Catalog原模块2过/1失败，在冻结旧源复现同一遗漏消费者清单，保持欠账且不改gate。
两源限定 mypy、Ruff及当前依赖图检查通过；真实/受控边界及完整成本见
[A104](key-designs/native-fallback-metadata-custody-convergence.md)。完整 P1–P4仍active/partial，
五项 Hosting、AI coverage、部分构造/绑定及原 Catalog清单欠账未关；KD003未实施，
KD011/A33待用户且未采用。

## A103历史交付（2026-11-10，普通孤儿恢复职责归位）

普通 Session 孤儿恢复的完整 GC/FD/根与 Worker 证据/registry repair 程序已归原
PackageProduct，Code 保前缀、标签、两薄入口及原 factory 拒绝→恢复→重试。复用原
锁、根借用、GC 与 lease repair，无新 manager/状态或 Code IO 回借；双平台顺序、
空集合差异、异常链和部分提交保原合同。Code−77/Core+121/系统+44，是职责归位，
不是系统净精简。当前 Coding113503/系统647978，距15K尚98503；相对 Goal 起点
−24252/+13184。其余1966源及13资源 SHA 不变。
原消费者35过/48平台skip/7安全deselect，含实际 Linux orphan；旧181冻结观察及
候选181回放均过，后续两次进程内 origin/SHA 守卫各181过，不重复计独立覆盖。
受控 Windows 不冒充原生通过。两源 Ruff/限定 mypy 通过；详细限制和接受见
[A103](key-designs/ordinary-orphan-recovery-convergence.md)。另原导入边界165项、文档9项及
当前依赖图检查通过。完整 P1–P4仍 active/partial，
五项 Hosting、AI coverage、部分构造/绑定欠账不由本片关闭。KD003 未实施，
KD011/A33 待用户且未采用。

## A102历史交付（2026-11-10，canonical Catalog清单协调）

A80已接受的原AppHost可选Catalog实现，现纳入两份遗漏的旧消费者清单。例外只
针对一个精确路径和已审公共值导入；保留14原测试/79断言、25原必需消费者及其余
门禁。只缩减旧失败范围，不新增必需路径或merge-failing条件；未改workflow/route。
两完整清单模块14项通过；64静态反事实与整模块逆AST证明其余约束保持。
详见[A102](key-designs/canonical-transcript-catalog-custody-convergence.md#a102-reconcile-the-existing-consumer-inventories)。
生产变更0，全部1968源/13资源SHA同；当前Coding113580/系统647934、距15K98580。
本片关闭A101观察到的两个清单失配，不把其等同五项Hosting大门全关，AI coverage
原失败及更早部分构造/Package绑定缺口仍在。完整P1–P4仍active/partial；KD003
未实施，KD011/A33待用户且未采用。精简收益0。
交付验证：72项不同的原架构检查分批通过（14+59执行，1文档节点复核重复），
文档9项及两测试Ruff检查通过；此前两个清单失败已在实际树关闭。Source/runtime
未变，未重复整产品/AI suite，也不据此宣布其它欠账或完整Goal关闭。

## A101历史交付（2026-11-10，Task观察去重）

28个精确重复私有操作体已归原Foundation两观察函数；创建/取消/重试及资源owner
原位，九个具有stdlib/固定依赖合同的源恢复原样。Coding−14、Foundation+9，其余
接收/消费者合计−27，全系统−32；当前113580/647934，较Goal起点−24175/+13140，
距15K尚98580。22生产源变化，其余1946源及13资源SHA同；测试probe127/数据478
行另计、不进默认PR route。最终542过/1skip，另70架构过/2原提交同失败；AI935过，
原与新coverage门槛均失败（未覆盖行数不变），不宣称全绿。
详见[KD004 A101](key-designs/owned-task-join-convergence.md#a101同一原模块的task观察操作去重)。
完整P1–P4仍active/partial，原五项Hosting欠账及A100之前的部分构造/绑定失败未关；
KD003仍未实施，KD011/A33仍待用户且未采用。不能把本批32行减少当成全量收敛。

## A100历史交付（2026-11-10，scoped-model失败交接）

完成工厂/Package绑定后，scoped-model解析、setter或Core Result失败，现在复用
原A98 Session custody；原Binding/Coding只有同Session身份匹配时才避免裸资源
提前清理。泛型及构造前失败保原行为，早期部分构造及Package bind失败仍未关闭。
Coding+7/Core+29/系统+36，非精简；当前113594/647966，相对Goal−24161/+13172，
距15K尚98594。新probe357行另计且不进默认PR route；15新检查分12+3两次通过，
41原消费者通过。原签名/DTO/持久格式及审计回调保持，源码仅三处改动，其余
1965源与13资源SHA同。SDK及静态检查终态另列于本节交付验证。
交付验证：70项分批通过（15新/41既有/14原SDK），文档9项通过；Ruff检查、
新Core/probe格式及依赖图检查通过。三源限定mypy（follow-imports=silent）通过；
直接mypy报传递依赖231条/5文件错误，未宣称全库类型通过，未重跑原基线全量。
Code整文件格式差异在原源同样存在，未无关重排。取消检查为直接抛CancelledError，
不等同Task.cancel调度验证；foreign检查是两个direct公开调用，不冒充双async Root。
详见[KD009 §23](key-designs/startup-session-assembly-convergence.md#23-a100scoped-model失败交接复用原session清理责任)。
完整P1–P4仍active/partial，五项Hosting欠账未关；KD003未实施，KD011/A33未采用。

## A99历史处置（2026-11-10，候选不采用）

A99已完成Windows cleanup authority六个证明方法的树外完整原型及成本核算。
Coding387→211（−176）、原PackageProduct模块739→973（+234），系统净+58；
新增两个Protocol、泛型基类及三个实现接点，只有一个实际产品子类，原capture/锁/
日志/资源owner均不退出，也没有第二份证明算法被消除。综合三独立视角，不采用
这个迁移形状：不能把方法换目录计成精简。原型另有漏导入cast的静态阻断；修复
该错误也不足以使架构方案值得采用，未安装或运行原型。

本批生产源码、兼容适配及资源变更均为0；最新生产交付仍为A98 `226600e5c`。
全部1968生产源及13声明/资源与A98终帧SHA一致。当前Coding113587、系统647930，
距15K尚98587；完整P1–P4及五项Hosting欠账不因此关闭。原型源码/原源SHA、全帧、
精确同体筛查与三独立评审保存在树外A99证据目录，不新增测试、PR gate或发布。
后续排除再次尝试此单消费者proof基类，检查原Core在Session工厂完成后、Result
返回前的scoped-model失败交接，先复现原失败与清理顺序，再判断复用A98 custody；
泛型Session及外层裸资源清理合同须一并核实，不能只加局部catch宣称闭合。
A100原行为已用真实Linux AgentSession观察：工厂完成后注入setter失败，原错误保持，
未附Session cleanup custody，实际native runtime lease在显式Session.dispose前已释放；
探针随后显式dispose成功。该1项原行为观察通过只证明缺口，不是修复或平台验收；
首次探针误用未注册asyncio marker收集失败，改用仓库原asyncio.run后通过，原失败
保留。尚未改生产代码，下一批须核清通用Session合同与完整外层清理顺序。

## A98历史交付（2026-11-10，未交付Session清理责任）

完成Core构造后的multiagent安装/SDK Result包装失败，现保确切Session清理责任；
原Store先关实际tree/Session再释放Transcript，失败保原pending条目供close重试。
同步调用者取得进程内显式异步清理入口，原factory issued事实不改、不后台伪关闭。
本批Coding+20/Core+150/系统+170，属于已复现恢复缺口修复，精简收益0；测试527行
另计且不进默认PR route。72实际检查通过（54原/12受控Core/6真实Linux入口），
另原SDK14项通过（合计86不同节点）；三独立实物视角接受，Ruff、相同三源mypy、
依赖/文档检查与完整计量见
[A98](key-designs/startup-session-assembly-convergence.md#22-a98完成构造后的session交付失败责任)。
当前Coding430源113587、系统1968源647930，较Goal起点−24168/+13136；距15K尚
98587。其余1965源及13资源SHA同；原公开签名/DTO/持久协议及原测试断言不改。
更早部分构造/Core scoped-model失败、实际notice-drain取消及跨平台不由本片证明。
完整P1–P4仍active/partial，五项Hosting架构欠账未关；KD003未实施，KD011/A33
待用户且未采用。下一步继续完整职责退出与真实重复消除，不能把本片增长称精简。

## A97历史交付（2026-11-10，Continuity迁移支路去重）

配置Continuity的首次安装与缺失迁移记录两条支路，已合用原先完全相同的
`migrate_legacy_enablement`及desired重读程序。`unseen or ... is None`保原短路：
首次不读取迁移Journal，已见安装只查一次；迁移、状态重读和后续拒绝时点不变。
原Core迁移owner保持，不新增helper、API、字段、框架、门禁或测试。
Code1609→1597，本批Coding/系统各−12（重复body/header−15，条件排版+3）；接收/
兼容适配均0。逆变换后全模块AST等原；1967其余源及13资源SHA不变。
原配置bootstrap模块30过；Ruff/format、单源mypy与现行依赖图检查通过。三独立
职责/运行/兼容视角对精确实物有界接受，不外推原生平台或完整Continuity收敛。
当前Coding430源113567、系统1968源647760；较Goal起点−24188/+12966，距15K
尚98567。完整P1–P4仍active/partial；原5项Hosting边界欠账未关闭，KD003未实施，
KD011/A33待用户且未采用。

A95缓存候选和A96普通Session整链重迁均未采用：前者现成安全IO合同不同且仅
51行残余窗口；后者与A35/A37/A49/A51同池，现有Construction/Catalog/Refresh/
Graph/Plugin清理已共享，尚未证明新增整体适配的收益。完整关闭资格与政策仍混合
未最终处置，不据此把5541行都判为领域必要，也不重复记已有机制收益。

## A94历史交付（2026-11-10，H5当前边界协调）

A63之前的显式Product query已直接采用Hosting adapter；A63将完整程序归原Session，
旧H5仅扫描Harness而遗漏原Code位置，故历史“无生产装配”不能继续作为全局Current。
本批只接受原Session operator文件中的adapter符号，另两个selector/router符号、
其他文件与Hosting反向依赖禁令保持；没有新增gate、运行路由或生产接口。
H5/H6及Hosting索引协调Current/History，generic Current默认、sealed-descriptor缺口、
no-fallback与独立native范围不变；operator仍遵循原可失败cleanup，不承诺必结清。
生产1968源码及13资源逐字节SHA不变：Coding113579、系统647772；本批生产净0，
累计Coding−24176/系统+12978，距15K尚98579行，不计作代码精简。
最终受影响检查25过，文档9过，Hosting原lint及35文件mypy过。扩大Hosting实跑
505过/8失败/53skip/4deselected，其中本次3处固定文本失败已修并包含于最终25；
其余5个原边界/清单问题在冻结HEAD复现，保持未关闭，不宣称全Hosting green。
详见[H5 A94记录](../hosting/harness-worker-adapter-h5.md#a94-reconciliation-evidence)。
完整P1–P4/领域化/≤15K仍active/partial，KD003未实施，KD011/A33待用户且未采用。
下一批核Arch缓存完整IO直接复用的安全/兼容/成本，候选尚未采用。

## A93历史交付（2026-11-10，完整Windows backend custody）

原PackageProduct接管candidate Wheel/member/hash、material review、install/read重验及
approval current的完整资源程序；直接复用原Hosting、Wheel、ReceiptIO、ApprovalRecords。
Code保3真实DTO/Reader/closure、产品准入/预算/实际类型与错误绑定，approve/revoke
业务协调保持。3个空slots私有方法提供者无实例状态、缓存或新manager，Self在原scope
构造原Code类。Code−176、接收+312、系统+136，含全部绑定/类型/import/格式成本。
当前Coding430源113579行，系统1968源647772行；其余1964原源与13资源SHA同。
相对Goal起点Code−24176/系统+12978；本批主要是职责归位，不能当全系统精简。
旧80操作、30 DTO/84原pickle及原消费者联合实际113过；仓库同110探针过。原
架构边界2过，额外H5检查在旧/新源均因原Session operator调用失败，单独待协调，
未放宽检查。完整证据与限制见[A93](key-designs/windows-backend-release-custody-convergence.md)。
完整P1–P4/领域化/≤15K仍active/partial，距15K尚98579行；KD003未实施，KD011/A33
待用户且未采用；H5现存规范/当前调用失配未关闭。

## A92历史交付（2026-11-10，复用原Continuity激活lease机制）

Generation activation lease已直接复用原CallbackPreparedActivationLease的完整consume/
abort/close、单次标记、Event与共享abort Task机制，退出第二份算法；两个必要阶段的
lease实例及原Gate/inner权威保持。Gen仅保晚属性、严格await、原准入/完成回执及
结清注销政策；无新组件、manager、状态表或Code IO回借。R1改变Event失败边界、
R2新增selfcycle均拒绝；最终R3保原clear/set/complete短路顺序且不存self绑定方法。
Coding430源113755行不变，本批原机制+19/重复体−47，系统净−28（无格式减量），
系统1967源647636行；相对Goal起点Code−24000/系统+12842。其余1965源及13资源
SHA同。原消费者164过/1原平台skip，冻结旧41项与实际持久探针均通过；详见
[A92](key-designs/activation-lease-lifecycle-convergence.md)。完整P1–P4/领域化/≤15K仍
active/partial，距15K尚98755行。KD003仍未实施；KD011/A33待用户且未采用。

## A91历史交付（2026-11-10，完整partial capture及关闭异常链修复）

Code完整partial-tree物理操作已退出，原PackageProduct直接复用WindowsStageInspection、
Product root借用与Worker现有whole-child close。公开Partial/Reserved DTO及产品准入
仍在Code；仅纯值构造函数进入原返回点，没有Code IO回借、新manager或四scope接口。
Core恢复原生with/try/finally：partial在children关闭前构造，full/reserved先关children
再做末次校验/构造。修复了A89扁平ExitStack遗漏的多重关闭异常链；旧失败未删。
本批Code−109、接收+137、系统+28（结构+47/格式−19）。当前Coding430源113755行，
系统1967源647664行，其余1963源及13资源SHA保持；相对Goal起点Code−24000、
系统+12870，不能把职责迁移说成全系统精简。原消费者271过，两个显式旧行为
探针118+90=208过；三视角评审及有限平台证据见
[A91](key-designs/windows-stage-capture-custody-convergence.md#a91完整partial-capture与原生关闭区域)。
完整P1–P4/领域化/≤15K仍active/partial，距15K尚98755行；KD011/A33待用户且未
采用，KD003仍未实施。下一批须从完整剩余场景核对实际原owner与重复机制；LSP
现有不同framing/生命周期不能用目录迁移或新通用RPC框架冒充复用成果。

## A90历史交付（2026-11-10，完整owner receipt捕获/发布接缝）

Code两套完整receipt捕获体已退出，原Session publication直接调用实际generation/
Resource candidate程序，复用已有三键identity作稳定排序。Code保产品选择、两个
纯字段projection和两个惰性facts getter；原target/fanout、flags/error、Graph准备/
提交与退休资格仍由原实例/调用方保持，没有新manager/Protocol/缓存或厚IO回调。
最终Code−91、原接收+71、系统−20（结构−18/格式−2），当前Coding430源113864行、
系统1967源647636行，其余1965源及13资源SHA同。三独立实物视角有界接受；原固定/
R2候选/实际source guard与56场景、145原消费者、14 SDK均有终态证据，见
[KD009 §21](key-designs/startup-session-assembly-convergence.md#21-a90原publication直接捕获完整receipt)。
R1补充集成78过/1 SDK目录准入失败保留；冻结旧源复现同unsafe，使用现有私有
tmp fixture后实际R2完整SDK14过，没有修改产品目录准入。完整P1–P4/≤15K仍
active/partial，距15K尚98864行；publication以外bootstrap/刷新/其它生命周期和
P1/P3/P4剩余保持，KD011/A33待用户且未采用，KD003仍未实施。

## A89历史交付（2026-11-10，完整Reserved capture实际复用）

Reserved、settled-unlaunched及retirement recapture的完整重复捕获体已退出Code，
直接复用A88原PackageProduct capture；complete/crash路径同批接入原标准ExitStack，
将真实公开Reserved DTO构造留在stage/root/ACL存活范围内。Core保持普通同步函数，
不增加generator/constructor callback/新manager；两类原错误域和独立payload预算保持。
Code−65、原接收侧−7、系统−72；A88+A89两片合计Code−155/接收+124/系统−31，
是两条完整程序合一的真实去重，不代表此前系统累计增长已经解决。
当前Code430文件113955行，系统1967源647656行，其余1964源及13资源SHA同。
原消费者/capture对照及新增Reserved全故障对照、三独立源码评审、mypy/Ruff/format/
文档和依赖图证据见[A89交付](key-designs/windows-stage-capture-custody-convergence.md#a89完整reserved捕获复用与共同寿命)。
验证是受控Windows端口上的真实POSIX文件/FD及同步异常，不外推原生Windows、
实际Task.cancel或全部进程crash。完整P1–P4/领域化/≤15K仍active/partial，尚差
98955行；下一步优先复核P2原publication owner的完整receipt捕获/发布重试接线
候选，尚未实施/接受。offline snapshot/attempt-reference等剩余范围保持，不能
把Code产品判据或已共享的cleanup再迁一次，也不为减少目录行数增加厚回调。

## A88历史交付（2026-11-10，完整Windows stage capture）

完整stage capture已归现有PackageProduct，直接复用原WindowsStageInspection与
实际Product root借用：ACL/root/stage/child寿命、marker与成员校验、payload大小/
SHA、末次identity及反序close一并接通，Code旧操作体删除。Code保精确intent
准入、公开Review/Error、外层GC及有真实消费者的薄helper；没有Worker反向依赖、
新manager、厚IO回调或第二份状态。私有临时captured值的实现owner改变已明确接受。
原61场景冻结观察及原有96消费者在实际源码共157过（10.02s），两源mypy/Ruff/
format通过；三独立视角获有界接受。原R4漏_identity导致的收集回归和一次重复
conftest注册的搭建失败均保留，不混为通过。Windows接口使用真实POSIX文件/FD
桥接，不代表原生Windows或实际Task.cancel验证。
Code434→344（−90），原接收源478→609（+131），系统+41；是职责归位，
不是系统净精简。当前Coding430文件114020行、系统1967源647728行，其余1965源
及13包资源保持。完整P1–P4/领域化/≤15K仍active/partial，距15K还差99020行；
下一步复核相邻offline snapshot、attempt-reference与stage retirement的完整闭包，
优先复用现有owner并消除重复操作，不重做A87已证实共享的cleanup链。
仓库完整可移植探针61过8.03s，原导入边界165过94.28s；探针首版预算表达的
25过/36失败及严格公式修正均保留。详情见[A88交付](key-designs/windows-stage-capture-custody-convergence.md)。

## A87历史交付（2026-11-10，Windows cleanup当前调用链复核）

对A82的‘厚Code IO回借’判断作实物纠正：当前cleanup的orphan/inventory/native
回调已是Code准入和薄装配，实际目录/FD/journal/Job操作均由原Core/Hosting执行。
三独立视角沿叶子核实，不能重新迁移或新增collector并冒称收益。registry与GC锁
边界、两次独立native读取和C5重验不可合并。Code的模式/身份/证明政策继续保留。
真实不同残留是windows_stage_review完整stage capture物理闭包，候选接收者为
现有PackageProduct结合原WindowsStageInspection；不使Worker反向依赖Product。
方案尚未实施/接受，须先冻结旧行为及证明全部接收/适配成本，不预支减量。
完整路径和限制见[当前链复核](key-designs/windows-worker-cleanup-current-path.md)。
本片生产/测试/fixture零变动，完整1967源及13资源SHA同；Code114110/系统647687。
只作静态审查，不声称运行或Windows原生验证。完整P1–P4/领域化/15K仍active/partial。

## A86历史交付（2026-11-10，retained receipt精确查找实际复用）

Code公开单条receipt读取与Core恢复的两处相同扫描，改为直接调用原ReceiptHistory
的find_retained_record。两入口原Product/type/hash校验保留在history构造前；原
read_records(retained_only=True)完整读取、guard/FD退出后按原顺序取首个匹配对象。
V1/V2/archived读取程序原AST保持，没有新索引/缓存/状态/回调。公开DTO/签名/wire
不变，未修改fixture/probe/断言。原恢复/清理固定观察、receipt访问及V2共155过
（19.82s），三源mypy/Ruff/format通过，三独立实际视角窄接受。最终正常格式下
Code890→883（−7）、Core恢复1402→1393（−9）、原ReceiptHistory425→436（+11），
接收侧合+2、系统−5；不是新增模块再包调用。其余1964源SHA及13资源相同。
当前Coding430文件114110行、系统1967源647687行，完整P1–P4/15K仍未完成。
下批继续处理完整效果回借/装配闭包，不把这一精确读取去重代替大范围剩余职责。

## A85历史交付（2026-11-10，Catalog实际factory/type绑定）

退出三个仅返回原factory/类的虚拟getter；Code构造时持有同一实际对象/类，Core
直接使用三个typedfields，不引入profile框架/新owner。owned raw先入pending再
构造wrapper、legacy构造在try外、create失败恢复和原close借用边界保持。既有
实例不再跟随私有module alias晚替换，这是明确接受的内部行为差异，不改公开
DTO/API/持久格式。两原故障hook仅改注入实际class.__init__，完整输入/断言/期望
保持。首64过/2挂点失效失败保留；纠正挂点后66固定及原三个Catalog模块共111过
（42.36s）。另一次测试路径误写导致未收集，也保留为搭建失败，不当生产故障。
Code931→919、Core721→713，分别−12/−8，系统−20；全部接口/格式计账。
当前Coding430文件114117行、系统1967源647692行；其余1965源SHA与13资源同。
两源mypy与Ruff、Core新增区format通过，Code原布局保留；三视角实际窄接受。
完整P1–P4/15K仍未完成。后续从已定位的少层收益继续推进完整效果回借/装配闭包，
不以这20行替代大范围剩余职责，KD011/A33及KD003边界保持。

## A84历史交付（2026-11-10，Catalog legacy-open单消费者间接层退出）

将唯一消费者的私有legacy-open helper并回同一原AppHost owner方法，删除中间
调用/五项callable参数搬运及泛型签名。入口仍依原顺序捕获五个boundcallable，
随后完整操作体AST与旧helper相同；构造/restore仍在try外，失败dispose及覆盖
边界保持。全模块逆向AST证明通过，公开API/DTO/持久字节/状态权威不变。
原31值与35完整custody观察共66过（27.36s），probe/fixture/断言未改；单源
mypy/Ruff/format通过，三视角实际窄接受。接收侧/系统−18，Code0，无新接口。
当前系统1967源647712行、Coding430文件114129行；其余1966源SHA与13资源同。
这是具体少一层调用，不代表系统累计增长或完整P1–P4/15K已经解决。后续继续
核A80实际构造绑定/虚拟getter、A78装配及A56效果回借，原兼容/恢复义务保持。

## A83历史交付（2026-11-10，cleanup authority私有转发退出）

按A82成本审计退出两个仅原样super调用的私有覆盖，直接继承原Core验证程序。
Code cleanup authority源153→113；公开方法/DTO/authority身份及Core源码保持，
普通、UnderGuard和Registered沿同MRO/同self执行，C5仍绑定原公开验证入口。
私有方法反射的实现位置/泛型注解随继承改变，不冒称所有内部metadata不变。
原值及恢复/清理完整固定回归143过（23.09s），fixture/probe/断言不改；三独立
视角窄接受。Code/系统各−40、接收侧0；其余1966源SHA及13包资源同。
当前Coding430文件114129行，系统1967源647730行，距15K仍99129行。
这是少一层调用的实际清理，不代表累计增长已解决；完整P1–P4保持partial。
下一步继续A82已定位的实际接口/装配与效果回借问题，保持公开和恢复合同。

## A82历史交付（2026-11-10，系统成本复核与无消费者适配退出）

对原1845源冻结基线和A81全部1967源逐文件核实：A81系统净增12986，
不是Harness单独增长；Harness本身+31195、Code−23576，其他接收/上游区域
+5367。同期原main提交树净增3583，余9403包含重构及合并适配，不冒称独占归因。
现有证据证明职责归位，未证明全系统更简单；已定位A56效果回借、A80接口层和
A78重复装配等复杂度债。下一实施优先少层/去重，不继续只按Code目录减量选题。
完整组件账、口径及可减/必要边界见[系统成本复核](coding-convergence-system-cost-audit.md)。

本片实际仅删除A81误保留的无消费者私有_HistorySource及import，Code/系统各−10，
接收侧0；其余7个顶层定义AST保持，真实shared builder/公开DTO/持久合同保持。
原67固定加原公开兼容模块77过（5.76s），单源mypy/Ruff/format通过，三视角窄核
无阻断。当前Coding430文件114169行、系统1967源647770行，距15K仍99169行。
这10行不代表全量增长已解决；完整P1–P4/领域化/15K和原兼容恢复义务继续。
必要适度增长仍须有具体职责/复用/全部适配成本依据，不新增或放宽PR gate。

## A81历史交付（2026-11-10，完整delegated Goal Work/Session轮次交接）

从A80 `a442f3c7a`接续；完整family选择/确认、Work创建/交付/完成、报告发布、
失败interrupt、取消/idle结清及release/close重试已接入原HarnessWork Session集成。
固定watermark历史回放/图片水合归原Harness Session集成；直接复用原MultiAgent
control/runtime、Transcript、BlobStore、ContextFactory及ModelCallAllowance。
Code保真实类、Product factory/SDK接缝及纯选择/冻结/报告/evidence政策。

实际Coding430文件114179行、系统1967源647780行：Code−327、Core+477、系统
净+150；其余1963原source SHA与13原资源字节同，全部兼容/policy/绑定/格式成本
计入。是职责迁移，不称系统去重；距15K仍99179，完整P1–P4保持partial。
相对本Goal原137755/634794基线，累计Code−23576（约17.1%），系统+12986；
不把接收增长冒称系统精简，原完整15K/职责及兼容条件保持。

迁前四原consumer模块83过（595.92s），R2原delegated/inherit/release12过；实际
R4同四模块83过（1083.99s），原共享MultiAgent/context/RunHandle与import boundaries
209过（351.83s）。原28值/API/wire及完整38 Task/round/失败/取消观察均已独立冻结，
旧固定及实际同观察通过；落盘显式探针67过（12.01s），六报告场景直接命中新Core
publisher并禁旧helper。三独立实际代码视角无本片具体阻断，Root作有界技术接受。
AI935测试通过，但原覆盖率阈值失败；旧A80同935过且79源完整逐行coverage完全同，
确认既有基线问题并保留，不称整条check-ai或全产品检查通过。
完整合同、候选修正与实际终态见[本片交付](key-designs/delegated-goal-session-convergence.md)。

后续继续普通Worker、启动/Plugin/Session、其余托管/Continuity及入口/存量职责；
原GoalCoordinator/ExecutionScope/PlanningWork直接复用不重复计益。
KD003未实施，KD011/A33仍待用户且不采用；本片不代表整个C12、P3/P4或全Goal完成。

## A80历史交付（2026-11-10，完整canonical Catalog custody）

从A79 `489929afd`接续；canonical create/find/list/display-discovery/open、owned
post-delivery candidate custody、claim/close及Managed Store探针/根观测整体归现有
AppHost/Harness集成与原Transcript owner。直接复用原scan/header/fingerprint、
Factory/Writer及StoreAdmission；不激活dark adapter，不另建catalog对象或状态机。
Code保真实类/公开签名、identity/metadata/compatibility/view政策及薄入口；history
preview/navigation五方法原AST保持，窄history currentness guard的原effects明确保留。

实际Coding430文件114506行，系统1966源647630行：Code−358、Core+947、系统
净+589；其余1961原source SHA同，13原package资源字节同。全部Protocol/泛型/
动态getter/构造/薄方法/import/格式计账，是职责迁移，不称系统净去重；距15K仍
99506，完整P1–P4/Goal保持partial/active。

原五consumer模块88过，R5同88过；原31值/三完整Header bytes对R5固定31+guard
32过，portable期望仅从原raw转换，原31及候选31+guard通过。原35运行场景完整
执行通过；固定重播按原公式约束路径/continuity/title/filename排序，同输入并发
仅允许两条实际旧完整trace。R5同35及直接复用原模块的portable35分别通过。
实际66固定+原88共154过（38.07s）；另外边界172过1旧精确事实失败保留，旧源
同节点复现两条原遗漏，仅RHS加三真实路径，原8func/单节点7assert/scanner保持，
同1节点修后通过。实际AppHost关闭/重开及发现到交互原consumer另14过1旧loader
挂点失败保留，旧源同节点通过；仅retarget实际Transcript loader后同1节点通过，
五func/29assert/原输入及超时全保持。实际5源mypy及源码/probe Ruff通过，完整来源、失败/修正、有限
边界和实际三视角接受见[本片交付](key-designs/canonical-transcript-catalog-custody-convergence.md)。

后续继续普通Worker、启动/Plugin/Session、其余托管/Continuity及入口/存量完整职责。
原summary/dark adapter/Factory._projection均有不同合同，不用较窄摘要代严格路由；
原已有机制直接复用不重复计益。KD003未实施，KD011/A33待用户且不采用；本片不
代表whole hosted_catalog/history、任一整波次或全Goal完成。

## A79历史交付（2026-11-09，完整Product selected revision输入）

从A78 `3e3af964e`接续；selected snapshot到live handle、builtin/external验证、
host distribution lock、package/binding/plugin/resolution及前缀失败关闭整体归原
PackageProduct；实际installed member读取与完整Wheel bytes归原ExactProductSourceFiles。
直接复用原currentness、Plugin DTO/resolution及distribution resolver；Code保真实
Artifact/spec、Product规则/metadata、纯位置值/原owner构造与薄入口，无Code IO厚回调。

当前Coding430文件114864行，系统1964源647041行：Code−280、Core+564、系统
净+284；其余1959原source SHA同，所有类型/绑定/适配/格式成本计入。是职责迁移，
不是系统净去重；距15K仍99864，完整P1–P4/Goal保持partial/active。

旧33值/完整Wheel字节观察先过，外置33加origin guard34过；独立完整source守卫
下的48协调/失败观察旧源和R2候选各48过。实际同81固定加30原消费者111过
（10.73s）；双关闭、前缀关闭首错停止/覆盖主异常、OR短路和两原模块root位置保持。
另原distribution/Resume/真实hosted消费者20过；原相邻架构63过5事实失败保留，
旧源复现既有3项后仅修现有RHS，同5失败节点修后5过（28.05s）；原68节点/
657assert/scanner保持。实际5源mypy、9目标Ruff及7源/probe format通过；统一架构
文件3处原format差异保留，三实际视角无本片阻断。具体相邻回归、
原失败/修正、有限边界与全成本见[本片交付](key-designs/product-selected-revision-custody-convergence.md)。

后续继续普通Worker、启动/Plugin/Session、托管/Continuity及入口/存量完整剩余职责。
原Catalog/Graph/approval/cleanup机制直接复用，不重复计益，不重启已拒managed包装。
KD003未实施，KD011/A33待用户且不采用；本片不代表全Goal完成。

## A78历史交付（2026-11-09，完整Linux恢复与cleanup evidence）

从A77 `9756a965d`接续；registered review/lease repair、payload repair、registered
C5与settled重开、顺序恢复driver、ordinary crash C5、cleanup evidence及POSIX C5
Store寿命整体归原PackageProduct。直接复用原Registry、Storage/RepairJournal、
C5 Coordinator及A77 proof/strict GC。Code保14/8字段真实DTO、公开Evidence/Store、
静态authority身份、wire政策和薄入口；不保扫描/修复/结清厚回调或第二状态机。

当前Coding430文件115144行，系统1963源646757行：Code−829、Core+1437、系统
净+608；其余1954原source SHA同。全部类型/绑定/薄外观/格式成本计入，是职责迁移，
不是系统净去重；距15K仍100144，完整P1–P4/Goal保持partial/active。

旧85 IO观察加reflection共86先过（36.73s），完整树外候选同86过（37.42s）；
另57原API/codec固定加9源origin guard共58过（2.60s），原A77固定121对候选通过。
原消费者迁前128过（279.24s）；实际143本片固定+121原history固定+128原消费者
共392过（502.63s），15原selector排除；相邻owner/import/V2/Windows原消费者
200过（355.40s），1原排除。UID夹具固定后143观察加真实Storage故障hook共144过
（20.65s），旧源同hook按原alias定位另1过；原392/200不因夹具修正重复计数。
原架构迁前24过3旧owner事实失败保留；仅修既有枚举，27节点/208assert/scanner
保持，原native测试唯一hook归实际Storage，1171assert/raises及selector均保持。
实际9源mypy、15目标Ruff、11源format、文档9项/links/freshness/plan/diff通过。
三独立方向/原型/实际代码视角有界接受，完整来源与验证限制见
[本片交付](key-designs/linux-worker-recovery-convergence.md)。

后续继续P1普通Worker整体路径、P2启动/Plugin/Session、P3托管/Continuity及P4
入口/存量的剩余职责；直接复用已有机制，不重复计本片或原引擎收益。KD003仍未
实施，KD011/A33待用户且不采用；本片不代表全Goal完成。

## A77历史交付（2026-11-09，完整Linux history proof）

从A76 `f2c7a6fe7`接续；retention、gated offline、committed V2与strict GC完整
程序归原PackageProduct，纯join/Review派生归Worker.history。直接复用原Journal、
Snapshot/Checkpoint/V2 Reader、PayloadStorage/RepairJournal、A70 native与A76
topology。Code保实际DTO8/41/5自有字段、公开签名/薄getter、政策与原外层锁，不
保Code history/scan/verify厚回调或第二执行器；两种判定及独立重读不合并。

当前Coding430文件115973行，系统1962源646149行：Code−768、Core+1232、系统
净+464；其余1954原source SHA同。全部适配/Protocol/构造/getter/import/格式成本
计入，是职责迁移；距15K仍100973，完整P1–P4/Goal保持partial/active。

旧121固定先过（18.00s）；完整树外候选含8源origin校验122过（33.12s）；真实
worktree同121加原27消费者148过（39.27s）。原型两具体阻断、夹具搭建与collect
失败及147过/1旧hook失败均保留；仅将旧root-swap hook移至实际owner，逆映射后
1171原assert/raises保持。相邻原preflight/commit/V2/checkpoint/receipt和架构
边界203过（114.62s）；8源mypy、10源Ruff、9源format通过，三实际视角有界接受。
全部来源/有限边界见[本片交付](key-designs/linux-worker-history-proof-convergence.md)。

下一批继续registered恢复driver与cleanup authority的完整闭包，直接使用已共享
proof/GC程序，不重复记原引擎收益。其他P2/P3/P4义务继续，单批不代表全Goal；
KD003未实施、KD011/A33待用户且不采用的边界保持，与本片无依赖。

## A76历史交付（2026-11-09）

从A75 `8e5a52229`接续；bootstrap、Arch writer与Worker无引用attestation共同使用
的完整topology read/create/reopen程序已归原PackageProduct。直接复用原RootedIO、
epoch与实际WindowsReceiptIO，无Code扫描/写入厚回调、新manager或重复存储体。
Code保closed kinds、动态wire、hash、准入/GC scope和实际4字段DTO。

Coding430文件116741行，系统1960源645685行：Code−50、Core+103、系统净+53，
其余1958旧源SHA同。全部接收/适配成本计入，是职责迁移；距15K仍101741，完整
P1–P4/Goal保持partial/active。A51同类managed候选继续暂缓，没有换包装重启。

固定79先在旧源全过（3.12s）；迁后同79加原33消费者共112过（19.08s）。POSIX
实际RootedIO/文件/FD；Windows receipt/epoch及GC准入端口受控，取消为同步异常，
close故障在真实关闭之后。三实际视角有界接受；两源mypy及Ruff/format3源通过。
补充原architecture/Product/GC为173过/1前序边界失败，原起点同节点复现；独立修正
A68两条精确primitive导入事实后该节点1过（1.92s），生产不变，不把原整批称全绿。
完整来源与限制见[本片交付](key-designs/backup-topology-custody-convergence.md)。

下一步继续registered恢复的完整history proof/GC revalidation及驱动闭包，不把
backup这一条依赖关闭当全部恢复完成。剩余P2/P3/P4仍按全量账推进，不重复计已有
机制。KD003未实施；KD011/A33原待用户边界与本片无依赖，保持不采用。

## A75历史交付（2026-11-09）

从A74 `20033880e`接续；准备Task/交付Task/未交付operation/cleanup debt/loop五份
状态及prepare/consume/abort/drain完整custody归同一原SessionLifecycleRuntime。
原_prepare_candidate与PreparedOperation状态机直接复用，Code保领域准入/build、
真实DTO与首输入，不留第二manager、镜像账本或完整Code.prepare厚回调。

Coding430文件116791行，系统1959源645632行：Code−88、原Core+160、系统净+72，
其余1957旧源SHA同。完整适配/Protocol/字段/格式计账，是职责迁移。距15K仍101791；
P1–P4和完整Goal仍partial/active，领域化及必要保留成本继续核实。

原真实55消费者先通过；固定37先在旧源全过，迁后同37加原55共92过（114.72s）。
真实Task.cancel/双取消与原native operation、失败候选/debt原对象重试均已观察；
probe的domain/Session/Product端口受控，3.11 completed Future不等于原生3.12 eager。
原test仅7处私有观察读新实际owner，逆映射后全模块AST同，97原断言/raises保持。
另原首输入/UI/Product/Transcript边界35过（174.86s），三个实际视角有界接受。
两源mypy及Ruff通过；原两源全文件format基线已失败，保原无关布局不泛化重排。
完整来源/限制/成本见[本片交付](key-designs/prepared-operation-task-custody-convergence.md)。

继续原全量职责剩余处置，下一批优先剩余启动/装配或Worker完整路径的直接复用。
不把已接入Construction/Graph/Catalog再次计益，不将薄壳行数当必要下界。KD011
仅是待用户的Transcript Continuity导航候选，与本片无依赖；A33待用户、KD003未
实施均保持，完整P1–P4继续，不以本片代替全Goal。

## A74历史交付（2026-11-09）

从A73 `039d787ed`接续；三类Linux payload debt的preview/review/list、repair、
read/reopen和retry完整程序已归原Worker payload组，直接复用Storage、RepairJournal
与RootedSupervisor。Code保13公开入口的真实DTO/type准入、原Product离线政策与根
借用scope，不提供扫描/验证/写日志/删除厚回调。Registered不同证据合同仍待处置。

Coding430文件116879行，系统1959源645560行：Code−129、Core351、系统净+222，
其余1957旧源SHA同；全部薄入口/cast/注解/格式计账，属于职责迁移。距15K仍101879；
P1–P4和完整Goal仍partial/active，领域化及必要保留成本继续核实。

旧113固定先在旧源全过；迁后同113加原消费者164过（107.02s）。首轮111过/2随机
head临时名trace失败保留，只修probe逐名归一并从原raw重算两trace hash。真实IO/
journal/DTO；补充边界16过/1旧依赖事实失败，更新精确模块事实后固定113+原断言114过；
原49架构及1171消费者断言AST保持，三实际视角有界接受、types/static通过。
Product准入端口受控；同步CancelledError不外推Task.cancel，close后
故障不证明close前泄露。当前实现与全成本见[本片交付](key-designs/worker-payload-recovery-convergence.md)。

下一步继续评估prepared-task寿命或剩余启动装配的完整场景，优先原Session lifecycle/
Construction/Graph复用；不把已共享机制再次计益，不将行数窗口当必要下界。KD003
未实施，KD011/A33原待用户工作件保持；完整P1–P4继续，不以本片代替全Goal。

## A73历史交付（2026-11-09）

从A72 `2dfe75fee`接续；Definition approved-resolve和Activation到Session inputs
的完整协调已归原DeclarationHost、ComponentHost及CompositionAssembly。Code保产品
Profile/路径/错误类型/原issuer与Resume准入，两薄入口均接实际消费者。既有Base、
Product及legacy Capability原已共用此程序，不重复计去重收益；Continuity不同合同未合并。

Coding430文件117008行，系统1958源645338行：Code−107，接收原三组件+272，系统
净+165，其余1954源SHA同。全部类型/适配/文档字符串/格式计入；这是职责迁移。
距15K仍102008；P1–P4及整个Goal仍partial/active，必要领域保留成本继续核实。
[本片设计、固定来源与验证限制](key-designs/product-approval-closure-convergence.md)。
固定56先在旧生产通过；迁后同56加原消费者138过（129.84s），原Resume/Session graph
及唯一入口断言31过（13.84s，1原warning）。三实际视角有界接受；原全SDK smoke
在迁前因祖先权限unsafe失败保留，不称全绿；四中断探针是KeyboardInterrupt，
不外推Task.cancel/真实Resume enrollment。

A72全量剩余账保留历史起点，本片只关闭其中审批协调程序；Worker payload recovery、
prepared-task寿命以及P2其他混合职责仍待完整场景处置。后续按复用/依赖/完整路径收益
选择，不把10文件窗口或当前声明语法行当可删预算/必要下界。KD003未实施，
KD011/A33原待用户确认边界保持，不自动采用。

## A72历史复核（2026-11-09）

生产停在已接受A71 `2c322a821`：Coding430文件117115行，系统1958源645173行，
本次新增生产精简0。430源码SHA/行/定义/import与28组处置已重核；领域语义、
公开兼容与当前实现分账，未发现可证的>15K必要下界，也未证明目标必可达。
9607当前语法候选行不是保留成本或删量；完整P1–P4、≤15K及兼容恢复要求保持。

[全量剩余职责与保留账](coding-responsibility-remaining-audit.md)明确全部组的原
owner、现成复用、残留义务和三视角限制。最大已定位P2十源交互窗口12560行，
不作为可删预算；下一候选是原owner的完整Definition approved-resolve及Activation
到Session inputs程序，接口/实物/成本尚待设计，不能重复计已有Base/Catalog/
Graph/cleanup收益。Worker完整payload recovery与prepared-task寿命为备选。
KD003未实施；KD011/A33原待确认边界保持，继续无依赖的整体职责工作。

## A71 已交付状态（2026-11-09）

A71 从`d86482c26`继续完整 P1–P4。Windows Installation root lineage 的完整
bind/inspect/restore intent/receipt publication、删除前驱重放、代际围栏、codec
及write-or-match归原Harness Plugin Management。直接复用原receipt IO、目录
组件及实际DeletionTransaction.events/close；Code不提供历史/读写厚IO回调。
Code保七字段真实DTO、key/path/epoch/runtime准入及九条薄入口，原restore事务
操作体不变。整lmux命令迁移因底层已复用且交互混合明确拒绝。

Code674→328（−346）、Core592、原restore857不增行，系统+246；当前Coding
430文件117115行、系统1958源645173行，其余1955旧源SHA相同，距15K仍102115。
这是职责迁移，含全部协议/绑定/薄入口/格式成本，不称系统净精简。

86固定旧观察在旧生产先86过；迁后同86加原4 lineage共90过（3.03s）。真实
receipt文件/FD/原deletion解码与sequence，native ACL/identity端口受控；fixture
保完整结果/异常/tree及全有序trace的条数/SHA，原raw/source guards留存树外，
expected不来自替代实现。旧30原消费者和capture90终态分别留存，不累加重叠。

更广原消费者117过、42原Windows skip、7原selector排除（45.55s）。两原测试
24/959 assert及raises AST、节点与参数/选择器不变，仅实际hook归新owner。
首mypy发现target缺只读root_path_digest；最小Protocol补足后2源通过，无Any/
ignore或运行检查。三个实际代码视角有界接受，原stage/重试/异常差异保持；Ruff/格式、文档9项、
依赖freshness、plan和diff检查通过。
完整来源、成本及限制见[本片交付](key-designs/windows-installation-root-lineage-convergence.md)。
完整Goal未完成，继续重核剩余P1–P4与必要领域保留成本；KD003、KD011/A33
原未实施/待确认边界不自动采用。

## A70 历史状态（2026-11-09）

A70 从`12f67b71a`继续完整 P1–P4。Linux H6 Product native release 的完整
review/install/repair、receipt/source 校验及当前 launch material 读取归原
Harness Package Product，复用既有 Posix Product owner、A67 verifier、A69
approval owner.current、Wheel inspector、noreplace 和 write_all。Coding 保留
公开 DTO/Reader 身份、精确签名和纯 Product profile/类型/版本绑定，无 Code
厚 IO 回调。原临时安装清理、repair 保留 debt、双审批/身份校验及不同 readback
次序保持；原 receipt/RECORD/source 数据无需迁移。

Code 两源735→225（−510）、新 Core688、系统+178；当前 Coding430文件117461行，
系统1957源644927行，其余1954旧源SHA不变，距15K仍102461，完整 Goal 未完成。
全部类型、profile、薄适配及格式均计账，不把职责迁移称作系统净精简。

123 固定旧观察在原源码下全部通过；迁后同123加原A67 reader112合计235过
（5.31s）。真实 inert ZIP/文件/FD、短写/零进展、取消/中断、fsync/close、
审批变化、stage/root 替换、rename 冲突、receipt/source 和六条同盘重试均有
原观察；原随机 stage 名归一漏项导致的100过/17 trace失败记录保留，只修
探针后在原source guard下另捕稳定观察，未用替代实现生成 expected。

原candidate-wheel/native CLI/C54与A69审批消费者148过、16原live/host节点
排除（297.21s）。三个独立设计及实际代码视角无本片阻断；3源mypy、Ruff及
格式通过。多stage快照归一的盲点用真实目录名断言补齐，同一节点在原12f干净
验证worktree和迁后各1过；fixture不变、不作为额外场景累加。验证worktree确认
干净且分支已被任务HEAD包含后安全删除。原消费者仅14行hook改动，1171原
assert/raises与选择器保持；C54只去过期import事实，49assert/全部test函数AST同。
文档/依赖/plan实绩及来源见[本片设计与交付](key-designs/linux-product-native-release-custody-convergence.md)。
KD003 bytes-import、KD011/A33 原待确认事项及其余 P1–P4 保持剩余，未自动采用。

## A69 历史状态（2026-11-09）

A69 从`89992a383`继续完整Goal，原1955生产源及两完整原模块已保存树外。
三native approval值机制/完整decoder/Rooted binding-load-change已归Worker.history；
原两平台replay→CAS→absent→count-capacity→create共用一份纯程序。Code保公开
DTO字段/FQN/slots/frozen/四classmethod签名、owner准入及原GC+bind/lock→current
次序。Windows原严格canonical/字节容量/initialized/ACL/visible程序独立保留。
Code448→242（−206）、WindowsCore392→344（−48）、新Core432、系统+178；
当前Coding430文件117971行、系统1956源644749行，其余1953旧源SHA不变，距15K
仍102971，未完成Goal。不把完整职责迁移和单一选择去重冒称系统净精简。

原fixture种子文件因umask0002为0664，被原Rooted读拒绝；修正输入为0600，另存
旧观察，保留52过/2失败与一次未加载项目conftest的无效launcher。新probe Duck
repr随机地址又被独立复跑发现，仅该输入固定repr并在原source下单独捕获新例，
旧expected未覆盖。最终101固定观察包括真实float canonical拒绝、bool版本、原
pickle/签名、late codec/limit/error、满容量原对象replay、部分append及duck revoke
持久后下一read失败。重放/字节/撤销旧不对称未借重构修补。

迁后101观察+原native父目录节点102过；mypy两override错误由Generic绑定关闭，
公开签名未改，typed DTO32及native scope33过。意外多选的3旧parent探针失败，
在原899干净验证worktree同3复现；仅修模拟owner/实例v2端口后4节点（原256
观察）过，原断言/fixture保持。验证worktree确认干净且分支被任务HEAD包含后
安全移除，无force。原Windows IO/read scopes迁前256过（8.45s）。

最终durable/原parent+Windows IO/引用checkpoint/release reader/边界首轮490过、
2事实失败（32.94s）；C54只补当前nativeapproval consumer，C55原前三cleanup
token跟随此前真实attempt-lifecycle owner，binder/activation/bridge/forbidden不变。
原两失败节点2过（17.54s），原492节点均有最终通过证据，不称单次492全绿或
重叠累加。无新增CI discovery/catalog/routes/workflows/platform/required gate。

三个独立设计及实际代码视角无本片阻断，实施owner有界接受；3源mypy、Ruff/
格式、文档、依赖freshness、plan及diff检查通过。Rooted物理IO真实，Product
authority和Windows native ports受控；不外推原生Windows/完整授权/全部Goal。
完整来源、SHA、成本、原失败与局限见[本片工作件](key-designs/native-approval-journal-convergence.md)。
native install/repair及其余P1–P4保持剩余，KD003、KD011/A33未自动采用。

## A68 历史状态（2026-11-09）

A68 从`60944e6d4`继续完整Goal，保留专用任务worktree和各lane用户改动。
完整Continuity临时载荷mkdir/路径准入/独占写入/双FD与inode固定/身份删除及
atomic取消结清归原Harness.Continuity。Core单label纯绑定，无Code IO回调；
直接复用原write_all与await_owned_task，原特殊shield取消程序保持。
Code保Bridge来源/限额/cwd/restore/abort/lease和其它32业务声明，AST全等原；
11旧stage定义退出，私有DTO定义模块/bound alias反射差异单列，字段/slots保持。

Code1555→1359（−196）、Core219、系统+23；当前Coding430文件118177行、
系统1955源644571行，距15K仍103177。所有1953其它旧源SHA不变，清单C04与
总量刷新。迁移、兼容及格式全部计账，不称系统净精简或KD003 bytes入口完成。

未改源码时原消费者14fail/3pass/1skip、新probe前两例fail，均因本机工作区
0775祖先被原规则拒绝。保留这些终态；仅用显式命令级fixture给每例私有/tmp
输入，保managed wrapper/指定runtime/产品权限检查，不改workspace mode。
43固定旧观察与17原消费者before/after各60过/1原skip；持久43对照无capture，
连同原Bridge/Provider/bootstrap/lease/import及边界151过/1原skip（31.43s），
不将重叠轮次相加。两种写取消首错/notes、重复取消、root rename保护新文件、
128collision及失败清理的真实FD/文件证据均固定；不外推全平台/SDK/模型执行。

原测试只迁故障hook到真实Core，62个assert及15个raises AST不变，节点和选择器
保持。三个独立设计与实际代码视角无本片阻断，实施owner有界接受。两源类型、
Ruff/格式、文档、依赖freshness、plan及diff检查通过，原CI发现/catalog/routes/
workflow/platform不扩大。AI原通过记录保留，相关实现/输入未改变。
详细来源、SHA、成本和接受见[本片工作件](key-designs/continuity-payload-custody-convergence.md)。
native install/repair厚IO回借形状未采用，仍是剩余职责；KD003及KD011/A33
原待确认边界不自动采用，P1–P4及≤15K完整Goal保持active。

## A67 历史状态及独立清理修复（2026-11-09）

A67 在专用任务分支完成 generated/installed Linux H6 release 的完整 inert
reader 闭环：目录、成员/稳定 stat、canonical catalog、RECORD/发行身份及 ELF
验证由原 Harness Worker 接管，复用原 bounded-prefix/ELF；Coding 保持公开
DTO/Error/reader、Product 回执/审批/GC/generation 及完整 install/repair。
Code 两源 −295、Core +365、系统 +70，全成本含接口/薄绑定与独立4行清理修复；
当前 Coding430 文件118373行、系统1954源644548行，距15K仍103373，完整Goal未完成。
其余1951旧生产源 SHA 不变；430行清单及28组汇总已刷新。

原生产改前105固定场景+1原unit通过106；为长期重放另固定source/version输入、
独占新建105旧观察，before/after同106过，第一组历史未覆盖。持久化显式probe
无capture路径，联合原C54/CLI消费者117过、1host-runtime排除（109.45s）。
真实文件、FD、catalog/RECORD/receipt验证；Product准入/approval受控，ELF未执行，
不能外推native权限/安装升级或全平台证明。纯迁移已提交`b4f44cd6e`。

后续仅为Core目录fstat失败增加close/re-raise，unsafe原分支保持，Code两源不再变。
原fixture字节不改，旧泄漏一例显式增加childclose/清空outstanding且异常图保持；
另7例覆盖每级目录、双close失败及KeyboardInterrupt/CancelledError。首轮111过、
2因探针匹配错误失败；只修探针定位后原2节点2过（2.60s），未重复已过111或将
旧消费者声称为新重跑。三个独立视角有界接受该故意清理修复，保留全部失败记录。

三个独立设计与实际代码视角均无本片新增阻断；实施owner有界接受迁移。三源
mypy、Ruff/格式、文档9项、依赖freshness、检查plan及diff通过。C54只刷新两项
实际import事实，原断言函数/谓词、CI catalog/route/workflow/platform不扩大。
既有AI通过记录保留，相关源码与输入未再变。详细成本、SHA、接受及局限见
[本片工作件](key-designs/linux-native-release-reader-convergence.md)。
KD011/A33待确认不自动采用；P1–P4其余完整职责继续推进。

## A66 历史状态（2026-11-09）

专用任务分支`harness/coding-convergence-delivery`继续完整P1–P4；A65已由
`b155b4b03`本地提交。A66将两平台candidate-update完整程序归原Package Product，
Code保产品准入/错误/JSON，原journal/Management/lifecycle/清理机制直接复用。
Code−143、Core+120、系统净−23；当前Coding118668/430文件，完整系统644478/
1953源，其余1950旧源SHA不变。相对原Goal Coding少19087（13.86%），距15K
仍103668；整个Goal未完成，系统仍比原634794多9684。

三独立设计/实际代码评审无本片阻断；96固定原观察+1原unit的before/after各97过，
持久化同96对照96过；原CLI/真实Management/Product消费者83过、1原native
Windows跳过、1host-runtime排除，未扩大支持范围。三源类型/Ruff/格式、文档、
依赖事实与计划检查通过。原捕获探针setup失败和无效节点launcher记录保留，
不改变产品掩盖；详细范围见[本片设计/交付](key-designs/worker-candidate-update-convergence.md)。

完整P1–P4、≤15K、存量与恢复义务保持；KD011/A33未擅自采用。后续继续按
剩余完整职责簇核现成机制、删旧及全部接收成本，不把CLI其它领域政策当作重复引擎。

## A64–A65续接历史（2026-11-09）

用户以完整P1–P4、Coding归属≤15K及优先复用Harness的Goal继续执行。
原A63的535份source/test/fixture/doc变更已逐文件SHA复制到专用任务worktree
`.worktrees/coding-convergence-delivery`，分支`harness/coding-convergence-delivery`；
原Harness工作区保留未改。树外5076文件归档SHA256
`8d67a73439c5e0540a0a0bdab8c20c7e79eed205b1d34fcc6b658a3907bd7a97`。
本地保存提交`9a5285723`仅是可追溯checkpoint，不代表完整Goal或本轮回归接受。
远程main实核仍`2aa2f7deb`，无远程发布。

A64发现继承的新增独立test文件未分类，原检查计划生成因此失败。将57份仅本地
探针改名`probe_*.py`并同步唯一跨探针import，fixture原位保留；相对原main的
既有测试文件发现集及catalog/workflow/路线不扩大。计划生成已恢复，266项
跨探针/原Foundation对照通过；57份探针2538节点全部收集成功。它们须显式
执行，不属于原CI自动覆盖。当前路径见[本地探针索引](../../testing/coding-convergence-local-probes.md)。

A65完整builtin Plugin install→handoff→runtime结清→enable及首次完成识别
已接通原Harness Package Product，共用一次历史证明。三独立设计及实际代码
审查无已识别阻断；31固定旧观察+1原测试的before/after各32过，类型/Ruff通过。
较广真实场景首轮240过/7架构事实失败/43原skip/7deselect；七失败事实修正后
同节点7过，未重复已过240。实现owner在实际三代码视角及终态核验后接受本片。
当前Coding118811（430文件），系统644501（1953生产源）：相对A63
Code−176/Core+240/系统+64，全成本计入，不称系统净精简。

[逐文件清单R2](coding-responsibility-inventory.md)刷新430文件当前行数/SHA与28组
汇总，保留原审计列；它不把候选处置改写成接受。完整P1–P4/15K仍未完成，
KD011/A33待用户事项未擅自采用。本片真实回归失败已关闭，并已提交`b155b4b03`；
随后按完整业务簇复核其余Worker、Session装配、托管/Continuity和入口机制。

## 起点与保存

当前分支`harness/coding-responsibility-convergence`，Harness长驻lane；控制lane未改。用户已激活新Goal，原`harness/private-data-lifecycle-design`分支未删除。切换分支未清理任何脏改动，原4,263份生产源/测试/架构文件已在产品树外保存约12MiB归档，SHA256 `f683ab915e86be6e1089305d9fe0fb166860ea4a4644ec89034f9a15fe605857`；完整逐文件内容指纹可复核，不用旧HEAD冒充新起点。

本轮基线Coding427文件/137,755行，四根生产源1,845文件/634,794行。P0设计结束时净减0；当前P1实物见下表。前序COD-PD-GOAL-001收益不重复计入，本轮整体完成比例不从文件数、评审次数或前序成果推算。

## P0 重要发现

1. Worker110文件/38,751行中，原Supervisor、分段history与部分平台Journal已经共享。只迁未归位机制，不再次开发这些已有能力。
2. Supervisor产品Journal525行的C07静态导入闭包43文件/18,156行，含32文件强连通簇；带lazy/type-only边，不是运行时循环证明。它促使先拆五流typed history、checkpoint权限和产品启动/清理政策，而不是单文件搬迁。
3. LSP/Arch当前9,296行与C08当前7,139行若全部永久留原样，已达16,435行，超过整个Goal上限且还未算入口/策略。故“前序已交付不重做”不能解释为任何Code残留都永久豁免：不重建已共享机制、不变更原合同，但仍须对残留通用记录/声明/绑定按本轮职责处置。当前尚未证明15K可达，也不因此放宽目标。

## 首轮工作件与当时下一步（历史）

[H-COD-KD-004 R3](key-designs/worker-history-responsibility-convergence.md)已形成可实施的首片设计。用户已接受图示职责方向；R2接受D1原storage覆写、固定path/动态scope-store和锁/退出时序。R3经原三位reviewer独立增量复核，均无实质架构阻断，实施owner内部接受五流读取/动作边界、公开dataclass薄外观+Worker机制mixin及全成本/交付合同，见[评审记录](key-designs/worker-history-responsibility-convergence-review.md)。没有把内部技术接受归给用户，也没有宣称实现完成。

已固定26个关键符号位置，并补存19个相关源文件中28个dataclass/182字段的原声明、默认值及方法清单，作为实施兼容对照；不是预测删减量。两个原值类型的薄类外观原型保持167条旧观察及有限pickle对照，仍不是完整Core迁移、五流兼容或授权证明，不能计产品删减。

兼容路线进一步比较了“继承数据类”与“公开字段/dataclass留Code、机制mixin在Worker”两种惯性变体，后者也保持同167预期及两类自身annotations。前者before/after各1 passed（3.58s/3.67s），后者1 passed（3.43s），不合计为独立167×3覆盖。数据评审明确：未直接比较所有canonical字节，pickle逆向只是同进程原类对照；这些是可行性输入，不是完整五流或实际迁移通过。

按D4实施：五流值/投影与兼容外观→纯reader/fence与原动作分离→Supervisor七hook接通、关闭/重开及原结清后下一attempt→完整首片三视角代码评审。完整diff、真实路径结果与实际成本是实施验收，不再作为动手实现前必须先有的外置副本。设计方向不重复请示；若出现新的实质架构变化则回专项处理。

## P1 A1：首批真实值与投影接管

已把Supervisor V2 key/base/replay机制、C5历史校验/投影与V2 replay、snapshot及prefix算法、checkpoint值机制迁入`harness/worker/history/`。Code保留原公开dataclass声明、相邻精确类绑定和Coding backup namespace谓词，原算法体随迁移退出。原Worker记录/状态表、分段历史和Journal仍是复用输入，未新增执行或物理存储引擎；Harness根目录无新增实现。

| A1结束时生产源码口径 | 起点 | A1结束 | 变化 |
| --- | ---: | ---: | ---: |
| 整个Coding | 137,755 | 136,561 | −1,194 |
| 新增Worker history六文件，含类型声明/构造绑定 | 0 | 1,387 | +1,387 |
| 四根生产源码总计 | 634,794 | 634,987 | +193 |

这是职责迁移，**尚无系统净减少收益**，没有满足整个Goal的净减条件。各类薄外观、接收方类型注解和构造cast全部计入，没有将迁移量当去重量。六个Code源文件实际变动，六个Worker文件新增；测试及固定fixture单列，不计生产源码收益。下一阶段应接管剩余三流和读取/围栏，借原组件收敛重复适配，不能只复制更多基类后宣布完成。

首批冻结实物经原三位reviewer独立代码审查，无本批中间接管阻断，详见[评审记录](key-designs/worker-history-responsibility-convergence-review.md)。原A1 frozen frame保留不变；随后修正Supervisor两个容量常量的同源引用，原Code局部限额patch仍为局部，按值导入语义不改。

实际验证：最终A1的17路径定向测试386 passed/120.19s，含原五流消费者、reader/prepared/stage/cutover、Supervisor分段/围栏/V2、公开值兼容及原import边界；容量同源修正后另跑受影响4路径11 passed/25.23s，两组存在重叠，不相加为独立397覆盖。新增167条固定旧观察验证实际实现，另有五个旧公开值的构造/自身字段、repr/frozen/slots、旧pickle及适用值的bytes对照；冷导入子进程明确拒绝Coding。它们不证明完整五流迁移、旧安装环境反向pickle或零性能成本。

五值fixture另经已校验原归档的1,818个Python生产源隔离子进程复算，实际类文件路径守卫通过，原expected未重写，外部pytest 1 passed/6.16s；这是原源码来源补证，不是重新生成期望。所有pytest沿原sandbox外、磁盘runtime、non-live/skip-host规则执行。

本批A1结束时仍待opt-in/receipt/start-gate三流及后续reader/storage；前三流已由下节A2接管。现存Code物理IO与批准/GC权限路径仍沿原实现，不能把原消费者测试通过误写为这些职责已经迁完。

## P1 A2：三流接管与真实去重

opt-in、receipt、start-gate的记录校验、fold、严格字节codec及V2 base/replay机制已接入同一Worker history责任组。Code保留原公开dataclass字段/名字、Product选择和IO、必要的纯codec绑定；Coding专用opt-in Policy DTO仍在Code。Core的Protocol只作静态值形状描述，实际准入继续用原具体类型的isinstance/exact-type，不因Protocol扩大接受集合。

五种V2 base的to_bytes/from_bytes重复体已退出，实际复用原RecordSchema字段遍历和同一内部canonical envelope；各流语义判定、嵌套类型、原list/keys检查、错误label/cause及RecursionError捕获差异保留。Schema在具体公开dataclass装配时编译一次，不新建全局registry/状态机，也不增加物理读写或完整历史扫描次数。

| 当前生产源码口径 | Goal起点 | A2结束 | 累计变化 |
| --- | ---: | ---: | ---: |
| 整个Coding | 137,755 | 135,611 | −2,144 |
| 新增Worker history十文件，含schema/类型/全部绑定 | 0 | 2,577 | +2,577 |
| 四根生产源码总计 | 634,794 | 635,227 | +433 |

A2本片相对A1.1是Code−950、接收方净增1,190、系统+240。单独看三流迁完后再收敛schema这一步，十个原文件减少167行，新增共同codec59行，**阶段间真实去重108行**；这不抵作Goal总体净减，整个系统仍比起点多433行。迁移、去重、兼容成本分别计账，15K及系统净减条件继续未满足。

关键兼容差异有实际反例：receipt在调用纯codec时读取原Code的codec/限额，opt-in/gate的V2 parser仍用原导入期限额；gate记录的Session scope不被强改成Product base scope。共同schema按dataclass字段次序读取属性，具体不可变值的字节保持；不扩称任意有副作用getter或私有热替换轨迹等价。五类DTO的全部dataclass字段是协议字段，未来辅助字段和格式演进不得由for_dataclass自动推定兼容。未证明零CPU/导入成本。

原归档隔离捕获九个公开record/base/replay值及五base的325条wire接纳/错误观察；每类定义文件守卫在旧src且独占创建，existing expected不重写。定向527 passed/18.59s，随后22路径实际消费者集成574 passed/23.52s，包括原Windows候选消费者、checkpoint/read/prepared/stage/cutover/commit；集合重叠，不累计为独立1,101项。三视角静态代码审查无本中间接管阻断，见[评审记录](key-designs/worker-history-responsibility-convergence-review.md)。固定样本不外推完整IO/授权/未知写入恢复或native Windows支持。

**A2结束时的下一路径：** 收敛checkpoint anchor、cutover/prepared/ledger及可选no-effect读取依赖的值机制，再拆开checkpoint/preparation纯reader与发布/repair/retire动作，接到同一五流reader和Supervisor七hook/D1访问合同。no-effect join当前含`product_id == "coding"`政策，须保留为Code纯绑定，不能把这一硬编码直接移入Core；读取事实不授予进程清理或发布权。现存存储owner仍未迁完，整个首片未交付。


## P1 A3–A4：复合值图与已绑定checkpoint读取

A3将anchor、retirement preview、stream/index、prepared、deletion ledger及NoEffect proof/archive的原值机制归入Worker history；原Code公开dataclass字段与具体类型绑定保留。anchor只接受调用者已绑定的RootedFile，复用原read/create_new/compare/atomic_write，不取得root或授权。NoEffect的产品限制是Code纯绑定，Core的跨流join不负责进程清理；三处相同checkpoint-chain判定和三种普通base的投影检查已归一。

复合归档复用原RecordSchema与同一base envelope。原stream encoder没有1MiB上限、decoder有1MiB上限，迁移保留这一不对称；原源码生成的1,234,226字节样本仍可编码且不能解码，没有借重构加强原合同。NoEffect嵌套C5投影的11个wire字段单独固定，不能把将来的投影辅助字段自动持久化；此N1经数据视角窄复核，不改原字段顺序/decoder/错误。

A4增加Worker内部CheckpointHistory，只有record/anchor/error三种值类绑定，无Product、GC、Hosting或IO回调。原分段历史、RootedFile和anchor操作仍是唯一机制。读取/anchor一致性、显式anchor推进及writer fence已接管；Code四个旧入口仅转发。容量在Core单源定义、Code按值兼容导出并在调用时传入，原调用期限额覆写保持。Code七个Product/root/发布/修复函数AST与A4开始时相同，仍由原owner决定何时允许写或repair；fence固定settle_lag=False，只在原head-changed分支读committed视图，不修复/回滚/提交tail。

| 生产源码口径 | Goal起点 | A3冻结 | A4当前（含A3 N1） | 累计变化 |
| --- | ---: | ---: | ---: | ---: |
| 整个Coding | 137,755 | 134,080 | 133,908 | −3,847 |
| 新增Worker history，含全部绑定/类型/codec | 0 | 4,362 | 4,677 | +4,677 |
| 四根生产源码总计 | 634,794 | 635,481 | 635,624 | +830 |

A3相对A2是Code−1,531/接收+1,785/系统+254；N1是Code−5/接收+3/系统−2；A4是Code−167/接收+312/系统+145。迁移与必要兼容成本都计入，当前仍没有满足系统净减或Coding≤15K条件，不能据此推算整个Goal完成比例。

A3原归档隔离捕获八个公开值与349条wire观察，定义路径守卫、独占创建；原expected未重写。最终16路径922 passed/33.13s，24显式源mypy和Ruff通过；原三视角均无本中间接管阻断。N1后定向881 passed/20.66s；A4四路径880 passed/21.08s，新增磁盘前后相同断言证明lagging fence不推进anchor、committed-tail读取不修改尾部，并覆盖调用期容量与Core冷导入拒绝Code。测试集合重叠，不能相加为独立覆盖；最终Product路径、三视角A4结论另记评审记录。


最终受影响16路径分两批运行：四路径880 passed/21.08s与另外12路径42 passed/13.20s，路径不重叠，共922项；不再叠加先前轮次。requires_host_runtime用例按既定选择器跳过1项，不作为真实Product闭环通过。36个显式变动源mypy、Ruff及文档静态校验通过；三视角独立均无A4阻断，实施owner仅接受本中间替代。

A4结束时的下一步为preparation intent/纯reader与stage/rollback权限路径拆分，再接入共享五流V2 retained reader和Supervisor七hook；下节A5–A6已完成这一指定存储路径。原Product及Hosting权威没有迁成新管理器。


## P1 A5–A6：首条Supervisor历史路径接通

A5把preparation intent、固定文件名、完整artifact读取以及V2 retained reader接到同一Worker history。intent复用已有RecordSchema/base codec，原公开七字段和类身份仍在Code；retained结果也保留原DTO。固定五流的base类型取自已绑定prepared值族，不增加第二套type registry。两种reader只借入RootedFile，不获取Product/root/GC，不写入、不修复、不授予owner/retire权限；四个原stage/rollback动作函数AST未变。Code中无消费者的私有reader wrapper/限额导出已退出；实际retire仍使用的_seal_head导出保留。不承诺退休模块私有hotpatch，正常原容量和原格式不变。

A6将Supervisor七个storage hook、原独占scope与V1/V2读取/追加接入RootedSupervisorJournal，继续继承原WorkerSupervisorJournal状态引擎。Code本片524→61行，净减463；Goal起点该文件为525，先前已计的1行不再重算。留下原POSIX/Product准入、固定path、四项动态访问映射与两项旧局部容量兼容getter。GC仍是原Product权威、进程结清仍是原Supervisor/Hosting；没有新增锁、GC、执行状态机或全局串行化。parser仍按导入期取限额，storage沿原调用时点读取Code局部限额，二者不混为新Product配置。

十二个方法（包括_exclusive）在Product→access必要映射后AST与旧体一致。scope/store不提前快照；原正常退出currentness、finally清空引用和释放资源、head/tail失败及checkpoint重读围栏保持。原Worker journal与Supervisor两份状态源内容SHA仍等于Goal起点。首次装配加载固定纯值族，未承诺零冷启动或CPU成本，也未增加历史全扫/物理读取步骤。

| 生产源码口径 | Goal起点 | A4 | A5 | A6当前 | 累计变化 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 整个Coding | 137,755 | 133,908 | 133,455 | 132,992 | −4,763 |
| 新增Worker history，含所有类型/codec/接口/绑定 | 0 | 4,677 | 5,315 | 5,837 | +5,837 |
| 四根生产源码总计 | 634,794 | 635,624 | 635,809 | 635,868 | +1,074 |

A5本片Code−453/接收+638/系统+185；A6本片Code−463/接收+522/系统+59。本轮两片Code共减916、系统仍增244。迁移不是净去重，整个Coding≤15K与系统净减继续未满足，Goal保持active。

原源码隔离捕获另外两公开DTO及intent的65 wire项（30291，1 passed/4.01s），原expected独占创建；七个GC/current时点、V2及late-current追加债务场景另捕获（59674，1 passed/4.40s）。现有append尾部探针改为寻找真实hook owner；原假Owner两条seal错误曾错误依赖缺失的模块异常再导出，现改用实际继承异常。75项V2预期从旧源码独立捕获（67580，1 passed/12.45s），只这两项与V1不同；V1保留不重写，不用新产品结果造期望。

最终冻结生产源下，28条不同测试路径分四批：7路径112 passed/30.69s、3路径45 passed/26.46s、联合路径1 passed/7.36s、17路径1,007 passed/26.00s，合计1,165项，无路径重叠；不再累加先前949项等中间结果。联合场景使用真实Coding Product owner、迁后rooted journal和原WorkerSupervisor，进程/transport沿原替身：关闭失败→重开为fenced并拒claim→重试仍失败保持原记录→结清成功→下一claim成功且重开可见。它不证明native containment或全部取消交错。

43个显式变动生产源mypy（follow-imports=silent）、Ruff与文档静态检查通过。既有C50/C54只同步22项已审迁移的精确依赖事实和原消费者集合；函数/谓词及触发、路线、平台不扩大。三视角对A5、A6及联合证据分别独立复核均无本片阻断，详见[评审记录](key-designs/worker-history-responsibility-convergence-review.md)。内部接受仅覆盖这条Supervisor历史存储闭环，非整个Worker或整个Goal验收。

下一片从其余四流writer和preparation/commit/retire等原动作中选择可形成完整闭环的职责簇，先比较实际重复与原共享机制；要继续削减Code并收敛接收方重复，不能只增加兼容层。后续P2–P4仍在完整Goal内，不因首条路径接通而缩小范围。


下一检查集合已收敛为activation-state/receipt/start-gate/opt-in四个现有文件，共2,989行；包含混合政策与存储，并非已证明可删2,989行。原bind_private_journal已被其中流使用，下一片必须直接复用，不能再造root绑定；各原读写/GC Profile也不能强套Supervisor的D1合同。优先将实际重复的append/replay/fence从产品选择、签发与授权中拆出，再确定完整切片。

生成的全工作树物理依赖图已由原脚本刷新并--check通过；两条补录的AppService/Hosting→Foundation边来自前序已有未提交成果，其生产源与本Goal起点SHA相同，不当成本轮新增依赖或收益。工作件反映当前完整实物，原生成稿也已在树外保存。


## P1 A7：C5与opt-in完整存储、共同checkpoint检查

R4在原重要职责图内细化四流Profile并经独立三视角接受；运行视角要求的C5/opt-in原Code codec/format getter时点已明确关闭，不把两流target求值顺序合并。C5沿原WorkerActivationStateJournal与_StateRecord，保留原busy/只读/锁与可选owner；opt-in沿原GC及bind_private_journal，保留guard/read_guard、V1孤儿/缺锁、V2 create=False、operation精确重试、退休ID及代际/kill高水位。原Code大方法体已退出，record/policy/replay取自现有固定reader值族。Code仅提供公开值/构造、pure codec/format/limit与必要类型兼容；没有Code IO回调。

原CheckpointHistory最小接管五stat缺配置owner检查、原三类错误翻译和snapshot prefix revision。异常翻译采用context，保证scope/store参数求值仍在原catch区域；不是把owner文件不存在当owner配置缺失。C5/receipt/gate返回原int，opt-in保持None；后两流其它所有方法AST与A7开始时相同，授权与签发未迁入Kernel。C5旧静态检查有实际直接调用，薄兼容保留；内部操作走Core纯检查，无双份算法。

| 生产源码口径 | Goal起点 | A6 | A7当前 | 累计变化 |
| --- | ---: | ---: | ---: | ---: |
| 整个Coding | 137,755 | 132,992 | 131,987 | −5,768 |
| 新增Worker history全部成本 | 0 | 5,837 | 6,983 | +6,983 |
| 四根生产源码总计 | 634,794 | 635,868 | 636,009 | +1,215 |

A7本片Code−1,005/接收方+1,146/系统+141。共同检查确已归一，但类型、泛型、字段装配、兼容入口与getter成本全部计入后仍净增加；不把纯迁移充作系统精简，也不从这些行数推算工作量完成比例。Coding≤15K及系统净减继续未达成。

实际最终25条不同路径三批运行：96728四路径1,016 passed/15.24s；30114十五路径66 passed/29.12s；74184六路径110 passed/26.57s。路径互不重叠，合计1,192项；不累加早期失败轮次或旧A6结果。覆盖两流真实存储、原append故障/75旧观察、25公开值/构造、参数求值cause、V2/retire/stage/resume、原C5引擎与canary。故障注入仅改到实际Core hook，旧断言和expected不放弱；未作native或全平台新承诺。

冻结frame `30dac7155d3e9c0e73a860b8598ffd93eef7ef82f4bee06dbb555e7c77c290f3`的13路径经三视角独立代码复核无本片阻断，实施owner接受本地接管。最终46显式变动生产源mypy（follow-imports=silent）、Ruff和文档静态检查通过，不扩称全项目类型图。C54只同步两条原精确module-edge行，所有原断言函数AST相同，没有新gate/平台/触发。

原projection/两个构造签名由冻结旧包独占捕获75715，1 passed/4.49s，expected不重写。来源限制明确更正：脚本仅对OptInJournal入口显式路径守卫；projection同模块、C5同一old-src进程，并非frame早期措辞所说每类都有assert，不作旧安装环境证明。初版receipt包装漏int和故障注入旧模块落点都在定向检查中发现并修正，最终源已有原合同反例通过。

接下来处置gate/receipt尚余的混合存储和机械追加；候选准入、receipt选用/签发/材料推导继续由Code提供政策。先比较原Profile与已有binding/reader/append能力，不为减少Code而把产品批准与整个大Product对象塞进Core。后续P2–P4和全Code处置仍在Goal中。

后续P2启动/Session、P3托管/Continuity与P4薄入口仍在完整Goal内。C08既有实际算法和此前桥接成果作为复用输入，保留原支持和失败边界；是否有进一步声明收敛须以新证据决定。

原始归档、1,845源起点及Worker110文件导入图置于产品树外`architecture-analysis/coding-responsibility-goal-20261107/`。P1的原实际源、冻结source frame、三视角代码报告和工具终态同存`p0-worker/`，不是用旧HEAD作比较。未运行付费模型、发布Git变化、添加门禁或开放平台。

R3设计轮仅改架构文档，彼时原1,845生产源内容指纹全部相同；上述P1是其后的真实实施，不能沿用“产品源未改”的旧状态。


## P1 A8：gate存储与Coding跨流协调分开

沿已接受R4边界，将gate的current/attempts、V1/V2读取、rooted绑定、checkpoint/前序记录检查和机械追加接入Worker history的StartGateHistory。没有套用opt-in或Supervisor的不同Profile。Code保留原公开record/构造、候选产品准入、纯record/codec/format/limit绑定和原activation协调。Supervisor与gate复用Code私有_worker_history_access的唯一四项映射；Core不接完整Product或Code IO回调。

追加仍在同一词法guard→入口currentness→bound/锁作用域：Core完成原历史检查，yield借入rooted/history/两个原revision及精确bool(records)；Code在原时点创建activation并完成原presence/必要load；Core之后才创建record并seal→append→head。V2历史revision大于零不能推断当前records非空。next_revision用max两revision+1，seal计数用原last_revision，append不新增退出currentness。位置不落盘、不跨操作保存、不增加锁或权限。

原75条tail期望不改，探针寻找实际Core _append_record，纯codec/format/限额与错误类型仍读取原Code值源。查询7条与追加8条观察分别从冻结旧包独占捕获，入口实际类路径均守卫；前者检查前后历史文件摘要不变，后者覆盖Code候选拒绝/activation缺失/绑定首错与V2正高水位但空current。两个V2追加观察刻意停在activation协调，不冒充完整物理V2证据。两测试明确只适用于原Linux Product Profile。

| 生产源码口径 | Goal起点 | A7 | A8当前 | 累计变化 |
| --- | ---: | ---: | ---: | ---: |
| 整个Coding | 137,755 | 131,987 | 131,672 | −6,083 |
| 新Worker history全部成本 | 0 | 6,983 | 7,464 | +7,464 |
| 四根生产源码总计 | 634,794 | 636,009 | 636,175 | +1,381 |

本片Code−315，接收方+481，系统+166；共享access薄适配也计在Code里。没有把迁移当系统净减，Coding≤15K/系统净减继续未满足。receipt及其它Worker动作未因gate接通而算完成，P2–P4保持完整范围。

最终原生产算法下三个不同路径批次：37574九路径1,049 passed/43.22s；66376七路径61 passed/13.99s；32846原Product test-facts精确节点1 passed/61.08s，合计17路径1,111项。35369在Linux标记后两路径15 passed/7.56s与前者重叠，不累加。未开放requires_host_runtime或live/native路线。48显式变动生产源mypy48575 exit0，follow-imports=silent不等于全项目类型图；Ruff、diff --check及生成依赖图--check通过。

原frame12d33949保留，v2仅补两新测试的Linux适用范围，生产源/断言函数/旧expected不变；最终v2 frame SHA256 ff0b4d5754147041db7088cfd1cbea5208a5137ab8733673e07d53bb751f16b5。C54只同步新增_start_gate_store精确依赖一行，原所有断言函数AST未变，不新增/扩大门禁、平台或触发。完整设计/代码三视角记录、最终接受与局限见[评审记录](key-designs/worker-history-responsibility-convergence-review.md)。

接下来沿receipt已有选用/签发/serialized admission不变的边界，拆出历史读取、绑定与机械追加；先复用同一Journal/Rooted/typed reader及上述access，不新增receipt issuer或统一万能Journal。原start-gate的跨流业务协调继续由Code保留，而非迁入Core伪装中性机制。


## P1 A9：receipt存储接管与接收方重复归一

原receipt混合文件1,133→885行。Code保留原公开record/构造、Product/Session选择、opt-in/derive、reuse与nonce签发、serialized admission、witness/native材料及kill政策；原read/bind/checkpoint/追加循环退出，接入Worker history的ReceiptHistory。共用既有Journal/Rooted、分段append、固定reader和四项access，不新建receipt issuer、GC/授权权威或Code IO回调。Windows消费者仍调用原纯decode薄包装，V2 base仍用原pure parser，二者AST未变。

issue保持原GC写guard→currentness→opt-in→derive；拒绝时不进入receipt日志。只有随后Core借入原bound/锁并读取checkpoint/V1/V2，Code在同一scope内reuse或生成nonce，再由Core检查fingerprint/退休集合并按journal_revision→动态scope→decision_digest→receipt顺序创建record和追加。decision以原纯值传入，不提前取digest；两个revision独立保留，不能用retained长度代替V2高水位。没有新增退出currentness或重试/回滚。

公开查询保留原Product类型检查、retained_only truthiness、durable=False且无新增文件锁；V2默认full先拒绝，显式retained才合并archive并稳定排序，不新增fingerprint去重。Owner._load仍只取原retained集合；这不意味着整个授权面都走_load：例如原current_witness调用公开retained查询，其原AST也保持。各原消费者路径各守原集合，不互相替代。caller求scope/store与helper try、checkpoint翻译区域的原区别均保留。

接收方不只复制五份同体。现有RetainedHistoryReader接管原typed检查之后的manifest重读、active generation核验及空prefix+retained重构；各流owner/type/额外scope/fold/catch仍在原store。纯错误factory只在原mismatch分支执行，Supervisor原message/code/path不提前取；四个相同owner-presence stat成为同reader静态方法的原名alias，Supervisor通用exists不强套。六源迁移中间态2,809→2,780，真实去重29行；不是Goal系统净减。

| 生产源码口径 | Goal起点 | A8 | A9当前 | 累计变化 |
| --- | ---: | ---: | ---: | ---: |
| 整个Coding | 137,755 | 131,672 | 131,424 | −6,331 |
| 新Worker history全部成本 | 0 | 7,464 | 7,872 | +7,872 |
| 四根生产源码总计 | 634,794 | 636,175 | 636,335 | +1,541 |

本片Code−248/Core+408/系统+160；迁移中间态原为Code−248/Core+437/系统+189，接收方归一后少29。所有绑定、泛型、position和纯getter都计入，系统仍增长，15K及净减要求继续未达。五种指定存储Profile接通不等于整个Worker或Goal完成，publication/repair/retirement动作及P2–P4仍在范围内。

原11条receipt观察独占捕获于冻结旧包72569（1 passed/3.29s），两个入口实际路径守卫，expected未从新实现生成。观察涵盖构造/GC/current/opt-in/derive时点、缺decision/拒绝不写receipt、reuse不nonce、V2默认full与retained/高水位、原失败及实际receipt字节；Product/权限和policy为测试替身，不能当授权实现证明。原75 tail期望不变，探针只定位实际Core _append_record及原Code值源；重构测试另核原缺失退休文件不重建、mismatch才造原异常、manifest不写回。

最终冻结frame SHA256 d7d93b63e483a744531b6cb29aa4a23fcd68f62c182a6a171830e3ffff300162，14实物/10before匹配。三个互不重叠批次：56767八路径1,038 passed/42.61s；37923十九路径264 passed/95.87s；1790原Product test-facts精确节点1 passed/67.21s，合计28路径1,303项。49显式变动生产源mypy32386通过（follow-imports=silent）、Ruff/diff检查与生成图check通过；不开放native、host-runtime、live或新门禁。C54只补一条精确receipt store依赖，原所有断言函数AST相同。

三视角设计/两项增量及实际代码各自独立核查，无本片实质阻断，实施owner接受指定receipt存储与共同重构；真实scope与终态见[评审记录](key-designs/worker-history-responsibility-convergence-review.md)。当前源/起点/中间态、原独占期望、报告和归档仍保存在产品树外，未用HEAD替代或重写旧frame。

下一步选择完整五流publication/commit/retire等动作簇，复用原Product/GC与Rooted权威并删除Code中的中性动作体；保留原产品批准与物理结清合同，不能把本次薄存储适配当作后续全部已完成。整个Coding≤15K与系统净减仍是最终条件。


## P1 A10：准备、提交与退休Rooted命令接管

stage/commit/retire三个Code文件共608→404行，Rooted命令体退出。PreparationHistory扩展同一非权威intent/artifact寿命，复用原codec/optional IO/Rooted，在read/stage/rollback缺intent分支共享孤儿检查，stage/rollback共享原有界owner-read拒绝。read不因此新增owner门槛。HistoryPublication只有固定RetainedHistoryReader纯绑定，没有Product/GC/Hosting、Rooted长期句柄或事实缓存，不是第二事务/GC/恢复manager。

原四个Product wrappers（stage/rollback/commit/retire）及Code纯读取入口整AST相同，preflight/retention与本Goal起点SHA相同。runtime quiescence、active lease判据、GC/currentness/pin、仅owner absent时重新preflight及正常退出检查沿原路径；_owner_bytes仍有Product提交入口消费，保留薄委托。Code保原错误类、公开函数/intent/index及纯容量选择，命令入口取原默认或调用前配置值；未新增操作中热改私有globals的合同，也未统一Reader内部配置。

stage按原时点编码intent→拒已有owner→检查intent/孤儿→先intent后各artifact→原readback；没有新增写前1MiB限制。rollback仍先对所有artifact做stat/read/stat及digest验证、再全部按inode删除、最后独立重验intent。commit exact prepared先于原顺序五锁，已有owner只接受精确字节且仍读回五流；缺owner先precommit/receipt类型与引用闭合，再唯一create_new并readback。retire保五流before→prepared→ledger先写/比较→逐项原size/hash/二次读/inode删除→五流after；removed仍按原首先观察到文件的分支更新，不能改为unlink计数或统一成rollback算法。相同五锁循环成为一份Core机制，stage/rollback不增加这些锁。

| 生产源码口径 | Goal起点 | A9 | A10当前 | 累计变化 |
| --- | ---: | ---: | ---: | ---: |
| 整个Coding | 137,755 | 131,424 | 131,220 | −6,535 |
| 新Worker history全部成本 | 0 | 7,872 | 8,193 | +8,193 |
| 四根生产源码总计 | 634,794 | 636,335 | 636,452 | +1,658 |

本片Code−204/Core+321/系统+117，所有参数/类型/借入命令和兼容包装成本均计入。共同检查真实归一，但本片及Goal系统总量仍增加，不把迁移或29行前轮去重重计成净删；15K与系统净减未达，整个Worker、P2–P4仍未完成。

8个命令观察独占捕获于原源码包74246（1 passed/4.00s），四个公开函数文件路径守卫；V2探针对指定中断实际触发作assert，覆盖staging中断/重试、rollback空/篡改、缺锁、owner写成但回执丢失后重开、退休首段后中断与坏ledger。初V1的退休head选择器不匹配真实文件名，未触发断点；它已存树外退役，不当作Product故障或恢复证据，V2才是当前期望，未从迁后结果生成。

最终冻结frame SHA256 4956eb9ad6ee54ae681e2b6436f8d2afab56f199c1776eeec15e6548d629cfbe，10实物/7before匹配。96920十三不同路径1,006 passed/50.69s；55662另七路径（含原Product test-facts与五流V2）8 passed/22.51s，合计20路径1,014项。首批27项与主批重叠不加总。52显式变动生产源mypy35267通过（follow-imports=silent），Ruff/diff检查通过；非全项目类型图或新增native/host-runtime/live路线。

C50/C54只同步原全Code依赖扫描中两处新的直接importer及允许边。C54全部断言函数AST相同，C50仅去掉两条新增允许literal后整个AST恢复；触发/扫描范围/平台/检查谓词不扩大。设计与代码三视角各自独立核实，无本片剩余阻断，实施owner接受指定Rooted命令接管，原引擎与授权权威仍保持，见[评审记录](key-designs/worker-history-responsibility-convergence-review.md)。

下一步需扩大到Worker剩余的证据聚合/预检/清理职责簇，核对哪些是Harness Worker或Package Product已有能力、哪些才是Coding政策；不能将本片留Code作为永久豁免，不能只微调命令薄包装。后续启动/Session、托管/Continuity与入口收敛仍按完整Goal推进。

A10收尾补证：生成依赖图--check会话86772 exit0；文档静态检查86489为10 passed/25.85s。原reviewer报告中的生成检查pending是其审阅时状态，当前终态已由实施owner回收；最终source/报告指纹与源码归档独立保存。


## P1 A11：payload物理寿命与四型修复协议归一

沿已接受的环境/owner方向，Code payload与registered repair两个混合文件共2,850→1,692行；公开DTO、原校验和Product选择、GC/quiescence、claim/settlement/native absence、lease/launch及重查外层保留。原29+8个类/业务函数AST保持，物理写入、repair-file单读、完整/空/未标记债务核验、remainder逐项验证/删除及可见性接入Worker.payload。16个无新语义的私有物理转接以原名bound-method alias提供，三个返回原具体DTO的入口保窄类型包装；既有registered/cleanup/C5/CLI消费者不丢原私有名字。

接收层只有纯值绑定/codec、具名修复协议、固定Worker物理profile三内部模块；四种read/publish/settle不再各持机械实现。原attempt的isinstance/exact-str区别、registered独有单链staging拒绝、raw元数据Payload异常与registered解码异常的边界、complete tuple及canonical字节均保留。FD仍由原caller或原词法scope关闭，不存长期句柄、不接Code IO/Product回调、不新增删除或重启权威。write_all复用原Journal；四处exact-size摘要复用Resources DescriptorReader/consume_file，调用者继续按原顺序检查trailer和metadata。原repair单次read不换成补读，具名stage在失败时仍保留。

| 生产源码口径 | Goal起点 | A10 | A11当前 | 累计变化 |
| --- | ---: | ---: | ---: | ---: |
| 整个Coding | 137,755 | 131,220 | 130,062 | −7,693 |
| 新Worker history全部成本 | 0 | 8,193 | 8,193 | +8,193 |
| 新Worker payload全部成本 | 0 | 0 | 1,282 | +1,282 |
| 四根生产源码总计 | 634,794 | 636,452 | 636,588 | +1,794 |

本片Code−1,158/接收方+1,294/系统+136，接收方包含Resources摘要组合12行。没有把职责迁移当系统净减；目标仍是整个Coding≤15K与全系统实际净减，两者均未达成。原四套重复机械协议已成为一份，但其类型/适配及完整迁移全成本仍按实计入。剩余Worker证据/预检/业务清理与P2–P4保持完整范围。

40条旧源修复观察在候选源修改前独占捕获（18603，1 passed/3.21s），覆盖四profile×十场景；真实文件字节/0600/nlink与fresh/repeat、link前后/root fsync后失去回执、bad mode/changed body/单链staging/short read/zero write。各故障有实际触发断言，expected未由候选生成。候选19210为40 passed/6.97s。它不代替Product授权或原生平台证明；真实业务消费者与三视角实际代码的最终结果见本节终态补证。

冻结12项实际源/测试frame SHA256 `2fb126961021825aae31f70bb3becccb1a22cd5978849ff60f5bfc537587b150`；37个原DTO/业务外层AST和C54全部12个原断言函数同，C50不改。C54只同步三条既有importer的精确允许模块边，不改触发、平台、谓词或扫描范围。7个直接改动源mypy58360通过；生成依赖check96554通过。最终59源mypy、业务回归和本片有界接受见下列终态补证。


A11终态补证：4368六路径1,002 passed/15 skipped/442.85s，保持原not-live与skip-host-runtime；19210另一路40 passed/6.97s；54332两个既有依赖断言2 passed/37.02s，三批互不重叠，合计1,044项通过。32869文档10 passed/56.79s另列。94557为59显式变动生产源mypy通过（follow-imports=silent），Ruff检查与格式、diff --check、五文档本地链接及生成依赖check96554通过。没有开放native/host-runtime/live路线或新增门禁。三视角静态报告原pending保持原字节，由本终态记录关闭验证状态；实施owner `/root` 接受所选payload物理簇和四型修复协议，不接受整个Worker、D4或完整Goal。


## P2 设计启动：Plugin 与 Session 生命周期协同

上一轮 A11 是实际迁移/验证/评审/归档进展。本轮按完整 Goal 转向较大装配职责簇，先选 `_plugin_lifecycle.py` 2,165 行与 `_plugin_owner_generations.py` 548 行形成 2,713 行分析池；全部 bootstrap/Session 后续工作及剩余 Worker 仍在范围内，不将整个 Goal 缩为此池。

已冻结八项源及 66 个直接消费者位置，Product 源尚未修改。[KD007 R2](key-designs/plugin-session-lifecycle-convergence.md) 现给出候选环境图、组件职责、原机制复用对照、成功/失败/重试/失活交互、D1–D4 窄接口和原方法归属。不同于整体搬文件：Session 接成员身份与精确 owner 证据；Package Product 接原 startup 注册/失活证明；PM 保状态引擎及 writer-graph/cleanup 协同；Journal/Resources 承接原 IO；Code 留默认插件/信任/路径和产品成功语义及薄外观。

R1 三独立视角均认可方向可供用户评审，但指出具体技术合同缺口。已在 R2 修正跨家族键的过强表述，固定 writer/replay 例外、repair/skip/raise 三读、两 registry 不同寿命、Windows 固定 pin 原语复用/唯一 FD custody，以及 POSIX 名字验证和 metadata-only 错误投影。R2 增量三视角复核中，重要环境与组件待用户评审；此时不能开发该切面或声称实施就绪，详见[评审记录](key-designs/plugin-session-lifecycle-convergence-review.md)。

本轮原 owner 证据六项基线7094通过/0.79s，另纯回放三输入验证跨family三元键，无文件 IO；不当作候选实现验收。生产数量仍为 Code130,062、系统636,588，整个≤15K/系统净减仍未达。2,713行是分析池，不是承诺删除量；首簇必须实接通完整寿命并删旧，所有 facade/类型/平台适配全成本均计账。

P2 本轮收尾：R2 三视角技术合同复核完成，R2.1补全startup前置epoch准备，经运行视角独立关闭；无剩余具体技术设计阻断，实施owner有界接受技术合同。用户环境/组件方向仍待评审，产品源未改，尚未开始此簇实施。冻结R1/R2/R2.1与完整报告、原源对照保存在树外，不覆盖历史证据。


## P1 A12：checkpoint完整命令与五流快照归位

P2 更新环境仍待用户评审，本轮未改其产品源码；沿已获授权的Worker环境继续处理剩余完整场景。Code checkpoint607行+snapshot227行共834→423行，原公开类/字段/FQN/默认值及入口保留；共用Access增加两项原root映射8行，因此Code整体净减403。Core CheckpointCommands与SnapshotHistory共635行组合既有CheckpointHistory/RetainedHistoryReader/分段/Rooted，不重造checkpoint/append/recovery engine，也不把完整Product或Code IO函数传入Core。

Code保四公开命令的exact Product/id/attempt检查、原runtime quiescence、GC scope、review取得和missing_proofs拒绝；其词法前缀AST逐项与before相同。Core绑定保原OS open/UID/private/identity核验，与Product.pin不是同一个准入；正常退出assert_current、finally close不互换。snapshot仍有原分开的root pin与五流bind次数。命令read/anchor的store来自入口捕获registry的只读view、每个旧调用点重新取值；candidate在closure/extension/seen-set之后按原kwargs读取动态scope、fresh Product registry.store。不用一份入口值快照覆盖两条身份路径。

严格read/fence不升级为修复。publish仍可先settle_lag/写anchor0再幂等或容量拒绝；保bootstrap→read/anchor→candidate→容量→首head/必要seal→append→commit→advance顺序。repair按原较晚位置核receipt/backup与candidate行完全相等，rollback可先推进anchor再按原source-prefix证明决定是否删尾；没有新增retry/补偿。原三值/异常类AST同，七命令体和五snapshot体在明确的类型/端口角色归一后控制流AST相同；这不是原文件字节相同或所有错误输入证明。

五个迁后已无生产/测试消费者的私有转发定义退出；有消费者的read/bootstrap/anchor/fence仍是薄入口。V2 Reader纯getter只有import/return具体既有Core对象，避免Code循环构造及V1强加载，未注册任意callback；snapshot保原V2 owner探测→原shared-lock/create=False→retained证明/全manifest seal元数据/active generation核验，total_revision不换成retained长度。V1 exact prefix与V2 authenticated prefix的原short-circuit保持。

| 生产源码口径 | Goal起点 | A11 | A12当前 | 累计变化 |
| --- | ---: | ---: | ---: | ---: |
| 整个Coding | 137,755 | 130,062 | 129,659 | −8,096 |
| 新Worker history全部成本 | 0 | 8,193 | 8,828 | +8,828 |
| 新Worker payload全部成本 | 0 | 1,282 | 1,282 | +1,282 |
| 四根生产源码总计 | 634,794 | 636,588 | 636,820 | +2,026 |

本片Code−403/接收方+635/系统+232。全部readonly类型、caps、binding/getter、薄公开外观计入；不把职责搬迁等同净减，不将前序COD-PD的收益重计为本Goal。当前未达≤15K或系统净减，剩余Worker证据/授权/其它平台及完整P2–P4均保留，不能用本片有界接受替代。

原V1十种命令观察在冻结A11旧源独占捕获（66025，1 passed/6.34s），两入口源路径与命令code路径有守卫，命名head/append/anchor断点均assert实际触发。它们用真实Rooted磁盘字节/模式/摘要与原重开流程，但五流为空V1种子、Product/review为声明替身，不扩大成授权或V2证明。候选首15项22144通过9.01s，因随后纯类型/绑定调整，不作为最终字节额外累加。

最终75981在18 selectors/17个不同文件取得93 passed/94.88s，含原checkpoint、分段、V2快照、preflight/prepared/cutover、stage/commit/retire、GC与真实fenced-Product消费者、cold import及既有架构检查。未开放host-runtime/native/live；不能把原共享Product入口前缀未变夸成全部平台验证。61显式变动生产源mypy23237通过（follow-imports=silent，非全项目类型图），Ruff、生成依赖check79845、diff检查通过。C54只加两条精确模块允许边，十二函数AST同，C50未改，不新增门禁。

另在候选实现之后，从同一隔离旧A11源追加V2字面值对照（21891，1 passed/3.54s），独占expected且有snapshot模块路径/capture code/场景导入capture code三个来源检查；不是三个独立actor分别守卫，也不改称实施前捕获。复用原V2场景，冻结退休前、旧段实际删除后、再追加后的3×五流完整to_dict及4次extension真假。只新增候选一节点14430：1 passed/4.07s；不重跑93项，原十例前缀及fixture按原SHA不变，因此最终共94不同测试节点通过。声明Product权限替身的局限保留。

初9项frame SHA f734908a4a3608df24efb3f8314a20afd474bf6dbcea7c8fc49642c49ae550d0及原测试精确前缀单独保存；v2只追加测试/fixture，五项生产源字节均同，10项frame SHA cb7d56505bec2486b7397c871da9b4138c125ced1a9f53b2132194ce441cb519。三视角实际代码及数据补证窄审均无剩余具体阻断，实施owner有界接受；原报告pending终态由本记录回收，不重写其历史字节。源/报告与最终archive在树外。


## P1 A13：Windows阶段树与退休物理操作收敛

沿用户已接受的Worker/Resources/Hosting职责方向，五个混合Code文件3,015→2,394行；公开值、领域授权/历史规则及在线payload核验保留。Worker.payload两个内部模块承接marker字节、严格StageReview物理核验及complete/partial退休；full/unlaunched/crash共用完整成员删除体，partial保不同remaining proof，parent/精确file/directory删除共用。Code在原位置执行extra-member与read/write/read root-intent，Core借用scope只在正常退出关闭stage之后删除根；缺stage、body/close失败按原行为保债，不传Code IO callback或Product给Core。

已有Resources原生打开/列举/流/删除/flush与ACL未改，复用其attributes纯谓词和bounded reader；原ACL→fstat→streams先后、empty streams、before-size短路、maximum+1/size+1与负size不读保持。payload只迁纯marker编码和复用Journal write_all，live marker/initial=False策略及其它协调AST未改。59个原类/业务函数、三段root-intent词法body与原native/crash字节保持。C50只同步三个consumer literal，C54只同步四条允许边，检查谓词/触发/平台不变。

| 生产源码口径 | Goal起点 | A12 | A13当前 | 累计变化 |
| --- | ---: | ---: | ---: | ---: |
| 整个Coding | 137,755 | 129,659 | 129,038 | −8,717 |
| 新Worker history全成本 | 0 | 8,828 | 8,828 | +8,828 |
| 新Worker payload全成本 | 0 | 1,282 | 1,962 | +1,962 |
| 四根生产源码总计 | 634,794 | 636,820 | 636,879 | +2,085 |

本片Code−621/Core+680/系统+59。完整树重复体、parent与IO循环已收敛，但新增类型与薄壳的全成本仍使系统增长；不能把搬迁量当真正净删，Coding≤15K与系统净减尚未达成。P2新环境方向仍待用户，其八项原源未改，其它Worker与完整P2–P4继续在Goal内。

旧实际源60场景实施前独占捕获64353：1 passed/6.58s；实施后另从同一隔离旧源补19边界观察89640：1 passed/3.38s，含混合异常、named stream、负/零/长短exact、before-size拒绝、marker exact/canonical及short/zero write。均有旧源路径守卫且expected未从候选生成。Linux合成Windows句柄/ACL/metadata与Product权威替身只证明旧合同控制流，不冒称native Windows或授权证明。原60期望等值紧凑保存，捕获原字节另存树外。

最终消费者/架构批8496：14个不同文件1,118 passed/50.28s；先前77项重叠不加总。保not-live/skip-host-runtime；路径选择首次有一个不存在的测试文件，未收集测试即退出，改用仓库真实文件后上述批通过，不算Product失败。初7源mypy48247通过；68显式变动源mypy与文档/最终三视角代码结果待本节终态回收。冻结14源/测试frame SHA256 `590e853a73792a5bdd3220e5dc8325c814f16980605e311b6804150898aed323`；代码评审未完成前不写技术接受。生成图更新已完成，check与最终归档另记。


A13终态：三个独立实际代码报告无剩余具体阻断，实施owner `/root`接受本片归位；68显式源mypy75636 exit0（silent imports）、生成check29955 exit0，Ruff/格式、diff及五文档链接通过。scripts/ci/check_docs.py纯静态9项通过，非pytest，原生成新鲜度另由29955核验。未增gate/平台或native/live路线。报告原pending由此回收；源/报告/终态归档在产品树外，整个Goal不标完成。下一步应针对剩余Worker中性协调的完整业务簇继续设计去重，避免只围绕薄helper迁移；新P2方向仍按原用户评审约定单独处理。


## P1 A14：六流Windows语义基座复用原编解码

六个混合Code文件1,704→1,510行。十八个重复wire方法退出Code，复用原Worker.history._BaseWireMethods及Resources RecordSchema；新增无状态source-bound profile仅配置原invalid消息和unsigned投影。原Code dataclass/FQN/字段/decorators、语义校验、from_semantic_read/replay及其它25个节点保持；Code只补原schema、精确catch/消息与调用期cap映射。未复制JSON parser、注册表或持久引擎，不触碰P2新方向。

完整schema按原46字段构造顺序解码，unsigned schema先排除record_digest再encode并按原字面键序返回。launch nested仍canonical_json_bytes→原from_bytes；三/五/六类catch保持，launch的16MiB与其余32MiB仍在原短路位置读取Code当前cap；native-provisioning输出特殊消息不被统一。九个原基类消费者与RecordSchema源字节不改，尤其cutover仍1MiB读取/无界编码。继承方法反射位置会变化，不能把原构造/字段证据夸为整个MRO或任意subclass副作用全等。

| 生产源码口径 | Goal起点 | A13 | A14当前 | 累计变化 |
| --- | ---: | ---: | ---: | ---: |
| 整个Coding | 137,755 | 129,038 | 128,844 | −8,911 |
| 新Worker history全成本 | 0 | 8,828 | 8,859 | +8,859 |
| 新Worker payload全成本 | 0 | 1,962 | 1,962 | +1,962 |
| 四根生产源码总计 | 634,794 | 636,879 | 636,716 | +1,922 |

本片Code−194/Core+31/系统净减163，已扣全部schema/cap/type/profile成本，不把十八方法原365行（另6行classmethod decorators）直接当收益。该片双净减成立，但整个Goal系统仍净增1,922行；≤15K与全系统净减尚未达成。原Worker剩余职责及完整P2–P4继续保留，P2八源未改，重要新方向仍待用户评审。

旧源87367实施前独占捕获12份空/非空有效记录及656组观察（1 passed/7.52s），核六模块路径与十八wire函数code来源；valid/exact-cap确为值、read/write-cap确实拒绝另核。有效字节/unsigned键序、签名/字段/slots/frozen/pickle、raw/list/type/canonical/cap及注入六类parser错误链由旧值固定，expected不来自候选。非空输入复用原测试构造，包含合成Windows provisioning绑定，不能当原生Windows或Product权限证明。

最终4491：24个不同测试文件/选择器1,023 passed/44.27s，覆盖六型base与semantic join/persisted/checkpoint/cutover、既有五流V2及另四原codec消费者、cold import和原架构检查；其中6个pytest节点循环核全部656观察，不将观察数再当测试节点累加。首8项重叠不加总。原not-live/skip-host-runtime保留，C50仅4consumer literal、C54仅6允许边，谓词/触发/平台不扩大。7源mypy15633通过；74源类型、生成check和实际三视角结论待终态回收。冻结11项frame SHA256 `820b5bb01988d25f968d883e67c38d3f47e8803208b3a7760e8c1fed0b6e9090`，不覆盖历史帧。


A14三视角终态：职责/运行/数据实码评审均无具体阻断，实施owner `/root`接受指定六型codec归一；74显式源mypy64660与生成check55145 exit0，silent imports不是全项目类型图。原静态proof将C5默认consumer写为_activation.py，已独立更正为实际_activation_base.py并核旧字节相同（proof-v2），原帧及源码不改；现有实际C5回归原已覆盖，不因此重跑1,023项。

跨版本pickle补证在实施后从同一隔离旧源独占捕获（46826，1 passed/3.24s），12份protocol4旧字节与原wire互证；只追加新fixture和6个候选旧→新精确类型/wire测试（11747，6 passed/3.21s）。原测试完整前缀SHA1ea995d0f6cc9c16522cefe229f9cebb8d7a728ab9067b0d22503314a865aea5保持，所有生产字节仍同初帧，原656期望未改；最终共1,029个不同pytest节点，不累加旧capture节点。v2 frame bf1d78d3041bcf066571e208ce8c12a74d601ecd3bd6b523126b82e8255bcb28仅记录补证，数据窄审结果与归档随后收回。

本轮另重新扫描全Coding：428文件/128,844行，与四根计量一致；Worker组29,803，启动/Session三组18,781，托管8,578，恢复/Continuity7,916，CLI9,705，Goal/Work适配7,627行。原分组外新增的37行_worker_history_access薄适配显式单列，不漏计。Worker当前本地wire方法只剩950行，此数也不是已证可删预算，后续不能继续将codec-only清理作为主线，应优先完整离线恢复/历史来源采集与证据聚合职责簇，核原Worker/Package Product/Hosting的可复用机制；P2新方向仍待用户确认。完整静态重盘材料在产品树外，SHA256 `502c790db6992d09d039ecdd35a7918cf010cd96a162d52003fe0620757c83dc`，未把旧R1行数当当前实物。


A14补件终态：数据独立窄审确认12份protocol4旧pickle前向加载成立，全部7生产源及原656fixture不变，原test前缀精确保持；无新阻断。局限仍不扩大为反向加载、其它Python/protocol或native平台。最终源码/报告/终态已另存树外，旧源展开副本在完整归档校验后清理，既有未提交交付保持。


## P1 A15：离线恢复事实、纯身份校验与source物理采集

三个混合Code文件1,757→1,315行；中性18字段恢复事实在Core单份声明，Code真实同FQN dataclass子类保fields/ctor/asdict/replace/eq/frozen/实例无dict及旧pickle，MRO/声明slots/annotations变化明确。三纯校验别名绑定原Code exact-type/error/code，current只验stage tuple长度与native release正整数要求仍不同；固定四来源join保last-wins、None/empty和原kwargs/native三identity次序。其它24原类/函数与Product/GC/Hosting权威未改。

source采集借FD/ACL，闭集名字、排序/flags/限额、64KiB读/hash与metadata/visible比对交由原Resources/native组合；不新增存储或读引擎。Code原ACL及两段samestat(fstat(root),product.state_root.lstat())、GC词法体仍在原位置，prepare_root副作用不被提前/缓存。min(file_limit,total_limit-prior_total)与原相同ValueError保原budget读边界，未按before.st_size预拒；构造SourceFile仍在fdopen退出前。原fdopen构造失败债未悄悄改合同，探针观测后由测试自身收拾。

| 生产源码口径 | Goal起点 | A14 | A15当前 | 累计变化 |
| --- | ---: | ---: | ---: | ---: |
| 整个Coding | 137,755 | 128,844 | 128,402 | −9,353 |
| 新Worker history全成本 | 0 | 8,859 | 9,417 | +9,417 |
| 新Worker payload全成本 | 0 | 1,962 | 1,962 | +1,962 |
| 四根生产源码总计 | 634,794 | 636,716 | 636,832 | +2,038 |

本片Code−442/Core+558/系统+116，含新profile/映射/类型和兼容import全部成本。它是职责迁移，不是系统净删收益；整个Coding≤15K与系统净减尚未达成。Worker剩余中性协调、全部P2–P4仍在范围内；P2八源不改，重要新方向仍待用户确认。

旧源93329实施前固定75记录×属性/准入、8聚合与31source场景及3份protocol4旧pickle（1 passed/6.70s），有模块/关键code来源守卫及exclusive expected。source用真实POSIX文件/FD、合成Windows端口和声明Product/GC替身，记录状态/异常链/顺序，命名故障实际触发；不能当原生Windows/权限证明。首146/1skip与最终批重叠不累加。24671在22不同文件/选择器取得1,231 passed/1 skipped/76.69s，含实际语义/持久/prepare/六基座/退休消费者、原Resources及架构检查；保原not-live/skip-host-runtime。

实码三视角发现并修复两项：source probe补Linux marker，避免在Windows进入受测路径前失败；Code field继承后生成__init__的WorkerAttemptPhase字符串注解丢全局，21134旧解析独占捕获（1/3.63s）与29801诊断（1/2.84s）确认后，同对象reexport恢复。新hints测试不改原expected。91100修复后116 passed/9.22s，其中115已在原批通过，仅新加1节点，最终共1,232不同节点；旧capture/诊断不算Product回归节点。诊断首次少加载本repo conftest导致选项解析退出，未收集测试；补原plugin及selectors后才有29801真实结果，不混作Product故障。

初frame21a7e87217f758ba48d78808cf5ab0d86e112941a9f64eaddba4594ae18a554e及三文件原字节保留；v2 frame884ab017ec0fa2e761433504ee2020d62583411f1ae22768ed6565fb523b0509只增一个生产import行及2测试/1fixture补证，别的生产字节与原75/8/31期望不改。79变动源mypy38438过，最后1行import后的5源88750过；均follow-imports=silent而非全项目图。运行/数据窄复核关闭RT-C01/DATA02，三视角本片无剩余具体阻断，实施owner有界接受，不验收整个Worker/Goal。C50仅两consumer字面/C54仅三允许边，旧检查函数/触发/平台不扩大，生成/文档/归档终态另记。


A15终态补记：原88888与import修复后的96787生成依赖check均exit0；纯静态文档9项、五文档本地链接、13帧文件/原P2八源SHA、Ruff/格式与diff检查通过。三实码报告及两独立关闭报告保原历史字节，实施owner综合接受本片归位；不开放新平台/live/host-runtime路线、不增gate。当前源码/测试/架构与所有报告/终态另存树外，旧源展开副本核完整归档后清理，未提交交付原样保留。

## R4.1设计收敛：保留兼容声明，转向完整装配职责簇

用户再次明确接受Worker环境图职责方向并要求继续细化专项设计；这不是对P2新环境的接受。KD-004 R4.1 §9盘点实际WorkerHistoryAccess、HistorySnapshotAccess、CheckpointCommandAccess与C5原绑定方式，补齐只读/追加不明/重开/退休/source查询的原owner与时序，不另造通用HistoryService。文档实施状态同步A1–A15，不以既有局部验证验收整个Worker。

A16原拟将27类公开Code dataclass的185行重复字段改成继承，涉及19个Code文件/16个Core文件及19个具体类型覆盖。核实D3与公开值测试明确保类自身annotations后，否决该候选；没有修改产品源码、测试或旧fixture，也没有删除兼容断言。A15一个恢复attempt的声明反射例外不扩散到整个家族。源码/测试36项SHA与整个src的1,874文件对照保持，P2八源SHA保持；四根计量仍为Code128,402/系统636,832，Goal累计Code−9,353/系统+2,038。

下一项优先调查“原Worker准入→待发布Session图→发布→失败释放”完整职责簇。两平台pending host与ordinary session composition当前1,701行，只是分析起点，未给删除预测、未开始新协调实现。原Coordinator/Supervisor/Hosting/Capability/Session须优先复用，平台cleanup/debt与resume/effect/publication差异先查清。完整P1–P4及Coding≤15K/全系统净减要求不变，不再将单独字段/codec清理作为主线。

本轮只做设计与静态核实；沿原文档轻检查9项通过、KD本地链接通过，不重复未变化的A15 pytest/native/live运行，不增gate。R4.1初始评审对象SHA256 `aa9b34bde0f50e63a373236f6afd5d61e522acdb7ab7ccf3463ba9586ae685aa`，三视角实际结论与后续接受另记，未在评审完成前写成接受。

R4.1终态：三个独立视角均无实质阻断。职责建议明确checkpoint命令与stage/retire的不同原owner，数据建议在接口摘要点名原captured_store；两项采纳为同一表行澄清，其余只补实际接受状态，不改生产/测试。实施owner `/root`有界接受本轮接口/兼容/成本合同与调查优先级，[评审记录](key-designs/worker-history-responsibility-convergence-review.md)保原对象和结论；不接受尚未设计的pending协调或P2新环境。A16调查旧源1,874文件已按逐项摘要核对压缩为4.2MiB归档后清理28MiB展开副本，37项起点实物及静态清单保留；它不是一片已实施代码或新增回归收益。完整Goal仍active。

## P1 A17：普通Session与已准入Worker图关系

先核完整准入/发布/释放簇的现有owner，再以两个纯图关系操作作为必要依赖实施。Code session_composition两原214/125行函数现薄转调原Session product_composition_assembly内的私有固定配置；原compiler/resolver/closure与Session输入值直接复用，三次closure机械体同体但调用时点不变。原173行Product准入prepare、DTO/error/post-init/__all__与平台pending/provider/Resume/Session主体保留。本片不关闭整个装配职责簇，更不改变P2待用户方向。

Code文件635→343，原Core装配935→1,288；本片Code−292/Core+353/系统+61。四根1882生产文件，Code128,110/系统636,893；对Goal起点分别−9,645/+2,099，新Worker history9417/payload1962本片不变。所有配置/import/薄壳计入，不把339行迁移池或Coding下降当系统去重；≤15K与全系统净减未达。

设计对象d400ca92c857f69b2bc0ebaa77a975af1ad9cef53e2c7386c1c81f3aa4b861eb经三个原reviewer独立核查，无实质阻断，实施owner仅接受这两个纯关系操作。旧实际源实施前55035独占固定41观察（1 passed/4.11s），再26288扩为46观察（1 passed/4.34s），原41项逐项保持；初次87931在探针构造非法owner快照时失败，未生成expected，修正成显式forge后才有上述观察，不混作Product回归失败。新观察包含非query compose成功、指定query validate拒绝非query、普通request相等/不同package的is关系与同步effect spy零调用。真实compiler/resolver/owner-issued inert admission及仅metadata的package lease替身只证明图关系，不证明实际Product/原生授权。

初49节点37306通过（46观察+2签名/解析hints+冷导入），后续测试仅整理imports与同步lambda绑定修lint，最终消费者批另记，不累计重复节点。两生产源mypy20116通过（silent imports，非全项目类型图）。已冻结5项实码frame SHA e5d269d8033fd84c46e6bed029cf0466a42c9ba132c7fb137212dbf07914584c；归位profile/helper后的两主体AST与旧值一致，原Core18定义/Code另3定义AST及8协作者源SHA保持。实际三视角代码与最终消费者/生成检查仍待回收，未提前写代码接受，不增gate/live/native路线。

A17验证终态：80231受影响11路径/选择器批307 passed/1 failed/194.19s，307包含最终格式化版的全部49节点，不重复累加。唯一失败为C51职责清单：旧Code activation_history已退出，三个Core历史模块早已接收，但清单及内部单文件假设未同步。静态对照确认本片两修改源的C51消费者谓词前后不变，其余1,872源与A15完整归档字节相同，故该漂移不是A17引入；证据另存c51-existing-drift.json。

先仅同步consumer expected的92969仍1 failed/20.45s，暴露同一检查后段的旧内部排除假设；未将此中间失败写成通过。最终仅将三个已接受的history模块纳入同一精确consumer/内部例外集合，并在C51 Scope说明它们复用原transition table/receipt codec，不新建生命周期。严格说这减少了原全禁内部消费规则的三个文件范围；原其余扫描/断言、公开facade与native/CI配置不扩，不称覆盖范围全文不变，也未增加门禁。89591原C51全部11项通过/25.44s；其后仅Ruff格式，完整AST相同，无需重跑已过消费者。最终318个不同pytest节点通过（307+11），原capture及初49不另加。

三个实际代码独立视角分别重做配置/closure归位证明、原定义/协作者守卫与旧fixture来源核验，均无本片具体阻断；原pending报告字节保留，由本终态收回测试结果。实施owner `/root`有界接受两个纯图关系归位，完整准入/发布/失败释放簇、P2及15K/系统净减目标继续保留。C51窄澄清复核、生成check36056、静态文档/链接/Ruff/diff及最终归档另存终态；不因此重验未变A15 IO或开放native/host-runtime。

A17收尾：职责reviewer独立窄核C51的三个精确内部例外，无新增阻断，确认该scope reduction不扩触发/平台/失败条件，exact consumer集合仍拒第四个未登记路径。原frame的两生产源、Code测试及fixture四项SHA仍相同；C51其它17函数AST同，最终格式与89591受测AST同。生成check36056、静态文档9项、六文档本地链接、四Python文件Ruff/格式与diff通过，P2八源保持。12项集成frame f814637a009095d9e492d493b2bbf623ea413bebf552af7df47dfe977c9801b2及最终文档/源码/测试/原报告另存树外归档，初帧与旧失败不覆盖。整个Goal继续active；下一步仍是同一完整Worker装配簇的准入/待发布/释放协调，不因两个关系操作接通就停止或缩为字段清理。

## A18设计与G1：完整Product Worker执行协调

重新核receipt/Provider/pending与旧完整Canary协调，选择[H-COD-KD-008 R1.1](key-designs/worker-product-runtime-convergence.md)分析完整1323行Canary族，避免继续只切小字段。静态虽无其它src直接binder调用，G8外部注入factory及C54已接受合同仍支持真实Canary，不能删除或搬tests后称生产精简。候选保原Code政策/Status/Error/fingerprint及公开FQN/签名，原同一attempt机制归Worker，复用Coordinator/Supervisor/Router/native/Hosting，不增加第二控制者。重要职责图供用户评审，完整迁移未开始；原pending平台差异/P2–P4及15K/系统净减不缩。

R1原对象53f51b7e0c7b847b83f69f24dc490d4f559af1c4ce1b291b2f150792d73a3e75经三视角方向审查；运行发现RT-KD008-R1-01要求把normal close fallback仅限shutdown，start selected/evaluate在大try外。R1.1 ae97fa913f9ec2d9f6d2a86c0cfae6b5426618c8e50c3a0c0e75134b0137df91补原异常区段、窄配置/类型/调用时点及准确28个公共binder参数映射，经三独立窄核关闭，可交用户职责评审，不是用户接受或大迁移验收。

独立G1修复先在原布局完成：原GateError只TYPE_CHECKING，native TypeError被except名字的NameError覆盖。旧73152 guarded probe复现（1/3.35s）仅为缺陷诊断；修复只在原晚import绑定原错误类，保catch次序。frame46bb78c5b6f44ea664a2c4902ae6045325350a744addfcd31fe76f9796e9429b核16原定义AST同、binder去imports AST同、全部import alias集合等、20其它起点SHA同。六种拒绝探针43345通过（6/10.29s），原Canary/AppHost回归59023通过（47/10.65s），单源窄mypy10710过；53节点与旧诊断分开。首次混合外部probe/本地tests并显式conftest重复注册在收集前退出，拆原装载命令后通过，非Product修复/失败证据。

G1三视角实码窄核无具体阻断，实施owner仅接受异常绑定修复，Status/wire/资源及关闭算法不变。源码1323→1322的一行是正常import/格式抵消，机制去重和Kernel迁移收益均为0；实际生产物理账延续原口径，Coding128,109/系统636,892，对Goal起点−9,646/+2,098。不要把这个数字当整簇开发完成；完整Controller迁移/接收成本与所有后续波次仍待兑现。原报告、修前/修后源与重要职责图另存树外，不覆盖原诊断或制造用户接受。

## A18外置接缝：技术可行，暂不原样采用

2026-11-08继续细化已接受的Worker历史职责方向；用户原回复不扩大为KD-008新执行协调或P2的接受。以G1实际源冻结起点，单对象继承原型仅置于产品树外，两模块导入覆盖明确指向候选；21条实际起点路径仍逐字匹配。原Code1322行对应候选Code339/Worker1261，总1600，**候选系统+278，实际生产精简0**，不能把Code候选−983计成果。

冻结设计补件50bb50571764893e8038a9b5676b0eab99070a19f4be2947862f7c869c4146da、frame f19fd2a8e3d22373832895d0a0452931eb18fdbcea8428b9092149a5bc9a0af4经三个原reviewer独立职责/运行/兼容复核。未发现第二owner/引擎或当前具体控制流回归；但13项配置、协议和双层显式转发没有真实共享抵消，三视角支持先不原样入产品。补记五个继承公开方法/属性与三端口的定义元数据变化；未找到仓库反射消费者不代表完整外部兼容。详见[KD-008 §9](key-designs/worker-product-runtime-convergence.md#9-仓库外接缝试验可兼容不等于已精简)和[评审记录](key-designs/worker-product-runtime-convergence-review.md)。

73724最后批56通过/1探针自身枚举错误（5.40s），修正遗漏的原AnnAssign属性后87007单项通过（1/1.71s）；合计57不同节点，包括原47消费者、六个G1分支、四新检查，不写同批全绿或重复累计。33465两源silent-import mypy通过；没有Product/CI/平台变更，不外推native Windows、断电、性能或所有取消交错。标准库suppress仅在原六个with的用途下静态相符，不承诺私有helper完整API等同。

文档静态9项与diff检查通过，三份工作件21条相对文件链接存在（未执行锚点解析）。从Product配置检查外置原型时另有两个I001导入排序提示；此前树外Ruff使用默认配置，不能将其写成Product配置下全绿。原型本就未采用，保留被审原字节与278行成本，不为风格提示重跑已通过行为测试或改产品。

下一步比较原Canary、POSIX/Windows pending三条真实组合的共同操作及可退出体，收敛接缝和全成本后再作实施选择。三者原底层owner已共享，C5 publish时点、POSIX finally结算、Windows成功后结算/债务路径有明确差异，不合成可配置万能生命周期。生产重计仍Coding128109/系统636892/1882文件；距Code15K还需113109行，系统仍比Goal起点多2098行，完整Goal继续active。

## P3 A19：原本地托管启动阶段同体

上一轮拒绝直接采用系统增278行的完整Canary原型后，本轮从现有组件寻找可退出重复体。全src AST相同body扫描仅找到5组至少12行且涉及Code的完全相同函数；额外抹去标识符/字面值的35行以上形状扫描没有命中。这只是静态候选工具，不能证明没有语义重复或把全部Code判为领域逻辑。实际核查原Code/AppHost本地托管两条完整路径发现六项同类启动程序，转到原Goal的P3处理，未改待审KD-008/P2。

[内部设计与交付](../apphost/local-startup-convergence.md)保留两原资源owner：Code先持G13 attempt/未交接application，AppHost在adopt后独占部署关闭。原AppHost内部六个start/prepare/activate预算方法同体，各实际实例原字段/Task/预算独立；Code直接复用原AppHost _spawn/_failed。没有第二控制器、任务表、事实库、公开API或Harness根目录杂项。原_start_once/_activate_once、构造/根准备、同步fence、local-first close与managed/output capture覆写保持；继承元数据/docstring及私有全局故障注入位置的变化明确记录。

设计37fca043b8eb174efdef98f1b1412a1bb58c3576611a1dc6d5d2c4a861736cb6经原三位独立reviewer核职责/运行/兼容，无实质阻断；实施owner在既有P3/环境不变的授权范围接受内部接缝。实际两源逐字等被审候选，另1880生产源字节同A18全量pre-image；未改Product测试/门禁/平台。三视角实际代码报告均无新增阻断，接受仅为该已验证本地阶段替代，不是完整部署或Goal验收。

| 实际完整生产成本 | A18结束 | A19结束 | 本片变化 |
| --- | ---: | ---: | ---: |
| Coding local | 402 | 319 | −83 |
| 原AppHost local | 337 | 380 | +43 |
| 整个Coding | 128,109 | 128,026 | −83 |
| 四根系统源码 | 636,892 | 636,852 | **−40** |

改前20677原四文件64 passed/17 setup errors（48.15s）；17全是managed部署fixture祖先目录权限拒绝。实际44776含原四文件、原六架构文件及四原managed阶段对照，114 passed/17 errors（117.45s），零failure/零skip，runner exit1。原四对照在33283独占固定（4/5.23s），已在114中，不能再相加；其真实class/launch与假外部端口不证明原生Registry授权或17项通过。保留原权限防护/断言/选择器及受限结论，不改祖先权限、绕开托管pytest wrapper或重试制造全绿。58945实际三源silent mypy、6509 Ruff/diff/生成check通过。

全Goal累计Coding−9729行，仍需113026行到15K；系统仍较634794起点多2058行，未满足净减要求。P1其它Worker、P2完整装配、P3其它托管/Continuity与P4 CLI/SDK均保持原范围，Goal继续active。原始源/测试/旧观察、设计和六报告及完整计账保存在产品树外，不以A19代替大范围职责收敛。

## P3 A20：完整托管Session线协议适配归AppHost

继续核完整Continuity/托管路径后，确认两层attempt分别持有产品构造与服务恢复，不能当作重复状态机合并；原临时payload还具有不同于Rooted IO词法scope的持久FD/失败合同，未采用未就绪bytes路线。进一步静态候选扫描仅给出三组约24–26行形状候选，不把它们当作大幅去重预算。本轮选中完整snapshot/events、输入控制、interaction、model list/select及close业务适配，按正确原owner归位，未长期追逐几个helper。

[A20专项与交付](../apphost/session-control-bridge-convergence.md)把原Code独有的桥接机制置于现有AppHost integration。共同业务仍直接复用原Harness SessionOperationRuntime/model_selection；wire DTO与读取授权仍归原AppServer/AppService。Code保原实际Facade/签名、两个投影DTO/协议、resolver、lookup与同步观察；原execution子类继续经self钩子，原十一项slot/Task/订阅各只有一份。dark目录适配器合同更严且不提供这组交互能力，没有为“复用”激活它或收紧旧绑定。

设计2b02f08809948e6182fbe9299b97696cc96357776efb2ed98c045d3a5009cfe2经三个原reviewer独立核职责/运行/兼容，无实质阻断；他们明确这是原组件内部机制归位、无新环境角色/资源权威，实施owner在已有P3授权内接受，不归给用户，也不接受KD-008/P2新方向。实际两源逐字等候选；Code adapter仅Product上下文Ruff导入排序减一行，导入binding集合与非import AST同。

| 完整生产源码成本 | A19 | A20实际 | 本片变化 |
| --- | ---: | ---: | ---: |
| Code adapter | 470 | 222 | −248 |
| Code hosted_session | 598 | 579 | −19 |
| AppHost integration接收体 | 0 | 377 | +377 |
| 整个Coding | 128,026 | 127,759 | **−267** |
| 四根系统源码 | 636,852 | 636,962 | **+110** |

主要机制原先单份，故此为必要职责迁移及接口成本，**不是系统净删收益**；历史候选Code223/Core377、系统+111单列保存，实际一行是导入排版抵消。对A19全量1882生产源pre-image，恰两旧Code改变+一新Core，其余1880字节同，包括P2。原Code重体退出，未留fallback或新队列/模型执行器，也没有Harness根目录新增。

原52835四文件48 passed/1 skipped（36.58s），树外三模块覆写5908含三新增表面检查51 passed/1 skipped（37.86s），都不叠加为实际收益。8502实际无overlay的原四Session/执行文件、hosted_application、三实际检查及六原架构文件103 passed/1原Windows native skipped/2 warnings（132.67s），exit0、零error/failure。75239四实际源silent mypy、11976生成check和实际Ruff/diff通过。三份独立实码报告核终态及源码，无新增阻断；不把其它原managed目录准入17项setuperror写成已关闭，不外推原生平台或性能。

两处原架构清单只各新增一确切迁入路径；去掉新literal后整文件AST相等，无新assert/function/扫描/route/trigger/platform或目录豁免，原dark/facade断言保留。Gate职责/数据复核确认是原覆盖位置维护与精确例外放宽，不新增门禁。源/旧测试、原型/实际、六报告及两JUnit终态均保存树外。

全Goal累计Code−9996、系统较634794起点仍+2168，Coding仍需112759行到15K。P1其余Worker、完整P2、P3其它Continuity与P4 CLI/SDK/兼容入口仍保持原范围；完整Goal继续active。

## R4.2设计补件：复用原prepared合同，明确平台释放差异

用户再次确认KD-004原Worker历史职责方向，要求继续细化专项设计。R4.1接口/兼容与A17已完成部分沿用，不重复实施；本轮补[KD-004 §11](key-designs/worker-history-responsibility-convergence.md#11-r42补件待发布图路径的复用边界与后续设计输入)的pending整簇能力对照、发布/中止/释放时序及后续接口就绪条件。它没有选定新通用协调接口，不以方向接受授权KD-008或P2新环境。

核实原Session已有PreparedSessionWorkerCapabilityComponent，原AgentProductSession已经掌握prepare→Graph bind→commit以及失败abort；无需再建同义prepared协议或第二Graph Host。原PreparedCapabilityComponent绑定Plugin reservation/import realm，其commit/abort并非可直接复用的Worker C5生命周期。Coordinator、Supervisor、Hosting、Rooted与现有failure-first join均保原owner。

职责与数据视角指出原current-activation消费点并非“缺方法就跳过”：通用prepared Protocol未列此成员，但原独立检查入口一旦调用就要求所有已发布prepared提供同步callable。已将专项初稿的“可选检查”改为这一确切边界，保留原拒绝，不新增构造期条件；产品源不改。

两平台release不能整段合并：POSIX在stack关闭的finally中尝试V1结清，可能覆盖前错；Windows在stack成功关闭后才作V2结清，异常时沿原条件记debt。resume enrollment证据/Coordinator、stale Product处理、native profile移交也有原差异。该事实先进入后续接口设计输入，不在机械迁移中改旧行为或以更严拒绝掩盖。

本轮16源和全部1,883生产文件摘要核对A20一致，Coding127,759/四根636,962，生产改动与精简收益均0；原15K/系统净减条件保持。研究四文件共1,699行（473/593/290/343），与旧三文件1,701行不是同集，不计虚假两行收益。专项§9.4的A15表明确标为历史快照，当前量以执行记录为准。

方法仍为archmethod本地干净master 0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e。原三位独立reviewer分别核职责/复用、运行/失败、数据/兼容；冻结设计2917a75f0a2f28ee4e02e10e4892c0dc406ca4326c47e41c972658367ac78302与起点/原报告在树外p0-worker/design-r42。初次文档静态9项、45个文件链接及diff检查通过；本轮不执行未变化的pytest或原生试验。实际评审结论与有界接受另记，不提前写通过或完整pending实施就绪。

R4.2评审终态：三原独立视角均无未关闭具体阻断；currentness段澄清后的cd709e403afcfecd49116b522d1a0978b8afdd38c96a92de83ebc966edebd198对象分别核实，原冻结/报告保留。另采纳旧1,701集合“当时”的历史措辞建议。实施owner仅接受现有能力对照和不可破坏合同作为后续接口设计输入，尚未接受新的pending实现接缝；不以静态事实核查冒称新平台或整个Goal通过。实际源码仍与A20一致，最终文档/原报告/来源另存终态。

## P3 A21：foreground Product接管、交付与未发布清理归原AppHost

R4.2保留Worker平台差异与尚未选定的pending接缝，不阻断已授权Goal其它完整业务路径。本轮选择[foreground Product所有权路径](../apphost/foreground-product-ownership-convergence.md)：原Code公开factory不变，同一个对象的create/adopt/validate/债务重试/catalog与factory关闭机制归AppHost integration。直接复用原BoundProfileView，删除自建profile借用视图与仅转发close/key/profile的runtime包装；Session owner同时实现原ScopedProductRuntime，交付后不再归factory债务集合。原Session/Transcript/平台业务及Coding Profile执行权检查保留，不新增资源权威、引擎或Harness根目录杂项。

设计770c35104e5ef955be447b633c574ce3bb9aff4fc67cf18966288bf3f58dacf7经三原独立视角接受；这是AppHost原角色内部接缝，实施owner在Goal/P3授权内接受，不追认为用户对KD-008/P2新环境接受。候选在树外，原Code起点独占捕获八组资源/错误/调用观察，scope fingerprint首探针错误导致三失败/等待，已核实并终止精确进程28841后仅修测试身份；53009九项捕获通过/2.49s，未从候选重造期望。原24957三文件28 passed/1skip，候选1237含旧观察37 passed/1skip，18600另三表面检查通过，不叠加为实际收益。

| 完整生产成本 | A20 | A21实际 | 本片变化 |
| --- | ---: | ---: | ---: |
| Coding hosted_application | 932 | 737 | −195 |
| 原AppHost session_control | 377 | 421 | +44 |
| AppHost session_product | 0 | 243 | +243 |
| 整个Coding | 127,759 | 127,564 | **−195** |
| 四根系统源码 | 636,962 | 637,054 | **+92** |

两Core逐字等被审候选；Code只在实际Ruff上下文重排相同import aliases、多3行，非import AST同候选。故历史候选Code734/系统+89与实际737/+92分列；不把搬迁当净删。全量1,884生产文件恰两旧修改加一新源，另1,881字节同A20，原P2八源保持。

95250实际批三业务/六架构/两个外部合同文件exit1：92 passed/2 failed/1原Windows native skip/2JUnit warnings，137.86s。G14触发原全scenario20s上限（binding19.771s/CPU5.227、未改插件cutover17.261s）；原selector在类型/生成进程退出后52927独跑1 passed/10.63s，无源码/timeout/断言变化。G9旧imports清单少既有Harness.runtime，原composition全源SHA等A20起点；职责与数据独立窄核后只增该Set literal，删除它整旧AST恢复，23757同失败selector1 passed/0.74s。两项原失败和JUnit保留，不写综合首轮全绿。最终94不同节点通过+1原skip，旧/候选重复节点不叠加。

新模块原AppHost精确文件闭集只增唯一path literal；G9原依赖允许集只补唯一既有Harness.runtime。两处均无新assert/function/扫描/route/trigger/platform或目录豁免，属实际位置维护与具名允许集放宽，不新增gate。44094实际四源silent mypy、35440原生成检查及实际Ruff通过；三实码视角静态无新增具体阻断，终态关闭附记/最终文档和源码另存树外，不以未运行的native或性能负载声称验收。

累计Coding−10,191行；距15K仍需112,564行，系统仍较Goal634,794起点多2,260行。完整P1–P4、真正去重及系统净减要求保持；本片不等于完整P3/Worker装配簇或整个Goal完成。

A21终态：三实际代码视角无本片未关闭具体阻断；运行final与数据closure分别独立核原95250失败批、两后续失败selector、实际源和G9唯一literal，不把分批关闭写成单批全绿。实施owner `/root`综合接受foreground Product接缝；文档轻检查、链接/diff与源码/原报告/原期望归档另存树外终态，无新门禁/平台/远程发布。完整Goal继续active。

## A22 R2设计与候选：三类POSIX Wheel Source目录真正去重

从完整Coding清单重新核对bootstrap、Resource Catalog、Session恢复与包来源路径后，选择有明确重复的三个Source目录。不是把同名Inventory/Policy冒称现成提交器；[专项设计](key-designs/local-wheel-source-catalog-convergence.md)逐项确认既有Journal和Resources controlled Source IO，原namespace/path/record仍各自唯一。三Code文件共1763行，候选共享Package Product内部机制；Code保record/codec/admission/限额与dependency Version、128和原子目录，Worker Windows整个类AST保持。

原Code独占45748固定24组源/记录/错误/IO观察，25节点通过11.74s；临时root/派生recordId的规范化局限明确，record/codec另守旧AST。R1候选18865原75IO+25观察+4表面/Core冷导入104通过11.32s，71657四源silent mypy通过；51970曾发现两候选类型问题，已修且未动Product，不称首轮全绿。候选和实际收益分开。

职责视角发现R1 Worker presence hook真实执行Code lstat，O-A22-01不能用“纯hook”命名掩盖。R2把原exists和strict-lstat两种固定观察放Core，Worker只保私有True profile；Data/dependency不加严、Worker不弱化，原时点/error/catch保持。三独立R2窄核关闭该项，无未关闭具体设计阻断；实施owner接受原组件内部接缝，不批准KD-008/P2新环境或整个Goal。

| 完整候选成本 | 原实际 | R2候选 | 差额 |
| --- | ---: | ---: | ---: |
| Code data | 427 | 242 | −185 |
| Code dependency | 509 | 445 | −64 |
| Code worker含完整Windows | 827 | 653 | −174 |
| Package Product接收体/类型/导入 | 0 | 336 | +336 |
| 合计 | 1763 | 1676 | **Code−423、系统−87** |

R1原Code−413/Core327/系统−86与其原对象保留，不混作R2。63759 R2候选104 passed/17.73s；72361四源silent mypy过，候选Ruff过；实际生产尚未替换，**A22计入收益0**。现有完整基线88560仍是原同一运行进程，持续有输出进度，已见一项F但未到失败明细/终态，不重启或冒称通过。回收此handle后先诊断原失败，再实施原重型体退出与实际复验/三视角代码评审。

实际仍A21的Coding127564/系统637054，全部1884生产源与A21实际manifest一致；完整P1–P4、15K和系统净减目标继续active。起点、R1/R2四源/原报告及候选终态在树外a22-wheel-source-catalog；等待原基线不构成Goal完成或用户输入阻塞。

## A22 实际终态：Source目录共享程序接通并退出旧体

前一节为接入前历史检查点，不代表当前等待。原88560完整基线正常回收exit1：179 passed/1 failed、1318.62s；唯一失败为原skill资源预览节点。原loader及独立探针确认祖先context文件使fixture资源根落在workspace之外；只在该原测试临时workspace增加空AGENTS.md锚点，保持产品资源规则、原断言/timeout/selector。删除唯一新增Expr后整测试AST恢复，数据与运行独立窄核接受这一fixture处置；原失败XML不覆盖。

实际共享程序放Package Product私有子模块，直接复用原Journal与Resources controlled Source IO。三个原Code对象/namespace/record/codec/错误及Windows主体保留，无第二目录、日志或物理IO引擎；dependency具体捕获和版本语义仍有领域外机制待后续归位，本片不称已全薄化。

| 完整生产成本 | A21 | A22实际 | 本片变化 |
| --- | ---: | ---: | ---: |
| Code data | 427 | 241 | −186 |
| Code dependency | 509 | 445 | −64 |
| Code Worker（含完整Windows） | 827 | 652 | −175 |
| Package Product内部机制/类型/导入 | 0 | 336 | +336 |
| 整个Coding | 127,564 | 127,139 | **−425** |
| 四根系统源码 | 637,054 | 636,965 | **−89** |

Core逐字等R2，Code与候选仅import整理，非import AST与alias绑定相等；候选与实际差两物理行不当作算法去重。完整1,885源中三旧修改加一新，其余1,881源与A21指纹一致。实际frame与fixture变更分别冻结于树外a22-wheel-source-catalog。

59933实际无overlay回归exit0：**147 passed/186.67s、零failure/error/skip**，包含原失败skill节点、原75个IO反例、旧观察/表面检查、实际data/dependency Product路径及两个原cross-runtime情形和三个原架构文件。原failed节点27.317s明确通过；旧179/1、候选104与实际147不叠加。其它未修改的事务变体不重复展开、不删除原测试；不新增门禁或平台。47478四实际源silent-import mypy、11831生成check及Ruff/format/diff通过，不冒称全图类型或native/性能证明。

当前累计Coding **−10,616（7.7%）**；以需减少122,755行到15K为分母，行数目标进度 **8.6%**，尚余112,139行。这不是功能完成率或剩余工期。系统仍较634,794起点 **+2,171**，系统净减少目标未达到，至少还须净减2,172行才低于起点。完整P1–P4继续active；不得把迁移量直接当真正去重、把本片通过当整个Goal完成。三视角实际报告、运行/数据终态补件、最终静态和归档证据另存树外。

A22接受记录：职责/运行/数据三独立实码报告及运行、数据终态补件均已回收；实施owner `/root`有界接受本片。最终文档静态9项和diff检查通过，代码/type/生成与147项终态见上；不扩大用户架构接受、门禁或整个Goal状态。

## A23：依赖来源完整操作复用与构造转发退出

[专项](key-designs/dependency-source-operation-convergence.md)将dependency原稳定读、锁内重复/上限/原记录构造及版本冲突、发布/验证/append/current和policy扩展接通A22同一来源机制，原Version/metadata/预算和pure record hooks仍留Code。直接复用原Journal与Resources controlled Source IO；同一实例/路径/日志，无新Manager或Code IO回调。三类纯构造转发及dependency policy转发退出，继承原相同签名/hints；构造缺参/多参的解释器TypeError会显示新继承qualname，该边界已明示接受。原具体record返回薄入口、全部record/codec/hash及Windows原类保持。

| 完整成本 | A22实际 | A23实际 | 本片变化 |
| --- | ---: | ---: | ---: |
| Code data | 241 | 229 | −12 |
| Code dependency | 445 | 308 | −137 |
| Code Worker（含原Windows） | 652 | 640 | −12 |
| 同一Package Product内部机制 | 336 | 455 | +119 |
| 整个Coding | 127,139 | 126,978 | **−161** |
| 四根系统源码 | 636,965 | 636,923 | **−42** |

原基线18375的81项通过；R1候选110项虽过但系统+5，原对象独立保留、不采用。R2删除无逻辑转发后完整净减42，86660候选110通过、43244四源silent类型过；这些不是实际收益/覆盖叠加。源码接入前逐项核旧完整manifest，实际四源逐字等R2，另1,881源逐字同A22、仍1,885生产文件。

新增九组异常前缀探针最初未匹配descriptor-relative open，31328十失败为树外注入失效，原脚本/XML保留；仅修basename命中后12470旧源独占捕获10过/3.87s，45130候选10过/3.68s。没有改产品或重录旧期望，验证只限source-open三类异常/cause/原提前停止，不称授权/并发证明。

97444实际无overlay回归exit0：**157 passed/372.41s、零failure/error/skip**，既有来源/真实Product消费者、旧固定观察、三个原架构文件及十个异常前缀节点。32701四实际源silent mypy、34979原生成check、实际Ruff通过，非全图/native/性能。三独立设计及实码视角无剩余具体阻断，构造TypeError边界窄澄清另存；实施owner `/root`有界接受。代码/测试/记录/原报告与终态归档保存在树外a23-dependency-source-operation，无新gate或远程发布。

累计Code减少10,777（7.8%）；到15K的所需削减量完成约8.8%，尚余111,978行，不能换算成功能完成率或工期。系统仍较634,794起点多2,129，至少还需真实净减2,130行才低于起点。完整P1–P4继续active；这次不是全部来源/Worker或整个Goal完成。

## P2 R2.1 用户方向接受与实现准备

2026-11-08用户明确接受[KD-007](key-designs/plugin-session-lifecycle-convergence.md)环境/职责方向，要求继续实施并完成代码三视角评审。原R2技术三视角及R2.1 startup前置准备澄清沿用，不重新请求相同授权，不接受KD-008。八项原设计源码逐项摘要一致，原件/三测试与完整职责分配表冻结于树外p2-plugin-session/implementation-r21。

43099既有生命周期/owner证据/enablement迁移三文件**70 passed/523.25s**，exit0，原八源/三测试始终未变。该批期间独立A23底座四源接入，故只称原P2源码合同基线，不冒称整个系统实物始终同一起点。它不是P2新实现验证。

实现映射覆盖原Lifecycle全部20方法和48项module职责：成员身份/owner证据/关闭重试归Session集成；startup注册/失活观察归Package Product；GC与direct-host协同复用PM；物理读复用Journal/Resources，Code保产品身份/政策/格式及薄外观。已在树外准备Journal原regular-text读取体的私有复用接缝，尚未接入，不计精简收益或完整P2实施；接通完整路径、删旧、兼容/全成本及代码三视角后才验收。

## P2 D3实际接入：完整兼容捕获归原PM、Resources及Journal

用户已接受KD007 R2.1方向；按[专项§11–12](key-designs/plugin-session-lifecycle-convergence.md#11-d3-实现接缝完整兼容捕获路径候选)接通原existing-root/no-op、四锁、desired/migration两raw、pin与yield的完整查询路径。PM协调、Resources管目录/固定Win pin、Journal复用原regular-text读取；Code保原capture值及纯错误构造、一个真实薄入口。所有原Code类AST保持，不新增Ledger、目录authority或Code IO callback，RootedFileIO更强准入不反套原兼容读取。

| 完整生产成本 | A23 | D3实际 | 变化 |
| --- | ---: | ---: | ---: |
| Code lifecycle | 2,165 | 1,768 | −397 |
| 原Journal | 1,348 | 1,371 | +23 |
| PM private capture/类型/导入 | 0 | 182 | +182 |
| 原Resources private directory | 23 | 220 | +197 |
| 原Windows原语/fixed pin | 913 | 974 | +61 |
| 整个Coding | 126,978 | 126,581 | **−397** |
| 四根系统源码 | 636,923 | 636,989 | **+66** |

接收体及接口全计，系统并未因本片净减。五实际源逐字等最终候选，其余1,881源字节等A23，现1,886源。原Code pin忽略CloseHandle False、原Core default checked失败会raise；fixed pin保原忽略，default保持True，descriptor转换即转raw custody，避免doubleclose。20组旧假Win/default观察+完整性21项通过，不等于native Windows/ACL/内核并发。

候选首批78pass/4fail/5skip：两旧Code注入位置涉及四节点；只修实际owner注入及纯错误参数转发后四节点4pass，五生产源不改，原CLI全部174 assert AST/timeout保持。最终三旧Code局部变量词法guard退役，原10个架构test保持、94→91assert；其余同名机制保护跟随准确接收位置，原Doc floor/runtime/native断言保持，不把本地受控试验加入gate。首稿不当等价的数值/跨行表达式与原报告保留，职责/数据独立窄澄清关闭该项。

最终候选82不同节点通过/5原native skip，另final boundary/原10架构12项通过，五源silent mypy35166通过；原Journal三项97159通过。这些都不叠加为实际验收。接入时检查点的44698实际回归当时仍在运行，终态见本节末；46989五实际源silent mypy和10361生成check已exit0。三份独立实际代码报告无具体静态阻断，实际终态仍pending，不冒称已全绿或完整P2完成。

当前累计Coding−11,174，距15K仍需111,581；系统较634,794起点仍多2,195。完整成员身份、代际证据、startup注册与关闭重试还须继续实现，不以D3查询路径替代P2或整个Goal。原owner-evidence写入/回放的树外原型已准备、两显式源silent类型97529通过，未安装，不计收益或行为通过；其原件与后续设计选择另存树外。


D3终态：44698实际exit0，**181 passed/5原Windows skip，458.98s**；186不同节点零error/failure，46989实际五源silent mypy、10361原生成check、实际Ruff通过。三独立实际静态报告无具体阻断，运行/数据终态补件另立，实施owner `/root`有界接受本完整查询路径。上段“仍在运行/pending”为接入时历史检查点；不覆盖原候选失败或把假Win当native。Code126581/sys636989保持，系统+2195未达净减，整个P2及Goal继续active。


## P2 D1/D2 与 startup 接入：回归检查点

七生产源接入；Session现在持有单一owner ref-count/claim/incarnation与原证据账本读写/回放，Package Product持有原startup注册/失活，Resources的tree准备复用原leaf，Code原DTO/codec/hash/错误政策与具体返回类型保留。没有新的物理Journal/registrar，也没有将暂留Code的membership/reconcile/close协同冒称已归位，详见[KD-007 §14](key-designs/plugin-session-lifecycle-convergence.md#14-d1d2-与-startup-实际接入回归检查点)。

| 完整生产成本 | D3 | 本次实物 | 增量 |
| --- | ---: | ---: | ---: |
| Coding lifecycle | 1,768 | 1,457 | −311 |
| Coding owner generations | 548 | 301 | −247 |
| 三个新Session源/一个Package Product源及原Resources扩充 | — | — | +929 |
| 整个Coding | 126,581 | 126,023 | **−558** |
| 四根系统源码 | 636,989 | 637,360 | **+371** |

累计Coding减11,732（8.5%）；距15K仍须减少111,023行。系统较634,794起点仍多2,566行，净减目标未达。本片是职责迁移及兼容成本，不把搬迁当去重；完整P1–P4保持active。

原307assert AST保持，故障注入只随实际owner移位。原CLI/架构61项通过/5原skip，树外旧新双向续写与公开字段合同三项通过；首探针dataclass参数对象身份误比导致的失败与修正后终态分开保存。原70项仍在运行并出现一项待核失败，不预支完整行为接受。独立三视角报告与最终字节窄补件、原源及全量1,890源frame保存在树外remaining-lifecycle；此处是接入时检查点，实际终态另补。


D1/D2/startup 实际终态：原70项批次46518为69 passed/1启动握手超时、482.40s；该原节点在静态任务结束后按原20秒超时与原断言单独复跑25797，1 passed/13.76s。原失败保留，不归因负载或声称消除了偶发风险；70不同原节点均有通过记录，但不是首轮全绿，也不冒称全部最终字节整套重跑。最终startup修正与目录树三个原消费者25247为29 passed/49.74s；交叉版本三项23782通过。最终两Code源silent类型65657、六源18007、Ruff、生成check74821、静态文档9项和diff均通过；后续Code只做isort及已独立关闭的延迟import修正，五Core字节保持原审。完整1890源中1883与D3逐字同，七源成本仍−558/+929/+371。最终代码/终态独立评审及接受范围另见[评审记录](key-designs/plugin-session-lifecycle-convergence-review.md)；完整P2与Goal继续active。


## P2 D4：完整 family/退役/关闭接通，KD007 生命周期簇收尾

原17项Session方法的机械体从Code退出，改由Session同一实际对象的无状态Mixin执行；PM原assembly接管GC围栏与明确settled direct-host的write-ahead交付/结清，Code保领域政策、原公开类型、结果投影与具体lease构造。未新增状态副本、Journal或事务/执行引擎；两builder和兼容投影完整AST保持，继续复用原bind_*。详见[KD007 §15](key-designs/plugin-session-lifecycle-convergence.md#15-d4-实际接入与本生命周期簇收尾)。

| 四源全成本 | 上批 | 当前 | 增量 |
| --- | ---: | ---: | ---: |
| Code lifecycle | 1457 | 1163 | −294 |
| PM原assembly | 125 | 258 | +133 |
| Session membership/lease（类型/配置全计） | 0 | 483 | +483 |
| 全Coding | 126023 | 125729 | **−294** |
| 四根系统 | 637360 | 637682 | **+322** |

累计Code减**12,026（8.7%）**，距15K仍须110,729行；系统较634,794起点仍多2,888，至少须净减2,889行才低于起点。没有将本片迁移当净删，15K与系统净减条件保持。KD007对应原2713行Code池现1464行，边界收尾不等于整个P2或Goal完成。

40816原三文件70 passed/332.46s；查询/架构/边界首61过/3陈旧测试入口失败/5原Win skip，修正真实观察位置后原三参数96929为3过/6.84s，174原assert AST/timeout/selector保持。最终公开facade两项33350通过，类型/生成/Ruff通过。最终Code只isort：实际非import AST/绑定集合保持，未把初集成帧或首失败覆盖成首轮全绿。三独立代码原报告及最终/终态窄补件均无本簇阻断，实施owner有界接受；未新增gate/平台或推定新Win保证。

下一步按完整大块继续P2：bootstrap3531、AgentSession2372、capability composition2189，共8092行。其中_create_agent_session单函数2196行，须先对照已有Session/Runtime/Resources装配能力设计完整替代路径。另全Code静态事实有395个dataclass、2177字段，字段声明仅2326行；不据此假设搬字段就能解决11万行剩余量，也不以预测迁移量代替真实收益。这些是选题事实，不是新架构接受或承诺8092行都可删。P1其余Worker、P3与P4仍在完整Goal内。


## P2 启动装配首批：owner publication共同程序接通

按[KD009 R2 §5](key-designs/startup-session-assembly-convergence.md)实施：原Code两份易失发布状态机归一到Session Plugin集成；原Graph钩子消费缺省空绑定。单lease直接复用原端口，集合唯一fanout供原Code assembly三个薄入口共用。Code保领域collector、Worker/receipt时点和dispose资格；没有新增日志、Graph或授权门槛，也未整体搬8092行。

| 全成本 | 上批 | 当前 | 变化 |
| --- | ---: | ---: | ---: |
| Code AgentSession | 2372 | 2295 | −77 |
| Code capability assembly | 2189 | 2187 | −2 |
| Core AgentProductSession及新publication | 2892 | 3072 | +180 |
| 全Coding | 125729 | 125650 | **−79** |
| 四根系统 | 637682 | 637783 | **+101** |

当前累计Code减**12,105（8.8%）**，距15K仍须110,650行；系统较634,794起点多2,989，至少须净减2,990行才低于起点。本片归一了共同算法，接收接口/只读状态成本仍高于原重复体，不冒称系统净删或完整P2完成。

未修改原源时独占捕获21组确定性叶/Graph替身观察，12原源hash守卫；实际30496对同21固定期望全部通过。5537实际原70加5个Bootstrap节点 **75 passed/382.89s**，零failure/error/skip；不是借用旧结果，未改断言/超时/not-live/skip-host-runtime。99424四显式源silent-import mypy通过，原Code公开构造及collector AST同；非全图类型或native并发证明。

三独立设计/代码视角及各自真实终态补件无本片具体阻断；实施owner接受§5首合同及实际接通，不预支其它8092行范围、P2或完整Goal。首帧全文件格式化与最终仅恢复未改子树布局的全模块AST同；三原文件format基线已有失败，不宣称全格式通过，也未改门禁。实际源码/原件/旧期望/全量1893源frame与原报告分存树外p2-startup-assembly。详见[代码评审记录](key-designs/startup-session-assembly-convergence-review.md)。

下一步继续完整启动路径，先比较初次/Package Product/refresh共同输入与原Resource Catalog、Package Product装配能力；选择与信任政策保Code，不能仅把外层closure搬走或新增大StartupManager。整个P1–P4 Goal保持active，原15K/系统净减验收不变。


## P2 清理完整路径：三种合同归Session，共用原清理程序

按[KD009 §10–11](key-designs/startup-session-assembly-convergence.md)接通failure custodian、未交付preparation、已发布assembly；保三种原资格/顺序及重试区别，无通用phase引擎。Code原类字段/slots/构造保留，原runtime/lease及唯一同对象flags继续使用，Code只留领域标签/选择/绑定。原cleanup程序从Code退出，兼容导出保留，Core构造和Plugin集成共同复用。

| 完整成本 | 上批 | 当前 | 变化 |
| --- | ---: | ---: | ---: |
| Code composer / cleanup | 2187 / 28 | 1957 / 6 | −252 |
| Code Bootstrap / AgentSession | 3531 / 2295 | 3531 / 2295 | 0 |
| 原Core construction | 832 | 844 | +12 |
| Core cleanup / Plugin清理（类型/字段视图全计） | 0 | 291 | +291 |
| 全Coding | 125650 | 125398 | **−252** |
| 四根系统 | 637783 | 637834 | **+51** |

累计Coding减**12,357（9.0%）**，距15K仍须110,398行。系统较634,794起点多**3,040**，至少须再净减3,041行才低于起点；当前两批Code共减331、系统净增152，不把职责迁移当系统精简。候选系统+12，类型视图+21与末具类型回调/原Core格式化+18均全额计账。

原44固定观察迁后通过；57525实际34原共享构造/Plugin重试/LSP场景通过333.81s。最终Protocol版45过/5probe缺globals失败保留；修正probe环境后5过；25295末具类型回调6过4.82s。没有改原44期望/断言/超时/selector，重叠不累计，不称最终字节完整真实整批重跑。类型首10错/随后1错/末单源通过分列，七显式源分批silent mypy通过非全图；Ruff/本批四源format/生成/docstatic/diff通过，原Code格式债不伪清。

设计R1 lookup异常屏障问题经R2关闭；三实际代码视角及末源码/终态补件核原字段、同对象类型视图和实际证据，接受本清理路径，不接受整个P2或Goal。完整原件/失败/固定期望/全成本另存p2-startup-assembly/cleanup；其余Catalog初次/Package Product/refresh共同输入仍在原范围内，未把尚未实作部分记为领域代码或已完成。


## 后续选题复核：Catalog不强搬，转向完整Windows六账本语义重建

本轮实际源码复核：Catalog三个启动/刷新分支已复用ResourceLoader、Product composition、标准Session configuration/construction与Catalog投影；剩余大量是原来源/信任/恢复政策，不能因长closure就全搬或另建StartupManager。P2仍保完整未完成范围，本轮没有为几十行helper另造共享入口。对全Code另作方法/导入实物盘点：当前125398行中import物理行12704；remaining from_dict/to_dict/post_init方法合计4394行。它们都不是11万行的单一删减来源，不据此引入新的动态schema/压缩格式来追数。

按Goal允许的依赖/收益顺序调整，选[KD010](key-designs/windows-worker-semantic-convergence.md)的7文件1804行、30方法/1167行定义池：Windows六账本source-bound base构造、retained replay及联合校验。19实际依赖源/七原件、全1895源起点、30方法与全局Code依赖映射已树外冻结。复用原Core schema/fold/record/native decoder，Code只留原公开值、类型与产品政策绑定，接口/成本候选尚未完成，不承诺1804都能删。

三个独立视角完成R1职责方向审查，确认仍是原KD004 Worker内部关系、无新增重要环境连接；实施owner只接受方向，不接受候选或实施就绪。重点具体合同：receipt重建与replay不同、六join原验证次数/顺序、Code exact type/13公开值/旧wire pickle、原native Journal纯decode时点、完整接收成本。66935原8文件33 passed/5.89s是未修改源的基线；当前生产源零变，Code125398/系统637834不变，完整Goal继续active。报告和direction-acceptance.json保存在p1-windows-semantic。


KD010迁前顺序补证：63436八组实际原程序故障注入观察通过3.09s，原19源hash guard及旧JSON exclusive创建；join/base Prepared正常七次验证、原六构造次序与receipt/native首错/取消停止位置已固定。它是下一完整候选的比较依据，不计实现通过或精简收益。R1三报告原字节保持，综合方向接受与局限另见[评审记录](key-designs/windows-worker-semantic-convergence-review.md)。生产源未变，Code125398/sys637834及完整Goal范围保持。


## KD010实际交付：完整Windows六账本语义重建与联合校验

沿KD004已接受Worker内部关系，R2具体15源/全成本经三个独立视角无阻断后，由实施owner有界接受并接入。Code原13个实际公开值/字段/签名、Prepared准入、固定产品政策/schema/动态限额保持；六base/join重建与原各自replay/联合检查归原Worker.history，直接复用已有fold/codec/record/native decoder，无新IO/来源reader/ledger/调度。未新增用户需审的重要环境关系，也不接入尚未接受的Canary/Continuity方案。

| 完整实际成本 | 上批 | 当前 | 净变化 |
| --- | ---: | ---: | ---: |
| 七Code文件 | 1804 | 751 | −1053 |
| 八Core语义methods/事实类型（全部成本） | 0 | 1513 | +1513 |
| 全Coding | 125398 | 124345 | **−1053** |
| 四生产根 | 637834 | 638294 | **+460** |

累计Coding137755→124345，减**13410（9.7%）**，距15K仍**109345**。按122755必要差额仅**10.9%**，不是整体架构完成度或工作量百分比；系统仍较634794起点增**3500**，至少再净减3501行才低于起点。此片是有完整成本的职责迁移，不算系统净精简或完整Goal完成。候选+473到实际+460只差导入格式13行；原重体退出与公开兼容成本同时计。

实际62066回归57过/1固定C54消费者清单漏join失败85.34s，首失败XML保留。只更新C50/C54预期import图（C54整个函数AST原样），38517原失败及受影响两节点2过19.50s，未重跑已过57项、未变生产15源、未重录旧JSON。实际15源silent mypy66121、generated freshness56513、Ruff/format/docstatic/diff通过，不声称全图类型/原生Windows/整个SDK覆盖。三实际代码报告及三终态/清单窄补件均无本片剩余阻断，实施owner有界接受并随实物归档；详见[KD010评审](key-designs/windows-worker-semantic-convergence-review.md)。

下一步必须优先把“迁出Coding”与“真正去重”一起衡量：当前系统仍扩张，不能沿小型类型/转发不断搬家并称收尾。完整P1剩余Worker、P2共同输入/刷新、P3其它托管/Continuity与P4所有入口/存量仍在Goal内；须选现有owner可覆盖的完整重复职责簇，先证具体旧体可退出及接收层成本，不以文件总行数预测收益或静默改15K目标。


## 下一完整职责簇：KD008 R2.1联合attempt装配设计与原程序基线

KD010后生产源未再变，Code124345/系统638294；本轮没有预支新的精简收益。静态结构/死私有函数复核未发现足以解释剩余109345行的大块直接删除池，不据同名/长文件删支持；下一步转向整个3191行的Canary/两平台普通prepare/单次query/Provider binding簇，比较原已有owner和共同固定程序，不原样接入系统+278的单Canary原型。

[KD008 R2.1](key-designs/worker-product-runtime-convergence.md#10-r2联合重构从单canary搬迁改为完整attempt装配职责簇)新增联合职责图、原四路径差异与候选必答合同，三独立视角均认为方向可交用户重要图示评审，具体API/全成本尚未实施就绪。原Product效果须原owner原求值点执行，Graph与Prepared协议不等于已实现全部lifecycle，单release成功flag与原Provider续权/公开值逐项保持；不加大context或新runtime。

17806在16原源guard和直接原prepare路径上建立14份exclusive旧JSON，14过4.73s；两平台各七场景的调用/首错/cleanup差异已固定。外部权限/native/C5/Provider端口及Graph标记为声明替身，非物理结清/真实授权或联合实现证明；完整1903生产SHA不变，9份原测试支持源已冻结但未假称都已运行。详见[设计评审](key-designs/worker-product-runtime-convergence-review.md)。重要联合图仍须用户评审，Goal保持active；原KD004/KD007其它独立工作不因此取消。


## 已否决路线的重复取证：字段继承候选未接入

本轮再次盘点37个重复字段形状/261声明行并制作完整51源仓库外候选，试图以metadata-only Core dataclass供原Code类继承；实际候选Code−231/Core+64/系统−167。候选37旧实例有效字段/构造/slots/typing/旧pickle两probe通过，51显式源silent mypy通过；这些不足以证明接受。三独立评审一致指出[KD004 §9.3](key-designs/worker-history-responsibility-convergence.md#93-否决a16字段继承候选保留公开兼容表面)此前已明确否决相同方向，D3要求Code类自身annotations保持并禁止删除原断言/重录期望。候选确实改变这些字典，故实施owner拒绝接入，不修订原合同，不为167行收益请求放宽兼容。

这次重复验证已排除路线是实施选题疏漏，不计本Goal精简或推进收益。全部原件、初版/修正版候选、probe自身两次失败、37份旧有效值/旧pickle、真实XML/typing及三报告树外record-field-ownership保存；Code124345/系统638294及全部1903生产SHA保持。后续候选须先核既有接受/否决条款，再做草拟diff，不能重复此路径。


## P2共同输入：Loader回执至Catalog source specs完整交接

按[KD009 §12](key-designs/startup-session-assembly-convergence.md#12-loader回执至catalog输入共同准备的完整交接)完成设计三视角、技术接受及真实源码接入。原Catalog接管包admission/fact/path匹配、原生根和内置内容转换，直接复用原Source specs、VerifiedRevisionHandle、locator及capture；Code保canonical policy、信任/plan编译、clock、错误投影和原公开入口。六个Code私有转换体退出，无新Loader/存储/Graph/大context，也未采纳八类plan统一生成或已拒字段继承。

| 全部生产成本 | 迁前 | 当前 | 变化 |
| --- | ---: | ---: | ---: |
| Code Catalog适配器 | 1094 | 725 | −369 |
| 原Catalog内部交接模块 | 0 | 410 | +410 |
| 全Coding | 124345 | 123976 | **−369** |
| 四根系统 | 638294 | 638335 | **+41** |

累计Coding137755→123976，减13779（10.0%）；距15K仍108976，按必要差额11.2%但非开发工作量完成度。系统仍比634794起点多3541；本片只有一份原算法的职责迁移，不把−369冒称系统去重，完整P1–P4和15K/系统净减验收保持。1904源除Code目标与新Core外，其余1902源逐SHA同上一帧；5原测试文件未改。

实际迁前59454原47节点37过/10失败116.13s；接入后60806同47节点通过/失败集合保持，加16旧观察，共53过/10失败78.71s。原失败输出和资源发现源码表明工作区祖先AGENTS.md影响了指定runtime位置下的测试；未改原断言、fixture、Product逻辑或存储规则，不声称这10项已解决。失败原始message一项仅set显示顺序不同，原文保留。16原观察独占捕获，首两个无效probe输入失败保留并修正后补齐，原14份不覆盖；实际16全过，末import-only修正后67613同16过5.87s。两显式源silent类型16540、Ruff/format、原生成check83237通过；没有全图类型/native/所有snapshot组合证明。三视角实际代码与终态另核，不能以静态设计预支接受。

下一完整职责簇仍需同时证明旧体退出与接收成本，当前启动/刷新的产品选择部分不自动全部认定领域保留。KD008联合执行图的用户评审仍独立pending，本片不接受它，也不将目录输入交接等同整个P2完成。实际原像、候选、原测试失败、旧JSON、全成本和报告保存在产品树外p2-catalog-inputs。

回执交接实际代码三视角终态：三个独立报告核最终两源、1904实物及真实XML，无本片新增具体阻断；实施owner `/root`接受这一内部替换及明确验证欠账，不接受全部场景健康或完整P2。40450纯文档9项及diff通过。原10项失败未销账，尤其未逐项证明都由祖先AGENTS造成；实际原选择是三个文件47项，非冻结五文件全量。完整证据与成本见[KD009评审记录](key-designs/startup-session-assembly-convergence-review.md)。


## P4 F06/G03：Goal记录后端归原可选集成

沿[专项合同](../harnesswork/key-designs/goal-record-store-convergence.md)完成具体设计三视角并技术接受，接通原单份backend。Controller已注入GoalRecordStore，未再开发注入；Journal提供原类同对象导出及单borrow桥，HarnessWork optional integration执行原Goal load/append/open/close。Code保真实GoalJournal类、原构造、SHA文件路径与coding-goal标签，六中性操作体和writer定义退出。没有把私有证据格式顺带共享，没有新Journal/队列/store registry、Rooted IO或Harness根目录杂项。

| 完整生产成本 | 迁前 | 当前 | 变化 |
| --- | ---: | ---: | ---: |
| Code Goal store | 138 | 28 | −110 |
| Journal支持接缝 | 0 | 40 | +40 |
| Work可选Goal store | 0 | 137 | +137 |
| 全Coding | 123976 | 123866 | **−110** |
| 四根系统 | 638335 | 638402 | **+67** |

累计Coding减13889（10.1%），距15K仍108866，必要差额11.3%不是工作量完成度。系统较634794起点仍增3608；本片原来只有一份算法，主要是职责归位，不称去重。候选+69到实际+67仅两源import排序/空行，绑定及非import AST同；所有公共接缝成本计入。1906实际源中除目标Code与两新源外，其余1903逐SHA同上一帧，原测试/旧fixture未改。

38691迁前14项原兼容/锁/冷读清理成功失败取消重试全部通过12.79s。23943独占捕获7项真实IO旧观察0.50s，含另一个owner标签同scope真实排斥、旧/新源码backend双向写读、只读与header、完整追加后交付丢失、IO清理失败保锁重试；原JSON始终不覆盖。76680实际23节点中21过（原14+同7），额外2个Session生命周期节点在Goal attach/日志创建前被原Transcript父目录安全检查拒绝，原XML保留。40935用冻结原backend经原managed wrapper跑同两节点仍同status/message失败6.20s，witness确认新两模块均未导入；不是新后端成功运行这两个场景的证据，不能销账或放宽权限造通过。

5485候选/37446实际三显式源silent类型、Ruff/format及76056原生成检查通过，非全图/native/断电证明。公共接缝三类型为原对象、运行时borrow注解/Code FQN/构造另在正确工作树核实；首检查遗漏PYTHONPATH误读control而ImportError单列，未归因产品。真实旧源码reader仍用当前未改codec/Journal，不冒称独立旧安装环境；public-api旧fixture不含GoalJournal，不据它证明新MRO。三个实际代码视角均已独立核最终三源、1906源指纹及XML，无本片剩余具体阻断；实施owner `/root`接受本地替换及上述验证欠账，不将两项失败记为通过。原报告与接受记录随实物保存，完整P1–P4及原15K/系统净减目标保持。
## A24：十三个Payload恢复入口复用原Storage根借用

F06交付证据归档后，继续从完整payload离线恢复路径比较全成本；没有把“代码搬出Coding”直接当净精简。R1十二恢复程序的完整树外候选为Code−200/Core299/系统+99，且回借Code Supervisor IO、改变旧故障注入位置，未接入。原四测试函数的11个参数化节点在未改源时11282全部通过66.47s，为后续比较保留真实起点。

经三视角评审选择[A24 R2](key-designs/worker-history-responsibility-convergence.md#a24payload十三入口的根借用职责归一)：直接复用原PayloadStorage及其可见根核验，只补普通根scope；十三个原入口共享同一open/verify/close程序。Code保原离线/GC/Supervisor与三种partial逻辑；根的两次Path求值、原close覆盖规则和三个删除故障注入实际调用均保留。无新_debt模块或Code Supervisor callback，原DTO/公开签名/codec/记录与所有其它旧定义AST保持。

| 完整生产成本 | 迁前 | 当前 | 变化 |
| --- | ---: | ---: | ---: |
| Code payload | 1270 | 1199 | −71 |
| 原Worker PayloadStorage | 859 | 882 | +23 |
| 全Coding | 123866 | 123795 | **−71** |
| 四生产根 | 638402 | 638354 | **−48** |

累计Coding137755→123795，减少13960（10.1%），距15K仍108795；按必要削减差额约11.4%，不是开发工作量完成率。系统仍较634794起点增3560；本次48行是真正退出重复根生命周期的净减，不能抹去前片迁移接收成本。1906源中仅上述两源改变，其余1904逐SHA保持；Product测试和固定fixture未改。十三入口以外的恢复、物化、启动与完整P1–P4仍待继续，不永久豁免留在Code的机制。

候选71946的37项有限对照通过6.18s：36项端口替身对照原冻结函数的两次Path读取、open/validate/body/close/guard-exit及原始异常对象/覆盖顺序，另1项逐AST核十三body及其它定义；不是原生IO或全部业务场景证明。91017两候选显式源silent类型通过。

实际88336经原managed wrapper、原not-live/skip-host-runtime与指定disk runtime取得48过135.19s、exit0，含原11真实文件业务节点及同37有限对照，无skip/error/fail；原测试/fixture和三个删除故障注入位置未改。不将11和48重复叠加，不声称原11覆盖十三入口的全部业务分支。实际两显式源silent类型72711、Ruff/format、生成freshness7659通过，文档9项/四件链接/diff检查亦过；不是全图类型、原生Windows、性能或断电证明。三个实际代码视角均已核两源、1906指纹与真实XML，无本片剩余具体阻断；实施owner `/root`有界接受本地替换及所列验证，原Catalog十项和Session两项失败不销账，完整Payload外层/P1–P4及Goal仍active。

## P3完整Transcript Continuity Provider候选：技术审阅后提交用户图审

[KD011 R4](key-designs/transcript-continuity-provider-convergence.md)给出系统环境图、子组件、历史解释与导航的窄端口、完整prepare/delete/selected-vs-tail运行合同和三源替代实物。原Hub/Catalog/Session及detached history owner继续复用；Code保Coding composition/Resume解释、身份/诊断Profile及实际公开类的薄绑定。没有造第二索引/IO/恢复引擎；托管catalog的token/scope/claim和KD003 bytes导入保持原权威，不宣称已经共同接通。

R3三独立视角无实质职责/运行/兼容阻断；采纳成本建议形成R4，删除没有替代消费者的显示扩展接口，将resolve/delete逐AST同体的authoritative检查共用，原两个方法内联后AST等R3。R4三视角补核亦无具体增量阻断，只支持提交用户重要图评审；没有接受安装或替代用户接受。

全部候选成本：Code continuity1555→1016（−539），接收层754+初始化1（+755），系统**+216**。R3为+240，末24行退出是真实接收层简化，不把整个候选叫净删。当前1906生产源逐SHA仍同A24，Code**123795**/系统**638354**不变，本轮生产精简收益0；候选若采用才会成为Code123256/系统638570，完整15K与系统低于634794目标不放宽。

原三测试文件97278得65过/1原unsafe失败21.06s；树外R1保持同66状态，R3与R4各得原66同状态+3外部公开合同通过。R4实际18467为68过/同1失败43.62s、exit1，加载witness确认三模块来自R4，原源/断言未改；原clipboard完整场景仍在create_session被原Transcript父目录检查拒绝，不能计通过。46116两R4显式源silent类型通过；不外推全图/native/并发/性能、旧安装环境或完整公开反射/pickle。

用户原要求“系统环境图等重要工作件需要我评审”仍适用，须审KD011的共同导航归Harness、Coding历史解释保留及临时+216成本。候选/原报告/真实XML全部树外保存，产品尚未接入；完整P1–P4及Goal保持active，另有独立工作可推进，不据单个图待审将Goal标blocked。


## A25：内置 Product Source 四条物理操作归原Resources

沿[A22 §9](key-designs/local-wheel-source-catalog-convergence.md#9-a25内置-product-source-的发布与精确核验)完成专项设计及三视角后接入：Coding保白名单/确定性Wheel、policy及原公开值，四私有IO体退出，由原Resources叶模块承接；Windows外部Worker仍使用原同名入口。直接复用Journal短写循环和原Windows authority/ACL/native IO，重复根/成员检查归一。既有controlled Source的staging/link与此最终名部分残留合同不同，未强套、加严或另造Source engine。

| 全成本 | 迁前 | 实际 | 变化 |
| --- | ---: | ---: | ---: |
| Code builtin Wheel | 676 | 460 | −216 |
| Resources exact Source（配置/类型/别名全计） | 0 | 220 | +220 |
| 全Coding | 123795 | **123579** | **−216** |
| 四生产根 | 638354 | **638358** | **+4** |

累计Coding137755→123579，减**14176（10.3%）**，距15K仍**108579**；必要削减差额约11.5%，非开发工作量完成率。系统仍较634794起点增**3564**；这片是近乎持平成本的职责归位，不把216行全算真正去重。完整P1–P4、15K与系统严格净减不变。1907实物中仅一原Code改变和一新Core，其余1905原源逐SHA同A24；原测试/fixture未改。

原两个文件迁前6过/1native skip。旧程序先排他捕获44组观察，再补12项raw取消/StopIteration/close对象和Windows重开预算；旧JSON不覆盖。末候选76631的57项通过。审查发现初公开面节点仅查未改Code，已改候选AST检查；实际41300再经原managed wrapper/原selector/指定disk runtime取得**65过/1原Windows native skip、7.86s、exit0**，包含原7业务节点、同56观察+1表面节点与2实际alias/hints/Worker同对象及冷Core导入检查，关闭实际绑定缺口。Windows端口替身不是native ACL/路径证明，旧失败不销账。

首次Code lint是一处import空行；正常Ruff去一行后最终460行，整模块AST含imports同已运行461候选，Core逐字同；不声称末字节完整重跑。42497两显式实际源silent-import类型、90948原生成新鲜度和最终两源Ruff/format通过，非全图/全仓或性能证明。三个实际代码视角无本片具体阻断，实施owner `/root`有界接受；完整原像/源码/固定观察/XML/报告分存树外p1-builtin-source-files。KD008/KD011用户图审仍独立pending，未据自动续轮接受。


## A26：Windows Worker Source完整目录程序归原Package Product

核查1996行Product runtime后，不能把兼容路线/准入/恢复政策按文件整体迁走；本片选择[完整Source目录](key-designs/local-wheel-source-catalog-convergence.md#10-a26候选windows-worker-source-的完整目录程序)的捕获→不可变回执→查询/重放→策略扩展。Code保原真类、Record自有字段/codec/ID、明确公开签名与平台/文件名准入；原Package Product接管协调，直接复用Resources原Receipt及A25对象。两平台共用稳定来源读取与policy合并，Windows保持126位置/125限额及独立receipt后端，不误继承POSIX锁/Journal，无第二事实owner或Code IO fallback。

| 全生产成本 | 迁前 | 实际 | 变化 |
| --- | ---: | ---: | ---: |
| Code Worker Source | 640 | 436 | −204 |
| Package Product共同程序（含全部类型/配置） | 455 | 737 | +282 |
| 全Coding | 123579 | **123375** | **−204** |
| 四生产根 | 638358 | **638436** | **+78** |

累计Coding137755→123375，减**14380（10.4%）**，距15K仍**108375**；必要削减差额约11.7%，不是开发工作量完成度。系统较634794起点仍增**3642**；这片是职责归位成本，不把204迁出行数称系统净删。完整P1–P4及两数量条件保持；实际1907源仅两旧源改动、另1905逐SHA同A25，未增生产文件。

三设计视角关闭有限旧行为证据后接受R2，两个新私有名字收窄Worker范围，正规化后整AST等R1。旧32观察排他捕获，含gap/126溢出/canonical/namespace/duplicate、winner竞争及cause、上限分流、取消、回执已写后epoch失败和原文件残留。原UTF8探针保存残留时decode失败，新旧两侧同失败；只修树外probe保存raw hex，旧31JSON不动，首失败/窄复验均保留，不反写候选首轮全绿。

实际31882原wrapper、原selector与磁盘runtime无overlay取得**117过/1原native Win skip，100.67s、exit0**，包含32对照+3真实公开/资源identity/共享AST/冷导入+原IO75/data1/dep6/Win skip1。原76节点集合精确包含，非Windows全文件或原生授权证明，不累计旧批。2678两实际显式源silent类型、97465原生成新鲜度及两源Ruff/format通过；两实际源逐字等R2，无末字节另行修改。三个代码视角及终态补件无本片剩余具体阻断，实施owner有界接受。原Source fdopen失败边界及其它已知失败不冒称修复；KD008/KD011图仍独立待用户，Goal active。完整源码/原期望/失败/XML/报告在树外p1-windows-source-catalog保存。


## A27：候选事实联接与四条生命周期共同程序

沿[KD012 R1](key-designs/worker-candidate-operation-convergence.md)先完成职责/复用、运行/失败、数据/兼容三独立设计评审并由实施owner内部接受，再接入五实际源。两平台allow在原GC guard内的19节点事实联接、四CLI install/update的factory/create/activate/route/选择核验/dispose重复体退出Code；直接复用原Package Product、Desired/GC/committed、原factory/lifecycle及清理，无新Context、引擎、队列或第二记录。Code保授权/撤销、native release、generation/CAS/重放、nonce、语法及JSON投影。

| 全生产成本 | 迁前 | 实际 | 变化 |
| --- | ---: | ---: | ---: |
| Code两opt-in及两CLI | 2435 | 2122 | −313 |
| 原Package Product候选模块（全部导入/类型计入） | 65 | 255 | +190 |
| 全Coding | 123375 | **123062** | **−313** |
| 四生产根 | 638436 | **638313** | **−123** |

累计Coding137755→123062，减少**14693（10.7%）**；距15000仍**108062**。按必要削减差额约12.0%，不是开发工作量完成度。系统较634794起点仍增**3519**；本片123行是真正共同程序去重，不抵消整个Goal仍扩张的事实。1907生产源仅五旧源变化，其余1902逐SHA同A26，未新增生产文件，原测试和旧期望未改。完整P1–P4、15K与系统严格净减条件保持。

迁前18726原三个文件16过/2原skip，随后32220排他捕获84旧观察。候选采用与真实源码分列：实际8101无overlay、原managed wrapper/not-live/skip-host-runtime及指定磁盘runtime取得**103过/2原skip，144.93s，exit0**，精确包含84旧观察、3实际模块路径/公开面/AST/冷Core检查及原18节点，不重复累加旧批。公开面实际执行signature/get_type_hints；Windows install保两次snapshot/第二revision，另外三路保一次，Linux update分类错误、取消及cleanup覆盖按旧观察保持。两skip为原跨进程operator与native Windows，未冒称运行通过。

84中32观察执行完整原allow方法；52仅四原事务AST块、固定nonce后session id与声明端口，不证明整个main前置/CAS、真实GC/授权/native或全部并发/断电。公开main普通解析值与原冻结Core值保证纯投影边界；不支持假称副作用私有Namespace、dispose改args或热换_product的所有反射次数等价，亦未新增准入拒绝来隐藏差异。

52224五实际源silent/no-incremental类型、23072原生成freshness及Ruff/format通过，源与已审候选逐字一致且运行后未改，不称全图绿。三实际代码视角及各终态补件均无本片剩余具体阻断，实施owner `/root`有界接受。原件/候选/观察/XML/全源成本和三视角报告树外p4-worker-candidate-operations保存。KD008/KD011重要图审仍独立待用户，原Catalog/Session旧失败不销账，整个Goal保持active。


## KD008联合候选：Provider及operator补证完成，生产收益仍为0

A27后转向完整attempt装配簇的未闭合设计输入，未把新一轮计划构造或小型facade搬迁冒充大块精简。按[KD008 §12](key-designs/worker-product-runtime-convergence.md#12-联合候选的provider与operator原程序补证)完成68组原程序观察：41 Provider准入/续期/Prepared与release，27 operator嵌套退出。88773在原wrapper/selector、沙箱外及指定磁盘runtime取得68通过/6.76s，旧期望排他创建；首42705的68个探针async入口失败保留，原程序未执行，不归因Product。

具体观察约束了grant失败不推进成功时钟、同candidate续期、重复commit/成功后仅释放一次，以及gate失败会跳过内段但外层C5/runtime仍进入、错误notes与覆盖。Provider叶authority/facet/graph为替身，operator仅原finally/handler片段，非真实授权/native/完整query或所有取消交错；目前compare仍重放旧AST，候选须另留真实新入口/callee加载与执行witness，不可据旧AST回放宣布兼容。另冻结五入口74个函数定义/609处调用及await/catch/finally位置，属于描述性索引，不是实施API或净减证明。

三独立视角无本补证范围内阻断，实施owner接受为设计输入；不是联合候选代码评审/安装、重要图或整个Goal接受。四生产根重新枚举仍1907源，文件集合及全部SHA同A27：**Code123062/系统638313，新增精简0**。累计Coding−14693（10.7%）、距15K108062、系统仍高于起点3519，完整P1–P4保持。下一具体候选仍须给出整个五入口的职责/退出映射、实际接口和所有接收成本，不能把3191调查池当可删量。原件/期望/XML/报告及切点树外保存。


## KD008 R3实物比较后拒绝安装：不能把局部下沉当整簇收敛

本轮完成七源树外候选及原五入口74方法的处分，对全部接收类型、配置、薄适配和正规格式实计：五Code3191→2587（−604），Worker新增858，**系统+254**。对旧单Canary+278只少净增24，Code反而多保留379；两pending和operator总计仅减27，主要装配/stack/C5/native/debt及Graph/Prepared机械交接未闭合。三份无消费者旧私有定义16行还误列为policy/compatibility，不能据此称薄适配。

84476候选实际执行130过/11.28s，含68同旧观察+1实际模块/公开/状态检查+14同旧Pending观察+47原Canary/AppHost节点，不累计旧捕获。新probe实际加载候选并调用带路径/SHA witness的Core程序，不以旧AST造通过；叶Product/native/C5/Graph及operator主体仍有模拟，非真实完整五入口授权或Windows native证明。类型最终六显式源与一源窄复验分批silent通过，早期shadow/slots/status类型修复及归档局限单列，无全图绿/性能主张。

三个独立视角均未发现支持路径的具体运行/数据回归，但一致不建议安装。实施owner `/root`据职责未闭合与全成本**拒绝采用本R3**，保留实物、对照和报告，详见[KD008 §13](key-designs/worker-product-runtime-convergence.md#13-r3七源具体候选完成比较拒绝安装)。这不是每片必须净负的新门槛，也不降低原15K目标。候选私有定义无消费者不适用于尚未迁移的产品原体。

下一具体候选转为完整Provider→原Session Worker Prepared component生产路径，统一Graph binding及prepared commit/abort/retire/release机械合同，保Code DTO/准入/事实解释；原协议不是现成实现，Worker grant/事实重读与Session交接要分清。不再用几个微helper替代整个装配退出，不造大context或第二Graph/C5/release权威。此方向未被预先记为已接受具体架构。

产品仍A27：**Code123062/系统638313，本轮新增生产精简0**；累计Coding−14693（10.7%）、距15K108062，系统较634794起点增3519。完整P1–P4与两数量验收条件保持，Goal active，重要联合图待用户评审。

## KD008 R4：完整Prepared交接已有候选与验证，待用户图审

沿R3独立评审建议核实完整Provider→原Session Worker Prepared生产/消费链，形成[KD008 §14](key-designs/worker-product-runtime-convergence.md#14-r4完整session-worker-prepared交接候选)。Session原有Graph bind→commit/abort已是实际owner，候选将binding/context/dispose及Prepared commit/current/abort、唯一成功后标记release集中到其私有集成；Code保原DTO六自有字段、实际公开类/签名、具体类型及产品事实解释和薄方法。直接复用原Capabilities/Worker，而非把in-process ComponentHost或不同释放合同强套Worker。read_candidate明确包含原Product准入与manifest/payload IO。

两源全成本为Code290→198（−92）、Session新增206，**系统+114**；这是完整责任交接候选，不是系统净删，也不虚构三生产入口此前各有重复体。其它Canary/native pending/operator装配未退出，仍列后续机制而非永久领域豁免。候选未安装，**实际Code123062/系统638313、新增精简0**，距15K108062、系统较起点仍增3519，完整P1–P4保持。

实际旧业务14825得1过/7原host-runtime skip、18.42s。新候选93175经原wrapper/selector及磁盘runtime、沙箱外在包shadow得**44过/7同原skip、63.58s、exit0**：41冻结旧Provider观察+2真实公开/冷导入+同1原业务通过，不叠加基线。probe执行新Code体与真实Code三个薄方法，并实际调用带路径/SHA witness的新Session工厂/机械方法；旧JSON不重录。40368两显式候选源silent/no-incremental类型、原pyproject Ruff/format通过；1907生产源文件集合及逐SHA保持A27。叶authority/facet/Graph受控替身、原skip与私有release类型定义模块变化、早期错配abort凭据边界均明示，不推成native/全部取消交错/物理结清或性能证明。

职责/复用、运行/失败、数据/兼容三个独立视角均无本有界候选具体设计阻断；实施owner `/root`接受技术材料用于提交用户图审，**尚未接受生产接入**。系统环境/职责图仍按用户原要求审阅，不以自动Goal续轮或内部评审替代；此轮完成的是可评审具体方案及有限验证，完整Goal仍active。原件、候选、41固定观察、XML、三视角报告与完整切点保存树外`p1-session-worker-prepared-r4`。

## A28：双Plugin Resume parent三操作接入原Approval

KD008/KD011待用户图审期间，继续原已授权内部关系。原Receipt两平台的root/history/caught-errors合同确有差别，不强并。选择[KD009 §13](key-designs/startup-session-assembly-convergence.md#13-a28双plugin-resume-parent协作归原approval)的完整双parent协作：require_open/enroll/seal机械体退出Code，由原Approval私有无状态方法实现直接调用两native Journal；Code保真DTO两自有字段/原校验/_journals的路径和writer能力配置及纯错误构造。无新环境关系、队列、parent registry或跨Journal事务，不借此接入待审图。

| 完整生产成本 | 迁前 | 实际 | 变化 |
| --- | ---: | ---: | ---: |
| Code composition | 1957 | 1887 | −70 |
| 原Approval私有机制（类型/绑定全计） | 0 | 108 | +108 |
| 全Coding | 123062 | **122992** | **−70** |
| 四生产根 | 638313 | **638351** | **+38** |

累计Coding137755→122992，减14763（10.7%），距15K仍107992；系统较634794起点仍增3557。原三操作本就只有一份，故本片是职责归位成本，不能称净删；比候选少的1行来自import空行整理，也不是算法收益。完整P1–P4、15K/系统严格净减少保持。全1908生产源相对A27只有一旧Code改变及一新Approval，其余1906逐SHA同；不把迁移量抵系统增加。

R1运行/数据独立发现require_open“只读”表述过强，R2明确本层不append enroll/seal，但原exclusive/create-lock和partial-tail repair继续执行；没有为了迁移加严底层合同。三设计视角关闭该项后由实施owner接受，再接入两源。原Code字段/有效签名、原post_init/journals及其它定义AST保持；MRO/继承方法定义位置变化披露，不声称未运行的旧pickle/独立旧安装全等。

原业务16133为9过/4.05s，60556原方法排他捕获58过/1故意跳过仅候选合同节点；64227候选68过/8.32s。首实际53309同68过/14.70s；首Ruff I001保留，按原项目规则仅重排imports/去空行，非import AST及绑定集合保持。最终实际62155在原wrapper/selector/磁盘runtime、沙箱外为**68过/9.61s，零skip/error/fail、exit0**：58固定观察+1实际值/方法callee合同+同9原业务，不叠加旧批。probe真实导入Root Code并执行新Core三方法，以两SHA/co_filename守卫，不重录旧JSON；模拟Journal端口的范围及原真实业务分列，非所有权限/修尾/取消竞态/断电证明。

1104最终两显式实际源silent/no-incremental类型、984af6 Ruff/format、80729原生成检查通过，非全图绿色。三个实际代码视角及数据终态补件均无本片剩余具体阻断，实施owner `/root`有界接受。旧Catalog/Session失败不关闭；KD008 R4的1907源证明属于此前A27冻结对象，后续若获用户图审接入须按当前A28基线重新核依赖，不能把旧全树未变声明当当前状态。整个Goal仍active，原件/候选/实际/58观察/真实XML/报告与切点树外`p2-plugin-resume-parents`存档。

## A29：完整Worker发现/附着观察接入原Transcript

沿[KD004 §12](key-designs/worker-history-responsibility-convergence.md#12-a29worker发现与附着观察归原transcript)将原四个发现/一致性方法及整个附着身份/attached-v1捕获块退出Code，归原Transcript内部。直接复用原Directory、稳定read-only loader与同一记录codec；更严格TranscriptSourceReader的store admission/committed-branch与本合同不同，未强套。Code保真实类/完整构造准入、原字段与codec绑定、GC身份及纯错误/动态限额映射，不新造reader/索引/缓存/日志或权限。

R1职责评审O-R1-01要求避免Core依赖完整Session类型；R2使用仅header/entries/file三方法静态Protocol，原具体SessionManager运行准入、同一对象/状态不变，无runtime检查/代理。三设计补核关闭该项，实施owner在原内部关系接受并接入；无新增重要环境参与者，KD008/KD011图仍待用户。

| 完整生产成本 | 迁前 | 实际 | 变化 |
| --- | ---: | ---: | ---: |
| Code reader | 251 | 95 | −156 |
| 原Transcript观察（窄类型/绑定全计） | 0 | 202 | +202 |
| 全Coding | 122992 | **122836** | **−156** |
| 四生产根 | 638351 | **638397** | **+46** |

累计Coding137755→122836，减14919（10.8%），距15K仍107836；系统较634794起点仍增3603。原程序本就一份，本片是完整职责迁移成本，不称系统去重或性能改善。1909源相对A28只有一旧Code改及一新Transcript文件，另1907逐SHA同；完整P1–P4和两数量条件保持。

原82295整个业务11过/3.15s；R1见证74371为同原11+2合同/冷导入共13过/4.73s，R2 51469同13过/9.55s。实际1403在`DISCOVERY_ACTUAL=1`、真实Root路径、原wrapper/selector及磁盘runtime、沙箱外为**13过/15.26s、零skip/error/fail、exit0**。实际新Code/Core两SHA/模块路径/继承callee/co_filename守卫与原方法/constructor正规化AST、真实签名/hints/字段集/sizeof样本、冷Core不加载Coding均核；原11真实文件业务在同进程执行新方法，不以旧AST充实际实现。各批重叠不累计。

52695两实际显式源silent/no-incremental类型、68119实际Ruff/format及原生成freshness通过；实际与R2逐字同、运行后未改，不称全图或全仓绿色。三实际代码视角无具体静态阻断，报告当时pending由实施owner以对应真实命令/终态关闭并有界接受。原测试/断言未改，不扩门禁；MRO/方法元信息/类hint/private loader patch变化、旧pickle/独立安装未测与并发/平台/断电/性能边界保留。原Catalog/Session失败及所有待审图不销账，整个Goal active未完成。完整切点、原件/R1/R2/实际/真实XML与报告保存树外`p1-transcript-discovery`。

## A30：受限私有收据文本读取归原Journal

沿[KD005后续A30](key-designs/private-journal-parent-binding.md#cod-resp-goal-002-a30受限私有收据文本读取)，原disabled-only受限FD读取及两个无其它消费者的校验helper退出Code；原Journal承接完整程序，直接复用既有父目录与五字段版本谓词。Code保原helper/16MiB/错误与标签，builtin POSIX和removed继续借同一入口，记录codec/审批/Desired/epoch/Windows不变。没有新增Harness根目录实现、IO回调框架、锁、修复或存储；原三路本就单份算法，不称三路去重。

| 完整生产成本 | 迁前 | 实际 | 变化 |
| --- | ---: | ---: | ---: |
| Code acceptance | 347 | 264 | −83 |
| 原Journal rooted IO（全部类型/绑定计入） | 1140 | 1207 | +67 |
| 全Coding | 122836 | **122753** | **−83** |
| 四生产根 | 638397 | **638381** | **−16** |

累计Coding137755→122753，减**15002（10.9%）**，距15K仍**107753**；系统较634794起点仍增**3587**。1909生产源仅两旧源变化，另1907逐SHA同，无新增生产文件。本片净减16不能抵作整个Goal已净减或把10.9%当工作量完成度。完整P1–P4和两数量条件保持。

原57业务69611通过，原22真实FD观察先排他捕获，候选比较不重录JSON。最终实际92115无overlay、原managed wrapper/selector/磁盘runtime及沙箱外为**80过/53.23s、零skip/error/fail、exit0**：57原业务+22固定FD+1实际路径/SHA/真实Core callee/三消费者同对象及原定义AST合同。70318两实际显式源silent/no-incremental类型、67896 Ruff/format及原生成检查通过；源与已审候选逐字同且运行后未改，不称全仓绿色。首19987误填测试路径的0tests/exit4与后续正确基线保留，未改原测试。

缺失/空、CRLF/UTF-8、私有权限/链接/版本、原读后复验与文件/父FD关闭的异常覆盖次序保持；故障close为真实关闭后抛错，非未知关闭恢复。无native/全部竞态/断电或性能证明。三设计/实际代码视角及终态补件无本片剩余阻断，实施owner有界接受；[终审](key-designs/private-journal-parent-binding-review.md#cod-resp-goal-002-a30实际代码终审)列明原57、捕获、候选与实际重叠批不累加。原Catalog/Session失败及KD008/KD011待用户图审仍独立保留，Goal active未完成，原件/实际/固定观察/XML/报告/切点树外`p4-legacy-acceptance-reader`归档。

## A30收尾与下一整簇：发布链原程序补证，未预支生产收益

本轮完成A30接受记录、五文档链接/9纯文档不变量、原件重建两实际源码逐字核对及归档；65成员归档SHA256为`5f2fb420d303e3d50ccdbc74ab4c436f10ad677a9e23c353f65f273ce085b740`。全1909生产指纹和原22FD观察保持。新增职责终态补件保存在树外，未反写旧归档。没有提交或发布，也不以本轮文档收尾再计83行收益。

重新把整个428文件映射回原28组，新增37行`_worker_history_access`按真实职责计入C07，而非漏入总数。主要剩余成本为：

| 职责组 | Goal起点 | A30实际 | 本Goal变化 |
| --- | ---: | ---: | ---: |
| Worker C07（含新access） | 38751 | **27674** | −11077 |
| 启动与资源装配 C01 | 15265 | **13345** | −1920 |
| legacy/包兼容 C09 | 10078 | **9995** | −83 |
| CLI C11 | 9705 | **9544** | −161 |
| 托管 C02 | 8578 | **8033** | −545 |
| Goal/Work领域适配 C12 | 7627 | **7517** | −110 |
| 已交付私有数据 C08 | 7139 | **7139** | 0 |
| Product管理 C10 | 7016 | **6010** | −1006 |

其余20组仍纳入全量；各组实数、完整428路径/SHA及与137755起点映射保存树外`whole-coding-current.json`。这是职责调查量，不等于可删量或必要保留成本；不把C08前序已交付成果重复算入本Goal。本轮精确AST重复扫描只找到四组>=12行同体，不排除语义/类/事务重复，不能据此断言整个Coding没有冗余或15K不可达。

按[KD010 §12选题输入](key-designs/windows-worker-semantic-convergence.md#12-后续整簇选题历史发布与持久重读)转向Windows历史发布与持久重读完整依赖路径。九源2353行/59定义已固定，三独立视角同意形成具体替代、未接受API/实施或删量预算。关键不是单独搬DTO，而是把真实GC/offline/Desired/backup/native获取与Worker固定发布接清；接收范围若扩展必须一起计成本。read guard创建/修尾差异、借root finally复核、三种stage决策及cutover双读均由源码核实，不能统一为一个事务/phase engine。

64339原五业务文件**23过/5.79s**；原完整六base协调21组旧观察经排他捕获后，11875只读复放**21过/4.23s**。首探针4项对象identity假设错误及仅修探针的补捕获历史保留，原17期望未改；Product/GC/receipt叶端口受控，真实六base/join/值算法执行，不当作native/锁/整个发布链验证。原23业务与21观察分列，重叠补捕获/复放不累计。

整簇尚无候选或生产接入，**本轮新增精简0**；实际仍Code122753/系统638381（累计−15002/系统+3587）。下一项先给整条真实事实接点与59定义的具体退出/接收成本，再做接口评审及实现；不退回长期零散helper搬迁，不降低15K或系统净减条件，原失败与待审图保留，Goal active。

## A31：三类Windows账本完整机制归原Worker与Resources

上一轮完整发布链评审指出真实账本callee还在Code；本轮按必要依赖接管Windows opt-in、receipt、native approval三类完整读写/构造/解码护栏。Code保真实公开薄类及纯profile、原DTO/codec与Product政策；原Worker.history承担三种独立replay/CAS/issue程序，原Resources文件引擎加普通scope绑定，caller标准ExitStack管理原ACL/lock。没有大Product/Context、Code整IO callback、第二存储或Harness根目录实现，见[KD010 §13](key-designs/windows-worker-semantic-convergence.md#13-a31三windows账本作为发布链必要依赖归位)。

| 完整生产成本 | A30 | A31实际 | 变化 |
| --- | ---: | ---: | ---: |
| Code三原账本 | 702 | 279 | −423 |
| 原Resources IO | 261 | 316 | +55 |
| Worker内部实现（类型/profile全计） | 0 | 392 | +392 |
| 全Coding | 122753 | **122330** | **−423** |
| 四生产根 | 638381 | **638405** | **+24** |

Code累计137755→122330，减**15425（11.2%）**，距15K仍**107330**；C07含原access为111文件27251行，较38751起点减11500。系统仍比634794起点增**3611**，不能称全系统精简。候选−422/+25与实际差1为receipt真实项目import排序/空行，非import AST及import绑定集合同，另4源逐字候选。1910源仅4旧改+1新，原1905源逐SHA同；目标P1–P4及两数量条件不降低。

独立数据评审发现R2新generator首次yield前StopIteration会变RuntimeError。原6固定观察通过、R2同6失败保留；R3普通bind+ExitStack关闭DATA-WINJ-01，late prepare lambda恢复原lookup，未改旧期望或加严准入。首完整命令probe把opt-in conflict误设为同值，原返回replay正确；仅补差异输入，原66JSON保持。三设计/增量及实际代码视角无本片剩余阻断，实施owner据真实终态有界接受。

实际56713在原wrapper/selector/磁盘runtime、沙箱外、普通工作树与actual frame守卫取得**272过/76 deselected/92.44s、零skip/error/fail、exit0**。组成是180原IO/scope+73完整command+15实际FD+1public/字段/真实Core callee/原Resource AST/冷Core合同+3既有依赖节点；候选/捕获重叠不累加。43339五实际显式源silent/no-incremental类型、实际Ruff/format及74699原生成freshness通过，不称全图绿或速度改善。

三依赖清单只对齐真实named owner/import（C51内部例外对应scope reduction），以及一处原observer把native注入移向真实Resource；没有新gate/触发/平台/目录豁免，原fixture与行为断言保持。三实例仍只有_path/_scope_id/_file_io，构造/MRO/方法globals与解释器TypeError qualname变化明示。command叶native/raw端口受控，15本机FD只证root stat/Error边界，非Windows ACL/授权/锁/耐久或全并发。原Catalog/Session失败及KD008/KD011用户图继续保留；后续获图审须按本A31基线复核依赖。

[终审](key-designs/windows-worker-semantic-convergence-review.md#a31三windows账本实际代码终审)与树外`p1-windows-history-journals`保存原件/R2/R3/实际、89固定期望、红绿XML、三视角报告及切点。本轮关闭的是整条发布链的一项真实依赖；source/offline/GC/Desired/backup/native事实与publication/persisted/cutover尚未闭合，Goal active未完成。下一项沿这些实际权威形成完整接缝，不把三账本归位当九源场景收尾或退回孤立DTO搬迁。

## A32：Supervisor/C5 完整托管程序归原 Worker

沿 [KD010 §14](key-designs/windows-worker-semantic-convergence.md#14-a32supervisor-与-c5-的完整-windows-托管路径)
接管发布链的两个实际账本依赖。两个固定程序复用原 Supervisor 状态机、C5 activation
decode/validation/projection 和 Resources WindowsJournalFileIO；Code 保原 exact Product
准入、路径政策、纯限额/具体类型及三操作 access。原 GC/currentness/root 借用仍由原 owner
执行，不向 Worker 传完整 Product 或 Code IO 厚体。旧 Code 机械体退出，未增加存储/队列或根目录实现。

Supervisor 原 generator/active finally、marker→append 与独立重读保持；C5 保缺 owner／
空未初始化锁区别及 append→immutable head→file/directory flush。完整 line 缺 head 仍为
重开债务，不自动补写、截断或回滚。两个协议不强并成通用 phase 或 POSIX retained/V2 后端。

| 完整生产成本 | A31 | A32 实际 | 变化 |
| --- | ---: | ---: | ---: |
| 两 Code 账本 | 643 | 109 | −534 |
| 原 Code access（含 Windows 窄绑定） | 37 | 54 | +17 |
| Worker 两固定程序及全部类型 | 0 | 580 | +580 |
| 全 Coding | 122330 | **121813** | **−517** |
| 四生产根 | 638405 | **638468** | **+63** |

累计 Coding137755→121813，减15942（11.6%），距15K仍106813；系统较634794起点仍增3674。
候选 Code−515/系统+65 与实际差2仅是两 Code 文件真实项目 import 排序/空行；非 import
AST及绑定集不变，不计为算法收益。1911生产源相对A31仅3旧改+1新，另1907旧源逐SHA同。
这是完整托管职责归位成本，**尚未实现系统净精简**；完整P1–P4及两数量条件不降低。

三独立设计视角无具体阻断，实施owner `/root`读取报告后有界接受。原9739业务261过／17.11s，
候选4618加原C54节点262过／46.24s，40743扩展对照70过／8.25s。首原 capture58过／1探针失败：
非法转换在原状态机前置拒绝，探针却要求进入平台 callee；修正该见证，原58 JSON未改，43465补1过。
另9重开+1ABI、1非空 retained 分别从原程序补捕获；保原59 manifest，70最终清单明确后11来源，
不倒称首次即预守70，也不以候选重录期望。

实际60488普通工作树/actual frame、原wrapper/selector/磁盘runtime、沙箱外为
**275过／104.25s，零skip/error/fail，exit0**：70固定观察+190原IO+6 C5base+6原状态机+3原依赖节点。
公开 signature/resolved hints/head bytes、具体 retained 类型、真实Core callee、借根仍存活及成员FD关闭
均在有限观察范围核验；候选/捕获/实际重叠不累计。47888四显式实际源 silent/no-incremental 类型、
六文件 Ruff/format、8191原依赖图 freshness 通过，不称全图或全仓绿色。

两测试维护仅将 native 注入补至真实 Core/listdir，以及 C54 两项精确 import 对齐；全部原 assert
AST和行为 fixture 保持，无新gate/触发/平台或目录豁免。私有_product→_access、MRO/方法globals/
qualname和 native patch 位置改变已披露；不承诺任意私有反射/pickle。native叶受控且本机FD真实，
不是 Windows ACL、进程锁、断电或全竞态证明。实际三视角报告及终态关闭情况见
[终审](key-designs/windows-worker-semantic-convergence-review.md#a32supervisorc5-实际代码终审)。

原 Catalog/Session 失败和 KD008/KD011 待用户图不销账，Goal active 未完成。下一整簇继续闭合
source/offline/GC/Desired/backup/native 的实际获取与 publication/persisted/cutover，不能把账本
依赖接管称九源链已完成。原件/候选/实际、70期望/真实XML、三视角和切点保存在树外
`p1-windows-supervisor-c5`；没有提交或发布。

## A33：否决局部搬迁，完整 Product 协调方向完成技术评审

本轮没有接入新生产源码。对“launch-intent IO＋payload inventory”小候选完整计账：两Code源
373→330、150→82，access54→58，新Worker116+91，**Coding−107／系统+100**，且跨权威协调
仍在Code。实施owner `/root`否决接入，原候选/构造脚本/成本存档；只做过静态格式核算，
不是发现已证实的行为缺陷，也不证明所有窄叶适配均无价值。没有将其算作精简收益。

新证据改变了下一项归属判断：原Package Product本就持有具体Product、registry、GC/Desired
及root；`state_root`是真实prepare，currentness会复核epoch/workspace、准备state/dependency根、
选择Store并再复核。原root-GC和A27共同操作已在该组件内使用自有Product。完整协调归这里
与把完整Product传给Worker/Resources叶子有实质区别；后者仍禁止。

于是将source/offline/GC/Desired/backup及publication/persisted/cutover的完整协调作为一个职责
方案，见[KD010 §15 待用户评审图](key-designs/windows-worker-semantic-convergence.md#15-a33-r2完整历史协调的职责重定界待用户评审)。
16实际输入源4803行、158个有重叠的class/function/method容器已固定，原九源为2353行；
这是调查池，不是批准整池搬家或删除预算，相邻retirement证明callee仍须补齐闭包。

三独立方向视角与R2增量均无剩余方向级阻断，只接受“可提交用户方向图并形成具体替代”，
**不接受API或实施**。R2明确原write `_offline`不可套read_snapshot；A31配置构造与A32含
currentness/root的构造逐个原位保效果；Hosting优先由原composition绑定原公开observer，
不新增直接import/Code厚callback，unknown不视为不存在；backup政策/namespace/hash留Code，
必须读取真实topology；正常post-GC current及退出quiescence后的公开值构造不改成finally，
原borrow内部finally另保错误覆盖。运行视角发现一处将A31/A32构造效果混称的措辞，已修正并
独立确认关闭；旧R2字节/报告保留，不改写为最初即准确。

新增14326原程序补证：原wrapper/not-live/skip-host-runtime/磁盘runtime、沙箱外
**24过／3.86s，零skip/error/fail、exit0**。15项真实原semantic入口核双source/Desired/4次
current/active与首错/退出/取消，9项执行真实原Product属性/currentness方法体。5源SHA和真实
模块路径守卫，24期望排他捕获。GC/source/offline/epoch叶受控，public值及摘要实际执行；
不是候选、真实Product准入/native/锁/断电或全链证明。未来须另核新callee，而非继续跑旧Root。

根据用户“系统环境图等重要工作件需要我评审”的约定，已提出异步方向图审阅请求；
**用户接受仍pending**，工具接受问题不等于用户接受。精确接口/逐定义退出与接收、真实工厂
效果及装配、全部相邻成本与候选对照尚待完成，不能据技术方向提前实施或接纳KD008/KD011。

全1911生产源仍逐SHA同A32：Coding **121813**、系统 **638468**，本轮新增精简 **0**；
累计Code−15942／系统+3674，15K与系统净减目标、原Catalog/Session失败都不改变。整个Goal
保持active。树外`p1-windows-attempt-facts`保存否决候选、原16源/8owner证据、24观察/真实XML、
三视角R1/R2及方向澄清与切点；没有提交或发布。


## A34：Legacy Source 的完整目录操作已接入并获有界接受

A33 方向待用户评审期间，本片沿已接受 Source/Resources 关系独立推进，不采用 A33/KD008/KD011。真实场景为旧资源已有 accepted review→发布受控 Wheel→追加精确 binding→strict reopen→扩充原 Product policy。设计及完整取舍见[Source 专项 §11](key-designs/local-wheel-source-catalog-convergence.md#11-a34legacy-source-目录的完整操作归位)。

Coding 保留原真实 record/字段/schema/wire/hash、明确构造及六个公开 typed 薄入口、产品限额与 accepted-review 查询政策；完整 publish/append/load/read/policy 操作由原 Package Product 固定 Legacy 特化接管。原普通 Source 与 Legacy 共用两个读作用域；Legacy 的 repair/strict no-create、plugin/policy 唯一性、outer lock error 与重复重放审批保其差异。Resources 接双 FD、八字段可见路径/late hash 验证，直接复用原 bounded consumption；其余调用者保持原默认七字段/整数限额合同。无第二目录/锁/状态权威，无 Harness 根目录新模块。

| 实际生产范围 | A32 | A34 | 净变化 |
| --- | ---: | ---: | ---: |
| Code Legacy catalog | 675 | 391 | −284 |
| 原 Package Product catalog | 737 | 1063 | +326 |
| 原 Resources controlled IO | 98 | 177 | +79 |
| 原 consumption | 111 | 111 | 0 |
| 全 Coding | 121813 | **121529** | **−284** |
| 四生产根 | 638468 | **638589** | **+121** |

全部类型/兼容成本计入，系统+121是职责归位成本，非净删。累计 Coding 减16226（11.8%），距15K仍106529；系统比634794起点仍增3795。全1911源仅四源变化，其余1907逐SHA同A32；四实际源与冻结候选逐字相同，Ruff/format通过。

三个独立设计及候选代码视角均已收束；加载来源、公开 resolved hints 和双 cleanup 异常链窄缺口已用补件关闭。原58观察排他固定，99457为58过/7.19s，原补件37463为2过/7.78s；候选22841为159过/179.08s，含原58、原相关Source/Resources回归，补件29569为2过/5.37s，末四显式候选源类型21961成功。原58程序与期望未因补件重录。首88374是探针原件平铺路径误写造成58 setup errors，未执行产品；首XML保留，不改写初次全绿。

原广12854误选整个外部数据包文件，包含未改动的CLI/RPC/管理场景；root纠正影响范围，核精确自有进程后SIGINT，正式99过/KeyboardInterrupt/exit2、1370.96s。完整XML保留，不能当完整旧基线通过。它不是观察超时后误重启；后续实际验收按候选的真实相关范围，不重跑无关全文件。

实际21761运行原候选159+补2+三个既有架构边界节点；11907实际类型与80384原生成新鲜度待终态，三视角实际代码复核同步进行，不把候选通过替代实际接受。所有源码、原/候选期望、XML、真实加载守卫和评审保存在树外 `architecture-analysis/coding-responsibility-goal-20261107/p4-legacy-source-catalog`。

现成Journal已有collect_duplicate_keys/require_unique_keys，后续可在明确的原故障合同下比较退出二次物理扫描，不能把它永久当领域政策或本轮悄删。另对当前Coding作结构普查：顶层dataclass类17474行、其它顶层类25459行、顶层函数52888行，包含各自函数体，不是纯声明或可迁移行数承诺；后续从完整普通函数场景查实际owner与现成能力，不能据大文件名直接搬家。完整P1–P4、15K/系统净减及未解决旧失败均未关闭。

### A34 实际终态补件

21761正式取得**164 passed、0 skip/failure/error、147.22s、exit0**；不是原/候选累计。组成60树外观察（原58+补2）、Legacy6、policy2、dependency6、Wheel IO75、data2、stream3、consume7、原边界3。11907四实际显式源mypy成功；80384原依赖生成check exit0。实际四源码及1911全帧、60期望SHA保持；三实际代码评审与三个终态补件无剩余本片阻断，实施owner `/root`以`code-acceptance.json`有界接受。

A34 Code−284/系统+121与累计Coding121529/系统638589不变。代码评审只关闭本片，原失败、原99中断宽运行、待用户图及完整Goal未完成事实不变；无提交/远程发布/新门禁。下一较大场景的原源码输入已固定：`bootstrap._create_agent_session`2196行及其nested程序，重点核真实Session/Package Product/Resource Catalog已有能力与政策边界；结构计数不是重复或可删预算，不采用待审KD008作为既成保证。


## A35：完整 Bootstrap 的三视角专项审计

已核实际`bootstrap._create_agent_session`2196行及原构造、Catalog、Plugin、Sandbox和deferred生命周期。三个独立审计均否决“整段搬进Harness”的推断：配置/构造、receipt转换、Catalog交接/refresh发布、owner publication/cleanup均已实际共享；剩余不是第二套中性引擎。精确源码与结论见[KD009 §13](key-designs/startup-session-assembly-convergence.md#13-a35完整-session-构造路径审计与下一候选边界)。

下一候选选Product-selected初投影→Session交接→refresh/restart拒绝的完整场景，优先保持Coding政策、原Package Product事实查询和原Catalog/Session生命周期；职责视角另提deferred子图作比较选项，成本未知意见已保留，不能虚称三方一致选择了新接口。Product projection382+wrapper24+refresh202=608方法跨度；legacy115作为受影响兼容对照，共723；只计三操作体为699。均不是可删预算。未提出/接受大Context、Source manager、Slot或新的Graph/恢复引擎。

静态closure/callee证据：initial/Product/refresh分别15/27/14个外部依赖，完整_create_session41；直接把它们塞Context会保留耦合。17原输入及1911生产指纹、公开声明现布局跨度9582行（非不变下界）、三个独立报告均保树外`p2-bootstrap-complete-scenario`。下一实现候选须补全原owner/API差异、全部替代成本与旧体退出，完成具体设计三视角后才能采用，不用本轮scout冒称API/实施已过审。

取消边界也已澄清：若deferred内部prepare自身取消，thread成功产物可能未交出；普通Slot.activate已有shield，close等待不cancel，尚无正常入口泄漏证据。本轮不改共同join、不加取消矩阵。Code公共FQN/own字段/旧pickle与持久Header/startup/owner标识合同保持，不复活已拒绝A16字段继承/alias路线。

本轮没有产品源改动，精简新增**0**，实际仍Coding**121529**、系统**638589**；不重复A34已过测试。原15K/系统净减、全部P1–P4及A33/KD008/KD011用户待评审工作件不变。实施owner `/root`接受的是已核Current事实与下一成本调查输入，不接受新接口、未成形架构或整个Goal完成。


## A36：Catalog plan/selection 的完整callee已归原Session Product

按A35输入实际构建并试算，不整体搬bootstrap：Code receipt配置包→原seed合并→惰性plan→default/custom声明解析→owner candidate投影→原grouping绑定的完整操作归原Session Product assembly；三原公开入口保typed薄绑定，真实source-policy/error/FQN/own字段与Code owner-policy/covers/编译root选择不变。原Core helper、Seed/validator、Host/PendingOnly和候选投影直接复用，无新Context/step引擎/DTO/authority。见[KD009 §14](key-designs/startup-session-assembly-convergence.md#14-a36catalog-package-plan-与-selection-的完整接缝)。

| 全成本范围 | A34 | A36 | 净变化 |
| --- | ---: | ---: | ---: |
| Code resource adapter | 725 | 445 | −280 |
| 原Session Product assembly | 1288 | 1638 | +350 |
| 全Coding | 121529 | **121249** | **−280** |
| 四生产根 | 638589 | **638659** | **+70** |

R1为Code−263/系统+87；独立职责评审指出两无消费者private包装，R2删定义及sole imports减17行成本，未为无合同符号造shim。系统+70是职责归位净增，非280行系统去重；1911源仅两旧源变，另1909逐SHA同A34，两实际源逐字等R2。累计Code减16506（12.0%），距15K106249；系统较634794起点仍增3865。

原finite观察保红绿历史：76654为37 setup errors（探针缺真实mount）；27672为12过/25探针失败（Mapping归一化及非canonical声明fixture）；只修探针，1183窄补25过/12deselected，原12JSON未重录；21677另补真实ProductSelection与supplied owner身份2过。39原期望分批排他固定，不冒首批/单批全绿；98561真实候选重放39过/36.94s/exit0，96328 R2两源类型过。

原5591的12业务为7过/5失败/139.45s，五项均为review Skill缺失assert。62126外置shadow为5过/7失败/53.28s，存在editable origin/host distribution提前拒绝，不能当等价原业务证据；未修改来源校验迁就shadow。按已接受两源设计进行可回退实际Root验证后，38921共54节点**49过/5失败/116.09s/exit1**：39旧对照与三原边界全过，同12业务状态和failure.message逐项完全同原7/5，没有新增失败，原两个来源敏感成功节点实际通过。五项旧失败继续保留，本批不称全绿。

47439两显式实际源silent/no-incremental类型成功，79819原依赖生成新鲜度exit0，两源Ruff/format过。三独立实际代码审查及终态补件核两源/1911帧/39原JSON与真实54结果，无本片新增阻断，实施owner `/root`在原失败基线范围内以`code-acceptance.json`有界接受。实际、R1/R2、原失败及shadow不等价记录保树外`p2-catalog-plan-convergence`，不回写旧报告。

本片不完成A35全部初投影/交接/refresh，也不销原Catalog10、Store/Session2及新核的五项原业务失败；不同范围不得相加后笼统改标签。下一步先核这五项当前资源发现合同与fixture，再继续剩余协调收敛；A33/KD008/KD011图仍待用户，完整Goal与15K/系统净减要求不变。无提交或远程发布、新gate/live/native/付费试验。

## A37：五项项目根夹具失败关闭，拒绝小收益装配候选

源码与直接观察确认，两个 fenced Product 测试未声明本地 context 根；测试运行目录的祖先 `AGENTS.md` 使 Loader 选择 `/home/dev/lsspace`，因而不发现 fixture 自身的 `skills/review`。同一实际Loader在写本地AGENTS前后根分别为祖先/workspace，树外探针 **1过/0.67s**。仅在原两处测试写本地指导文件后，四startup参数和disabled-base原节点 **5过/31 deselected/123.56s/exit0**；原105条assert全部不变，删除新增两Expr后整模块AST同原。

没有改变Product发现/安全/准入或原断言。1911生产源集合及逐SHA同A36，新增精简 **0**，实际仍Coding **121249**、系统 **638659**。Ruff check过；文件已有的format差异保留，非本次新增，不冒称format-check全绿。三视角对本地根夹具与有限验证独立核查；不将这批5过加回A36而改写旧49/5历史，原Catalog10与Store/Session2仍未关闭。

对A35最具体后续候选作完整dry-diff：合并两个共130行的capability准备块，保原非local状态和两种清理合同，计全局部函数/分支/返回/cast/调用后仅 **3531→3517，净减14行**。同格式比较仍−14；原全文件格式化的51行噪音不算收益。原40–60粗估被实物否定，候选不采用、未运行、不进入生产或Harness，不为此扩建探针与反复测试。少量receipt getter抽取也不升级下一专项。

具体合同及拒绝理由见[KD009 §15](key-designs/startup-session-assembly-convergence.md#15-a37五项资源夹具失败关闭与后续候选成本复核)。树外 `p2-catalog-root-and-refresh` 与 `p2-product-capability-state` 分别保存fixture修正/观察/三视角和完整未采用候选。608行混合池不再被当作大块可删预算；下一选题必须以未完成的完整业务簇和原owner替代证据推进。Goal仍active且未完成，不降低15K或系统严格净减要求；未提交/发布或新增CI门禁。

## A38：拒绝完整延迟子图的高成本泛化形状

对A35剩余线索构建了完整树外原型：`CodingDeferredLspGeneration` 的prepare/publish/dispose和失败保留进入原Session/plugin_lifecycle私有mixin，Code保十九own字段、FQN和具体LSP准入/消费/政策；原Slot、Component、Graph、owner-generation及assembly权威继续使用，没有新增状态副本。Code原文件331→167，减少164；接收层306，**系统反增142**，并未消除第二份生命周期程序。

三个独立设计视角均建议拒绝当前形状，实施owner `/root` 采纳。已有原语迁前本已共享，新增Assembly Protocol、重复状态注解、政策/诊断表与三个hook缺少必要性和更小完整替代依据。候选不接入、不运行、不作代码接受；不为它增建测试矩阵，不把静态“未见反例”写成兼容通过。一次性Tool owner绑定也不是纯值回调，不可提前。详见[KD009 §16](key-designs/startup-session-assembly-convergence.md#16-a38完整延迟-component-子图候选未采用)。

生产1911源逐SHA仍同A36，实际Coding **121249**、系统 **638659**，新增精简 **0**；十九原字段AST和实际Code字节同原。树外 `p2-deferred-component-generation`保完整原型/成本/三视角/拒绝决定。必要的职责迁移可以有透明接受的成本；本轮拒绝的是未经需求驱动的泛化，非追加“每片必须净减”或“至少两个消费者”的规则。下一选题不重复单协调体mixin搬迁与小helper轮转。A33/KD008/KD011用户待审、全P1–P4、15K及系统净减目标不变；无提交/远程发布/新门禁。

## A39：转入完整Product协调的接口闭包，重要方向待用户

核实际payload修复的完整/空/未标记/registered路径：原RepairJournal、物理校验/删除及Supervisor已复用，尚存的是不同Product静默、GC、claim/settlement与证据重查合同，不能整段塞进Worker。对全Coding四十四处单一FD作用域另做了完整二十三源静态候选：Code−46、接收+20、系统−26；收益不足以支持该触达范围与共享原语行为变更，未采用、未运行、未接入。此前保守私有函数名称筛选也没有给出可直接删除池，不能据此推断全仓无重复。

后续转向A33的完整Package Product协调。实际十六原源仍逐SHA同A33、4803行；沿具名retirement依赖新增四个不同模块后，现二十源6160行，只作输入，不当删除预算。已逐源列出read semantic与prepare publication的不同GC guard、先行stage读取、共同事实顺序、公开值构造/return位置，以及partial/crash/unlaunched/complete证明分支。见[KD010 §16](key-designs/windows-worker-semantic-convergence.md#16-a39完整协调接口的当前源码输入尚未接受实施)，详细source frame/callee/接口输入保树外`p1-windows-product-coordination-r3`。

R3仍缺二十源外的物理证明闭包、逐入口退出/接收清单、完整替代成本和专项评审；不把它写成已就绪接口或已接入能力。按用户“系统环境图等重要工作件需要我评审”的要求，已提交A33职责方向供用户评审，尚无接受；这只确认图示方向，不能自动授权未完成接口实施。生产仍Coding **121249**、系统 **638659**，本轮新增减量 **0**，未新增测试/门禁或远程发布。整个Goal保持active，原15K/系统净减与其它波次范围不变。


## A40：原Worker事实owner接管crash整链判据，完成代码三视角

完整Product协调源码审查识别了普通inventory与crash完成证明的Job观察异常差异：前者OSError
为unknown，后者经retirement转原恢复失败并保cause。已在[KD010 §17](key-designs/windows-worker-semantic-convergence.md#17-a40恢复证明合同澄清与纯历史判据实际归位)澄清，
不把三份静态审查当成完整接口/图或运行验证。A33方向仍待用户。

独立必要前置已实际接入：完整纯crash历史判定和唯一两表归原Worker.history，Code保原typed
薄入口、两mode及DTO。Code309→246（−63），原Worker420→494（+74），系统+11；
1911生产源仅这两源变化，另1909逐SHA同A36。全Coding **121186**，累计−16569（12.03%）；
系统 **638670**，较起点+3876；距15K **106186**。本片是迁移成本，不称系统去重。

原实际入口排他捕获52组观察（1过/3.31s）；真实新owner114项通过/11.19s，无fail/error/skip。
组成1个52观察节点及113原业务，不重复累计；实际路径/SHA与Core函数52次调用见证保留。
两显式实际源mypy、Ruff check/format通过。三个独立设计及三个实际代码视角均无本片剩余
阻断，实施owner `/root` 仅有界接受纯事实两源，未接受A33图或完整Product协调。

证据保树外`p1-windows-native-history-predicate`；方法版本沿原clean master。A36旧49/5与A37
随后五项修正仍分开保历史；其余Catalog/Session欠账不由此关闭。未提交/远程发布/新增门禁，
15K、系统净减及全P1–P4范围保持。


## A41：十二公开历史路径的完整候选输入，未新增生产删量

按当前源码扩展A33输入为十二公开入口，涵盖source/settlement、semantic/preparation、
references、checkpoint读/发布、六base读/发布、persisted bases/cutover及cutover review。
固定各自guard、构造/return、早拒、独立复读、部分发布与原owner复用，不造共同steps框架。
新补件R2将public references误写writer，两个独立视角分别识别；R2.1精确改为read-snapshot
并区别internal helper的writer调用，三视角均复核关闭。ordinary/crash observer错误策略
差异也在设计输入层关闭；不冒称新实现。详见[KD010 §18](key-designs/windows-worker-semantic-convergence.md#18-a41完整历史协调的十二公开路径与源码引用范围)。

冻结引用库存47份Code源12831行、285选中顶层符号；101函数2215、61类3039、123赋值207，
合5461定义span。完整文件行不是删量（1322行canary只用两常量），已有共享类/薄适配不重迁。
脚本不穷举dynamic/module-attribute/callback/forward-ref；79external含stdlib，不能称物理
闭包已完成。另显式import消费者线索162处/53函数，同样不涵盖插件/字符串/动态访问，
不能据零计数删符号。旧20源帧不改，A40后新21源及47实际输入分别保存。

三视角无该有限用途的剩余阻断，实施owner仅接受R2.1为完整替代构建输入；下一件是具体
源码/签名/纯类型绑定及退出清单，计完格式/兼容/接收全成本后再审实施。A33重要图仍未获
用户接受。实际仍Coding **121186**、系统 **638670**，本轮新增生产减量 **0**；A40的−63/
系统+11不重复入账。已通过运行测试不重跑，未提交/发布/新增门禁，完整Goal保持active。


## A42：完整草稿通过静态检查后仍因适配放大被否决

已构建24源完整历史协调草稿，24显式外置源mypy/Ruff/format通过，但Code−460/接收+3084/
系统+2624；新Code绑定776、Product程序2301及结构contracts650，71旧函数转发壳771span。
原源同AST/Ruff归一仍系统+2614，主要不是格式噪音。三独立视角及实施owner拒绝该形状，
未接生产、不追加runtime矩阵。保留原Code身份/字段不要求逐helper/常量/类方法镜像为
84槽绑定；公开与保留写路径需要的壳和纯内部结点须分别处置，不能批删或一概保留。

根据实物改用opaque业务结果边界另作两源：两个persisted公开查询及cutover内读接缝直接
用原Product/ResourcesIO，Code只纯decode/assemble/marker factory与原值类，没有字段镜像。
原marker import仍在raw读取前，原scope/独立复读原序；2显式外置源静态过，原Code类整AST
同。Code−42/Core+192/系统+150是构建成本，三视角仅认可继续构建完整替代，不将小范围
候选单独接入或计收益。具体机制、拒绝/边界决定及限制见[KD010 §19](key-designs/windows-worker-semantic-convergence.md#19-a42实物否决逐helper镜像转为业务结果边界)。

下一完整实物仍须接通publication/current-checkpoint/persisted/cutover，不能把原Code厚IO
callback藏成纯codec或豁免其余九路。两种草稿的源码/原像、全成本、静态结果与三报告均保
树外；24源原稿保冻结SHA，拒绝后不修改来伪称已通过。当前1911生产源逐SHA同A40，
实际仍Coding **121186**/系统 **638670**，本轮新增生产精简 **0**；原15K/系统净减、P1–P4
与A33图待用户保持，未提交/远程发布/加门禁。


## A43：四种原stage review记录读取复用Schema，实际净减80

A42完整协调程序仍未接入，原全部义务保持。四原reader的机械重复已在原Worker.history
复用Resources RecordSchema，Code保原公开类/42own字段/slots/校验/指纹/encoder及公开
签名。原类除from_bytes外全部原方法AST同。没有新IO、日志、authority或Harness根目录
模块，亦不经由待用户评审的A33协调图。机制/兼容与全成本见
[KD010 §20](key-designs/windows-worker-semantic-convergence.md#20-a43四类windows记录读取去重)。

首R2共享encoder被三视角因public getter序/次数及nullable变化拒绝；R3恢复原体后再审
进入有限接入。实际Code1720→1533（−187），Worker新107，系统−80（4行import空行非
算法收益）；Coding **120999**、系统 **638590**，累计Code−16756（12.16%），距15K仍
**105999**，系统仍比634794起点增**3796**。新增一生产文件，四旧源改，其余1907逐SHA同。

原784观察4节点与4子类节点先捕获；捕获无逐actor路径/SHA，不倒称已有。实际对照已核
真实五源路径/SHA与784次Core调用。首轮72过/4oracle夹具tuple/list表示失败保留，原九
文件64业务节点通过；修probe表示且原期望不改后，12兼容/子类/冷导入节点全过14.50s。
不说一次76最终全绿、不重复累计8节点；旧pickle/原bytes/cause/晚限额/签名/公开子类均
在有限原观察内。五实际源typing、项目Ruff/格式通过。三独立代码视角无本片剩余具体阻断，实施owner `/root` 阅读后作有界技术接受。

原像、各稿/静态失败、原期望、首轮XML/最终XML及三视角在树外
`p1-windows-review-wire-reuse`；未commit/push/新增门禁。完整P1–P4、15K/系统严格净减及
待用户的重要工作件保持，Goal继续active。


## A44：完整Worker生命周期树外候选，归并KD008，未安装

Code真实Canary从1322到候选854（−468），Worker完整生命周期/协议569，系统+101。原
Coordinator/Supervisor/Router/native等复用，原单实例/锁，Code保状态值/错误/公开签名与
binding准入；具体scope不能与旧更广域binder原型混同。设计/候选代码各三独立技术视角
无本片否决点，但正成本单片不接入，完整联合退出/费用仍待比较。

真实两actor加载路径/SHA及Core调用见证；45原节点分批通过（首42/3相对来源缺失保留，
只重查3项成功），另3公开ABI/旧Statuspickle/默认暗路与cold补证通过；不重复累计原42。
原期望独占从实际原像捕获，不改旧assert或扩平台/gate。受控叶子不推native/全部取消。

职责视角指出与既有KD008§2/3及§10.5直接重叠，Root已纠正初试制“其它待审图”的误判；
技术接受不能代用户图接受。候选及全部证据归[KD008 §15](key-designs/worker-product-runtime-convergence.md#15-a44同一attempt生命周期子候选归并既有kd008)，
不另立新架构方向；§10.2联合职责图仍需用户评审。原Prepared/普通Session/operator等
剩余机制不重标成领域代码，也不重开已验证观察。

本轮产品1912源逐SHA保持A43：Coding **120999**、系统 **638590**，新增生产精简 **0**。
尚未达到15K/系统净减；候选−468不入实绩。树外`p1-worker-session-lifecycle`保存源码/
原件/切点/两次XML/六报告/技术决定；没有commit/push或新的门禁，完整Goal继续active。

## 主线同步（2026-11-09）

按用户要求实际fetch origin/main，8ad6b6098→1665cff34，139路径有更新。控制lane的
main与本任务分支均快进，未推送或发布本地重构。合并前498条本地修改/新增路径保存
树外tar、逐源SHA与完整diff；只对两个重叠Code源建stash并保留其原引用。

hosted_session自动合并保留上游历史Session恢复提示及本地共用binding验证。唯一实质
冲突是appservice_adapter的上游模型列表修复与本地已下沉操作体：保留Code薄外观，
上游list_models整AST移至原AppHost Session control owner；事件projection失败的
fallback去重亦在共享owner处理。137条不重叠上游路径逐blob等远程，498条本地路径均
保留，Code facade整文件等原备份；只有hosted_session与Core有预期内容变动。

四原托管suite **28过/1原skip，42.06s**；三实际源Ruff及Core显式mypy通过。模型列表
的目录外当前值/超过256项仍保当前值/无agent.model时回退，三项本地补证**3过/2.99s**。
首夹具用了协议不允许的endpoint冒号，三项均被原stable-id拒绝；保留首源码/XML，只改
夹具为合法endpoint后通过，产品不变。具体结果及三视角复核留树外
`sync-main-20261109T010626Z`，不扩称GUI/native/付费或全仓验证。
职责/复用、运行/失败、数据/兼容三个独立实际代码视角均无此次同步的具体剩余阻断；
实施owner `/root` 已阅读并有界接受本次集成，不接受其它树外候选或完整Goal。

同步后实际Code **121016**、系统 **640022**（1927源）；相对同步前+17/+1432。
原Goal起点不改，当前差额不能全算本Goal收益/成本；上游交付和合并适配分别留证。
原15K/系统净减、P1–P4与待用户重要图保持。五种剩余记录reader仅有树外构建草稿，
尚未设计/代码评审或安装，不计入精简成果。

后续较大切片开始与交付前先查询main更新，存在更新即评估并及时并入，保留脏树和双方
实质修复。主线增量与本Goal迁移/去重分别记账，避免长期偏离后集中处理冲突。

## A45：五类剩余canonical reader复用原实现，系统净减44

五原记录（checkpoint/preparation/cutover/launch intent/retirement receipt）直接复用
既有Worker Base reader和Resources RecordSchema，删除原五套读取骨架；无新增文件、
IO、状态或权威。Code保原41自身字段、slots、签名、全部encoder和其它24原方法。
R1的slots零参super风险由独立数据视角指出，接入前R2用同一classmethod descriptor
别名保持真实cls；R1冻结保留。影响计划漏9非Windows族也已补为15原族。

实际五Code1804→1744（−60），Core92→108（+16），系统净−44；preparation自身+2
亦计入。不是大幅收敛，不把微小收益替代原完整业务簇。当前Coding **120956**，系统
**639978**（1927源），其它1921逐SHA同main同步后帧；原目标基线不重设。

旧5节点独占捕获653观察，原bytes/错误链/限额/子类/字段和pickle期望只读。实际一次
1040过/24.32s（1035原及5对照），每个observe核真实Core代码对象和实际cls；另冷进程
1节点核五类导入/读取通过4.13s，不当五次冷启动。15原族的14同名suite及DeletionLedger
原composite_ledger、旧wire/public-values均沿原入口验证。六实际源typing/Ruff/format
通过，未增加PR gate、平台或native/付费试验。

详见[KD010 §21](key-designs/windows-worker-semantic-convergence.md#21-a45其余五类canonical记录复用既有reader)。
三独立设计及实际代码视角均无本片剩余具体阻断，实施owner `/root` 已阅读并有界接受；
本片不接受A33/KD008/
KD011待用户方向、完整历史协调或整个Goal。树外`p1-canonical-worker-records`保存原像、
R1/R2、golden、各XML、全帧与报告，未commit/push。后续仍应处理完整职责簇，避免再
围绕记录小helper延伸；完整P1–P4、15K和系统净减义务保持。


## A46：C5 Resume parent完整交接归原owner

整簇attempt的依赖复核发现Code仍持C5登记/未知ack回读/封存及native恢复证明。没有把
完整程序作为phase callback回借；在原Coordinator新增四固定操作，复用其原state/CAS/
snapshot/enroll/seal/evaluate，Core默认中性错误，Product只配错误构造。所有135原Core
函数/方法AST不变，Code四字段/同RLock/原公开签名与具体Attempt/effect-owner准入保留。

Code281→175（−106），Core3152→3307（+155），系统**+49**。这是完整职责归位成本，
不称系统净减。当前Coding **120850**、系统 **640027**，1927源仅两源变、其余1925逐
SHA同A45。原Goal起点/15K/系统净减与P1–P4不改；整簇其余IO/Graph/Host仍未收尾。

原124观察先在两个节点独占冻结，含cause/context/suppress与primitive顺序。实际
**97过/8原host-runtime skip，24.16s**（93原与4外置），四真实Core code/self及两源
路径/SHA见证，ABI另核签名/四字段/同锁/owner拒换/Mapping身份，1节点验证三个Core
默认中性错误。原两组捕获2过与补ABI捕获1过不累加；补ABI首误用sealed做enroll被原
正确拒绝，只修fixture后捕获，源/失败XML保留。8原skip即7候选Wheel参数与1Windows
C5重开，不冒称两个pending Host集成/native运行通过。两实际源typing/Ruff/格式通过。

三个独立设计及实码视角无本片剩余具体阻断，实施owner `/root` 已读并有界接受。
详见[KD008 §16](key-designs/worker-product-runtime-convergence.md#16-a46c5-resume-parent交接归原authority)；
仅在原Code→C5连接内闭合前置，不接受KD008/A33/KD011待用户图或整个Goal。源码/
两稿/旧golden/各XML/全帧/报告保树外`p1-worker-resume-handoff`，未commit/push/加门禁。
较大切片前已重新fetch，origin/main仍1665cff34，未出现新合并义务。


## 主线再次同步与原检查清单修正（2026-11-09）

按用户要求fetch并将main及任务分支从1665cff34快进到38d87db31；60个上游路径中5个
重叠文件自动合并，504本地路径先完整备份，其余499路径逐SHA不变。当前Coding121128、
系统640974/1932源；+278/+947为上游增长，非本Goal新增迁移/精简。完整证据保存树外
`sync-main-20261109T024051Z`，原Goal起点与目标不变。

首轮原检查69过/2原host skip/2失败/17初始化错误。两失败精确断言及6个额外消费者
在迁前备份已存在：C50漏五已接受的Windows Worker reader入口，G11漏已接受的原
AppHost Session control owner；只补这6条literal路径，仍完整扫描并严格集合相等，
未减断言、增加门禁或改变生产边界。仅重查两原失败节点，**2过/24.23s**，不重复运行
原69过节点。17项初始化失败因所需磁盘测试目录的工作区祖先为0775而被原Managed
storage拒绝；保留原权限合同和运行目录，不修改共享祖先权限或假报已验证。

## A47：载荷完整准备候选延期，未安装

原Storage的物理写入/marker/debt/repair已被复用，剩余Linux计划、物化、启动绑定和
后续currentness查证仍在Code。四源完整候选让Code−217/Core+326/系统+109，未证明
该配置面值得采用，不能为减Coding目录数字独立接入。新查询/GC/Supervisor协调也
落入KD008待用户重要职责方向；本轮没有把单一Storage实例等同方向已接受。
R1漏`replace`导入由mypy及独立评审发现，R2补导入后四源类型通过；保留两稿和失败，
没有候选运行测试或实际代码接受。下一稿须按联合Worker准备职责收敛，物理Storage
继续保其原职责，不另造Context/阶段表。详见[KD008 §17](key-designs/worker-product-runtime-convergence.md#17-a47载荷准备候选不独立接入)。
本轮生产源码逐SHA同主线同步帧，新增生产精简0；不重测已证明的原观察、不把候选计收益。


A47收尾：三独立设计视角与Root一致决定延期，不安装；三个实际代码视角仅有界接受
上述六清单项维护，Root已读并接受。文档9项及所改工作件链接检查通过，原1932生产
源逐SHA不变。没有新生产收益、候选运行/平台保证或待用户图接受。


## A48：完整本地应用寿命归原AppHost，有限接受

Code保原公开类/Launch/constructor、产品根与attempt政策，完整startup/adopt/activate/
run/fence/local-first close/未交接清理/重试归原AppHost local私有实现层，实际仍同一
command实例/原字段与两Task。直接复用原LocalStartup、同一phase/wait及原部署owner，
不新增controller/日志/资源镜像。Code−105/Core+201/系统+96含所有协议/声明/薄方法及
28原AST格式行，诚实作为迁移成本。当前Code**121023**、系统**641070**（1932源），
其余1930源逐SHA同A47主线同步帧；15K/系统严格净减及完整P1–P4均未达。

首轮60过/4失败保留：59原业务通过，1个G17 picker业务失败；外置旧A19观察1过3失。
我遗漏主线Managed从False改True，旧golden不能当当前基准。原JSON/失败XML不改，
临时恢复迁前两源+同Managed SHA，独占捕获新4观察：4过与同G17失败/46.89s。恢复
exact R2后4新原点对照4过/12.32s，真实Core code/self/path/SHA见证有效；不把profile
resume计数当独立操作，不累加旧取消观察或原点捕获为新增业务通过，59已过不重跑。
G17根因仍待查，现有证据只说明本片两源迁移不是新引入因素，不归咎环境或宣称修复。
17原managed权限setup限制亦未销账，无新timeout/权限/选择器或native矩阵。

三设计视角与实际代码视角均有界接受，Root已读终态及全部报告；R1 phase签名type
冲突及R2关闭均保存，三源mypy/实际Ruff通过。旧G16单源大小bound按明确接收+201
改380→581，保全模块其它AST与边界检查；这是旧条件scope reduction，非新增/扩展
PR gate。对应原架构检查19过/53.39s，首大小失败XML保留。详见[AppHost交付](../apphost/local-startup-convergence.md#a48完整外层应用寿命归原apphost2026-11-09)。

全部源/旧新原点/三次业务XML/两架构XML/三视角及成本在树外`p3-local-application-lifetime`。
较大切片前和收尾前均fetch，main仍38d87db31；未commit/push，不接受其它待用户图。
下一步先查清已复现的G17恢复/交互/关闭链失败，再沿同链原owner收敛，不重复旧观察或
以这105行替代整个Goal。


## A49：恢复诊断与完整批停owner归位

原G17 picker恢复/输入/响应/历史重附着/关闭节点，未改产品与原断言/30秒响应及120秒
watchdog，观测1过37.57秒、无观测原节点1过37.93秒。复用原边界trace，确认execution
port存在且已受理，3秒在原Writer历史native读取，12秒已推进至原Capability graph
binding。两scope进入到返回约18.24/12.29秒；无历史失败当次等待栈，不能归咎环境/
漏端口或宣布死锁修复，不继续盲重跑或放宽超时。完整证据树外`p3-g17-resume-diagnosis`。

P4三独立预审一致否决整搬CLI；职责视角优先close，另两视角优先批停。Root选择完整
冻结快照stop→逐项呈现→原owner清债，不触close输出/登记屏障。经具体R1三设计视角
无静态阻断后记录内部接受，原stopper补私有批机制，原Code StopAll真实类保显式构造/
结果呈现，同一self/entries/tasks。直接复用原单项StopOperation/Journal/paths/spawn/
native receipt；原单项整class AST同、五清债方法除私有Entry归位外AST同，不新增
registry/队列/日志/框架或反向Code依赖。固定同步报告hook保原效果/异常词法点，不叫pure。

实际Code125→34（−91），Core180→291（+111），系统**+20**全部计入，不称净删91。
当前Coding **120932**、系统**641090**（1932源），另1930源逐SHA同A48；累计减16823
（12.21%），距15K105932，系统仍增6296。全P1–P4与最终两数量条件未达。

原fixture只迁三lookup，37assert全同。首28节点为8原过/8原失败/11setup错误/1外置
对照失败；17原失败直接原parent校验拒绝，另2CLI映射遮蔽失败以精确迁前两源+fixture
复现同失败（2.39秒）。/home/dev/lsspace0775不改，权限/timeout/selector不放宽。
19项仍未绿、此前17限制未销账，不简单相加；两CLI失败完整内因未独立证明。首对照漏旧Journal替身、次无实例输入
revision0违反原None合同，两次失败保留；修正后同原leaf+合法输入的六比较1节点过
0.82秒，四report异常含原context、真实Core路径/SHA/同self/entry见证有效。7原架构过
29.10秒，Ruff、两源影子mypy及独立冷导入过，未增CI/gate/平台；8已过节点不重跑。

具体职责/兼容与接受范围见[专项](../apphost/managed-stop-batch-convergence.md)，源码/
三预审、三设计与实码评审、原失败及所有XML/计量保存树外`p4-managed-command`。
本轮fetch后origin/main与HEAD均38d87db31，无新合并差异；无commit/push。仅本片有限
接受，不把受控替身结果扩展为native、完整托管或Goal通过；Worker联合方向等重要
工作件仍待用户。下一步推进更大整簇，不继续围绕本批次增加helper/配置框架。

A49终态补记：三实际代码视角均无本片具体迁移阻断，Root阅读三全文后有界接受exactR1；
不接受全部原19路径/native/完整异常链或Goal。原调查池pre-data的1394算术笔误保留旧报告，
新实码报告勘误为三源1194、含lmux四源1310，不计为删量。源码及测试原/新实物与
所有失败/接受记录树外归档，重要职责图待用户状态保持。


## A50：完整双 source 准备对照，拒绝再次叠加helper

核base与capability两条完整managed source准备及原Authority/Materializer/PM/Session
callee。确认真实相似步骤，但6种try/reconcile/disabled/catch/lease custody/失败回收
合同不同；三独立预审均不认为已有一个完整API可直接替换410行，更不能统一失败事务。
未完成的source-holder R1草稿保树外不继续；R2为完整两Code替代+新Core，保原资源先
交接再校验，Code−78/接收+80/系统+2。三独立具体处分与Root一致不独立接入：只给
原已共享leaf叠3个小接缝，厚装配没有退出；不是追加每片净减门槛，不压行或补测试
制造通过。细节见[KD009 §17](key-designs/startup-session-assembly-convergence.md#17-a50双-managed-plugin-source-的-helper-候选不接入)。

实际1932生产源全SHA同A49，Code **120932**/系统**641090**，本轮新增生产精简**0**。
未执行Product/pytest，未安装新Core；仅候选Ruff/解析及静态处置，无类型/运行等价接受。
原两源/两种草稿及完整R2/成本/六独立报告/拒绝记录在树外`p2-assembly-existing-reuse`；
结构比较仅导航，不能据其无高相似度命中推断没有语义重复或15K不可达。完整P1–P4、
15K与全系统净减义务保持；待用户Worker等重要图状态不改变，也不借此重开A16别名。
下一步按完整owner程序而非本池helper比较，不把当前78候选减量算成果或缩减Goal。


## A51：完整插件准备试装与采用取舍完成，恢复原生产源

上轮状态复述属no-progress；本轮完成原点捕获/真实候选试装/独立三视角复核，证据
改变后续动作：不再推进该双程序当前形状。区别A50，R3.1完整迁走两段source/lease/
失败custody，但真实共同执行仍主要三seam；Code−201/接收+403/系统+202，同格式
+208与旧格式−6单列，所有类型、错误factory与finish/failed效果适配已计。

旧期望x模式独占保存，未按候选重生；原/候选各1pytest节点内37受控场景通过，
原XML3.249秒、候选XML3.254秒（回收3.31秒）。核真实Core路径/SHA及实际执行
两个入口/同原lifecycle/materializer，group lease必须先入map的断言补强不改观察。
仅证明受控叶子下有限顺序/错误/持有/重试；不证明真实存储、native、公开完整
assembly或原业务套件。三设计意见有分歧已保留；三实际源码视角最终均建议暂缓，
Root读全文后接受该处分，不将兼容通过当架构收益，不扩矩阵/门禁。

试装已结束，两Code精确恢复、新Core移除；1932生产源逐SHA与试装前一致：Code
**120932**/系统**641090**，本轮新增精简**0**，累计Code−16823、系统+6296。
全部证据/候选/切点树外`p2-managed-plugin-programs`，自建类型镜像/缓存已清理。
方法仍clean local master0f9bd3ff，main本轮fetch后仍38d87db31，无需合并；无commit/
push。详见[KD009 §18](key-designs/startup-session-assembly-convergence.md#18-a51完整双程序试装通过有限对照正式采用暂缓)。

完整P1–P4、Code≤15K与全系统净减仍未达，待用户重要图未变。下一选题必须有
完整调用闭包与原owner具体复用证据；源码AST精确/结构克隆扫描仅导航，不据命中少
推断没有语义重复，也不把几十行相似叶子代替整簇。


## A52：完整 Worker 下一路径审计与联合交接合同输入

上轮A51为progress（完整试装与采用处分改变后续动作），不重复其探针。此轮
静态重新核429Code源：未引用私有定义7个/22行，残余16类codec615旧行，多有版本/
ID重建/嵌套准入政策；这些与精确/形状扫描均不能当大删预算或目标不可达证明。

回到Worker完整链，经三独立职责/运行/数据审计并由Root读全文，确定下一单个
联合候选为ordinary两pending→Provider/Prepared→原Session Graph→C5/Resume commit
→abort/dispose/release/debt。四直接源1699是混合输入，真实厚callee须全计；不再
轮转小helper、不独立采用R4+114/A44+101/A47子项，也不复证旧A44。已固定完整
交接表、同一release/facet/六own字段、两个固定平台清理、原Graph消费与全成本
要求；详见[KD008 §18](key-designs/worker-product-runtime-convergence.md#18-a52下一联合闭包收敛到普通-session-worker)。

三审计确认原Supervisor/C5/Graph不能整体替代生产端，Prepared协议不是实现，
in-process ComponentHost状态不同。compile/prepare/query重验跨等待/授权窗口；
Canary先C5后domain，普通Graph可见后才C5。Windows只有stack成功后结清，失败
unknown debt；Linux finally仍尝试原证明。不能按同名方法/字段合并这些合同。

R5目前仅合同输入，无完整候选源、接口接受或净删承诺；三视角审计不是R5设计/
代码接受。生产1932源全SHA同A51收尾帧：Code120932/系统641090，本轮新精简0。
无pytest/Product执行，原权限/native/业务未绿欠账不变；无commit/push。方法clean
master0f9bd3ff、已获取main仍38d87db31。全部原像/报告/Root决定在树外
`a52-scope-and-reuse-audit`。下一步完成一份外置联合替代与成本，原KD008重要用户
方向未接受，不能安装；不另造卡，不缩减15K/系统净减/P1–P4。


## A53：完整R5联合源码与三视角设计评审完成，当前形状拒绝

上轮A52完成真实callee/路径审计与交接合同输入，属progress；本轮实际生成四个
直接输入的完整七源替代，非又一轮无源码计划。Worker两固定prepare/release与
共用后段、Session Prepared生产机制、Code五产品适配器全部有可解析实物；原
Session消费不动，两public输入函数AST同，session inputs文件343行内容逐字同
原。14字段/签名结构检查及R2七源mypy/Ruff/parse通过；R1的6类型错误和Windows
局部identity遮蔽保留，未执行/安装，R2修正不称运行通过。

全部计账Code−346（入口旧体−664、新适配+318），接收+829（Session210/Worker619），
系统+483，同formatter+476；十retained callee3844行未迁，不计候选减量为成果。
三独立设计视角已审，Root读全文后拒绝当前形状：新增async后段在clock抛
StopIteration且release失败时改变notes/cause，是具体未关闭异常阻断；另Worker
经Code ProviderPolicy回Session的反跳及厚IO回借使接口放大。不是仅traceback/
没有测试或单片必须净减，不扩兼容/native矩阵来换采用。

下一稿改Session上层驱动Worker fixed native prepare、成功原资源custody交接再
生产Prepared/Graph；同步物理IO退回原PayloadStorage/Resources/Journal，保异常
捕获层、两平台不同清债及同一release。当前只有责任修订输入，无新源码/接受/
删量预期；详见[KD008 §19](key-designs/worker-product-runtime-convergence.md#19-a53完整-ordinary-联合源码已构建r5-r2不采用)。

实际1932生产源全SHA同A52：Coding120932/系统641090，本轮生产精简0。源码/
日志/成本/三报告/Root否决与新稿输入树外`p1-ordinary-worker-joint-r5`；自建类型
镜像/缓存已清理，无Product/pytest执行、无commit/push。本轮fetch后main仍
38d87db31；方法clean local master0f9bd3ff。完整P1–P4/15K/系统净减与原重要图待
用户状态保持，不造新审批卡，不将设计评审写成安装验收。


## A54：Session-led联合方案在制，载荷依赖已形成源码

A53完整原型与三视角发现属progress；本轮沿其责任修订继续构建，不重开R2试装。
已复用A47原件生成四份载荷依赖完整替代：POSIX计划/物化/请求协调在Worker payload
协调层，继续借原PayloadStorage；Windows stage创建/写入/marker/flush/capture/关闭
归原StageIO。Code仍保产品准入/GC/事实与真DTO；完成回调有效果，不称pure。未
修改公开类完整AST和函数签名，31静态断言通过；未改区域原文/注释保留，不以
AST重写丢注释算收益。四源Ruff/compile/镜像mypy通过，无Product/pytest或三视角
接受，不能称已关闭R2异常差异。

仅该依赖Code−287/Core+531/系统+244，未独立采用，也不等于完整R3成本。Session
上层→Worker native准备/原资源交接/Prepared生产与intent/provisioning等机械体退出
仍在同一联合候选范围，尚未构建完成。树外`p1-session-led-worker-r3`保原件/源/
静态日志/全成本与在制交接说明；仅本轮自建类型镜像/缓存已清理。

实际1932生产源全SHA同A53，Coding120932/系统641090，本轮落地减量0。Goal原
P1–P4、≤15000与系统净减保持，原重要用户方向待评审状态未变；无commit/push。


## A55：新成本准则生效，Session-led联合源码通过三视角有限复核

上一Goal轮仅核实状态，属no progress；本轮已完成11源联合候选、45公开结构检查
和11显式源类型/Ruff/格式，三原独立视角均已完成源码复核。Worker→Code→Session
往返真实退出；原R2 StopIteration+cleanup notes/cause反例经6个最小控制流观察
关闭，不冒称Product/native或完整取消行为证明。

首评成本Code−555/接收+1450/系统+895，同formatter+888。R3.1另副本修订过宽
payload权限：只列current_witness及四个读取方法，不继承未用C5写口；效果回调和
Windows live stage寿命明确，业务函数去docstring AST不变，另外9源SHA同。最窄
1改动类型源与11源其它静态检查通过。新成本Code−555/接收+1459/系统+904，不
计未安装候选为生产成果；pending重要方向与完整厚callee分界仍未接受。

用户本轮明确允许符合架构/职责/内聚/优先复用准则的必要、适度系统增量，已同步
Goal、KD008及三reviewer，系统严格净减不再为硬完成条件。Coding≤15K/完整P1–P4
与兼容不变；不追认旧拒绝，不凭小比例全局行数证明适度，不把迁移记去重。

下一闭合边界为intent/provisioning/evidence中的原Product选择/退休政策与真实
物理/事实联接。补核原Resources writer已完整stage/flush/rename/readback，直接
复用，不重建发布后端；原Core provisioning CAS也不重做。详见[KD008 §20](key-designs/worker-product-runtime-convergence.md#20-a55session-led联合源码异常反例关闭与新成本准则)
和[三视角记录](key-designs/worker-product-runtime-convergence-review.md#a55session-led源码三视角与窄权限修订)。

实际1932生产源全SHA同A54，Coding120932/系统641090，当前落地精简0；原基线
137755/634794未重置，Code累计−16823，距15K105932，系统相对+6296如实列账。
树外p1-session-led-worker-r3保完整源/成本/类型/三报告和局部对照；无commit/push。


## A56：Windows Product三固定程序已有完整源码与独立复核

上轮A55已形成源码/异常反例修正并更新用户成本准则，属progress。本轮在同一
联合原型加三Code/一Product内部源：完整Intent read/inspect/commit、同对象
provisioning load/CAS、cleanup外层采集归原Package Product，复用原Resources
回执IO与原Worker Native/C5/Receipt Journal。Core返回三事实而Code构造原
Review，去掉初稿不必要DTO factory；初稿2类型错误和构建未完成输出留历史。

后继15源mypy/Ruff/format/parse及83结构检查过，三独立职责/运行/数据视角均
未见这四源具体阻断，认可完整Intent与置备接管可继续；cleanup还回借Code的
orphan/inventory查询，未假称所有后端退出。8个受控提取类/方法观察补证新base
同self/资源/参数/顺序及政策拒绝/CAS false，不执行Product/真实政策/物理/native。

本增量Code−65/接收+318/系统+253；联合候选−620/+1777/系统+1157，全部配置/
协议/兼容薄转发计入。用户已允许符合职责/优先复用的必要适度增量，故不单因
总量正增否决；也不将其称去重或已安装成果。详见[KD008 §21](key-designs/worker-product-runtime-convergence.md#21-a56windows-product固定程序与完整orphan查询的下一边界)
与[三视角记录](key-designs/worker-product-runtime-convergence-review.md#a56windows-product固定程序的三视角增量评审)。

实际1932源全SHA同A55，Coding120932/系统641090，落地减量0，完整15K/P1–P4未完。
下一完整接缝已按实际源码固定orphan capture→inventory→原receipt/Worker projection
与真实payload目录取得，继续原owner复用、不另造collector层。原重要联合方向
评审卡已补本轮实物，不能把内部评审当用户接受。树外
p1-windows-worker-product-custody保源码/原件/成本/探针/评审；无commit/push。

## A56接通与主线同步：联合方向已接受，15源实际交付到本地

用户实际答复“接受职责方向，继续接通与验证”，对应原KD008评审卡A56；Session
负责Graph/Prepared，Worker负责native attempt，Package Product负责原GC/currentness
固定协调，Coding保政策/选择及真实公开值。Resources/Journal/C5/Hosting保持原权威。
据此安装完整15源并删旧厚程序，Worker→Code→Session往返退出；不因方向接受
追认A44等旧候选、A33完整历史/KD011图、所有未来接口或完整Goal。

先备份511个改动路径并保留原stash，在任务分支合入远程main `cfbe1286f`。仅一个
appservice_adapter冲突：保Coding原薄入口，把上游list_models/select_model的
thinking_level支持合入原AppHost共同Session control；原数据/错误合同不变。合并
相关29过/1原Windows skip，G11原8项过，2显式源类型通过，窄三视角无阻断。
控制main lane有无关脏改动，未改动；无commit/push。原index为空，宽泛restore被
自动审核拒绝后，以备份/逐路径证明改用257个精确路径恢复index，未丢工作树内容。

| 同口径实际计量 | Coding | 系统 | 生产源 |
| --- | ---: | ---: | ---: |
| A55/A56候选阶段（历史） | 120932 | 641090 | 1932 |
| 本次主线同步后、接通前 | 121122 | 642259 | 1943 |
| 15源接通与项目导入排序后 | **120493** | **643406** | **1948** |

主线+190/+1169不计本片成本。本片机制迁移Code−620/接收+1777/系统+1157；另
Code−9/接收−1为导入空行，最终−629/+1776/+1147。没有把迁移称去重或性能收益；
接收增量来自固定两平台准备、Session交接、窄协议/真实适配及Product逻辑，继续
借原资源/事实owner，不新增执行器、writer、任务或恢复状态。完整基线仍为
137755/634794，Code累计−17262（12.53%）、距15K105493，系统相对+8612。

迁前原4文件99项过；安装后同99过。新增5项以真实Session producer和原Worker
native acquisition验证同Task/发布后commit/单次释放、describe取消、StopIteration
cause及获取未返回时不双清理。最终实际import排序源码同99+5为104过（6.97秒），
不与之前重复批次累计覆盖。接收/架构原26项25过/1个C54消费者Map过时失败，
仅维护15条具名import集合（6新key中5为旧漏登），全模块其它AST/严格断言不变；
失败同节点1过（18.92秒），不称原26批次全绿。没有扩CI/平台/付费测试。

实际15源Ruff/格式与mypy通过，最终mypy进程64249已正式exit0。三独立职责/运行/
数据代码评审无本片剩余已识别阻断，Root作有界技术接受；评审在mypy回收前保留
pending的文字按其观察时点保存，不改写历史。证据树外
`p1-windows-worker-product-custody/final-code-acceptance.json`，含源码SHA/终态/
XML/计量/原件/三报告。原生Windows、真实物理故障或断电、完整Product准入图、
全部取消交错、旧pickle/运行hints等未验证，不外推全平台/全Goal完成。

下一完整接缝是仍在Coding的orphan runtime/inventory及payload物理目录查询；
原Worker recovery projector和Receipt Journal已共享，不能再造一套。保留orphan
直接Hosting错误传播与inventory未知结果转换的差异。其它P1–P4和≤15000仍未完；
最新允许必要适度系统增量准则有效。[当前owner map](current-owner-map.md#ordinary-worker-preparation-and-windows-attempt-custody)
已同步实际归属，候选与历史记录不取代当前事实。


## A57：完整查询取得归位与两reader的真实复用

上一轮A56实际15源接通/检查/职责地图与存档改变权威状态，属progress。本轮沿
用户已接受KD008方向推进完整orphan/inventory链，三视角具体设计无阻断后接通
七实际源。Product接GC/currentness下联接和退休root读取，原StageIO接payload
物理枚举；原Worker projector、ReceiptJournal、Resources IO与Hosting继续复用。
原native与payload的GC借根取得完全同构，两实际消费者复用同一Product程序，
native物理IO仍用既有Worker inspector，未另加collector/记录/状态或生产文件。

Code保真实公开类自身字段/原方法/签名、产品/平台准入、名称/错误/parser绑定及
repair政策。60结构检查覆盖未改原定义全文AST与签名；不把这等同所有public ABI。
Orphan原native OSError继续传播，offline observer仍可转unknown；payload root
OSError→CodeError cause与retirement直接传播分立；stage不因迁移新增ACL/属性/
nlink/type要求，record构造仍在FD存活时，body+close双错合同保持。

迁前原120项过；初六源同120过。发现第七源共用reader后最终原120+新增25为
145过（15.72秒），7源Ruff/格式/mypy正式exit0。首批19新项过/1 C54 Map缺项失败
保历史，只有一个具名消费者key新增，原全模块其它AST/严格扫描断言相同；同
失败节点1过（18.95秒）。没有新增平台、路由、门禁或目录豁免。

实际代码三视角另发现测试范围问题：11参数探针使用POSIX真实目录FD，原未标
平台。仅此test加non-posix skip，另14受控流程场景不skip；去该decorator与doc
后全测试AST相同，原参数/断言/body不变。25项窄补验过（3.38秒），不与145相加。
此修正不证明Windows native；ACL/stream叶受控、Product准入替身、全部取消/
断电/任意反射与跨安装ABI/性能仍不外推。真实源码三视角结论及最终有界接受见
[KD008评审](key-designs/worker-product-runtime-convergence-review.md#a57实际查询程序与测试范围修订的三视角)。

本片全成本Code−100/接收+255/系统+155；实际Coding120393、系统643561（1948源），
累计Code−17362（12.60%）、距15K105393，系统相对原起点+8767。含所有窄Protocol/
factory/错误配置/薄适配；职责迁移不称净去重，已共享投影/IO没有重写。整个
P1–P4/Code≤15000尚未完成，不将全部Windows查询或Code称薄。树外
`p1-windows-worker-query-convergence`保原件/设计与代码评审/源码指纹/XML/终态。
本批未commit/push，任务main切点仍cfbe1286f，控制lane其它工作不动。


## A58：恢复首输入完整程序归原Transcript及前序依赖环关闭

上一轮A57实际查询迁移、代码接受、记录和存档属progress。本轮核对完整Session
构造，沿原A35审计拒绝整搬2196行及大Context，转向一个完整恢复输入操作。
11原件/20方法跨度697已冻结，具体设计三视角补ordinary policy时点和逻辑只读
合同B。Code保V1V2/namespace/hash、Plan/source/owner/composition政策、neutral
分类及8行publication政策；Core只借原逻辑身份，历史成功不授当前执行/重试权。

完整R3两源候选经三视角可逆接通接受后实际安装；同一SessionManager/原pending/
lock/committer/Artifact路径，无第二writer/controller/日志或schema。十个私有
同值默认单份归profile定义，真实Code数据类ownfields/slots不动。直接原sync/
async projectors，没新增协程包装；metadata外锁、prepared前后unknown条件、
同Task/窄catch/guard对象身份与敏感前缀快路按原点保持。

原八文件非live168过（229.99秒）。实际首轮164过/4失败（256.46秒），均因原
Code模块`ProductTranscriptSession`导入符号被Ruff删除，guard场景未执行即报错。
恢复同一真实Core类显式reexport，不是DTO别名或新实现；四个原失败节点补验
全过，业务AST等候选。初3源码视角未预认所有私有globals，实际证实的旧消费者
接缝据实恢复。原168分批闭合，原失败材料不改写，也不重复已过164。

原四架构节点3过/1DAG失败，发现本Goal前序Worker准备引入上层manifest类型边，
此前未覆盖全局DAG。Worker实际不读manifest，仅原样转给store，改opaqueSelectedT
并移除上层导入；全部运行函数体AST相同，无Any/转换/新类型gate。原算法只读
对照迁前package_product↔worker SCC、修后无环。临时adoption OR草稿未留产品，
架构测试整模块最终逐字恢复原件；没有以放宽规则隐藏问题。

窄复验11过（105.07秒）：4原失败+原Worker5+原DAG与原采用2；不是给168另加11
覆盖。最终6显式源mypy exit0，3源Ruff/format过，实际加载见证20方法指向Core、
Code类/原pending/projectors同对象但未建writer，分别说明其有限意义。三个独立
实际代码视角均无本片剩余已识别职责/运行/数据阻断，Root已读三全文、逐源与
同nodeXML核验后作有界接受；不是完整P2或整个Goal完成。

最终三生产源相对原点Code−620/接收+888/系统+268，含profile890、Worker去边−2及
Code兼容导入/格式；其它1946生产源逐SHA同原点。候选−622/+890与临时−623不能
当最终实绩。当前119773/643829（1949源），Code累计少17982（13.05%），距15K
104773，系统比原起点多9035，按已修订准则逐项解释必要增量，不冒称去重。

源码/原件/逻辑合同/候选与实际三视角/XML/终态/失败闭合树外
`p2-resume-transcript-convergence`，Root正式接受见`final-code-acceptance.json`。
原生平台、全部取消交错/断电、任意私有反射/MRO/方法pickle ABI和性能未证明；
不为此扩门禁/平台/付费矩阵。已fetchmain，HEAD/origin同cfbe1286f、0/0，无主线
新增待合；控制lane其它改动未动，无commit/push。原15K/P1–P4目标不缩减。


## A59：原Session的live恢复完整程序接管

原Code七个固定协调方法283行跨度已完整审查，不当可删池。设计三视角要求
保同self、原初始化点、Graph scope边界、candidate基础可用性以及Code真实DTO/
策略。候选不造controller/delegate/状态副本，原8状态一次改名；审查发现Root first
input测试有四处派发flag直读，已只维护观察属性名，40个assert/参数/分支完整保留。

实际Core profile直接继承原AgentProductSession；原Graph、Prompt、evidence Router、
A58 Transcript及Host committed-input均直接复用。Code保真实candidate/publication
own fields/FQN/slots、receipt/hash、selection、owner claim/退休回执、Worker effect、
turn Tool和desired标记。selection/claim/digest薄绑定保持调用时查找，不把已授权
上下文或完整旧程序传回Core。Graph await不持Writer scope，candidate不误用Code
publication fence；try范围/claim/unknown/Host单次dispatch及retry options finally
按原点保持。私有state keys/MRO/定义module变化，未承诺全私有ABI。

完整候选三视角后可逆安装；最后digest晚绑定修订被类型检查发现缺UserMessage
名字，恢复原AI import后最终候选3源mypy40707exit0，实际3源86285exit0，未用Any/
删注解掩盖。实际Ruff3/format2过；coordinator仅一字段名改动，保持原格式。实际
class加载见证54788exit0只证明7方法归Core及原DTO字段，不构造Session/Writer。

迁前bootstrap/continuation22过（236.43秒）。安装后原六文件103过（640.70秒，
68205exit0，含同22节点），原架构4过（59.99秒，85795exit0）；原架构整模块逐字
等HEAD，未新增或放宽gate。三个独立实际代码视角无所见本片阻断，Root读全文并
核source hash、完整XML/同节点覆盖后关闭运行条件，正式作有界接受。

本片三生产源成本Code−194/接收+485/系统+291；新增profile485行包括所有Protocol/
hook/工厂/布局，Code2295→2101。其余1947原生产源当时逐SHA同起点。A59接通时
Code119579/系统644120（1950源），非308/283跨度净删；不称算法去重或性能收益。

### 主线同步

新fetch发现main四提交：AppServicePort canonical命名/legacy alias及G12 qualified
type imports，任务分支由cfbe1286f快进至2aa2f7deb。先把全部531条本地变更保存为
树外源码归档，另仅暂存两个AppHost重叠文件，ff-only后apply原stash自动归并。
保留stash f016967c12c7af7aae7d476d11bbdfccd1b80a03及归档，不清其它工作。

其余529条本地路径逐SHA同原，A59三源及4观察名test逐字不变。两个重叠文件整
AST在正规化上游import/type alias/qualification后同原，原本地业务保留；索引空、
无conflict。上游另+20系统行/Code0，当前119579/644140，不算A59成本或精简。
103业务/4架构是同步前完整终态，不冒充同步后整批重跑。同步后原AppHost application/continuity/client scopes及G12共24项通过（2.49秒，
71358exit0），两重叠源mypy23496exit0、Ruff通过，依赖图已按新主线重生成，
HEAD/origin均2aa2f7deb、0/0。不是同步后整103重跑；A59源码未再改变。

树外`p2-live-resume-convergence`保原件/设计、候选与实际三视角/测试XML/类型修复/
exact source witness/全成本及完整同步保存，Root接受见`final-code-acceptance.json`。
下一完整操作的Continuity证据只属设计输入，尚无接口/环境关系或实施接受。原生/
全取消/断电/任意反射和性能未证明；完整Goal保持active，不新增验证矩阵或发布。


## A60：KD011已有候选复用、依赖方向纠正与重要图补件

A59实际安装/103原业务/主线同步已完成。本轮转P3发现完整KD011 R4设计、三视角、
完整候选和69节点历史证据已经存在，未重复重设计/重跑旧批。原14源/测试逐SHA
仍相同，R4三候选完整指纹保持。当前实物119579/644140/1950，生产精简新增0。

重新核原架构规则发现R4把具体存储导航放Continuity内部，导入AI/Conversation/
Journal/Transcript违反原约束；此前业务类型检查未覆盖这些原节点，不把旧“reviewed”
当安装许可。R4被原AI规则在只读模型实测拒绝；R5仅抽文本helper到Transcript，
虽过三个局部模型节点，仍被原Continuity core边界实测拒绝。两个反例及未采用
源保留，不放宽断言/allowlist，不造reexport隐藏依赖。

R6将完整adapter归原Transcript子系统一个可选continuity模块，由具体Transcript
profile实现通用Continuity Provider协议，Hub/core不反向依赖存储。原interaction
完全不改，R5公开helper/API/init都不采用。原R4两模块nonimport/nondoc AST保持，
Code仅换adapter import与布局。完整候选两源：Code−540（职责539/格式1）、接收754、
系统+214；若采用为119039/644354/1951，当前不记这540收益。

三视角R6窄补核无所见职责/运行/数据阻断；Root已读全文、核指纹、原反例及R6
原四架构模型节点4过/60772exit0、两源类型61747exit0。model-overlay只验证静态
依赖模型，不是实际安装或产品运行，不重标旧69为R6当前业务绿。现行成本按用户
允许必要适度增加审查，原完整P1–P4与15K保持。

[当前重要图及评审卡](key-designs/transcript-continuity-provider-convergence.md#9-当前评审卡r6职责方向与完整实物)
明确新owner与全部成本，待用户接受；未接入产品，不绕过用户保留图审。树外
`p3-transcript-continuity-current-intake`保存当前frame、R5/R6源、原架构拒绝/通过、
三视角及Root技术结论；原R4档案保持，不新增PR门禁或付费/平台矩阵。


A60独立收尾：等待KD011用户图审时，原clipboard图片完整预览测试当前仍失败，
原因在SDK平台状态根经过可组写工作区祖先，发生于导航前。宿主same-euid只读
stat与原DirectoryWriterLease判据相符；不使用沙箱/home的uid映射误作宿主事实。
沿已有runtime测试的TemporaryDirectory模式，只隔离该正向节点的LOUSHANG_HOME，
managed数据/RunLease不动、全模块assert AST同、仅一原test定义改动。原同节点
25548exit0/1过9.46s，Ruff/diff过。没有改业务/安全门槛或把原R4失败改成R6通过，
当前生产精简仍0。图审问题已通过async提交，未收到接受前不接通候选。


## A61：完整Canary生命周期在当前联合条件下接通

A60已完成R6当前设计输入与一个原测试fixture独立修复，R6用户方向仍无答复，不
依赖该候选推进。转向已有A44完整Canary生命周期：当前原1322行逐字同旧基线，
两候选逐字同已审R3，复用旧设计/代码/ABI取证，不重复重设计或旧树外整批试验。

三个独立当前采用视角确认：§22的真实用户接受覆盖旧G-A44-01原联合方向；两
ordinary及Provider已实际归原owner，当前五源3191→2587；新成本准则允许有依据的
必要适度增长。旧“暂不单Canary正成本接入”保留当时历史，Root依当前具体权责/
接口与全部成本作新技术接受，不把用户方向答复说成批准本具体101行增长。

原Worker内部程序现在承接原Ctor/start/reclaim/rollback/recover/normal-close，同
self字段/操作锁和原C5/Coordinator、Supervisor、Router、native/domain/cleanup/
recovery对象直接借用。普通路线Graph后commit不能替Canary的C5-before-domain、
readiness/latch回滚/恢复/正常close资格，未新增phase dispatcher/第二引擎。五Code
hook只投影错误/status/prefix/recovery，Status九ownfields/slots/FQN与真Error、
公开构造/协程签名、原binding与native-selected准入保留。三真Code Protocol继承
Core等价方法，私有定义位置/MRO/Protocol方法pickle等变更继续明示，不承诺全ABI。

精确两源接通后，90742当前48全过：45原Canary/AppHost同nodeCounter全部包含，
另3复用旧外置ABI/dark/cold检查；没有新增Repo测试route/gate/平台。旧ABI原JSON/
各Status pickle逐字只读，未重新生成期待。见证先守卫实际路径/SHA，再确调真实
Core ctor20/start11/rollback4/recover3/close3，均同Code对象/原锁/注入引用，不是
旧AST重放。48的pytest摘要18.39s、XML21.074s分列不作性能比较。

原架构四节点43257exit0/4过（摘要47.98、XML47.915秒），实际两显式源mypy21726
exit0，Ruff/format2源过。三个实际代码视角无本片剩余具体阻断，Root全文核报告/
实际两源和同节点XML后作最终有界采用；类型/实际行为不预记旧A44测试为当前绿。

Code1322→854（−468）、接收569、系统+101，全Protocol/泛型/薄签名/诊断投影均
计入，非系统去重。实际119111/644241/1951，其余1949生产源逐SHA同原点。联合
五源本片后2119，仍有Operator513及Canary binder/native-selected等程序，剩854
不能全称领域/薄适配；完整P1–P4/15K/旧原生与恢复义务保持。

源码、前后帧、旧ABI期待、当前接入/同节点XML/见证、三当前采用及三实际代码报告
树外`p1-attempt-lifecycle-current-adoption`，接受见`final-code-acceptance.json`。
受控native/authority端口不推物理进程/Windows kernel、全取消/断电或性能；未commit/
push，不改变KD011单独待用户的状态，不加新矩阵或另一个全局manager。

## A62：完整 operator query 原体冻结与后续候选输入

上一状态答复只重核计量，未新增生产实现。本轮完成A61实物归档，静态文档9项与
diff-check通过；fresh fetch成功，任务HEAD/origin/main均2aa2f7deb，0ahead/0behind。
归档`coding-responsibility-a61.tar.gz`为332565字节，SHA256
`43396138d2461fc3dce79f38d37928a2f00cdb049d4ecfdd074a2af7c7af2bef`。

接续原完整Goal核查operator513行的完整业务路径，不重测A61已通过的48/4项。
冻结13关联原源、1951生产源帧；树外直接调用未改query真实函数，原文件路径/SHA
守卫，不再提取旧退出AST冒充完整执行。18命名场景及61个可触发故障点合计
79项经managed wrapper、原not-live/skip-host-runtime、磁盘runtime、沙箱外运行，
50834 exit0/79过/4.79s，79独占JSON保留原观察。首次launcher未加载项目conftest
exit4，未执行用例；显式-p conftest/-c pyproject.toml修正后完成，不改产品掩盖。

该证据覆盖完整原控制流，**端口和值类构造均受控**，并非真实typed admission/
Session Writer/Graph/native进程或C5物理结清通过。保原错误类；参数身份与中间
getter、完整异常链/取消交错仍未证明。旧27退出片段和新79完整受控观察各留原
范围，不重复计交付，也不通过去除原host selector扩大本次验证。

新证据明确普通AsyncExitStack/另一cleanup Task不能直接替换operator退出；原
gate失败跳过内段、payload/C5/runtime覆盖和notes必须保留。下一源码候选优先
Session主导固定plain-async整条query协调，复用原Worker/Provider/Graph/Product
机制；Code保选择、领域wire/政策、公开兼容与薄绑定。尚无新具体接口/费用接受，
不提前安装、不把所有剩余Code称领域、不重复R3/R5厚IO回借形状。详见
[KD008 §25](key-designs/worker-product-runtime-convergence.md#25-a62完整-operator-原程序基线与下一候选边界)。

当前产品计量仍119111/644241/1951，本轮新增生产精简0；完整P1–P4及≤15K未完成。
原程序、受控值/端口脚本、XML/观察和独立报告在树外
`p1-operator-query-current-intake`。本轮是改变下一实现选择的设计输入证据，不是
新实现回归、性能改善或完整Goal验收。KD011 R6仍待原用户评图，不推断接受。

## A63：完整operator query协调归原Session

延续A62三视角确定的plain-async方向，构建完整三源后先设计评审、Root接受具体
合同作可逆验证，再实际接通并代码三视角终审；未把A62旧79当新实现已通过。
Session接原activate到dispose的完整错误域，Code旧start/Graph/publish/query/
cleanup机械体退出；沿原Scope调用原Worker、C5、Hosting及Session Provider/Graph。
没有generator/新cleanupTask/controller/authority/阶段表。四Code同步语义与
Source只保原领域选择/准入配置/query-only声明和必要实际效果适配，非纯值口。

ordinary与operator共享原物化与native参数投影：前者保payload材料，后者原点
fresh读取，原own字段/slots、epoch探针和条件重绑、300/180窗/最后witness等保。
完整settle_c5/release_attempt AST同原，内finally/外handler与finally仅诊断字面
量显式绑定；完整原源码SHA在构建、独立审查与Root末核中闭合。私有MRO/源码/
故障查找变化不宣称全部反射兼容。

生产两Code845→721（−124）、接收320、系统+196，包括全部协议/工厂/适配。
实际118987/644437/1952，较137755少18768/13.62%，距15000仍103987；其它1949
原生产源逐SHA不变，完整Goal未完成。R1未装原型亦保存，不以候选行数计收益。

34919 exit0实际**88过/5.64s**：79原只读JSON比较、4共享Source/参数/返回/
同异常/slots差分、5完整冻结原函数与actualnewCore异常对象图比较。79见证中
74进真实Core、5原前置拒绝不进；sysprofile resume数不当独立调用次数。原期待
逐SHA只读，没有重录。异常图含cause/context共享引用/notes/suppress，不是旧
退出片段。叶端口/DTO/Graph/native受控及全部取消/ABI/性能等限制保留。

59076原架构4过/38.81s；39347实际3显式源mypy exit0及Ruff/format过。13684
原Session/CLI/C54为59过/1原requires-host skip/1旧map失败（76.38s）；只operator
事实进口集合6→3变更，扫描/断言/其它模块整AST同，95823原失败同节点exit0/
1过19.33s。不把已过59重复累计或伪称首轮全绿，无新gate/platform/live/模型调用。

三代码视角全文/原件/XML/实际callee见证由Root核完后正式有界采用，早期运行
报告pending按上述实际终态在Root接受记录关闭，原报告不反写。详见
[KD008 §26](key-designs/worker-product-runtime-convergence.md#26-a63完整单次查询接通原session)。
树外`p1-operator-query-candidate/final-code-acceptance.json`保存三源SHA/成本/接受
角色/测试构成及局限。生成依赖事实已更新；fresh fetch成功仍2aa2f7deb/0ahead/
0behind，控制lane脏改动保留，无远程发布。KD011图未答复、未安装。

## A64：继续Goal、专用worktree与本地探针整理

续接用户附件的完整七项要求，并补充Harness既有组件优先、高内聚低耦合及架构
简洁的要求。原535份变更逐文件复制，5076份source/test/doc/fixture与归档清单
一致，原Harness lane及控制lane三份用户改动均保留。基线归档、路径映射、
原计划失败、修复后计划和JUnit位于树外`coding-convergence-continue/20261109T142640Z`。

原57份探针均不在`main`测试树或已接受catalog中；56份源码字节不变，一份仅
同步另一probe模块import。原分类Foundation missing报错确实关闭，未改变原
检查器、workflow或平台。266项显式探针通过10.81s；57文件2538节点收集成功
45.71s，收集不是全执行。原main测试覆盖集合须与这些新增本地证据分开报告。
三独立审查确认该整理属于避免新增自动覆盖，并核相互import及fixture路径。

## A65：builtin Plugin完整启动程序归Harness Package Product（有界完成）

[设计与有界接受](key-designs/builtin-plugin-bootstrap-convergence.md)复用原两平台
Product owner/factory、Lifecycle route、Desired ledger、Management和handoff。
Coding保三builtin顺序、enable政策、namespace及四字段纯值policy；三个旧函数
薄外观保留。执行和完成识别的重复首次install/enable证明共享，当前revision
只在原retry分支核验；无新增manager/authority/阶段回调/日志。

原两完整程序和operation-ID函数在改动前冻结，原源码SHA匹配checkpoint。
31固定旧结果包含完整trace、真实DTO编码和异常cause/context/notes图；
before32过3.83s、after32过3.29s（各含同一原测试，不能相加为64独立覆盖）。
真实Product效果在这些差分中受控，不宣称物理存储/原生/完整取消或ABI证据。
新proof首轮类型检查发现既有ledger还返回UpdateV2；改用原journal_codecs的
联合类型，运行body不变，两显式源mypy通过。

实际Code1996→1820（−176）、Core240、系统+64；其余1951旧生产源SHA不变。
旧系统口径由原baseline与A63完整帧复核：src/loushang使用py/c/css/html/js，
gui/src使用css/ts/tsx，gui/src-tauri/src用rs，gui/contracts/generated用rs/ts。
完整系统644501，较原Goal634794多9707；Code累计少18944（13.75%），
距离15000仍103811。迁移与共享证明的收益不冒称整体系统去重。

较广原八文件终态为240过、7架构失败、43原平台/host skip、7deselect，耗时340.57s。
其中真实Coding Product/托管业务51过，另43原skip；架构189过及7过时事实失败。
七项分别为两处已接受Resume继承链、PLC9唯一迁后定义位置、三schema元数据计数、
C51七个已迁移精确消费者、C54两个完整生命周期方法的实现归属。更新当前事实后
原七节点7过28.47s，原扫描、发布/rollback/reclaim顺序、恢复矩阵与无fallback
断言均保留，三独立实际审查确认；不重跑已过240、不改历史首轮失败。

固定31原观察另保存为仓库显式`probe_builtin_bootstrap_compatibility.py`与只读
fixture，31过3.06s，不依赖树外源码；此为同批覆盖的持久化复验，不累计独立数量。
检查计划因继承完整范围选择AI，既有`make check-ai`离线完成：937过/7deselect，
覆盖阈值通过，未改变共享venv安装。两源mypy、变动Python Ruff、Core格式、
9项文档检查、依赖事实freshness与diff-check通过。原31其它顶层类/函数AST不变，
公开dataclass/格式/默认路线不变；store_id与actor_id真实稳定字段的提前读取
已明确接受，不覆盖effectful替身getter或任意私有热替换。实施owner `/root` 在
核定三独立设计/代码报告及真实JUnit后接受本片，完整Goal仍未完成。

## A66：两平台candidate-update完整重试与更新程序归一

原Linux/Windows两段重复的Lifecycle request→derived Management operation→
精确retry proof→CAS→原opt-in revoke guard→原candidate lifecycle→结果事实
已只留在既有`product_worker_candidate.py`一份。没有平台总控、新manager/日志/
状态或阶段handler；五字段Protocol借原已解析输入，Code保零参领域guard、
两平台installation计数差异和JSON投影。原Core全部定义、其余action AST未变。

原完整三源及1953生产源帧在改动前保存，实际接入仅三源变；原96观察在完整旧CLI
实际函数上捕获，binding/request/update类型均用合法原DTO，Desired/Management
是真实物理日志，factory/runtime/route及Lifecycle request读取受控。初轮探针96
setup失败（漏manifest/无效失败枚举）保留，未执行目标CLI、未改Product；修正
输入后原SHA守卫通过，before97过10.12s。after同97过17.05s，持久化原96期待
并移除capture路径后同96过7.84s；不累计为290独立覆盖。

原CLI/Management staged update/Product epoch与生命周期消费者选择83过、1原
native-Windows skip、1host deselect，94.29s；首轮节点名称错误exit4未执行用例，
正确节点命令另存。未运行requires-host的完整Linux operator或真实Windows update/GC，
不能把受控差分代替这些支持/恢复义务，也未新增平台或CI gate。

实际Linux1012→936（−76）、Windows799→732（−67）、Core255→375（+120），
全部Protocol/guard/import/投影计入；系统净−23，Code118668/系统644478。
Core中间387到375仅去冗余括号，整模块AST守卫相等；不把12行格式整理称算法收益。
三独立设计与实际代码/成本审查后，实施owner `/root`核源码/JUnit作本片有界接受。
三源mypy、变动Python Ruff及格式、9项文档、依赖freshness、原plan与diff检查通过。
原AI及其它已过且无相关新变化的suite不重跑。树外证据为
`coding-convergence-continue/a66-worker-candidate-update`，含before/after完整源帧、
原三模块、初失败/修正JUnit及不可变期待；原lane与控制用户改动保持。
