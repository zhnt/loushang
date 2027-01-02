# Coding剩余职责实施优先级

## 插件私有数据生命周期

在 `5cb3e5345` 复核现有 SDK 和 `plugin private-data` CLI。范围包括 30 个文件、5,181 物理行。Windows 原生事务与 SDK 占 14 文件、2,209 行，POSIX 及共享记录和 SDK 占 14 文件、2,385 行，安装目录绑定和 CLI 占 2 文件、587 行。函数及方法体跨度合计 1,843 行，包括已有共享调用和产品边界。

将备份验证、删除预览与确认、恢复及其确认、归档过期作为同一次交付。从 CLI 与 SDK 两条入口复用 Package Product 的只读和写入保管，再沿 Plugin Management 已有事务复用安装身份、存量回执、恢复后的目录世代和中断重放。Windows 的读侧和三个原生写事务已分别具有共享 owner，评估重点是它们之间仍由 Coding 重复完成的证据读取和关联。POSIX 保留原只读通道、离线门和恢复锁。Coding 保有 Arch Installation 映射、操作员准入、公开记录和 CLI 输出合同。职责复核采用本地架构方法 `0f9bd3f`。

实施时先核实现有只读 API 能否向确认和恢复提供相同的身份与档案证据，再处理写入口的锁内复核和失败回放。按原用例覆盖只读不落盘、确认失效、先写启动事件后中断、提交后重放和目录身份变化。用整批实际差值衡量收益，保留原生 Windows 对不可观察状态的区分和各平台的历史格式。

Windows 的删除恢复和墓碑证明共用 Harness Installation Root Lineage 的包目录与当前世代检查。墓碑继续先核对父目录身份，再核对原删除目标对应的世代回执。普通观察继续拒绝待完成删除。Windows 归档过期在原有离线锁和原有接受校验下直接调用既有事务执行器。POSIX 和 Windows 的保留状态共用同一份回执投影，各自的原生读取权和信任计算仍在原锁范围内执行。

POSIX 过期执行器直接使用既有备份恢复 owner 的目录绑定、归档复核和恢复证据检查。Coding 从过期执行路径退出四项重复的读取与定位绑定，以及过期前和恢复阶段的两个转发方法。首次变更前仍复核当前产品，保留原确认、锁、重命名和已完成重放顺序。墓碑名生成也受原描述符的关闭范围覆盖。

相对 `8837072e7`，这段完整事务收敛使 Coding 减少 42 行，Harness 增加 8 行，Hosting 与其他生产 Python 的行数差值为 0，系统净减 34 行。13 项 Linux CLI 和真实 POSIX SDK 回归通过，47 项既有阶段、故障和 Journal 验证通过。另有 20 项 Windows 合同的 Linux 回归、4 项保留投影回归和 3 项临时墓碑顺序探针通过。两个既有兼容探针随 owner 调整，永久测试断言和 PR 门禁范围沿用。原生 Windows 待验证，私有数据其余候选仍需核实。

### POSIX 私有数据的只读租约

Harness Package Product 的既有私有数据保管层接管只读 Epoch 的打开、状态绑定、锁内复核与关闭。备份校验、删除预览、恢复预览、恢复确认校验和过期预览共用此租约。Coding 保留工作区的 Product scope 核验、Installation 与归档的投影、原读取类名、构造字段和 slots。观察仍只申请原只读运行时和 GC 锁，在退出时保持原工作区复核与关闭次序。

相对 `7be147a19`，Coding 减少 43 行至 76,259，Harness 减少 6 行至 403,878。Hosting 和其他生产 Python 分别为 14,577 与 162,754 行，差值均为 0。系统净减 49 行至 657,468，测试源码行数持平。

Linux 回归 31 项通过，覆盖原 CLI 与 SDK 事务、工作区身份换代、缺失只读锁、拒绝修复部分状态、归档校验和重放。176 组父提交对照核对了租约打开、状态捕获、锁的进入与退出、异常优先级以及 SDK 关闭次序。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows 和 macOS 待验证。

### 双平台的备份来源与发布

CLI 和 SDK 沿原 Product 权限进入备份。Harness Package Product 共用安装历史的准入检查，Plugin Management 的原生归档执行器负责首次来源捕获、回执构造和发布。再次捕获复用同一来源绑定。POSIX 保留复制后校验，Windows 保留原生根身份和安装世代复核。Windows 保留状态读取直接接受 Product 所有者。

相对 `81ed5f3e6`，Package 与 Coding 各净减 29 行，Harness 增加 17 行，系统净减 12 行。Hosting、其他生产 Python 和测试源码行数持平。

最终组合通过 150 项归档、保留状态、回放与 Windows CLI 合同测试，以及 15 项真实 POSIX 备份、SDK 工作区换代、部分 Epoch 拒绝和依赖检查。Windows 冻结的原生调用顺序、失败及归档字节在 Linux 合同测试中一致。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。


### Windows 备份保管与校验

Windows 归档保留和校验由 Harness Package Product 在已绑定的 Installation 上执行。两条入口继续通过原只读离线围栏检查 Desired 历史，再调用同一个 Plugin Management 原生归档执行器。保留仍在原时点取得来源根和世代位置，校验仍在打开归档前检查 ID。备份、恢复和保留状态共用原归档路径绑定，过期事务沿用现有归档定位和回放。Coding 保留 Arch 写入准入、归档和回执配置、公开类型及方法签名。

相对 `03e2e2525`，Coding 和 Package 各净减 21 行，分别为 67,581 和 17,919 行。Harness 增加 49 行至 410,764 行，用于持有完整保留与校验编排以及提供共用的归档绑定。Hosting 14,577 行，其他生产 Python 163,260 行，均持平。系统生产 Python 净增 28 行至 656,182 行，测试源码增加 25 行，用于把冻结探针接到实际保管层，预期轨迹沿用。

Linux 上 309 项现有回归通过，覆盖归档发布与验证、保留状态、恢复及过期回放、POSIX 只读拒绝和 Harness 依赖边界。抽查的备份、恢复和过期公开类型保持构造签名、字段、slots、历史导入与 pickle 查找。原生 Windows、macOS 和宿主运行时专项待验证。

## Session 构造与接管

在本地候选 `2aaa1101b` 复核 SDK 直接构造、CLI 常规运行时、Hosted 新建及历史恢复、Embedded Resume。优先处理从取得 Product 工厂到未发布 Session 交接的完整链。现有 Harness Package Product 已持有选择锁、原生工厂和借用或转移规则。Harness Session 已持有构造、Catalog 维护及 Resume 提交，AppHost 已持有 Hosted Candidate 清理和执行发布。

| 现有执行点 | 待核实物理行 | 同批核对的边界 |
| --- | ---: | --- |
| `composition/bootstrap.py` 的工厂选择、普通构造和 Resume 候选构造 | 429 | 一次性 SDK 工厂转移、CLI 和 Hosted 的应用内借用、未绑定工厂失败回收 |
| `session/agent_session.py` 的所有者声明、发布、收据、选择复核与退出 | 184 | 通用所有权处理及失败顺序，Coding 继续投影具体重启原因与诊断 |
| `hosted/session.py` 的候选接管 | 148 | 只读历史直接返回，新会话在资源和控制绑定成功后接管 |
| `hosted/resume.py` 与 `runtime/agent_session_runtime.py` 的恢复入口 | 271 | 已选 Epoch 和当前主体复核、Writer 交接、已提交首条输入的发布与清理 |

这 1,032 行包括产品决策、公开契约和已有共享调用。先统一可复用的工厂获取、未发布候选回收和转交，分别核对获取前准入与获取后复核。随后接入所有者发布及退出，去掉被替代的 Coding 执行体。保留旧管理态与已围栏态、Hosted 与 Embedded 的权限和寿命差异，保留 Coding 默认组合、工具选择、批准策略及名义类型。

用现有 SDK 构造故障、Hosted 创建与历史接管、Runtime Resume、首条输入和 Worker 启动回归覆盖成功、拒绝、中途关闭以及清理失败后的重试。通过整链回归后统一提交，报告实际退出的实现及各生产目录的净变化。

Session 构造完成但未交付时，CLI、Hosted 和 Resume 继续沿各自的候选入口结算。Hosted Candidate 先接住 Harness 随异常保留的 Session，再按原有合同重试清理。Resume 在取得 Writer 后遇到相同异常时，也先清理原 Session。清理失败后保留该 Session 并关闭原工厂的新建准入。两条路线均以原 Transcript 对象验证保管归属。Package Product 与 Session 共用对同步准入返回值的检查，调用前后的权限复核仍由各自入口执行。

相对 `2aaa1101b`，Coding 减少 2 行，Harness 增加 11 行，Hosting 无变化，AppHost 增加 15 行，系统生产 Python 增加 24 行。Linux 上构造与失败回收回归通过 31 项，包含 Hosted 和 Resume 的定向故障探针。最终源码组合中 37 项通过，另一个 Hosted Writer 子进程已报告忙碌，但退出超过原时限。按原时限独立复验该用例通过。原生 Windows 与 macOS 未执行。

### Session 启动的 owner 准入

Base Tool、Base Command、Arch Tool 和 LSP Tool 使用 Harness Session 的同一份精确贡献准入与作用域检查。Coding 提供允许的 Plugin、贡献、工具或命令集合和要求。原一次性绑定、产品错误、工作区 Facet、注册提交及退休仍沿各自入口和已有 Graph owner 执行。共用检查的代价计入 Harness。

相对 `6ff8f8503`，Coding 减少 21 行，Harness 增加 30 行，Hosting 与其他生产 Python 的行数差值为 0，系统增加 9 行。Linux 上 75 项既有回归通过，覆盖启动、注册发布与失败回滚、Hosted 候选和 Resume。对照基线通过 140 组准入结果，覆盖身份、集合、要求、scope、错误类型和失败优先级。测试源码行数差值为 0，原生 Windows 和 macOS 待验证。

本轮全量盘点中，Package 的 192 个 Python 文件为 22,995 行，其中函数或方法体覆盖 6,629 行。Worker 前缀的 110 个文件为 9,948 行，函数或方法体覆盖 1,980 行。旧切换前缀的 30 个文件为 3,860 行，函数或方法体覆盖 1,288 行。实现体统计按源码物理跨度去重，包含内部空行、注释和已共享调用。待继续核查的是跨命令和启动入口的快照重开与采用去重，以及读写 Worker 收据的真实执行点。

#### 标准 Tool 和 Command 的注册

旧版插件和已围栏 Product 从同一份编译结果选择精确的 Tool 与 Command 准入记录。Harness Session 核对实际准入集合，并在原有命令注册表、作用域和 Graph 生命周期上执行 Command 的一次性绑定、准确暂存、发布回滚和退休。标准 Tool 与 Command 共用注册作用域的绑定和退休证据契约。Coding 提供允许的贡献与命令清单，保留原所有者类型、构造签名和错误。职责复核采用本地架构方法 `0f9bd3f`。

相对 `b55ebacb0`，Coding 减少 81 行至 66,464 行，Package 为 17,380 行。Harness 增加 101 行至 411,732 行，包含通用 Command 注册 owner、精确准入集合的关联及共用作用域绑定。Hosting 为 14,577 行，其他生产 Python 为 163,364 行。系统生产 Python 增加 20 行至 656,137 行，测试源码持平。

Linux 上 92 项现有回归通过，覆盖实际 CLI 启动、已围栏 Product、旧版插件、注册生命周期和依赖边界。父提交对照覆盖 Tool 与 Command 的四种准入组合，核实命令暂存、发布、回滚、退役回执、失败结果和原构造签名。Ruff、定向 mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 和宿主运行时待验证。

### 下一批优先集中交付 Session 启动事务

以候选 `567b35a1a` 和已纳入的 main `51c3bd1bd` 为基线，按 Git 跟踪的 `src/loushang/**/*.py` 统计。Coding 77,602 行，Harness 403,481 行，Hosting 14,577 行，其他生产 Python 161,811 行，系统合计 657,471 行。与 main 相比分别减少 297 行、增加 168 行、无变化、增加 34 行，系统净减 95 行。距离 Coding 的 20,000 行目标还有 57,602 行。此次排序复核采用本地架构方法 `0f9bd3f`。

| 顺序 | 完整事务 | 可接入的现有实现与产品边界 |
| --- | --- | --- |
| 1 | SDK、普通 CLI 与 Hosted 的 Session 启动 | 从普通 Session 准入与 Product 工厂取得，走到 Workspace 绑定、Base 与 Capability 接线、Catalog 发布及失败回收。优先让 Package Product 保管工厂，Harness Session 保管未发布的 Session 与 Catalog，Hosted 继续由 AppHost 保管 Writer。Coding 提供产品组合、默认工具和模型、LSP 与 Arch 选择、Worker 准入及公开 SDK 入口。 |
| 2 | Embedded 与 Hosted 的 Resume 首条输入 | 同批核对来源复核、Product epoch、Writer 取得、提交和所有权交接。两条入口已共用 `prepare_coding_resume_continuation`，优先复用 Harness Session 的保留候选和 Transcript 的提交事务。保留 Embedded 的当前视图、Hosted 的提交身份、产品批准与历史错误。 |
| 3 | Worker 的实际调用入口与回执 | 110 个 `product_worker_*.py` 共 9,948 行，其中函数和方法体跨度 1,980 行。Harness 已承担原生读取、启动、停止和恢复的主体。沿 CLI、普通 Session 和 Hosted 查找仍由 Coding 分别打开实际所有者或执行同一事务的入口。兼容记录与产品准入按实际消费者核对。 |

首批审查池共 964 行。包括 `composition/bootstrap.py` 的普通工厂选择、应用工厂借用和子 Session 构造（27、17、291 行），`session/agent_session.py` 的公开构造（431 行），`package/product_runtime.py` 的 workspace 选择（54 行），以及 `hosted/session.py` 的新建和历史候选交接（144 行）。行数来自不重叠的函数跨度，含签名及产品接线，用于约定审查范围。

直接对照 `FencedProductApplicationSelection.borrow_factory_for_session`、`SessionStartupCustody.construct_catalog_session` 与 AppHost 的 `construct_with_writer`。已有的 Catalog 构造、审批、发布和 Writer 回收计入基线。首先处理 SDK 与 Hosted 已打开工厂时重复的准入和失败保管，再把同一批中的普通 CLI 工厂借用接入。保留 Hosted 新建时的模型与 thinking 记账、历史预览的只读路径，以及外层完成交接前的失败清理权。实际收益以能撤出的完整执行体、相关内部兼容层和接收方净成本核算。

使用现有 Bootstrap、Hosted、SDK 和 Resume 用例检查直接工厂与借用工厂、旧管理态与已围栏态、已取得 Writer 时的构造失败、发布中断以及清理重试。原生 Windows 与 macOS 单列验证状态。

### 普通 Session 工厂和只读委托启动

SDK、CLI 和 Hosted 共用 Package Product 的工厂保管，从原有准入到供给或借用、构造及未移交租约的释放。构造入口保留 Resume 状态复核。Hosted 继续持有原 Writer，直到 Session 成功接手。

CLI 的只读委托由 Harness 的 Agent Delegate 工具完成工作区校验、父子工具范围求交、可执行文件解析、子进程请求和结果截断。Coding 保留角色、默认限制、禁用工具、启动参数和公开适配器。任务仍经 stdin 传递，捕获仍有上限，取消仍由原执行服务处理。

相对 `567b35a1a`，Coding 净减 153 行至 77,449，Harness 增加 224 行至 403,705，Hosting 与其他生产 Python 差值为 0，系统生产 Python 增加 71 行至 657,542。主要增加来自公共执行接口及保留 Coding 构造签名。测试源码行数差值为 0。Catalog 发布和构造回收的剩余协调继续核对，C01 尚未结束。

最终版本在 Linux 通过 52 项既有定向回归，覆盖 SDK、真实 CLI、Hosted 新建和恢复、授权以及委托子进程取消。72 组委托合同与 16 组工厂保管轨迹和基线一致。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 与 macOS 未执行。

### POSIX 与 Windows 的 Session 工厂租约

原生工厂共用请求身份校验、单次签发、组合后的工作区和围栏复核，以及未绑定租约的释放。POSIX 的根切换证明仍在原处读取，Windows 延续原生目录链校验。Harness 保管单会话的应用租约释放，先释放原生租约，再关闭应用选中的 Product。Coding 保留名义工厂和 Workspace witness 的公开字段。

相对 `361f876b8`，Coding 减少 14 行至 77,073，Harness 增加 5 行至 403,703，Hosting 和其他生产 Python 行数持平，系统减少 9 行至 657,515。测试源码无变化。

Linux 既有回归通过 12 项，包括真实首道围栏启动、根目录替换、失败构造交接和租约回收。两平台 32 组模拟对照保留校验、锁、签发、失败和释放顺序。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 和 macOS 未执行。

### Worker 策略与 Hosted 的依赖

普通 Worker 选择、POSIX 回执和 Windows 历史回执原来都从 Hosted canary 读取原生 Profile 标识或会话指纹。原生 Profile 标识由 Harness Worker 的激活合同统一定义，原生桥和 Coding 策略共用。会话指纹留在 Coding 的 Worker 策略，保留摘要域、函数身份和旧 pickle 路径。Hosted canary 仍使用同一个指纹函数。

按 Coding 一级目录汇总全类别静态导入，撤掉 `package → hosted` 后，Coding 内部的去重边从 113 条降到 112 条。原主循环的强连通分组从 15 个组件降到 12 个，`hosted`、`adapters` 和 `domain` 退出该组。Harness 到 Coding 的静态导入边仍为 0。下一轮沿 `package → session` 核对普通启动、Transcript 发现和回执的会话类型约束，保留公开名义类型和现有准入。

相对 `d4d3cbdbc`，Coding 增加 8 行至 77,081，Harness 增加 2 行至 403,705，Hosting 和其他生产 Python 行数持平，系统增加 10 行至 657,525。增加的行用于跨组件导入和保留旧模块身份。测试源码的行数差值为 0。

Linux 上 43 项既有定向回归通过，28 项跳过，7 项按选择器排除。另核实 Package 可独立导入、原指纹函数语法树一致、pickle 可往返，以及两平台原生 Profile 标识值一致。Ruff、mypy、依赖事实与文档检查通过。原生 Windows 和 macOS 未执行。

### Worker 会话发现与回执准入

POSIX 和 Windows 回执通过同一个 Harness Transcript 读取器构造附着会话的发现证明。Coding 的名义读取器保留原构造参数、会话与 GC gate 类型、字节上限和产品错误码。Package 签发策略和 Hosted canary 共用定位器的类型、可恢复性、冲突与会话身份校验。Hosted 仍先核对产品批准回调，在摘要之前核对定位器版本。签发入口仍先计算摘要再读定位器版本，两平台仍按原顺序检查原生 Product 权限和读取收据。

普通启动本身已由 Harness Session 预备。操作员查询的本地进程生命周期也已在 Harness，且其进程关闭与 C5 结算顺序和普通启动不同。这两段现有实现均计入基线。本批继续保留 Package 对 Coding `SessionManager` 的名义准入和写入来源合同。

相对 `22f44e1d6`，Coding 减少 29 行至 77,052，Harness 增加 30 行至 403,735，Hosting 和其他生产 Python 行数持平，系统增加 1 行至 657,526。接收端增加了共享定位校验并保管读取器构造。测试增量 3 行，原架构检查随校验位置调整。

Linux 249 项不同的既有用例和探针通过，28 项跳过。另核对 112 组 Hosted 定位校验与 96 组读取器入参和只读发现，成功、错误身份和错误优先级与父提交一致。Ruff、mypy、依赖事实和文档检查通过。原生 Windows、macOS 及隔离的 Linux host-runtime 路线未执行。

### 受管 Mux 命令准入

AppHost 的现有 Managed Mux 命令生命周期从已解析参数接管命名空间打开、服务别名转为不可变 ID、只读观察、新建占位和附着复核。预留 Mux 后的新建和继续创建沿用同一个创建 owner。服务启动和 Mux 创建共用服务准入，留在同一命令实例等待执行和清理。Coding 保留命令解析、终端交互、输出合同和子进程启动配置。显式附着沿用原实例复核，首选记录和实际探测按原顺序执行。

相对 `089ffaed5`，Coding 减少 182 行至 76,870，Harness 和 Hosting 分别维持 403,735 与 14,577 行，其他生产 Python 增加 198 行至 162,360，增量均在 AppHost。系统增加 16 行至 657,542，接收端增加了交互确认、终端选择和 Product 启动配置的边界。测试源码增加 3 行，既有故障注入改在实际执行 owner 上。

Linux 回归 663 项通过、1 项跳过。三项失败均在隔离的父提交复现。两项已安装的终端用例在启动前被受管目录准入拒绝，本机测试根路径的 `lsspace` 祖先允许组写入。另一项报在既有 AppHost 核心对 Foundation 的导入。另有 26 组准入路径与父提交对照一致，包含只读输出、服务选择、当前性复核和失败顺序。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 和 macOS 未执行。

### Mux 结果与 Hosted 启动请求

AppHost 直接从原启动、停止、创建和关闭 owner 投影结果，处理终端的已观测候选分页和刷新。普通 Mux 与受管 Mux 共用原 ASCII JSON 输出，Coding 提供命令名称、确认提示、Shell 和启动参数。创建与关闭的续接命令仍携带原服务和操作 ID。

Hosted 前台控制承接启动请求的一次性接收、可执行文件与工作区身份复核及准备租约关闭。Coding 仍决定子进程入口、隔离参数及产品工作区选项。身份校验体保持原实现，状态输出的 96 组逐字节对照与父提交一致。

相对 `c39ef287f`，Coding 减少 174 行至 76,696，Harness 和 Hosting 分别维持 403,735 与 14,577 行，其他生产 Python 增加 99 行至 162,459，增量位于 AppHost。系统净减 75 行至 657,467。分页与启动准入测试改用实际实现，测试源码行数差值为 0。

Linux 上 165 项定向回归通过，覆盖选择分页、启动和 trace、冷创建、关闭恢复、批量停止、完整请求复核及 Hosted 前台清理。Ruff、mypy、依赖事实和文档检查通过。原生 Windows、macOS 和已安装终端的独立验收未执行。

### 旧版启用状态的捕获与发布

Harness Plugin Management 从同一次受锁捕获读取 Desired State 和 Migration Journal，直接使用现有投影器。Harness Config 的原注册表协调读取、投影、解锁、合并发布和延迟通知。Coding 提供生命周期布局、产品范围、名义 writer 和错误转换。读取侧沿用尾部记录处理、GC 身份校验和两平台现有根句柄保管，写入侧继续拒绝已迁移的旧设置。

相对 `004cad129`，Coding 减少 46 行至 76,650，Harness 增加 83 行至 403,818，Hosting 和其他生产 Python 分别为 14,577 与 162,459，差值均为 0。系统增加 37 行至 657,504，增量包括 Config 和日志捕获之间的类型合同。测试源码行数差值为 0。

Linux 回归 63 项通过、3 项跳过。另有 56 组捕获、发布和通知轨迹，以及 9 组正常和损坏日志解码与父提交对照一致。Ruff、mypy、依赖事实与文档检查通过。原生 Windows 和 macOS 未执行。

### 私有数据读保管与 Windows Worker 租约

Harness Package Product 共用 Windows 已围栏运行时的独占租约检查。私有数据观察与 Worker 的历史、恢复和清理都在原 Store 的租约范围内拒绝活动持有者，再按各自资格取得 GC 范围。Coding 的 Windows 删除、恢复 Journal 和 POSIX 只读 SDK 直接返回原生保管范围，仍提供各自的产品路径、记录和异常。现有的私有数据观察、事务写入和 Worker 恢复各自沿用原来的 GC 和状态根检查。

相对 `095b7734a`，Coding 减少 9 行至 76,641，Harness 增加 1 行至 403,819，Hosting 和其他生产 Python 分别为 14,577 与 162,459，差值均为 0。系统减少 8 行至 657,496，测试源码行数差值为 0。Coding 私有数据前缀的 28 个文件现有 4,533 行，函数体跨度去重后为 1,611 行，包含产品校验与共享调用。这批只覆盖保管，距离 Coding 的 20,000 行目标还差 56,641 行。

Linux 既有回归通过 246 项、跳过 2 项、按原选择器排除 1 项，覆盖 CLI 与 SDK 备份、恢复、删除重放，以及 Windows Worker 历史和恢复合同。64 组基线对照验证原 Store、锁顺序、活动租约拒绝、正常退出和异常退出。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 与 macOS 未执行。

### Hosted 历史与租约视图

AppHost Session 投影持有只读历史视图，从既有 Transcript 生成消息窗口、标题、上下文和恢复提示。实时会话与历史视图共用显式标题的规则。受租约的展示继续由 AppHost 转发原投影、事件和交互。Coding 保留历史来源的名义类型、Product 身份校验、自动标题政策，以及历史待答提示的既有记录标签。

相对 `a863e8589`，Coding 减少 101 行至 76,540，Harness 与 Hosting 分别为 403,819 与 14,577 行，差值均为 0。其他生产 Python 增加 123 行至 162,582，增量位于 AppHost。系统增加 22 行至 657,518，增量包含用于不同 Product 投影类型的接口与构造。测试源码无变化。距离 Coding 的 20,000 行目标还差 56,540 行。

Linux 既有回归通过 140 项、跳过 2 项，覆盖只读历史、已拥有 Writer 的恢复、Hosted 首条输入、用户选择和原控制服务。67 组历史视图对照和 64 组直接及租约标题对照与父提交一致。Ruff、mypy、依赖事实及文档检查通过。原生 Windows 和 macOS 未执行。

### Hosted 原生历史打开与关闭

原生 Linux Hosted 启动直接使用既有 AppHost Transcript catalog 保管。发现、创建、打开历史和关闭都落在同一 catalog 实例。打开既有会话继续先交付只读历史，新建会话仍直接使用原 Writer，显式提供运行时工厂的路线保留可写打开。AppHost 在发现来源复核后同时验证历史快照的 Header 和文件修订。Coding 保留原生路线选择、历史视图的产品类型和已有兼容入口。职责复核采用本地架构方法 `0f9bd3f`。

相对 `ce121018e`，Coding 净减 3 行至 67,367，Package 17,708 行，Harness 410,681 行，Hosting 14,577 行。AppHost 增加 5 行，其他生产 Python 为 163,265 行，系统净增 2 行至 655,890。既有平台测试的断言随原生 catalog 实例调整，测试源码行数持平。

Linux 扩展回归及最终定向复验共 69 项不同用例通过。父提交的三项原生关闭失败已通过，覆盖完整关闭后重开、未打开就关闭、清理失败期间保留连续性租约。8 项旧冻结样本在父提交同样失败。Ruff、定向 mypy、依赖事实和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Embedded Resume 交付和首条输入

Harness Session 的现有运行时统一负责已准备 Resume 的交付、取消和首条输入准入。交付仍使用原生命周期操作，首次执行继续核对原 Root、交付后的 Session 和所属事件循环，然后将原提交的输入交给现有 Session 执行。Hosted 与 Embedded 复用同一已发布输入接口。Coding 保留产品准备、公开收据类型和恢复错误。

相对 `35769758c`，Coding 减少 45 行至 76,495，Harness 增加 63 行至 403,882，Hosting 维持 14,577 行，其他生产 Python 减少 6 行至 162,576，变化位于 AppHost。系统增加 12 行至 657,530，增量来自已交付操作的类型合同。测试源码无变化。距离 Coding 的 20,000 行目标还差 56,495 行。

Linux 常规回归 190 项通过，80 组独立基线对照核对原 Root、交付、取消、事件循环、调用顺序和错误优先级。两组历史兼容探针在候选与隔离父提交中均为 62 项通过、同一组 23 项失败。失败集中于普通 Hosted 探针的旧方法参数与既有构造故障记录。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 与 macOS 未执行。

### 内置 Wheel 制品与 Source 绑定

Harness Resources 的现有制品 owner 负责以固定清单构建 Wheel、执行所选平台的检查或发布、核对制品路径与大小，并从已核实的制品生成 Source 绑定。POSIX 检查和发布共用原根句柄与文件校验，给发布路线保留缺失时创建的权限。可写、只读和 Windows 路线沿用各自的访问次序。内置、外部和旧版来源在同一 Product Policy 中合并已准入绑定。Coding 保留插件清单、信任类别、名义制品类型和原入口。

相对 `b52a08bc3`，Coding 减少 32 行至 76,463，Harness 增加 56 行至 403,938，Hosting 和其他生产 Python 分别为 14,577 与 162,576 行，差值均为 0。系统增加 24 行至 657,554，净成本包含制品、配方和原生访问之间的类型合同。测试源码无变化。距离 Coding 的 20,000 行目标还差 56,463 行。

Linux 的既有回归 110 项通过、3 项跳过、15 项按原选择器排除，涵盖实际内置 Wheel、只读检查、外部来源、首次启动、旧版采用和重放。90 组基线对照的 Wheel 字节摘要、绑定、错误优先级及 POSIX 文件操作和清理顺序一致。Ruff、mypy、依赖事实及文档检查通过。原生 Windows 与 macOS 未执行。

### 内置 Wheel 构建、复开与摘要证明

Harness Resources 的安装制品清单供 Product 启动、公开构建入口和已选 Plugin revision 使用。清单同时负责能力制品的精确查找、已选或历史允许摘要核验，以及按配置顺序绑定完整制品集。构建、原生发布和只读检查继续使用原配方和文件操作。Coding 仍指定首方插件、允许保留的制品摘要、信任类别和公开制品类型。职责复核采用本地架构方法 `0f9bd3f`。

相对 `ef02f8fe1`，Coding 与 Package 各净减 24 行，分别为 67,370 和 17,708 行。Harness 增加 42 行至 410,681，Hosting 14,577 行，其他生产 Python 163,260 行。新增的共享清单操作和制品绑定类型合同使系统净增 18 行至 655,888。测试源码持平。

Linux 扩展回归通过 258 项，1 项跳过。39 项历史轨迹断言在父提交与当前版本的同一环境中复现，失败项和实际轨迹均一致。3 个内置 Wheel 的字节摘要、15 项公开导出的适用签名、slots 和 pickle 路径，以及 11 项绑定与拒绝结果与父提交一致。Ruff、定向 mypy、依赖事实和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 已选插件修订的身份与保管

沿用 Harness Package Product 的现有修订选择与保管。基础插件和 Capability 共用首方身份验证，各自继续核对适用的制品摘要和声明。内置与外部数据插件的选择在捕获前统一核对当前绑定，所获句柄再次取得时沿用原类并复核已选修订。Coding 保留允许的 Capability 集合、首方插件策略和原入口及句柄类型。职责复核采用本地架构方法 `0f9bd3f`。

相对 `4736e5c71`，Coding 净减 17 行至 66,999，其中 Package 为 17,629 行。Harness 增加 10 行至 411,068。Hosting 与其他生产 Python 分别为 14,577 与 163,364 行。系统净减 7 行至 656,008，测试源码行数持平。

Linux 上真实启动与外部数据插件路线的 7 项回归通过。兼容与故障探针组及配套回归在本次版本和隔离父提交中均为 52 项通过、同一组 39 项历史轨迹断言失败。原生 Windows、macOS 和宿主运行时专项待验证。

### 已围栏 Product 的应用交接

Harness Package Product 负责从当前准入、原生 Epoch 打开、产品状态绑定与二次准入，到应用所有权交接。状态或应用绑定失败时，沿用原保管范围释放 Epoch，并在关闭也失败时保留原异常和清理说明。SDK、普通 Session 和 CLI 继续调用同一入口。Coding 提供显式 Windows 和 Worker 准入、布局、状态与运行时绑定。两平台的 Worker 来源目录和捕获参数有各自的原生约束，目录合并原型的增量超过复用收益，现有来源实现保持原样。

相对 `c74a3c7da`，Coding 减少 6 行至 76,253，Harness 增加 22 行至 403,900。Hosting 和其他生产 Python 分别为 14,577 与 162,754 行，行数持平。系统增加 16 行至 657,484，新增行数包含通用交接的类型合同。测试源码行数差值为 0。

Linux 上 55 项既有回归通过，覆盖 Runtime Resume、SDK 修复、旧产品策略重开和首次快照。75 组父提交对照保持准入、打开、绑定、关闭及故障次序。Ruff、mypy、包级依赖事实与文档检查通过。原生 Windows 与 macOS 待验证。

### 通用导入图扫描、查询与缓存

仓库级依赖事实生成器、导入图 benchmark、Coding CLI 及受授权的 Arch 工具共用 Harness Workspace Tools 的导入图引擎。该实现涵盖原生与授权 Workspace 两条源扫描、标准化事实、图投影与查询、版本化事实缓存和原子发布。沿用 Workspace Operations、Foundation 图算法和 Journal 缓存发布。Coding 保有 Capability 配置、授权、工具和 CLI 入口、原缓存路径及兼容导入。原磁盘缓存格式与版本沿用，原类型路径的 pickle 可读，新 pickle 使用 Harness 的实现模块路径。

相对 `137849c50`，Coding 减少 1,884 行至 74,369，Arch 由 3,340 行减至 1,456 行。Harness 增加 2,013 行至 405,913。Hosting 和其他生产 Python 分别为 14,577 与 162,754 行，行数持平。系统增加 129 行至 657,613，主要是六个旧导入模块的兼容声明。缓存发布探针切换到实际 owner，测试源码行数持平。

Linux 扩大回归中 698 项通过，含 65 项 Arch 用例，42 项跳过，7 项按原选择器排除。34 项缓存发布探针调整源码路径后单独复验通过。其余 17 项架构断言在精确父提交的同一位置失败。六个实现模块的语法树保持一致，35 个兼容导出和 31 个旧 pickle 全局引用均指向相同对象。五类原 CLI 查询结果与 Harness 直接调用一致，Ruff、mypy、包级依赖事实与文档检查通过。原生 Windows 与 macOS 待验证。

### Git 工作区观察与隔离租约

Harness Workspace 的现有 Git 模块负责只读观察暂存、未暂存和未跟踪的变化，沿用 Git 元数据识别、命令和字节预算以及原路径校验。只读报告与制品应用共用 NUL 分隔的 `numstat` 解析，报告对格式损坏标记为受限，制品应用拒绝损坏的路径证明。Harness Multiagent 持有 Git 租约的取得、观察、执行路径复核和退出，直接使用既有 `GitWorkspaceManager` 的制品保留和释放。

Coding 的 Hosted 工作区继续提供已注册的项目、项目工具链和选中 Transcript 的文件效果投影。Coding 的隔离租约类保留原构造签名、状态目录与权限接线。相对 `cb95a47b0`，Coding 减少 161 行至 74,208，Harness 增加 184 行至 406,097。Hosting 和其他生产 Python 分别为 14,577 与 162,754 行。系统增加 23 行至 657,636，增量来自保留 Coding 的入口与通用 Git 租约构造。测试源码行数差值为 0。

Linux 上 138 项既有运行回归与 5 项架构断言通过，覆盖真实工作树、制品捕获与应用、取消及重启恢复、Hosted 工作区和多代理。最终的租约工厂另复验 6 项，均已包含在上述 138 项中。216 组 Git 报告与 36 组制品解析的父提交对照保持返回、调用次序和失败一致。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

### Goal 计划候选与 Session 证据

Calculator、Repository 和交互任务共用 HarnessWork 的计划准备与回读。现有计划集成冻结当前依据、工作区库存、预算和已有证据，再绑定原 Session、Transcript 交接和待执行 Work。三个产品入口共用同一个执行作用域构造，实际执行、取消和回复捕获继续由既有 Work owner 完成。Coding 保留要求和动作语义、提示词、工具准入、公开兼容类型及历史制品格式。

相对 `361c9a16f`，Coding 减少 122 行至 76,341。Harness 与 Hosting 分别为 403,938 和 14,577 行，行数持平。其他生产 Python 增加 120 行至 162,696，变化位于 HarnessWork。系统净减 2 行至 657,552，测试源码行数持平。距离 Coding 的 20,000 行上限还差 56,341 行。

Linux 主回归 342 项通过，7 项按原选择器排除，覆盖冻结候选和输入字节、Calculator、Repository、交互任务、Hosted 预算、Transcript 绑定和取消。另有 61 项计划作用域故障、Session 与 Transcript 契约检查通过。Ruff、mypy、包级依赖事实和文档检查通过。Coding 内部导入仍为 112 条，Harness 和 HarnessWork 指向 Coding 的静态导入均为 0。原生 Windows 和 macOS 待验证。

### 导入图与扩展路由的循环遍历

Coding Arch 和 Harness Extension Routing 共用 Foundation 的迭代强连通分量遍历。Arch 保留边类别、循环和证据的输出规则。扩展路由保留注册顺序、冲突诊断和派发优先级，循环诊断与派发复用同一份分组排序。职责复核采用本地方法 `0f9bd3f`。

相对 `591a49600`，Coding 减少 39 行至 76,302，Harness 减少 58 行至 403,880，Hosting 持平于 14,577 行。其他生产 Python 增加 58 行至 162,754，全部位于 Foundation。系统净减 39 行至 657,513，测试源码无变化。

Linux 组合回归 252 项通过，涵盖 Arch CLI、缓存、工具、长依赖链与扩展路由。最终路由另独立复验 23 项通过，已计入前述覆盖范围。与父提交对照，3,326 组图的分组完全一致，3,072 组完整路由的派发顺序和诊断一致。组合中的 AI/Agent 导入白名单失败在父提交可复现，来源为既有的委派工具模型导入。原生 Windows 和 macOS 未执行。

### 委派工具的模型引用边界

父提交复现的 AI/Agent 白名单违规来自 `149a81db0`。委派工具通过现有 Harness 模型目录转换选中模型引用，并在同一阶段给角色默认模型优先权。既有模型规范化、CLI 参数和进程授权由原 owner 处理。

相对 `97297f73e`，Harness 增加 4 行至 403,884，系统生产 Python 增加 4 行至 657,517。Coding 仍为 76,302 行，Hosting 与其他生产 Python 持平，测试源码无变化。Linux 上完整导入边界、Coding 委派、CLI 冷启动、Harness 委派和模型目录回归 221 项通过。原白名单与 PR 门禁沿用。

### Catalog 启动后的 Plugin 发布与证据寿命

Harness Session 在延迟激活时共用原准备根和 Plugin 交接，调用 Package Product 取得已围栏选择证据。延迟图复用所属 Session 的当前 Profile 指纹、工具注册和图生命周期。普通图由同一个 Capability assembly 保管证据，保留图失败时的原异常以及清理附注。在成功路径，Product 消费者先接好访问，随后释放启动证据。Coding 保留延迟条件、LSP 配置、工具范围及实际访问绑定。Catalog 的原子发布和回滚已有 Harness owner，沿用该事务。

相对 `149a81db0`，Coding 净减 39 行至 77,410，Harness 增加 59 行至 403,764，Hosting 与其他生产 Python 的行数差值为 0，系统生产 Python 增加 20 行至 657,562。增加的代码包括共用的延迟图入口和证据交接。测试源码行数差值为 0。迁移前后 32 组延迟保管及 24 组普通图的对照结果一致。

Linux 上 18 项定向回归通过，包括普通 Catalog 提交失败、注册回滚、围栏撤销和历史重开。最终的延迟工厂另有 3 项通过，覆盖激活、历史重开和关闭重试，已包含在上述回归用例中。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 与 macOS 未执行。

### Capability 与 Continuity 的审批日志

两条 Definition 批准入口沿用各自的产品准入，批准提交直接使用 Harness Execution Journal 对当前读到的版本做比较并写入。Capability 批准接口复用已有的 Definition 与 Activation 合同。Resume 的 Definition 和 Activation 原生日志共用登记与封闭步骤，按原次序验证各自的错误与版本。Coding 保留批准来源、主体规则、产品错误和原路径。

相对 `4a58cb603`，Coding 减少 12 行，Harness 增加 10 行，Hosting 和其他生产 Python 无变化，系统减少 2 行。既有 Linux 回归 107 项通过、2 项跳过，覆盖 LSP 启动、Continuity 重启、Resume 登记与封闭、两套原生日志的版本和错误处理。测试源码无变化，原生 Windows 与 macOS 未执行。

### Goal 验证命令与 Session 证据交接

Calculator 和 Repository 直接复用 HarnessWork 的 Python 验证命令准备，保持 `-I -S`、工作区约束、命令身份和证据格式。Goal 路线共用 Session 验证证据入口。没有 Transcript 时保留原操作和执行器，存在 Transcript 时继续核对其身份后登记。

相对 `2be95d48b`，Coding 减少 25 行，Harness 和 Hosting 无变化，其他生产 Python 增加 25 行，位于 HarnessWork。系统生产 Python 和测试源码的差值均为 0。Linux 上 145 项既有回归通过，覆盖 Calculator、Repository、Hosted Goal、交互命令和 Transcript 交接。原生 Windows 与 macOS 未执行。

### Goal 会话准入与命令交接

HarnessWork 的现有 Session Goal 保管层统一处理独立打开与附着失败后的回收，沿用 Coding 的原失败类型并保留待清理 owner。附着初始化和交互式建 Goal 共用 Session 候选租约。交互式建 Goal 在原刷新、租约复核及调用方复核后才写入原日志。

已接管的 Goal 由同一个 owner 推进 Work、释放未提交的准备项并读取当前评估。前台输入与 Work 预约使用同一份 Coding 阶段规则，仍只允许原运行中的 repair Work 接收附加输入。Coding 保留规划与验收政策、报告、直接写入的产品准入和公开类型。职责复核采用本地架构方法 `0f9bd3f`。

相对 `8643b069e`，Coding 减少 88 行至 73,977，Harness 和 Hosting 分别为 406,282 与 14,577 行，行数差值为 0。其他生产 Python 增加 116 行至 162,870，全部在 HarnessWork。系统生产 Python 增加 28 行至 657,706，测试源码行数差值为 0。

Linux 首轮 36 项回归通过。输入阶段共用后复验其中 14 项，另有 3 项 Repository 幂等、委派和冷读回归及 1 项依赖边界检查通过。116 组父提交对照核验创建租约、失败清理、推进、评估和输入准入的结果及次序。Ruff、mypy、生成依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

同一基线上试过把离线首次围栏和重放交给新的编排入口。CLI 减少 19 行，系统增加 26 行，新增主要为产品操作接线。原型已撤回，Package Product 现有快照与重放 owner 继续承担执行。

### Resume 历史记录读取

V1 和 V2 Activation Attempt 共用 Harness Transcript 对扩展记录的读取、字段解码及记录身份核验。两版 Runtime Binding 共用记录和载荷证明，V2 历史投影也直接使用 V1 读取器。Coding 保留版本选择、尝试与绑定的配对、原记录类型和公开错误。原有字段、身份、父记录和失败优先级沿用。

相对 `75dddcc9a`，Coding 减少 40 行，Harness 增加 39 行，Hosting 和其他生产 Python 无变化，系统减少 1 行。Linux 上 192 项既有回归通过。另对照基线执行了 33 项历史记录输入，逐项比对返回数据或异常类型及消息。测试源码无变化，原生 Windows 与 macOS 未执行。

V1 独立扫描和 V2 兼容扫描共用旧 Binding 与历史 intent 的关联。V2 继续在配对前阻止旧 Binding 结算新 intent。Harness Transcript 负责从历史路径验证记录、载荷摘要和唯一输入，Hosted 模型结果观察沿用原入口与版本标签。Coding 持有产品版本准入、原名义记录和错误。

相对 `4fcd068a5`，Coding 减少 31 行至 74,177，Harness 增加 31 行至 406,128。Hosting 和其他生产 Python 分别为 14,577 与 162,754 行，系统生产 Python 为 657,636 行。系统、Hosting、其他生产 Python 和测试源码的行数差值为 0。

Linux 既有回归 276 项通过，覆盖恢复发布、首条输入、旧版记录、未来版本和历史模型结果。保留原查找入口后复验的 69 项包含在上述回归范围内。130 组 Binding 与 intent 校验及 676 组输入查找与父提交一致。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

### Package 精确修复与入口交接

Harness Package Product 接管从修复操作准入、工作区身份复核、围栏应用保管，到临时运行时创建、检查、结算和释放的完整流程。单独检查与随后修复共用 staging 或 published 的预检，检查路径在选择修复决定前返回，精确 handoff 仍避开常规激活。Coding 提供工作区和产品绑定、POSIX 开放条件、输入大小上限，以及原 SDK 类型和错误。

CLI 和终端命令接入 Harness CLI 的 Package 操作组件。SDK 与 RPC 共用同一份检查点和结算结果投影，RPC 保留产品范围、操作身份、结果字段和安全错误码的入口检查。原命令名、参数、结果键、退出状态和各路拒绝顺序沿用。

相对 `92131e2f2`，Coding 减少 112 行至 74,065，Harness 增加 154 行至 406,282，系统生产 Python 增加 42 行至 657,678。Hosting 和其他生产 Python 分别为 14,577 和 162,754 行，行数差值为 0。测试源码行数差值为 0。

与父提交对照 261 组。覆盖 11 个动作各入口的返回、异常和关闭顺序，CLI 与 RPC 的序列化输出，以及 SDK 名义类型、签名、slots 和 pickle 数据。职责复核采用本地架构方法 `0f9bd3f`。

Linux 既有回归 70 项通过，涉及工作区换代、运行时工厂失败、各入口的中断重接和回执重放。依赖边界与已安装入口 3 项检查通过，三个旧模块路径均解析到原模块。Ruff、mypy、生成依赖事实及文档检查通过。原生 Windows 与 macOS 待验证。

### 插件预览的只读设置证据

Harness Plugin Management 持有当前预览和支持状态所用的围栏证据读取。SDK、CLI、RPC 通过现有 Coding 入口读取。共享层负责工作区复核、设置前后读取、原读错误映射和过期标记。支持状态继续按原顺序核对 Product 策略、权威与设置版本。Coding 保留组合准入、设置来源、具体只读 Product owner 和原错误类型。

相对 `7eecf3a3a`，Coding 净减 64 行至 73,913，Harness 增加 115 行至 406,397。Hosting 和其他生产 Python 分别为 14,577 与 162,870 行，行数差值为 0。系统生产 Python 增加 51 行至 657,757。主要成本为共享读取接口及保留的产品接线。测试源码行数差值为 0。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 33 项通过，覆盖实际围栏上的 SDK、CLI、RPC 预览、支持状态、读设置和工作区换代。另有 2 项依赖检查和 228 组父提交对照通过，核对调用次序、异常类型及原因、结果、签名和 slots。Ruff、mypy、生成依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

Harness Plugin Management 在现有支持证据模块依次读取管理状态、当前预览、管理状态和预览 owner 版本，再给有变化的证据加上过期标记。CLI、TUI 和本地发现仍经原只读 SDK 进入同一流程。Coding 绑定工作区、组合选择、产品身份和修复建议，保留原调用标识和错误。

相对 `b22f4cf54`，Coding 减少 8 行至 67,160，全部来自 Plugin Manager。Package 17,675 行，Harness 增加 3 行至 410,995，Hosting 14,577 行，其他生产 Python 163,265 行。系统减少 5 行至 655,997，测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

13 组父提交对照核对读取顺序、调用标识、版本变化标记及各读取阶段的首个错误。Linux 既有回归 22 项通过，覆盖支持状态、本地发现、真实围栏 Product 和 CLI 受管修复。Ruff、定向 mypy、依赖事实和文档检查通过。原生 Windows、macOS 和宿主运行时待验证。

### Windows 私有数据确认回执

Harness Plugin Management 持有现有原生确认回执的写入、已存在回执复核、中断重放、发布后回读及只读查询。Coding 保留 Installation 与确认命令准入、目标目录和回执名，以及原产品围栏接线。预览与确认共用同一份目标观察，确认中两次世代检查各自重新读取 Product 状态根。删除与恢复共用移除证明，恢复继续核对原 Desired 历史代次。

相对 `e4a4b5a7f`，Coding 减少 33 行至 73,880，Harness 增加 24 行至 406,421，系统生产 Python 净减 9 行至 657,748。Hosting 和其他生产 Python 分别为 14,577 与 162,870 行，行数差值为 0。原确认对照探针跟随实际 I/O 入口，测试源码净增 2 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 129 项通过，另有 2 个原生 Windows 用例跳过。15 组独立父提交对照覆盖状态根复读、锁与描述符顺序、回执字节、覆盖拒绝、中断重放及过期目标。原生 Windows 和 macOS 待验证。

### Hosted 托管执行租约

AppHost 的前台 Session 租约负责绑定托管选择的 scope，并在执行接管时复核原 Runtime、租约、Session 和控制句柄。创建租约与取得执行权共用 scope 投影。Coding 保留 Profile 的启用条件、工作区准入和执行适配器选择，沿用原租约名义类型和字段。

相对 `e9afe5e5c`，Coding 减少 46 行至 73,834，其他生产 Python 增加 52 行至 162,922，全部位于 AppHost。Harness 和 Hosting 分别为 406,421 与 14,577 行，行数差值为 0。系统生产 Python 增加 6 行至 657,754。既有架构断言更新所属模块，测试源码净减 3 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 回归 76 项通过、1 项跳过。13 项架构断言通过，两项在父提交和候选同处失败，分别涉及 G11 原桥接导入预期和 G12 的 Foundation 依赖。独立复验本批的导入及默认入口隔离断言通过。28 组父提交对照覆盖拒绝优先级、同 ID 替换、控制句柄、关闭状态及租约访问顺序。原生 Windows 和 macOS 待验证。

### Hosted 与 Embedded 恢复计划的请求与缓存

Harness Session 的既有计划槽持有后台计划的基线计算、预算和 Resource owner 校验、提交及缓存复核。前后台调用共用配置入参生成，按原顺序取得 subject 和 Policy 摘要。Coding 保留组合比较、领域输入、历史解码、计划与配置的名义类型及产品错误。

相对 `9c619dec9`，Coding 减少 51 行至 73,783，Harness 增加 70 行至 406,491。Hosting 和其他生产 Python 分别为 14,577 与 162,922 行，行数差值为 0。系统生产 Python 增加 19 行至 657,773，测试源码行数差值为 0。整份计划构造原型净增 106 行，采用现有计划槽后撤下了重复的启动和缓存包装。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 105 项通过，含 21 组计划槽轨迹，覆盖请求合并、预算拒绝、过期、取消及重试。独立父提交对照核验四类配置调用，参数顺序、错误、字段、slots 和 pickle 字节一致。两项依赖检查、Ruff、mypy、生成依赖事实与文档检查通过。原生 Windows 与 macOS 待验证。

### 能力插件批准后的 Catalog 与 Provider 装配

Harness Session 的既有装配器接管旧管理态与围栏态的批准后流程。它补齐 Catalog owner，投影 Store owner，从已批准候选中按产品声明绑定首选 Provider，并编译组合。围栏态先核对 Provider 策略，旧管理态先补齐 Catalog owner。Coding 保留批准决策、LSP 与 Arch 配置、Provider 声明、Store 证据投影及原产品错误类型。

相对 `4c6c5b366`，Coding 减少 54 行至 73,729，Harness 增加 64 行至 406,555，系统生产 Python 增加 10 行至 657,783。Hosting 和其他生产 Python 分别为 14,577 与 162,922 行，行数差值为 0。测试源码行数差值为 0。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 118 项和独立依赖检查 2 项通过。52 组父提交对照覆盖旧管理态、有无 Base 的围栏态和 Resume，核对选择、编译及多个步骤同时失败时的错误优先级。Ruff、mypy、生成依赖事实与文档检查通过。原生 Windows 与 macOS 待验证。

### Hosted 延迟恢复的接管与关闭

AppHost 现有延迟控制桥持有会话迁移锁和关闭任务。它串行协调激活、模型及推理级别修改和关闭，在接管失败后保留原清理句柄，按原顺序结算活跃 Session 或未激活历史，再关闭后台计划。Coding 继续复核当前主体，提供原 Writer 及历史刷新，保留批准、产品错误和会话类型。

相对 `7a6250134`，Coding 减少 27 行至 73,702。其他生产 Python 增加 47 行至 162,969，全部位于 AppHost。Harness 和 Hosting 分别为 406,555 与 14,577 行，行数差值为 0。系统生产 Python 增加 20 行至 657,803，测试源码行数差值为 0。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 123 项通过、1 项跳过，另有 3 项 AppHost 依赖检查通过。10 组父提交对照覆盖活跃和未激活会话的模型设置、关闭失败后的重试、等待者取消及设置与关闭争用。真实历史候选探针通过原 Catalog 和 Product 工厂打开延迟绑定，并发关闭后原 transcript 的字节与发现记录一致。Ruff、mypy、生成依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

### 旧管理态的启动租约、启用迁移与 GC 写入图

Harness Package Product 统一决定何时取得启动租约，以及谁能在失败时释放新取得的租约。普通 Session 的生命周期、插件管理命令和 Continuity 使用同一规则。Continuity 按原时点把租约交给设置兼容写入器或安装恢复，已存在的共享租约仍由原 owner 保管。只读管理入口继续使用独立的只读装配。

Harness Plugin Management 的既有装配器执行旧启用状态迁移和 GC 写入图检查，直接复用原日志、协调锁和 GC gate。启用迁移与首方默认安装共用工作区 scope 校验，GC 维持 Desired、Instance、Package 的封存次序。Coding 保留产品策略、稳定错误、路径和公开生命周期类型。公开方法可经原类型与历史模块路径调用。

相对 `b5fd77add`，Coding 减少 56 行至 73,646，Harness 增加 36 行至 406,591，系统生产 Python 减少 20 行至 657,783。Hosting 和其他生产 Python 分别为 14,577 与 162,969 行，行数差值为 0。测试源码行数差值为 0。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 128 项通过、5 项跳过，另有 2 项 Harness 依赖检查通过。111 组父提交对照覆盖租约平台分支、失败回滚、GC 锁与封存顺序，以及迁移请求和错误优先级。生命周期类型的 slots、原方法签名和历史方法 pickle 引用通过核验。Ruff、mypy、生成依赖事实及文档检查通过。原生 Windows 与 macOS 待验证。

### POSIX 私有数据日志的共同读写

删除、恢复、恢复结果确认和备份到期共用 Harness Journal 的绝对路径绑定、已持锁 JSONL 配置和重复键拒绝。各事务保留原有路径实体检查、锁次序、历史相位和条目限制。恢复两条路径继续拒绝不完整的尾部，删除和到期仅在持写锁的路径上修复。Coding 保留原日志名称、记录类型、编解码器和产品错误。

相对 `607fac509`，Coding 减少 8 行至 73,638，Harness 减少 2 行至 406,589，系统生产 Python 减少 10 行至 657,773。Hosting 和其他生产 Python 分别为 14,577 与 162,969 行，行数持平。测试源码行数持平，职责复核采用本地架构方法 `0f9bd3f`。

Linux 私有数据专项回归 72 项通过，包含真实 CLI、SDK、恢复重放、只读限制和冻结历史错误顺序。Journal 回归 27 项通过、1 项跳过，Harness 依赖边界 2 项通过。Ruff、mypy、生成依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

### Arch 的查询执行与 Provider 生命周期

Harness Import Graph 接管直接工具与 Workspace Provider 的查询执行，包括根路径检查、查询边界、结果裁剪、按授权 Facet 读取、缓存扫描和本代诊断。分析 Facet 与工具 Facet 执行同一段 Workspace 扫描操作。Coding 保留工具声明、可导入的 SDK 类型、插件配置及缓存策略，使用专用 Facet 类型维持现有 Bundle 释放范围。两个入口各自保留原取消检查和错误顺序。

相对 `a0fc01a09`，Coding 减少 341 行至 73,297，其中 Arch 从 1,456 行降至 1,115 行。Harness 增加 357 行至 406,946，系统生产 Python 增加 16 行至 657,789。Hosting 和其他生产 Python 分别为 14,577 与 162,969 行，行数持平。净增长包含保留原类型和对现有分析器的接线。测试源码持平，职责复核采用本地架构方法 `0f9bd3f`。

Linux 的 Arch 回归 65 项通过，涵盖 CLI、工具授权、虚拟 Workspace、取消和缓存。17 项父提交对照覆盖结果裁剪、错误顺序、工具 schema、公开类型与绑定方法的 pickle 往返，以及混用和释放后的 Facet。另有 2 项 Harness 依赖边界通过。Ruff、mypy、生成依赖事实与文档检查通过。原生 Windows 与 macOS 待验证。

### 双平台 Worker CLI 分派与 Product 保管

Linux 和 Windows 的原生命令由 Harness Worker CLI 操作器创建根解析器，并在已打开的 Product 上统一完成类型准入、命令分派和关闭。Linux 的只读状态与两平台的惰性制品捕获保留独立入口，Coding 提供产品命令、原错误与当前部署的 Product 工厂。

相对 `a7683a0f6`，Coding 减少 14 行至 73,283，Harness 增加 12 行至 406,958，系统生产 Python 减少 2 行至 657,787。Hosting 和其他生产 Python 分别为 14,577 与 162,969 行，差值为 0。测试源码持平，职责复核采用本地架构方法 `0f9bd3f`。

Wheel 目录和制品校验已由 Package Product 与 Resources 持有。备份拓扑的原生保管共用现有读取器，将其外层再封装的原型增加了系统代码，最终保留现有启动与授权接线。

Linux 受管回归 105 项通过，覆盖真实子进程的空暂存修复、只读状态和候选更新。24 项父提交对照以及 2 项 Harness 依赖检查通过。Ruff、mypy、生成依赖事实和文档检查通过。原生 Windows 用例跳过，Linux host-runtime 路线按选择器排除，原生 macOS 未执行。

### 独立导入图命令与查询去重

Harness CLI 接管独立导入图命令的解析、扫描、JSON 输出和违规退出检查。命令与模型工具从同一份导入图值域生成选项和 schema。摘要与边界查询直接使用已生成的违规证据，其他查询只检查是否存在匹配，复用同一套边界判定。同步分析器每次扫描只验证一次事实。Coding 保留模块入口、公开调用签名和原有磁盘缓存路径。

相对 `7816464a6`，Coding 减少 168 行至 73,115，其中 Arch 从 1,115 行降至 947 行。Harness 增加 202 行至 407,160，系统生产 Python 增加 34 行至 657,821。Hosting 和其他生产 Python 分别为 14,577 与 162,969 行，行数持平。系统增量包含原入口接线、通用参数值域和无需物化证据的边界检查。测试源码持平，职责复核采用本地架构方法 `0f9bd3f`。

Linux Arch 回归 65 项通过。23 项本地对照及去重检查涵盖帮助、参数错误、各种查询的 JSON 与退出码、默认缓存与刷新，以及扫描和违规证据的执行次数。模块入口与仓库脚本在真实源码上输出相同的 JSON 和违规退出码。另有 2 项 Harness 依赖边界通过，Ruff、mypy、生成依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

### Hosted 会话呈现和关闭

AppHost 在既有会话呈现组件中统一管理标题生成、快照和事件投影、用户选择及审批应答。普通会话从持久记录或内存读取原有证据，关闭时依序结算 Goal、用户选择、审批、标题和 Session。延迟会话在激活前呈现已准入的历史，激活后沿原绑定取得实时视图，保留首条已提交输入的事件优先级。Coding 提供名义 DTO、标题启用策略、Goal 接线和恢复准入，延迟会话沿用既有的切换和清理控制。

相对 `63ba9b9ab`，Coding 减少 140 行至 72,975，Harness 为 407,160 行，Hosting 为 14,577 行，后两者持平。其他生产 Python 增加 209 行至 163,178，增量在 AppHost。系统生产 Python 由 657,821 行增至 657,890 行，差值为 +69。增量包含现有名义类型和两个入口接入所需的类型参数与配置。三处既有架构清单随私有入口迁移更新，测试代码净增 1 行。

Linux 上 95 项不同的 Hosted 用例通过，覆盖持久记录和内存视图、标题重试、审批、恢复、执行取消与关闭。其中一项用户选择用例在组合回归中超时，独立复跑通过。1 项原生 Windows 用例跳过。48 项架构检查通过，另有 4 项在隔离的父提交快照复现相同失败，涉及 AppHost Core 的 Foundation 依赖、已有投影类型导入及 G11 适配器导入清单。Ruff、mypy、生成依赖事实和文档检查通过。原生 Windows 与 macOS 未执行。

Hosted Method 与 Goal 直接使用 AppHost 既有会话投影，沿用 HarnessWork 的运行、计划和日志读取入口。Goal 批次按原操作或已确认回执关联，轻量进度只读原运行及已确认的记录，遇到未确认记录时跳过取消历史。Coding 保留查询准入、业务验证和仓库步骤脱敏。职责复核采用本地架构方法 `0f9bd3f`。

相对 `b78058340`，Coding 减少 72 行至 67,035，减少量全部来自 Hosted。Package 为 17,665 行。Harness 和 Hosting 分别为 411,076 和 14,577 行。其他生产 Python 增加 99 行至 163,364，增量在 AppHost。系统增加 27 行至 656,052，包含两个已有入口共用的投影接口和类型约束。既有架构清单净增 16 行，反映调用方和投影合同归属。

Linux 上 89 项 Hosted 回归通过，覆盖 Method、Goal、仓库投影、确认缺失、取消和轻量进度。4,608 组父提交受控对照的输出和读取顺序一致。Ruff、定向 mypy、包级依赖和文档检查通过。架构检查 15 项通过，另有一项因父提交已有的 AppHost Core 对 Foundation 的依赖失败。原生 Windows、macOS 和宿主运行时待验证。

### Base Workspace 工具包注册

旧管理态及已围栏 Product 共用 Harness Session 的 Workspace 工具包注册。Harness 持有一次性绑定、准入校验、操作捕获、按原顺序暂存、失败回滚和代次失效。LSP、Arch 和 Base Tool 复用同一处注册端口校验和一次性绑定规则。Coding 保留工具包名、工具清单、定义工厂及产品错误。Workspace 使用已有的六个 facets 合同，保留强制依赖、版本和准入记录里的原顺序。

相对 `23ea3d5bd`，Coding 减少 79 行至 72,896，Harness 增加 67 行至 407,227，Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统生产 Python 净减 12 行至 657,878，测试源码行数持平。八组父提交对照覆盖 Linux 和 Windows 配置、每种配置的正常注册和三处故障点，检查 slots、无效端口、重复绑定、回滚和退休条件。

Linux 上共 49 项既有用例通过，覆盖首次启动、重试、Catalog 刷新、真实 LSP 和 Arch 注册、CLI 设置交接、模拟 Windows Shell 及依赖架构。Ruff、mypy、生成依赖事实和文档检查通过。原生 Windows 与 macOS 未执行。

按本批后的 AST 重新统计，Coding 中函数体语句的物理跨度为 31,182 行，含语句内部空行与注释，排除函数签名和首段文档字符串。函数体外还有 41,714 行，包含导入、API 签名、记录定义和模块级装配。Package Worker 的 110 个文件共 9,917 行，其中函数体跨度为 1,722 行。启动装配的 Composition 有 8,156 行，其中函数体跨度为 4,318 行。达到 20,000 行需要以能够退出的整条能力和模块为单位核算，并逐项证明兼容入口与记录是否需要单独实现。这组分布用于排序，实际可迁移量仍以调用方和合同验证为准。

### 双平台私有数据恢复与过期命令

Harness Package CLI 接管恢复计划的指纹接受、执行与输出，以及备份过期的指纹接受、独立确认记录读取和结果投影。两平台使用同一个命令实现。POSIX 在读取计划前取得 Product，恢复继续按实际 Installation 校验计划。Windows 在操作开始前绑定候选 Client，由原 Client 按命令取得相应 Product 权限。Windows 复用已有的目录身份读取，保留严格路径和身份复核的顺序。Coding 保留记录编解码、产品错误和操作员身份。

相对 `8e52b6603`，Coding 减少 23 行至 72,873，Harness 增加 41 行至 407,268，Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统增加 18 行至 657,896，增量来自共享执行所需的记录类型与作用域接线。24 组父提交对照覆盖两平台的成功与拒绝结果、Product 打开、计划和确认读取、操作员身份、命令调用和回收顺序。仓库测试源码行数持平。

Linux 上 24 项既有回归通过，覆盖真实 POSIX CLI 的预览、删除、恢复、独立确认及过期重放，Windows 命令绑定与原生日志合同，以及 Harness 依赖环检查。Ruff、mypy、生成依赖事实和文档检查通过。原生 Windows 与 macOS 未执行。

### Session 恢复规划与历史视图

CLI 的恢复配置、Continuity 的后台规划和提交前的前台重新核验，统一由 Harness Session 管理。已有的 Resource 规划任务继续负责请求合并、优先级提升和资源寿命。Harness 复用同一份预算校验，保留显式后台启动和配置入口原有的错误顺序。已有 Session 运行时也保管历史视图的上下文，核对调用 Root、原发现路径、会话身份和选中分支内容。在创建 Writer 前以及原保留操作的准入点复核视图。Coding 提供原计划与预览类型、批准主体、Product 代次和恢复错误。

相对 `3ad9c039e`，Coding 减少 147 行至 72,726，Harness 增加 220 行至 407,488，Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统增加 73 行至 657,969。新增成本主要来自类型契约、已有运行时内的配置接线和产品错误映射。Coding 中的规划协调与视图保管实现已由 Harness 接管。测试源码行数持平。

Linux 上 199 项既有回归通过，覆盖原历史预览、Embedded 批准、保留候选、首条输入与依赖边界。最终规划实现另通过 53 项规划、历史读结算及历史契约回放检查，含与前一组重叠的规划用例。35 组父提交对照保留了配置拒绝、视图撤销、跨 Root 拒绝和失败顺序，并检查无效协程返回的清理。Ruff、mypy、生成依赖事实与文档检查通过。原生 Windows 与 macOS 未执行。

Harness Transcript 的既有 Catalog 持有连续性预览的证据核对。先核对独立读取的头部是否属于所选会话，再读取完整历史或现有的有界尾页，比较头部与来源指纹。空尾页只保留头部。Coding 沿用原 Runtime 或独立读取器，决定历史文字、后续恢复规划和产品提示。取消时仍等待原生读取结算，尾页只用于展示。

相对 `e5ed808e3`，Coding 减少 43 行至 67,117，Package 为 17,675 行。Harness 增加 45 行至 411,040，包含证据核对和两个共用的只读类型约束。Hosting 14,577 行，其他生产 Python 163,265 行，系统增加 2 行至 655,999。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 75 项既有回归通过，覆盖 Continuity、Embedded 历史读取和 Hosted Catalog。剪贴板预览用例在创建临时 Product 时遇到 `/tmp` 配额，保持受管测试目录不变，单次改用已批准的私有磁盘 `TMPDIR` 后通过。24 组父提交对照覆盖读取顺序、来源变化、尾页、显示和失败。原生 Windows、macOS 与宿主运行时待验证。

### Linux 与 Windows Worker 命令注册

Linux Worker Native 和 Windows Worker Candidate 使用同一处 Harness CLI 参数注册，沿用现有制品、放行、审批和恢复命令的执行 owner。保留平台各自的公开命令顺序、参数要求、帮助、退出码与候选准入。Linux 的 `candidate-status` 仍走无修复权限的只读投影。Coding 继续绑定产品批准、资料来源和平台进入条件。

相对 `817aded11`，Coding 减少 89 行至 72,637，Harness 增加 83 行至 407,571，Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净减 6 行至 657,963，仓库测试源码行数持平。80 组父提交对照覆盖两套入口的顶层帮助、48 个子命令帮助、26 个缺参拒绝、缺少子命令和未知子命令。输出、错误输出和退出码一致。

Linux 上 21 项既有检查通过，包含 Worker CLI、跨进程回收、Checkpoint 历史合同和依赖环检查。1 项原生 Windows 检查跳过，1 项需要 Host runtime 的 Linux 检查由现有选择条件筛除。Ruff、mypy、生成依赖事实与文档检查通过。

复查私有数据的 29 个 Coding 文件共 4,705 行，其中函数体语句覆盖 1,560 行。备份归档执行、恢复事务、只读租约与保留视图已由 Harness 负责。后续盘点先区分这些已共享路径和剩余的产品状态绑定、记录及历史格式，再核算可以整体退出 Coding 的实现量。

### 首次围栏的旧状态审阅

Harness Package Product 的现有快照读取和 Inventory 所有者统一处理 builtin-only、disabled-only 和已移除本地安装的已围栏审阅。三条入口按各自原有顺序核对原 Settings 路径、首次围栏、快照目录清单、冻结 Source 和安装历史，交付前复核原 epoch。旧安装移除保留版本 1 与版本 2 的条件，并在首次围栏前由同一移除证明检查原安装已全部退出。Coding 保留支持范围、冻结 Source 的产品规则、原记录类型和错误。

相对 `142276acf`，Coding 减少 88 行至 72,549，Harness 增加 155 行至 407,726，Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统增加 67 行至 658,030。已共享的冻结快照读取和移除历史证明沿用原实现，增量来自把三条审阅接到同一证据接口并保留失败顺序。仓库测试源码行数持平。

最终代码在 Linux 上通过 54 项定向回归，覆盖已移除安装、builtin-only 的删除重放、disabled-only、冻结 Source 和依赖边界。51 组父提交对照核实了真实检查顺序、错误及其原因、版本选择和返回记录。补充扩大回归通过 73 项后停止。Ruff、mypy、生成依赖事实与文档检查通过。原生 Windows 与 macOS 未执行。

### Worker 回执与检查点准入

POSIX 和 Windows 的回执共用 Harness Package Product 的策略派生与载荷读取。POSIX 先核验原生证明再读 Session discovery，Windows 保留相反顺序。两平台保留各自的回执写入、权限验证和读取期间的锁。Coding 提供原产品策略、载荷与历史记录的名义类型。原有载荷构造器继续在调用时解析。

同一 Package Product 所有者现在负责 POSIX 检查点的读取、普通发布、中断修复和尾部回滚。它在创建历史绑定前核实精确的 Product 和 attempt，取得原生静默租约及 GC 写锁后再验证封闭证据。内部历史审核和公开检查点读入口共用同一绑定读。历史编解码、写入边界、修复拒绝和原公开方法签名沿用。

相对 `0e77540bc`，Package 与 Coding 各减 49 行，分别为 22,591 和 72,500 行。Harness 减少 28 行至 407,698 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净减 77 行至 657,953 行。测试源码行数持平。

Linux 回执及产品激活回归 251 项通过，检查点、V2 转换、历史记录和依赖边界 51 项通过。16 组父提交对照核对两平台的派生、错误优先级和端口调用顺序。Ruff、mypy、生成依赖事实与文档检查通过。原生 Windows 与 macOS 待验证。

### POSIX Worker V2 历史生命周期

六个原 Product 入口共用 Harness Package Product 绑定，覆盖 V1 封存、V2 预检、暂存、回滚、owner 提交与退休。三条需要重新取得历史证明的路径共用原生锁内复核。预检和暂存保留锁内 cutoff 检查，提交仍在首次取得锁前拒绝无效 cutoff。锁和文件发布顺序、独立退休权限、幂等提交和历史名义类型保持原合同。

相对 `c23832970`，Package 与 Coding 各减 59 行，分别为 22,532 和 72,441 行。Harness 增加 30 行至 407,728 行，保管六个入口共享的产品准入和锁内复核。Hosting 为 14,577 行，其他生产 Python 为 163,178 行。系统净减 29 行至 657,924 行。仓库测试源码行数持平。

Linux 既有回归 161 项通过，覆盖锁内准备、首次发布、重放、封存、删除债务与依赖边界。54 组父提交对照核实六个入口的正常路径、无效 Product、cutoff、Linux 平台准入、失败顺序和 release 顺序。Ruff、mypy、生成依赖事实与文档检查通过。原生 Windows 与 macOS 待验证。

按同一 AST 口径复核剩余 Worker 历史与记录组。36 个文件共 3,145 行，其中函数体语句跨度为 466 行，函数体外的导入为 688 行，声明有 34 个 dataclass。整个 Package 的函数体语句跨度为 5,612 行。即使按全部函数体可退出估算，仍有 16,920 行源码，离 2,000 行上限还有 14,920 行。后续按完整产品合同复核记录定义、重复导入与装配、兼容入口及其真实消费方。

### POSIX 五流的记录绑定

退休预览持有检查点和锚的类型，检查点持有快照类型。流切换持有单一的五流语义基线顺序，准备记录、发布、回执及各日志回放沿同一记录类型关系读取。准备、清理和退休通过既有历史读取器取得同一准备日志。Coding 保留原名义类型、字段、导入路径及冻结的记录编码。

相对 `368569730`，Package 与 Coding 各净减 25 行，Harness 净减 7 行，系统净减 32 行。Hosting、其他生产 Python 和测试源码行数持平。

Linux 上 1,000 项五流发布、历史值和回执回放回归通过。另有 213 项历史证据、注册恢复、准入变更和原生 CLI 的非宿主测试通过。注册恢复的旧注解探针在父提交与候选上结果一致，均与冻结样本存在一处注解差异。Ruff、mypy、依赖边界和文档检查通过。带宿主 Worker、原生 Windows 与 macOS 路线未执行。

### Windows Worker 历史记录与回放

六套 Windows Worker 语义记录直接使用 Harness Worker History 的校验与回放。源快照、历史准备、包引用和检查点同样复用原 owner 的方法。准备记录和检查点共用源快照编解码，检查点流顺序取自现有历史文件清单，Package Product 的实际读写入口统一调用这些方法。Coding 保留原名义类型、字段、slots、批准类型和历史模块路径。

相对 `24daab290`，Package 与 Coding 各减 172 行，分别为 22,360 和 72,269 行。Harness 增加 78 行至 407,806 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净减 94 行至 657,830 行。测试源码行数持平。

Linux 上 Windows 历史与依赖边界回归通过 284 项，覆盖六套语义记录、源快照、准备、包引用、检查点、历史回放和冻结 wire/pickle 样本。原生 Windows 与 macOS 待验证。

### Windows Worker 恢复与退休的历史绑定

崩溃恢复、清理证明、阶段审阅与退休、孤儿检查和包 GC 复用 Harness Package Product 的同一历史所有者。移除重复的库存、回执、Supervisor、激活和原生历史绑定，以及两层独立转发。孤儿审阅仍传播 Job 观察错误。GC 仍将观察错误记为未知，并只接受明确的 Job 缺席。运行时租约、GC 门和根目录的顺序沿用原操作契约，预览与退休分别保留只读和写权限。

相对 `ff03db0da`，Package 与 Coding 各净减 57 行，Harness 净减 54 行，系统净减 111 行。Hosting 和其他生产 Python 行数持平，现有测试故障注入改接实际历史所有者，测试源码净增 3 行。

Linux 上 312 项 Windows 行为合同和依赖测试通过，3 项跳过，1 项按非宿主选择器排除。13 个 Coding 模块的 37 个公开可调用项与父提交的签名、身份、字段与 slots 一致，冻结的记录和故障探针通过。原生 Windows 和 macOS 路线待验证。

### Windows Worker 阶段审阅与退休回执

完整、崩溃、部分和仅预留四种阶段审阅共用 Harness Worker History 的字段定义与记录遍历，完整审阅的公开字典由同一 schema 生成。退休回执使用同一 Worker 历史 owner 提供的字段和编解码。Package Product 对部分阶段的初次审阅和退休重查采用同一债务条件。Coding 的产品错误、指纹域、构造签名、slots、字段及旧 pickle 路径保留。

相对 `769409026`，Package 和 Coding 各净减 73 行，分别为 22,287 和 72,196 行。Harness 增加 9 行至 407,815 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净减 64 行至 657,766 行。既有退休轨迹探针增加 5 行，将模拟读取接到实际回执端口。

有 32 项退休轨迹在未改动的父提交上同样失败。修复测试接线后，父提交与候选的 79 项轨迹全部通过，沿用原冻结样本。其他定向回归通过 514 项。另有 6 个记录样本与父提交的字段顺序、构造签名、slots、pickle、字节与无效输入结果完全一致。原生 Windows 与 macOS 待验证。

完整、部分、预留和崩溃阶段的离线审阅在 Harness Package Product 共用租约静默与 GC 读锁。预留结算和正常退休使用同一入口校验精确 Product 与记录类型，随后沿原写入路径复查。未启动退休的保留记录和入口共用原生修订要求。各阶段保留原错误、还原证据和收据顺序。职责复核采用本地架构方法 `0f9bd3f`。

相对 `8c21a90af`，Coding 和 Package 各减少 6 行，分别为 67,016 和 17,646 行。Harness 增加 10 行至 411,058，Hosting 14,577 行，其他生产 Python 163,364 行，系统增加 4 行至 656,015。C54 的既有精确导入清单同步记录 24 处此前已完成的共享记录编解码接入，并移除 4 处已退出的旧导入。测试源码净增 20 行。工作流、触发范围和检查逻辑沿用原规则。

Linux 上 510 项既有行为与架构测试通过，包含 C54 全部 7 项。48 组父提交对照覆盖审阅拒绝、锁进入与退出、活动租约和失败顺序。Ruff、定向 mypy、包级依赖清单和文档检查通过。原生 Windows、macOS 与宿主运行时待验证。

### Linux Worker 发行物的目录保管

生成目录、安装目录与 Product 安装共用 Harness Worker 的 Linux 准入、私有根检查和描述符关闭。Package Product 在已有 GC 范围内读收据、核对已安装材料并发布暂存目录，读取和发布共用同一套根句柄保管。两个 Coding 只读类共享根路径与 GC 身份的校验，保留原类名、构造参数、返回类型和错误文本。版本探测、批准复核、发布和关闭各沿原顺序。职责复核采用本地架构方法 `0f9bd3f`。

相对 `8951df5f6`，Coding 和 Package 各减少 13 行，分别为 67,022 和 17,652 行。Harness 减少 28 行至 411,048，Hosting 为 14,577 行，其他生产 Python 为 163,364 行。系统净减 41 行至 656,011。测试源码持平。

Linux 最终源码回归 247 项通过，覆盖生成与安装目录读取、描述符关闭失败、批准失效、发布重放和真实 CLI。C54 有一项既有导入清单失败，Windows 阶段审阅和预留结算的实际导入与父提交一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时待验证。

### Worker 载荷、待启动输入与启动意图

POSIX 和 Windows 的待启动输入共用 Harness Session 的字段定义，两平台保留原 Host 类名、构造顺序和各自的启动准入。Worker Payload 持有待启动态、完整／空／未标记载荷和修复意图的字段及校验。Package Product 持有两平台使用的已选载荷字段。Windows 的启动意图用 Harness Worker History 同一个类型定义编解码。原回执的类注解和 Windows reader 方法签名有冻结测试覆盖，继续由原兼容入口提供。

相对 `d4ee9e1bb`，Package 和 Coding 各净减 54 行，分别为 22,233 和 72,142 行。Harness 增加 27 行至 407,842 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净减 27 行至 657,739 行。本批测试源码持平。

Linux 记录、历史和回放回归通过 1,307 项，按原选择器排除 1 项。最终载荷回放和依赖边界复验通过 154 项。12 组父提交对照核实名义类型、字段顺序、构造签名、类型解析、slots 和 pickle。旧 Windows backend 摘要探针抽查三条路线，在父提交已出现相同类型的冻结摘要差异。原生 Windows 与 macOS 待验证。

### 私有数据恢复和归档过期记录

Harness Plugin Management 持有恢复计划、开始／完成事件、恢复确认、Windows 发布、归档过期计划、确认、回执以及两平台过期事件的字段定义和校验。恢复计划、事件和确认共用安装、备份和删除回执关联校验。两平台共用过期事件的编解码及阶段校验，Windows 事务在原有锁内 owner 上处理进度推进。Coding 提供归属插件、历史 ID 和摘要域、原字段错误、名义类型及路径策略。

相对 `b1f5e7daf`，Package 和 Coding 各净减 428 行，分别为 21,805 和 71,714 行。Harness 增加 401 行至 408,243 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净减 27 行至 657,712 行。测试源码持平。

Linux 上最终记录、原生事务合同与回放定向回归通过 142 项。另通过 3 项 Windows CLI 与依赖边界检查，以及 1 项 Linux CLI 预览、确认、删除与重放。该 Linux 用例在较早运行中读到了编辑中的混合源码，固定最终代码后复跑通过。9 组父提交对照核实名义类型、字段顺序、构造类型、slots、wire 字典、摘要和 pickle。原生 Windows 与 macOS 待验证。

#### 固定字段的记录编解码

备份回执、恢复计划、恢复事件、恢复确认、Windows 恢复发布和三种归档过期记录直接继承 Harness Plugin Management 已有 `RecordSchema` 的字段表。字段表在定义字段的地方初始化一次，解码仍构造原公开类型。过期事件按平台绑定其嵌套记录类型，继续沿用已有的事件编解码。职责复核采用本地架构方法 `0f9bd3f`。

相对 `d09df27d0`，Coding 和 Package 各减少 39 行，分别为 66,573 和 17,408 行。Harness 增加 1 行至 411,615 行。Hosting 为 14,577 行，其他生产 Python 为 163,364 行。系统净减 38 行至 656,129 行，测试源码持平。

Linux 上 59 项既有 CLI、SDK、历史记录、事务回放和依赖边界测试通过。与父提交对照的 8 种记录保持构造签名、字段与顺序、slots、wire 字典及 pickle。Ruff、定向 mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 和宿主运行时待验证。

### 私有数据归档拓扑与保管

Harness Package Product 统一保管备份拓扑版本、发布、写入准入和两平台的只读 Worker 观察。Windows 恢复事务由原有 Harness Plugin Management owner 校验和复制归档，归档过期统一解码，快照与 Windows 根谱系共用路径指纹。Coding 保留拓扑允许的类型、观察后的产品策略和旧启动函数的签名及 pickle 路径。

相对 `dd2134710`，Package 和 Coding 各净减 122 行，分别为 21,683 和 71,592 行。Harness 增加 125 行至 408,368 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净增 3 行至 657,715 行，成本来自把双平台拓扑操作纳入同一 owner 并继续交付兼容入口。测试源码持平。

Linux 批次回归通过 316 项。最终版本的冻结拓扑与依赖边界回归通过 80 项，真实 CLI 和 SDK 归档恢复、过期与重放回归通过 1 项。父提交对照核实 4 个记录的签名、字段、slots、注解和 pickle，以及旧启动函数的签名和 pickle。原生 Windows 与 macOS 待验证。

### 旧版 Package 快照与 epoch 布局

Harness Package Product 校验并生成 epoch 根布局，按固定磁盘格式核对旧 Package 和 Plugin 生命周期目录，并识别同时进入绑定历史和锁历史的同一文件。首次围栏沿原有 owner 持有的投影与快照锁读取这些事实。Coding 保留旧工作区标识、部署路径接线、设置分类和三个快照名义类型。两个原生快照入口共用同一份成员映射。

相对 `2d4ffdbc6`，Package 和 Coding 各净减 195 行，分别为 21,488 和 71,397 行。Harness 增加 237 行至 408,605 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净增 42 行至 657,757 行，包含通用布局合同和保留的三个记录字段定义。测试源码持平。

Linux 定向回归通过 45 项，覆盖首次围栏、普通 Session 中断后重放、成员拒绝、旧 Skill 审阅采用、只读历史审阅和 Harness 依赖边界。对照父提交核实三个记录的字段、构造签名、slots、注解和 pickle，以及 84 组输入验证结果。原生 Windows 与 macOS 待验证。

### Worker 回执读取与历史日志接线

Harness Package Product 持有 POSIX 选定回执和历史回执的同一存储绑定，并负责两平台的历史读取准入。Harness Worker History 用已有编解码器读取 Windows 回执、选择和原生批准日志。文件大小限制与用于故障注入的逻辑记录上限各走原路径。Linux 检查点、审阅与恢复共用同一历史绑定，V2 准备索引从已有 reader 获取。Coding 保留原记录类型、导入、签名和载荷构造入口。

相对 `2165e57b7`，Package 和 Coding 各净减 91 行，分别为 21,397 和 71,306 行。Harness 增加 65 行至 408,670 行。Hosting 与其他生产 Python 分别为 14,577 和 163,178 行。系统净减 26 行至 657,731 行，测试源码持平。

回执签发、读取、V2 重放与实际 Product 路线的最终回归通过 203 项。批次回归另验证了历史审阅、恢复和批准。三类 Windows 日志离线对照的 32 组解码结果、错误链、容量和 pickle 与父提交一致。注册恢复的旧反射样本仍与父提交存在相同差异，候选反射结果与父提交一致。原生 Windows 与 macOS 待验证。

### Product 的源目录装配与管理投影

Harness Package Product 统一使用已有 Catalog 合并外部来源、复核可复用的 Product policy、捕获原生 Worker 来源并建立管理 CLI 的来源快照。启动和预览共用外部来源顺序。只读预览继续使用严格读取，管理读取继续要求已有来源根，各平台沿原有 owner 打开和释放来源权限。Coding 提供内置制品、目录类型、信任类别、历史批准查询和管理修订前缀。

相对 `48ea754da`，Package 和 Coding 各净减 48 行，分别为 21,349 和 71,258 行。Harness 增加 129 行至 408,799 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净增 81 行至 657,812 行，新增成本集中在明确的 Catalog 组合及共享管理投影合同。测试源码持平。

Linux 启动、缓存复核、源目录和只读预览回归通过 99 项，最终管理 CLI／SDK 回归通过 4 项，覆盖已有来源、真实安装、未完成操作和尾部拒绝修复。与父提交对照的 52 组装配、捕获、缓存事件及 8 组管理投影成功和失败轨迹一致。原生 Windows 与 macOS 待验证。

只读 Product epoch 在装配或进入预览时核验失败，由 Harness Package Product 的既有 `handoff_product_open` 释放当前句柄。关闭也失败时，原始拒绝仍是对外错误，清理故障作为附注。Linux Worker 候选查询、插件发现和旧接管证据检查继续使用原预览入口，预览权限仍为只读。

相对 `e70d06be0`，Coding 与 Package 各增加 4 行，分别为 67,121 与 17,679 行。Harness 增加 1 行至 411,041，Hosting 及其他生产 Python 分别为 14,577 与 163,265 行。系统生产 Python 增加 5 行至 656,004 行。这批处理句柄寿命，精简收益为零。新增 59 行测试源码。

Linux 上 21 项定向测试通过，覆盖预览、插件发现、候选状态、句柄交接失败及私有数据只读拒绝。Ruff、mypy、包级依赖清单和文档检查通过。原生 Windows、macOS 与宿主运行时待验证。

### 已选清单的只读预览保管

Harness Package Product 在既有清单读取入口内完成只读 epoch 打开、来源与 GC 绑定、预览对象构造和失败回收。资源预览、插件发现、Worker 候选状态和旧来源接管沿原 Coding 入口接入，同一保管层执行进入时复核、退出关闭及只读 Worker 候选和决定观察。Coding 保留产品工作区、来源接纳及资源目录策略，以及原有预览和证据类型。职责复核采用本地架构方法 `0f9bd3f`。

相对 `dc5d742a0`，Coding 和 Package 各净减 58 行，分别为 66,780 与 17,561 行。Harness 增加 71 行至 411,329。Hosting 和其他生产 Python 分别为 14,577 和 163,364 行。系统增加 13 行至 656,050，增量主要来自保留名义类型所需的泛型合同。测试源码持平。

Linux 共通过 64 项不同用例，覆盖只读清单、资源预览、插件发现、旧来源接管、Worker 候选和失败时的句柄回收。7 项按原宿主运行时选择器排除。128 组父提交对照的操作、错误和清理附注一致。两个公开类型的构造签名和 slots 保持一致，旧 pickle 的 10 种受支持组合可以回读，两种原拒绝结果一致。首次广测遇到系统临时目录配额，改用私有磁盘临时目录复验。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### 旧工作区本地来源消费与接管重放

Harness Package Product 持有旧来源消费前的冻结证据装配，也统一串联前置选择重放、重开围栏和既有安装事务。只读检查在检查来源消费后释放第一份围栏 owner，再打开 Product 预览验证交接回执及 Desired State 历史。旧资源类型准入仍先于工作区布局和命令执行。Coding 提供真实批准条件、配置及信任策略、内置插件选择和公开回执类型。

相对 `894e4b432`，Package 和 Coding 各净减 66 行，分别为 21,283 和 71,192 行。Harness 增加 113 行至 408,912 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净增 47 行至 657,859 行，包含共享的冻结证据和只读 Product 绑定合同。测试源码持平。

Linux 最终回归通过 6 项，覆盖全局与项目来源消费、前置移除和接管重放。此前的接管、资源类型拒绝及库存回归通过 5 项。对照父提交的 22 组准备、失败顺序和关闭轨迹一致。基础证据和依赖回归通过 42 项，另有 Arch、LSP 两个历史 Wheel 摘要样本在父提交与候选同样不匹配，实际制品字节一致。原生 Windows 与 macOS 待验证。

### 四类旧审阅接受的证据与诊断

Harness Package Product 对四类接受入口使用同一完整 Desired State 解码，原生读取、锁和各路线的写入前置条件分别沿用其 owner。禁用、内置和移除接受由原记录类型提供编解码和构造，共用历史 POSIX 诊断。已安装本地来源的实时审阅和冻结复核共用选择投影，Harness 在接受锁内复核重新取得的资源类型。Coding 保留批准规则、来源配置决策、公开记录和历史错误类型。

相对 `d2c5c91ed`，Package 和 Coding 各净减 53 行，分别为 21,230 和 71,139 行。Harness 增加 79 行至 408,991 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净增 26 行至 657,885 行，包含共享的审阅构造、复核及诊断合同。测试源码持平。

Linux 受管基础回归通过 57 项，真实 CLI 回归通过 8 项。对照父提交的 45 组 Desired State 和资源验收结果一致，19 项导出的类型身份、签名和 pickle 一致。Windows 回执发布的离线故障轨迹已纳入基础回归。原生 Windows 与 macOS 待验证。

### 旧安装库存的管理历史与移除证明

旧工作区的内置审阅、已安装本地数据准入和围栏后库存共用 Harness 的管理锁与历史读取。Plugin Management 在现有管理操作和优雅退休校验中统一执行捕获限额。移除证明接收同一份分类事实，Coding 兼容入口直接投影最终移除记录。既有名义类型、各阶段读取边界和错误身份均有对应验证。

相对 `7e13c634e`，Package 和 Coding 各净减 8 行，分别为 21,222 和 71,131 行。Harness 减少 12 行至 408,979 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净减 20 行至 657,865 行，测试源码持平。

Linux 受管库存、锁、Desired State 及依赖回归 46 项通过，真实切换 CLI 17 项通过。对照父提交的 228 组正常与无效捕获输入返回相同结果及错误。原生 Windows 与 macOS 待验证。

### Windows Worker 阶段审阅与退休证明

完整阶段、标记缺失阶段、预留与已结算未启动的审阅共用 Harness 的离线读锁及唯一 attempt 查找。崩溃审阅沿原恢复入口复用阶段身份投影。正常退休执行与后续 GC 证明使用同一历史验证，四种退休共用已发布回执和根删除意图的关联检查。Coding 保留阶段记录的名义类型、错误码和原入口。

相对 `6fffab134`，Package 和 Coding 各净减 41 行，分别为 21,181 和 71,090 行。Harness 增加 18 行至 408,997 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净减 23 行至 657,842 行。测试源码持平。

Linux 受管阶段、恢复与依赖回归通过 97 项，兼容探针与 CLI 合计通过 427 项，两项跳过。冻结探针覆盖构造顺序、原生 IO 端口、记录字节和失败清理。原生 Windows 与 macOS 待验证。

### Windows Worker 检查点与持久语义基线

六条 Windows 历史流在 Worker History 共用记录顺序、具体类型和摘要投影。检查点生成、基线发布和持久回读沿用现有 Package Product 的锁与 IO，复读与首次读取共用同一份基线文件清单。历史切换记录的构造与校验直接使用原 Worker History 实现，Coding 保留原记录类和入口。

相对 `a2b401197`，Package 和 Coding 各净减 42 行，分别为 21,139 和 71,048 行。Harness 增加 1 行至 408,998 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统净减 41 行至 657,801 行，测试源码持平。

Linux 受管回归、冻结故障探针、CLI 和依赖检查合计 262 项通过、2 项平台跳过。另有 C50 AppHost 消费者库存和 C54 Worker import 库存两项断言在父提交复现。Ruff、mypy 和依赖图生成检查通过。原生 Windows 与 macOS 待验证。

### Windows 私有数据编号回执与根核验

删除、恢复、恢复确认和备份过期沿现有 Journal 共用编号扫描和读回校验。原事务分别保管阶段校验、只读权限、错误顺序及写入。根代际查询、恢复预览与恢复事务同样复用读取并关闭临时删除历史视图的操作，保持各自借用的描述符和离线边界。普通观察与删除恢复共用根身份复读，并保留删除特有的待处理代际和缺失路径检查。

相对 `95d457e98`，Package 和 Coding 各净减 12 行，分别为 21,127 和 71,036 行。Harness 净减 11 行至 408,987 行。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行。系统生产 Python 净减 23 行至 657,778 行。既有删除探针的故障注入改接当前删除事务，测试源码净增 11 行，冻结轨迹保持通过。

Linux 受管 Windows 行为及架构回归通过 38 项，冻结探针通过 244 项，覆盖未发布回执、原首错、删除重放、恢复失败和根代际核验。原生 Windows 与 macOS 待验证。

### 普通 Session 的 Product 准入与复开

Harness Package Product 在工作区存储选择与首次启动间复用同一套原生平台判断。Coding 继续提供旧工作区输入、默认插件和 Windows 候选开关。围栏已存在时的启动恢复复用已安装 Product 的打开入口。移除 `367a16038` 完成旧工作区兼容后退出调用链的仅设置检查。首次切换及已围栏工作区仍按原顺序校验输入和准入。

相对 `aef11a611`，Package 与 Coding 各净减 26 行，Harness 增加 8 行，Hosting 和其他生产 Python 无变化，系统净减 18 行。当前 Package 为 21,101 行。将 Worker opt-in 日志绑定统一到通用接线的试改增加了生产代码，已撤回。用 224 条路径对照原平台分支、错误和调用次序，包括围栏损坏、旧输入、首次启动和恢复。

Linux 上通过 63 项启动、恢复与依赖边界回归、31 项 SDK 与历史导入回归。宽回归收敛时出现一条旧 Skill 接管失败，该用例在修改前后单独执行均通过。原生 Windows 与 macOS 待验证。

普通 Session 和 Resume 的工作区存储选择由现有 Harness Package Product 启动组件执行。已有应用先复核当前 Source 证据，可用时继续持有。Source 变化时重开当前围栏。首次选中工作区时先判定旧存储或完成首次启动，再打开已安装应用。Coding 仍解析当前与历史工作区的 Product 布局，并提供发行版本、候选开关和准入。

相对 `5d94d29c1`，Coding 和 Package 各减少 14 行，分别为 67,107 和 17,665。Harness 增加 35 行至 411,076，Hosting 14,577 行，其他生产 Python 163,265 行，系统增加 21 行至 656,025。增量用于在共享启动组件表达缓存、首次启动和重新打开的完整调用合同。测试源码持平。

Linux 上 40 项定向回归通过，涵盖首次启动、旧工作区、启动中断后的重试、缓存 Source 变化、Hosted 和 Resume 准入。768 组父提交受控对照核对选择分支、版本取得、调用顺序和错误传播。Ruff、定向 mypy、包级依赖清单与文档检查通过。原生 Windows、macOS 和宿主运行时待验证。

### POSIX Worker 启动登记与退出结算

Linux 操作员查询和普通 Session 共用 Harness Worker 的启动登记和退出结算。原始准入租约内登记首个效果，随即把同一次尝试的结算交给调用方，因此租约退出失败时仍可结算。查询与 Session 保留各自的载荷取得顺序、原生证据来源、图发布和清理次序。Coding Resume 复用已有的产品错误构造。Windows 原生激活仍使用自身的原生隔离清理和欠账结算。

相对 `6456e935d`，Package 与 Coding 各净减 2 行，Harness 净减 25 行，Hosting 和其他生产 Python 无变化，系统净减 27 行。23 项 Linux 非 live 回归通过，原生宿主 CLI 用例依工作区选择器排除。另对照 60 条 POSIX 调用轨迹，覆盖登记、启动、查询、清理与原错误保留。原生 Worker 端到端仍待验证。

### Windows Worker 崩溃证明与锁内结算

Harness Package Product 为 Supervisor 和原生清理共用孤儿租约、GC 写锁与锁内审阅复核。清理审阅、已结算租约证明和阶段审阅共用原生记录唯一性、历史修订及请求身份验证。这些只读路线分别保留原错误、证据来源和原生阶段要求。公开恢复入口、名义记录和日志格式保持兼容。三个 Coding 模块已退出测试专用的历史谓词、修复记录和 Supervisor 结算转发，相关测试直接覆盖其 Harness 所有者，现有依赖清单随实际边收窄。

相对 `3ddcfdf3c`，Package 与 Coding 各净减 50 行，Harness 减少 21 行，Hosting 和其他生产 Python 无变化，系统净减 71 行。Linux 上 119 项回归通过，另有 48 条锁顺序和故障轨迹与父提交一致。C50 的 AppHost 依赖清单和 C54 的旧历史编解码依赖清单各有一处已存在的断言失败，复核父提交与本批结果一致。原生 Windows 待验证。

### 围栏 Product 的来源缓存与 Worker 决策日志

Harness Catalog 从当前选定的 Product 读取来源根和策略，再复核外部数据与旧来源的缓存。可写 Product、只读预览及 POSIX Worker 共用原 Store、作用域与 GC 门的决策日志绑定，只读预览继续使用原只读读取并在前后复核 epoch。退出旧快照审阅和预览的无消费者导入，平台判断和内置启动完成状态的故障探针直接接到现有 Harness 实现。九个 Coding 模块的 50 个显式导出及其历史模块别名保持兼容。

相对 `ffc4f8a65`，Package 和 Coding 各净减 99 行，Harness 增加 27 行，Hosting 与其他生产 Python 无变化，系统净减 72 行。日志与缓存的 26 条正常及故障轨迹对照通过。Linux 启动、旧来源和缓存回归通过 45 项，预览、Worker 决策和依赖回归通过 18 项。原生 Windows 与 macOS 待验证。

### Worker Session 延迟启动

Linux 与 Windows 的普通 Worker Session 直接绑定 Harness Session 的延迟准备回调。回调依次验证图代次、复核产品策略、执行平台检查，再启动原生准备并交接图资源。Windows 继续在启动前通过原激活状态日志检查未完成恢复。Coding 两个 Pending Host 保留原构造器、错误和准备方法的签名、类型注解与历史 pickle 路径，删除用于旧字段声明的冗余导入。

相对 `567b042f9`，Package 和 Coding 各净减 45 行，Harness 增加 8 行，Hosting 和其他生产 Python 无变化，系统净减 37 行。现有故障探针接到 Harness 回调的实际入口，测试源码净增 2 行。Linux 上通过 18 项 Worker 入口回归、71 项交接及兼容回归和 Harness 依赖无环检查。原生 Windows 与 macOS 未执行。

#### Worker Resume 父上下文与结算绑定

Harness Session 在取得原激活回执后创建 C5 结算绑定。POSIX 和 Windows 的待启动输入都由 Harness Worker 核对同一个回执与冻结的父上下文。启动后仍由原 C5 所有者登记、封存和读取结算。Coding 提供原名义类型和产品专用恢复错误，退出结算构造与匹配回调。父上下文的 owner ID 也由原 C5 实现统一提供。

相对 `934789ad5`，Package 和 Coding 各净减 26 行，分别为 17,477 和 66,680 行。Harness 增加 21 行至 411,463；Hosting 14,577 行，其他生产 Python 163,364 行，行数持平。系统净减 5 行至 656,084，测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上通过 185 项现有回归，覆盖显式 Worker Product 入口的 `test-facts` 路线、Embedded Resume、C5 父上下文登记及封存重试、Worker 装配与资源交接。56 组父提交对照确认回执、结算绑定及 manifest 读取次序、拒绝结果和异常身份。Ruff、定向 mypy、包级依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Windows 私有数据删除与历史回读

Harness Plugin Management 的 Windows 删除事务直接复用原 Installation 根世代与原生目录观察。正常启动读取已绑定的根，重放能按原规则观察未完成的世代，并在宣告目标不存在前再次复核。暂存重试用同一事务复核目标而不读取自身尚未发布的日志。重命名和完成阶段共用墓碑检查。恢复预览、恢复日志和根世代读取共用删除历史读取，均沿调用方已有的描述符，读完关闭事务视图。Coding 保留 Arch Installation 与 Product 移除条件、原确认和记录身份。

相对 `974b52245`，Package 和 Coding 各净减 83 行，Harness 增加 64 行，Hosting 和其他生产 Python 无变化，系统净减 19 行。已有故障轨迹改用实际事务所有者，并增加一项缺失目标在重放时改变的回归。测试源码净增 48 行。Linux 上通过 181 项 Windows 合同与故障轨迹、5 项 POSIX 只读入口回归，并通过 Harness 依赖检查。原生 Windows 与 macOS 未执行。

Windows 删除计划、确认回执和删除事务现在共用原确认所有者，删除了独立的 Coding 删除域桥接对象。所有者和恢复入口从 Harness Package Product 共用安装根、Desired 状态和原生根观察。确认仍在原围栏内复核目标，回执查询继续使用只读描述符；暂存重试与删除阶段保留原核验次序。Coding 保留确认身份、摘要域和记录类型。

相对 `57892d106`，Package 与 Coding 各净减 61 行，分别为 17,940 和 67,602 行。Harness 净增 59 行至 410,715 行，Hosting 为 14,577 行，其他生产 Python 为 163,260 行，均持平。系统生产 Python 净减 2 行至 656,154 行。测试源码增加 27 行，用于将现有故障探针接到实际确认所有者。

Linux 上 156 项 Windows 便携回归与冻结轨迹通过，覆盖确认发布、回执读取、故障重放、根世代、恢复和归档过期。另 6 项 POSIX 边界及 Harness 依赖检查通过。两模块的四个公开符号与父提交的构造签名、字段、slots、历史名称和 pickle 查找一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Windows 私有数据恢复预览与事务复核

恢复预览和写事务共用 Harness Plugin Management 的恢复证据读取，Coding 只需一次绑定 Arch Installation、删除历史、归档和原生目录规则。公开预览仍按原顺序检查 Desired State、借用状态描述符并读取删除记录、结束借用、核实归档，再检查目标缺失与暂存欠账。写事务继续在原可写栅栏和描述符内复核自己的计划。两个 Coding 名义类型继续沿原历史路径加载和 pickle。

相对 `f16c52939`，Package 和 Coding 各净减 46 行，Harness 增加 9 行，Hosting 与其他生产 Python 无变化，系统净减 37 行。测试源码净增 30 行，用于把已有故障轨迹接到真实绑定与原生目录入口。Linux 上通过 176 项回归和检查，涵盖预览、恢复、过期、删除、延迟加载及 Harness 依赖无环，并复核了两种 Coding 类型的构造签名、slots 和历史 pickle 路径。原生 Windows 与 macOS 待验证。

恢复预览、写事务和借用恢复事务的归档过期重放，现在从 Harness Package Product 的同一个 Product 绑定取得安装根、Desired、删除日志和归档。共享绑定直接复用已有的原生目标观察和根世代校验。预览校验标识后仍先持有只读围栏，再借用状态描述符。写入与恢复仍由既有事务处理。Coding 保留 Arch 路径配置、记录类型和原命令入口。

相对 `c3dd70a73`，Package 和 Coding 各净减 75 行，分别为 18,001 和 67,663 行。Harness 净增 74 行至 410,656 行，Hosting 为 14,577 行，其他生产 Python 为 163,260 行，均持平。系统生产 Python 净减 1 行至 656,156 行。测试源码增加 100 行，含既有探针接线和一项预览只读范围回归。

Linux 上 239 项 Windows 便携与冻结轨迹回归通过，24 项 POSIX CLI、SDK 和归档回归通过，另有 2 项 Harness 依赖检查通过。42 项原生 Windows 用例按平台跳过，7 项按宿主运行时选择器排除。三个公开类型的构造签名、slots、局部注解、方法签名和历史导入及 pickle 查找与父提交一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Windows 备份过期计划与执行前归档复核

公开预览、确认和启动在既有 Harness 过期事务上共用同一份计划和归档绑定。预览仍借用原 Restore 事务和离线栅栏。写事务重新计算当前计划，再从已借用的归档父目录描述符读取清单并重新取得快照。确认、暂存重放和重命名后的证据检查保留原顺序。Coding 继续决定 Arch Installation、请求格式和原记录类型。

相对 `444036f41`，Package 与 Coding 各净减 27 行，Harness 增加 7 行，Hosting 和其他生产 Python 无变化，系统净减 20 行。测试源码净增 44 行，包含原故障轨迹接线和执行前归档改变的回归。Linux 上通过 172 项互不重复的回归和检查，覆盖计划预览、确认、重放、归档快照和 Harness 依赖边界。原生 Windows 与 macOS 待验证。

过期事务随后接管完整的计划编排和归档捕获，从借用的 Restore 事务取确认记录的标识规则，从归档快照类型取清单成员类型。独立归档捕获、预览和执行前复查共用现有归档执行器。原恢复修订、当前过期修订、归档前后确认复核及打开和关闭顺序均按原合同执行。

相对 `a43a2dd8e`，Package 与 Coding 各净减 42 行，Harness 净减 2 行，系统净减 44 行。Hosting 与其他生产 Python 持平，既有故障探针和归档替身改接实际执行方，测试源码净增 26 行。Linux 通过 170 项回归，覆盖归档、预览、确认、暂存故障、恢复和重放。原生 Windows 和 macOS 待验证。

### 双平台归档过期计划的当前性

Linux CLI 和 SDK 从原只读租约或离线 Product 直接调用 Harness 的归档校验。POSIX 的过期确认和 Windows 的确认及执行前复核共享现有过期事务中的计划比较。POSIX 保留原预览和确认边界，Windows 仍先复核借用的 Restore 事务绑定。Coding 继续提供归档记录类型、确认策略和平台入口。职责复核采用本地架构方法 `0f9bd3f`。

相对 `690d6672a`，Coding 和 Package 各净减 10 行，分别为 66,838 和 17,619 行。Harness 增加 7 行至 411,258。Hosting 和其他生产 Python 分别为 14,577 与 163,364 行。系统净减 3 行至 656,037，测试源码行数持平。把 POSIX 的各类归档协调函数一并移到 Harness 的原型只减 6 行 Coding 并增加 80 行生产 Python，已撤回。现有原生保管和产品绑定的分工覆盖这批入口。

Linux 回归通过 47 项，覆盖真实备份、还原、过期、历史记录和 Windows 便携用例。48 组父提交对照保持计划复核、绑定失败与确认写入次序及错误一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### 旧本地资源接管与完成状态读取

旧 Skill、Prompt 和 Theme 的接管事务与完成状态查询共用一份 Installation 绑定。两条入口从同一份绑定取得首道栅栏的根、已接受回执、冻结来源、安装策略和已审阅的内置插件选择。查询仍以只读方式打开并先核对冻结来源。写入新受理仍复核现场来源，重放已受理的命令继续使用冻结证据。所有工作区路径和设置读取保留原执行时点。

相对 `8a2282d15`，Package 与 Coding 各净减 61 行，Harness 净减 1 行，Hosting 和其他生产 Python 无变化，系统净减 62 行。测试源码净变动 0 行。Linux 上通过 118 项回归，其中 15 项 CLI 端到端用例覆盖混合移除、Skill 重放、Prompt 与 Theme 接管。另核对两个历史模块路径的六项显式导出及 pickle 查找。原生 Windows 与 macOS 待验证。

其中 `legacy_*.py` 的 30 个文件共 3,546 行，显式导出本地定义的 50 个类型、54 个函数及 6 个别名。三类首次受理已使用同一个 Harness 日志。剩余兼容工作需按实际调用、历史导入及持久记录逐项核对。

### 旧本地资源安装、启用与接管重放

独立安装、启用以及完整接管共用 Harness Package Product 的 Installation 绑定与重放入口。原受理日志、来源信任策略、作用域取得时点和应用生命周期继续由各自 owner 管理。Coding 保留各入口及两种旧回执类型。旧受理、来源重取和绑定模块删去无调用方的内部导入，发布故障注入直接作用于原系统调用。

相对 `ea978ed7e`，Package 与 Coding 各净减 77 行，Harness 增加 10 行，Hosting 和其他生产 Python 各净变动 0 行，系统净减 67 行。测试源码净减 1 行。Linux 上通过 107 项回归和检查，包括独立安装与启用、CLI 接管、受理发布故障、依赖和历史导入。9 个模块的 25 项显式导出及 pickle 查找一致。扩展探针有两项内置 Wheel 固定样本差异，`ea978ed7e` 与本批构建的 Arch 和 LSP Wheel 大小及 SHA-256 完全一致。原生 Windows 与 macOS 待验证。

### 旧版审阅与受理记录

Harness Package Product 的旧版记录共用首次围栏身份、冻结来源摘要、旧安装移除证据和受理版本。内置、仅禁用、已移除和本地资源四条链路直接使用原定的解码和受理事务。Coding 继续给出内置插件集合、允许采纳的内容类型和原公开类名，编解码与字段声明归同一个 Harness 记录 owner。

相对 `0f7c3cb4b`，Coding 和 Package 各净减 44 行，分别为 67,738 和 18,076 行。Harness 增加 34 行至 410,582，Hosting 为 14,577 行，其他生产 Python 为 163,260 行，均持平。系统净减 10 行至 656,157 行，测试源码持平。

9 个名义类型的 14 组有效实例对照覆盖构造签名、字段顺序、原始和解析后注解、slots、模式匹配、JSON 和各 pickle 协议的字节。验证包含旧移除 V1/V2 及本地 Skill、Prompt、Theme 三种受理版本。

Linux 定向回归 45 项通过、42 项原生 Windows 用例跳过、7 项按原选择器排除。另有 7 项实际 CLI 回归通过，覆盖冻结审阅、旧移除采纳及重放。8 个历史模块名的模块与导出对象身份一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### 内置与已移除插件的首次围栏审阅

Harness Package Product 的现有审阅实现负责内置和已移除插件的围栏前校验，以及围栏后读取、验证和构造原审阅记录。两条路径沿用原快照、安装库存和移除证明。Coding 提供旧内置插件集合、移除限额、来源配置、错误身份和名义类型。围栏前校验继续先判定内置路线的资格，并保留移除路线先取得快照证据的顺序。职责复核采用本地架构方法 `0f9bd3f`。

相对 `caad4532c`，Package 与 Coding 各净减 58 行，分别为 17,503 和 66,722 行。Harness 增加 110 行至 411,439。Hosting 和其他生产 Python 分别为 14,577 与 163,364 行。系统增加 52 行至 656,102，主要成本为保留两条入口及审阅构造合同。原 PLC9 盘点跟随职责迁移更新调用位置，并纠正此前启动和首方修订去重留下的旧位置。测试源码净减 9 行。

Linux 定向回归共 73 项通过，包括实际切换 CLI 26 项、冻结回执探针 46 项和 PLC9 精确盘点 1 项。192 组围栏前准入及故障轨迹对照的结果与父提交一致。两种审阅的公开签名、构造字段、slots 保持一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### 旧版来源的冻结选择与现场准入

CLI 的准备审阅和本地资源采用入口共用 Harness Package Product 的 `LegacyDataSnapshotAdmission`。冻结选择校验返回已认证的安装库存，供现场 Wheel 重新获取使用。重新获取前复核同一快照收据，之后重读库存并与获取前的证据比较。纯冻结重放仍不访问现场来源。锁内受理继续独立重审现场来源和 Desired 状态。

任务分支在 `cf5844abc` 纳入主线 `d5192a624`，同期主线的 Resume 显式模型修复增加 Coding 11 行、Harness 20 行，系统增加 31 行，44 项定向回归通过。以合并后的版本为准，本批 Package 与 Coding 各减 1 行，分别为 18,120 和 67,782 行。Harness 增加 35 行至 410,548 行，Hosting 与其他生产 Python 分别为 14,577 和 163,260 行，均持平。系统增加 34 行至 656,167 行，每次现场准入减少一次完整安装库存读取。测试源码持平。

Linux 定向回归 35 项通过，覆盖旧库存和固定快照、CLI 首次准备、资源类型不匹配、Prompt 受理及来源消失后的重开。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

#### 冻结设置与本地审阅选择

Harness Package Product 的现有本地审阅器使用同一份冻结设置分类生成审阅选择和校验已接受记录。每次审阅只分类一次，再验证选定来源是否属于旧安装集合并保留全局或项目的作用域。仅禁用与新工作区判定沿用同一份设置键定义。Coding 保留原显式入口、名义记录、历史错误和产品允许项。

相对 `c46cb54a5`，Package 和 Coding 各净减 30 行，分别为 17,447 和 66,650 行。Harness 增加 22 行至 411,485，Hosting 14,577 行，其他生产 Python 163,364 行，两者持平。系统净减 8 行至 656,076。既有架构盘点净减 4 行，撤去原已退出的调用位置。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上最终版本通过 26 项安装清单与切换 CLI 回归、25 项冻结设置与架构回归，覆盖仅禁用、首道围栏、已移除的现场来源重放、跨资源类型准入与已审核设置。756 组父提交对照核对审阅选择、错误类型和拒绝优先级。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 与 macOS 待验证。

### 旧版快照的绑定与 Desired 成员读取

Harness Package Product 统一旧版快照的锁文件、Desired 日志成员名和字节预算。独立证据接口、已围栏安装清单以及首次迁移的内置、本地资源和移除准入都走该实现。首次围栏前仍使用原快照读取上限，解码器统一执行原 2 MiB 预算。独立 Desired 读取在成员缺失时返回空值，清单读取已声明的缺失成员时仍报告原错误。Coding 保留独立证据接口的返回类型、错误类型及布局接线。

相对 `bcabb3e96`，Coding 和 Package 各减少 15 行至 67,168 和 17,675 行，Harness 增加 5 行至 410,992，系统减少 10 行至 656,002。Hosting 14,577 行，其他生产 Python 163,265 行，测试源码持平。当前 `legacy_*.py` 共 30 个文件、3,187 行，其中方法和函数体共 743 行。此口径包含仍需保留的产品决策、共享调用和名义兼容实现。

60 组父提交对照核对读取顺序、原生读取参数、返回和异常。Linux 上 65 项既有回归通过，覆盖绑定和 Desired 证据、只读清单、本地资源准入、内置状态和移除重放。最终整理后复跑其中 32 项均通过。原生 Windows、macOS 与宿主运行时待验证。

### Package 切换与安装记录

旧版切换布局、来源绑定、私有数据备份回执，以及 Worker 保留与引用记录共用现有核心字段声明。18 个名义记录沿用自己的产品语义和原局部注解。Harness 的记录编解码组件统一恢复这份兼容元数据，Worker 历史也使用同一实现。首道围栏接受与单插件接受共用严格 JSONL 回放，继续按各自的原生权限和锁顺序读取。

相对 `cb0117d0a`，Coding 和 Package 各净减 116 行，分别为 67,772 和 18,121 行。Harness 净增 23 行至 410,493，Hosting 14,577 行，其他生产 Python 163,260 行，均持平。系统生产 Python 净减 93 行至 656,102。测试源码持平。

Linux 定向回归 1,522 项通过，1 项原生 Windows 用例跳过。另有 8 项实际 cutover CLI 回归通过，覆盖旧 Skill 接受、接管与重放，以及内置插件的只读审阅。18 个记录的构造签名、字段顺序、原始与解析后注解、slots 和模式匹配参数均与父提交一致。Windows 私有数据归档快照沿用自身字段声明，以保持原局部注解顺序。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Worker 历史记录与检查点来源复核

POSIX V2 暂存、切换和退休沿用 Harness Worker History 的字段声明，Windows 检查点与来源记录也复用同一声明方式。31 个 Coding 名义记录继续提供原构造签名、字段顺序、类型注解、slots 和历史模块身份。兼容装配从 dataclass 字段恢复原类的局部注解。检查点发布、读取与回滚使用同一个来源前缀校验，保留各入口取得当前快照和验证锚点的顺序。

相对 `9315fe552`，Coding 和 Package 各净减 178 行，分别为 67,888 和 18,237 行。Harness 净增 56 行至 410,470，Hosting 为 14,577 行，其他生产 Python 为 163,260 行，均持平。系统生产 Python 净减 122 行至 656,195。测试源码持平。

Linux 去重后通过 1,674 项既有测试，覆盖历史字节与 pickle、严格解码、五流发布、准备中断、检查点回滚及 Windows 受控轨迹。31 个记录的原始局部注解及顺序与父提交逐项一致，分开核对构造签名、字段默认值、解析后的类型注解、slots 和模式匹配参数。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Windows 私有数据只读入口与删除确认

Windows 备份的保留与验证、恢复预览和删除确认通过同一个 Harness 目标读取所有者复核已绑定的 Product 并取得原生栅栏。确认在原只读 GC 锁内核对安装历史和目标指纹，再由现有确认日志记录接受。Coding 保留安装形状、确认标识和产品准入。备份保留仍使用原独立归档发布流程。

相对 `872e6d657`，Package 和 Coding 各净减 24 行，分别为 18,415 和 68,066 行。Harness 增加 31 行至 410,414，Hosting 为 14,577 行，其他生产 Python 为 163,260 行，均持平。系统生产 Python 增加 7 行至 656,317。现有测试源码净增 16 行，改接冻结归档、预览和确认的故障探针。

Linux 上通过 166 项既有测试，其中一项为架构检查。受控 Windows 轨迹覆盖过期日志、归档保留验证、恢复预览和确认日志，包含拒绝、重试及失败顺序。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 私有数据备份状态查询

POSIX SDK 的备份状态查询使用现有围栏管理所有者打开只读 epoch，复用管理投影的备份来源，在返回前复核工作区并释放句柄。两平台共用单 Installation 投影校验，并直接使用各自的归档枚举器。Windows 仍在原 GC 读锁内区分待恢复、可验证的过期记录和未知状态。Coding 保留平台准入、Arch 安装身份、历史摘要和原错误。

相对 `ff7bc5243`，Package 与 Coding 各净减 41 行，分别为 18,439 和 68,090 行。Harness 净增 17 行至 410,383，Hosting 为 14,577 行，其他生产 Python 为 163,260 行，均持平。系统生产 Python 净减 24 行至 656,310。现有测试源码净增 18 行，用于把故障和历史轨迹探针接到实际归档读取入口。

Linux 扩展回归 43 项通过，其中包括实际 CLI、过期历史和工作区替换。唯一失败来自 Windows 投影替身仍使用无布局类型的假对象，补齐归档父路径后，该用例和 3 项冻结归档轨迹全部通过。去重后共通过 44 项行为回归，另通过 2 项架构检查。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### Hosted 普通启动与 Resume 的接入保管

AppHost 的会话控制统一处理独立 Hosted resolver 的请求校验、构造和拒绝后的释放。现有 Transcript 候选继续持有 writer，直到完成新会话的初始模型与思考级别记录。普通启动和 Resume 用 Harness 的同一个模型恢复入口，附加目录的工具审批由 AppHost 资源工具保管。Coding 提供产品身份、构造入口和适用场景。

相对 `97f3e8e19`，Coding 与 Hosted 各净减 78 行，Coding 为 68,131 行，Package 仍为 18,480 行。Harness 增加 16 行至 410,366，Hosting 为 14,577 行，其他生产 Python 增加 82 行至 163,260，增量位于 AppHost。系统生产 Python 净增 20 行至 656,334。测试源码持平。

Linux 定向回归 43 项通过，覆盖实际 Hosted 流式会话、Resume 绑定、构造失败回收、审批、附加资源访问及 AppHost 架构边界。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

#### Resume 启动准入与候选交接

Harness Session 接管对原始 Writer 和组合的启动绑定，在选择工厂之前、构造之前和交接之前复核准入。Transcript 的现有 Resume 所有者验证确定提交的意图及对应 Plan。工厂未移交时沿用 Package Product 的释放机制。交接拒绝及 Runtime 扩展宿主绑定失败复用原候选回收，清理失败仍可重试原对象。Coding 保留组合是否匹配、原错误身份和原生工厂的产品选择。

相对 `d2277f47b`，Coding 净减 23 行至 66,612，Package 为 17,447 行。Harness 增加 82 行至 411,614，Hosting 14,577 行，其他生产 Python 163,364 行，两者持平。系统净增 59 行至 656,167，成本来自准入的类型合同和候选交接能力。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 122 项现有回归通过，覆盖普通工厂释放、Embedded 与 Hosted Resume、撤销、原候选回收失败后的重试和首条输入发布。120 组原实现对照核对 Writer 复核、错误优先级、三次准入和资源释放顺序。Ruff、定向 mypy、包级依赖与文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### 已选 Capability 与资源的 Session 启动计划

Harness 现有 ProductPluginPlanSeed 直接从已核验的运行时和 manifest 装配 Capability 计划，统一关联包、实例修订、固定的来源信任及配置。混合 Base 与外部资源时，复用已有 ProductDataResourcePolicy 扩展同一组资源 owner。Coding 保留产品配置、准入策略和错误契约。

相对 `f628035cb`，Coding 净减 71 行至 68,209，Package 维持 18,480 行。Harness 增加 99 行至 410,350，Hosting 和其他生产 Python 分别为 14,577 行及 163,178 行，均持平。系统生产 Python 净增 28 行至 656,314。测试源码持平。

最终源码的 4 项 Linux 回归通过，覆盖纯 Capability 和混合 Base 启动计划、外部数据 Catalog、构造失败后重试收尾及 Hosted 流式会话。Hosted 用例首轮触及既有 20 秒超时，单独复跑在 10.65 秒内通过。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 与 macOS 待验证。

#### Store 贡献的启动装配

Harness Session 将已经捕获的 Base 与外部数据 manifest 直接交给现有的贡献投影，在同一装配点复核 Store 身份并附加依赖锁摘要。Coding 交付对应的 manifest 及原产品政策，退出投影回调。旧管理态先完成 Catalog 核验，带围栏路径先取得 Provider 权威。纯 Capability 路径保持后者的顺序。

相对 `96f213a80`，Coding 净减 16 行至 66,706，Package 持平于 17,503 行，Harness 增加 3 行至 411,442。Hosting 14,577 行，其他生产 Python 163,364 行，均持平。系统净减 13 行至 656,089，测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 73 项现有回归通过，覆盖 Session 启动、Resume、外部数据与冲突拒绝。1,024 组父提交对照核对了调用顺序、Store 投影参数和异常身份。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 与 macOS 待验证。

### Windows Worker 审阅、恢复和退休的共用证据

正常、部分、未启动、崩溃退休以及无副作用结算直接从同一个 Harness Package Product 审阅对象取得历史、启动意图和目录复核。崩溃恢复的 Supervisor、原生结算、租约修复及 C5 沿退休事务的同一绑定读取证据。原审阅仍在各事务的锁范围内重做，目录扫描、墓碑与回执的读写顺序沿用。Coding 保留名义类型、准入及每条入口的稳定错误。职责复核采用本地架构方法 `0f9bd3f`。

相对 `bf0bd0849`，Coding 和 Package 各净减 61 行，分别为 67,520 和 17,858 行。Harness 净减 79 行至 410,685，Hosting 14,577 行，其他生产 Python 163,260 行，后两项持平。系统生产 Python 净减 140 行至 656,042。测试源码增加 40 行，原冻结预期沿用。父提交对照复核了 10 个历史模块路径、23 个显式导出的签名与适用的字段、slots 和 pickle 查找。

Linux 扩展回归经定向复验后共 645 项不同用例通过，覆盖候选 CLI、审阅、崩溃恢复、历史回执、退休重放和冻结 I/O。两项 C51/C54 依赖清单断言在父提交复现相同失败。另有 2 项跳过、1 项按现有标记排除。Ruff、定向 mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

Windows Worker 的 50 个文件由 3,368 行减至 3,307 行。多数通用事务已经由 Harness 执行。剩余精简需核实记录类及各组件导入的历史使用，借助已有 Harness 类型和配置承接可以整体退出的模块。

### Windows Worker 启动与 Provisioning 共用历史

启动计划与载荷绑定、Provisioning 陈旧状态清理、恢复库存和 Package GC 从同一个 Harness Package Product 历史所有者取得启动意图、Supervisor、原生尝试和退休证明。启动意图的单条读取与批量枚举共用原日志实例。Provisioning 直接使用历史和原准入器，撤掉通过载荷程序取得恢复证据的依赖。库存保持退休、载荷、意图、原生尝试、Supervisor 的读取顺序，调用方继续持有原 GC 和描述符范围，原生清理的阶段许可沿用。Coding 保留 Session scope、产品类型、诊断及历史入口。职责复核采用本地架构方法 `0f9bd3f`。

相对 `411051427`，Coding 和 Package 各净减 59 行，分别为 67,461 和 17,799 行。Harness 净减 86 行至 410,599，Hosting 14,577 行，其他生产 Python 163,260 行，后两项持平。系统生产 Python 净减 145 行至 655,897。Windows Worker 的 50 个文件共 3,248 行。测试源码净减 11 行，其中现有 C54 清单移除了 Provisioning 已退出的两条直接依赖，原检查范围沿用。

Linux 扩展回归和定向复验共 915 项不同用例通过，覆盖历史读取顺序、启动意图、候选 CLI、拒绝与退休重放、POSIX 回执兼容。44 项跳过，8 项按现有标记排除。6 个历史模块路径和 28 项显式导出的构造签名、适用字段、slots 及可用的 pickle 查找与父提交一致。Ruff、定向 mypy、包级依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Worker 回执重放与 Product 日志绑定

POSIX 和 Windows 的回执签发共用按当前批准和策略判断能否重放的规则。两平台的保留回执读取及 Windows 恢复库存共用精确指纹匹配。Harness Package Product 统一绑定 Windows 回执、选择加入和原生批准日志，按各原生 owner 的锁和目录描述符范围读取。回执 V2 解码和 Windows 日志从实际保管者取得容量限制。Coding 继续提供产品准入、原错误与名义类型。

相对 `b24d9da2b`，Coding 和 Package 各净减 67 行，分别为 67,394 和 17,732 行。Harness 增加 40 行至 410,639，Hosting 14,577 行，其他生产 Python 163,260 行。系统净减 27 行至 655,870。测试净增 9 行，冻结预期沿用。

Linux 扩展回归与修正探针后的定向复验共 1,539 项不同用例通过，2 项跳过、2 项按现有标记排除。Windows 后端 80 条受控轨迹与父提交逐条一致，其中 67 条在两版中都与历史冻结样本有差异。6 个历史模块路径的 18 项显式导出保持签名、适用字段、slots 和可用的 pickle 查找。原生 Windows、macOS 和宿主运行时专项待验证。

### Package 的 2,000 行优先目标

在 `9b15e0005`，188 个 Python 文件共 17,629 行，距上限还需净减 15,629 行。按文件名前缀核算，Worker 106 个文件共 7,798 行，旧版切换 30 个文件共 3,187 行，私有数据 28 个文件共 3,243 行，其余 24 个共 3,401 行。扣除文档字符串后，函数体的去重语句跨度共 3,207 行，即使全部退出，文件仍有 14,422 行。要达到上限还需沿实际消费者复核哪些模块的接线、历史类型与兼容声明能够一并退出。

前次盘点的 188 个 Python 文件共 17,708 行。按原清单分组，Worker 110 个文件共 8,058 行，旧版切换 33 个文件共 3,638 行，私有数据 30 个文件共 3,518 行，其余 15 个共 2,494 行。两平台 Worker 的物化、启动意图写入和回执保管已由 Harness 接管。

按 AST 语句跨度去重，函数体占 3,266 行，函数体以外的导入占 4,027 行，其余 10,415 行含类型、签名、装配和兼容声明。即使函数体全部退出，Package 仍有 14,442 行。后续以能退出的整条入口为单位，同时核对随调用迁出的绑定、内部类型和导入。切换前与切换后的证据读取留在现有 Harness Package Product，安装与归档继续使用现有 Plugin Management 事务和 Resources 原生存储。剩余量按真实调用和兼容检查确认。

本地数据准入和移除审阅复用 Harness 的旧锁与 Desired 成对读取及移除证明，切换前使用快照入口的原限额，切换后使用既有显式限额。活跃 Source 标识统一取自已核对的库存，供本地审阅、接管和移除检查使用。CLI 的只读审阅和显式准备共享执行入口，各自保留原准入与错误顺序。

相对 `2ab294760`，Coding 净减 6 行至 68,280，Package 减少 5 行。Harness、Hosting 和其他生产 Python 分别为 410,251 行、14,577 行和 163,178 行，均持平。系统生产 Python 净减 6 行至 656,286。测试源码持平。

Linux 最终源码的 11 项定向回归通过，覆盖冻结库存、旧移除历史及拒绝首次切换。两组扩展回归各有 39 项通过，覆盖真实审阅和接管。两组启动于独立快照锁读取方案移除前，最终源码以 11 项定向回归补验改动区。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 和 macOS 待验证。

按各文件字面 `__all__` 统计，Package 本地定义并显式导出的类有 285 个，类定义至类体末尾共 4,201 行，另有 214 个本地定义并显式导出的函数。该跨度包含实现和注释。判断哪些兼容入口可以退出时，需分别核对实际消费者、历史导入及记录兼容。

操作员查询和普通 Session 由 Harness Package Product 共用 transcript 目录绑定和 Worker 回执签发。普通 Session 绑定活跃 transcript，操作员查询绑定已有快照。查询的 Product runtime 在未选中时释放。两条路线保留自己的错误、产品准入和后续发布顺序。

相对 `3ec67cd60`，Coding 与 Package 各净减 29 行，Coding 为 68,286 行。Harness 增加 37 行至 410,251，Hosting 和其他生产 Python 分别为 14,577 行与 163,178 行，系统生产 Python 净增 8 行至 656,292。测试源码新增 47 行。

Linux 定向回归 69 项通过，覆盖 Worker 事务、回执与 Session 图兼容，以及操作员查询在签发空回执时释放 Product runtime。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Worker 宿主运行时以及原生 Windows、macOS 路线待验证。

Windows 备份状态查询直接在已核验的 Product 状态目录描述符上读取失效日志。查询与写事务重放复用同一编号、编码和阶段校验。查询退出了 Restore 事务构造和关闭，写入仍要求已有的活跃事务，POSIX 仍通过既有 JSONL 读取路径核对保留状态。

相对 `a713d6163`，Coding 与 Package 各净减 8 行，Coding 为 68,315 行。Harness 增加 7 行至 410,214，Hosting 和其他生产 Python 分别为 14,577 行和 163,178 行，系统生产 Python 净减 1 行至 656,284。测试源码新增 12 行，在既有投影用例检查目录描述符和 Restore 事务构造边界。

Linux 定向回归 49 项通过，覆盖备份状态入口、原有归档兼容样本及删除、恢复、失效日志。Ruff、定向 mypy、包级依赖与文档检查通过。Windows 相关用例在 Linux 上验证逻辑与错误边界，原生 Windows、macOS 和宿主运行时专项待验证。

Harness 的只读预览与可写会话入口直接从既有 Source Catalog 绑定来源，并在拥有 epoch 权限的入口确定读取或发布模式。可写会话和管理状态恢复复用同一个工作区 epoch 校验。旧受理入口、Worker 候选开关、历史工作区选择和公开类型继续由 Coding 绑定。

相对 `7877ad80b`，Coding 与 Package 各净减 13 行，Coding 为 68,323 行。Harness 增加 16 行至 410,207，Hosting 和其他生产 Python 分别为 14,577 行与 163,178 行，均持平。系统生产 Python 净增 3 行至 656,285，测试源码行数持平。

Linux 定向回归 60 项通过，覆盖既有 Wheel 精确预览、外部来源进入普通会话、历史存储与 Resume 绑定、替换工作区时拒绝读取或恢复，以及跨状态 journal 绑定拒绝。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

Supervisor、C5、启动门、Opt-in 和回执的 V1 历史通过 Harness 分段历史统一按世代重放，每个封存段的最终修订号均在下一段解码前核对。日志保留自己的编码、领域校验和错误顺序，回执保留跨段重复指纹校验。五个 Coding journal 直接沿用共享 POSIX 限额，Windows 与独立回执解码仍保留其原限额入口。

相对 `45feb05ba`，Coding 与 Package 各净减 42 行，Coding 为 68,336 行。Harness 净减 20 行至 410,191，Hosting 与其他生产 Python 仍为 14,577 行与 163,178 行。系统净减 62 行至 656,282。测试源码净减 2 行，既有容量注入改到实际继承的限额入口。

Linux 历史兼容与 journal 回归 1,058 项通过，另外 2 项真实 Product Worker 候选与事务入口通过。80 组父提交对照覆盖逐段重放、编码损坏、修订跳跃、跨段重复回执及错误优先级。生产 Ruff、定向 mypy、包级依赖和文档检查通过。测试文件的既有导入顺序告警逐文件与父提交核对。原生 Windows、macOS 和宿主运行时专项待验证。

Harness 分段历史为回执、启动门、Opt-in 和 C5 共用 V1/V2 文件锁选择。V2 只打开既有锁，V1 首个写入者才初始化活动段的头。启动门与 Opt-in 的只读分支仍核对孤立锁，Opt-in 写入保留额外的文件与锁成对校验。各调用方保留原定锁模式、所有权切换检查、错误和清理顺序。Coding 保留记录类、编解码器和限额配置，移除五个重复的私有类型与 codec getter。

相对 `644667356`，Coding 与 Package 各净减 15 行，Coding 为 68,378 行。Harness 净减 51 行至 410,211，Hosting 与其他生产 Python 分别为 14,577 行和 163,178 行，均持平。系统生产 Python 净减 66 行至 656,344，测试源码持平。

Linux 定向回归 111 项通过，覆盖四种 journal 的 V1/V2 路线、重复写入、已有回执和中断后的拒绝或重试。与父提交对照的 480 组锁存在性、初始化、错误优先级及清理轨迹一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 和 macOS 待验证。

Harness 的 Installation 目录 owner 统一检查工作区、Product Store 和 Installation 身份，复用 POSIX 离线围栏供备份、恢复、过期和删除预览调用。Windows 的备份、恢复、确认和 Session 目录共用同一状态根、Installation 身份与原生血缘绑定。Coding 保留 Arch 的产品标识、摘要域、旧路径入口和诊断文本。两平台沿用各自的租约、读写权限和目录验证顺序。

相对 `39ad40ceb`，Coding 与 Package 各净减 55 行，Coding 为 68,393 行。Harness 净增 58 行至 410,262，Hosting 和其他生产 Python 分别为 14,577 行和 163,178 行，系统生产 Python 净增 3 行至 656,410。既有故障注入改接目录 owner，测试源码净增 7 行。

Linux 定向回归覆盖真实 Session、备份、恢复、过期和 CLI 重放。首次回归 145 项通过，另有 24 项 Windows 血缘用例仍在替换旧入口。修正注入后，包含这 24 项的血缘与历史兼容组 90 项通过。Ruff、定向 mypy、包级依赖和文档检查通过，原生 Windows 与 macOS 待验证。

按生产 Python 静态导入复核，Package 外直接导入 56 个模块，沿 Package 内的导入可到达 161 个模块。另有 26 个模块共 1,411 行没有外部静态导入路径，主要是 Worker 检查点、基座与历史切换。这些模块含公开审阅、发布与恢复入口，需结合兼容路径、存量记录和实际入口逐组判断能否退出。

已围栏 Product 的正常启动、仅基础插件和只读清单预览直接共用 Harness 的内置 Wheel 清单、物化及绑定。只读路径在宿主探测前检查全部请求制品，写入路径在基础 Wheel 之后、Capability Wheel 之前探测宿主。旧版本的制品摘要、来源目录归属和不完整 Capability 集合的校验沿用原合同。Coding 保留公开制品类型、调用签名、历史摘要、信任配置和产品目录。

相对 `ad20080d5`，Coding 与 Package 各净减 44 行，Coding 为 68,448 行。Harness 净增 72 行至 410,204，主要用于同一份可复用清单的制品和绑定；正常启动和预览退出四个 Coding 回调。Hosting 和其他生产 Python 分别为 14,577 行和 163,178 行，均持平。系统生产 Python 净增 28 行至 656,407。测试源码净增 4 行，将现有工作区替换故障注入改接实际读取入口。

Linux 定向回归通过 11 项，跳过 1 项原生 Windows 用例，覆盖制品发布与篡改拒绝、首次围栏与重开、历史内置审阅、实际 Session、依赖 Wheel 和工作区替换后的只读拒绝。另一次扩展回归在 82 项通过、1 项跳过后主动停止，定向结果作为本批交付依据。父提交对照核对 33 项制品与记录观察、8 项公开 API 结果、60 组来源装配轨迹。Ruff、定向 mypy、包级依赖及文档检查通过。原生 Windows 与 macOS 待验证。

重新按 AST 计算 Package 的函数体物理跨度，去除函数文档字符串并合并嵌套范围，得到 3,575 行。即使全部迁出，仍有 15,072 行。达到 2,000 行还需要沿真实入口成组收敛接线、记录定义和历史兼容边界，并分别核实公开类型与持久化依赖。

内置、仅禁用、旧移除及本地资源审阅通过 Harness Package Product 的同一个启动所有者。它负责首次围栏准备、既有围栏重开、原生审阅句柄和释放时的结果投影。仅禁用预检复用启动输入的设置键与旧状态清单。首次准备仍先建立必要私有根，然后依次核对已禁用设置、已配置来源、会话设置和两类旧状态。只读路径沿用原权限。Coding 保留 CLI 参数、产品准入和各类审阅及回执。

相对 `5050e539c`，Coding 净减 76 行至 68,492，Package 净减 1 行，Harness 净增 48 行至 410,132。Hosting 与其他生产 Python 分别为 14,577 与 163,178 行，均持平。系统生产 Python 净减 28 行至 656,379。测试源码持平。

Linux 扩展回归 67 项通过、5 项跳过，覆盖旧版内置、移除、本地资源、仅禁用选择和冻结回执。收敛围栏句柄后复验 10 项通过、1 项原生 Windows 跳过，最终观察顺序调整后复验 5 项通过。使用当前工作树的隔离 editable 安装解决共享虚拟环境发行版路径失配，Arch Session 端到端回归通过。24 组父提交受控对照保留首围栏、旧状态观察、现有围栏重开及两平台的投影与关闭顺序。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 和 macOS 待验证。

两平台备份写入使用 Harness Plugin Management 同一套回执构造、身份校验和清单编解码。原生归档的成员读取、发布、失败顺序和锁依旧由各平台执行。Harness Package Product 的保留状态投影直接计算回执摘要，沿用原 Product 域、回执顺序和信任状态。Coding 保留归档身份域、Plugin 标识、回执类型、注解和历史模块路径。

相对 `378875137`，Package 与 Coding 各净减 57 行，Coding 为 68,568 行。Harness 净增 84 行至 410,084，新增归属包括通用回执构造与校验、保留状态摘要和相应类型声明。Hosting、其他生产 Python 分别为 14,577 和 163,178 行，均持平。系统生产 Python 净增 27 行至 656,407，测试源码持平。

Linux 扩展回归通过 260 项，42 项跳过，7 项按原范围排除，涵盖 CLI、工作区换代与只读拒绝。针对最终源码的定向回归通过 67 项，覆盖真实 POSIX 归档、Windows 受控归档和过期投影、回执存量样本及错误。父提交对照确认公开构造签名、原类型注解、字段、slots、pickle、双平台清单字节和四种保留状态摘要相同。架构 sink 清单有一项失败，父提交和候选的 129 个实测调用点完全一致，与原冻结清单的差异相同。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

Windows 的孤儿租约审阅、干净退出修复、崩溃恢复、阶段退休和清理证据共用 Harness Package Product 已有历史所有者。CLI 的安装态检查直接使用该所有者。只读审阅仍先观察注册表再进入 GC 读锁，修复仍在注册表与 GC 写锁内复核。原生 Job 观察失败在孤儿审阅中继续传播，在 GC 观察中仍标为未知。Coding 保留公开入口、名义记录及历史导入兼容。

相对 `7a19ab742`，Package 净减 26 行，Coding 净减 30 行至 68,625，Harness 净减 41 行至 410,000。Hosting 和其他生产 Python 分别为 14,577 和 163,178 行，差值均为 0。系统生产 Python 净减 71 行至 656,380。测试源码净增 11 行，将现有故障注入改接实际历史所有者。

Linux 上 425 项既有测试及兼容探针通过，44 项跳过，8 项按非 live 与非宿主范围排除。验证覆盖 CLI、原生观察错误、租约与阶段恢复、回执字节、公开构造签名和存量 pickle。Ruff、定向 mypy、包级依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

已安装资源预览由原 Harness Catalog 投影统一执行工作区复核、组合解析、禁用 Skills 检查、已选资源编译和目录证据组装。Coding 提供默认组合、信任类别、资源加载及 Catalog 来源政策。Worker opt-in 的读取使用原日志和只读锁，两次 epoch 复核由 Harness 保管。原只读句柄及失败回收路径沿用。

相对 `6dc329f13`，Package 与 Coding 各净减 43 行，Coding 为 68,655 行。Harness 增加 78 行至 410,041。Hosting 和其他生产 Python 分别为 14,577 与 163,178 行，差值均为 0。系统生产 Python 增加 35 行至 656,451，增量来自通用预览输入和只读决策接口。测试源码持平。125 组预览准入和 9 组 Worker opt-in 父提交对照覆盖不匹配的工作区、禁用项拒绝、epoch 失效及各阶段错误顺序。

Linux 定向回归通过 24 项，含六条原冻结投影轨迹、真实已安装外部资源、工作区换代、候选 Worker 及本地资源发现。七项按既有宿主标记排除。两项公开类型保持方法签名、字段及旧 pickle 查找。Ruff、定向 mypy、包级依赖和文档验证通过。原生 Windows、macOS 和宿主运行时专项待验证。

Harness Package Product 的围栏启动流程现在在原生 epoch 打开、管理日志恢复、私有日志绑定和 Session 发布之间统一验证准入。Worker opt-in、删除确认和删除事件日志绑定在同一个持久状态根下。CLI 删除使用同一对私有日志的构造入口，Session 工厂复核这组状态的实际日志路径。Coding 保留批准和备份拓扑策略、历史布局以及同名公开状态和 Session 类型。

相对 `ea5a9f923`，Package 净减 32 行，Coding 净减 34 行至 68,698。Harness 增加 72 行至 409,963。Hosting 和其他生产 Python 分别为 14,577 与 163,178 行，差值均为 0。系统生产 Python 增加 38 行至 656,416，增加来自通用状态装配、路径合同和共享私有日志构造。测试源码持平。84 组父提交对照涵盖恢复顺序、准入失效、失败关闭、旧日志路径和 Session 绑定。

Linux 定向回归通过 63 项，覆盖首次启动、公开状态路径、CLI 删除重放、Worker opt-in、Resume 准入撤销与交接、唯一 Desired State 写入者。受影响的五项公开定义保持签名、状态字段与历史 pickle 查找。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 与 macOS 待验证。

POSIX 备份、Windows 备份候选和 Package 修复客户端直接复用 Harness Workspace 的路径解析和目录身份捕获。CLI Desired 修复通过 Workspace 记录原目录身份，并保留围栏、首次采集、重复复核和原错误的先后次序。普通和 Worker Session 由原原生 Product 工厂发出工作区凭证，Coding 保留工厂的产品包裹类型和公开凭证类型。

相对 `43e8916b4`，Package 与 Coding 各净减 26 行，Coding 为 68,732 行。Harness 增加 62 行至 409,891。Hosting 和其他生产 Python 分别为 14,577 与 163,178 行，差值均为 0。系统生产 Python 增加 36 行至 656,378，测试源码持平。210 组父提交对照覆盖客户端参数与路径拒绝、CLI 修复的守卫与错误链、Session 凭证分发。

Linux 定向回归通过 26 项，覆盖 Package 修复与失败释放、CLI/RPC Desired 重放、工作区换代、备份 SDK 和公开 SDK。33 个导出定义的构造签名、名义类型及旧 pickle 查找保持一致。Ruff、定向 mypy、包级依赖检查和文档验证通过。原生 Windows 与 macOS 待验证。

退出十个已经没有生产调用方的 Worker 历史与恢复转发。测试数据使用 Harness 的回执和 opt-in 编码器，故障探针使用生产路径实际调用的保留历史、原生阶段观测和恢复结算实现。保留公开入口、名义记录类型和历史 pickle 兼容绑定。移除这些转发及所需导入后，本批八个生产文件的其余 AST 与父提交一致。

相对 `2c6190ccd`，Package 与 Coding 各净减 43 行，Coding 为 68,758 行。Harness、Hosting 和其他生产 Python 分别为 409,829、14,577 与 163,178 行，差值均为 0。系统生产 Python 净减 43 行至 656,342，测试源码净增 19 行。

Linux 合计验证 1,387 项。首轮 1,368 项通过，补齐两处测试导入后复测覆盖其余 19 项。覆盖 opt-in 和回执重放、五流历史证明、原生阶段捕获和清理的受控轨迹、Job 缺失判断及保留 GC 引用。冻结样本沿用。生产 Ruff、定向 mypy 与包级依赖检查通过，测试文件的六处原有导入排序问题与父提交一致。原生 Windows、macOS 及宿主运行时专项待验证。

首次 Session 启动与离线 cutover 共用 Harness 的新工作区判定。Bootstrap 使用同一组默认设置路径、旧状态扫描规则和首份 B 快照校验。旧工作区沿原兼容路径打开。首次启动中断后仍验证首个 fence、快照成员和内置 Plugin 回执，只有通过验证才续跑。Coding 提供历史命名空间摘要域、设置键和旧布局的成员映射。

相对 `6c88fa17f`，Package 与 Coding 各净减 56 行，Coding 为 68,801 行。Harness 增加 84 行至 409,829。Hosting 和其他生产 Python 分别为 14,577 与 163,178 行，差值均为 0。系统生产 Python 增加 28 行至 656,385，主要来自共享输入配置与加载检查。测试源码持平。

最终版 Linux 定向回归通过 31 项，覆盖 Session 首次启动、旧工作区原路径、内置 Plugin 重试和操作员选择、离线 CLI、历史快照证据及缓存更新。192 组启动分支和 420 组快照父提交对照结果相同。公开导出和旧模块路径仍可查找，Harness 在拒绝导入 Coding 时也可独立加载。原生 Windows 与 macOS 待验证。

POSIX 私有数据删除的确认复核和 Desired 移除核对由原 Harness 删除 Journal 接管。真实调用仍先核对 Coding 删除命令、Installation 路径和 Product 离线围栏。随后由同一 Journal 重放回执，处理开始与重命名阶段，调用原目录删除，提交最终回执。Coding 提供历史摘要、目标观测规则和独立授权记录。读写入口共用待续删除和新目标的预览，分别保留原围栏。

相对 `ddfb1be36`，Package 与 Coding 各净减 22 行，Coding 为 68,857 行。Harness 增加 41 行至 409,745。Hosting 和其他生产 Python 分别为 14,577 与 163,178 行，差值均为 0。系统生产 Python 增加 19 行至 656,357，增量来自集中确认与续跑的调用入口。原检查点和目录操作早已共享，其行数不计入本批收益。测试源码持平。18 组父提交和当前版本的执行对照覆盖成功、重放、续跑及各阶段失败顺序。

Linux 定向回归通过 65 项，覆盖真实删除、崩溃续跑、CLI/SDK 生命周期、只读预览和历史记录。旧模块路径、删除 owner 类型与字段、pickle 查找保持一致。Ruff、变更文件定向 mypy、包级依赖和文档检查通过。跟随导入的 mypy 在三个未修改的 Agent 文件仍报告 229 条错误，单独检查这三个文件结果相同。原生 Windows 与 macOS 待验证。

Arch 会话私有目录的 Installation、已选清单、Product Source 校验和原生目录创建在 Harness Package Product 内完成。Windows 只读预览与 Session 创建共用路径绑定和 Epoch 配置。Coding 提供插件标识、历史摘要域和原生目录政策。Windows 创建后仍重读已选清单，预览继续通过原只读围栏。

相对 `d8de838f0`，Package 与 Coding 各净减 59 行，Coding 为 68,879 行。Harness 增加 96 行至 409,704。Hosting 与其他生产 Python 分别为 14,577 与 163,178 行，差值均为 0。系统生产 Python 增加 37 行至 656,338，主要来自共享路径绑定和产品输入类型。测试源码持平。两平台 154 组受控父提交对照覆盖外来作用域、来源变化、原生目录创建、Windows 重读和各阶段失败。5 项公开导出的签名和旧 pickle 查找保持一致。

Linux 定向回归通过 180 项，覆盖真实 POSIX Session 缓存、跨工作区拒绝、备份与删除预览，以及 Windows 根世代和确认回执的受控用例。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

POSIX Worker 的载荷与 marker 写入、空目录验证、未标记载荷读取及三类清理均已由 Harness PayloadStorage 执行。Coding 原七个私有转发只用于测试造数和故障探针，此批让相关测试直接调用同一个 Storage 实例并删除转发。冻结错误和故障注入仍走原路径。对父提交去掉七个私有名称后检查 AST，生产调用与原名义类型声明一致。

相对 `6e94929d8`，Package 和 Coding 各净减 33 行，Coding 为 68,938 行。Harness、Hosting 和其他生产 Python 分别为 409,608、14,577 和 163,178 行，差值均为 0。系统生产 Python 净减 33 行至 656,301，测试源码净增 1 行。

Linux 定向回归通过 1,218 项，包含真实 CLI 跨进程清理、三类载荷恢复、注册恢复、冻结轨迹及公开记录兼容。mypy、包级依赖事实和文档检查通过。`test_package_worker_candidate_wheel.py` 的 Ruff 导入排序报错与父提交一致，其余本批文件的 Ruff 检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

旧 Skill、Prompt、Theme 的首次受理与重放由同一份 Harness Installation 绑定选择原受理协议。完整接管与只读完成状态查询共用 Source 消费协议，独立安装、独立启用与完整接管也共用 Product 应用打开。原冻结来源、现场类型核对、重试以及关闭时点沿用。Coding 保留已部署的设置路径、来源信任配置、名义回执与公开入口。

相对 `4e48deaa1`，Package 和 Coding 各净减 26 行，Coding 为 68,971 行。Harness 增加 16 行至 409,608。Hosting 与其他生产 Python 分别为 14,577 与 163,178 行，差值均为 0。系统生产 Python 净减 10 行至 656,334。测试源码持平。594 组父提交对照覆盖接管、只读证明及单独安装或启用的故障顺序。三个旧模块的 12 项公开导出保持原签名和 pickle 查找。

Linux 定向回归通过 103 项，覆盖真实 CLI 的混合移除、Skill、Prompt 与 Theme 接管和拒绝路径，以及独立安装、启用和回执发布。按最终类型签名补验的禁用 Skill CLI 路径另通过 1 项。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

按显式 `__all__` 复核当前 Package，模块本地定义 285 个导出类和 214 个导出函数。180 个导出 slotted dataclass 有 846 个本地字段声明，函数签名占 1,103 个物理行。若这些类和签名都按当前形态留在 Coding，仅按每个类、装饰器及字段各一行计，加上现有函数签名已达 2,414 行。该估算用于确定审查重点。后续按实际调用和冻结的构造器、字段及 pickle 样本，核实哪些整组中立契约可以由 Harness 提供，哪些必须保留 Coding 类型身份。

Worker 原生批准的冻结解码验证改为直接读取 Harness 的实际日志路径。Coding 删除该日志在迁移后仅供探针调用的两个私有解码入口。公开审批值、日志构造和持久记录沿用原合同。Linux 与 Windows 回执共用新值和随机标识构造，序号、容量判断和写入继续在各自的原生事务内执行。

相对 `bae2b6c32`，Package 和 Coding 各净减 16 行，Coding 为 68,997 行。Harness 增加 2 行至 409,592。Hosting 与其他生产 Python 分别为 14,577 与 163,178 行，差值均为 0。系统生产 Python 净减 14 行至 656,344，测试源码净减 1 行。

Linux 既有回归通过 502 项，覆盖真实 POSIX 日志、冻结数据与兼容路径、Worker 候选、回执读写和故障顺序。Windows 回执的 84 组受控父提交对照覆盖重复签发、容量优先级、随机标识和持久化错误。7 项宿主运行时用例按标记排除。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 及宿主运行时专项待验证。

普通 Worker Session 的输入准入及原生平台分派跟随 Harness Session 既有的回执、Provider 和图装配流程。由同一入口验证原生 Product 类型、Runtime、已传入的 Transcript 与基础程序集类型、Worker ID 和 Resume 父记录，再选择平台回执及延迟准备。Coding 继续提供显式产品类型、平台绑定、错误及运行配额。提前拒绝未持久化 Transcript 的工厂入口、回执准备及故障处理仍保持原顺序。

相对 `d443622ea`，Package 与 Coding 各净减 20 行，Coding 为 69,013 行。Harness 增加 31 行至 409,590，包含共用验证所需的类型导入和两平台绑定参数。Hosting 与其他生产 Python 分别为 14,577 与 163,178 行，差值均为 0。系统生产 Python 增加 11 行至 656,358，测试源码持平。

Linux 既有回归通过 63 项，覆盖 Transcript 准入、真实候选目录、组合闭包及公开签名。两平台 360 组父提交对照覆盖输入拒绝、回执、Resume 绑定、图准备和故障先后。7 项宿主运行时用例按标记排除。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 及宿主运行时专项待验证。

普通 Session 与已围栏的只读预览直接使用同一份 Harness Source Catalog 装配。只读路径在宿主探测前检查所有请求的内置制品，写路径在宿主探测成功后发布 Capability 制品。旧接管、本地数据、POSIX 依赖与按需 Worker 目录仍按原顺序纳入策略。Coding 提供内置制品、旧接管的产品绑定、信任等级、配额与策略版本。

相对 `37c60a6b1`，Package 与 Coding 各净减 17 行，Coding 为 69,033 行。Harness 增加 6 行至 409,559。Hosting 与其他生产 Python 分别为 14,577 与 163,178 行，差值均为 0。系统生产 Python 净减 11 行至 656,347，测试源码持平。176 组父提交对照核对了两平台的成功、只读及每一步异常顺序。Package 现有函数与方法体的去重语句跨度为 3,884 行，顶层导入为 4,117 行，顶层类有 316 个。下一批继续核查可随真实调用方切换而整组退出的契约和装配。

Linux 既有回归通过 54 项，覆盖普通 Session 重选、只读预览、工作区换代、Worker 候选与旧版 Source 接管。1 项原生 Windows 用例跳过，7 项宿主运行时用例按标记排除。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

Windows 私有数据的预览和删除确认共用 Package Product 的原生 Product 绑定和目标观察。删除、恢复和备份过期在 Plugin Management 共用一套编号回执的读取、暂存识别、写入和重读校验。各事务仍在原锁内核对阶段与证据，恢复沿用原写入容量，过期继续校验规范化字节。Coding 保留 Arch 安装路径、产品标识、准入策略和名义类型。

相对 `dcc1937e3`，Package 和 Coding 各净减 59 行，Harness 增加 67 行，Hosting 和其他生产 Python 持平，系统增加 8 行至 656,358 行。共用编号事件的整理使 Harness 净减 34 行，Product 绑定及确认准入的共用实现增加 101 行。既有确认回执探针改为向实际目标观察入口注入数据，测试源码净增 5 行。

Linux 最终回归通过 467 项，覆盖真实 POSIX CLI 与 SDK，并核对 Windows 已冻结的事件字节、阶段、错误、锁和恢复轨迹。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

普通 Session 与显式 Package 切换 CLI 共用 Harness 的首次围栏、已围栏验证及内置插件安装。Session 仍在选择锁内判断原存储或新围栏，已围栏重试先检查原快照和安装历史。CLI 延续 POSIX 的已接受旧状态重放和 Windows 的原快照准入。Coding 提供默认设置位置、内置插件与准入政策和原公开入口。

相对 `edbf50ff8`，Package 净减 83 行，Coding 整体净减 136 行，Harness 增加 156 行，Hosting 和其他生产 Python 持平，系统增加 20 行至 656,350 行。这 20 行来自集中配置和原公开入口的兼容接线。原 Hosted 计时探针改为观察实际 owner，测试源码净减 2 行。核对 27 项公开导出及签名。Linux 主回归通过 52 项，补验通过 3 项，4 项原生 Windows 用例跳过。共享存储用例在父提交与本批均报 `transcript_writer:unsafe`。8 组 POSIX 和 Windows CLI 顺序模拟与父提交一致。原生 Windows、macOS 和宿主运行时专项待验证。

旧版本地 Source 的审阅、接受、回执重开和绑定前复验共用一份 Harness Package Product 的审阅配置与库存查询。首次接受仍按原顺序复核未安装状态、现场 Wheel 类型和同一审阅身份，重开已接受的回执使用冻结证据。Coding 保留来源选择与内置插件策略、公开记录、原错误及入口。

相对 `67dfcc832`，Package 与 Coding 各净减 90 行，Harness 增加 80 行，Hosting 和其他生产 Python 持平，系统净减 10 行至 656,330 行。PLC9 清单改指实际审阅和回执复验 owner，测试源码行数持平。Linux 冻结轨迹与架构专项 83 项通过。核对 16 项公开导出的名称、签名、原类定义及旧路径 pickle。原生 Windows、macOS 和宿主运行时专项待验证。

本批后，Package 的函数及方法体语句物理跨度去重后为 4,031 行，模块顶层导入占 4,120 行，另有 316 个顶层类。即使函数体全部退出，仍有 15,279 行。后续批次以真实消费者能否直接接入 Harness 并撤出整组绑定为验收单位，同时逐项核对旧导入、记录与产品决策的保留证据。

Windows 完整、部分、未启动和崩溃阶段审阅在 Harness Package Product 共用历史、启动意图和物理检查绑定。退休沿同一物理检查读取需复核的阶段，各状态保留独立的证据要求和发布顺序。离线恢复、安装引用和 GC 观察由既有历史 owner 直接读取，退出四个重复接线函数。只读准入继续先取 Package 静默租约，再取 GC 读锁。

相对 `3ac7e4988`，Package 与 Coding 各净减 72 行，Harness 净减 6 行，Hosting 与其他生产 Python 持平，系统净减 78 行至 656,340 行。原故障注入改指实际物理检查，测试源码净增 4 行。Linux 上的 Windows 合同、冻结 I/O 和回放组合通过 774 项，跳过 43 项，按标记排除 8 项。原生 Windows、macOS 和宿主运行时专项待验证。

注册 Worker 审阅和载荷修复的复核使用同一份栅栏内历史读取，按原顺序读取 gate、Supervisor、C5 和回执。注册与崩溃结算共享 C5 协调器装配，POSIX 状态写入使用已有原生日志绑定。证据类保留协调器要求的静态产品身份，记录、错误和原生锁契约沿用。

相对 `fe155ba0c`，Package 与 Coding 各净减 10 行，Harness 净减 64 行，Hosting 和其他生产 Python 持平，系统生产 Python 净减 74 行至 656,418 行。测试源码持平。Linux 定向回归 316 项通过，覆盖冻结恢复轨迹、载荷修复、历史证明、GC 和 V2 检查。原生 Windows、macOS 和宿主运行时专项待验证。

Linux 检查点读取、发布、追加修复和回滚由同一 Product owner 执行，writer fence 使用现有 CheckpointCommands 的原容量。Linux Package GC 直接使用 Harness 的历史证明，Coding 保留原名义类型和 Product 绑定。快照读取与前缀检查复用只读根句柄绑定和逐流读取逻辑。恢复回执的发布和解码共享字节编码，历史审阅、GC 和 V2 预检用同一编码证明归档摘要。

相对 `6277cd65e`，Package 与 Coding 各净减 45 行，Harness 净增 33 行，Hosting 和其他生产 Python 持平，系统净减 12 行至 656,492 行。依赖清单删除一个此前已退出 Coding 的 Windows 检查点导入，测试源码净减 1 行。Linux Worker 历史与恢复循环依赖组余 28 个文件、2,612 行。

Linux 定向回归与依赖检查共 1,224 项通过，覆盖检查点追加、修复和回滚，V2 预检、读取与退休，以及 Linux GC 和注册恢复的冻结轨迹。补充核对公开检查点签名、GC 类型的 pickle 查找和归档摘要字节。原生 Windows、macOS 和宿主运行时专项待验证。

POSIX 旧数据接管和 CLI 重试共用 Harness 的切换重放入口。Coding 一次绑定四类旧选择及其诊断，Harness 管理只读库存、关闭 epoch 后的重放和本地接管前的移除检查。受理回执与配置消费回执复用同一份 POSIX 目录句柄及 rooted IO 生命周期，受理的操作后复查和两个读入口的缺失语义各自保留。

相对 `69fc74abe`，Package 与 Coding 各净减 21 行，Harness 净增 8 行，Hosting 和其他生产 Python 持平，系统净减 13 行至 656,504 行。测试源码持平。

Linux 定向回归通过 121 项，其中 11 项为 CLI 端到端接管、混合移除、重放和错误资源类型拒绝。30 组目录句柄和重放轨迹的错误及关闭顺序与父提交一致。PLC9 清单中的旧禁用选择引用已更新到实际 Harness owner，相关检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

Windows 部分、未启动和崩溃退休使用完整退休 owner 的既有回执 IO、物理检查和库存绑定。各分支沿用原文件名、记录类型和错误契约，分支的复核、删除及重放顺序各自执行。启动准入和历史预检共用 Harness 的退休证明选择。作用域复核先于读取分支绑定，只有完整证明成功才排除历史尝试。

相对 `f3837892a`，Package 与 Coding 各净减 90 行，Harness 增加 84 行，Hosting 和其他生产 Python 持平，系统净减 6 行至 656,517 行。Windows Worker 历史、恢复和退休组余 21 个文件、1,571 行。测试改从实际执行 owner 取得故障注入对象，源码行数持平。

Linux 定向回归通过 1,154 项，原生 Windows 用例跳过 3 项，另有 2 项按标记排除。覆盖四类退休的拒绝和重放、候选 CLI、历史预检、冻结 I/O 与公开类型。逐条对照四类历史回执的文件名、解码类型、错误类型和消息，并核对证明失败及跳过当前尝试的作用域复核顺序。原生 Windows、macOS 和宿主运行时专项待验证。

Windows Package GC 和历史来源读取经同一个 Harness 历史证明检查目录、已退休尝试和 C5。孤儿恢复、引用核对、离线检查和 GC 证明共用现有回执与批准日志绑定。准备记录和检查点的字节上限归既有线格式类型，检查点复查准备记录时使用准备记录自己的上限。Coding GC 名义类型继续绑定产品库存和四类退休证明。四类退休事务分别由已有 Harness owner 执行。

相对 `40299b4cd`，Package 与 Coding 各净减 50 行，Harness 净增 22 行，Hosting 和其他生产 Python 持平。系统净减 28 行至 656,523 行。测试源码持平。Windows Worker 历史、恢复和退休组余 21 个文件、1,661 行。

Linux 定向回归通过 1,290 项，跳过 1 项原生 Windows 用例，按标记排除 1 项。覆盖历史快照、检查点、持久化读取、恢复与退休；另核对 11 组模拟 GC 路径与父提交的读取、异常、描述符释放和最后复核顺序，及 Coding GC 类型的 pickle 查找。原生 Windows、macOS 与宿主运行时专项待验证。

CLI 管理和只读预览直接使用 Harness 既有 Product epoch 布局。Harness 负责打开 CLI 管理使用的 POSIX epoch，并从预览持有的同一布局取打开参数及清单根。Session 与 CLI 的写入装配使用已有管理状态的五个字段，再绑定三项 Coding Journal，保留公开状态对象的八个字段和恢复后的复核。相对 `d5baa6d73`，Package 和 Coding 各净减 7 行，Harness 净减 2 行，Hosting 和其他生产 Python 持平，系统净减 9 行至 656,551 行。测试源码持平。

在 `40299b4cd` 上核实 Windows Worker 的 50 个文件共 3,683 行，其中按文件名归集的历史、恢复和退休链 21 个文件共 1,711 行。现有 Harness 已执行这些链路的多项事务，后续缩减空间需扣除必须保留的身份绑定及公开记录。全 Package 显式导出且在本模块定义的 285 个类、214 个函数，仅头部、装饰器及类字段就占 2,631 个物理行。该数字是现有声明成本，不能直接推导最终下限。若保持现有排版与字段结构，需要验证哪些兼容类型可以由共享契约承接，哪些必须保持名义类型。Worker 冻结探针明确校验部分对象的模块路径、字段和 `__slots__`，应先按实际消费及持久记录核实兼容范围，再调整类型归属。

Linux 定向回归通过 46 项，原生 Windows 跳过 1 项。覆盖数据和依赖来源、CLI 只读尾部、SDK 事务重放、Session 恢复及冻结预览，另核对公开入口签名、管理状态的字段顺序和两种 epoch 打开模式。原生 Windows、macOS 和宿主运行时专项待验证。

旧版内置、仅禁用和已移除本地插件的采纳由 Harness 按各自准入选择原生 epoch。三条路径沿用先接受、释放 epoch、再打开写入应用并重放 Desired 的顺序。内置审阅在首道围栏前验证管理历史的逻辑，和围栏后的库存读取共用既有历史校验，保留各自的错误和记录。旧证据读取与库存枚举从声明取得允许的域，延续两条读取入口的范围。

相对 `b46e050fe`，Package 与 Coding 各净减 29 行，Harness 净增 7 行，Hosting 和其他生产 Python 持平，系统净减 22 行至 656,560 行。测试源码行数持平。

Linux 定向回归通过 88 项，原生 Windows 内置迁移用例跳过 1 项。36 组模拟采纳的打开、关闭和失败顺序，以及快照读取和枚举的域检查均与父提交一致。Coding 的四处公开导出与函数签名保持一致。原生 Windows 和 macOS 待验证。

POSIX 私有数据 CLI 与 SDK 共享已有 Harness Product 保管组件的原生类型绑定和关闭。SDK 的打开后工作区复核由同一组件负责失败交接，保留原始异常和关闭失败说明。CLI 仍在打开后解析命令输入。POSIX 与 Windows SDK 及 POSIX CLI 共用 Arch 到期计划的 Installation 校验，各入口沿原来的时机拒绝不匹配的计划。

相对 `19da64420`，Package 净减 13 行，Coding 整体净减 15 行，Harness 净增 12 行，Hosting 和其他生产 Python 持平，系统净减 3 行至 656,582 行。测试源码行数持平。

Linux 定向回归通过 49 项，包含 CLI 提交、SDK 工作区置换、只读拒绝和旧记录冻结样本。18 组 Product 交接观察保持校验顺序、首个错误、关闭次数及失败说明。Windows CLI 在 Linux 上覆盖入口路由，原生 Windows 与 macOS 待验证。

普通 Session 经实际回执 owner 使用现有 Harness 载荷保管的规划、物化和请求绑定。两平台退出四次导入期的载荷方法装配和 Session 重复传入的规划函数。Windows 准备以同一载荷 owner 发布意图，直接创建既有 Provisioning 状态对象。意图和 Provisioning 复用同一回执身份校验，各自保留阶段、凭据及失败检查。

相对 `a895fa82b`，Package 与 Coding 各净减 19 行，Harness 净增 2 行，Hosting 和其他生产 Python 持平，系统净减 17 行至 656,585 行，测试源码行数持平。

Linux 定向回归通过 189 项，覆盖实际 Product 事务、提前失败、Provider 交接和 Windows 记录复读。另核对两平台旧公开导入与适用的 pickle，确认回执 owner 在独立导入时也取得原有载荷组件。原生 Windows、macOS 与宿主运行时专项待验证。

普通 Session 与操作员查询共用 Harness Session 的 Worker Provider 选择和准入。既有选择 owner 先读取候选，再按各入口的时钟和时长发出准入，随后取 owner 快照。查询的图输入由原执行入口组装，Coding 的私有查询策略类和 Provider 选择协调退出。图准备直接读取 Receipt owner 已有的平台身份，Coding 保留固定查询定义、候选与产品授权绑定、原公开入口。

相对 `8f09cf423`，Package 与 Coding 各净减 147 行，Harness 净增 51 行，Hosting 和其他生产 Python 持平，系统净减 96 行至 656,602 行。既有架构测试删去已退出的一条 Coding 导入，测试源码净减 1 行。两种准入时长和两类产品政策来源组成的 29 组成功及失败轨迹均与父提交一致。16 个公开值通过新旧导入路径核对，两份旧组装方法的 pickle 可重开、调用及重存。

Linux 定向组合通过 289 项，跳过 1 项，按标记排除 16 项。加入 pickle 兼容后的 54 项冻结组装与交接探针全部通过，和主组合重叠。宿主运行时专项、原生 Windows 和 macOS 待验证。

Windows C5 和 Supervisor 由现有 Harness Product 历史访问组件统一校验原生 Product 身份和状态根。两条日志和原生 Provisioning 共用 Resources 的已有日志文件组件核对锁和读取。Supervisor 与 Provisioning 用同一个缺锁判断阻止围绕存量日志创建新锁。C5 的提交头复核和 Supervisor 的状态转换仍由各自日志执行。旧记录名称也由现有历史名称组件提供给围栏的只读来源捕获和历史回放。

相对 `af51d58b9`，Package 与 Coding 各净减 12 行，Harness 净减 8 行，Hosting 和其他生产 Python 持平，系统净减 20 行至 656,698 行。测试调整原故障注入位置及固定文件名，源码净增 10 行。两份公开日志模块的导出和签名与父提交一致。Linux 定向组合通过 423 项，跳过 45 项，按标记排除 8 项，覆盖历史捕获、冻结 I/O 及失败路径、原生桥接和依赖方向。原生 Windows 与 macOS 待验证。

首次发布、只读验证、来源绑定与 Session 解析都从同一内置 Wheel 规格取得名称和版本。Harness 现有制品组件负责计算制品名、分发名及元数据，Coding 继续声明产品版本和插件清单。原规格的字段、slots、pickle 与制品字节经原探针复验。

相对 `3472d821b`，Package 与 Coding 各净减 11 行，Harness 净增 5 行，Hosting 和其他生产 Python 持平，系统生产 Python 净减 6 行至 656,718 行。测试源码持平。Linux 定向回归 110 项通过，另有 48 组解析观察与父版本逐项一致。原生 Windows 用例跳过 1 项，原生 macOS 未运行。

在 `af51d58b9` 上，Package 函数体去重后占 4,342 行。显式导出且在本模块定义的 285 个类、213 个函数，其类头、函数签名和数据类字段声明在现有排版下共占 2,591 行，包含类和函数装饰器。按外部消费者、旧 pickle 和持久格式核实整组可以退出的声明及接线，才能核算达到上限所需的净删减。

首次发布、存量读取和 Session 插件解析共用 Harness 的内置 Wheel 身份来源。旧归档此前可以通过围栏重开，但实际插件解析只比较新构建的原版摘要，拒绝已认可的 Arch 和 LSP 变体。解析现在复用原生文件验证所用的固定清单，按对应插件的准确文件摘要和留存大小限额接受历史变体。Product 的清单、贡献和信任判断继续在原调用顺序执行。

相对 `de7eab732`，Package、Coding 和系统生产 Python 各净减 9 行，Harness、Hosting 和其他生产 Python 持平。测试源码净增 36 行。用正式 Product 布局重开旧工作区、初始化 Session 并启用 Arch 和 LSP 后，两者均写入启动回执，同长度篡改仍被拒绝。

Linux 主组合 93 项通过，原生 Windows 用例跳过 1 项。48 组原解析探针的候选与父代码观察逐项相同，其中 39 组在两边都与更早的冻结轨迹存在差异。最终完整 Session 存量复验单独通过，原生 Windows 和 macOS 待验证。

Windows 私有数据恢复的代际意图和根回执直接交由 Harness 的现有安装根组件。在原离线事务内，恢复协调者先从 Coding 复核 Installation 与状态根，再将实际恢复计划、代际编号及重新验证的目录身份交给该组件。Coding 的两段代际写入转接退出，保留根路径绑定。既有故障注入指向实际代际回执发布。

相对 `e151d3b83`，Package 和 Coding 各净减 61 行，Harness 净增 26 行，Hosting 和其他生产 Python 持平，系统生产 Python 净减 35 行至 656,733 行。测试源码净减 14 行。

Linux 上 179 项定向回归通过，覆盖根代际、事务恢复、回执格式、备份过期、CLI 合同和依赖方向。两处模块的 6 个公开导出与基线的旧导入路径、签名、字段及 slots 一致。原生 Windows 删除后恢复用例按平台条件跳过，原生 macOS 未运行。

注册后、启动前的 POSIX 载荷修复复用 Harness Worker 的私有载荷存储。历史审阅、Package GC、V2 切换和原生恢复使用同一修复日志配置直接读取或发布，Coding 保留原记录、错误类型及公开入口。冻结探针沿实际日志和恢复 owner 注入同样的失败，保留原文件名、记录字节及发布后重试行为。

相对 `ec2f12b65`，Package 和 Coding 各净减 45 行，Harness 净增 31 行，Hosting 和其他生产 Python 持平，系统生产 Python 净减 14 行至 656,768 行。测试源码净增 4 行。保留两条旧 callable 路径，已用协议 4 和 5 的父版本日志与文件名函数 pickle 复验实际解码。

Linux 主组合 329 项通过，覆盖冻结恢复、V2 历史、GC 和真实 CLI 跨进程空阶段修复。运行中加入旧 pickle 别名后，已加载的依赖清单有 1 项失败。最终版复跑相关依赖断言、旧值和修复探针，98 项通过。按既有标记排除需要宿主运行时的三项注册崩溃集成，原生 Windows 和 macOS 待验证。

删除事件和删除确认共用 Harness Plugin Management 的私有 JSONL 存储，覆盖读取、追加、坏尾部处理和记录编码绑定。只读路径仍在取共享锁前核对现存文件，原确认序列检查、持久化与平台元数据继续按各自约束执行。

相对 `2ce277519`，Package 和 Coding 各净减 5 行，Harness 净减 65 行，Hosting 和其他生产 Python 持平，系统净减 70 行至 656,782 行。测试源码持平。Linux 定向回归 77 项通过，包含冻结历史格式、旧类型身份、删除回放、确认绑定和 Windows 合约探针。原生 Windows 和 macOS 待验证。

POSIX 恢复、恢复确认与备份过期共用 Plugin Management 的私有日志存储。三个调用路径使用 Journal 已有的外部加锁 JSONL、私有根和文件检查、重复键拒绝及两类限额。恢复和确认全程严格读取；过期读路径严格读取，写路径可以修复坏尾部。原恢复和过期阶段校验、调用时读取限额、产品错误与类型继续各就其位。Windows 原生记录和锁由原 owner 提供。

相对 `b2f32f828`，Package 和 Coding 各净减 13 行，Harness、Hosting 及其他生产 Python 差值为 0，系统生产 Python 净减 13 行至 656,852 行。现有冻结探针调整了一个内部故障注入签名，测试源码行数差值为 0。最终版主组合 92 项通过，包含旧记录字节、实例字段、限额变化后拒绝、坏尾部修复及真实 POSIX 归档保留。CLI 和 SDK 的只读拒绝补验 3 项通过。原生 Windows 和 macOS 待验证。

Linux Worker 的五流快照、保留审阅、检查点和 V2 切换共用同一快照配置及其留存读者。检查点读取、发布、修复和回滚在各自原有的保管范围内复用一次 Product 访问绑定与原命令，继续按调用时的限额处理原记录。Product 类型与 ID 校验归 Package Product，Coding 保有原记录类型和公开入口。

历史保管部分使 Package 和 Coding 各净减 12 行。复跑又定位到注册载荷修复意图的七个字段曾移入基类，父版本同样无法通过冻结的类反射合同。七个字段恢复在原 Coding 类型上，Harness 继续提供校验和编解码。

相对 `a970a604e`，Package 与 Coding 各净减 5 行，Harness 净减 4 行，Hosting 与其他生产 Python 持平，系统生产 Python 净减 9 行至 656,865 行。15 个历史相关公开导出的旧路径、签名、字段和 slots 经父状态对照一致。测试源码持平。

Linux 初轮 1,307 项通过。加入统一 V2 读者后，257 项通过，冻结的注册记录反射在父版本和候选上同样失败。恢复字段声明后，291 项通过，另有 2 项按标记排除，包含原失败用例、记录 pickle、存量回放、真实 Product 恢复以及 C50/C54 约束。Ruff、mypy、包依赖事实和文档检查通过，原生 Windows 和 macOS 待验证。

已修复同名 v1 内置 Wheel 的旧工作区重开。新建工作区发布原冻结 Arch 和 LSP 字节。对 `a06aec91e` 生成的两份存量变体，Coding 按文件名固定其字节数和 SHA-256。Harness 沿原生读写路径复核私有目录、文件类型与硬链接数，返回磁盘上实际验证的字节。已有围栏用该摘要绑定 Source 并保留原 Desired 选择。变体调用的 provider SDK 私有入口仍由原 owner 提供。

相对 `9814252f0`，Package 增加 14 行，Coding 增加 34 行，Harness 增加 20 行，Hosting 和其他生产 Python 持平，系统增加 54 行。增长用于真实存量兼容。既有局部探针新增复现用例及两份变体字节，原指纹记录保持一致，测试 Python 净增 96 行。

Linux Source 和 Wheel 组合通过 30 项，Windows 原生 1 项跳过。普通 Session、真实 Product 入口和依赖方向组合通过 3 项。最终存量复验用留存字节重开真实围栏，重新激活 Session 并读取两个原选中插件的清单。Desired 快照与留存 Wheel 字节均与重开前一致，同长度篡改被拒绝。Ruff、mypy、依赖事实和文档检查通过，原生 Windows 和 macOS 待验证。

旧本地 Source 的独立取证、实时审阅和接受后绑定共用一套取证配置。审阅与取证复用同一个已绑定的首次围栏库存查询，原临时目录前缀和两次库存比对进入同一 Harness 路径。仅禁用、内置、移除和活动本地四条迁移路线共用禁用选择投影，各自继续按原审阅和操作凭据提交。

相对 `4d4c517c7`，Package 和 Coding 各净减 11 行，Harness 净减 1 行，Hosting 和其他生产 Python 持平，系统净减 12 行。测试源码净减 4 行，既有架构断言按真实禁用选择读取位置更新。

父提交对照覆盖两条入口的 28 组取证轨迹、四类审阅的 30 组禁用选择和 16 个显式导出。相关证据回归 107 项通过，当时两项内置 Wheel 指纹失败。父提交的真实 POSIX 读取器拒绝了原冻结 Wheel，后续修复复验见上文。

最终 Linux CLI 复验 14 项通过，覆盖 Skill、Prompt、Theme、内置、移除和仅禁用路径，共 111 项按定向筛选排除。随后在 `9814252f0` 上运行的更广 CLI 组合 132 项全部通过。快进纳入 `85c1fb9c6` 后，旧版与存量变体的 Wheel 字节及真实围栏重开组合 4 项通过。Ruff、mypy、依赖事实和文档检查通过，原生 Windows 和 macOS 待验证。

Windows Worker 的六流基线、阶段与切换标记文件名由同一个 Harness 名称模块提供。切换记录直接引用它，旧根路径及组件路径共用原兼容导入机制。旧来源允许列表从同一组准备工件和基线名称派生，切换标记仍由读取器按所处阶段单独核对。GC 名称、C5 证明和 Desired 摘要的测试直接使用 Harness，Coding 的私有测试转发退出。

相对 `a21793825`，Package 净减 42 行，Coding 净减 40 行，Harness 净增 10 行，Hosting 和其他生产 Python 持平，系统净减 30 行，测试源码净行数持平。

Linux 定向回归 263 项通过，1 项跳过。C50/C54 两项通过。独立进程逐一核对三个模块名的六种导入顺序、原星号导出与显式切换标记，33 个文件名的接受和拒绝与父提交一致。直接导入 Harness 名称模块时无需加载 Coding 或原生读取器。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 和 macOS 待验证。

Windows Worker 的持久化基线读取和切换候选审阅直接使用已有的 Harness Package Product 历史命令 owner。它从同一历史绑定取得 Product ID、检查点解码器与私有回执读者。审阅在原离线与 GC 范围内读取基线、复核旧检查点并重读基线。Coding 保有原记录类型和晚绑定切换解码器，旧租约、标记与基线变更仍按原次序检查。

相对 `6a731b3c7`，Package 和 Coding 各净减 44 行，Harness 净增 6 行，Hosting 与其他生产 Python 持平，系统净减 38 行。测试源码净增 1 行，现有故障注入指向实际复核入口。父提交对照覆盖 16 组切换审阅成功和失败轨迹，4 个公开导出及其原模块路径、签名和适用的字段和 slots 一致。

Linux 定向回归 236 项通过，覆盖冻结持久化读回、历史来源、基线字节、检查点和切换标记。C50/C54 方向约束两项通过。Windows 原生退休与历史路线在当前平台跳过，原生 Windows 和 macOS 待验证。Ruff、mypy、依赖事实和文档检查通过。

现有安装的启用、禁用和卸载在 Harness 的命令记录上共用构造。CLI、SDK、RPC、终端以及默认插件启动继续提交原来的操作 ID、库存修订、actor 和政策版本。Coding 的 CLI 卸载与中断修复共用操作权限绑定，修复重用 Workspace 的目录身份捕获。回放仍先比较目录身份，再解析路径，并在成功时复核调用方的工作区凭据。

相对 `1724113c6`，Package 与 Coding 各净减 7 行，Harness 净减 4 行，Hosting 和其他生产 Python 持平，系统净减 11 行，测试源码持平。父提交对照确认 18 组命令字典与六种 pickle 协议的字节一致，33 组工作区和作用域组合的修复顺序与错误一致，两条已发布模块别名解析到原有 owner，10 个显式导出的签名或值一致。

Linux 主回归 112 项通过，5 项跳过，79 项按定向筛选排除。最终复验 21 项通过。架构套件 76 项通过，包读取位置清单和 Session 命令注册器位置两项在父提交复跑时同样失败。Ruff、mypy、依赖事实及 9 项文档检查通过。原生 Windows 和 macOS 待验证。

外部资料、依赖包和 Worker 的 Wheel 绑定通过 Harness 一次绑定记录 schema 与 Journal codec。POSIX 与 Windows Worker 共用 Coding 的准入参数、绑定类型和字节上限，各自沿原有文件、锁和回执通道读写。旧本地 Source 目录与其他 POSIX 目录使用同一种 codec 绑定，保有原审阅证明及严格的重复 JSON 键检查。

相对 `6b50de3ee`，四个 Coding Source 目录文件从 444 行降至 389 行，Package 与 Coding 各净减 55 行，Harness 净增 1 行，Hosting 和其他生产 Python 持平，系统净减 54 行，测试源码持平。父提交对照覆盖外部资料、依赖包、Linux Worker 和 Windows Worker 的公开导出、调用签名、旧模块路径、字段、编码字节、拒绝结果及全部六种 pickle 协议。

Linux 主回归 112 项通过，另有 1 项跳过和 7 项按标记排除。最终目录绑定复验 86 项通过，覆盖旧本地来源接管、安装和重放、记录损坏拒绝与发布故障。Ruff、mypy、依赖事实及文档检查通过。原生 Windows 和 macOS 待验证。

#### Wheel Source 固定字段与历史版本

Harness Package Product 的原有回执类型持有 Data、Dependency、Worker 和旧本地 Source 的固定字段表。Data 和 Dependency 共用来源、文件名和围栏身份字段。Worker 的准入字段继续使用原编解码器，Linux 日志和 Windows 回执使用同一记录类型。旧本地 Source 继续按历史版本读写 Resource 类型字段。Coding 提供名义类型和原目录配置，保留文件名、大小限制及信任策略。职责复核采用本地架构方法 `0f9bd3f`。

相对 `ba60797ae`，Coding 和 Package 各减少 28 行，分别为 66,545 与 17,380 行。Harness 增加 16 行至 411,631 行，Hosting 为 14,577 行，其他生产 Python 为 163,364 行。系统净减 12 行至 656,117 行，测试源码持平。

Linux 上 93 项现有测试通过，覆盖围栏内捕获与重开、旧来源回放、只读目录、故障清理及架构依赖，按原选择器排除 7 项宿主运行时路线。6 组父提交对照核实公开类型的构造签名、slots、字段顺序、wire 字典、拒绝结果和六种 pickle 协议。Ruff、定向 mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 待验证。

#### Wheel Source 的文件名与制品核验

Harness Package Product 的现有 Source Catalog 从绑定记录取得文件名规则和长度限制，供 Data、Dependency、POSIX Worker 和 Windows Worker 捕获使用。Dependency 目录在捕获前校验文件名，在读入或重开受控制品后复核 Wheel 元数据。Coding 提供名义类型、产品规则和字节限额。原锁、原子发布、只读重开及文件描述符关闭顺序沿用。职责复核采用本地架构方法 `0f9bd3f`。

相对 `a5f734393`，Coding 和 Package 各净减 23 行，分别为 66,427 和 17,357 行。Harness 净减 10 行至 411,725 行，Hosting 与其他生产 Python 维持 14,577 和 163,364 行，系统净减 33 行至 656,093 行。测试源码行数持平，原故障注入接到 Harness 实际运行的元数据复核入口。

69 组父提交对照覆盖 Data 和两平台 Worker 的文件名准入、Dependency 元数据拒绝的错误和因果顺序，以及三种公开绑定记录的构造签名、wire 字典和 pickle。Linux 最终定向回归通过 89 项，涵盖真实 CLI 安装、围栏内捕获、只读重开、制品替换拒绝及冻结发布和出错清理。7 项按原标记排除。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 和 Worker 宿主运行时路线待验证。

内置插件安装后的启用、审阅移除墓碑、旧本地插件启用和 Worker 候选状态调整共用 Harness 的 Desired 命令构造。命令沿已有动作映射取得目标状态，使用原 Product actor、政策版本、预期库存修订和幂等键，各入口保留独立的准入与提交结果判定。严格的审阅重放用已解析的 Journal 记录直接复用首次启用证明，保留后来操作者的选择。

普通 Session 的兼容检查在同一入口顺序检查 Settings 与旧状态，启动回调直接加载默认或供应的 Settings 路径。首次切换和重试仍在原有状态检查后选择各自入口。相对 `d5947190d`，Package 和 Coding 各净减 26 行，Harness 净减 9 行，Hosting 和其他生产 Python 持平，系统净减 35 行。既有 PLC9 清单更新实际启动入口、旧设置常量和审阅 owner 的位置，测试源码净增 15 行，沿用原来的精确集合及次数断言。

32 组父提交对照覆盖启动设置路径取得、准入及版本读取次序，105 组对照覆盖审阅历史的接受和拒绝。启用、禁用和移除分别核对三个库存修订的原命令字段。原来没有 actor 的更新记录继续按原规则处理。

Linux 主组合通过 85 项，另有 1 项跳过和 1 项按标记排除。发现的 PLC9 清单引用与语义词项两处失败在对齐现行 owner 后完成 13 项复验。另有 5 项 Hosted 和墓碑补充回归通过，最终历史兼容和启动路径复验 36 项通过。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 和 macOS 待验证。

POSIX Arch 备份、恢复、过期和删除直接取得 Installation 的 Product 绑定与现有 Harness 围栏。删除预览只负责自己的观察和计划。原工作区、作用域、Store 检查的顺序及过期前复核继续执行。过期预览直接使用恢复归档，不临时构造恢复 owner。两平台的 SDK 恢复确认分别以备份 ID 和已审阅恢复计划为入参，沿各自原入口处理。

相对 `b2949a897`，Package、Coding 和系统生产 Python 各净减 23 行，Harness、Hosting 和其他生产 Python 持平。19 个未使用的内部导入退出，测试源码净减 4 行。64 组父提交对照覆盖布局类型、Product 类型、Product ID、工作区、作用域与 Store 组合，取得事实的顺序及错误一致。

Linux 通过 86 项定向回归，覆盖真实 CLI、SDK、备份、删除、恢复与过期以及历史回放。最终的回调绑定在 45 项相关回归中复验通过。另核对 12 个历史模块路径、33 个显式导出与 28 个类型 pickle 查找。原生 Windows 和 macOS 待验证。

Windows Worker 的恢复库存和历史复核直接调用 Harness 的正常、部分、未启动和崩溃退休 owner。回执路径、删除前复核和冲突扫描从同一记录配置取得文件名前缀。四条操作入口及原产品错误和回执类型继续保留。已有故障注入直连实际 Harness 方法，保持原有回放断言。

相对 `693cfbf4b`，Package 和 Coding 各净减 30 行，Harness 净减 5 行，Hosting 和其他生产 Python 持平，系统净减 35 行。本批退出 30 个内部转发名，测试源码净减 14 行。

最终生产代码通过 280 项 Linux 定向回归，包括 Windows 命令合同、退休后历史复核、原回执及失败回放、C50/C54 依赖约束，另有 2 项跳过。18 个显式导出、5 个旧模块路径、类型 pickle 查找和退休文件名正则均已复核。原生 Windows 和 macOS 待验证。

Windows Worker 的 50 个 `product_worker_windows_*.py` 文件共 3,689 行，其中函数体语句跨度 360 行，另有 71 个顶层类与 126 个显式导出。退出的三项文件名导出继续由历史别名提供。平台事务已在共享组件内，剩余文件需按实际数据兼容、公开入口及接线责任核验整组退出条件。

旧本地插件的安装和启用共用 Harness Package Product 的 Desired 历史校验。已禁用状态必须与首个安装事件精确一致，已启用状态必须匹配原接受的启用事务。启用发布后仍独立核对当前选择和历史。独立重放入口在应用打开后取得作用域，若取得失败则释放应用。完整接管继续重用先前取得的作用域。

相对 `5d89ca61e`，Package 和 Coding 各净减 1 行，Harness 净减 3 行，Hosting 和其他生产 Python 持平，系统净减 4 行。19 组父提交对照覆盖初次安装、幂等回放、历史替换、启用拒绝和发布后变更，读取、写入顺序及错误一致。两组作用域失败对照验证应用只释放一次，释放失败以附注随主错误返回。

Linux 通过 38 项定向回归，覆盖独立安装、启用、CLI 接管、故障后重放及 Harness 依赖环。Ruff、mypy、依赖事实和 9 项文档检查通过。原生 Windows 和 macOS 待验证，测试源码持平。

当前 Package 函数体语句跨度去重后为 4,415 行，排除函数文档字符串。即使全部退出，仍有 15,649 行。Worker 与旧版切换的全部库存合计 13,115 行。即使两组全部退出，私有数据及其他 Package 文件仍有 6,949 行。要到 2,000 行，还需要沿实际调用链使整组文件退出，并逐组核实名义类型、历史导入和存量记录。

首次围栏的禁用、内置和已移除三条接受路径共用 Harness Package Product 的采用入口。该入口从同一布局绑定接受 Epoch 和应用打开参数，先提交接受并关闭 Epoch，再打开应用重放。Coding 提供真实审阅选择、移除 ID 和 Windows 准入。旧快照的锁、Desired 和 Source 六处必需成员读取统一使用已有快照读取者，原读取上限、围栏复核和缺失错误保持。Desired 的可选观测仍允许缺失。

相对 `fa9cd451d`，Package 和 Coding 各净减 40 行，Harness 增加 23 行，Hosting 和其他生产 Python 持平，系统净减 17 行。测试源码持平。44 组父提交对照覆盖实际 Coding 入口的参数、成功、关闭、双重失败和清理优先级，其中 Windows 入口使用受控原生所有者。

Linux 定向回归通过 109 项，覆盖旧版接受与撤销后的重放、原生 POSIX CLI 和普通会话重试。最终版将缺失错误延后到围栏复核后构造，8 项受影响用例复验通过，另有 5 组读取与失败次序对照。27 个 Coding 导出保持原声明。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 和 macOS 待验证。

POSIX 分段历史、V2 文件名和 Windows Provisioning 的三个 Package 转接文件退出。九个生产调用模块直接使用现有 Harness Worker owner。原根路径和组件路径沿既有兼容路由解析到同一 Harness 模块，原导出对象、签名与存量 pickle 可继续读取。模块级 `__name__`、`__spec__` 和源码定位指向 Harness。

相对 `522ba5344`，Package 净减 60 行，Coding 与系统生产 Python 各净减 54 行，Harness、Hosting 和其他生产代码行数持平。C50/C54 的既有断言继续检查实际调用方和限定导入集，清单同步记录本次直连与此前 Worker 错误构造共用后留下的实际依赖。

Linux 验证累计 1,348 项通过，其中早期验证发现的一项 C50 清单失败在对齐原 AppHost 和 Windows 孤儿审阅依赖后复验通过。另有 4 项跳过、1 项按标记排除。18 组独立进程覆盖三种模块各自的根路径、组件路径与 Harness 导入顺序，核对共享对象、模块规格和旧 pickle 名称。Ruff、mypy、依赖事实及文档检查通过。原生 Windows 和 macOS 待验证。

本批将 Coding 和 Harness 的 46 个仅携带错误码的 Worker 异常构造统一到 Harness Worker。原具体异常类型、`RuntimeError` 捕获、错误码、参数及历史 pickle 一致，具体类型继承共享的异常构造。Windows 载荷与 Provisioning 库存读者直接接入既有 Product GC 保管，两处转发退出，载荷库存的原生根准入归 Harness Worker。旧版来源保留字与 disabled-only 接受共用旧安装库存的固定成员集。

相对 `18b7f555a`，Package 与 Coding 各净减 42 行，Harness 增加 16 行，Hosting 和其他生产 Python 持平，系统净减 26 行。测试源码持平。首次围栏切换原型撤回，其 24 行系统增量未纳入成果。

Linux 上共 1,420 项既有回归通过，覆盖 Worker 历史、回执、恢复、阶段查询、旧接受、普通 Session、CLI 和 Hosted，其中另有 1 项跳过、1 项按标记排除。46 类异常逐一对照父提交，构造签名和六种 pickle 协议的字节一致。Ruff、mypy、依赖事实及文档检查通过。原生 Windows 和 macOS 待验证。

在 `567b042f9` 的 AST 盘点有 5,189 行函数体、4,626 行函数体外导入、827 行导出清单和 920 行类字段声明。各模块累计显式导出 574 项，其中 285 项对应本模块定义的类，213 项对应本模块定义的函数。即使全部函数体都能退出，也还有 15,761 行。2,000 行目标还需要按实际入口收敛整组接线和契约。继续为历史导入、外部接口、持久化和名义类型定位各自的兼容证据，复用已生效的 Harness 类型与执行入口。

在 `368569730` 的 20,588 行上重新统计，AST 函数体语句的物理跨度去重后为 4,668 行，排除函数文档字符串。即使整段清空这些函数体，仍有 15,920 行。继续按真实消费者逐条核实产品接口、持久化和动态历史导入，将能够整组退出的模块与仍需保留公开契约的模块分开核算。

Windows 私有数据的 SDK 与 CLI 沿原 Product 取得路径进入。归档过期的预览、批准和执行共用已有 Restore 事务的保管；确认、恢复和删除的 Product 绑定走同一校验，删除的所有者 ID 来自确认合同。原生状态根、当前 Store、锁次序、批准与写入前复核沿用。备份、删除、恢复和过期的实际执行继续由既有 Harness owner 承担。

相对 `abccf6333`，Windows 私有数据从 1,791 行降至 1,787 行，Package、Coding 和系统生产 Python 各净减 4 行。Harness、Hosting 和其他生产 Python 持平。两份兼容探针的故障注入位置随调用方调整，原冻结预期沿用。40 组 Product 绑定对照覆盖有效绑定、错误类型、Store、命名空间和状态根换代。

最终候选在 Linux 通过 253 项既有定向回归，含 Windows CLI 合同、确认、恢复、过期、删除和冻结回放。Ruff、mypy、包依赖事实和文档检查通过。原生 Windows 和 macOS 待验证，初版的扩大 POSIX 套件随候选更新而停止。

该批复核表明复用同一事务后，余量主要在产品计划、批准、旧记录和入口。当前整组 Package 的函数体语句跨度为 4,501 行，即使按全部退出估算仍有 15,888 行。下一组审查以可实际退出的模块为交付单元，同时核对公开 SDK 和命令、已发布版本的记录写入路径，以及读取存量记录和动态旧路径的消费者，再沿实际能力核算能够随实现退出的类型与接线。

后续优先从 `product_worker_*` 的 24 个被 Package 外生产模块直接导入的文件切入。这个入口盘点基于 `567b042f9`，24 个文件合计 2,888 行。该前缀现有 110 个文件、9,239 行。先复核 CLI、普通 Session 和 Hosted 的 Worker 生命周期，验证每类操作能否直连已有的 Harness owner，并沿调用链同时退出重复入口和内部接线。静态直接导入仅用于选入口，存量记录、公开模块路径、动态访问和故障注入仍须核对。

静态导入闭包已定位到 27 个 Worker 文件、1,468 行，从任何 Package 外 Coding 生产模块均无静态可达路径。库存包含 Windows 检查点、语义基线、预留结算和 Linux 历史提交等。Windows 原生集成路线会留下可重放的检查点、基线和中断发布记录，Linux 路线已有 owner 发布后继续读取、运行和 GC 的证据。两条存量读取和重放链纳入兼容边界，Windows 产品切换仍由 #732 跟踪。该库存当前仍计入 Package。

在 `368569730` 包含函数内导入和旧模块名的静态图中，POSIX Worker V2 的历史、检查点、回执与退休形成 28 个互相可达的模块，共 2,718 行，其中函数体语句 403 行。Windows 的恢复、退休与原生清理形成 18 个互相可达的模块，共 1,728 行，其中函数体语句 233 行。后续先以这两条完整链核对调用方和记录回放。模块库存包含记录形状与兼容入口，删减要以同一操作能否直接走 Harness Worker History 和 Package Product 的现有 owner 为准。

Package 外的 Coding 生产代码直接导入这两组的入口分别收敛到 `cli/package_worker_native.py` 的准入、注册恢复和启动门恢复，以及 `cli/package_worker_windows_candidate.py` 的恢复、孤儿审阅、库存、阶段审阅和退休。Package 内部的回执发布、Session 消费和历史回放仍需沿依赖追踪。优先用这两条 CLI 链验证接线退出的范围。

Package 起始盘点为 192 个文件、22,640 行。架构复核使用本地方法 `0f9bd3f`。下表按文件名归组，函数体列为 AST 语句跨度去重后的物理行，范围包括仍需保留的产品判断及共享调用。

| 复核范围 | 文件 | 物理行 | 函数体跨度 |
| --- | ---: | ---: | ---: |
| Worker | 110 | 9,917 | 1,722 |
| 安装私有数据 | 29 | 4,705 | 1,560 |
| 旧版切换 | 32 | 4,148 | 1,189 |
| 其余 Package Product 与兼容边界 | 21 | 3,870 | 1,202 |
| 合计 | 192 | 22,640 | 5,673 |

先成组复核 Worker 历史、检查点、回执与恢复的 36 个文件，共 3,253 行。对照 Package Product 的原生历史与 Worker History 的记录实现，沿 CLI、Hosted、普通 Session 追到实际调用。用冻结的 `slots`、pickle、JSONL 和错误次序样本识别必须保留的产品类型，再核算能直接转向现有所有者的调用和可撤出的整份实现。Worker 启动、候选安装与平台放行随后沿相同入口核对。私有数据和旧版切换继续按同一 Product 打开、原只读权限、锁内复核与回放整链核对。其余 3,870 行单独检查 Product 启动、预览、制品编译及兼容注册，全部三个大组的目录行数即使降为零也还差 1,870 行。

每批同时核实 Package、全 Coding 和系统的净变化，按已接入实际入口且旧实现退出的能力计入收益。保留项须给出实际产品规则或兼容证据。20,000 行的全 Coding 目标继续按原口径验收。

### 围栏下的内置来源编排

普通 Session、Hosted 和管理预览沿原入口调用 Harness Package Product 的内置来源编排，复用 Resources 中的原生制品操作。只读预览先检查 Base 和请求的 Capability，再探测宿主。写入路线先发布 Base，取得宿主指纹后才发布 Capability。Coding 保留内置成员、信任、配额及旧版来源的采纳设置。

相对 `ecd125d05`，Package 和全 Coding 各净减 23 行，Harness 增加 37 行，Hosting 和其他生产 Python 行数持平，系统净增 14 行至 657,362。测试源码行数持平。

### 下一批大块候选复核

按 `75dddcc9a` 的物理行数盘点，优先验证私有数据的 CLI 和 SDK 双平台操作能否成批撤下。职责复核采用本地架构方法 `0f9bd3f`。下表行数为审查范围，实际删减取决于接入现有 owner 后能撤掉的执行代码及其适配成本。

| 顺序 | 审查范围 | 可验证的执行边界 |
| --- | ---: | --- |
| 1. 私有数据操作与保管 | 10 文件，2,361 行 | 从 CLI 与两个 SDK Client 进入备份查询、删除、恢复和过期。POSIX CLI 的写操作与 SDK 分别持有 Product 并转入相同的恢复和过期 owner。Windows 已走 SDK，但部分查询沿用专属 Candidate 保管。验证能否让 Package Product 统一入场和保管，Plugin Management 负责执行，并同步撤出被替代的 CLI 和 Client 协调体。保持只读权限、原生平台准入、显式确认和锁内重查。 |
| 2. Session 候选构造与发布 | 1,032 行函数范围 | SDK、CLI、Hosted 和 Resume 的工厂借用或转移、未发布候选回收、发布及退出同批复核。Harness 已持有构造与 Catalog，AppHost 已持有 Hosted 候选。以实际退出的重复执行体核算，保留各入口的批准、Writer 与资源交接次序。 |
| 3. 首次切换与重放 | 12 文件，2,306 行 | 离线命令、普通 Session 和作者验证共用 Harness Package Product 的围栏、安装、接受日志及 POSIX 重放。剩余的大段代码包括历史输入分类、CLI 支持范围和原记录类型。只有仍重复运行的准备和发布体进入候选。 |

私有数据批次以三条既有操作链的真实 CLI 和 SDK 调用为验收入口。分别核对只读检查、Product 取得失败、独立确认、回放及工作区换代。已经共享的事务写入、原生文件操作和保留归档核验沿用，验收按 Coding 与系统生产 Python 的净变化计量。

### 私有数据命令与 Product 保管

POSIX CLI 的确认和删除复用已打开的 Product。首次打开仍校验备份拓扑并执行管理日志恢复。命令进入删除路径时复核同一工作区、状态根和 Store，直接绑定确认与删除日志，去掉重复的状态根准备和管理日志恢复。预览、确认、执行及回执重放继续由 Harness 的删除协调器和原事务执行。

Windows Candidate 的 13 个操作在已有 Package Product 保管内统一构造实际操作 owner。所有操作仍经过原备份准入，后续构造、成功后的工作区复核及关闭顺序经 52 项基线轨迹对照。恢复与过期的 CLI 原型新增适配超过去重收益，最终采用已有执行入口。

相对 `3ba38930b`，Coding 与系统生产 Python 各净减 23 行，Harness、Hosting 和其他生产 Python 的行数差值为 0。Linux 通过 25 项 CLI、SDK 和删除回放回归，以及 38 项 Windows 合同测试。原生 Windows 与 macOS 待验证。剩余私有数据代码主要包含产品准入、历史记录、目录和原生绑定，2,361 行库存仍按上述边界逐项核对。

### Session 启动装配的前次复核

在 `2be95d48b` 复核启动装配的六个核心文件，共 6,425 物理行。SDK、CLI 和 Hosted 从不同入口取得 Product 工厂，随后使用同一套 Coding 会话构造。优先把工作区绑定、Base 和 Capability 交接、Catalog 发布、未交付 Session 的回收作为一批。比较旧管理态与已围栏态，沿现有 Harness Session 构造和 Package Product 工厂接入，核对哪一整段 Coding 调度可以撤掉。Coding 继续提供 Profile、默认工具、LSP 和 Arch 开关、Worker 准入以及 SDK 名义类型。两种工厂的借用与所有权转移、Catalog 先后顺序和回收失败重试都需要从真实入口复验。

旧管理态与已围栏态在 Catalog 构造成功后共用 Harness Session 的交接。Harness 先把 Product runtime 交给已构造的 Session，再在原有失败保管机制下完成产品接线。Coding 提供延迟 LSP 和 Worker 工具接线。接线失败保留原异常和可重试的 Session 回收句柄，已接收的延迟 LSP 清理权也随 Session 结算。

相对 `158b49400`，Coding 增加 4 行、Harness 增加 22 行、Hosting 和其他生产 Python 无变化，系统增加 26 行。这笔增加用于闭合失败交接。Linux 上 17 项既有回归与两项临时故障探针通过。探针在修改前对旧管理态和围栏态均复现完成的 Session 被丢弃。仓库测试源码与 PR 门禁无改动，原生 Windows 与 macOS 未执行。

Package 围栏打开与只读预览的复核范围包括 `package/{product_runtime,product_preview,management_binding}.py` 和 `plugin_manager/{preview,binding}.py`，共 2,247 行。Harness 已持有围栏打开、只读句柄回收和资源预览的主体。仍需保留预览两次复核、只读错误语义和写入口的工作区身份校验。Package 私有数据文件目前合计 4,594 行，Harness 已承担备份、删除、恢复和到期事务。后续按 CLI 与 SDK 是否重复获取和回收权限排序。以上行数均为文件库存，交付时按实际删除的实现和生产 Python 净变化计量。

## 旧插件切换

在 Worker 交付候选及 C01 本地提交上核对现有入口。旧插件切换涉及 34 个 Coding 文件、5,045 行，包括 Package 的旧版审阅、接受与采用路径、首次快照、Epoch Layout 和离线 CLI。离线命令和普通 Session 都可以触发首次切换及后续重放，共用同一份持久化围栏与安装状态。以上行数为代码库存。

下一批从离线 CLI 和普通 Session 一起接入现有 Harness Package Product，先走通首次快照、围栏提交、默认插件安装与中断后重放，再核对内置、已禁用、已移除和本地来源的审阅及采用。已有 `_legacy_runtime`、`_plugin_bootstrap` 和 `_legacy_local_migration` 分别持有围栏、默认安装和接受及本地采用事务。核算收益时只计算本批能撤掉的 Coding 执行体。合并相同的事实读取、历史复核与失败恢复，沿两条入口直接复用。Coding 持有内置成员及来源政策、批准条件、旧内容的产品解释和公开兼容记录。

验收复用现有 Cutover CLI、首次快照和本地采用回归。覆盖只读审阅、先写围栏后安装时的中断与重放、已移除来源不复活，以及历史记录的原读取路径。保留 Windows 候选的显式准入和 POSIX 对本地数据的重放范围，分别记录原生验证。按完整事务提交，同时核对 Coding 与系统生产行数。

### 首次快照与本地采用

Harness Package Product 接管首次快照前后的空工作区复核、原生目录准备和临时 Source 投影寿命。离线 CLI 与普通 Session 继续走原先的首次切换入口。已审阅的本地数据采用和独立安装入口直接复用同一个安装策略。采用在安装后重新打开原权威，按原范围和资源类型启用。Coding 保留信任分类、兼容回执与机器可读 CLI 输出。故障注入作用于实际启用 owner，覆盖安装完成后、启用前的中断。

相对 `207c22363`，Coding 减少 31 行，Harness 增加 44 行，Hosting 和其他生产 Python 的差值均为 0，系统增加 13 行。现有一项故障注入随实现改到所属 owner，测试行数差值为 0。Linux 上 12 项既有用例通过，覆盖审阅后安装、启用中断后重放、不同资源种类的批准隔离、保留禁用状态及普通 Session 重试。原生 Windows 未执行。

### POSIX 与 Windows 首次快照证据

Harness Package 快照模块共用索引认证、完整 bundle 的打开和复核、有界成员读取与目录列举，以及发布前的索引比对。两平台继续使用原生根句柄、权限验证、目录枚举、清单解码与关闭顺序。POSIX 的成员错误映射和 Windows 的原生错误仍各按原合同返回。旧安装清单和首次启动重试共用 Coding 的首道围栏读取绑定，保留原错误顺序、目录布局和快照格式。

相对 `8dbf7c462`，Coding 净减 5 行至 77,405，Harness 净减 48 行至 403,716，Hosting 和其他生产 Python 行数差值均为 0，系统净减 53 行至 657,509。测试源码行数差值为 0。

Linux 上 69 项定向回归通过，4 项 Windows 原生用例跳过。覆盖首次快照、索引发布失败后重试、只读历史清单、离线命令重放及首次启动恢复。两平台模拟后端的 150 组访问轨迹及 56 组 bundle 复核轨迹和基线一致。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 与 macOS 未执行。

### 首次快照发布与离线命令

POSIX 和 Windows 共用快照源的分区、共用成员校验和覆盖检查，读写两端使用同一份清单编码。两平台各自保有路径比较、原生句柄和 ACL、发布冲刷及错误映射。离线切换共用 Harness 命令执行器的工作区解析和拒绝输出。Coding 保留审阅、采用和围栏的产品准入，并与首道围栏分类共享旧 Source 设置字段。

相对 `c7daa85fe`，Coding 减少 9 行至 77,125，Harness 减少 92 行至 403,696，Hosting 和其他生产 Python 持平，系统减少 101 行至 657,560。测试源码行数差值为 0。距 Coding 20,000 行目标还有 57,125 行。

Linux 上两组定向回归通过 29 项，跳过 50 项，按选择器排除 7 项，覆盖首次快照、发布失败重试、围栏重放和历史准入。扩大回归通过 160 项，另跳过 8 项。与父提交对照，44 组源成员校验及原生句柄开关模拟轨迹、20 组回执和清单字节、12 组 CLI 输出及错误优先级一致。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 和 macOS 未执行。

### 离线切换命令分派

现有 Harness Package CLI 执行完整的离线切换命令分派，涵盖备份状态、只读审阅、准备围栏、接受审阅结果和先前切换重放。沿用 Package Product 的 `FreshProductBootstrap` 和旧版采用事务。Coding 指定可采用的类型、Windows 候选准入、历史兼容政策及本地采用回执。职责复核采用本地架构方法 `0f9bd3f`。

相对 `9b15e0005`，Coding CLI 净减 151 行至 5,291，Coding 共 66,848 行，Package 17,629 行。Harness 增加 183 行至 411,251。Hosting 与其他生产 Python 分别为 14,577 与 163,364 行。系统增加 32 行至 656,040，增量主要来自产品路由与共享命令的接线合同。测试源码行数持平。

Linux 回归通过 200 项，其中旧工作区切换 CLI 和旧安装库存 157 项，首次快照与共享生命周期 43 项。另有 42 项跳过、7 项按既有选择器排除。468 组父提交对照的命令帮助、参数拒绝、输出、退出码和故障调用顺序一致，包含 Windows 平台准入分支的模拟。Ruff、定向 mypy、依赖事实和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 插件管理的工作区绑定

读写两条 CLI 路线共用工作区与 Source 投影准备，并由 Harness 的 CLI Profile 构建统一绑定。读路径保留原工作区身份复核和回执限制，写路径保留进程启动租约和兼容投影的异常回收。相对 `464602ee2`，Coding 减少 5 行，Harness 减少 11 行，系统减少 16 行，Hosting 与其他生产 Python 的差值为 0。8 项既有 Linux 用例通过，覆盖读取空工作区、目录替换、作用域和重启。

### Plugin 操作解释与提交证据

Harness Package Product 持有未结算交接的只读复核，插件操作解释和写入失败观察共用其中的精确 Desired 提交证明。解释仍在原 scope 完成并关闭后，按原顺序只读复开交接及 Desired 日志。Coding 保有已有 SDK 与 CLI 入口、产品准入和修复提示。Package 请求对应的管理命令身份在同一份解释中只计算一次。

相对 `d9fbb32d3`，Coding 减少 24 行至 77,087，Harness 增加 12 行至 403,698，Hosting 和其他生产 Python 行数持平，系统减少 12 行至 657,524。测试源码无变化。

Linux 定向回归通过 37 项。CLI、SDK 和 TUI 在更新中断后继续显示经核实的提交证据和修复提示，RPC 解释、未围栏拒绝、工作区替换和旧回执重放亦通过。13 组基线对照保留原只读 scope、工作区校验、交接和 Desired 读取顺序，Ruff、mypy、依赖事实和文档检查通过。原生 Windows 与 macOS 未执行。

#### 操作解释的修复条件

Harness Plugin Management 的现有操作解释组件判定 A1 写入与 A2 交接的修复条件。未完成 A1 仍需原操作员和已观察的进度。A2 须具备同一身份、已提交 Package 和经核实的 Desired 证据。CLI、SDK、TUI 和 RPC 的产品解释沿既有入口使用该判定。Coding 保留命令格式、操作员绑定和文档兼容入口。

相对 `95d8c8c96`，Coding 净减 15 行至 66,635，Package 持平于 17,447 行，Harness 增加 47 行至 411,532，系统净增 32 行至 656,108。增量包含共享证据判定和产品命令构造接口。Hosting 14,577 行，其他生产 Python 163,364 行，两者持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 27 项既有回归通过，覆盖未结算交接、已经提交的 Desired 状态、操作员限制、原工作区换代和 RPC 只读查询。9,030 组父提交对照确认修复指令、错误和证据字段访问顺序一致。测试源码行数持平，修正了六个测试选择器对旧平台别名的引用。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 与 macOS 待验证。

### 独立插件命令的工作区准入

预览、发现、操作解释和显式修复四条 CLI 路线共用 Harness CLI 的启动前入口。入口先固定原工作区目录身份并绑定现有只读客户端，再按原优先级调用具体命令。预览和修复取得同一客户端的工作区复核，发现和解释继续通过该客户端查询。Coding 提供原命令语法、产品策略、客户端和输出，例如发现受阻时的结构化文档。职责复核采用本地架构方法 `0f9bd3f`。

相对 `67c1a38ce`，Coding 净减 45 行至 67,322，Package 17,708 行。Harness 增加 86 行至 410,767，Hosting 14,577 行，其他生产 Python 163,265 行，系统净增 41 行至 655,931。增量来自四条入口共用的工作区绑定、参数合同和错误分派。测试源码持平。

Linux 上 30 组父提交对照的调用顺序、输出与退出码一致，覆盖缺失及替换的工作区、客户端拒绝与选项重叠。扩展回归在磁盘余量只剩 4 MB 时中断，记录 148 项通过、5 项跳过和 32 项夹具准备错误。CLI 冷启动文件分次验证，31 项均通过。4 项 Product 入口复验通过，覆盖只读目录、精确绑定、工作区替换及 CLI 显式修复。Ruff、依赖事实和文档检查通过。mypy 在两个版本上均报告相同的 45 项诊断。扩展回归剩余用例、原生 Windows 与 macOS 待验证。

### 持久与临时插件状态布局

Harness Package Product 从同一份旧日志布局构造持久与临时 Session 的状态路径，并将原布局直接用于 Package 首道围栏与快照成员复核。持久布局按已有工作区命名空间和机器根计算，临时布局用 Session 自身的目录，两者共用日志名称。历史路径被链接替换时仍使用原拼写。Coding 提供已部署的路径前缀、摘要域、名义类型与公开入口。职责复核采用本地架构方法 `0f9bd3f`。

相对 `162658f17`，Coding 净减 104 行至 67,218，其中 Package 净减 18 行至 17,690。Harness 增加 156 行至 410,923，Hosting 14,577 行，其他生产 Python 163,265 行，系统净增 52 行至 655,983。样本中的 112 个布局、围栏和拒绝结果与父提交一致，比较了实际字段、派生路径和六种 pickle 协议的字节。名义类型、构造签名、字段顺序和 slots 另行比对一致。

Linux 回归 112 项通过、42 项跳过、7 项按原选择器排除。一项启动锁故障注入在批量运行中报告 Session 已被其他 Runtime 占用，父提交在同一参数顺序下复现。两个版本单独运行该参数均通过。Ruff、定向 mypy、依赖事实和文档检查通过。原生 Windows、macOS 与宿主运行时待验证。

### CLI 的终端探测

Coding 的无参数和显式 TUI 入口直接复用 Harness Product Host 的终端探测。探测仍按输入、输出的顺序执行，`OSError` 保持非交互结果。延迟导入发生在命令与注入判断之后，精确 `--version` 和已注入的应用入口沿用原启动路径。原本地重复函数退出。

相对 `ba43fd57c`，Coding 净减 9 行至 67,209，Package 17,690 行。Harness 410,923 行、Hosting 14,577 行、其他生产 Python 163,265 行，均持平。系统净减 9 行至 655,974。现有冷启动依赖断言增加 1 行。

Linux 上 130 项冷启动、命令路由和提前显示交互终端的用例通过。Ruff、定向 mypy、依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。

### 插件 RPC 的工作区作用域

Harness Host 的既有 RPC 工作区作用域统一绑定 Desired 命令、Package 修复、资源预览与操作解释。命令客户端打开后复核原目录，再比对新客户端的路径和目录身份。只读查询使用原目录的校验函数。Coding 保留 Session 的工作区证明、各入口的产品工厂、批准范围与错误身份。

相对 `d81752f38`，Coding 净减 25 行至 67,184，Package 17,690 行。Harness 增加 49 行至 410,972，Hosting 14,577 行，其他生产 Python 163,265 行，系统净增 24 行至 655,998。类型声明保留原作用域的基础客户端合同，目录身份只要求于新命令入口。测试源码持平。32 组父提交对照保持工作区、会话和命令客户端的取得及复核顺序、成功结果和错误身份。

Linux 上 25 项 RPC 合同、SDK 与 TUI 用例通过，另有 14 项实际 Product 回归通过，覆盖工作区重定向、已围栏 Desired 命令和中断后的 Package 修复。Ruff、定向 mypy、依赖事实和文档检查通过。原生 Windows 和 macOS 待验证。

### Package GC 的依赖修复授权

两条原生 GC 命令用现有 Harness CLI 操作对象写入审阅并核对修复授权。核验使用同一组操作员和策略版本，再校验审阅与当前目标的结算身份。Coding 提供策略值和原生入口。原单独的 Coding 核验类退出，故障注入使用真实操作对象。平台拒绝用例改到当前 Product 打开入口。

相对 `9d27f2879`，Coding 净减 21 行至 67,163，Package 17,690 行。Harness 增加 15 行至 410,987，Hosting 14,577 行，其他生产 Python 163,265 行，系统净减 6 行至 655,992。8 组父提交对照的允许结果及校验顺序一致。

Linux 上 5 项真实 GC CLI 和运行时用例、3 项依赖删除与修复回归通过。两条原生入口的受控分派用同一操作对象并按原顺序关闭 Product。测试源码净减 2 行。Ruff、定向 mypy、依赖事实和文档检查通过。原生 Windows 和 macOS 待验证。

同一批复核了普通会话的首次围栏、已有围栏和缓存 Product 重开。直接移动启动选择的试算使 Package 净减 9 行、系统增加 31 行，两次打开仍各自承担完成检查与当前来源复核。这一原型已撤回。

### Canary 的锁与清理

Canary 直接继承 Harness Journal 的快照与带锁运行，移除 Coding 中两套同步和异步转发。AppHost 在原有保管任务内调用 Foundation 的有序清理，清理失败和取消仍按原顺序返回。Coding 保留启用与回滚语义、历史记录类型、状态与错误码。

相对 `fcd6f7a5d`，Coding 减少 57 行，Harness 增加 9 行，Hosting 差值为 0，其他生产 Python 减少 6 行，系统减少 54 行。Linux G10 的 15 项用例通过，最终组合另有 11 项用例通过，包含锁获取、取消后清理与回滚。原生 Windows 未执行。

### Embedded Resume 与 Session 的审批交互

Embedded Resume 的 Root 和普通 Session 复用 Harness Session 对 presenter 的绑定、应答、权限快照及旧 lease 的关闭隔离。Embedded 解绑 presenter 时保留原 Root resolver。普通 Session 仍在关闭现有 presenter 时结算该 Session 的待决请求，收到已采纳的终止应答时继续触发原 abort。Coding 保留 Root 接线、权限配置和原公开构造类型。

相对 `a15fbfe33`，Coding 减少 36 行，Harness 增加 18 行，Hosting 和其他生产 Python 的差值为 0，系统减少 18 行。Linux 上 98 项既有审批和 Embedded Resume 用例通过，覆盖会话前权限、持久化首条输入和 Worker 审批接线。

### Embedded Resume 首次输入的界面交接

HarnessTUI 的现有会话应用接管历史呈现、首条输入的运行界面、事件源切换和取消回收，复用准备态会话、交互审批呈现器及事件订阅。初始历史只载入一次。Coding 保留历史文件、Root、当前分支和提交记录的核验，以及产品批准和恢复结果的观察。Transcript 保持提交、发布与写入权限的所有权。

相对 `fa46d653e`，Coding 减少 113 行至 77,292，Harness 和 Hosting 行数差值为 0，其他生产 Python 增加 272 行，全部位于 HarnessTUI。系统生产 Python 增加 159 行至 657,668。Linux 上 101 项既有定向回归通过。离线 PTY 探针在本批和 `fa46d653e` 隔离对照中均于提交首条输入前等待终端就绪超时，该路线的端到端验证仍待完成。测试源码无变化，原生 Windows 和 macOS 未执行。

### Embedded 与 Hosted 首条输入的效果结算

两条入口由同一个首条输入协调器按已冻结的 owner 义务选择产品插件结算或无插件效果检查，直接接入已有审批日志实现。只有 Embedded 的显式 Worker 路线可在插件检查里保留 Worker owner，实际 Worker 结算仍由原 C5 owner 负责。Hosted 继续用稳定提交身份，Embedded 继续由当前 Root 检查会话主体和审批人。

相对 `8611a3c13`，Coding 与系统生产 Python 均减少 30 行，分别为 77,155 和 657,682 行。Harness、Hosting 和其他生产 Python 分别为 403,788、14,577、162,162 行，行数差值为 0。现有测试净减 3 行。

Linux 上 178 项不同用例通过，1 项跳过。涵盖真实 Hosted 首条输入和稳定提交身份重放、Embedded 的无插件及显式 Worker 范围、两版连续性记录和授权。最终 Embedded 断言独立复跑 38 项通过，已计入上述用例。Ruff、mypy、包级依赖和文档静态检查通过。原生 Windows 和 macOS 未执行。

### 启动、发布与恢复的下一批核对范围

将选题从单个呈现步骤扩大到 Session 的完整交接。普通启动和插件装配六文件共 6,385 行，覆盖 SDK 与 CLI 的 Product 取得、工作区绑定、Catalog 准备及完成的 Session 发布。Hosted 的应用、Catalog、普通会话与延迟恢复四文件共 2,723 行，覆盖候选 Writer 的保管、前台租约、恢复后的替换及失败结算。合计 9,108 行为审查范围。已由 Harness 或 AppHost 承担的保管和执行不计为本批收益。

先从 Hosted 普通与延迟恢复两个入口核对 Writer 或历史候选在何时交给可写 Session，使用现有 AppHost 候选保管和 Harness Session 构造交接核对实际退出的 Coding 协调体。再同 SDK 与 CLI 的普通启动对齐交接点。统一实现须覆盖失败、取消和重试，保持 Profile、Workspace 准入、历史证明和两种 Writer 权限的原边界。候选按实际删除的执行体以及全部适配后的 Coding 和系统净变化排序。

### Hosted 工作区路径与模型投影

AppHost Workspace Registry 现在冻结会话已批准的目录身份，在实时使用时复核路径、目录标识和最初选中的默认路径。目录换代、成员移除或默认项变更后，旧会话仍只使用原来获准且身份保持的路径。Coding 保有工作区匹配、旧来源、私有目录和 Session anchor 的选择。Workspace 模型视图走 AppHost 现有 Session 模型投影，Coding 继续加载产品配置并选择已准入的工作目录。

同时复核了 Hosted 可写候选的交接。AppHost 已持有 Writer、捕获构造失败的待回收句柄和完成后的绑定；延迟恢复已共用其历史源关闭、订阅和发布。将普通会话中剩余的构造接线及首次设置持久化整体再封装，试改 Coding 减少 8 行，系统增加 33 行，已撤回。待后续找到能共用真实执行步骤的入口再推进。

相对 `524d3a496`，Coding 减少 49 行至 77,243，Harness 和 Hosting 的行数差值为 0，其他生产 Python 增加 79 行，全部位于 AppHost。系统生产 Python 增加 30 行至 657,698，测试源码行数差值为 0。

Linux 上 73 项既有定向回归通过，1 项跳过。受管模型选择用例在组合运行中进入模型执行等待后超时，独立重跑通过。与父提交的 90 组工作区目录返回和复核轨迹、192 组模型投影与错误对照一致。依赖事实、Ruff、mypy 和文档检查通过。原生 Windows、macOS 未执行。

### 距离 20,000 行的库存

在 `4fa34f189` 重新盘点。Coding 的 61,986 行中，函数体物理跨度去重后为 25,970 行，函数体外导入为 10,444 行，其余 25,572 行包括类型、签名、配置和文件结构。Package 的 16,545 行中，这三项分别为 3,117、4,012 和 9,416 行。即使假设 Package 的全部函数体都能退出，仍需从函数体以外收敛 11,428 行才能达到 2,000 行。这个假设用于衡量剩余规模，不能当作迁移收益或产品保留量。

| Package 范围 | 文件 | 物理行 | 函数体跨度 |
| --- | ---: | ---: | ---: |
| Worker | 106 | 7,514 | 1,027 |
| 私有数据 | 28 | 3,103 | 749 |
| 旧版切换与采用 | 30 | 2,758 | 646 |
| 其他 | 24 | 3,170 | 695 |

Package 指向 Plugin Manager 的 48 个文件都经由 `plugin_manager.lifecycle`，其中包含布局名义类型与少量私有树、工作区和启动绑定。反向有 8 个文件，涉及启动准入、CLI、SDK、RPC、预览、解释和本地发现。前向的布局引用量不能折算为重复的事务。现有 Harness 已持有 Product 开启、围栏、安装清单、原生事务和回放。继续从反向入口追踪选定的命令、权限与持久化租约，并核对可随事务一起退出的内部绑定。旧版切换 CLI 仍是实际入口，历史记录须能重放。

同时把 `composition/bootstrap.py` 的普通 Session 构造作为独立整批候选。入口 `_create_agent_session` 的函数体为 980 行，含其嵌套构造。沿 SDK、普通 CLI 与 Hosted 的新建入口核对同一条工厂持有、能力装配、Catalog 发布及失败回收链。已有 Harness Session 构造和 Catalog owner 计入基线。Coding 保留工具与模型默认值、LSP 和 Arch 产品选择、Worker 批准及公开绑定。需验证的交接包括普通与已围栏工作区、发布前异常、失去工作区准入、Hosted Writer 持有和失败回收的再次进入。

Package GC 授权批次后的 465 个 Coding Python 文件共 67,163 行。Package 为 17,690 行，达到 2,000 行后，Coding 仍需再减 31,473 行。当前行数最大的 Package、Hosted、Composition、Adapters 和 CLI 合计 46,087 行，其余目录已有 21,076 行。该测算假设五个目录全部退出，仅用于判断重构范围。实际验收需逐项计入仍由 Coding 承担的产品政策与兼容入口，并继续按 Session、Resume 等组件的实际职责核对可退出量。

Package 精确修复批次后的 469 个 Coding Python 文件共 74,065 行，包含 33,909 行函数体和 11,532 行函数体外导入，其余 28,624 行包括方法签名、类型、记录、常量和模块声明等。即使按全部删除前两项估算，其余部分仍比目标多 8,624 行。后续每退出一项完整职责，应同时核对其可退出的内部类型、接线和入口，以及需要保留的公开签名和历史记录。

Package 现有 22,767 行。按文件名核算，Worker 组 113 文件、10,064 行，其中 1,968 行在函数体内。私有数据组 30 文件、4,949 行，旧版迁移组 32 文件、4,273 行，其余 17 文件、3,481 行。跨组件比较，Hosted 和 Composition 各有 4,644 与 4,582 行函数体。下一批先结合调用方、现有执行 owner 和兼容合同确认实际可退出量。

在 `0c9be3f3e`，469 个 Coding Python 文件共 77,192 行。按语法树计算，每个函数体从第一条语句到函数末尾，嵌套跨度去重，共 36,078 行。函数体之外还有 41,114 行，其中 11,660 行是导入。即使假设所有函数体都能退出，函数体外仍要收敛至少 21,114 行才能达到目标。这个口径用于判断所需规模，公开类型、私有装配及仍有效的回执和历史格式须按各自兼容合同核对。

独立 CLI 根命令分派批次后，Coding 为 77,134 行。Package、Hosted、Composition、CLI 和 Plugin Manager 合计 49,202 行。计入 Session、Resume 和 Runtime 后，八个目录合计 55,891 行。其余目录仍有 21,243 行，其中 Adapters 为 6,395 行，LSP 为 4,891 行，Arch 为 3,379 行。即使将这八个目录的目标剩余量设为零，其余目录也需要减少 1,243 行。实际工作还须计入八个目录内应保留的产品策略及兼容接口。

此前候选 Coding 为 77,800 行。Package、Hosted、Composition、Adapters 和 CLI 合计 53,371 行。即使假设这五个目录全部迁出，其他目录合计也有 24,429 行。按实际职责推进须继续区分这些大目录中的 Coding 产品逻辑与通用执行，同时检查 Session、Resume、Plugin Manager 的运行时、共享存储与交接。LSP 的代码领域语义留在 Coding，其共享基础设施单独核算。

在阶段候选中，77,711 行 Coding 源码里，函数和方法的实现跨度为 35,052 行。Package 的 23,030 行中有 6,056 行属于该跨度，Hosted 的 9,144 行中有 4,656 行，Composition 为 8,342 行和 4,478 行，Adapters 为 6,545 行和 4,537 行，CLI 为 6,255 行和 3,711 行。该口径包含实现体内的空行和已有共享调用。归档过期批次后 Coding 为 77,686 行。达到目标还需要随退出的完整职责清理对应的内部类型、模块和入口，并区分仍有消费者的公开兼容声明。

## 会话启动装配复核

以本地 Worker 交付候选 `c4ef1b7b2` 为库存基线。优先核对普通会话的旧管理态与已围栏 Product 两条启动路径。`composition/bootstrap.py`、`base_plugin.py`、`capability_plugins.py`、`product_capability_plugins.py`、`package_catalog.py` 与 `package/product_runtime.py` 共 6,441 行。沿 `create_agent_session` 的实际入口一起核对选择、插件准备、Catalog 投影、所有者发布和失败回收。

Harness Session 已负责 Catalog 投影以及启动准备和失败交接。Package Product 已负责已围栏来源与运行时持有。下一批应从两条路线仍各自承担的准备和所有权交接中，找到可以接入同一现有实现的完整操作。保留 Coding 的默认组合、批准、历史来源校验和工作区策略，保留旧管理态与已围栏来源各自的锁、重试及故障顺序。

同一基线上，`product_worker_*.py` 为 110 文件、9,949 行，其中函数与方法的定义和实现占 2,920 行。Windows 与 POSIX Worker 的原生操作已由 Harness 对应组件承接，剩余优先核对 Session 接入和明确重复的实际操作。`private_data_*.py` 为 28 文件、4,594 行。备份、恢复和过期执行已共用现有 Harness 事务，继续检查 CLI 与 SDK 是否在原生读写权限之外仍重复获取和复核资源。

上面的行数用于界定审查范围。实际收益按同批替换的实现和 Git 跟踪的生产 Python 净变化复核。对启动路线沿实际入口复验成功、关闭与异常回收。架构职责复核参考本地方法修订 `0f9bd3f`。

### 启动路径实现与复用现状

在 `3673b9cf7` 核对 `create_agent_session` 调用到普通管理态、已围栏 Product 及最终 Session 构造的路径。下表统计完整函数，包含契约和接线。临时目录回收、已发布所有者的退出和故障后的保管职责必须跟随各自的资源。

| 操作 | Coding 当前函数行数 | 实际的通用实现与必须保留的差异 |
| --- | ---: | --- |
| 两条 Catalog 投影入口 | 46 + 68 | `SessionStartupCustody.prepare_legacy_catalog` 和 `prepare_fenced_catalog` 已共用收据获取和投影发布。旧路径必须先编译选择再协调 Enablement。围栏路径必须先核准 Store 的 Base 与配置的能力，再捕获所需内容。 |
| 两条 Capability 准备入口 | 119 + 161 | 两条路线均调用 `_prepare_capability_plugin_plan` 及其 Harness 编译和批准 Journal。旧路线读取管理会话租约和原生包绑定。围栏路线核验安装快照、来源信任和原始捕获一致性，可处理已封存的 Resume 父记录。 |
| Capability 选择计划种子 | 48 + 60 | 两处均使用 `ProductPluginPlanSeed.compile_capability_plan`。旧路线用旧 Plugin 绑定与租约构造证据。围栏路线必须读取已安装实例与外部数据的所有者和信任证明。 |
| Workspace 与 Catalog 向 Session 交接 | 295 | `bind_workspace_execution`、`bind_workspace_plugins` 和 `SessionStartupCustody.construct_catalog_session` 已执行共享事务。Coding 仍负责选择默认工具、Arch 和 LSP 配置、Worker 启动准入和公开 `AgentSession` 构造。 |
| Product workspace 选择、打开和初次引导 | 54 + 40 + 54 | Package Product 已持有现有围栏、历史回放、原生打开和初次安装生命周期。Coding 仍绑定旧设置与默认制品、Workspace 来源、原生平台许可和历史错误身份。 |

原型若改变围栏初次捕获、收据读取、Plugin 验证或失败清理的先后，必须用相同入口复验异常优先级和资源归还。下一步重点核对旧路线和已围栏路线在 Catalog 投影后的已准备组件交接，优先直接调用现有资源及会话 owner 并退出一段完整实施流程。对已经共用的 75 行围栏和 25 行旧 Catalog 编排不再计入潜在收益。

### 已绑定 Capability 的启动失败回收

Harness Session 在 Workspace 绑定完成时接收未发布 Capability 的清理权。正常构造后移交给 Session。若 Base 绑定、Worker 准入或 Catalog 构造失败，同一个 startup guard 先尝试关闭未发布的 Capability，然后让外层 Product runtime 回收。保留原始异常和清理诊断，Catalog 自身的回滚仍在该 guard 内先执行。Coding 只登记已有的程序集，退出旧的晚绑定清理参数。

相对 `3673b9cf7`，Coding 减少 6 行，Harness 增加 20 行，Hosting 和其他生产 Python 均保持原量，系统增加 14 行。该变化修复交接缺口，继续作为 C01 后续删减的基线。Linux 的两条实际启动路径注入相同构造前故障，修改前均遗漏清理，修改后均执行一次并确认关闭。五项既有启动和回滚用例通过，原生 Windows 待验证。仓库测试源码与 PR 门禁维持原有范围。

普通管理态和已围栏态共用 Harness Session 现有的 Workspace Provider 绑定事务。对应的 Coding 程序集构造成功后，事务才标记移交。程序集构造失败时，准备对象依次尝试回收 runtime、租约、管理连接、状态目录和私有目录。若回收失败，保留首个构造异常及回收诊断，调用方可再次关闭准备对象。Coding 提供产品工具接线及两种程序集类型。

相对 `e2d4d72b8`，Coding 和系统生产 Python 各增加 20 行，Harness、Hosting、其他生产 Python 和测试源码行数无变化。两条成功路径与父提交的调用顺序一致。四项 Linux 故障探针覆盖两条路径的程序集构造异常和首次回收失败，确认两条路径各自保留错误身份及可重试的清理权。40 项既有 Linux 回归通过，覆盖插件装配、生命周期、Hosted 和 SDK。原生 Windows、macOS 和 Host Runtime 未执行。

### 旧管理态插件的精确复开与租约

Harness Plugin Management 以同一条链处理 Base 和 Capability 的包发布、精确历史复开、旧启用状态迁移、选中版本复核和租约获取。Base 保留首次发布时的退休复核顺序及本地回收。Capability 将已保管的包与租约交给原分组失败回收，继续保留组内顺序和历史错误。Continuity 共享同一份迁移指纹构造。

相对 `12f44bae1`，Coding、Hosting 和其他生产 Python 行数无变化，Harness 与系统分别净减 31 行。最终实现通过 13 项定向用例及 Ruff、mypy。扩大回归 75 项通过，另有两项跨进程租约握手超时，在包含原实现的对照分支复现同样错误。原生 Windows 未执行。

## Worker 历史读写入口的 Product 校验

检查点读取、发布和修复，V2 预检、暂存、提交、轮换和退休，以及只读 GC 证明复用 Package Product 对原生 owner 类型、产品标识和 Linux 限制的检查。Coding 保持原入口、错误和记录类型。历史审阅直接绑定已加载的 owner，V2 读取器、暂存、按需检查点和注册修复继续在使用时加载。锁、回放、读写权限和实际变更由原来的执行体管理。

相对 `69e8c2a93`，Coding 减少 46 行，Harness 增加 12 行，Hosting、其他生产 Python 和测试均变化 0 行，系统生产 Python 减少 34 行。Coding 为 77,880 行。67 项 Linux 既有用例通过，包含回收拒绝、中断后重放和保留历史复核。Ruff 与 mypy 通过，读取型绑定生成时未新增加载模块。

后续 C54 架构清单移除了已由 Package Product 接管的 Windows 批准依赖。修正涉及 3 行测试代码，C54 的 7 项既有断言均通过。

POSIX 的 Product Opt-in 与 Activation 日志统一由 Package Product 绑定。SDK 准入、回执签发、历史复核和恢复共 11 处调用共用原有日志路径和 Product 身份。恢复继续在原锁内传入 Store 身份。历史读取仍使用原只读入口。相对 `5cb3e5345`，Coding 和 Harness 各减少 1 行，系统生产 Python 减少 2 行，Hosting、其他生产 Python 和测试源码无行数变化。现有 Linux 定向回归 54 项通过、15 项按原选择器排除，覆盖 Opt-in、收据、历史快照和恢复。原生 Windows 未执行。

## Worker 原生操作入口和历史识别

Harness Worker CLI 先核实原生平台，再解析工作区并持有相应的 Product。Linux 续用只读候选状态入口，Windows 续用精确的原生 owner 类型检查。Linux 发布的审阅、批准、安装和修复由共享命令实现调用原有 Package Product 权限。Windows 共用 Wheel 读取、审阅身份校验与批准回执投影，平台自身的后端安装与恢复保留各自的合同。

Linux 历史审阅、准备、GC 检查和恢复直接使用 Harness 持有的已知文件名和暂存规则。故障注入仍作用于相应的实际读写 owner，Coding 保留产品授权、原记录类型和命令兼容。

相对 `a06aec91e`，Coding 减少 79 行，Harness 增加 132 行，Hosting 与其他生产 Python 变化 0 行，系统生产 Python 增加 53 行，测试减少 3 行。共享入口和执行归属的变化以此成本计入，文件识别规则停用旧转发的收益计入本批。

Linux 上 262 项既有用例通过，涵盖已安装原生 CLI、发布修复、准备与 GC 关联、固定历史和批准记录。Windows 平台关闭和错误优先级由既有测试在 Linux 验证，1 项原生 Windows 用例跳过。

### Worker 操作命令的 Product 保管

Linux 原生命令和 Windows 候选命令直接接入 Harness 既有的 Worker CLI 操作器。操作器统一解析参数、核对原生平台和工作区、持有 Product 并在退出时关闭。捕获候选保持在 Product 打开之前，Linux 查询候选状态继续使用只读入口，Windows 继续要求精确的 Product 类型。Coding 提供实际 Product 工厂、各平台的授权动作与原命令错误。职责复核采用本地架构方法 `0f9bd3f`。

相对 `0ae34ca8d`，Coding 净减 14 行至 66,450 行，Package 维持 17,380 行。Harness 增加 3 行至 411,735 行，Hosting 与其他生产 Python 各维持 14,577 和 163,364 行，系统净减 11 行至 656,126 行。既有 Windows 命令测试在 Product 打开和关闭边界注入替身，测试源码增加 10 行。

36 组父提交对照的退出状态、输出和操作顺序一致，涵盖参数错误、平台拒绝、候选捕获、Product 类型差异及打开、执行和关闭失败。Linux 上 47 项既有回归通过，含实际命令的载荷修复和幂等重放，1 项跳过、16 项按原选择器排除。最终 Windows 命令测试替身复验 4 项通过、1 项跳过。Ruff、mypy、导入边界和文档检查通过。原生 Windows、macOS 和 Linux host-runtime 发布路线待验证。

### Worker 制品发布命令

Linux 原生命令与 Windows 候选命令在 Harness Worker CLI 共用状态读取、撤销、制品审阅、批准和安装的调用顺序。Linux 安装前仍比对当下批准，修复继续走原生保管。Windows 保留显式审阅 ID、批准 owner 独立复核及原生安装回执的批准代次。Windows 候选选择由既有 Operator 复用安装制品读和选择投影。Coding 提供两平台实际 Product owner 与命令配置。

相对 `df3db0d32`，Coding 减少 49 行至 77,194，Harness 增加 101 行至 403,817，Hosting 和其他生产 Python 行数差值为 0，系统生产 Python 增加 52 行至 657,750。测试源码行数差值为 0。对照父提交的 1,248 组正常及故障注入轨迹一致，覆盖读取或审核失败、旧审批、撤销、安装及回执错误。

Linux 上 44 项既有用例通过，43 项按平台跳过，23 项按既有选择器排除。Ruff、mypy、依赖事实和文档检查通过。原生 Windows、macOS 和 Linux host-runtime 发布路线未执行。

### Worker 发布调用的后续精简

两平台的制品读取、审阅 ID 核验及批准回执仍由 Harness 的同一套实现承担。去掉发布阶段的通用回调分派，按各平台的真实执行顺序直接调用批准、安装和修复 owner。Windows 已安装候选的观察由既有 Harness Operator 先处理，再进入恢复和发布。

相对 `19c5735f4`，Coding 减少 2 行至 77,192，Harness 减少 19 行至 403,798，Hosting 和其他生产代码无行数变化，系统生产 Python 减少 21 行至 657,729。

Linux 上 271 项既有用例通过，1 项跳过，1 项按选择器排除。Windows 后端保管的固定制品快照有 67 项失败，在隔离父提交复现了同一组失败。直接对照的 108 组 Windows 发布返回、异常和效果轨迹一致。Linux 发布主体与引入通用分派之前的语法树一致，Windows 候选选择的阶段优先级单独通过。Ruff、mypy、依赖事实及文档检查通过。测试源码无变化，原生 Windows、macOS 和 Linux host-runtime 发布路线未执行。

### Windows Worker 库存与离线审阅

载荷与原生供应库存通过 Harness Package Product 的同一入口校验平台、精确 Product 类型及产品标识，再复用已有 History Access 持有 GC guard 和状态根描述符。成功读完后仍先释放描述符再复核 Product。Coding 保留各入口的错误、名义结果类型和各自的库存读取。离线阶段及崩溃审阅直接使用已有的租约静默范围和只读 GC guard。原生供应日志的读取与条件写入复用相同的当前性检查，原生阶段约束仍由各自路径执行。

相对 `0c9be3f3e`，Coding 减少 7 行至 77,185，Harness 减少 10 行至 403,788，Hosting 为 14,577 行，其他生产 Python 为 162,162 行，两者行数差值为 0。系统生产 Python 减少 17 行至 657,712。测试增加 12 行。

Linux 上 223 项通过、43 项跳过、8 项按选择器排除。库存探针验证正常返回、叶读取异常、收尾时根变化、平台不符和 Product 不符，后两种情况在访问 GC guard 前拒绝。原生 Windows 与 macOS 未执行。

### Windows Worker 退休记录的原生保管

正常、崩溃、部分写入和从未启动四条退休路线，通过原有 Package Product 记录 owner 读取审阅、根删除意图及最终回执，由同一实例发布并复核。Coding 保留产品准入、原文件名、名义记录和错误。各路线继续按原顺序复核历史、确认目录状态及删除成员。另核查过两套原生命令的参数装配，原型使 Coding 减少 3 行、系统增加 36 行，已撤掉该原型。

相对 `1a2cfbaf8`，Coding 减少 14 行至 77,111，Harness 减少 10 行至 403,686。Hosting 和其他生产 Python 行数持平，系统减少 24 行至 657,536。两项既有测试改在原生收据读写接口注入故障及旧记录，测试源码增加 8 行。

Linux 定向回归通过 56 项，1 项原生 Windows 用例跳过。与父提交对照的 52 组模拟轨迹保留读写顺序、记录字节及拒绝结果，覆盖过期审阅、历史冲突、根删除中断及回执发布。Ruff、mypy、依赖事实和文档检查通过。原生 Windows 与 macOS 未执行。

## 能力 Provider 与工作区授权去重

Arch 与 LSP 共用 Harness 对 Provider 配置字段、Facet 接口和运行时所有权的校验及释放。两个内置插件分别从各自的 Provider 定义生成声明。工作区路径由 Harness Workspace 核验。LSP 共用查询与提纲的服务选择、协议能力检查和文档打开。Coding 保留分析语义、协议请求与结果、Provider 错误及产品配置类型。

文件工具和进程共用 Harness 的实时授权选择。Git 根目录解析集中到现有 Workspace Git 实现，沿用普通文件工具和链接工作树进程各自的范围。Coding 执行授权类型保留原字段及 slots。

以 `de9a7a7d8` 为基线，Coding 减少 207 行，Harness 增加 119 行，Hosting 变化 0 行，其他生产 Python 增加 25 行，增量位于插件声明实现。系统生产 Python 减少 63 行。测试代码变化 0 行。

Linux 上通过 399 项不同的既有用例。最终授权候选复验链接工作树、只读约束、恢复首条输入、真实 LSP 启动和 Arch、LSP 共用的 Session Graph。两项跨能力用例在两组回归中均通过。

## 受管服务的启动、接管与退出

AppHost 管理已安装受管子进程的参数与端点接管、就绪发布、中断重放和退出清理。Hosting 管理系统通知、原生进程证明、systemd 与 launchd 的查询及控制。普通 Mux、受管 Mux、Hosted 服务与 Canary 接入各自的现有 owner。Coding 提供产品标识、入口、状态路径、环境白名单和错误映射。

以 `9a9333ca5` 为基线，Coding 减少 460 行，Harness 变化 0 行，Hosting 增加 193 行，其他生产 Python 增加 519 行，增量均在 AppHost。系统生产 Python 增加 252 行。此次候选的 Coding 为 78,212 行，比 `546b209f6` 少 8,728 行，系统生产 Python 多 235 行。测试代码增加 98 行，沿用原有门禁与测试用例集合。

Linux 上共有 129 项不同的既有用例通过。真实子进程回归覆盖启动、复用、注册失败后回收，以及 Canary 安装入口。普通 Mux 和 systemd 通知模式验证实际子进程的就绪及退出，使用测试自有的通知套接字。launchd 通过现有模拟验证。原生 Windows、原生 macOS 和真实 systemd 用户管理器的路线待验证。

## 启用迁移的日志回放

Harness Plugin Management 用同一次已校验的日志投影支持读取、继续迁移和幂等重放。旧设置写入与原迁移日志入口共用接受后封锁规则。Coding 保留工作区与存量路径的绑定。快照捕获、写锁、日志版本以及迁移错误的类型和优先级沿用原合同。

以 `4f22c95b6` 为基线，Coding 减少 11 行，Harness 增加 6 行，Hosting 和其他生产代码变化均为 0 行，系统生产 Python 减少 5 行。Linux 共 39 项现有用例通过，涵盖迁移中断后重试、旧写入封锁、未来版本拒绝、普通 Session 的禁用状态以及架构边界。测试代码增量为 0。

## 前台与协作命令交付候选

以 `5c60d3a9a` 为基线。AppHost 管理本地 Mux 的连接、附着范围与资源关闭，以及受管 Mux 的工作区证据复核、创建恢复与停止交接。Mux 和 Hosted stdio 共用进程退出及错误输出处理。两个 Mux 入口共用 Coding 的产品接线，直接构造原 HarnessTUI Shell。Harness CLI 执行协作配方、处理失败并释放临时 Session。Coding 保留命令选择、输出合同、批准、默认模型与工具策略。合并时沿用当前 systemd 启动入口。

本批 Coding 减少 527 行，Harness 增加 182 行，Hosting 变化 0 行，其他生产 Python 增加 576 行，增量均在 AppHost。系统生产 Python 增加 231 行。以 `546b209f6` 为对照，八批候选合计 Coding 减少 8,257 行，系统生产 Python 减少 12 行。统计范围为 Git 跟踪的 `src/loushang` Python 文件，按物理行计数。测试源码增加 24 行。

Linux 共 155 项不同用例通过，覆盖真实 Mux 冷启动、停止后重启、创建与关闭恢复、协作命令、Hosted stdio 和精确架构约束。最后用本工作树的锁定依赖复验 17 项，覆盖 Arch 子会话的源信任以及两条 Mux 接线。原生 Windows 与 macOS 验证待完成。

下一轮沿普通 Session 的旧管理态和已围栏 Product Store 核对插件准备、Catalog 发布与失败回收。优先查找可删的第二套实现，复用 `SessionStartupCustody` 和 `AgentProductConstructionBinding`。两条路径已经共用能力计划编译，贡献选择也已合并，这些成果在本轮基线内。后续保留各自的信任证明、历史恢复和产品准入。

### 独立 CLI 根命令分派

AppHost、Storage、Workspace、LSP 和 Multiagent 的根命令沿原有顺序使用同一处分派。各自仍调用 Harness 根命令解析，复用可选前置 `--cwd` 和 Multiagent 的两个入口名。分派只向声明使用输入流和产品服务的命令传入这些端口，命令选择完成即返回。

相对 `6d1bd4e91`，Coding 与系统生产 Python 分别减少 21 行至 77,134 和 657,661。Harness 为 403,788 行，Hosting 为 14,577 行，其他生产 Python 为 162,162 行，三者净变化均为 0。测试源码行数差值为 0。

Linux 上 70 项既有定向用例通过，五条命令入口另复验 10 项。与父提交对照的 72 组调用保留参数顺序、前置路径、返回码及异常。Ruff、包级依赖和文档检查通过。mypy 在两版报告相同的 45 项现有诊断。原生 Windows、macOS 和全量回归未执行。

## Package 制品与作者验证交付候选

以 `9c5d21ec1` 为基线。Package Product 持有只读预览的已安装清单、围栏复核与句柄交接，统一外部 Wheel 捕获和依赖 Wheel 归档校验。现有 Worker 批准事务共用原生发行记录的读取与结算机制。Harness Plugin Authoring 承接一次性 Product 生命周期与离线会话取证。Coding 保留批准政策、产品来源选项和公开记录类型。基线已有的 Worker 候选离线证明直接复用。

本批 Coding 减少 251 行，Harness 增加 405 行，系统生产 Python 增加 154 行。接收端增量包括预览权限与失败清理、实际制品校验，以及作者 CLI 和 SDK 共用的会话证据流程。七批候选比 `546b209f6` 的 Coding 少 7,730 行，系统生产 Python 少 243 行。

### Data 与 Worker 的作者验证保管

`loushang-coding-plugin-smoke` 的 Data 和 Worker 入口直接使用 Harness Plugin Authoring 的隔离工作区。Harness 在同一范围捕获 Wheel、执行现有 Package Product 切换、归类错误并回收临时状态。Data 的安装、启用、文档读取和离线取证由同一组件驱动。Coding 提供默认设置路径、原产品切换参数、实际 Session 构造和主题效果验证。职责复核采用本地架构方法 `0f9bd3f`。

相对 `c2601a063`，Coding 净减 74 行至 66,353 行，Package 为 17,357 行。Harness 增加 62 行至 411,787 行，Hosting 和其他生产 Python 分别为 14,577 行和 163,364 行。系统净减 12 行至 656,081 行，测试源码行数持平。

Linux 上 14 项既有回归通过，覆盖 Skill、Prompt、Theme 的作者验证、真实 CLI 与目标 Product 安装和恢复，以及 Harness 导入边界。55 组父提交对照核对返回、错误分类、环境恢复与临时目录清理，3 个公开签名一致。Ruff、mypy、包级依赖事实和文档检查通过。1 项原生 Windows 用例跳过，1 项 Linux Worker 宿主运行时用例按原标记排除，原生 macOS 待验证。

### 独立 Plugin 操作解释与 Desired 修复

Harness CLI 的独立 Plugin 命令入口统一固定原工作区、分派命令、校验解释和修复选项，以及映射输出与退出码。解释直接复用现有只读客户端与 JSON 格式化。修复直接复用预览路线的工作区执行器，在执行前和发布回执前复核原目录身份。Coding 提供命令默认值、已围栏 Product 的修复调用与产品错误码。

相对 `cdea560a4`，Coding 净减 65 行至 66,288 行，Package 持平于 17,357 行。Harness 增加 48 行至 411,835 行，Hosting 和其他生产 Python 分别为 14,577 行和 163,364 行。系统净减 17 行至 656,064 行，测试净减 1 行。距离 Coding 的 20,000 行目标还差 46,288 行。

48 组父提交对照的输出、退出码和调用顺序一致，覆盖参数重叠、操作 ID、客户端拒绝、工作区复核、修复回执和异常映射。Linux 扩展回归 112 项通过、5 项跳过，31 项 CLI 冷启动用例另行通过。3 项 Composition 启动用例因测试虚拟环境的 editable 安装登记在另一个工作树而失败，在同环境复跑父提交均复现。Ruff、包级依赖和文档检查通过。mypy 在两版报告相同的 45 项 Coding CLI 诊断。原生 Windows 与 macOS 待验证。

### 旧 Package 安装重放与 Source 证据

首次围栏准入、围栏后审阅和批准复核都使用 Harness Package Product 与 Resources 的同一份 Wheel 捕获记录，临时目录与已验证句柄仍由捕获方释放。公开读取和已批准 Source 发布在原边界构造 Coding 名义类型。独立锁证据读取与完整库存共用同一套锁缺失和解析处理。显式安装与启用直接进入完整采用流程使用的 Harness 重放绑定。

相对 `ae5045f0a`，Coding 与 Package 均净减 30 行，分别为 66,258 和 17,327 行。Harness 减少 4 行至 411,831 行。Hosting 14,577 行，其他生产 Python 163,364 行，系统净减 34 行至 656,030 行。测试源码持平。Package 的 188 个文件中，函数与方法体跨度去重后为 3,107 行，其中 30 个旧 Package 文件占 3,064 物理行及 671 行实现体。靠收敛执行流程无法独自达到 2,000 行，还需要按真实消费者核实可合并的内部记录和兼容模块。

父提交对照覆盖 22 项公开入口与记录、7 种真实 Source 捕获及拒绝场景和全部 6 种 Python pickle 协议。比较了构造签名、字段、slots、Wheel 字节、异常和临时目录清理。

Linux 定向回归 55 项通过。1 项旧 Skill 采用用例在重启重放后的 LSP 启动校验失败，父提交在同一虚拟环境复现，editable 安装登记来自另一工作树。1 项架构盘点用例仍有扫描结果与白名单的基线差异，129 条扫描计数和全部归属位置与父提交一致。Ruff、13 个改动模块的 mypy、包级依赖和文档检查通过。原生 Windows、macOS 及宿主运行时专项待验证。

### Worker 启用事务与激活状态

Linux 和 Windows 的 Product Worker 复用现有 Harness 选中候选、原生发行校验和启用事务。两套 Journal 用同一实现计算和构造下一条决策。Windows 仍在捕获候选后借用已固定的 Product 根描述符，并在构造记录之前检查容量。POSIX 继续用原有分段和检查点逻辑。C5 状态读取和 CAS 共用预先绑定的 Journal，POSIX 沿用读写前后的 Product 根复核，Windows 沿用 Journal 自身的原生目录及 CAS 保管。Coding 保留各平台的产品准入、错误身份和历史记录类型。

相对 `a22566700`，Coding 与 Package 均净减 15 行，分别为 66,243 和 17,312 行。Harness 增加 8 行至 411,839 行。Hosting 14,577 行，其他生产 Python 163,364 行。系统净减 7 行至 656,023 行，测试源码持平。

Linux 定向回归 100 项通过、1 项跳过，覆盖真实 Product 候选、未启用拒绝、V2 决策重放、激活状态 Journal 和架构导入边界。父提交对照覆盖 47 个模拟操作和 14 项接口签名，保持记录字节、错误优先级及锁和句柄顺序。Ruff、九个改动模块的 mypy、包级依赖和文档检查通过。原生 Windows、macOS 及宿主运行时专项待验证。

### Hosted AppHost canary 控制

已有的 Harness 私有 JSONL Journal 负责状态读取、代次推进、启用、回滚、历史校验及整个运行期间的准入锁。同步和异步入口共用一次锁内读取、修改、持久写入和结果投影。Coding 绑定 Product 路径、错误与名义记录，同时保有明确的启用和启动入口。AppHost 前台进程校验声明实际读取的命令参数和工作区类型，沿用原有的精确请求比较。

相对 `add18b085`，Coding 净减 232 行至 66,011 行，Package 持平于 17,312 行。Harness 增加 189 行至 412,028 行，Hosting 为 14,577 行。AppHost 的前台类型边界使其他生产 Python 增加 9 行至 163,373 行，系统净减 34 行至 655,989 行。职责复核采用本地架构方法 `0f9bd3f`。

42 组父提交对照覆盖缺失状态、重放、错误优先级、写中断、同步与异步准入和历史字节。两个名义类型的构造签名、字段顺序、slots 和六种 pickle 协议一致，另有八个控制入口的参数一致。

Linux 定向回归通过 66 项，包含真实 POSIX 进程组的 canary 启用和运行、历史探针、锁冲突及导入边界。历史探针的注入点改为现有 AppHost 执行入口。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Worker 候选与已准备 Session 的交接

现有 Harness Package Product 在两平台共用同一套 Base Policy 与回执绑定检查，并按原顺序在准入锁内重读已选事实。候选生成沿用同一个错误工厂。Harness Session 从同一个组合 owner 校验普通图、Workspace 身份、选中清单和回执，再接入 Agent Session 构造。Coding 提供精确的回执 owner 类型、Base Plugin ID、错误身份和公开入口。原本由 Harness 持有的启动、图发布与失败回收计入基线。

相对 `bd73498e1`，Coding 净减 66 行至 65,945 行，其中 Package 净减 56 行至 17,256 行。Harness 增加 118 行至 412,146 行，Hosting 为 14,577 行，其他生产 Python 为 163,373 行。系统增加 52 行至 656,041 行，增量来自名义类型与跨 owner 输入的显式绑定。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 最终定向回归 71 项通过，覆盖已安装候选读取、普通会话构造、失败交接、Resume 结算和导入约束。父提交对照在两平台事实输入上验证了 44 组结果与 6 项接口形状。Ruff、5 个改动模块的 mypy、包级依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### 私有数据备份保留状态与到期记录

POSIX SDK 的状态入口和 Windows Candidate 的备份 owner 复用 Harness Package Product 的保留状态投影。两平台共用最近一次到期事件、归档身份、重现冲突和保守状态判断。Windows 仍先证明原生状态目录、完整日志和 Installation 历史，保持在 GC 读锁内计算修订。POSIX 仍在 epoch 复核后计算修订。两个到期 Journal 的确认和回执由原事件记录声明提供，沿用原锁、写入顺序及存量记录格式。POSIX 仍允许在原位置注入事件构造故障。

相对 `6792f36fb`，Coding 和 Package 各净减 12 行，分别为 65,933 和 17,244 行。Harness 增加 1 行至 412,147 行。Hosting 14,577 行，其他生产 Python 163,373 行。系统净减 11 行至 656,030 行。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

保留状态改动的 CLI、SDK 和兼容回归通过 150 项，最终 Journal、架构边界和 POSIX SDK 定向复验通过 89 项。44 组父提交对照的修订摘要、状态和原生调用轨迹一致。Ruff、包级依赖和文档检查通过。mypy 的 Windows Journal `_label` 声明诊断在父提交原样复现。原生 Windows、macOS 和宿主运行时专项未执行。

### Session 启动的 Base 和外部数据选择

Harness Package Product 校验已选 Base 的 Installation、Source 信任与数据声明，并从刚核验过的 Manifest 读取声明对。Harness Resources 复用同一个选择计划构造器生成普通管理态 Base、围栏 Base 和外部数据计划，外部数据可扩展原 Base 或单独启动。Harness Session 在投影候选时同时检查声明集合是否完整，Coding 提供 CompositionSet、预期的产品身份与错误、工具选择和所有者配置。

相对 `8c7812080`，Coding 净减 32 行至 65,901 行，Package 17,244 行。Harness 增加 84 行至 412,231 行，Hosting 14,577 行，其他生产 Python 163,373 行，系统增加 52 行至 656,082 行。增量包含跨三条路线的计划与准入绑定。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 最终定向回归 65 项通过，另有 1 项实际 Product 围栏启动通过。41 组父提交计划与错误对照一致，其中 32 组正常 Base 计划各少一次 Manifest 重解析。48 组保管调用结果与父提交逐项一致，冻结探针的 39 项既有差异在父提交复现。Ruff、6 个改动模块的 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Session 运行时工具的产品准入

Harness Session 在现有运行时工具注册入口和扩展的注册、绑定、收养、暂存入口统一调用产品准入。Coding 提供 Worker 查询工具的保留名和原错误。批量注册先检查整个批次，再修改工具表或激活工具。已批准的 Worker 工具仍由原 Product 所有者暂存，通过原有 Session 发布和退休链路结清。

相对 `79477c1fb`，Coding 减少 44 行至 65,857 行，Package 为 17,244 行。Harness 增加 18 行至 412,249 行，Hosting 为 14,577 行，其他生产 Python 为 163,373 行。系统净减 26 行至 656,056 行。新增 58 行本地探针，验证混合批次被拒绝后无注册副作用，覆盖四条扩展入口以及普通工具的注册和激活。探针仅供显式运行。[本地准入探针](../../../../tests/coding/probe_peer_tool_admission.py)

Linux 上工具与扩展定向回归通过 69 项，显式执行的准入与 Worker Session 探针通过 50 项，两组都包含准入探针。父提交复现共用虚拟环境的 editable 来源不匹配。在按当前工作树离线安装的独立环境中，发布、失败回滚和 LSP 启动定向复验通过 10 项。原生 Windows、macOS 和宿主运行时专项待验证。

### Resume 原生日志参与和结算

Harness 的 Resume effect 组件为启动、首次输入和结算提供同一组原生日志所有者标识和成员校验。现有 Plugin Approval 组件冻结声明和激活日志的义务，复核两个上下文是否来自同一意图，并从产品指定的状态根重开原日志。Coding 保留产品参与选择、名义类型及原错误。插件执行、插件激活和 Worker C5 共用范围与封存成员的摘要实现，各日志沿用原摘要域、字段和状态写入流程。

相对 `bee52553f`，Coding 减少 66 行至 65,791 行，Package 为 17,244 行。Harness 增加 97 行至 412,346 行，增量包括共用的义务构造、成员检查与原生日志绑定。Hosting 为 14,577 行，其他生产 Python 为 163,373 行，系统增加 31 行至 656,087 行。测试源码行数持平。

Linux 上 72 项 Coding Resume 回归通过，最终代码的原生日志、首次输入及发布专项通过 174 项，两组有重叠。与父提交对照的 6,600 组参与关系和回调轨迹、45 组原生日志摘要逐项一致。Ruff、定向 mypy、包级依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Hosted Worker 准入与会话定位

Harness Worker 现有生命周期组件统一判定缺少回执、启动失败和启动拒绝时的必选及可选状态，并在组装该次尝试时复核启动门、回执及尝试身份。Harness Transcript 的会话发现组件为 Package 签发和 Hosted 重开共用定位证据读取，重开先核对修订，再比较摘要。Coding 提供产品标识、原有错误和启动门名义类型，并执行产品自己的会话准入规则。

相对 `109f20f71`，Coding 减少 31 行至 65,760 行，Package 为 17,244 行。Harness 增加 64 行至 412,410 行，包含启动门字段契约及两处定位证据共用。Hosting 为 14,577 行，其他生产 Python 为 163,373 行，系统增加 33 行至 656,120 行。随现有断言更新测试源码增加 5 行。

Linux 定向复验通过 356 项，28 项 Windows 用例按平台跳过。两项架构断言分别涉及历史 opt-in 导入约束和 LPAC Profile 消费方，均在父提交相同位置复现。本批没有改写这两项断言。Ruff、四个改动模块的 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Package GC、Worker 载荷与私有数据离线围栏

Harness 的现有 Package GC 命令持有已打开的应用，按原生 Product 类型绑定根回收和 Worker 历史证明。Coding 提供两种历史证明构造和原平台准入。Package Product 的现有本地 Wheel 运行时统一离线 lease、Product 身份复核与 GC guard 顺序，供根回收、私有数据操作和 Linux Worker 载荷恢复共用。Worker 命令与私有数据现共用应用持有、类型验证与关闭逻辑。原生 Windows Worker 的精确类型校验以及独立只读路线各沿用原合同。

相对 `7c227526d`，Coding 减少 23 行至 65,737 行，Package 为 17,244 行。Harness 增加 34 行至 412,444 行，包含命令的两个原生历史绑定类型和应用持有配置。Hosting 为 14,577 行，其他生产 Python 为 163,373 行，系统增加 11 行至 656,131 行。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Package 的 188 个文件里，3,036 行是函数体跨度，4,010 行是函数体外导入，其余 10,198 行包含类型、签名、配置和文档。以 `product_worker_` 开头的 106 个文件共有 7,701 行，其中函数体跨度为 956 行。已安装 Product 的围栏、来源捕获和预览读写边界已经由 Harness 接管。即使整个函数体库存都可退出，Package 距 2,000 行仍差 12,208 行。后续须沿入口核对实际使用的产品政策、内部装配和存量兼容记录，按整条能力收敛模块和入口。

受控父提交对照的 18 组两平台命令路由轨迹和 72 组离线锁及失败轨迹逐项一致。Linux 的 GC 和私有数据定向回归通过 19 项，Worker 定向回归通过 17 项，含跨进程恢复用例的独立复验。该用例组合运行时触发原 30 秒超时，父提交与本批的独立复验均通过。Ruff、八个改动模块的 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Goal 验证报告回放和操作身份

计算器和仓库 Goal 从现有 HarnessWork 验证证据重新打开原报告与输出引用。两条路径共用报告唯一性检查和 Bash 验证输出引用解码，并沿用各自的 JSON 解码、stdout 选择、结果校验和批准规则。准备验证及存量回放共用 Goal 记录组件的四字段操作身份，保持原字节顺序和摘要输入。

相对 `621e1c292`，Coding 减少 35 行至 65,702 行，Package 为 17,244 行。Harness 为 412,444 行，Hosting 为 14,577 行。其他生产 Python 增加 49 行至 163,422 行，增量均在 HarnessWork 的读取与类型合同。系统增加 14 行至 656,145 行。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

受控对照的 100 组报告引用读取及失败轨迹、16 组操作身份序列化逐项一致。Linux 定向回归通过 27 项，包括冻结样本、验证失败、复用原输出引用及跨进程冷读。Ruff、五个改动模块的 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Windows Worker C5 在线清理与崩溃恢复

在线清理和离线崩溃恢复共用 Harness Package Product 的 Windows 清理证据 owner。Coding 在原名义类型上保留持久身份前缀和证据标识，恢复入口直接绑定这个类型。C5 的恢复准入与最终结算共用现有激活日志的单一尝试匹配，分别保留原来的错误和结算复核。预检仍先验证原持久证据，最终结算才打开绑定到该尝试的清理证据。

相对 `484c8d334`，Coding 和 Package 各减少 14 行，分别为 65,688 和 17,230 行。Harness 增加 4 行至 412,448 行。Hosting 14,577 行，其他生产 Python 163,422 行。系统净减 10 行至 656,135 行，测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归通过 21 项，42 项按平台跳过，7 项按原选择器排除。现有 Windows 存量记录与调用合同探针通过 114 项，另核对 22 组 C5 准入和结算重放，包括身份变化、日志歧义和缺失结算回执。C54 静态依赖检查的 opt-in 导入断言在父提交同位置复现。原生 Windows 尚待验证。

### 旧管理态与 Continuity 的包存储绑定

Harness Package Product 的旧管理布局为普通会话和 Continuity 提供同一组安装目录、绑定锁文件与不可变修订库路径。两条启动路径直接用该布局校验传入的包存储，并用原 Git 后端构造默认存储。普通会话沿用临时作用域和启动租约顺序。Continuity 保留旧工作区身份、拒绝代码和进程注册顺序，继续使用 Coding 的来源安全策略。

相对 `15eba7428`，Coding 净减 10 行至 65,678 行，Package 17,230 行。Harness 增加 12 行至 412,460 行。Hosting 14,577 行，其他生产 Python 163,422 行。系统增加 2 行至 656,137 行。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 的 Continuity、会话启动和插件生命周期定向回归 189 项通过，覆盖包存储拒绝、进程注册、围栏后跳过旧写入路径及启动失败清理。Ruff、三文件 mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### CLI 与 Session 的 Package 列表

Harness CLI 直接执行 Package 列表操作，优先查询 Session，并在空列表时使用现有 Package Catalog。Session 与 CLI 回退共用已配置来源、禁用项、目录文件和 Materializer 的读取。Session 继续记录 Catalog 诊断。CLI 回退沿用旧设置对象缺字段时的兼容和原有输出顺序。Coding 删除原列表执行体。

相对 `b2c7eb047`，Coding 减少 48 行至 65,630 行，Package 17,230 行。Harness 增加 77 行至 412,537 行。Hosting 14,577 行，其他生产 Python 163,422 行。系统增加 29 行至 656,166 行。既有架构库存随读取点迁移，测试代码减少 5 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归通过 40 项，覆盖 CLI 输出、离线目录、设置分层、Session 查询与诊断，以及原有静态读取边界。Ruff、三个 Harness 模块的 mypy 和包级依赖检查通过。Coding CLI 的 mypy 对照移除了原列表回退类型错误，其余 44 项父提交诊断逐项一致。原生 Windows、macOS 和宿主运行时专项未执行。

### CLI 当前插件预览的读取与发布

Coding CLI 接到现有 Harness CLI 围栏、Plugin Management 预览投影和 JSON 格式化。Harness 读取配置、检查组合选项冲突，在投影和序列化后重新读取配置，工作区身份复核成功才发布。Coding 继续绑定已安装的查询、选择产品组合并描述请求方案，沿用原错误身份和公开命令。

相对 `ae1d97e5d`，Coding 净减 25 行至 65,605 行，Package 保持 17,230 行。Harness 增加 73 行至 412,610 行。Hosting 14,577 行，其他生产 Python 163,422 行。系统增加 48 行至 656,214 行，新增部分包括类型化的产品输入及在同一 CLI 操作内保留的复核顺序。测试增加 1 行，原投影故障注入指向实际 Harness 调用点。距离 Coding 20,000 行目标还差 45,605 行。

Linux 定向回归 126 项通过、5 项跳过。另对照父提交的 55 条执行轨迹，核对正常预览、两种选项冲突、配置变化、工作区复核失败和无部分输出。原生 Windows、macOS 和宿主运行时专项未执行。

### Package 文件读取与 Windows Worker 历史绑定

删除两个只由探针调用的 Coding 私有读取转发。Worker 原生发布成员由 Harness Worker 的验证器读取，内置 Wheel 的已安装成员由 Harness Resources 的来源文件组件读取。原有探针直接调用生产所用组件，继续覆盖成员变更、读取失败、大小限制和硬链接安装。Windows Worker 普通来源采集走现有锁内来源读入口，检查点经现有 Product 日志绑定只读复放批准记录。文件名、描述符借用、锁顺序和错误优先级沿用原合同。

相对 `fe081841d`，Coding 和 Package 各净减 19 行，分别为 65,586 和 17,211 行。Harness 增加 2 行至 412,612 行，Hosting 14,577 行，其他生产 Python 163,422 行。系统净减 17 行至 656,197 行。测试源码增加 8 行。

Linux 定向回归通过 367 项，跳过 1 项，按原选择器排除 7 项。另对照 9 条 Windows 检查点轨迹，覆盖准备不匹配、日志绑定、复放及描述符释放失败。原生 Windows、macOS 与宿主运行时路线未执行。职责复核采用本地架构方法 `0f9bd3f`。

在 `coding.package` 中，50 个 `product_worker_windows_*` 文件合计 3,202 物理行。去除函数文档字符串和重叠的嵌套跨度后，函数体跨度共 265 行，仍含名义记录校验和接线。检查点发布、历史读写与四条退休路线已走 Harness，这 3,202 行是兼容与产品绑定审查范围。更大的净删减需要按完整入口核实记录及绑定能否退出，也需要复核 Coding 启动装配、Hosted 和其他组件里仍实际执行的通用程序。

### Hosted 的 Product 注册与仓库审阅材料

前台 Hosted 和显式 Worker AppHost 两条启动路线共用 `ProductRegistrationV1` 的注册构造。依据同一 Product ID 构造描述符和代际准入身份，原有工厂类型校验、Profile 绑定与 AppHost catalog 的准入和失败清理顺序仍由原入口执行。Hosted 仓库 Goal 的审阅材料使用 HarnessWork Goal 记录的已有冻结逻辑，沿用原 canonical JSON 顺序和大小限制。Coding 继续负责审阅材料选择和仓库验收政策。

相对 `59cd0021b`，Coding 与 Hosted 各减少 25 行，分别为 65,561 和 8,324 行。Package 17,211 行。Harness 412,612 行，Hosting 14,577 行，其他生产 Python 163,451 行，其中 AppHost 增加 29 行至 27,175 行。系统生产 Python 增加 4 行至 656,201 行。测试源码行数持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归通过 102 项，覆盖前台应用、Worker Product 注册、Continuity 启动交接和仓库 Goal 审阅。G11 产品桥和 A0 的两项导入清单断言在隔离父提交快照中同位置复现。Ruff、四文件 mypy、包级依赖事实与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

复核后，Coding 全部函数与方法的去重体跨度为 27,450 行，函数体外仍有 38,111 物理行。Package 的 188 个文件只有 3,021 行函数体跨度。Composition 的 4,129 行函数体跨度中，`bootstrap.py` 占 1,585 行，Hosted 的 4,092 行中，`canary.py` 和 `resume.py` 分别占 418 和 351 行。跨度包含产品逻辑和接线。接下来从 Bootstrap 的插件选择到 Catalog 发布、Hosted 的进程探针到关闭两条完整路线复核；复用已由 Session Startup Custody 与 AppHost 管理的阶段，优先退出仍在 Coding 重复执行的机制。

### 围栏 Capability 准备与所选 Manifest 读取

在已围栏的 Session 启动中，有 Base 和无 Base 的 Capability 路线直接调用同一个现有编译入口。只有有 Base 的路线读取外部数据 Plugin ID 并构造组合结果。无 Base 路线失败时逐个清理临时根，有 Base 路线继续随原故障记录清理异常。公开编译入口保留原有调用合同。只读 Catalog 预览与 Session 启动复用 Package Product 的所选 Manifest 捕获函数，各入口沿用原 Manifest 顺序、容量限制和源权威。

相对 `48d9a1eeb`，Coding 与 Composition 各净减 2 行，分别为 65,559 和 7,878 行。Package 17,211 行。Harness 净减 2 行至 412,610 行，Hosting 14,577 行，其他生产 Python 163,451 行。系统净减 4 行至 656,197 行。测试调整了两处 Hosted 计时探针，测试源码行数持平。

Linux 定向回归 168 项通过，覆盖普通启动、Hosted、Resume 与带外部数据的已围栏 Catalog。三项 Catalog 架构导入清单断言在隔离父提交快照中同位置复现。两条 Capability 路线的 14 条执行与故障轨迹同父提交一致，覆盖外部数据枚举、编译失败、准备交接和发布失败。Ruff、三个生产文件的 mypy、包级依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

Package 兼容库存的 188 个 Python 文件中，182 个在历史模块名注册表中，合计 16,659 行。157 个文件的 `__all__` 包含本地定义的公开类，共 285 个。按文件归组，`product_*` 为 9,215 行，`private_data_*` 为 3,182 行，`legacy_*` 为 3,064 行。后续以实际入口逐项区分可替换的通用实现和需要保持导入或类型身份的合同。已有旧名映射可为通用模块退出保留导入路径，产品声明继续按使用者核实。

### Arch 导入图兼容入口

分析、数据模型和 Python Provider 已由 Harness Workspace Import Graph 执行。四个 Coding 兼容模块直接使用该组件的成员及导出清单，保留原模块路径和静态类型入口。Python Provider 原有的显式导入名称继续提供。

相对 `5d6213d04`，Coding 和系统生产 Python 各净减 59 行，分别为 65,500 和 656,138 行。Arch 为 888 行，Package 为 17,211 行。Harness 412,610 行，Hosting 14,577 行，其他生产 Python 163,451 行。测试源码持平。距 Coding 20,000 行上限还有 45,500 行。

最终源码通过 44 项 Linux Arch 测试。四个旧模块与父提交的公开成员、星号导入和 pickle 全局名查找一致，mypy 从原路径解析到 Harness 的类型定义。Ruff、包级依赖事实和文档检查通过。

### 双平台 Worker 操作命令分发

Harness 现有 `NativeWorkerCandidateOperator` 统一分发 Linux 和 Windows 两条 Worker 命令路线。它在原 Product 租约内先处理候选操作，再进入各平台已有的恢复和发布 owner。Linux 的显式 Session 查询保持在候选操作与恢复之间，Linux 只读候选状态和两平台的惰性捕获继续在写入租约外处理。Coding 绑定具体批准 owner、查询与原生发布政策。

相对 `29d84394f`，Coding 减少 17 行至 65,483 行，全部位于 CLI。Package 17,211 行。Harness 增加 42 行至 412,652 行，包含共享分发、Session 查询调用与类型合同。Hosting 14,577 行，其他生产 Python 163,451 行。系统生产 Python 增加 25 行至 656,163 行。测试源码持平。距 Coding 20,000 行上限还有 45,483 行。

Linux 环境下通过 106 项既有定向回归，包含 Linux CLI 跨进程载荷修复与重试，以及两平台候选更新的历史回执对照。另有 40 组父提交对照一致，覆盖候选、查询、恢复和发布的分发、返回及异常顺序。原生 Windows 用例跳过，Linux 宿主运行时专项按原选择器排除。Ruff、定向 mypy、包级依赖事实与文档检查通过。职责复核采用本地架构方法 `0f9bd3f`。

### 私有数据 CLI 的共享访问入口

两平台的访问命令统一调用 Harness 已有的 `run_private_data_access`。Windows 仍先建立显式候选客户端，POSIX 在访问或恢复确认时打开备份客户端，写入命令仍由原 Product 入口处理。确认、恢复、过期和删除沿用各自的准入顺序和记录类型。

相对 `3a52615b6`，Coding 和系统生产 Python 各净减 6 行，分别为 65,477 和 656,157 行。Package 17,211 行，Harness 412,652 行，Hosting 14,577 行，其他生产 Python 163,451 行。测试源码持平。距 Coding 20,000 行上限还有 45,477 行。

Linux 环境下 26 项既有用例通过，包含 POSIX 实际 CLI、只读拒绝、归档校验、删除重放和 Windows 候选合同。另有两平台共 26 组父提交命令对照，验证所选入口、执行顺序及输出。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows 待验证。

### Base 贡献选择与 Plugin 来源发布

直开 Base、旧管理态 Base 和已围栏 Base 使用同一份 Coding 贡献选择计算工具、Prompt、Skill、Command 的 owner 和计划修订。保留公开调用参数及旧计划内容。Harness 的 `PluginResolutionAuthority` 集中处理直接 Base、首次受管来源和无管理态的 Capability 批次，按原顺序检查全部来源后调用既有的运行时发布和绑定。

相对 `e85278868`，Coding 减少 26 行至 65,451 行，Harness 增加 8 行至 412,660 行。Hosting 14,577 行，其他生产 Python 163,451 行。系统净减 18 行至 656,139 行，Package 17,211 行。测试源码持平。距 Coding 20,000 行上限还有 45,451 行。

Linux 环境下 84 项既有用例通过，覆盖来源发布、旧管理态和已围栏的 Base、LSP 和 Arch，以及启动失败回收。128 组父提交对照验证完整计划、owner、工具选择和错误结果一致，另有来源迭代、检查和发布的故障顺序对照。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 待验证。职责复核采用本地架构方法 `0f9bd3f`。

### Windows 私有数据删除命令的准入

Windows 候选 SDK 的确认和执行入口复用 Plugin Management 的 `require_confirmed_deletion_command`。同一处校验删除计划与确认的类型、owner 和指纹。SDK 在原先的围栏前位置绑定当前 Installation，并沿用自己的错误；Harness 保留该路径与直接 owner 路径各自的失败优先级。

相对 `86edccb8e`，Coding 65,451 行，Package 17,211 行，Harness 增加 7 行至 412,667 行，Hosting 14,577 行，其他生产 Python 163,451 行。系统增加 7 行至 656,146 行。本次复用的收益是收敛一份准入校验，成本是兼容两条路径原有的校验顺序。

Linux 环境下 186 项既有用例通过，覆盖 Windows 命令合同、POSIX 删除、Harness 删除与依赖边界。125 组父提交对照验证合法计划、异域计划、失配指纹和 Installation 读取失败的原有结果与调用次序。42 项用例跳过，另有 7 项被选择器排除。原生 Windows 待验证。

### Continuity 启动状态的发布和恢复

Harness Continuity 的原状态 owner 统一处理首次就绪、相同配置重入时的就绪恢复，以及失败的稳定错误码和脱敏。普通 Base、已配置 Provider 和拒绝路径沿用同一份状态发布。Coding 提供产品状态类型、错误与配置，仍决定准入、授权和绑定。

相对 `7e37a8742`，Coding 减少 70 行至 65,381 行，Harness 增加 69 行至 412,736 行。Hosting 14,577 行，其他生产 Python 163,451 行，系统净减 1 行至 656,145 行。测试源码差值为 0。Package 188 个文件、17,211 行，其中函数体的物理跨度去重后为 3,020 行。大量剩余物理行来自导入、接口、记录和绑定，后续先核对哪些完整记录族和接线能随共享 owner 退出。Coding 距 20,000 行还有 45,381 行。

最终版本的 40 项 Linux 启动与契约用例通过。另有 Continuity 和架构边界回归通过 245 项、跳过 1 项。162 组父提交对照涵盖首发、重入、失败、诊断故障和进程级异常，公开状态构造签名、字段、槽位和父提交写出的 pickle 已复验。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows 与 macOS 待验证。职责复核使用本地架构方法 `0f9bd3f`。

### 首次切换共用目录成员观察

Harness Package Product 已有的快照保管在 Source 锁内分类，并将同一份生命周期目录和 Package 目录成员同时用于审阅和原生快照构造。绑定、锁历史共用的文件仍各自出现在对应域。Coding 提供设置分类策略、既有记录类型及兼容入口，继续决定哪些分类满足各条迁移准入。

相对 `99413b81e`，Coding 与 Package 均净减 3 行，分别为 65,378 行和 17,208 行。Harness 增加 35 行至 412,771 行，Hosting 14,577 行，其他生产 Python 163,451 行，系统增加 32 行至 656,177 行。增加的代码用于共享工作区分类值和将产品记录绑定到快照。每个根已经观察的成员映射由两次展开收敛为一次。另更新历史 inventory 中一个在父提交即已失效的 CLI 函数名，现有禁用配置读点清单删除已退出的 3 个引用。

Linux 上 49 项快照与架构用例及 15 项真实 CLI 用例通过，另有 46 项跳过、7 项按选择器排除。24 组父提交快照对照覆盖四种旧输入分类、域重叠和投影错误。额外的目录成员变化探针验证两处使用相同观察。Ruff、mypy、包级依赖事实和文档检查通过。原生 Windows 待验证。职责复核使用本地架构方法 `0f9bd3f`。

### CLI 创建 Session 前的一次性操作

原有 Harness CLI Host Operations 统一分派插件列表、围栏包变更、Capability 配置、诊断导出和模拟工作流。插件列表仍能在建立运行时之前退出，围栏包变更按安装、更新、卸载择一交给既有 Package CLI 操作。Coding 提供布局、围栏检查、包准入、操作身份和产品选项。修订包 CLI 入口清单，使迁出的分派位置及已有 Session 包列表的引用次数与源码一致。

相对 `9b886beb9`，Coding 减少 59 行至 65,319 行，CLI 为 5,034 行，Package 为 17,208 行。Harness 增加 74 行至 412,845 行，Hosting 14,577 行，其他生产 Python 163,451 行，系统增加 15 行至 656,192 行。测试源码差值为 0。

Linux 上 45 项 CLI 与运行时用例通过，包含 8 项真实围栏 Product 用例。1,076 组父提交对照验证操作顺序、输出及故障路径。62 项架构用例通过，其中两项验证共享 CLI 和 Harness 无环边界。另两项历史契约在父提交和当前版本均失败，分别涉及已有的效果清单和 Worker 历史编解码导入。定向 mypy 对照复现 Coding CLI 原有的 44 条诊断。Ruff、生成依赖事实与文档检查通过。原生 Windows 和 macOS 待验证。职责复核采用本地架构方法 `0f9bd3f`。

### Session 默认工具和保留名称

标准启动、直接构造和子会话的 Base 工具接线都先选定一个 Base，再读取其工具与平台事实。Harness Workspace 原有工具选择继续负责默认顺序和启用的 peer 工具。普通入口和显式 Worker 共用 Workspace 注册表的名称读取，保留禁用定义的冲突检查和 Worker 命中后的短路。Coding 仍定义产品默认工具和保留身份。

相对 `a599c5d15`，Coding 净减 17 行至 65,302 行，Package 为 17,208 行。Harness 增加 7 行至 412,852 行，Hosting 14,577 行，其他生产 Python 163,451 行，系统净减 10 行至 656,182 行。测试源码差值为 0。

Linux 上 57 项既有用例通过，覆盖实际启动、直接构造、子会话工具权限、冲突拒绝和 Workspace 架构边界。112 组父提交对照覆盖 Base 回退、显式工具选择、平台工具名称和重复发布拒绝，另对 Worker 碰撞验证了短路。Ruff、定向 mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 与要求宿主运行时的 Worker 候选路线待验证。职责复核采用本地架构方法 `0f9bd3f`。

### LSP 工具查询

LSP Provider 的工具视图复用 Coding LSP Binding 的两种查询入口。Provider 仍在工具操作开始时读取所属运行时，并传入原有查询限制、工具调用关联身份及取消信号。Provider、会话运行时和直接绑定共用同一个参数转发实现，LSP 查询语义继续由 Coding 持有。

相对 `5b3129819`，Coding 净减 41 行至 65,261 行，Package 为 17,208 行。Harness 412,852 行，Hosting 14,577 行，其他生产 Python 163,451 行，系统生产 Python 净减 41 行至 656,141 行。测试源码差值为 0。

Linux 上 90 项既有 LSP 和启动输入用例通过。两种查询与父提交的签名、默认值及转发实参一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和 live 语言服务器路线待验证。

### 外部 Wheel 来源捕获

数据 Wheel、依赖 Wheel 和 Worker Wheel 的捕获统一经现有 Harness Package Product 来源目录 owner。它负责从已选 epoch 布局派生打开参数、打开原生 owner，并持有围栏和来源目录直至捕获及释放完成。数据与依赖沿用 POSIX 路线，Worker 仍选择原生平台并携带显式准入。Coding 提供围栏身份、各目录类型和现有错误文本。

相对 `38b088f50`，Coding 和 Package 均净减 8 行，分别为 65,253 行和 17,200 行。Harness 412,852 行，Hosting 14,577 行，其他生产 Python 163,451 行，系统生产 Python 净减 8 行至 656,133 行。测试源码差值为 0。

Linux 定向回归通过 18 项，跳过 4 项。28 条父提交对照覆盖打开、围栏检查、目录绑定、捕获及释放失败。Ruff、定向 mypy、包依赖和文档检查通过。C54 导入清单在父提交与候选均报告 `product_worker_opt_in_owner.py` 已有的 Worker 历史导入差异。原生 Windows、macOS 与宿主运行时路线待验证。

### Session 工作区 Sandbox 绑定

现有 Harness Sandbox runtime 在启用时准备工作区作用域，再用该作用域的执行上限绑定工具和进程。Coding 提供工作区根、Git 路径策略和运行时设置。禁用路线继续使用原有执行服务或原调用方指定的限制，已提供作用域的 Harness 调用方沿用原入口。

相对 `1a305f6fd`，Coding 净减 7 行至 65,246 行，Package 为 17,200 行。Harness 增加 8 行至 412,860 行，Hosting 14,577 行，其他生产 Python 163,451 行，系统生产 Python 增加 1 行至 656,134 行。增加的代码用于协调两种作用域输入，并拒绝启用时同时配置两种来源。测试源码差值为 0。

Linux 上 45 项既有回归通过，覆盖直接 Sandbox 绑定、会话启动、权限升降和依赖方向。48 条父提交对照覆盖启用、禁用、范围准备失败和基础执行上限错误。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。职责复核采用本地架构方法 `0f9bd3f`。

### Transcript 工厂与只读预览

Harness Transcript 从现有 Product 工厂配置构造 Hosted、应用自有 Writer 和只读预览三种工厂。配置共享 Transcript 编解码和会话编号策略。每个工厂单独持有打开状态和待交付 Writer，预览通过只读加载器读盘且关闭索引写入。Coding 提供运行时 Profile、存量 Header 兼容和 Hosted 文件命名。

相对 `088b54282`，Coding 净减 35 行至 65,211 行，Package 为 17,200 行。Harness 增加 47 行至 412,907 行，Hosting 14,577 行，其他生产 Python 163,451 行，系统生产 Python 增加 12 行至 656,146 行。增加的代码用于共用配置、隔离工厂状态及只读模式，测试源码差值为 0。

Linux 上 70 项既有回归和 3 项架构检查通过。首次运行的 4 项祖先目录权限失败在已获准的私有测试目录复跑解决。17 组父提交对照核对工厂配置、只读加载、签名、独立状态和错误。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。职责复核采用本地架构方法 `0f9bd3f`。

### Plugin 操作解释的围栏读取

SDK、CLI、RPC 和 TUI 的插件操作解释使用现有 Harness Package Product 的工作区复核、类型化请求检查、POSIX 围栏检查、操作查询及部分交接证据读取。Coding 提供工作区归属、产品错误类型和修复命令格式。

相对 `eb6488cea`，Coding 净减 12 行至 65,199 行，Package 为 17,200 行。Harness 增加 32 行至 412,939 行，Hosting 14,577 行，其他生产 Python 163,451 行，系统生产 Python 增加 20 行至 656,166 行。增量用于在现有读取 owner 内集中校验及绑定原来的两份查询输入。测试源码差值为 0。

Linux 上 65 项既有回归通过，5 项跳过。覆盖 CLI 安装、SDK 工作区换位拒绝及五条中断交接恢复路线。24 条父提交对照确认范围拒绝、平台门禁、失败顺序和部分交接读取一致。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows 和 macOS 待验证。职责复核采用本地架构方法 `0f9bd3f`。

### Plugin 管理工作区身份复核

Plugin 管理的命令与只读绑定使用现有 Harness Workspace 身份复核。旧管理态先核对目录身份，再检查规范路径。SDK 和其他原有调用方沿用各自的复核顺序。Coding 保留错误类型、产品范围以及旧绑定的缺失目录分类。

相对 `f7816ffa9`，Coding 净减 7 行至 65,192 行，Package 为 17,200 行。Harness 增加 5 行至 412,944 行，Hosting 14,577 行，其他生产 Python 163,451 行，系统生产 Python 净减 2 行至 656,164 行。测试源码差值为 0。

70 项既有 Linux 回归通过，5 项跳过。90 条父提交对照覆盖缺失目录、身份换位、错误优先级和异常链。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows 和 macOS 待验证。职责复核采用本地架构方法 `0f9bd3f`。

本批同时复核剩余工作量。按 Git 跟踪文件统计，Coding 的 464 个 Python 文件中，去除函数文档字符串、合并嵌套后，函数体语句跨度为 26,769 行。即使所有这些跨度都退出，仍有 38,423 行，包括类型、配置、导入、函数签名及其他声明。Package 的对应数据为 2,951 行和 14,249 行。在这个假设下分别还需减少 18,423 行和 12,249 行。后续候选需要按实际调用方核实整组可退出的类型、接线和入口，并对照历史记录及公开兼容约束。

### Hosted 本地连接准入

普通和托管启动共用 AppHost 的连接根检查及 AppServer 的连接记录验证。AppHost 托管布局统一从启动调用值派生部署路径，供调用值验证、子进程环境和两条 Coding 启动入口使用。连接目录、端点和实例身份属于 AppHost 与 AppServer 的现有接口。后续 Package 和 Worker 批次优先复用 Harness Package Product、Worker 及资源组件的现有操作，只扩展真实入口需要的能力。

相对 `e73c106fd`，Coding 净减 12 行至 65,180 行，Package 为 17,200 行。Harness 412,944 行，Hosting 14,577 行，其他生产 Python 增加 31 行至 163,482 行，增量在 AppHost。系统生产 Python 增加 19 行至 656,183 行，测试源码差值为 0。

Linux 定向回归通过 154 项。864 组父提交对照的连接准入结果、异常类型和消息一致，覆盖路径越界、符号链接、存储重叠、端点、实例和多条件同时无效。原生 Windows、macOS 和宿主运行时专项待验证。职责复核采用本地架构方法 `0f9bd3f`。

### Package 首次切换的设置快照与提交

已有的 Harness Package Product 切换事务负责从同一个 SettingsManager 取设置路径并持有 Source 与指针投影，完成存量成员分类、原生快照准入和切换，释放投影前构造结果。CLI 切换和普通 Session 的首次围栏沿用这条路径。Coding 提供产品布局、历史成员映射、操作员准入及原有结果类型。

相对 `7d4bc6368`，Coding 和 Package 各减少 17 行，分别为 65,163 行和 17,183 行。Harness 增加 17 行至 412,961 行，Hosting 14,577 行，其他生产 Python 163,482 行，系统生产 Python 合计 656,183 行。测试源码差值为 0。

按文件前缀重算 Package 库存，Worker 为 7,674 行，旧版切换为 3,414 行，私有数据为 3,336 行，其余为 2,759 行。去除函数文档字符串并按语句跨度去重后，四组函数体分别为 915、734、744 和 543 行。下一轮优先沿真实入口核实名义类型、历史导入和装配能否成组退出。

Linux 定向回归通过 99 项，4 项原生 Windows 用例按平台跳过。覆盖首次围栏、冻结设置、存量安装和移除历史、拒绝准入，以及 CLI 审阅、采纳和重放。152 组父提交对照的调用、失败和清理轨迹一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 和 macOS 待验证。职责复核采用本地架构方法 `0f9bd3f`。

### Worker Resume 的冻结成员与 C5 结算

普通 Session 的 Resume 提交与公开 Worker 结算检查共用 Harness Worker 的冻结义务核对。Session 要求唯一 Worker 义务。独立兼容入口仍按原规则读取最后一个匹配项。两条路径都先核对原父上下文，再由原 C5 owner 证明结算。Coding 提供真实 Resume 记录类型及产品错误。

相对 `21f434584`，Coding 减少 10 行至 65,153 行，其中 Package 增加 5 行至 17,188 行。Harness 增加 27 行至 412,988 行，Hosting 14,577 行，其他生产 Python 163,482 行，系统增加 17 行至 656,200 行。成本来自共用校验的类型契约与两种入口原有的成员规则。测试源码差值为 0。

Linux 定向回归通过 75 项。90 组父提交对照覆盖无 Worker、重复冻结成员、父身份换位、正常结算、C5 拒绝和 I/O 失败顺序。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 和 macOS 待验证。

### 受管 Capability 启动与失败保管

Harness Session 的现有准备失败 owner 负责创建准备目录、取得有序修订及租约、判定可用选择、把保管权交给已编译的准备对象。获取或编译中断时，原 custodian 重用已获取的前缀，沿原顺序关闭修订、租约和临时状态，保留可重试的清理。首次启动和按需加载共用此事务。Coding 提供产品选择、批准、具体编译和错误身份。

相对 `e28813772`，Coding 减少 20 行至 65,133 行，Package 17,188 行。Harness 增加 61 行至 413,049 行，Hosting 14,577 行，其他生产 Python 163,482 行，系统增加 41 行至 656,241 行。增加的代码用于表达取得选择、编译和失败保管的类型与交接合同。测试源码差值为 0。

同口径对照已同步的远端 main `d5192a624`，任务分支 Coding 净减 12,777 行，Package 净减 5,891 行，Harness 增加 9,721 行，其他生产 Python 增加 1,705 行，系统净减 1,351 行。

Linux 受管启动、归还和 Capability 回归通过 24 项。77 组父提交对照覆盖入口拒绝、无可用插件、修订部分获取、编译失败、清理中断和保管权交接，调用、错误和清理标记一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 和 macOS 待验证。

### 私有数据保留归档的身份与完整性校验

Harness Plugin Management 的同一个 POSIX 校验路径读取并核对保留归档、校验文件树，供直接查验、保留清单和到期检查调用。到期检查继续核对打开的目录与可见路径身份，并在关闭描述符后复查。POSIX 和 Windows 的保留、恢复及到期路径共用归档的安装键与备份 ID 校验。Coding 的只读入口仅派生一次归档所在路径，先核对产品安装键，再查验备份 ID，文件读取仍在离线保管范围内。

相对 `7a1519f2d`，Coding 和 Package 各减少 3 行，分别为 65,130 行和 17,185 行。Harness 增加 4 行至 413,053 行，Hosting 14,577 行，其他生产 Python 163,482 行，系统增加 1 行至 656,242 行。测试源码差值为 0。相对已同步的远端 main `d5192a624`，Coding 减少 12,780 行，Package 减少 5,894 行，系统减少 1,350 行。

Linux 上 26 项定向回归通过，覆盖备份损坏、只读阻断、CLI 保留归档到期与重放，以及 Windows 记录合同和模拟 I/O。11 组父提交对照的返回值、错误优先级及描述符关闭顺序一致。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows 和 macOS 待验证。

### 托管 Mux 命令执行、批量停止与退出

`lmux` 解析后由现有 AppHost 托管命令 owner 读取环境及默认值、准入、运行和收尾。批量停止继续先输出冻结的实例集合、读取完整确认，再在同一个 30 秒预算内执行。原有 AppHost StopBatch 负责各实例的操作和结算，命令 owner 投影结果。`lmux` 与本机 `loushang-mux` 共用原前台进程执行与退出规则。Coding 提供部署请求参数、终端 UI 和 CLI 入口。原批量停止导入路径保留。

Worker 的回执签发、历史读取和 Windows 崩溃恢复已由 Harness Package Product 与 Worker 执行。本批核对这三条入口，Coding 继续绑定具体 Product、Session 类型、历史编解码及错误。Worker 这三条路径的现有共享量纳入基线，本批未计为迁移。

相对 `3f9f0664e`，Coding 减少 131 行至 64,999 行，Package 为 17,185 行。Harness 为 413,053 行，Hosting 为 14,577 行，其他生产 Python 增加 119 行至 163,601 行，增量在 AppHost。系统净减 12 行至 656,230 行。测试源码增加 1 行，故障注入移到执行所在模块。相对远端 main `d5192a624`，Coding 累计减少 12,911 行，系统净减 1,362 行。

Linux 上 234 项既有命令回归通过，覆盖退出清理、并发准入、批量停止、只读观察和历史重放。最终版本另复验其中 21 项确认与清理用例。对照父提交的 1,080 组组合，退出状态、诊断、准入和清理顺序一致。架构回归 40 项通过。AppHost core 依赖方向、Hosted Goal 和 Method 的消费清单及 managed local 文件行数预算共 5 项失败，在隔离父提交逐项复现。Ruff、定向 mypy、包依赖和文档检查通过。职责复核采用本地架构方法 `0f9bd3f`。

### Hosted 启动准入与 AppHost 边界修复

AppHost core 恢复标准库实现的顺序清理，保留逐个尝试及原失败传播。Hosted Goal 和 Method 通过同一个既有执行适配器读取原 Work 投影，退出对私有投影模块的直接导入。既有消费清单取消对这两个导入的必需条件。

普通和托管应用共用 AppHost 应用标识、规范路径与存在性校验。托管子进程命令与两个 Coding 启动入口共用 invocation 的产品校验，托管 Session 存放位置和 Store 准入状态的运行目录隔离由同一个 AppHost 部署路径检查负责。Coding 保留原 launch 类型、产品配置和错误。420 组父提交对照覆盖无效标识、相对路径、符号链接、缺失目录和根重叠，准入及错误一致。Core 清理实现与引入跨包依赖前的语法树一致。

相对 `83af00e68`，Coding 减少 12 行至 64,987 行，Package 17,185 行。Harness 为 413,053 行，Hosting 14,577 行，其他生产 Python 增加 41 行至 163,642 行，增量在 AppHost，包含恢复原清理实现及共用部署校验。系统增加 29 行至 656,259 行。测试源码净增 4 行。相对 `d5192a624`，Coding 减少 12,923 行，系统净减 1,333 行。

45 项架构检查全部通过，包括父提交上失败的 5 项。Linux 原有回归按用例计 223 项通过，1 项跳过。扩大并行回归中 5 项超时在单独串行复验时均通过，沿用原断言及时间预算。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows 和 macOS 未执行。职责复核采用本地架构方法 `0f9bd3f`。

### 本地插件发现的命令输出

Harness CLI 已有的独立 Plugin Management 路由统一负责工作区绑定、发现模式的选项冲突检查、调用 Product 查询和写入结果。工作区绑定失败与查询失败共用既有 Harness 发现文档和格式化，保留不同错误码及退出状态。Coding 提供来源、范围和只读目录查询，原产品发现与公开兼容入口保持。

相对 `1ae0666fd`，Coding 减少 47 行至 64,940 行，其中 CLI 为 4,856 行，Package 为 17,185 行。Harness 增加 41 行至 413,094 行，Hosting 为 14,577 行，其他生产 Python 为 163,642 行，系统净减 6 行至 656,253 行。测试源码差值为 0。相对远端 main `d5192a624`，Coding 累计减少 12,970 行，系统净减 1,339 行。

65 项 Linux 回归通过，5 项按平台跳过。168 组父提交对照覆盖选项冲突、工作区拒绝、已绑定客户端失效、只读查询失败、输出失败及文本和 JSON 格式，退出状态、输出、异常和操作顺序一致。Ruff、Harness CLI 的 mypy、包依赖和文档检查通过。Coding CLI 的 44 项既有类型诊断与父提交逐项一致。原生 Windows 和 macOS 未执行。职责复核采用本地架构方法 `0f9bd3f`。

### 三类旧版接受回执直接绑定 Journal

builtin-only、disabled-only 与 removed-local 的接受和回读入口直接绑定现有 Harness Package Product Journal。六个原转发执行体及相关导入退出 Coding。三种真实调用继续用原作用域打开历史审阅并读取或写入对应回执。Journal 原有锁、首写、回放和平台分支继续承担执行。Coding 持有产品审阅策略、记录类和错误类型。旧组件和根导入路径、参数名与关键字用法保持兼容，入口对象改为已绑定的 Journal 方法。

相对 `a7fa99500`，Coding 和 Package 各净减 100 行，分别为 64,840 和 17,085 行。Harness 为 413,094 行，Hosting 14,577 行，其他生产 Python 163,642 行，系统净减 100 行至 656,153 行。测试源码差值为 0。相对远端 main `d5192a624`，Coding 累计减少 13,070 行，系统净减 1,439 行。

48 项导入和 callable pickle 检查通过，涵盖旧根路径引用及六种 pickle 协议。六个入口的参数名和关键字位置与父提交一致。两段 Harness Journal 代码在参数名对齐后与父提交的语法树一致。

Linux 定向回归通过 126 项，8 项按平台跳过，115 项未入选。覆盖切换、旧版证据、回执发布与回放。插件生命周期架构检查 13 项通过。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows 和 macOS 未执行。

当前 Package 的 188 个 Python 文件按文件含义分组。Worker 110 个文件 7,916 行，旧版围栏与切换 34 个文件 3,474 行，私有数据 29 个文件 3,313 行，其余 15 个文件 2,382 行。合计 2,942 行处于去掉文档字符串并对嵌套去重后的函数体跨度，另有 3,999 行是函数体外导入。两平台的历史保管、切换事务和私有数据执行主体已有 Harness owner。继续按真实消费者核实名义类型、装配及兼容入口，还需分别验证各平台和旧记录入口的范围。

### Linux Worker checkpoint 与 V2 历史共用发布接线

Harness Package Product 的现有 checkpoint owner 直接提供只读围栏、发布、尾部修复和回滚。Coding 的五个旧入口绑定到对应操作，沿用原参数、容量、错误和锁顺序。V2 预备、回滚、提交和退休共用既有 HistoryPublication 和 PreparationHistory 实例。只读 V2 入口复用同一套记录编解码，加载时无需引入 Coding 的事务入口。Coding 保留预备回执、错误类型和兼容导入路径。

相对 `536f56b54`，Coding 和 Package 各净减 47 行，分别为 64,793 和 17,038 行。Harness 增加 19 行至 413,113 行，Hosting 为 14,577 行，其他生产 Python 为 163,642 行，系统净减 28 行至 656,125 行。测试源码净增 12 行。相对远端 main `d5192a624`，Coding 累计减少 13,117 行，系统净减 1,467 行。

父提交对照覆盖七个入口的参数、两条历史导入路径、42 次 callable pickle 往返，以及预备错误和回执的原类名、模块、slots 与序列化身份。新进程检查确认读取 V2 历史时不加载五个 Coding 事务入口。已有三项架构检查失败可在隔离的父提交复现，本批按实际的有限类型导入调整已有消费清单。竞争 GC 的故障注入改到实际读取的 RepairJournal，沿用原断言。

Linux 上 76 项历史、GC 与兼容回归和 16 项既有架构检查通过。调用方另有 2 项非 live 回归通过。Ruff、定向 mypy、包依赖及文档检查通过。需要宿主运行时的竞争 GC 用例、原生 Windows 和 macOS 未执行。职责复核采用本地架构方法 `0f9bd3f`。

### Linux Worker 原生发布与回读共用配置

现有 Harness Package Product 发布 owner 直接执行七个历史入口的审阅、安装、修复和回读。发布配置固定绑定已有审批、证据和错误类型。CLI 和 Worker 历史读回共用默认配置，安装兼容入口沿用本模块的 Wheel 版本读取。保留拒绝顺序、锁、故障恢复和审批复核。Coding 保留具体 Product 的批准、命名和结果类型。七个兼容入口改为绑定方法，参数及旧模块路径保留。

相对 `148e656b1`，Coding 和 Package 各净减 37 行，分别为 64,756 和 17,001 行。Harness 为 413,113 行，Hosting 为 14,577 行，其他生产 Python 为 163,642 行，系统净减 37 行至 656,088 行。测试源码增加 5 行，将审批读回的故障注入接到实际绑定。相对远端 main `d5192a624`，Coding 累计减少 13,154 行，系统净减 1,504 行。

Windows 的 DTO 契约要求原入口的函数名和具体返回标注，保留这组函数。三个 Windows 运行探针的历史 Wheel 摘要差异在隔离父提交逐项复现。Plugin 管理 SDK 的迁移原型增加 125 行生产代码及多处绑定，已撤回。

368 项发布、读取、审批及 Windows 值契约测试通过。最终配置在历史和恢复路线复验 100 项，CLI 与现有架构检查通过 22 项。对照父提交验证七个入口的参数名及位置、14 个旧 pickle 入口和 42 次 callable pickle 往返。Harness 绑定入口的运行时标注使用泛型，实际回执及读取结果继续使用原 Coding 名义类型。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### Hosted Resume 首条输入的 AppHost 交接

AppHost 现有执行 Work 从 AppService 捕获原准入 subject 与提交标识，再通过现有 Session 控制锁排斥并发激活、设置修改和关闭。原 Writer 与批准仍由产品激活链校验，现有交接完成后由 AppHost 控制对象发出首条已提交输入事件。Coding 保留产品 Plan、效果结算和原激活结果类型，删除只负责构造 AppHost Work 的子类。进程观测改用真实 Work 入口，原探针的普通输入替身接收已有 images 参数，冻结轨迹保持。

相对 `ac1941d98`，Coding 减少 44 行至 64,712 行，Package 为 17,001 行。Harness 为 413,113 行，Hosting 为 14,577 行，其他生产 Python 增加 45 行至 163,687 行，增量为 AppHost 对既有控制的正式绑定和锁交接。系统生产 Python 增加 1 行至 656,089 行。测试源码增加 30 行。相对远端 main `d5192a624`，Coding 累计减少 13,198 行，系统净减 1,503 行。

本批 Coding 的 464 个跟踪 Python 文件分属 26 个子组件及根目录。折叠历史别名、计入具体的延迟导入和根 SDK 导出后有 116 条组件依赖。Composition 入度和出度均为 14，Package 为 12 和 6，CLI 为 2 和 16。根目录为 372 行，其直接依赖 3 个组件，计入 SDK 延迟出口为 9 个。

114 项执行、取消及批准探针和 29 项现有架构检查通过。Hosted 扩展回归 48 项通过、1 项跳过。最终源码复验了真实 Hosted 首条输入只提交一次。普通输入替身的参数错误在隔离父提交复现，更新替身后复用原冻结轨迹。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### 围栏 Capability 二次捕获与计划编译

独立 Capability 和带 Base 的启动共用 Harness Package Product 的二次捕获及失败释放。现有 Session 计划编译器复核选中的 Base 和 Session 作用域、来源信任修订、配置成员和资源准入，计划与调用方共用同一份 Manifest 索引。Coding 保留插件选择、工具授权、外部数据准入及产品状态路径。校验及异常优先级保持原顺序。

相对 `a7b542324`，Coding 和 Composition 各减少 32 行，分别为 64,680 和 7,718 行。Package 为 17,001 行。Harness 增加 31 行至 413,144 行，Hosting 为 14,577 行，其他生产 Python 为 163,687 行。系统生产 Python 净减 1 行至 656,088 行。测试源码无变化。职责复核采用本地架构方法 `0f9bd3f`。

相对远端 main `d5192a624`，Coding 减少 13,230 行，Package 减少 6,078 行，系统净减 1,504 行。距离 Coding 20,000 行和 Package 2,000 行分别还有 44,680 和 15,001 行。

Hosted 与 Capability Profile 回归 50 项通过、1 项跳过。外部数据 Wheel 路线 4 项通过。与父提交对照的 36 组观测核对了准入顺序、成功结果和失败清理。Catalog 架构和 PLC9b 对抗回归合计 181 项通过。6 项失败均在父提交复现，其中 3 项是 Catalog 导入清单断言，3 项是 Package GC 探针引用旧的 Coding CLI 私有入口。原生 Windows、macOS 和宿主运行时专项未执行。

### 围栏来源捕获、管理投影和 Session 绑定

现有 Harness Package Product 的 Source Catalog 从同一个产品配置取得布局解析、历史接受读取及存储标识。外部数据、依赖和 Worker Wheel 捕获共用这份围栏布局。只读 Manifest 与可写 Session 共用来源根和绑定顺序。CLI 管理投影仍先复核已存在的来源根，写入端再准备目录。首选 Wheel、历史信任、平台候选和产品名义类型仍由 Coding 提供。CLI 和普通 Session 本来就共用 Harness 的状态打开与恢复，本批没有重复计算这段迁移收益。

相对 `20d23b09a`，Coding 和 Package 各减少 15 行，分别为 64,665 和 16,986 行。Harness 增加 6 行至 413,150 行，Hosting 为 14,577 行，其他生产 Python 为 163,687 行。系统生产 Python 净减 9 行至 656,079 行。三个既有 GC 对抗用例和它们的子进程探针改用真正的 Harness 操作入口，测试源码净减 2 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 13 项定向回归通过，覆盖真实外部 Wheel、只读预览与工作区替换拒绝、首次启动、Bootstrap 中断重试、CLI 包操作和 GC 重放。Ruff、定向 mypy、包依赖和文档检查均通过。原生 Windows、macOS 和宿主运行时专项未执行。

Package 剩余 188 个 Python 文件。按文件用途分组，Worker 107 个文件 7,606 行，私有数据 30 个文件 3,454 行，旧版切换 32 个文件 3,314 行，其余 19 个文件 2,612 行。去重后函数体语句跨度占 2,847 行，函数体外的导入占 4,000 行，另外 10,139 行含记录、声明、接线和注释。字面 `__all__` 中有 283 个本地类和 201 个本地函数。其中每个入口的实际兼容责任仍需核实。只迁移函数体无法达到 2,000 行，下一批按完整消费链检查可退出的内部名义类型、绑定和导入。

### Worker 分段历史与 Windows 回放来源复核

Linux 回执、启动门和 Opt-in 使用现有 Worker 分段历史 owner 打开私有目录、验证根身份、依据 V1/V2 状态选择锁，再读取严格提交的物理历史。原有回执只读路线继续使用非持久写入范围。启动门保留目录打开错误映射，Opt-in 保留文件与锁的成对检查。三条流原有的错误类型、错误码、锁创建权限和语义解析顺序维持。

Checkpoint 的五流扩展验证由现有 Harness SnapshotHistory 持有。Windows 的源读取和持久复读在同一处复核六条语义流的类型、作用域、Store 和来源摘要。Windows 回执与 Opt-in 回放值复用现有字段契约，保持 Coding 名义类、签名、字段、slots 及 pickle 字节。职责复核采用本地架构方法 `0f9bd3f`。

相对 `cc056503a`，Coding 和 Package 各减少 5 行，分别为 64,660 和 16,981 行。Harness 减少 10 行至 413,140 行，Hosting 为 14,577 行，其他生产 Python 为 163,687 行。系统生产 Python 净减 15 行至 656,064 行。测试源码持平。

Linux 上 1,239 项历史、回执、Windows 回放及冻结兼容用例通过，另有 3 项真实 GC 拒绝、状态根替换拒绝和只读审阅回归通过。两种 Windows 回放值和父提交的字段、构造签名及各 pickle 协议字节一致。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

Package 的 Worker 分组为 107 个文件、7,601 行。其函数体语句物理跨度去重后为 868 行，函数体外导入为 1,921 行。大部分历史读写、保留、退休与恢复已直接调用现有 Harness 执行。后续按整条消费链核对内部值和接线的退出条件。现有结果距 Coding 20,000 行和 Package 2,000 行尚差 44,660 与 14,981 行。

### Continuity 首次绑定、重入和启动租约收尾

Harness 现有 Continuity 状态 owner 接管首次 Base 绑定的配置指纹和就绪发布，以及已有绑定的重入、就绪恢复和启动租约释放。安装态回落 Base 时调用同一收尾。启动失败先释放仍由启动持有的租约，再按阶段决定保留就绪状态或记录失败。Coding 提供来源准入、旧设置接线、批准规则、错误类型和安装路径。原有安装发布与恢复 owner 沿用。职责复核采用本地架构方法 `0f9bd3f`。

相对 `712c1cf27`，Coding 与 Composition 各减少 19 行，分别为 64,641 和 7,699 行。Package 为 16,981 行。Harness 增加 46 行至 413,186 行，Hosting 为 14,577 行，其他生产 Python 为 163,687 行。系统生产 Python 增加 27 行至 656,091 行，主要是共享路径的显式状态交接与类型约束。测试源码持平。相对远端 main `d5192a624`，Coding 累计减少 13,269 行，系统净减 1,501 行。

141 个不同的回归用例通过，1 项跳过。最终失败收尾复验原 30 项启动用例，Hosted 冻结交接和现有架构检查共 50 项通过。覆盖相同配置重入、冲突时保留就绪、旧设置失败、真实已安装插件重放和首次失败后显式重试。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### 普通和 Resume 启动的准入与工厂保管

普通启动与 Resume 共用现有 Harness Session 的工厂保管路径。普通启动在获取工厂前检查 Writer 的未结算激活和显式 Worker 所需的持久记录。Resume 复用同一保管入口，并在获取工厂前、构造前和发布交接前复核尝试。现有 Resume 准入同时校验 Plugin 与 Worker 父引用及最终参与者集合。Coding 声明自己的批准所需类型、错误和设置，继续选择实际使用的工厂。

相对 `74862b07e`，Coding 与 Composition 各减少 29 行，分别为 64,612 和 7,670 行。Package 为 16,981 行。Harness 增加 85 行至 413,271 行，Hosting 为 14,577 行，其他生产 Python 为 163,687 行。系统生产 Python 增加 56 行至 656,147 行，主要为统一准入补齐现有产品类型和失败顺序的约束。测试源码持平。相对远端 main `d5192a624`，Coding 累计减少 13,298 行，系统净减 1,445 行。职责复核采用本地架构方法 `0f9bd3f`。

父提交对照覆盖 768 组启动准入和 192 组工厂保管场景，Writer 拒绝顺序、异常身份、获取和失败释放轨迹一致。311 项 Linux 定向回归通过，覆盖普通和 Hosted 启动、会话 Resume、运行时发布和首次版本切换。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

Package 复核仍为 188 个文件、16,981 行。492 个函数和方法中，463 个去掉文档字符串后至多有三条顶层语句。Windows 崩溃恢复的实际入口已由现有 Package Product 执行从只读证据、进程和原生资源结算到租约修复、载荷退休与 C5 结算的整条流程。分步历史入口剩余主要成本是原方法签名、名义记录和错误 Profile。进一步评估减量需要沿现有入口核对这批兼容契约和复用收益，按已迁出的执行体与仍需保留的兼容表面分别计量。

### Worker 崩溃恢复的 C5 回执与库存复核

Worker History 从同一个保留尝试值核对回执指纹、策略指纹、所有者代次和清理合同。POSIX 恢复、Windows 恢复和 Windows C5 结算直接调用该核对。原有当前尝试、阶段、主机、启动代次及原生证据检查仍在各自的锁和写入边界内。Windows 清理审阅和 Supervisor 写后复读使用现有唯一尝试查找。正式库存由各历史来源的尝试 ID 集合投影，每个 ID 只产生一项。审阅与检查点读取直接使用现有 Windows 库存绑定，退出了 Coding 私有转接。

相对 `50bc31ec9`，Coding 和 Package 各净减 3 行，分别为 64,609 和 16,978 行。Harness 净减 5 行至 413,266 行，Hosting 为 14,577 行，其他生产 Python 为 163,687 行。系统净减 8 行至 656,139 行，测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

52 项定向用例在 Linux 通过，1 项因平台跳过。用父提交的三个判式对照 48 组吻合及不吻合场景，校验结果、字段读取顺序和短路一致。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

复核的八个 Windows 崩溃恢复模块共 354 行。CLI 生产入口直接使用整条恢复流程，分步命令保有各自的历史入口、错误及返回值类型。原生清理和退休执行已经在 Harness，不能把这些模块的总行数视为待迁移实现量。

### Hosted 与 Embedded 首条记录的版本分发和缓存复核

Harness Transcript 的原 Resume Writer 使用同一个记录编解码入口识别 V1 和 V2 意图、读取已提交输入身份、核对 Binding 与选中历史并构造首条记录。只有不带 Resume 保留标识的原生记录可以扩展已验证的历史前缀。从真实 Hosted 和 Embedded 入口进入时，版本及 Session 的拒绝顺序、原资源附加数据、固定记录 ID 及封存写入顺序保持一致。Coding 绑定原来的 wire 命名空间、名义类型和各版本读写函数，以及独立的输入摘要接线。

相对 `f5996caad`，Coding 净减 115 行至 64,494 行，其中 Session 减少 93 行、Resume 减少 22 行。Package 为 16,978 行。Harness 增加 109 行至 413,375 行，Hosting 为 14,577 行，其他生产 Python 为 163,687 行。系统净减 6 行至 656,133 行，测试源码持平。职责复核使用本地架构方法 `0f9bd3f`。

父提交对照 436 组覆盖两版意图及序列化、输入身份、错误优先级、首条记录字节和历史分类。142 项记录、Writer 与架构检查和 116 项恢复交接回归通过。最终版复验 68 项，涵盖分支在摘要计算期间被替换、运行时恢复拒绝和 Hosted 首条输入只提交一次。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Resume 历史读取与首条记录共用版本配置

Transcript 的同一个记录配置用于首条输入的 Writer 和版本化历史读取。由 Transcript 遍历完整父链、匹配 V1 与 V2 意图和 Binding、核对原生消息及保留字段，并投影已选 Session 的历史身份。V1 兼容入口直接复用相同的 V1 匹配实现，沿用原错误与选中 Session 范围。同步、异步和输入查询共用扫描过程。Coding 保留公开投影、原 wire 读写绑定与原编码的延迟查找。

相对 `bfc87600b`，Coding 减少 87 行至 64,407 行，其中 Resume 减少 56 行、Session 减少 31 行。Package 为 16,978 行。Harness 增加 120 行至 413,495 行，Hosting 为 14,577 行，其他生产 Python 为 163,687 行。系统生产 Python 增加 33 行至 656,166 行。该增量包括两版的类型、错误与入口边界。测试源码持平。职责复核使用本地架构方法 `0f9bd3f`。

1,684 组父提交对照逐项覆盖 V1 投影、版本化投影和原输入查询，共 5,052 条结果，涵盖未来版本、跨 Session、坏历史与非消息记录。公开投影的 pickle、输入记录字节和拒绝顺序一致。两组 Linux 回归分别通过 111 项与 71 项，最终布置复验 54 项，含 Hosted 和 Embedded 首条输入及 Harness 无环检查。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Session 组合证据与首次写入准入

现有 Harness Session 组合证据组件统一读取会话头和启动回执，负责首次锁定、分支复制、回执验证、正常输入准入及只读会话信息。原 Transcript Writer 持有就绪状态，在恢复发布时仍先检查已提交的输入和当前叶节点，再同步完成发布。启动回执发布继续使用原有锁，保留检查顺序及重复调用行为。Coding 绑定组合选择、历史字段、实际回执内容和产品错误。

相对 `607d5fbcb`，Coding 净减 118 行至 64,289 行，Session 与 Composition 分别减少 83 行和 35 行。Package 为 16,978 行。Harness 增加 103 行至 413,598 行，Hosting 为 14,577 行，其他生产 Python 为 163,687 行。系统净减 15 行至 656,151 行，测试源码持平。职责复核使用本地架构方法 `0f9bd3f`。

Linux 定向回归 115 项通过，覆盖并发启动、外来回执拒绝、恢复发布和 Hosted 首条输入。3,472 组原 Writer 门控对照和 400 组回执发布对照的结果、错误和调用顺序一致。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### POSIX 私有备份保留与校验

现有 Harness Package Product 的 Installation 保管组件统一派生归档目录、核对 Installation 历史并在 Product 离线锁内保留备份。备份 owner 与只读 owner 使用同一处归档校验，沿用各自的离线范围。只读入口先校验 Installation，备份 owner 先校验备份 ID。归档编解码、文件发布、损坏拒绝和清理继续使用 Plugin Management 的既有实现。Coding 保留备份类型准入、Arch 历史格式及 SDK 签名。Windows 使用同一归档目录派生，沿用原生归档与读取路径。

相对 `8bcc86d89`，Coding 和 Package 各减少 28 行，分别为 64,261 和 16,950 行。Harness 增加 47 行至 413,645 行。Hosting 为 14,577 行，其他生产 Python 为 163,687 行，系统增加 19 行至 656,170 行。增量来自共享的类型签名及两个校验入口的准入顺序和锁范围。测试源码持平。职责复核使用本地架构方法 `0f9bd3f`。

135 组父提交对照的结果、错误及离线范围进出顺序一致。Linux 私有数据回归通过 32 项，最终源码复验其中 5 项真实备份中断、重放及只读拒绝用例。另有 3 项归档库存兼容探针和 2 项架构边界检查通过。Ruff、定向 mypy、包级依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### 启动 Catalog 准入与旧版投影交接

现有 Harness Session 启动保管组件统一检查 Catalog 是否已准备，以及外部注册是否占用保留工具名。旧版入口由同一 owner 从准入、收据读取和计划编译驱动兼容结算与 Catalog 暂存，并在原边界记录准入失败。围栏入口共用准入和诊断绑定，沿用原有运行时释放顺序。Coding 决定保留工具、启用的插件、时钟与资源选择，并绑定原错误类型和诊断字段。

相对 `975759b9d`，Coding 与 Composition 各减少 34 行，分别为 64,227 和 7,601 行。Package 为 16,950 行。Harness 增加 25 行至 413,670 行，Hosting 为 14,577 行，其他生产 Python 为 163,687 行，系统净减 9 行至 656,161 行。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 34 项通过，覆盖旧版和围栏启动、保留工具冲突、准入诊断和 Catalog 刷新回滚。最终源码的拒绝用例、围栏启动及 Harness 无环检查合计 12 项通过。1,872 组父提交对照的返回、异常、诊断及清理顺序一致。Ruff、定向 mypy、包级依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Hosted Method 步骤执行与结算

现有 AppHost Session 执行组件接管定稿 Method 的整条 Work 执行，从提交前检查、在同一 Session 派发步骤，到中断、重试结算、观察未提交状态及关闭后释放 Work 引用。计划任务、记录和取消继续由原 HarnessWork 持有，每个步骤复用 AppHost 的现有提示执行。Coding 继续选择 Method 和服务配置，保留实际计划准备及原入口类型。

相对 `53bc8e46f`，Coding 和 Hosted 各减少 107 行，分别为 64,120 和 8,134 行。Package 为 16,950 行。Harness 为 413,670 行，Hosting 为 14,577 行，其他生产 Python 增加 151 行至 163,838 行，全部增量在 AppHost。系统增加 44 行至 656,205 行，包含共享控制的类型合同、状态观察及保留原接口的接线。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 Hosted Method 和冻结结算轨迹回归共 47 项通过。最终接线复验两项真实 Method 用例并通过三项既有架构检查。普通提示和 Hosted Goal 交叉回归另有 8 项通过。Ruff、定向 mypy、包级依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Hosted Goal 限时执行、结算与观察

现有 AppHost Session 执行组件接管普通和仓库 Goal 的业务任务、阶段时限、取消以及同一 Session 上的结算。AppHost 使用原 Work 投影提供完整查询与轻量进度，沿用各自的读写边界和异常结果。Goal 与 Method 的业务任务共用 Foundation 的结算等待，保留各自的取消状态。Coding 保有仓库核验和审阅、模型预算、产品脱敏、业务步骤选择和原入口。

相对 `fa2f5eee2`，Coding 和 Hosted 各减少 84 行，分别为 64,036 和 8,050 行。Package 为 16,950 行。Harness 为 413,670 行，Hosting 为 14,577 行，其他生产 Python 增加 167 行至 164,005 行，其中 AppHost 增 160 行、Foundation 增 14 行、HarnessWork 减 7 行。系统增加 83 行至 656,288 行，包含共享生命周期、查询类型和产品接线。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上普通和仓库 Goal、模型预算与轻量进度、Method 冻结结算轨迹共 104 项通过。最终源码的时限、取消、清理重试和现有架构检查共 10 项通过。Ruff、定向 mypy、包级依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### POSIX 归档过期预览与恢复确认复查

只读预览和操作员确认前复查在现有 Harness 归档组件共用备份 ID 准入、离线范围和证据读取。操作员路线仍在进入范围后复核 Product 绑定，只读路线使用原不可修复范围。恢复确认查询和过期预览共用完成记录、当前目标与确认的关联。已存在和新发布的归档统一由原验证器复查，已完成恢复的重放直接复用原目标验证。

相对 `1df747f95`，Coding 和 Package 各减少 7 行，分别为 64,029 和 16,943 行。Harness 增加 6 行至 413,676 行，Hosting 为 14,577 行，其他生产 Python 为 164,005 行。系统净减 1 行至 656,287 行。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 私有数据与 CLI 回归共 65 项通过。最终源码复验 16 项冻结轨迹及架构边界检查、3 项真实备份重放及只读拒绝。80 组父提交对照的预览结果、错误和范围进出顺序一致。Ruff、定向 mypy、包级依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Hosted Worker 未发布激活与失败回收

同一个 Harness Worker attempt owner 在取得关闭权后，统一完成未发布保管、回执读取、先恢复后启动、启动关联标识校验、状态复读及发布。失败和取消继续使用原 Harness Runtime owner 回收，失败债务按原路径重试。回执、恢复和启动方法仅在本次激活中使用，删除中间记录及其分散的调用入口。Coding 的 AppHost 工厂与显式原生 Canary 路线使用同一个激活程序，保留候选准入、产品回执政策、状态投影和原错误身份。

相对 `93c810db7`，Coding 和 Hosted 各减少 28 行，分别为 64,001 和 8,022 行。Package 保持 16,943 行。Harness 增加 27 行至 413,703 行，Hosting 为 14,577 行，其他生产 Python 为 164,005 行。系统净减 1 行至 656,286 行。现有架构断言随实现调整位置，测试源码减少 1 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 回归 86 项通过、28 项跳过，覆盖真实 Hosted Worker、显式 Canary、先恢复后启动、取消补偿与债务重试。两项既有架构检查确认 Harness 依赖无环和 Worker 恢复约束。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### CLI 与 SDK 的归档恢复请求准入

POSIX 恢复预览和执行共用 Harness Package Product 的目标解析与备份 ID 校验。Plugin Management 对 CLI 与 SDK 的同一份名义恢复计划统一校验 Installation、可选的备份 ID 及 Windows 的空目标要求。入口保有原操作员确认、产品错误和进入各自离线范围的次序。归档核验、发布、确认与重放继续使用现有平台事务。

相对 `0a0754d26`，Coding 减少 8 行至 63,993，Package 减少 9 行至 16,934，CLI 增加 1 行。Harness 增加 29 行至 413,732，Hosting 为 14,577，其他生产 Python 为 164,005，系统增加 21 行至 656,307。增量为两平台共用的类型化计划绑定和按入口选择的证据条件。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Package 的 188 个生产 Python 文件共 16,934 行，其中函数体语句物理跨度为 2,844 行，函数体外导入为 3,999 行。其余包括名义类型、记录字段、配置、签名及公开入口。即使假设全部函数体语句退出，仍有 14,090 行。继续按完整消费链核对可以退出的记录和绑定，原名义类型及历史格式依赖计入保留量。

同口径下，整个 Coding 的函数体语句跨度为 26,290 行，函数体之外还有 37,703 行。Adapters、Composition 和 Hosted 分别有 4,210、3,898 和 3,843 行函数体语句。后续大块候选需要同时核对这些目录的实际职责以及可以随整条链路退出的声明，不能把函数体跨度当作可迁移承诺。

父提交对照 1,440 组，核对结果、错误及离线保管顺序。Linux 回归 33 项通过、42 项跳过、7 项按原选择器排除。复验两条真实 POSIX 恢复及过期回放，以及 5 项 Windows 合约和 Harness 依赖无环检查。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Session 启动注册表与 Transcript 工厂复用

Catalog 检查前的注册表填充与常规 Agent 构造共用 Harness Session 的注册顺序和现有工具注册接口。Coding 决定能力插件和多代理何时需要独立注册表。已填充的工具列表由原入口消费，保持同名工具拒绝和工具禁用模式。嵌入式和 Hosted 的独占 Transcript 工厂复用原厂的生命周期绑定与编解码，各工厂单独保管自己的 Writer、待交付候选和事件循环。

相对 `df3ceb38f`，Coding 净减 5 行至 63,988，Composition 减少 2 行，Session 减少 3 行，Package 为 16,934 行。Harness 增加 4 行至 413,736，Hosting 为 14,577，其他生产 Python 为 164,005，系统净减 1 行至 656,306。测试源码持平。40 组父提交与最终源码对照的注册表身份、顺序和异常一致。职责复核采用本地架构方法 `0f9bd3f`。

启动、Transcript 所有权、Hosted 和 Resume 回归 147 项通过。最终注册表实现复验 22 项，独立的 35 项启动保管与架构检查通过。最终源码的对象检查确认独占工厂各自保管待交付 Writer，只读临时工厂仍没有独占 Writer 绑定或索引写权限。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Goal 冷读的日志与规划 Transcript

业务状态查询与原始来源查询共用 HarnessWork 的 Goal 日志打开、读取及关闭范围，并通过同一入口读取 Work 事件和校验原 run、回执及取消关联。来源查询关闭失败时仍交付原日志 owner 和读取异常，供调用方按原契约重试。仓库和 Calculator 规划冷读共用 HarnessWork Planning 的原始 Transcript 查找、只读图加载及 Model Input 重建。仓库从本次 Goal 日志选定的 Session 目录读取规划记录。Coding 保留支持的政策与上限、仓库验收、错误投影及调用方的只读权限。

相对 `9dbda0823`，Coding 减少 77 行至 63,911，Package 为 16,934 行。Harness 和 Hosting 分别为 413,736 和 14,577 行。其他生产 Python 增加 71 行至 164,076，全部位于 HarnessWork。系统生产 Python 净减 6 行至 656,300。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 冷读、历史证据和错误交接回归中，52 项通过，委托重放发现冷读对象缺少父 Session 核验所需的 Transcript header。恢复原字段后，委托重放、原审阅回执和 Calculator 冷读复验 5 项通过、1 项按选择器排除。依赖边界和无环检查 3 项通过，Ruff、定向 mypy、包级依赖和文档检查通过。变更计划选中的 `check-ai` 通过 943 项。原生 Windows、macOS 和宿主运行时专项待验证。

### 本地插件的首次切换审阅与接受回读

本地插件的实时审阅直接复用 Package Product 的原 Source 重取与库存复核。接受、只读回放及实时重核共用一份 Product 回执策略，仍用原接受事务核对当前围栏、先锁回执再锁 Desired，并原子发布。内置、禁用与移除审阅和本地 Source 消费使用同一个冻结设置投影的读取与验证入口。Coding 保留产品批准、内置成员、设置分类、证据预算及原名义记录。原 API 的调用参数、旧根模块入口和存量 callable pickle 见兼容验证。

相对 `08b9c1251`，Coding 与 Package 各减少 119 行，分别为 63,792 和 16,815。Harness 增加 94 行至 413,830，Hosting 为 14,577，其他生产 Python 为 164,076。系统生产 Python 净减 25 行至 656,275。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

6 个公开入口的参数、默认值与旧模块导入对照通过，存量 pickle 读取和新 callable 往返共 72 项通过。归一化绑定字段后，10 个接受事务方法的语法树与父提交一致。最终版 Linux 切换与回放回归 211 项通过，覆盖 CLI、已审阅本地安装、冻结快照证据及原回执发布。Ruff、定向 mypy、包级依赖与文档检查通过。架构回归 49 项通过。效果清单及 Worker 导入白名单两项失败在隔离父提交以相同输入复现，效果扫描的 173 次命中与归属一致。原生 Windows、macOS 和宿主运行时专项待验证。

### 普通、Hosted 与子代理的工作区执行范围

Harness Sandbox 统一计算工作区和主机执行范围。普通 Session 启动和子代理共用工作区目录准入与 Git 元数据根计算。Hosted 同一入口读取产品给出的附着根和私有根，有附着根时要求实际 Sandbox 执行约束。必需 Sandbox 的普通 Session 继续将上限限制在工作区内，允许主机范围的产品仍用 Hosting 提供的原生文件系统根。Coding 保留主机范围的产品授权、Hosted 根与权限选择，并沿用原过程和文件操作的权限上限求交。

相对 `6d582b60e`，Coding 减少 49 行至 63,743，Package 为 16,815。Harness 增加 50 行至 413,880，Hosting 为 14,577，其他生产 Python 为 164,076。系统生产 Python 增加 1 行至 656,276，测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 91 项通过，覆盖启动、LSP 执行绑定、Hosted 批准、子代理和权限上限。80 组父提交对照覆盖存在与缺失路径、符号链接、附着根、私有根及主机范围，配置、权限和错误一致。24 项 callable pickle 检查和两项依赖约束通过。Ruff、定向 mypy、包级依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 普通与 Resume 的借用工厂类型和工作区凭据

Package Product 按会话的显式 Worker 选择使用产品预先声明的借用工厂类型。普通 SDK 运行时和 Resume 走同一个借用入口。显式传入工厂构造器的入口继续使用传入的构造器。自有和借用工厂由同一个 Package Product 入口定位原生工厂并建立工作区凭据，普通、Hosted 和 Resume 构造都通过原启动入口使用该凭据。Coding 保留 Worker 准入、原 Factory 名义类型与工作区凭据记录。

相对 `1ce406b1b`，Coding 减少 6 行至 63,737，其中 Package 减少 3 行至 16,812。Harness 增加 14 行至 413,894，Hosting 为 14,577，其他生产 Python 为 164,076。系统生产 Python 增加 8 行至 656,284。新增行数用于把借用工厂类型绑定到应用 owner 并保留显式构造器入口。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 66 项通过，覆盖 SDK、Hosted 与 Resume 的工厂和准入。Worker 组合兼容与依赖边界合计 51 项通过。56 组父提交对照的工厂选择、工作区凭据、失败异常和原租约释放顺序一致。两平台对照使用本地可控工厂。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Hosted 与 Continuity 请求准入

Coding 和 AppHost 的 Continuity 请求共用应用身份、Mux 对应关系、owner epoch 与异步 Store 形状校验。Foreground 与 Continuity 共用 AppHost 的阶段超时规则和标识格式。Coding 继续提供显式产品激活和准入配置，AppHost 继续执行互斥的 Store 与已取得租约校验。错误标签、拒绝先后及原名义记录字段保持一致。

相对 `d0da27794`，Coding 减少 18 行至 63,719，Package 为 16,812。Harness 为 413,894，Hosting 为 14,577，其他生产 Python 增加 10 行至 164,086，增量均在 AppHost。系统生产 Python 净减 8 行至 656,276。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 44 项功能和兼容回归、12 项架构检查通过。3,240 组复合准入输入的接受结果、错误类型及消息与父提交一致，4 个原始请求类型的字段和 slots 一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Worker 普通会话与显式查询共用 Provider 组合

Harness Session 的现有 Worker 组合贯通普通会话的 Provider 选择、延迟启动请求和显式查询的图编译。候选重读、能力与消费者契约、Provider owner 和拒绝代码从同一份组合配置取得。准备后的 Provider 绑定和图编译共用 Coding 已声明的两平台回执类型。延迟启动仍在图准备阶段取得原生资源，Coding 提供两平台准入条件和名义回执类型。

相对 `17ad52b41`，Coding 和 Package 均减少 13 行，分别为 63,706 和 16,799 行。Harness 减少 1 行至 413,893，Hosting 为 14,577，其他生产 Python 为 164,086。系统生产 Python 净减 14 行至 656,262，测试源码持平。距离 Coding 20,000 行和 Package 2,000 行分别还有 43,706 与 14,799 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 102 项 Worker 组合、Provider 交接、Native CLI、Resume 和候选 Wheel 回归通过，16 项按现有选择器排除。两平台受控输入的 256 组父提交对照一致，包括四组图编译成功及组合无效时的异常、拒绝顺序和候选证据读取顺序。31 项原有架构检查通过，C50、C51、C54、C55 的四项断言在隔离父提交逐项复现。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 保留 Git 工作区命令接入 Harness CLI

Harness CLI 解析并执行 `list`、`show`、`diff`、`apply` 和 `discard`，共用交互确认并调用已有 Git Workspace Manager。Apply 仍先保留精确计划，再征求确认后应用。Coding 提供根命令入口、帮助文本、兼容错误类型和原状态目录的 Manager 工厂。

相对 `512fa9f9e`，Coding 减少 146 行至 63,560，Package 为 16,799。Harness 增加 182 行至 414,075，Hosting 为 14,577，其他生产 Python 为 164,086。系统生产 Python 增加 36 行至 656,298，增量包含独立的 CLI 实现和兼容入口所需的导入与参数交接。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 20 项既有检查通过，覆盖实际 Git 变更、CLI 路由、拒绝未批准的操作及现有 AppServer 边界。与父提交对照的 720 组用法、交互输入和失败交接的返回码、输出和调用顺序一致。Ruff、定向 mypy 和包级依赖检查通过。原生 Windows 与 macOS 待验证。

### Hosted、前台 TUI 和本地 Mux 共用启动准入

AppHost 从同一份入口实现注册启动路径、规范化目录、拒绝重叠的持久状态根并复核前台启动期限。Hosted stdio 的描述输出和实际连接采用 AppServer 的同一套 Profile 选择。Coding 保留默认应用 ID、入口帮助、显式发现和执行选择，以及已安装的 Product 构造。三个入口的参数顺序、路径错误、无终端行为和原启动期限沿用现有合同。

相对 `be84c4d8b`，Coding 减少 43 行至 63,517，Package 为 16,799。Harness 为 414,075，Hosting 为 14,577，其他生产 Python 增加 60 行至 164,146，其中 AppHost 增加 49 行，AppServer 增加 11 行。系统增加 17 行至 656,315。现有 G17 架构用例的依赖清单增加 1 行来识别共享模块。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 131 项 Hosted、Mux、协议和受管路径检查通过，另有 1 项跳过。真实子进程清理用例在最终代码上单独通过。最终架构回归 35 项通过，A0.4 的一项消费者清单断言在隔离父提交复现。161 组命令与 14 组启动期限对照一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 旧版 Product 首次围栏的快照与提交

Harness Package Product 统一协调旧版工作区的私有根准备、现有 Source projection 持有、快照成员观察与分类、快照准入、原生提交和重开。普通首启和离线 CLI 通过已有 FreshProductBootstrap 调用同一个提交入口。Coding 提供旧记录的名义类型、路径映射、Source 设置及审阅规则，原函数入口保留。实质变更是把持有 Source 和快照贯穿准入与提交的顺序集中在同一个 owner，删除原先在 Source projection 上的切换编排及 Coding 的每次调用回调绑定。原生快照和围栏事务复用既有 Resources owner。

相对 `d591c49de`，Coding 与 Package 各减少 36 行，分别为 63,481 与 16,763。Harness 增加 50 行至 414,125。Hosting 为 14,577，其他生产 Python 为 164,146，系统增加 14 行至 656,329。增量包含统一 owner 的类型与配置，以及保留旧公开函数签名与序列化路径所需的适配。测试源码持平。距离 Coding 20,000 行和 Package 2,000 行分别还有 43,481 与 14,763 行。职责复核采用本地架构方法 `0f9bd3f`。

最终代码的 Linux 快照与入口回归通过 22 项，42 项平台用例跳过，7 项按现有选择器排除。旧回执、Windows 目录保管兼容探针及插件架构组合通过 215 项。3 项既有架构断言失败均在隔离父提交复现，两个扫描清单与父提交一致。8 个公开导出的签名、类型注解、旧路径身份和 pickle 字节对照一致，7 组无效调用的异常对照一致。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时待验证。

本批后的 Package 源码中，函数体的物理跨度去重后为 2,755 行，其中 898 行在 Worker 文件。其余 14,008 行包含旧入口、名义记录、声明、配置和导入。后续按记录和调用链确认哪些完整模块可以退出 Coding，优先核对 Worker 的历史记录、编解码和实际入口，逐项确认兼容范围。

### Worker 历史记录共用编解码绑定

POSIX V2 的五条语义流、历史切换、准备、删除和无效果证明记录，以及 Windows 的语义基线、检查点、启动意图和阶段审阅，共有 24 个具体记录通过 Harness Worker History 在 dataclass 构造后绑定编解码。删除 Coding 的独立 schema 绑定语句。POSIX 的七处记录序列编解码与 Windows 复用同一个 RecordField 构造。Windows 启动意图按已有的记录类型选择解析器。原记录名义类型、字段、slots、模块路径、摘要、错误规则和事务 owner 保留。

相对 `41ea3d970`，Coding 和 Package 各减少 13 行，分别为 63,468 与 16,750。Harness 减少 17 行至 414,108。Hosting 和其他生产 Python 分别为 14,577 与 164,146。系统净减 30 行至 656,299，测试源码持平。距离 Coding 和 Package 行数目标分别还有 43,468 与 14,750 行。

最终代码在 Linux 通过 1,170 项 Worker 历史、发布、重放与原始 wire 和 pickle 探针，另有 8 项旧工作区启动及回退用例通过。Ruff、定向 mypy、包依赖和文档检查通过。Windows 测试覆盖记录和受控输入，原生 Windows、macOS 和宿主运行时路线待验证。

### Session 工作区执行绑定

普通、Hosted 和委派 Session 从同一个 Harness Session 入口读取 Sandbox 设置、选择工作区范围并收紧执行上限。该入口继续使用现有 Sandbox、授权和 Workspace Provider，统一为文件、命令和进程绑定同一份实时权限。Coding 通过既有类型和函数声明主机范围准入、批准、策略和 Provider 身份，原私有 workspace_bootstrap 模块的编排退出。Hosted 根目录的实时读取与委派上限仍在原顺序生效。

相对 `2d06bad97`，Coding 减少 86 行至 63,382，Package 持平于 16,750。Harness 增加 60 行至 414,168，Hosting 和其他生产 Python 分别为 14,577 与 164,146，系统净减 26 行至 656,273。测试净减 1 行，故障注入改接实际构造入口。工作区执行职责复核采用本地架构方法 `0f9bd3f`。距离 Coding 和 Package 的行数目标分别还有 43,382 与 14,750 行。

Linux 上普通启动、权限降级、委派、Sandbox 和唯一 Workspace Provider 的 93 项检查通过，Hosted 及 AppHost 工作区的 11 项回归通过。32 组父提交对照覆盖本地、委派和有根或无根的 Hosted workspace，确认上限、Provider 身份、调用顺序及失败结果一致。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 和宿主运行时路线待验证。

### Product 批准目录和已选 Base 投影

Harness Resources 统一准备普通启动、Resume 父引用重开和首输入使用的批准目录。POSIX 复用私有目录链创建并拒绝已存在的非私有叶节点。Windows 复用原有 ACL、句柄和发布重试，Coding 继续声明兼容子目录、容量及错误标签。外部数据扩展与能力插件组合还共用同一份 Base 证据投影，沿用原有产品信任类别。

相对 `1b562883d`，Coding 减少 32 行至 63,350，其中 Package 维持 16,750 行。Harness 增加 29 行至 414,197。Hosting 和其他生产 Python 分别维持 14,577 和 164,146。系统净减 3 行至 656,270，测试净增 1 行，用于把现有冻结轨迹探针接到共用平台入口。距离 Coding 与 Package 的行数目标分别还有 43,350 与 14,750 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上批准目录、Resume 父引用、Capability 和 Base 启动回归通过 96 项，外部数据与跨运行时重开通过 45 项。6 组真实 POSIX 父提交对照包含重复打开、拒绝已有公开目录及其权限保持。Windows 的既有 ACL 和失败重试冻结轨迹一致。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 本地 Plugin 管理客户端复用 Desired State 执行

Harness Plugin Management 接管 SDK 和 TUI 客户端共用的范围查询、预期修订提交、原调用者恢复、操作结果读取及投影。四个入口直接调用已有查询与 Desired State 命令 owner。Coding 保留 SDK 名义类、记录字段、工作区和围栏复核、产品错误，以及 SDK 与 TUI 各自的 actor 和 policy revision。CLI 和 RPC 继续使用原来的状态 owner 与各自的入口。

相对 `9a61f04a5`，Coding 减少 57 行至 63,293，Package 维持 16,750 行。Harness 增加 81 行至 414,278，Hosting 和其他生产 Python 分别为 14,577 与 164,146，系统增加 24 行至 656,294。增量是通用查询范围及产品 owner 的类型绑定。测试源码持平。距离 Coding 和 Package 目标分别还有 43,293 与 14,750 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 SDK、TUI、CLI 和 RPC 的 17 项定向回归通过，覆盖工作区替换、无围栏拒绝、原调用者恢复和修订校验。96 组父提交对照的返回值、错误及调用顺序一致。SDK 类的签名、字段、slots 和两种 pickle 协议字节一致。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 只读 Plugin 预览和本地发现共用设置读取

Harness Plugin Management 接管只读设置捕获。当前预览、CLI 的组合推断、支持证据重新校验和本地发现使用同一个读取器。它复用 Config 的有界读取和 Agent 编解码，按 global、project 顺序应用字段，只将禁用 Skill 投影计入原摘要。Coding 提供路径、容量、摘要域及既有围栏和产品准入。普通 Config 写入调用保持原来的事务路径。

相对 `607797877`，Coding 减少 60 行至 63,233，Package 持平于 16,750。Harness 增加 51 行至 414,329，Hosting 和其他生产 Python 分别为 14,577 和 164,146，系统净减 9 行至 656,285。测试源码持平。距离 Coding 和 Package 行数目标分别还有 43,233 和 14,750 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 58 项定向回归通过，覆盖当前预览、组合推断、本地发现、工作区围栏和 FIFO 拒绝。100 组双层设置对照的值、异常及文件状态与父提交一致。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 旧本地资源的首次围栏准入与重开

Harness Package Product 的现有数据快照准入统一控制首次围栏前的成员和来源校验、已接受记录的冻结证据复查，以及首次接受所需的原始来源复查。离线审阅和接受重放沿原入口使用这一个 owner。它复用原安装清单、删除证明和受管快照读权限。Coding 提供历史成员映射、允许的资源种类和对应拒绝码，保留公开函数及名义类型。

普通会话在未围栏且存在旧状态时进入兼容存储。当前 macOS 等非 Linux POSIX 平台也通过兼容存储启动未围栏工作区。离线首次迁移仍需审阅和显式接受。退役需要先交付可恢复的存量升级和对应的原生会话入口。

兼容 Wheel 入口在 Harness Resources 保有验证句柄和临时目录时构造原名义结果。这样恢复了 `a22566700` 将构造移到清理之后所改变的失败顺序，也省去公开入口中间的 Wheel 记录转换。

相对 `8dbda1a8e`，Coding 与 Package 均减少 30 行，分别为 63,203 和 16,720。Harness 增加 58 行至 414,387，Hosting 和其他生产 Python 分别为 14,577 与 164,146，系统增加 28 行至 656,313。增量用于统一准入与重开诊断，并恢复 Wheel 构造保管。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

准入收敛完成后通过 13 项 Linux 复验，覆盖首次围栏前后的资源类型拒绝、旧工作区兼容启动和新工作区首次启动。285 组父提交对照覆盖三个准入时点，调用顺序、异常、拒绝码和异常原因链一致，四个公开函数签名一致。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

较大回归的首轮通过 159 项，9 项旧 Wheel 固定轨迹失败在父提交逐项复现。修复后的最终代码通过 37 项复验，涵盖全部旧 Wheel 固定轨迹、首次准入和真实接受重放。Manifest 唯一解析器断言通过。Package 边界保管清单的既有断言仍报差异，其 130 项调用计数和保管位置与隔离读取的父提交源码一致。

### Package 快照复制和目录描述符遍历去重

Harness Resources 的快照证据模块统一 POSIX 与 Windows 的文件复制、长度与摘要复核，以及子目录先于父目录的刷盘顺序。两平台继续执行自身的文件准入、权限设置、ACL 和刷新。快照、物化与制品获取的五处目录描述符遍历共用原文件消耗组件。快照解析复用 JSON 重复键处理，各入口继续采用原编码与错误合同。Package 边界清单同步到已生效的保管位置。

相对 `962c421a8`，Harness 减少 36 行至 414,351，系统生产 Python 减少 36 行至 656,277。Coding 63,203 行，Package 16,720 行，Hosting 14,577 行，其他生产 Python 164,146 行。现有约束测试清单减少 5 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 回归通过 91 项，35 项用例跳过，两项架构断言通过，包括此前失败的 Package 边界保管清单。两平台受控输入的 48 组父提交对照覆盖描述符顺序、字节校验和异常原因链。Ruff、定向 mypy、包依赖和文档检查通过。变更计划选中的 AI 离线检查通过 943 项，覆盖率 90.44%。Windows 原生、macOS 和宿主运行时专项待验证。

本批复核了 Package 的 188 个源码文件。按文件名归组为 Worker 7,798 行、私有数据 3,269 行、`legacy_` 2,812 行和其余 2,841 行。按 AST 去重统计，函数体跨度合计 3,217 行，其余源码有 13,503 行。即使全部函数体退出，也仍比 Package 2,000 行目标多 11,503 行。余量需要逐条审查完整接口、兼容记录与产品配置的消费者和保留契约。

### Worker 回执准备与 Capability 准入

Harness Package Product 通过回执 owner 在原生准备时取得已定型的工厂组合。Linux 继续使用已有的启动门和原生清理证明。Windows 继续使用原启动意图、Provisioning 和恢复父引用。两条路线使用原 C5、Supervisor 和资源保管。Coding 声明具体 Journal、错误及策略，去掉导入时对两个回执类的九项赋值。operator query 直接取得回执入口。精确回执类型和 Capability 输入校验由已有的 Capability owner 执行，沿用 Provider 已声明的回执类型集合。

相对 `e0d537b71`，Coding 与 Package 各减少 14 行，分别为 63,189 和 16,706。Harness 增加 27 行至 414,378，Hosting 和其他生产 Python 分别是 14,577 和 164,146，系统增加 13 行至 656,290。增量用于明确两平台工厂的类型与归属。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上的回执、普通 Session 组合与两平台受控启动验证通过 281 项，28 项跳过，1 项按现有选择器排除。真实 CLI 与已安装候选通过 7 项非宿主回归，8 项按现有选择器排除。三个架构断言通过。两个独立进程分别从 Linux 和 Windows 回执模块冷启动，验证原生准备工厂的延迟绑定及原操作入参。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 启动锁文件与默认模型诊断

Harness Session 在托管插件恢复之前记录已有 Package 锁文件诊断，后续准备失败只补充该次操作新产生的诊断。未进入托管插件准备的普通路线由标准启动检查读取。默认模型回退继续使用原诊断编码、Session 标识及原因，标准装配直接调用已有记录函数。Coding 各入口共用这条机制。

相对 `ecbe39c87`，Coding 减少 23 行至 63,166，Package 保持 16,706，Harness 增加 13 行至 414,391，系统减少 10 行至 656,280。Hosting 和其他生产 Python 分别为 14,577 和 164,146。测试增加一行，验证损坏锁文件在托管启动失败时只记录一次。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上通过 132 项普通启动、恢复、Hosted 启动和 Harness 装配回归，以及一项 Hosted 构造失败后的清理回归和一项装配依赖边界断言。Ruff、定向 mypy、包依赖图和文档检查通过。未执行原生 Windows、macOS 和宿主运行时专项。

### POSIX 与 Windows 私有备份库存名称筛选

Harness Plugin Management 统一私有备份库存的排序、允许的墓碑和归档摘要校验。名称在逐条读取前校验，已排序的较早归档仍先完成原回执和文件校验。POSIX 沿用归档编解码声明的暂存后缀，Windows 沿用拒绝重复成员及墓碑冲突的规则。Coding 两个平台的库存入口共用此机制，保留归档目录、产品记录及保留状态的摘要域。

相对 `a7999ede7`，Coding 和 Package 各减少 12 行，分别为 63,154 与 16,694。Harness 增加 11 行至 414,402，Hosting 和其他生产 Python 分别为 14,577 与 164,146，系统净减 1 行至 656,279。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

备份、CLI 和冻结轨迹回归通过 72 项。最终名称筛选复验通过 4 项。18,660 组输入对照的顺序、归档读取和异常结果一致。

### 只读设置读取去环

库存回归同时发现 `a7999ede7` 已有的 Harness Config、Sandbox、Worker 和 Plugin Management 依赖环。对照两处变更文件的所有对外依赖与父提交一致。现有 Config Agent 持有只读预览设置解析，Plugin Management 仅向产品装配取得能力设置、禁用 Skill 及其版本。原有文件范围、全局和项目顺序、容量、拒绝条件及摘要保持一致。

修复依赖环增加 9 行 Harness 生产 Python。两个改动合计 Coding 减 12、Harness 增 20、系统增 8 行。最终 Harness 为 414,411 行，系统为 656,288 行。

去环、预览和本地发现回归通过 61 项、跳过 5 项。Ruff、定向 mypy、包依赖图和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### CLI 提前打开终端界面的准入

Harness CLI 统一探测 Product 参数、抑制预检诊断、检查终端界面准入并解析工作区。普通自动 TUI 和提前打开界面共用同一套模式与输入判定。冷入口和直接调用的普通 CLI 都使用该流程。Coding 保留原参数语法、旧选项处理、提前打开界面的产品接线以及空参数和 `--tui` 的冷启动快路径。

相对 `0c5465a0a`，Coding 和 CLI 各减少 44 行，分别为 63,110 和 4,632。Package 为 16,694。Harness 增加 54 行至 414,465，Hosting 和其他生产 Python 分别为 14,577 和 164,146，系统增加 10 行至 656,298。增量主要用于共享工作区解析的类型和 CLI 冷入口兼容。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 冷启动、首帧和收尾、AppHost 派发以及 Harness CLI 与架构边界通过 150 项。最终源码的 CLI 恢复与终端交接复验通过 10 项。7 组直接调用验证工作区及静默预检，200,160 组启动条件与父提交一致。Ruff、包依赖图、文档及变更的两个启动模块的 mypy 检查通过。CLI 应用的 44 项既有 mypy 诊断与父提交一致。原生 Windows、macOS 与宿主运行时专项待验证。

### Resume epoch 交接和分离历史输入确认

Hosted 与 Embedded 使用同一个 Harness Package Product epoch 选择入口，在释放原选择锁后复核各自的调用方，并在通过后继续 Writer 准入。已有独立观察入口沿用原调用次序。已授权的 Hosted 分离历史查询由 Harness Transcript 读取完整的已提交记录并在无记录时比对原输入身份。损坏的历史返回未知，保留身份的冲突也只在无提交观察时使用。Coding 持有通道身份、批准检查、历史读取入口及公开结果类型。

相对 `8ac394cfa`，Coding 减少 13 行至 63,097，其中 Hosted 减少 12 行、Runtime 减少 1 行。Package 保持 16,694 行。Harness 增加 41 行至 414,506，Hosting 与其他生产 Python 分别为 14,577 与 164,146，系统增加 28 行至 656,326。增量包括独立观察与激活回调的退出边界，以及兼容查询类型的输入接口。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

父提交对照的 60 组分离历史查询结果和 20 组 epoch 选择结果、错误与锁范围顺序一致。 Linux 的 Hosted 和 Embedded 首条输入、提交身份查询、epoch 失败及依赖无环回归通过 90 项。Ruff、定向 mypy、包依赖图和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 仓库 Goal 的接受清单与候选验证

本地与 Hosted 仓库任务共用清单摘要读取、接受标记和单链接常规文件规则。原有本地入口从同一份已核对摘要的字节解析清单，后续复核仍检查受保护输入。Hosted 继续执行成员路径、物理文件身份及冻结字节检查。独立验证器的验证前后摘要使用同一个候选库存实现，既有任务继续使用其已冻结的验证器。

相对 `5757e182b`，Coding 和系统生产 Python 各增加 3 行，分别为 63,100 和 656,329。Package 16,694 行，Harness 414,506 行，Hosting 14,577 行，其他生产 Python 164,146 行。新增 17 行测试覆盖构造期间清单内容变化。清单校验修复计入正确性收益。

Linux 的本地和 Hosted 仓库任务、验证与审阅回归通过 38 项，最终源码复验通过 4 项。清单内容变化的相同输入在父提交下采用后读配置，当前源码使用初次摘要匹配的配置。Ruff、定向 mypy、包依赖图和文档检查通过。原生 Windows、macOS 以及宿主运行时专项待验证。

### Windows 私有回执和旧版 Package 退出条件

Harness Resources 的现有回执读写所有者统一比对原生描述符读前、读后与目录可见成员的设备、文件身份、链接数、长度和修改时间。受保护回执沿用原 ACL、数据流和属性检查。只读 Desired 日志保留既有文件层检查范围。Coding 去除三个私有别名，确认测试改为直接使用同一回执对象。

旧版 Package 仍承担未迁移工作区的启动，以及离线审阅、回执读取和首次接受重放。名为 `legacy_windows_receipt` 的模块也配置新版 Worker、备份、删除和恢复依赖的 Windows 回执。该模块的退出取决于这些调用方是否接入同等回执配置。停用整个旧版启动还须先验证未经迁移的配置与存量工作区有可恢复的升级路线。

相对 `086fed626`，Coding 和 Package 净减 3 行至 63,097 和 16,691，Harness 净减 16 行至 414,490。Hosting 14,577 行，其他生产 Python 164,146 行，系统净减 19 行至 656,310。测试改接原执行者后增加 2 行。Package 的 30 个 `legacy_*.py` 文件共 2,809 行，其余 13,882 行。按 AST 去重计算，全部 188 个 Package 文件有 2,716 行函数体语句跨度，另有 4,013 行函数体外导入。达到 Package 2,000 行需要按完整消费链核对并收敛内部记录、装配和入口。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归通过 224 项，覆盖冻结回执、确认、备份到期、恢复和删除日志，以及 Worker 启动意图与历史。旧版安装库存、禁用审阅和 Product 策略重开另有 41 项通过。10 组读后或可见成员的单字段变化对照与父提交的拒绝、调用顺序和描述符释放一致。Ruff、定向 mypy、包依赖图及文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### 两平台 Worker 回执关联与单条回读

Harness Package Product 回执所有者统一核对 Product、Runtime、Session 与安装范围，并绑定已选 Transcript 的发现证据。POSIX 在原来的位置打开 opt-in Journal，Windows 沿用原生类型检查、Runtime 和清单复核顺序。已附着与分离的 Session 继续建立不同的发现证据。两个 Coding 单条历史回读入口直接使用各自已有的回执方法，记录、存储、参数和模块导入路径沿用原契约。入口对象改为已绑定类方法。

相对 `f008b3489`，Coding 和 Package 各减少 12 行，分别为 63,085 和 16,679。Harness 增加 7 行至 414,497。Hosting 14,577 行，其他生产 Python 164,146 行，系统净减 5 行至 656,305。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 回执签发、故障顺序、历史重读和检查点回归通过 209 项。真实 Linux Product 事务、操作员查询和 Harness 依赖边界各通过一项。28 组父提交对照覆盖两平台工厂的选取、发现证据参数及失败次序。两个回读入口的参数形状一致，新旧两种 pickle 协议都能重开。Ruff、定向 mypy、包依赖图和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### Goal Work 证据发布与回放

普通、委派和审阅报告共用 HarnessWork 的 Goal 制品发布入口。现有证据编解码器负责 Session、步骤和角色校验以及 Work 事件发布，验证结果也复用该方法。Coding 的制品路径、写后读回、审阅决定及输入身份要求继续由原产品入口提供。仓库审阅使用同一次已验证读取返回的 Work 记录生成证据引用。仓库验证结果和委派证据各复用原有投影，减少重复筛选与回放。

相对 `f3ab2f288`，Coding 减少 30 行至 63,055，Package 为 16,679 行。Harness 为 414,497 行，Hosting 为 14,577 行。其他生产 Python 在 HarnessWork 增加 28 行至 164,174，系统净减 2 行至 656,303。测试源码行数持平。距离 Coding 的 20,000 行目标还差 43,055 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 80 项冻结报告与回放、35 项 Work 执行与证据写入、55 项 HarnessWork 与 Harness 依赖边界测试通过。本地与 Hosted 的仓库和交互 Goal 另有 25 项实际入口回归通过，覆盖委派、独立验证、审阅和冷回放。16 组父提交对照的制品字节、元数据、证据事实、异常和写入顺序一致。Ruff、定向 mypy、包依赖图、文档检查及 `make check-ai` 通过。原生 Windows、macOS 与宿主运行时专项待验证。

### Session 启动工具注册表准备

本次复核确认，单 Session 工厂转移和应用内工厂借用由 Harness Package Product 持有，Resume 未发布候选的回收由 Harness Session 持有。Coding 启动与 Harness 普通构造现在共用启动工具注册表的创建、登记及隔离逻辑。Coding 决定 Capability 或委派注册需要隔离的时机，继续在 Catalog 准入前准备工具。普通构造仍先检查工具允许范围。

相对 `59c5032a5`，Coding 减少 3 行至 63,052，Harness 增加 6 行至 414,503，系统增加 3 行至 656,306。Package 为 16,679 行，Hosting 为 14,577 行，其他生产 Python 为 164,174 行。测试源码持平。64 组父版本轨迹对照核对了注册表身份、登记次序、失败和后续工具输入。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 205 项 Harness 构造、Coding 启动、Hosted、Resume、LSP 启动和内置插件兼容回归通过。Ruff、定向 mypy、包依赖图及文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### 20,000 行目标下的 Package 与启动链复核

以 `26870f42d` 为准，Coding 462 份生产 Python 共 63,052 行，涉及 27 个组件及 114 条跨组件依赖。按 AST 对每份文件中的函数体语句跨度去重，排除首个文档字符串，函数体语句覆盖 25,237 行，函数体外有 37,815 行，其中导入占 10,465 行。这组数字用于估算调整范围，包含现有共享调用与产品逻辑。达到 20,000 行需同时退出整套冗余的入口、记录及装配，删除所有函数体语句的理论情形仍超过目标 17,815 行。

| Package 范围 | 文件 | 物理行 | 函数体语句覆盖行 | 函数体外导入行 |
| --- | ---: | ---: | ---: | ---: |
| `product_worker_*.py` | 106 | 7,552 | 854 | 1,968 |
| `legacy_*.py` | 30 | 2,809 | 547 | 584 |
| 其余 `package` | 52 | 6,318 | 1,265 | 1,461 |
| 合计 | 188 | 16,679 | 2,666 | 4,013 |

复核的调用点包括 Linux Worker 保留审阅和已注册尝试恢复、Windows 恢复库存、两平台私有备份保留、Product 修复、旧版安装清单和已接受的本地插件安装重放。它们的实际执行已分别接入 Harness `_linux_worker_history`、`_linux_worker_recovery`、`WindowsProductWorkerHistoryJournals`、`_backup_topology`、`_application_runtime`、`_legacy_inventory` 及现有旧版安装重放。Package 仍定义兼容记录、错误、Product 策略和依赖接线。哪批接线和公开记录可退出，取决于真实消费者、历史 wire 和 pickle，以及存量工作区切换合同。旧版入口目前仍有运行消费者，Windows 回执配置也被新版 Worker、备份和恢复共用。

下一批以可退出的整条入口和记录为验收单位，优先复核跨包的 SDK、CLI 与 Hosted 装配重复，再将可共用的执行接入原 owner。较集中的审查面为 `adapters`、`composition` 和 `hosted`，三者合计覆盖 11,584 行函数体语句。Package 同期核对可退役的兼容入口及其存量消费者，延续现有升级和回执保护。没有验证的退役清单暂不计入目标收益。职责复核采用本地架构方法 `0f9bd3f`。

### Hosted Goal 的限次推进与完成证据

Hosted 计算器 Goal 的限次命令循环接入 AppHost 既有的 `_HostedGoalInvocation`，由同一个执行所有者执行推进、暂停边界与最终结果分类。计算器和仓库 Goal 共用 Work 记录可用性、完成证据和结果投影。仓库 Goal 保留任务改动复核、验证和审阅阶段的选择与提交。各分支继续在原时点复核 Work 记录、完成证据和取消状态。原 Session、Work 写入和截止时间所有者沿用已有实现。

相对 `761d97934`，Coding 减少 53 行至 62,999，Package 为 16,679 行。Harness 为 414,503 行，Hosting 为 14,577 行，AppHost 增加 61 行，其他生产 Python 共 164,235 行，系统增加 8 行至 656,314。测试源码行数持平。距 Coding 的 20,000 行目标还有 42,999 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 Hosted Goal、仓库审阅和 AppHost 会话集成回归通过 98 项、跳过 1 项。最终源码另复验 12 项，覆盖推进、记录失败和截止时间。Ruff、定向 mypy、包依赖图与文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### Resume 首次输入的 RuntimeBinding 构造

Embedded 与 Hosted 原有的首次输入事务均从当前 Writer 的 Harness Transcript 编解码器构造 RuntimeBinding。该编解码器同时持有 V1／V2 类型、已持久化消息摘要和对应的历史读取校验。Coding 提供已核对的 Plan 比较事实、准入检查和原资源配置。原 Writer 仍在输入暂存后以同一消息创建 Binding，沿用提交、输入身份通知、发布和不确定提交的回读顺序。

相对 `4dac25248`，Coding 减少 25 行至 62,974，Package 为 16,679 行。Harness 增加 51 行至 414,554，Hosting 为 14,577 行，其他生产 Python 为 164,235 行，系统增加 26 行至 656,340。测试源码行数持平。36 组父版本对照覆盖 V1／V2 名义类型、持久化元数据字节及无效载荷的错误。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 Hosted 和 Resume 历史记录回归 126 项通过，Embedded、Writer 提交与失败清理一组 145 项通过。一次 `host-bind-fail` 冻结探针与快照不符，在生产源码全部还原为父提交后独立复验得到同样的失败。Ruff、定向 mypy、包依赖图和文档检查通过。原生 Windows、macOS 以及宿主运行时专项待验证。

### Resume 候选交接失败的原 owner 清理

Resume 的候选交接明确传入 Session。清理沿用该角色，在原 Session 上完成释放，必要时交给已附着的构造清理所有者。失败债务保留原对象与这个角色供重试。仅取得 Writer 时由原 Writer 释放运行时，延用已有失败和围栏处理。此批修复上一批复验时已存在的 `host-bind-fail` 冻结探针差异。

相对 `1bf85259e`，Harness 增加 6 行至 414,560。Coding 为 62,974 行，Package 为 16,679 行，Hosting 为 14,577 行，其他生产 Python 为 164,235 行，系统增加 6 行至 656,346。测试源码行数持平。

Linux 上清理冻结探针、真实 Writer 续接、V1／V2 及 Plugin 父事务回归通过 92 项。另以原对象注入一次释放失败，核对 Session 与 Writer 分别重试原动作。Ruff、定向 mypy、包依赖图和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 插件 Desired State 的 SDK、TUI 与 RPC 执行入口

SDK、TUI 和 RPC 共用 Harness Plugin Management 的提交、查询与重放路径。RPC 直接使用有类型的重放与查询结果，SDK 和 TUI 沿用字典投影及原校验顺序。各入口继续从同一个 Coding 围栏 Product 打开端口，保留各自的操作员身份和策略修订号。36 组父版本对照覆盖有效／无效请求、端口拒绝、身份错误与下游调用次序。

相对 `f5a5b276f`，Coding 减少 16 行至 62,958，其中 Plugin Manager 为 2,200 行。Harness 增加 17 行至 414,577，Hosting 为 14,577 行，其他生产 Python 为 164,235 行，系统增加 1 行至 656,347。Package 为 16,679 行。测试源码行数持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 Harness 与 CLI／TUI 回归 58 项通过、跳过 5 项，围栏 Product 与跨入口回归另有 15 项通过。最终源码复验 RPC 提交、重放与四入口互操作共 3 项通过，RPC 字段、slots 和公开方法签名与父提交一致。Ruff、定向 mypy、包依赖图和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 插件预览与操作解释绑定到同一工作区检查

SDK 和 RPC 的预览及操作解释入口共用 Harness Workspace 的目录绑定，沿用原有的绑定前检查、目录解析和成功返回前复核。CLI 预览直接使用已通过检查的查询对象所持有的布局来生成请求作用域，退出此前独立解析布局的步骤。预览与解释沿用原 Product 查询 owner 和原只读端口。

相对 `72d398186`，Coding 减少 13 行至 62,945，其中 Plugin Manager 减少 11 行至 2,189。Harness 增加 10 行至 414,587，Hosting 为 14,577 行，其他生产 Python 为 164,235 行，系统净减 3 行至 656,344。已有测试新增 5 行，用于核对 CLI 请求取自已绑定查询对象的作用域。Package 为 16,679 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 回归合计 117 项通过、跳过 5 项。并行回归中 FIFO 拒绝用例的子进程超时，按原 20 秒限制独立复验通过。24 组父版本对照核对工作区守卫、解析、布局结果和拒绝次序。Ruff、包依赖图与文档检查通过。全文件定向 mypy 的 44 项 CLI 诊断与父提交一致。原生 Windows、macOS 与宿主运行时专项待验证。

### Hosted 前台会话租约取得与发布

AppHost 在同一个租约边界内处理创建或恢复、绑定校验、会话交接与失败清理。若绑定已有执行 owner，只释放本次取得的租约。交接期间失败时，按原次序收尾租约与会话；清理完成后才重置固定工作的尝试状态。Coding 保留工作区准入、固定工作新鲜性判断、执行占用判定和 Goal／Method／普通执行选择。

相对 `96a46a199`，Coding 减少 11 行至 62,934，Hosted 为 7,920 行。Package 为 16,679 行，Harness 为 414,587 行，Hosting 为 14,577 行。AppHost 减少 4 行，其他生产 Python 共 164,231 行，系统净减 15 行至 656,329。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 103 项通过，覆盖实际创建、恢复、Goal／Method、二次绑定拒绝、关闭重试与 Continuity。Ruff、定向 mypy、包依赖图及文档检查通过。测试源码行数持平。原生 Windows、macOS 与宿主运行时专项待验证。

### 启动阶段共用 Workspace Provider 的绑定交接

独立 Capability 和 base＋Capability 组合经同一个 Harness 准备对象校验 Workspace Provider 与 Tool 模式，重查选中版本，绑定 Provider，再构造发布结果。组合结果和基础资源会话都在标记移交前构造，任一处失败仍由原准备对象清理。Coding 保留激活批准、工具 owner、基础插件与组合结果的具体类型。

相对 `1bc10edde`，Coding 减少 31 行至 62,903，Composition 为 7,405 行，Package 为 16,679 行。Harness 增加 30 行至 414,617，Hosting 为 14,577，其他生产 Python 为 164,231，系统净减 1 行至 656,328。测试源码行数持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 7 项通过，覆盖已安装 Capability 与外部 Skill 的围栏 Catalog、发布失败回滚、提前释放租约与临时目录，以及 Provider 证明校验。Ruff、定向 mypy、包依赖图及文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### POSIX 私有数据恢复共用 Installation 保管

Harness Package Product 统一执行恢复目标解析、备份 ID 校验、提交计划的绑定校验和事务交接。只读 SDK 与离线恢复 owner 的预览共用目标解析，分别持有原来的只读和离线保管权限。CLI 与 SDK 的执行继续使用原生离线 Product 锁。Coding 保留 Arch 目标与具体记录、操作员提交规则和准备私有目录的产品接线。Windows 入口未改动。

相对 `b06706c7c`，Coding 和 Package 均减少 19 行，分别为 62,884 和 16,660。Harness 增加 38 行至 414,655，Hosting 为 14,577，其他生产 Python 为 164,231，系统增加 19 行至 656,347。增加的行数用于共享的参数类型和锁内交接。测试源码行数持平。

最终版本已通过两种真实归档回放场景，覆盖篡改拒绝、中断恢复、已存在数据的幂等重放与恢复确认。Ruff、定向 mypy、包依赖图及文档检查通过。CLI 全套回归仍在运行。

### POSIX Worker 回执会话绑定与历史读取

Harness Package Product 的原回执 authority 在生产入口打开 Product 自有的已安装原生读取器，再关联选中的 Worker、会话及 Opt-in。可注入读取器的内部入口和生产入口各自保留。回执全集与 V2 保留记录通过同一个历史绑定读取，Coding 提供原生读取器、记录类型和兼容导入名。

相对 `95e702319`，Coding 和 Package 各减少 35 行，分别为 62,849 与 16,625。Harness 增加 30 行至 414,685，Hosting 为 14,577，其他生产 Python 为 164,231，系统净减 5 行至 656,342。测试源码行数持平。

Linux 定向回归及原回执访问探针合计 14 项通过。Ruff、定向 mypy、包依赖图及文档检查通过。C5.1／C5.4 架构回归 16 项通过、2 项失败，来自父版本已有的 C5.1 消费者清单与 C5.4 Windows Opt-in 依赖清单差异。原生宿主运行和 Windows 尚待验证。

### Windows 专用文件检查与 Worker 架构清单

Harness Resources 统一回执、Worker 暂存与私有数据树共用的原生属性掩码。回执读取和 Worker 暂存使用同一个含链接计数的文件身份投影，各自保留原描述符、锁和写入条件。Coding 保留 Arch 目录布局、大小上限、回执错误类型和旧模块路径。

C5.1 检查接受已迁入 Harness 的历史读取 owner。C5.4 检查只接受指定 Windows 记录对通用 wire 编解码和回放字段的具名导入。保留原消费者范围与依赖断言，未增设检查、工作流或触发条件。

相对 `b85fb4a34`，Coding 与 Package 各减少 3 行至 62,846 与 16,622。Harness 减少 4 行至 414,681，Hosting 为 14,577，其他生产 Python 为 164,231，系统净减 7 行至 656,335。已有架构测试源码增加 49 行。

Windows 兼容探针和定向回归在 Linux 上通过 114 项。C5.1／C5.4 原有架构检查通过 18 项。Ruff、定向 mypy、包依赖图及文档检查通过。原生 Windows 尚待验证。

### Goal 工具权限与验证命令的执行范围

HarnessWork 的 Planning 和 Verification 统一持有步骤工具范围、解析后路径与实际效果的匹配，以及验证命令、目录、标准输入、环境和进程效果的核对。会话执行预留失败时清理临时验证范围，下一次尝试可继续使用原 Work。Coding 保留计算器与仓库的可读写路径、产品批准规则和原证据格式。

相对 `7c8f7b818`，Coding 减少 93 行至 62,753，Package 为 16,622 行。Harness 为 414,681，Hosting 为 14,577，HarnessWork 增加 108 行，其他生产 Python 共 164,339 行，系统增加 15 行至 656,350。现有测试文件增加 19 行，覆盖预留失败和再次调用。

Linux 定向回归 37 项通过、1 项按原规则排除，覆盖工具权限、验证取消、预留故障和嵌入／Hosted 的行为对照。变更计划选择的 AI 检查 943 项通过、7 项排除，覆盖率与既定门槛均通过。Ruff、定向 mypy、包依赖图与文档检查通过。

### 委派 Session 的历史证明生成与复核

HarnessWork 委派组件统一实时子会话准入和冷读回放的历史构造。两条路径使用同一套 watermark 绑定、消息分离、严格工具／消息配对、摘要和来源投影顺序。Coding 继续声明映射版本、工具范围、会话选择和记录名义类型。历史字段及摘要算法沿用原合同。

相对 `ad5dcc199`，Coding 减少 72 行至 62,681，Package 为 16,622 行。Harness 为 414,681，Hosting 为 14,577，HarnessWork 增加 59 行，其他生产 Python 共 164,398 行，系统净减 13 行至 656,337。测试源码行数持平。

Linux 委派回归和原值探针 35 项通过，覆盖新建、复用、继承、冷读历史复核及关闭重试。计划选择的 AI 检查 943 项通过、7 项排除，覆盖率通过原门槛。Ruff、定向 mypy、包依赖图与文档检查通过。

### 委派 Work 记录准入与子会话证据复核

实时委派的记录冻结、复用绑定和冷读解码由同一个 HarnessWork 委派组件持有。复核按既有顺序关联原 Work、计划与步骤、父历史、子会话、报告和轮次。Coding 继续声明操作种类、负载键、记录类型、步骤和产品报告角色，并使用原记录格式。

相对 `63da97c16`，Coding 减少 275 行至 62,406，Package 为 16,622 行。Harness 为 414,681，Hosting 为 14,577，HarnessWork 增加 301 行，其他生产 Python 共 164,699 行，系统增加 26 行至 656,363。增量来自共享证据配置与适配，测试源码持平。

Linux 定向回归 70 项通过，覆盖原委派证据、冷读取证、证据拒绝及真实子会话。此前启动与安装包回归 168 项通过。AI 检查 943 项通过、7 项排除，覆盖率通过既定门槛。Ruff、定向 mypy、包依赖图与文档检查通过。

### 审阅记录与 Work 发布

HarnessWork 负责冻结和校验可信审阅记录、计算提交与回放共用的摘要，并在报告发布前后检查当前快照。仓库 Goal 和交互 Goal 经同一入口绑定审阅 Work，继续使用各自原操作、计划和证据格式。Coding 保留批准覆盖规则、仓库快照和产品报告身份。

相对 `d30bcb1e7`，Coding 减少 99 行至 62,307，Package 为 16,622 行。Harness 为 414,681，Hosting 为 14,577，HarnessWork 增加 155 行，其他生产 Python 共 164,854 行，系统增加 56 行至 656,419。增量来自共享记录、发布和保留产品兼容所需的绑定。测试源码行数持平。

仓库、交互与 Hosted 的 Linux 审阅回归 44 项通过。29 组父版本对照核对审阅记录、摘要和拒绝错误。AI 检查 943 项通过、7 项排除。Ruff、定向 mypy、包依赖图和文档检查通过。

### 宿主验证的请求与历史重放

HarnessWork 的 Goal 任务组件负责冻结宿主验证请求、关联原批次意图、核对重试容量和匹配历史命令。Coding 继续决定验证权限、仓库清单、重试所需的容量和何时推进命令。原请求字段、记录标签和拒绝顺序沿用既有契约。

相对 `b3d8a28bc`，Coding 减少 83 行至 62,224，Package 保持 16,622 行。Harness 为 414,681，Hosting 为 14,577，HarnessWork 增加 102 行，其他生产 Python 为 164,956 行，系统增加 19 行至 656,438。测试源码持平。

Linux 仓库 Goal 定向回归 9 项通过，覆盖请求关联、重放、容量、失败和取消。AI 检查 943 项通过、7 项排除，覆盖率达到 90.44%。定向 Ruff、mypy、包依赖图和文档检查通过。

### Package 切换 CLI 的平台准入与领用回执

Harness 的现有 Package 切换 CLI 统一判断平台候选参数并将旧版领用结果投影为操作回执。Coding 继续声明 Windows 上可使用的内置插件审阅路线及产品领用入口。备份状态仍先于写入路线的候选检查，Skill、Prompt、Theme 的领用结果继续携带原审阅、接受、安装和启用标识。

相对 `d47d7ef73`，Coding 减少 46 行至 62,178，Package 保持 16,622 行。Harness 增加 45 行至 414,726，Hosting 为 14,577，其他生产 Python 为 164,956，系统净减 1 行至 656,437。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 最终源码的 Skill、Theme 领用和重放，以及备份状态共 7 项通过。128 组父版本命令分派对照核对候选开关、拒绝顺序、领用回执及备份状态。定向 Ruff、mypy、包依赖图和文档检查通过。Windows 原生切换路线待验证。

### 旧版 Source 准入、审阅与领取

Harness Package Product 的冻结设置投影统一持有已安装 Source 匹配规则。切换前数据 Resource 准入、首次围栏后的审阅、旧版移除审阅和领取重放使用同一份投影。Coding 在一处设置历史内置插件集合与 Source 上限，继续提供既有记录类型、产品诊断和设置路径。领取事务沿用原先的快照读取、库存比对和回执检查顺序。

相对 `e815d7eda`，Coding 与 Package 各净减 39 行，分别为 62,139 和 16,583。Harness 保持 414,726 行，Hosting 为 14,577 行，其他生产 Python 为 164,956 行，系统净减 39 行至 656,398。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 21 项通过，覆盖切换前准入、Skill／Prompt／Theme 类型校验、两种设置作用域的领取与重放、回执损坏和旧版移除审阅。2,400 组父版本对照核对 Source 作用域、数量边界、畸形设置和拒绝优先级。定向 Ruff、mypy、包依赖图及文档检查通过。

### 启动组合的历史选择与写入准入

Harness Session 的组合证据所有者统一普通启动、Hosted 启动和 Resume 的选择顺序。它读取原 Header，按需执行 Resume 首次复核，选择现有服务或创建服务，核对隐式 CLI 选择，最后绑定普通组合或再次复核 Resume。Coding 提供当前组合定义、CLI 设置推断和启动错误文本。原 Header 和启动回执的格式沿用既有契约。

相对 `232f93a33`，Coding 减少 17 行至 62,122，Package 保持 16,583 行。Harness 增加 35 行至 414,761，Hosting 为 14,577 行，其他生产 Python 为 164,956 行，系统增加 18 行至 656,416。测试源码持平。

512 组父版本对照核对历史选择、显式切换、设置变化、准入失败及回调顺序。最终源码的 Resume 与存量 Header 定向回归 9 项通过。定向 Ruff、mypy、包依赖图及文档检查通过。

当前 Coding 函数体语句按物理跨度去重占 24,450 行，体外仍有 37,672 行，其中 10,439 行是导入。Package 对应为 2,619 行和 13,964 行。两项目标都需要退出完整接口、记录和装配链。兼容 API、历史格式和产品决策应逐组核对后再计入可删减范围。

### Catalog 启动路由与精确工具归属

Harness Session 统一检查 Package Product 与旧版 Catalog 输入的互斥关系，并在读取设置后拒绝混用旧版 Sources。旧版和已围栏 Catalog 都经原启动保管者检查是否已有投影以及是否存在同名精确工具发布者。Coding 继续选择产品资源策略、固定工具集合及兼容错误。声明检查、委派授权和设置读取保持原先的先后顺序。

相对 `a50c9ecb5`，Coding 减少 13 行至 62,109，Package 保持 16,583 行。Harness 增加 38 行至 414,799，Hosting 为 14,577 行，其他生产 Python 为 164,956 行，系统增加 25 行至 656,441。测试源码持平。

Linux 启动专项 21 项通过，覆盖旧版与 Product 路由、禁用 base、Catalog 刷新、精确工具归属和拒绝时的租约释放。528 组父版本对照核对路由结果、设置读取次数、拒绝错误与精确工具冲突。定向 Ruff、mypy、包依赖图及文档检查通过。此前启动的 Package 广范围切换、审阅与快照回归 154 项通过。

### Managed Catalog 的历史身份与发现视图

AppHost 的现有 Managed Catalog 持有原 Hosted 创建记录的身份校验和普通历史的身份恢复。两种发现视图共用一个 Store，保留原候选身份，并按当前工作区限制打开。跨工作区记录仍参与重复身份扫描。Coding 提供历史命名域、注册及旧版作用域指纹，以及 Product 运行时兼容判断。

相对 `f6e0bf924`，Coding 减少 74 行至 62,035，Package 保持 16,583 行。Harness 为 414,799，Hosting 为 14,577，AppHost 增加 77 行，其他生产 Python 为 165,033，系统增加 3 行至 656,444。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux Managed 与 Hosted Catalog 集成回归 58 项通过，覆盖两个发现视图、原记录重开、无效元数据、重复身份、跨工作区限制、写入权移交及清理。448 组父版本对照的身份、投影、打开限制及错误一致。定向 Ruff、mypy、包依赖图和文档检查通过。

### Hosted 只读历史的来源复核

AppHost 的原 Catalog 负责已发现 Header 的预览和只读历史绑定前的版本复核。原 Transcript Writer 修改模型或推理级别后，由 Transcript 继续负责重新读取并核对 Header 与完整条目。Coding 提供历史解析器、字节预算、展示类型及公开候选的交接方法。

相对 `81a02d48e`，Coding 减少 5 行至 62,030，Package 保持 16,583 行。Harness 增加 15 行至 414,814，Hosting 为 14,577，AppHost 增加 23 行，其他生产 Python 为 165,056，系统增加 33 行至 656,477。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux Hosted 与 Managed Catalog 集成回归 53 项通过，最新源码的模型选择另有 2 项通过。旧版冻结探针前后均为 23 项通过和同样 8 项失败，涉及反射、来源标识和历史契约。保留公开候选方法的原限定名和签名。定向 Ruff、mypy、包依赖图和文档检查通过。

### 外部 Wheel 来源记录的构造与编解码

Harness Package Product 的现有来源目录从具体记录类型取得构造器。POSIX 目录也从同一类型取得 Journal 编解码器，继续使用原读写和发布路径。外部数据、依赖和 Worker 目录共删除九行重复绑定。Coding 保留公开记录类型、来源准入和产品错误，Windows Worker 继续沿用现有原生记录读取及发布。

相对 `e96df4017`，Coding 与 Package 各减少 9 行，分别为 62,021 与 16,574。Harness 增加 7 行至 414,821，Hosting 为 14,577，其他生产 Python 为 165,056。系统净减 2 行至 656,475，测试源码持平。距离 Coding 20,000 行和 Package 2,000 行分别还有 42,021 与 14,574 行。

Linux 定向回归通过 45 项，另有 15 项被选择器排除。192 组父提交对照覆盖记录构造、编解码、拒绝及错误。定向 Ruff、mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Linux Worker 历史审阅与恢复的记录绑定

保留审阅、Package GC、登记态和门控恢复在现有 Harness 历史绑定中使用同一组记录构造器、错误类型及载荷保管对象，去掉八个再次查找同一对象的回调。门控恢复直接调用保留审阅使用的绑定工厂。历史读取和写入继续沿用原有运行时锁、GC 锁、Journal 和载荷保管，公开记录沿用原类型。

相对 `538419b57`，Coding 与 Package 各减少 2 行，分别为 62,019 与 16,572。Harness 增加 1 行至 414,822，Hosting 为 14,577，其他生产 Python 为 165,056。系统净减 1 行至 656,474，测试源码持平。距离 Coding 20,000 行和 Package 2,000 行分别还有 42,019 与 14,572 行。

本批后复核 Package 的 106 个 `product_worker_*.py`。7,515 物理行中有 844 行落在函数体语句跨度内，另有 6,671 行覆盖记录、配置、导入和入口等。即使全部 2,622 行 Package 函数体语句都退出，Package 仍有 13,950 行。后续按消费者和历史合同确定可整组退出的记录与旧入口，并优先复核 Composition、Hosted 和 Adapters 的整条执行链。这三个组件共有 10,832 行函数体语句跨度，包含产品决策与已有共享调用。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归通过 213 项，另有 3 项被选择器排除。覆盖保留审阅、已登记尝试恢复、V2 历史重开、GC 与 Checkpoint。四种独立进程导入顺序下保留类型和标注一致。定向 Ruff、mypy、包依赖和文档检查通过。其他平台和宿主运行时专项待验证。

### 新建及恢复 Hosted Session 的工作区工具策略

新建 Session 和历史首次激活共用 AppHost 已有 Host 引用策略的绑定。已附加的工作区约束先求值，之后使用产品工具策略，沿用最严格结果。Host 引用别名沿用原拒绝优先级和工作区路径解析。Coding 继续提供产品策略、工作区配置与恢复准入。

相对 `4539e12ce`，Coding 减少 6 行至 62,013，全部位于 Hosted。Package 为 16,572，Harness 为 414,822，Hosting 为 14,577。AppHost 增加 11 行，其他生产 Python 为 165,067，系统增加 5 行至 656,479。测试源码持平。距 Coding 20,000 行还有 42,013 行。

Linux Hosted、新建及恢复、目录、资源与计划槽位相关回归通过 69 项，跳过 1 项。另有 240 组策略对照，涵盖附加工作区、缺省策略、真假值、Host 别名及拒绝优先级。定向 Ruff、mypy、包依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

Coding 的函数体语句跨度覆盖 24,365 行，另有 37,648 行，其中模块级导入 10,271 行。作用范围来自 AST 物理跨度去重，包含内部空行和注释。达到 20,000 行仍需审查整组入口、记录与接线的退役条件，并沿真实调用方计量退出后的净收益。

### POSIX Worker Journal 的 Product 根绑定

Start Gate 和 Supervisor 共用 Harness Package Product 的历史根准入，原入口各自保留平台检查、子类准入和错误类型。门控追加、保留审阅、GC 与有作用域的 C5 打开共用同一历史路径。写侧继续传入注册表和作用域见证，读侧使用原只读入口。

相对 `b63d45007`，Coding 与 Package 各减少 1 行，分别为 62,012 和 16,571。Harness 增加 6 行至 414,828，Hosting 为 14,577，其他生产 Python 为 165,067，系统增加 5 行至 656,484。测试源码持平。

Linux 定向回归通过 140 项。同一 Supervisor 冻结用例在父提交与本批均失败，差异为作用域变化后额外读取 Store ID。覆盖门控追加、Supervisor 访问、V2 路由、历史证明及 GC。定向 Ruff、mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

同批盘点 30 个 `legacy_*.py` 共 2,764 行，定义 50 个顶层类，字面导出 110 项。旧版 builtin、disabled、removed 及本地资源迁移仍由 `loushang-package-cutover` 和批准后的采用入口消费。106 个 `product_worker_*.py` 共 7,514 行，定义 185 个顶层类，字面导出 300 项。两组规模用于筛选迁移候选，每个导出仍需分别核对公开合同与真实消费者。

### 旧版安装审阅和采用重放的来源索引

Harness Package Product 按已安装来源身份建立全局或项目设置的唯一索引。旧版安装审阅、采用重放与 Coding 的公开来源查询直接读取同一记录，省去分别从路径反查作用域和重复构造。切换前准入和旧移除审阅继续验证完整来源集合。Coding 保留公开结果的字段、类型和函数签名。

相对 `cbcda4cbe`，Coding 和 Package 各减少 5 行，分别为 62,007 与 16,566。Harness 减少 4 行至 414,824，Hosting 14,577 行，其他生产 Python 165,067 行。系统净减 9 行至 656,475，测试源码持平。距离 Coding 20,000 行和 Package 2,000 行分别还有 42,007 与 14,566 行。

Linux 受管回归 184 项通过，覆盖公开来源匹配、快照来源证明、旧安装清单、切换 CLI 和逐项采用重放。定向 Ruff、mypy、包依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### 首次切换备份的只读状态

Harness Package Product 使用同一个已解析的 Epoch 布局，只读重开原生围栏、核对切换与快照回执，并从既有状态事实生成状态字典。Coding 保留公开检查入口、产品准入和状态的名义类型。缺少快照或无法访问其所有者时继续输出原来的未知状态和原因。

相对 `463bfea9e`，Coding 和 Package 各减少 20 行，分别为 61,987 和 16,546。Harness 增加 17 行至 414,841，Hosting 为 14,577，其他生产 Python 为 165,067。系统净减 3 行至 656,472，测试源码持平。距 Coding 的 20,000 行与 Package 的 2,000 行分别还有 41,987 与 14,546 行。

Linux 定向回归 8 项通过，覆盖备份状态 CLI 的成功、缺失、损坏和不完整日志拒绝，以及首次切换及旧工作区选择。历史导入与组件导入仍指向同一状态类型，9 个字段、状态字典和六种 pickle 协议的记录及绑定方法往返通过。状态字典方法的实现限定名归所属 Harness 类型。定向 Ruff、mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 首次围栏后的旧版锁文件

公开锁文件读取和 Harness 安装清单使用同一个有界的必需文件读取入口。Coding 读取后走原公开解析器，Harness 安装清单和切换审阅共用现有绑定头解码。公开类型、读取上限、缺失与损坏诊断沿用原有合同。

相对 `819d3b0e4`，Coding 与 Package 各减少 1 行，分别为 61,986 与 16,545。Harness 414,841 行，Hosting 14,577 行，其他生产 Python 165,067 行。系统净减 1 行至 656,471，测试源码持平。距离 Coding 20,000 行和 Package 2,000 行分别还有 41,986 与 14,545 行。

Linux 受管回归 11 项通过，覆盖公开锁文件解析、缺失和损坏，以及首次围栏后旧目录换代和只有内置条目的清单。定向 Ruff、mypy 和包依赖检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### 围栏 Catalog 的能力准备与回收

普通 Session 的围栏 Catalog 现在由现有 Harness Session 保管能力配置完成后的外部来源读取、能力准备失败回收和成功交接。Coding 提供 LSP 与 Arch 配置、实际编译及具体结果类型。已有基础插件时，两类临时目录按原顺序尝试清理，清理失败附于原错误。仅能力插件的路线沿用逐项回收及原失败优先级。配置生成失败仍交给外层启动 guard。

相对 `55981065e`，Coding 减少 9 行至 61,977，Harness 增加 8 行至 414,849。Package 为 16,545 行，Hosting 为 14,577 行，其他生产 Python 为 165,067 行。系统净减 1 行至 656,470，测试源码持平。

Linux 受管回归 15 项通过、1 项跳过，覆盖 SDK 和 CLI 共用运行时的围栏启动、Catalog 发布与回滚、Hosted Writer 的候选回收，以及首次初始化中断后的重试。另核对 10 组同步故障轨迹，覆盖配置、外部来源及编译故障，验证清理顺序、错误身份和附注。原生 Windows、macOS 与宿主运行时专项待验证。

### Extension 参数发现的 Catalog 预览

SDK 和普通 CLI 共用的服务准备入口，将预览作用域、准入时点和 Catalog 输入读取交给 Harness Session，并复用正式启动的输入校验。Coding 提供资源来源准入和编译策略。只读委派的零来源策略直接返回空 Bundle，预览无需读取 Catalog 或加载被排除的 Extension。

相对 `8bd8c2151`，Coding 减少 17 行至 61,960，Harness 增加 26 行至 414,875。Package 为 16,545 行，Hosting 为 14,577 行，其他生产 Python 为 165,067 行。系统增加 9 行至 656,479，测试源码持平。增量来自显式的预览边界与类型接线。

Linux 受管回归 8 项通过，包括 SDK 的 cwd、Extension 参数发现与校验，以及真实 CLI 委派阻止被排除的 Extension 导入。3 组同步轨迹验证空预览、预览标识与读取顺序、输入失败后的提前退出。Ruff、mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Resume 历史身份字段校验

Transcript 共用 Activation Attempt 与 RuntimeBinding 的标识符、原叶节点和摘要检查。v1 与 v2 构造沿用同一校验，意图的效果类别仍在通用身份字段之后校验。Coding 保留具体记录类型、产品命名空间、来源构造、版本准入和 wire 格式。

相对 `e43a8f4ab`，Coding 减少 26 行至 61,934，Harness 增加 32 行至 414,907。Package 为 16,545 行，Hosting 14,577 行，其他生产 Python 165,067 行。系统增加 6 行至 656,485，测试源码持平。

Linux 两组受管回归共 163 项通过，覆盖 v1/v2 历史记录、Hosted 模型选择、Embedded 首条输入、普通启动拦截未结算意图、恢复规划和发布。与父提交对照的 211 组构造和序列化结果一致，包括多字段同时无效时的错误优先级。公开 v1 记录通过所有 pickle 协议往返。Ruff、mypy、包依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Resume 权限确认请求

Harness Session 接管 Resume 权限扩张合并、执行作用域投影、请求指纹与精确批准提案构造，复用既有 Harness 授权比较和 Approval 请求契约。Hosted 与 Embedded 的主体核验、原始 Policy 类型、产品文案和指纹域由 Coding 提供。发起确认和复核原确认均通过同一个请求构造入口。

相对 `c5bcad464`，Coding 减少 62 行至 61,872，Harness 增加 75 行至 414,982。Package 为 16,545 行，Hosting 为 14,577 行，其他生产 Python 为 165,067 行。系统净增 13 行至 656,498，测试源码持平。

Linux 受管回归 55 项通过，覆盖真实 Hosted 主体、Embedded Root、当前 Policy 复核、确认约束和实际首条输入。与父提交相比，400 组请求、批准指纹及失败结果一致，覆盖缺失或变更的作用域、原生类型拒绝、序列化限额和无效扩张代码。Ruff、mypy、包依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 旧版 Package 重放的操作标识

既有 Harness Package Product 共用旧版安装、启用、本地移除与内置移除的摘要计算。各路线提供原操作前缀和字段顺序。已围栏的 Base 移除继续复用其独立的一次性围栏标识。108 组标识对照与原公式一致，未审阅插件仍使用原拒绝。

相对 `3bdc2baab`，Coding 和 Package 各减少 7 行，分别为 61,865 与 16,538。Harness 增加 4 行至 414,986，Hosting 为 14,577 行，其他生产 Python 为 165,067 行。系统净减 3 行至 656,495，测试源码持平。

Linux 受管回归 11 项通过，覆盖本地移除采用、多个移除依序重放、混合移除优先、已移除 Base 保留墓碑，以及旧 Skill 采用失败后的重试和来源清理。Ruff、mypy、包依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 冻结管理记录复用生命周期布局

公开旧 Desired 读取、安装清单、围栏前后移除审阅和旧数据资源准入直接使用同一个 Harness 生命周期布局。Desired 解码从布局取得工作区 scope 和日志路径，管理操作、退休意图、退休集合与 Instance 日志沿同一个布局关联。原有成员范围、读取上限、错误类型及围栏复核顺序沿用。

相对 `fa15d51a2`，Coding 和 Package 各减少 18 行，分别为 61,847 与 16,520。Harness 减少 5 行至 414,981，Hosting 为 14,577 行，其他生产 Python 为 165,067 行。系统净减 23 行至 656,472，测试源码持平。

Linux 两组受管回归共 70 项通过，覆盖公开 Desired 读取、冻结后旧根换代、安装清单、内置及移除审阅、真实旧管理记录和退休 Instance 证据。Ruff、mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 旧版快照直接使用 Epoch 布局

Harness 的首道围栏读取器直接持有已解析的 Epoch 布局，共用运行时与布局匹配规则。公开锁读取和安装清单共用同一个必需成员读取入口。有旧 Package 锁标记时，首次采用和冻结清单共用其校验，继续按各自原有阶段读取和报告错误。

相对 `3106d789b`，Coding 和 Package 各减少 2 行，分别为 61,845 与 16,518。Harness 增加 2 行至 414,983，Hosting 为 14,577 行，其他生产 Python 为 165,067 行。系统仍为 656,472 行，测试源码持平。

Linux 受管回归 27 项通过，覆盖公开旧锁读取、缺失与损坏、冻结清单与首次采用准入，以及普通 Session 初始化和中断重试。Ruff、mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 旧版采用的回执编码与 Desired 准入

内置、禁用、移除和本地数据采用的真实入口复用 Harness Package Product 的同一份回执编码。本地采用与 Windows 内置采用共用原有的 1 MiB 回执读取上限。首次采用共用 32 MiB Desired 读取上限，Windows 和 POSIX 采用整份 Desired 的未变更判据。本地数据采用仍只核对目标 Installation。平台读取、错误类型与优先级、原锁顺序及回执发布时点沿用。

相对 `9d60ca194`，Coding 和 Package 各减少 6 行，分别为 61,839 与 16,512。Harness 增加 9 行至 414,992，Hosting 为 14,577 行，其他生产 Python 为 165,067 行。系统生产 Python 增加 3 行至 656,475，测试源码持平。这一批去除回执规则的重复接线，整组旧版采用和历史兼容仍需保留。

Linux 受管 CLI 和 SDK 回归通过 15 项，覆盖旧版禁用、内置和移除采用、本地 Skill 与 Prompt 的分路采用，以及来源消耗和中断重放。现有回执对照通过 46 项，包含历史 JSONL 字节、POSIX 发布和关闭的失败优先级、Windows 编码与发布调用的合约。另有 16 组父提交对照覆盖缺失、空文件、半写、损坏、非 UTF-8、已有变更和权限，Windows 读取使用替身。原生 Windows、macOS 和宿主运行时专项待验证。

### Catalog 计划选择与候选 Session 发布交接

启动与刷新复用 Harness Session 对旧版 Catalog 计划的选择和编译。Coding 继续决定初次启动采用完整 Base 计划、刷新采用资源计划，以及允许配置资源和使用显式外部组合的条件。启动仍先校验缺失的 Base 计划，再检查显式组合和能力准备的互斥。刷新沿用原选择规则，并保留已发布 Base 准备的保管范围。

原 Catalog 所有者完成候选发布后，将同一 Session 和最终接线交给已有的构造完成机制。Package runtime 仍先移交到 Session，再运行 LSP 和 Worker 接线。Catalog 内部回滚、Plugin 交接回收和已构造 Session 的重试清理继续按原顺序执行。

相对 `243887bd2`，Coding 和 Composition 各减少 9 行，分别为 61,830 与 7,340。Package 为 16,512 行。Harness 增加 55 行至 415,047，Hosting 为 14,577 行，其他生产 Python 为 165,067 行。系统生产 Python 增加 46 行至 656,521，测试源码持平。增量主要是共享选择的类型与绑定。职责复核采用本地架构方法 `0f9bd3f`。

24 项 Linux 受管回归通过，覆盖 SDK 和普通 CLI 启动、围栏启动、工具发布回滚、Catalog 刷新及 Hosted 清理重试。另有 256 组父提交对照核对两条旧版路由的调用顺序、编译结果、失败和准备保管。Ruff、定向 mypy、包级依赖与文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### Linux Worker 的孤儿关联、历史盘点与 C5 锁内结算

Harness Package Product 共用已登记和门控恢复的回执与孤儿租约关联。只有一个租约精确匹配回执内的运行时身份时，恢复审阅才采用该证据。历史保留审阅、GC 清单检查和已登记载荷修复共用 Worker 状态文件名规则。GC 继续优先报告尚未结束的载荷修复。

已登记尝试的首次 C5 结算、已结算重放与崩溃后的 C5 结算共用运行时静默和 GC 写锁。根身份仍在 GC 锁内复核。登记恢复继续比对原修复时的 owner revision，两条路径沿用各自的拒绝类型。门控恢复和载荷修复仍由原有事务决定能否写入。

相对 `1db834aba`，Coding 61,830 行、其中 Package 16,512 行，均持平。Harness 减少 35 行至 415,012，Hosting 为 14,577 行，其他生产 Python 165,067 行。系统净减 35 行至 656,486，测试源码持平。

两组冻结合同对照共 207 项通过，覆盖历史记录、孤儿恢复、C5 结算及失败清理。最终源码的已登记恢复对照复验 86 项通过，该组与前述对照重合。另有 10 项 Linux 定向回归通过，覆盖真实 Product 历史的根换代与 GC 拒绝，以及 V2 历史暂存。原生 Windows、macOS 和标记为宿主运行时专项的崩溃演练待验证。Ruff、定向 mypy、包级依赖和文档检查通过。

### CLI Method 列表、详情和计划共用一份请求

Harness CLI 用同一份 Method 请求决定初始启动选路、结构化输出、会话准备时的目录模式和实际命令执行。显示列表、详情与计划的输出及返回码由原 Method 列表 owner 处理。Coding 保留参数字段及格式、Method 发现、Coding 编译域和错误格式。显式空值仍保留原启动和执行判定。

相对 `15f017843`，Coding 和 CLI 各减少 52 行，Package 为 16,512 行。Coding 共 61,778 行，CLI 为 4,532 行。Harness 增加 38 行至 415,050，Hosting 为 14,577 行，其他生产 Python 为 165,067 行。系统净减 14 行至 656,472，测试源码持平。

9 项实际 CLI 回归和另组 77 项 Method、Screen 首次启动及架构合同回归通过。最终的 CLI 与 Harness Method 定向复验通过 10 项。288 组父提交对照包括显式空值、文本与 JSON 输出、Work Log 同时指定的组合。Ruff、包依赖和文档检查通过。全量定向 mypy 与父提交对比消除一项 Method 编译参数类型错误，另外 59 项既有诊断仍在。

### Hosted 与 Embedded 共用 Resume 后台计划复核

两条恢复路径继续先观察前台计划的原始输入，由现有 Harness Session 计划槽决定能否复用已完成的后台计划。Hosted 用刷新后的历史视图复核当前计划，并在交接后关闭原计划槽。重复启动使用同一个槽，由原有去重和取消逻辑保管后台等待者。

相对 `89f3cc2e2`，Coding 与 Hosted 各减少 2 行，分别为 61,776 和 7,833。Package 为 16,512 行。Harness 增加 6 行至 415,056，Hosting 为 14,577 行，其他生产 Python 为 165,067 行。系统增加 4 行至 656,476。既有独立验证探针增加 3 行，核对 Hosted 重复启动时的计划槽与结果复用。

72 项 Linux 受管回归通过，覆盖真实 Hosted 后台规划、模型恢复、Embedded 首条输入，以及缓存失效、跨事件循环拒绝和取消清理。Ruff、定向 mypy、包级依赖检查和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Plugin 只读预览与支持状态共用设置证据

CLI、SDK 与 RPC 通过同一个 Harness Plugin Management 查询执行预览。该查询对预览和支持状态复核共用技能设置采集与错误映射。两条调用各自保留设置变更与失败的报告方式，以及工作区 guard、只读 Product fence 和关闭时序。Coding 提供布局、组成选项、Product 持有者和错误类型。

相对 `94781fa93`，Coding 和 Plugin Manager 各减少 15 行，分别为 61,761 和 2,174。Package 为 16,512 行。Harness 增加 4 行至 415,060，Hosting 为 14,577 行，其他生产 Python 为 165,067 行。系统净减 11 行至 656,465。测试源码持平。

26 项 Linux 受管回归通过，覆盖实际围栏资源目录、CLI 和 SDK 预览、RPC、支持状态及工作区换代拒绝。160 组父提交对照核对检查顺序、异常与原因、设置变更。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Workspace 工具链、变更摘要和只读历史回退

现有 Harness Workspace 接管工具链探测和会话文件变更摘要。Git 和会话历史报告共用 60 条文件限制、320 字节路径上限和 4,500 字节补丁预算。现有 AppHost Workspace Catalog 负责无 Git 结果时匹配唯一会话，随后通过原来的只读历史读取。Coding 提供历史投影与读取预算，并保留既有导入入口。

相对 `91319a91f`，Coding 减少 111 行至 61,650。Workspace 减少 91 行至 132，Hosted 减少 20 行至 7,813，Package 保持 16,512。Harness 增加 111 行至 415,171，AppHost 增加 20 行，其他生产 Python 共 165,087 行，Hosting 为 14,577 行。系统增加 20 行至 656,485，测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 两组受管回归分别通过 39 和 24 项，含 3 项重叠的工作区检查。最终接线复验通过 4 项，覆盖实际跨工作区历史隔离。111 组父提交对照覆盖工具链声明、路径长度与补丁字节边界。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### 工作区模型预览与 Session 模型层

现有 AppHost 工作区目录接管显式路径和默认注册路径的选取、后台读取与响应投影。Harness Session 负责只读 Catalog 输入的模型目录选择、模型解析和可用模型观测。普通 Session 启动、Hosted 预览与 Hosted 恢复共用现有 Harness Model Catalog 的项目和用户模型层加载。Coding 继续构造产品设置和服务，保留原预览入口。预览的 Catalog 输入只用于观察，正式启动仍使用已选中的上下文目录。

相对 `a0b771c4f`，Coding 和 Hosted 各减 27 行，分别为 61,623 与 7,786。Package 保持 16,512。Harness 增加 45 行至 415,216，AppHost 增加 29 行，其他生产 Python 共 165,116 行，Hosting 为 14,577 行。系统增加 47 行至 656,532。增量包括跨组件的类型绑定和保留的旧入口，测试源码持平。

24 项 Linux 受管回归通过，覆盖 Hosted 工作区模型选择、普通 Session 模型加载和恢复后台准备。108 组父提交对照验证无工作区与多根候选、不可用上下文和默认模型的顺序及结果。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Goal 规划原文、报告取消和仓库命令互斥

Calculator、Repository 和互动 Goal 共用 HarnessWork 的规划输入字节编码及摘要。Repository 与互动 Goal 的报告 Work 共用有委托与无委托两种取消结算，原执行者继续保管底层 Work。Repository 推进、宿主核验和审阅共用同一命令占用检查，并在原调用结束时释放暂存请求。各产品继续提供规划文本、验证策略和审阅准入。

相对 `a761f09ca`，Coding 与 Adapters 各减 9 行，分别为 61,614 和 5,415。Package 为 16,512，Harness 为 415,216，Hosting 为 14,577。HarnessWork 增加 23 行，其他生产 Python 合计 165,139，系统增加 14 行至 656,546。测试源码持平。

31 项 Linux 受管回归通过，覆盖 Repository 宿主核验、审阅、取消与重放，以及 Embedded、Interactive 和 Hosted 入口。54 组父提交对照核对完整提示词与无效 UTF-8 失败。Ruff、定向 mypy、包级依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### Worker 候选版本校验与 Windows Provisioning

候选状态、Opt-in 与删除重放直接复用 Package Product 原有的安装身份和版本匹配。Opt-in 继续要求已启用的选中版本、GC 对照及唯一提交集合，删除继续核对原命令和终态证据。Windows Provisioning 将一次性接线并入已有 owner 的构造，按原顺序核对 Product、运行时、候选、回执、启动意图和根所有权。原 Journal 类型由 Harness 指定，Coding 保留工作区范围、历史绑定和原导入入口。

相对 `996713474`，Harness 减少 46 行至 415,170。Coding 与 Package 因保留原 Journal 导出各增加 1 行，分别为 61,615 和 16,513。Hosting 为 14,577，其他生产 Python 为 165,139。系统生产 Python 净减 45 行至 656,501。测试源码持平。距 Coding 20,000 行和 Package 2,000 行分别还有 41,615 和 14,513 行。

候选及历史回归首轮 162 项通过，C54 暴露此前已共享的 `GroupStatus` 仍按旧导入校验。调整仅覆盖该共享类型，并取消 C50 对旧 Coding Sandbox 直接引用 Hosting 的必需条件。两套架构检查复跑共 16 项通过。另有 15 项 Linux 定向回归通过，13 组父提交对照覆盖 Provisioning 构造的失败优先级、路径和锁内访问顺序。原生 Windows、macOS 和宿主运行时专项待验证。

### Wheel CLI 写入前预检与项目作用域

Harness Package CLI 在通用启动之前识别 Wheel 安装与更新，按原优先级解析工作区并处理准入失败。Coding 继续判定工作区是否已围栏，以及是否允许未围栏工作区按全新 Product 处理。安装、更新和卸载共用项目作用域校验，拒绝发生在 Source 捕获或 Desired State 写入之前。

相对 `fda39ed44`，Coding 减少 15 行至 61,600，其中 Package 减少 5 行至 16,508，CLI 减少 10 行。Harness 增加 31 行至 415,201，Hosting 为 14,577，其他生产 Python 为 165,139。系统增加 16 行至 656,517，增量用于共享预检接口及保留 Coding 准入策略。测试源码持平。距 Coding 20,000 行和 Package 2,000 行分别还有 41,600 和 14,508 行。

Linux 两组定向回归分别通过 10 和 15 项，最终版本的两项真实 fenced Wheel CLI 复验通过。25 组父提交对照覆盖全新、历史输入、已围栏、路径错误及三种操作的作用域诊断。Ruff、定向 mypy 和文档检查通过。Coding CLI 文件原有 43 项 mypy 诊断经父提交对照一致。原生 Windows、macOS 及宿主运行时专项待验证。

### Capability 根目录准备与历史 Catalog 编译

普通会话的历史管理态和已围栏 Product 共用 LSP、Arch 配置准备以及 Harness Session 的根目录保管。仍按原次序建立临时根和准备受控目录，围栏分支继续用原 Product 私有数据 owner。旧版 Catalog 的首次发布与刷新共用 Harness 编译入口。刷新从当前资源计划种子编译，并沿用原有 Capability owner。

相对 `368ec5f5e`，Coding 与 Composition 各减少 21 行，Coding 共 61,579 行，Package 为 16,508 行。Harness 为 415,201，Hosting 为 14,577，其他生产 Python 为 165,139。系统净减 21 行至 656,496。测试源码持平。距 Coding 20,000 行和 Package 2,000 行分别还有 41,579 和 14,508 行。

145 项 Linux 受管回归通过，覆盖普通会话、历史 Catalog 和 Resume。4 项实际 fenced Product 外部资源回归通过。128 组父提交对照核对持久根和临时根、旧版计划选择及失败顺序。Ruff、定向 mypy、包级依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### POSIX Package Source 目录保管

内置 Wheel、外部 data 与 dependency Wheel、旧版 Source 复核及 POSIX epoch 切换共用现有私有目录组件的描述符检查。内置 Wheel 继续校验实际 UID，其余 Source 和切换入口继续校验有效 UID。目录打开、检查失败和归还描述符的顺序保持原合同。Source 内容、阶段文件、回执和锁仍由各自原 owner 处理。

相对 `003379cd6`，Harness 和系统生产 Python 各净减 5 行，分别为 415,196 和 656,491。Coding 为 61,579，Package 为 16,508，Hosting 为 14,577，其他生产 Python 为 165,139。测试源码持平。距 Coding 20,000 行和 Package 2,000 行分别还有 41,579 和 14,508 行。

51 项 Linux 受管回归通过，覆盖内置和外部 Wheel、旧版 Source、目录权限、并发切换、失败回收与描述符关闭。162 组父提交对照核对实际和有效 UID、目录属性及调用失败顺序。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 与 macOS 未执行。

### Resume 版本化 Binding 与 intent 记录编解码

Harness Transcript 的现有 Resume 编解码器检查新版 Binding 的保留命名空间、精确字段、版本和 intent digest。V2 继续在读取 digest 之前验证 V1 公用字段和字节预算。V1 与 V2 intent 共用扩展记录写入入口。Coding 保留历史键、名义类型、产品字段和值校验，以及 V1 编码后复读。

相对 `a370c0f64`，Coding 和 Resume 各减少 14 行，分别为 61,565 和 2,650，Package 持平于 16,508。Harness 增加 41 行至 415,237，Hosting 为 14,577，其他生产 Python 为 165,139。系统增加 27 行至 656,518，增量用于共享版式与记录构造接口。测试源码持平。

重新用 AST 统计当前 Git 跟踪源码，去重函数体语句的物理行跨度，排除各函数首段文档字符串，再另计函数体外导入。Coding 61,565 行中两项分别为 23,983 和 10,418 行。Package 16,508 行中两项分别为 2,571 和 4,011 行。即使在估算中完整扣除这两类，Coding 还剩 27,164 行，Package 还剩 9,926 行。其余含签名、记录字段、常量、绑定和文件结构，需逐组核对历史读取与公开入口才能确定可退出量。当前距两项上限分别还有 41,565 和 14,508 行。

Linux 两组现有回归分别通过 59 和 122 项，覆盖 V1/V2、选中历史、实际 Hosted 首次输入和确认丢失后的回读。157 组父提交对照验证标准意图记录、支持与未知版本、冲突字段和失败优先级。Ruff、定向 mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 和宿主运行时专项待验证。

### POSIX 私有数据删除的安装范围与快照

Harness Package Product 的现有私有数据 owner 统一在进入各自离线围栏前解析精确 Installation 根。只读 SDK 计划和实际 Product 删除计划继续读取原 Journal 的未完成事件，独立物理预览只读取目标树。删除执行和回执回读使用同一范围解析。Harness 复用原 POSIX 树观测并构建有界快照，供删除、备份、恢复和过期使用。Coding 提供产品记录、批准类型和限制。原本共享的原生文件读写与 Journal 重放纳入基线。

相对 `ec030ff30`，Coding 和 Package 各减少 13 行，分别为 61,552 和 16,495 行。Harness 增加 34 行至 415,271，Hosting 为 14,577，其他生产 Python 为 165,139。系统生产 Python 增加 21 行至 656,539，增量来自围栏复用及将原生观测转换成产品记录的接口。测试源码持平。距 Coding 20,000 行与 Package 2,000 行上限还差 41,552 与 14,495 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 受管非 live 回归 57 项通过，覆盖实际 CLI 的预览、确认与删除、备份和恢复中断后的重试、只读入口拒绝修复及历史记录兼容。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 及宿主运行时专项未执行。

### C01 按需能力插件的启动交接

现有 Harness Session 延迟能力组件负责在读取已选插件状态前交接清理责任，按已启用状态安装休眠槽，或释放被拒绝的旧管理状态。旧版与已围栏的 Coding Session 共用该入口。Coding 保留 LSP 发现、配置、工具身份和产品状态目录。首次使用仍在原有能力组件内执行延迟装配，原本共享的图发布与退役计入基线。

相对 `2983673fa`，Coding 和 Composition 各减少 9 行，分别为 61,543 和 7,310 行。Package 为 16,495 行。Harness 增加 35 行至 415,306，Hosting 为 14,577，其他生产 Python 为 165,139。系统生产 Python 增加 26 行至 656,565，增量用于共享交接及保留原 Coding 安装与清理入口的类型合同。测试源码持平。距两项目标还差 41,543 和 14,495 行。

Linux 受管回归 153 项通过。120 组父提交对照核对旧版与已围栏、启用和未启用、失败优先级、清理责任留存与 Worker 后续交接。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 及宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### Hosted 绑定键与身份投影去重

AppHost 合同层用同一个绑定键构造校验目录候选、路由交接、前台租约和 Coding 会话工厂，共替换六处字段组装。字段读取和原有比较仍位于各自的准入步骤。Coding Hosted 适配器直接把身份信封投影为 AppService 身份，旧目录模块入口沿用同一函数。曾验证把只读候选持有者移到 AppHost 的原型，公开方法的归属变化且引入额外绑定，最终保留原候选类型和生命周期。

相对 `9d2a63e48`，Coding 和 Hosted 组件各净减 11 行，Coding 为 61,532 行。Package 为 16,495 行。Harness 为 415,306 行，Hosting 为 14,577 行，其他生产 Python 净减 5 行至 165,134。系统生产 Python 净减 16 行至 656,549。测试源码持平。距 Coding 20,000 行和 Package 2,000 行上限还差 41,532 和 14,495 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux AppHost 路由、合同与前台所有权回归 63 项通过。Hosted 目录、SDK 和历史探针组合在父提交与当前源码中均为 79 项通过，43 项失败的测试 ID 完全一致，均为历史探针。对照确认身份信封投影的函数实现保持一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### Package 修复输出与原生 Worker 只读状态

CLI、TUI 和 RPC 沿用原 Harness Package Product 修复执行器。Package 合同层统一判断可公开的操作码与回退码，各入口沿用原请求校验、结果字段及退出行为。Linux Worker CLI 的只读状态交接由现有 Harness Native Worker 操作组件负责，在原作用域内打开、读取和释放 preview owner。Windows 沿原命令路径执行，两个 Coding 原生入口保留名义错误类型及产品准入。

相对 `ddcf3ad11`，Coding 与 CLI 各减少 16 行，Coding 为 61,516 行。Package 为 16,495 行。Harness 增加 28 行至 415,334，Hosting 为 14,577，其他生产 Python 为 165,134。系统生产 Python 增加 12 行至 656,561，增量提供共享只读交接及错误映射。测试源码持平。距 Coding 20,000 行与 Package 2,000 行上限分别还差 41,516 与 14,495 行。

Linux 受管回归 34 项通过、1 项跳过、1 项按原选择器排除，覆盖真实 Package handoff 重试、SDK 工作区替换、Worker CLI 和 RPC 修复输出。与父提交对照的 63 组错误码投影和 8 组只读状态生命周期轨迹一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### 本地发现的只读 Product 租约

现有 Harness Plugin Management 预览组件在同一个只读租约内打开 Product、应用既有数据类型分类、复核 epoch 并关闭租约。没有安装记录待分类时保持无 Product 打开操作。Coding 提供已批准的生命周期布局、旧版资源类型映射和制品验证器。原分类规则、错误降级及权限路径沿用既有实现。

相对 `a432a567b`，Coding 和 Plugin Manager 各减少 11 行，Coding 为 61,505 行。Package 为 16,495 行。Harness 增加 20 行至 415,354，Hosting 为 14,577，其他生产 Python 为 165,134。系统生产 Python 增加 9 行至 656,570。测试源码持平。距 Coding 20,000 行和 Package 2,000 行上限分别还差 41,505 和 14,495 行。

Linux 受管非 live 回归 254 项通过，覆盖真实本地发现、只读释放、目录替换及 native 回退顺序。与父提交的 12 组空输入、正常读取及失败释放轨迹一致。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### 旧版插件的审阅回放选项

现有 Harness Package Product 在内置插件、本地插件和已移除插件三条入口之间共用回放选项的构造。涉及本地移除时，对内置与本地 ID 取排序后的并集。Coding 继续提供产品历史的移除操作 ID，包含首条围栏上 Base 的特殊 ID。原快照、围栏校验、验收和重放事务本已归 Harness。

相对 `5d1e42a9d`，Coding 与 Package 各净减 4 行，分别为 61,501 与 16,491。Harness 增加 19 行至 415,373，Hosting 为 14,577，其他生产 Python 为 165,134。系统生产 Python 增加 15 行至 656,585，增量用于共享构造和记录类型约束。测试源码持平。两项行数差距分别为 41,501 与 14,491。职责复核采用本地架构方法 `0f9bd3f`。

Linux 受管回归通过 6 项，覆盖内置 Base 墓碑、本地迁移保留原内置选择及多个移除回执的重放。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### 旧设置的首次准入

删除两条已退出调用链的设置扫描转发。普通 Session 通过 Harness 的 `FreshProductBootstrap.select_session_workspace` 判定当前工作区的 Product 路线。离线首次切换复用 `FreshProductInputs.require_unopened`。两条路线共用设置和旧状态的扫描。保留旧导入路径、快照上下文管理器及仍有历史兼容验证的只读设置入口。相对 `0c2996a34`，Coding 和 Package 各减 12 行，分别为 61,489 与 16,479。Harness 415,373 行、Hosting 14,577 行、其他生产 Python 165,134 行，均持平。系统净减 12 行至 656,573，测试持平。职责复核采用本地架构方法 `0f9bd3f`。

重新核算 Package 的 188 个生产文件。按文件职责前缀初筛，Worker 109 文件、7,625 行，私有数据 31 文件、3,385 行，旧版与首次切换 33 文件、3,077 行，其他 15 文件、2,392 行。AST 对函数体内语句跨度去重并扣除首段文档字符串，各组分别为 840、693、546、464 行。这些跨度含已有共享调用和产品校验。四组合计 2,543 行，即使在估算中完整扣除，距 Package 目标仍差 11,936 行。后续须按整组入口、名义类型及绑定证明实际保留成本，优先检查哪些能随共享 owner 接管一起退出。旧版安装分类、验收快照、回执重放的执行均已在 Harness。

Linux 定向回归通过 25 项，覆盖设置捕获、旧工作区只读分类、普通 Session 拒绝旧配置、首次切换与重放、切换前拒绝写入。4 项 Windows 原生测试按现有平台条件跳过。Ruff、定向 mypy 和文档检查通过。

### 启动装配的插件实例引用

旧版 Base、Capability 和 Catalog 统一由 Harness 的实例记录生成初始 scope 引用。Catalog 直接用最终引用构造 preflight context。已有选择沿用原实例世代，Configuration、来源信任和批准仍由已有入口决定。同一 Catalog 计划的实例推导由两次收敛为一次。

相对 `b281dd1f1`，Coding 和 Composition 各减 7 行，分别为 61,482 和 7,303。Package 为 16,479。Harness 减 12 行至 415,361，Hosting 14,577 行和其他生产 Python 165,134 行持平，系统净减 19 行至 656,554。测试源码持平。距 Coding 20,000 行和 Package 2,000 行上限分别还差 41,482 和 14,479 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 定向回归 52 项通过，覆盖选择计划、Base 与 Capability 的真实启动、配置 Resource 的合并与发布、以及准备失败后的清理。Ruff、定向 mypy、包依赖事实与文档检查通过。原生 Windows 和 macOS 未执行。

### 本地发现共用 Catalog 投影

Harness 的本地发现流程直接调用已安装预览和启动预览使用的 Catalog 投影入口，消费同一类 Catalog 快照。Coding 继续指定本地发现启用的源类别。原工作区身份检查、两次设置读取与版本比较、安装证据复核和只读回退仍在本地发现的事务范围内。

相对 `7580f83cb`，Coding 和 Plugin Manager 各减 13 行，分别为 61,469 和 2,150。Package 为 16,479 行。Harness 增加 5 行至 415,366，Hosting 14,577 行和其他生产 Python 165,134 行持平，系统净减 8 行至 656,546。测试源码持平。距 Coding 20,000 行和 Package 2,000 行上限分别还差 41,469 和 14,479 行。

Linux 定向回归 74 项通过、5 项按原平台条件跳过。覆盖未围栏和已围栏发现、设置与来源变化、原只读预览冻结证据及 Catalog 架构契约。Ruff、定向 mypy、包依赖和文档检查通过，原生 Windows 和 macOS 未验证。

### Worker 历史的回执许可证明

Harness Worker 统一核对历史 allow 的决定摘要与回执引用，并核对 Plugin、Product scope、选择世代与撤销世代。Linux 审阅、Package GC、V2 切换和无副作用归档共用匹配函数。审阅按原策略要求唯一记录，并复用已有的精确回执查找。各入口保留原错误与权限检查，Windows 从其现有平台历史验证入口读取。

相对 `33019172e`，Harness 和系统生产 Python 各净减 8 行，分别为 415,358 与 656,538。Coding 61,469 行，其中 Package 16,479 行。Hosting 14,577 行，其他生产 Python 165,134 行。测试源码持平。距 Coding 20,000 行和 Package 2,000 行上限分别还差 41,469 和 14,479 行。

Linux 定向回归 131 项通过，1 项按原选择器排除。覆盖历史审阅和冻结兼容证据、V2 回执引用闭合、无副作用归档拒绝、实际 Worker Session 和 Package GC。Ruff、定向 mypy、包依赖事实与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### 私有备份过期的事件类型绑定

现有 Harness `ExpiryJournalTransitions` 负责解析过期日志的 wire 类型，Coding 提供原名义类型和独立的事件构造器。冻结回归证明两项绑定必须独立，事件构造失败时应留下原锁文件而不追加事件。相对 `d403f2eba`，Coding 和 Package 各减 4 行，分别为 61,465 和 16,475。Harness 增加 1 行至 415,359，Hosting 14,577 行和其他生产 Python 165,134 行持平，系统净减 3 行至 656,535。测试源码持平。

继续核对 Windows 时发现，过期预览通过 `_windows_arch_expiry_transaction` 借用 Restore 写事务。该入口获取 GC 写门，GC 写门在缺少锁文件时可以创建锁文件。独立 Restore 预览已有 `WindowsPrivateDataTargetAccess.hold_read`，可复用其非修复围栏。过期预览还需复用 Desired 的 `capture_read_only`，并让完成记录、独立确认和归档证明从已有状态目录读取，保持原锁顺序和暂存项拒绝行为。现有 `open_read_only_fenced_product` 只支持 POSIX，Windows 客户端仍走已安装 Product 应用入口。此边界仍待调整和原生验证。

最终版本 Linux 定向回归 82 项通过，覆盖 POSIX 过期确认、历史重放、事件构造失败和 Windows 日志合同。CLI 全链先前在 Linux 通过，最终版本复验覆盖受影响的日志与动作。原生 Windows 和 macOS 未执行。

### Windows 私有数据读取的原生状态句柄

Harness Windows epoch owner 为恢复预览和确认记录读取提供现有状态目录的只读借用。相对已固定的 control 目录打开，验证原 ACL 和已固定的目录身份，并在退出时复核 fence、释放句柄。Product 只读准入复用已有严格 epoch 观察，继续验证工作区和状态根；严格 epoch 重开本身校验已选 Store。过期预览的外层 Product 和 Restore 写事务仍待调整。此批只收敛读句柄和 fence 的证据保管。

相对 `e83cdeee7`，Coding 61,465 行，其中 Package 16,475 行。Harness 增加 23 行至 415,382，Hosting 14,577 行、其他生产 Python 165,134 行，系统生产 Python 增加 23 行至 656,558。测试源码增加 6 行用于接入描述符入口，原断言范围沿用。Linux 回归 64 项通过，18 项原生 Windows 用例按平台条件跳过。受控描述符检查覆盖目录缺失、只读打开标志、进出 fence、拒绝不匹配的固定身份和资源释放。原生 Windows 尚未执行。

### Windows 恢复预览的只读保管

已绑定 Product 上的恢复预览使用既有 Windows 租约协调锁和 GC 读门。缺少协调锁时拒绝读取，避免从预览创建协调文件。Store 绑定采用严格 epoch 观察，Desired 采用只读捕获，删除记录和安装根世代检查使用已绑定的状态路径。归档验证、目录身份检查以及锁和句柄释放顺序沿用原流程。写事务和 Worker 历史继续沿原保管入口。SDK 和 CLI 的外层 Product 打开仍需拆出 Windows 只读入口，归档过期预览也仍借用 Restore 写事务。

相对 `c472732f4`，Coding 和 Package 分别保持 61,465 与 16,475 行。Harness 增加 24 行至 415,406，Hosting 14,577 行，其他生产 Python 165,134 行。系统生产 Python 增加 24 行至 656,582。测试源码增加 17 行。距 Coding 20,000 行和 Package 2,000 行分别还有 41,465 与 14,475 行。

Linux 上 336 项既有私有数据、原生租约合同、Worker 历史对照和架构文档回归通过。6 项原生 Windows 用例按平台跳过，包括协调锁缺失时不得创建文件的断言。Ruff、定向 mypy、包依赖事实及文档轻量检查通过。

### Windows 归档过期预览与写入复核共用证明

Harness 的恢复历史读取层持有删除日志、恢复完成记录、发布记录与独立确认的读取及关联。Windows 归档过期预览从已有 Product 取得只读围栏和状态句柄，经同一份恢复证明和归档校验生成计划。过期的确认与执行沿原写事务重新使用该计划校验，同时保留写侧原先的 Desired State 读取策略。存量记录类型、确认顺序、阶段债务拒绝和恢复回放继续使用原实现。Coding 的两条路径共用原记录类型和路径绑定，SDK 和 CLI 的外层 Product 打开仍走已安装 Product 应用入口。

相对 `8be635d12`，Coding 和 Package 各增加 64 行，分别为 61,529 与 16,539。Harness 增加 57 行至 415,463，Hosting 14,577 行及其他生产 Python 165,134 行持平，系统生产 Python 增加 121 行至 656,703。成本包括只读历史接线、共用过期校验边界以及保留公开事务的记录配置，测试源码增加 21 行。距 Coding 20,000 行和 Package 2,000 行上限分别还有 41,529 与 14,539 行。

Linux 上 289 项现有回归通过，覆盖过期与恢复计划、原始回执字节和顺序、异常、阶段证据、安装根世代及故障重放。48 项原生 Windows 用例按平台跳过，7 项按原选择器排除。Ruff、定向 mypy 和文档轻量检查通过。

### Windows 两条公开预览的 Product 打开

SDK 和 CLI 的恢复预览、归档过期预览直接借用 Harness Package Product 的只读入口。原有 Windows epoch、Source Catalog 和已安装 Wheel 校验复用既有核验器，只读取已经存在的状态和 Source。打开时固定 Product 状态目录并校验备份拓扑和工作区身份。拿到原租约协调锁与 GC 读门后重读管理操作，任何待恢复的操作都会使预览拒绝。成功返回前再次核对原围栏及状态身份。实时恢复、确认与归档删除继续使用各自原有写入权限。Windows 删除预览、备份校验、状态和恢复确认校验仍需要分别核实各自外层路由。

相对 `339cf59d0`，Coding 增加 28 行至 61,557，全部位于 Package，Package 为 16,567 行。Harness 增加 110 行至 415,573，Hosting 14,577 行及其他生产 Python 165,134 行持平，系统生产 Python 增加 138 行至 656,841。测试源码增加 80 行用于 SDK 和 CLI 路由回归。距 Coding 20,000 行和 Package 2,000 行的上限分别还有 41,557 与 14,567 行。

Linux 平台上最终定向回归 109 项通过，48 项原生 Windows 用例跳过，7 项按原选择器排除。Ruff、定向 mypy、包级依赖事实和文档检查通过。

### Windows 恢复确认校验退出写入入口

SDK 与 CLI 重开独立确认时直接借用既有只读 Product。恢复确认校验和归档过期预览共用同一个恢复历史作用域，沿用租约、GC 读门和原生状态句柄，复核历史记录、发布证明及当前字节。具名 Restore owner 保有原校验入口并接到同一只读路径。新确认及实际恢复仍由原事务执行。

相对 `cf5aa2177`，Coding 和 Package 各增加 23 行，分别为 61,580 和 16,590 行。Harness 415,573 行、Hosting 14,577 行及其他生产 Python 165,134 行持平。系统生产 Python 增加 23 行至 656,864，测试源码增加 21 行。距离 Coding 20,000 行和 Package 2,000 行上限分别还有 41,580 与 14,590 行。

Linux 定向回归 158 项通过，覆盖 SDK 和 CLI 路由、恢复确认、过期和原有历史契约。48 项原生 Windows 用例跳过，7 项按原选择器排除。Ruff、定向 mypy 和文档检查通过。

### C01 旧管理态 Capability 计划编译

旧管理态的 Capability 装配直接调用现有 Harness Session 的 Product 计划所有者。Harness 配对已发布的包与来源凭据，从会话租约读取实例版本或生成初始实例引用，按原顺序构造来源信任快照，继承 Base 计划策略并合并 Tool owner。Coding 提供产品信任类别、策略版本、配置与权威上限，删除原单独编排函数。围栏态继续按已选 Store 的证据编译。32 组父提交对照核对了包与来源不匹配、实例版本选择、空配置、包排序和是否存在 Base 计划。

相对 `974e2361b`，Coding 减少 43 行至 61,537 行，全部来自 Composition，该组件现有 7,260 行。Package 保持 16,590 行。Harness 增加 54 行至 415,627 行，Hosting 14,577 行及其他生产 Python 165,134 行持平，系统生产 Python 增加 11 行至 656,875 行。测试源码行数持平。距离两项目标分别还有 41,537 与 14,590 行。

Linux 上 122 项 Composition、Catalog 及旧 Tool 绑定合同回归通过，另有 14 项实际启动和装配回归通过，159 项按定向选择器排除。最终源码复跑旧管理态与 Arch/LSP 装配的两个实际入口，均通过。Ruff、定向 mypy 和文档检查通过。未执行原生 Windows 与 macOS。

### C01 Catalog 从 Store 捕获到资源记录

Harness Resource Catalog 在完成已选 Store、实例和资源路径的原核验后，直接构造带正文摘要的资源记录。Base 编译、外部数据扩展和 Capability 合并共用该入口。Coding 保留原记录类型、字段验证及拒绝代码。32 组父提交对照核对了根路径、技能目录、缺失正文和来源不匹配，返回记录字段、摘要和异常一致。

相对 `2da0f815f`，Coding 减少 6 行至 61,531，全部来自 Composition，现为 7,254 行。Package 为 16,590 行。Harness 增加 10 行至 415,637，Hosting 14,577 行及其他生产 Python 165,134 行持平，系统生产 Python 增加 4 行至 656,879。测试源码持平。距两项上限分别还有 41,531 与 14,590 行。

Linux 上 117 项现有回归通过，覆盖实际 POSIX Store、Catalog 源、产品装配和冻结预览。Ruff、定向 mypy 与文档检查通过。原生 Windows 与 macOS 未执行。

### 首次采用的 Product 打开与重放

旧版 builtin、removed 和 disabled 的三个采用入口共用 Product Runtime 的应用打开绑定，并由现有 Harness Package Product 完成审阅受理、退出旧 Epoch、打开应用和重放。Product 打开失败仍发生在接受回执提交后。重试沿用原回执和 Desired 状态。Coding 保留三条公开入口、历史打开器导入、Windows 显式准入、产品错误、具体审阅类型和信任规则。旧版 builtin 墓碑复用 Harness 已有的摘要编码，保持原域前缀和字段顺序。Skill、Prompt 和 Theme 的受信所有者和报告顺序均从原有映射得到。

相对 `155eb0bb0`，Coding 与 Package 各净减 18 行，分别为 61,513 和 16,572。Harness 415,637 行，Hosting 14,577 行，其他生产 Python 165,134 行。系统生产 Python 净减 18 行至 656,861。既有 builtin 故障探针改接共用打开器，测试源码行数持平。距离 Coding 20,000 行与 Package 2,000 行上限分别还差 41,513 与 14,572 行。

Linux 上 19 项定向回归通过，覆盖冻结审阅、应用打开失败后的接受回执重放和已提交墓碑后的恢复。对照父提交的 212 组操作身份和 3 项信任映射一致。原生 Windows 用例在 Linux 上跳过，macOS 未执行。Ruff、定向 mypy 与文档检查通过。

### Windows Worker 载荷目录和标记格式

Harness Worker 私有载荷 IO 统一定义尝试目录、目录名校验、标记名和标记读取上限。Windows 物化和只读库存使用相同格式，Package Product 的启动复核、完整与不完整阶段审阅、崩溃恢复和退休沿用该定义。Coding 删除本地重复格式和无调用方的根检查绑定，保留名义类型、实际 Product 选择与限额。兼容的绑定操作保留原 slot 顺序，初次检查和恢复时的 ACL 检查仍按原阶段执行。职责复核采用本地架构方法 `0f9bd3f`。

相对 `3c4d4096f`，Coding 和 Package 各净减 16 行，分别为 61,497 和 16,556 行。Harness 增加 12 行至 415,649，包含共享声明、引入声明和保留历史 slot。Hosting 为 14,577 行，其他生产 Python 为 165,134 行，系统生产 Python 净减 4 行至 656,857。测试源码行数持平。距 Coding 和 Package 的行数上限分别还差 41,497 与 14,556 行。

Linux 上 501 项 Windows 合同回归通过，覆盖库存与句柄关闭、启动时原生调用顺序、残留阶段审阅和退休故障。两项原生 Windows 用例按平台条件跳过。Ruff、定向 mypy 和文档检查通过。

### Embedded Resume 的 Root 和 Epoch 准入

既有 Harness Agent Product Session Runtime 持有 Embedded Resume 的 Root 审批所有者、历史输入作用域和当前主体复核。初始化 Product Epoch 时在原时点复核 Root，首条输入准备前以只读方式复核已经选定的 Epoch，仍由原 Product Package 选择器执行平台操作。Coding 提供原摘要命名空间、产品错误和 Worker 效果接线，具体批准与效果收据继续由原所有者消费。职责复核采用本地架构方法 `0f9bd3f`。

相对 `e57776c5a`，Coding 减少 101 行至 61,396，全部来自 Runtime，该组件现有 492 行。Package 为 16,556 行。Harness 增加 128 行至 415,777，新增行用于持有 Root 准入、声明对 Product 选择器的既有调用和参数化产品错误。Hosting 为 14,577 行，其他生产 Python 为 165,134 行，系统生产 Python 增加 27 行至 656,884。测试源码行数持平。距 Coding 和 Package 两项上限分别还有 41,396 与 14,556 行。

Linux 的 Embedded Resume 定向回归 151 项通过，覆盖原始 Root、拒绝换绑、历史输入、首条输入及候选释放。CLI 入口另通过 9 项，SDK 兼容和 Session 适配通过 19 项。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

同批评估了将 Hosted 历史候选与 Resume 读视图转交给 AppHost 的方案。原型减少 Coding 32 行，系统增加 55 行，并改变了兼容探针检查的方法身份。撤回原型后抽查的 5 项探针仍在父版本上复现差异，其中包括来源标识和历史转交。Hosted 原型收益未计入。

### Session 启动回执与 Worker 预检

既有 Harness Resume Session owner 管理普通启动写回执和 Worker 启动前验证共用的锁，并在创建 Session 时判断除模型与思考级别记录之外是否已有历史。普通启动沿原 Writer 校验并发布一次，Worker 预检用同一回执合同且只读。恢复期间先复核激活尝试和已选运行时，再读取候选 Catalog 回执证据。Coding 保留已选 Product 计划与 Worker 绑定、回执的产品内容和既有 wire 格式。职责复核采用本地架构方法 `0f9bd3f`。

相对 `9ca707b7b`，Coding 减少 40 行至 61,356，全部来自 Session，该组件现有 2,580 行。Package 为 16,556 行。Harness 增加 50 行至 415,827，用于统一启动入口并接收产品事实。Hosting 为 14,577 行，其他生产 Python 为 165,134 行，系统生产 Python 增加 10 行至 656,894。测试源码行数持平。距 Coding 和 Package 的上限分别还有 41,356 与 14,556 行。

Linux 上 75 项定向回归通过，覆盖首次发布、并发单份回执、历史快照及 Resume 发布拒绝。最终源码复验通过 4 项，其中包括 Worker 准入拒绝。另通过 3 项架构边界检查与 5 个内存预检场景。原生已安装 Worker 测试按宿主运行时筛选器排除，未在原生 Windows 或 macOS 验证。Ruff、定向 mypy 和文档检查通过。

### Windows Worker 正常退休的 CLI 审阅与重放

现有 Harness Package Product 退休 owner 直接负责实时审阅、拒绝分类、读取已保存的审阅、确认比对和执行。CLI 的库存与审阅从同一个退休 owner 读取，Coding 继续绑定具体产品和崩溃恢复入口。按原顺序，只有实时审阅返回结算未证实的既有错误才读取已保存的审阅。GC 锁内的根身份复核、确认失败后禁止写入，以及原事务的受审文件范围继续由既有 owner 执行。

相对 `ce8bb3ce6`，Coding 减少 11 行至 61,345，Package 为 16,556 行。Harness 减少 4 行至 415,823，Hosting 为 14,577 行，其他生产 Python 为 165,134 行。系统净减 15 行至 656,879，测试源码持平。距 Coding 及 Package 上限分别还差 41,345 与 14,556 行。

复核 106 个 `product_worker_*.py` 文件的 7,499 物理行时，AST 函数与方法体的去重跨度为 839 行，含共享调用、配置构造与产品边界。Windows 前缀的 50 个文件占 3,179 行，其中函数与方法体跨度为 246 行。历史记录、名义类型及接线占库存的大部分。进一步评估整条链的可删量时，需要逐项证明历史公开值是否允许收敛，并分别核算 DTO 与共享机制，不能把库存行数计作可迁移量。

Linux 回归通过 166 项，43 项平台跳过、7 项按既有选择器排除。三个架构断言失败在隔离父提交中同样复现，涉及 HarnessWork 和 Harness 的 AI 导入，以及已有 Harness 内部循环依赖。CLI 的 8 个内存故障注入场景覆盖正常审阅、拒绝、重放和确认不匹配，并核对 GC 锁和根复核时序。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### Hosted 只读历史候选的认领与转交

现有 AppHost Canonical Transcript Catalog 按实际候选区分 Writer 和只读历史。只读历史由同一候选实现复用 canonical revision 复核，先确认目录仍接受操作，再核实发现时的来源 revision。转交时仍校验原显示类型并只转交一次。尚未转交的候选在显示关闭成功后才释放引用，失败时保留原显示供重试。Coding 提供原错误、公开候选和历史类型，以及恢复时使用的 Manager 和 Writer 工厂。

相对 `c1bd225c9`，Coding 减少 7 行至 61,338，全部位于 Hosted。Package 为 16,556 行。Harness 为 415,823 行，Hosting 为 14,577 行，其他生产 Python 增加 27 行至 165,161，全在 AppHost。系统生产 Python 增加 20 行至 656,899，测试源码行数持平。新增部分集中在候选的类型和状态边界，同时保留原公开方法签名。距 Coding 20,000 行和 Package 2,000 行分别还差 41,338 与 14,556 行。

Linux 上 21 项 Hosted Catalog、关闭与模型选择回归通过。31 项历史兼容探针在候选和隔离父提交上同为 23 项通过、同一组 8 项失败。现行公开类、构造签名、方法签名和声明的反射对照一致。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Arch 与 LSP 的 Provider 声明复用

两套内置插件在完成各自的配置校验后，使用 Plugin SDK 已有的 Provider 规格转换。契约范围、facets、依赖及权限排序由同一实现生成，原工厂和释放符号仍由插件声明。八组父提交对照核对了生成的完整规格和配置拒绝顺序。改动会更新两份内置插件源码的字节摘要，发布仍通过原有发行证据核验。

相对 `303654c20`，Coding 和系统生产 Python 均减少 20 行，分别为 61,318 和 656,879。Harness 为 415,823 行，Hosting 为 14,577 行，其他生产 Python 为 165,161 行，均持平。Package 为 16,556 行，测试源码行数持平。距 Coding 和 Package 的行数上限分别还有 41,318 与 14,556 行。

Linux 上 99 项既有测试通过，覆盖声明、安装、两种 Capability 的激活、普通 Session 装配和审批。另有一项检查调用形式的架构断言在候选和隔离父提交均失败。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Session 当前组合回执的事实汇总

现有 Harness Session 回执实现直接读取已选 Package、已绑定 Capability 的管理租约及原 owner 发布回执。沿用原先的优先级，先取 Base 计划，再取独立外部数据编译，最后取 Capability 计划。存在 Base 编译或已固定 Capability manifest 时，回执仍不回退到管理租约。普通启动和 Resume 通过同一个现有回执入口读取这些事实。Coding 提供原已选组合标识、Catalog 版本域与具体 Worker 激活回执。

相对 `a87193a6b`，Coding 减少 45 行至 61,273，Harness 增加 40 行至 415,863，Hosting 14,577 行和其他生产 Python 165,161 行持平。系统净减 5 行至 656,874，测试源码持平。Package 为 16,556 行。距 Coding 和 Package 上限分别还差 41,273 与 14,556 行。

256 组父提交组合对照核对 Base、外部数据、管理租约、已选 manifest 和 owner 发布回执的优先级与结果。既有回执的 Catalog 指纹及 Worker 序列化继续使用原投影。

Linux 上 68 项既有回归通过，覆盖启动回执、并发发布、Resume 发布及 Worker 缺失准入。三项现有装配边界测试通过，Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Session 预备图的 Worker 和工作区准入

Harness Session 的现有 Product 准入入口统一复核已选 Worker、原普通图、精确 Package 清单和当前工作区凭据。显式 Worker 首先执行原产品名义类型与回执检查，其后读取独立数据编译，再检查 Product 和工作区。普通启动和 Resume 都通过原 Session 构造取得固定选择。Coding 提供 Worker 与工作区名义类型，在运行时依次复核当前工作区、固定 Product 及实际激活的 LSP 代际。原 Coding 内部的独立准入模块退出。

相对 `3c1190c9e`，Coding 减少 53 行至 61,220，Harness 增加 24 行至 415,887，Hosting 为 14,577 行，其他生产 Python 为 165,161 行。系统净减 29 行至 656,845，测试源码持平。Package 为 16,556 行。距 Coding 和 Package 上限分别还差 41,220 与 14,556 行。

88 组父提交对照覆盖缺失 Worker 回执、外部编译不可用、错误 Product、工作区换绑和延迟代际的失败顺序，以及可接受的无 Worker 和原凭据路径。最终代码另核对 24 组 Worker 类型、原图和回执组合，确认先核对原图再拒绝缺失回执。

Linux 普通启动、Worker 准入与 Resume 发布的 135 项既有回归通过。合并缺失回执检查后的最终版本复验两项 Worker 准入，均通过。三项架构边界、Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Base Tool 和 Command 的装配准入

传统管理态和已围栏 Product 的 Base owner 统一通过现有 Harness Session 入口，从同一份编译结果复核作用域、查询精确注册包并绑定 owner 权威。找不到预期注册包时仍先拒绝，再检查已编译的 owner 快照。Harness Workspace 从已有设置读取外部工具策略、Shell 路径和命令前缀。Coding 提供保留的插件标识、注册键及具体 Tool 和 Command 类型。

相对 `c327d9055`，Coding 减少 31 行至 61,189，Harness 增加 27 行至 415,914，Hosting 为 14,577 行，其他生产 Python 为 165,161 行。系统净减 4 行至 656,841，测试源码持平。Package 为 16,556 行。距 Coding 和 Package 的行数上限分别还有 41,189 与 14,556 行。

Linux 上 39 项既有回归通过，覆盖真实围栏安装及启动、注册中断、发布失败回滚。工具设置交接后的最终版本复验 7 项通过。144 组父提交对照核对了准入错误、owner 快照和配置读取顺序。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### 首次装配与刷新共用 Catalog 投影

Harness Session 的现有保管层从同一路径选择已安装 Base、独立外部数据、Capability 的显式空快照或传统配置。已有 Base 的刷新继续使用固定编译时刻，传统路径继续按原时点读时钟并重建配置。两种路径在绑定适配器前读取禁用技能，沿用原输入收据与发布回滚。Coding 绑定规范的产品来源策略、设置入口及适配器，首次启动与刷新仍分别使用各自原有的外部数据策略。

相对 `3c72520bd`，Coding 减少 71 行至 61,118，Harness 增加 106 行至 416,020，Hosting 14,577 行，其他生产 Python 165,161 行。系统生产 Python 增加 35 行至 656,876。成本包含模块之间的编译输入合同和来源策略接线。Package 为 16,556 行，距 Coding 和 Package 的行数上限分别还有 41,118 与 14,556 行。

160 组父提交对照核对已安装与传统快照选择、显式空快照、来源策略、配置读取与时钟顺序。现有架构断言随同一个调用点迁移，测试源码增加 1 行。

最终源码通过 40 项 Linux 运行回归，覆盖普通启动、禁用 Base 的围栏选择、刷新和回滚。既有架构断言调整调用路径后，8 项架构检查通过。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### POSIX 备份过期的 Product 事务

CLI 和 SDK 通过原公开 Owner 使用 Harness Package Product 的 Installation 保管。它先验证已确认的计划，再持有原 Product 锁，按同一状态根打开过期日志和恢复证明，并在实际效果前重新验证 Product 绑定。Plugin Management 继续执行归档校验、重命名、删除和回执重放。Coding 保留 Arch 的批准、回执类型、日志格式和历史墓碑命名。

相对 `a802cc1ed`，Coding 和 Package 各减少 7 行，分别为 61,111 和 16,549 行。Harness 增加 27 行至 416,047 行，测试探针净增 6 行。Hosting 为 14,577 行，其他生产 Python 为 165,161 行。系统生产 Python 净增 20 行至 656,896 行，新增成本来自已有保管层接收归档和日志的类型合同。距 Coding 和 Package 的上限分别还差 41,111 行和 14,549 行。

Linux 上 27 项回归通过，包含 15 项原有故障与重放轨迹对照，以及 12 项实际 CLI 和 SDK 用例。Ruff、定向 mypy 与文档检查通过。原生 Windows 和 macOS 未执行。

### Resume 的只读历史快照

Harness Session 接手 Embedded 与 Hosted 共用的完整快照读取。它复用 Transcript 的源文件身份复核、内容摘要和严格分支解析，并关联启动回执与选定分支的激活记录。只读预览保留对未知版本和损坏激活事实的原有呈现。Coding 保留历史命名空间、Header 产品识别、读取上限、现有名义类型和公开入口。

相对 `9116dfd26`，Coding 减少 51 行至 61,060 行，Package 保持 16,549 行。Harness 增加 58 行至 416,105 行，Hosting 和其他生产 Python 分别为 14,577 和 165,161 行。系统生产 Python 增加 7 行至 656,903 行，包含共用流程的读入和投影合同。测试源码行数持平。距 Coding 和 Package 上限分别还差 41,060 行和 14,549 行。

Linux 上 50 项既有回归通过，覆盖只读历史、激活计划、Writer 准入和 Hosted 模型选择。252 组父提交对照核对了读取顺序、异常优先级、分支结果和回执冲突。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### Resume 历史扫描与输入查询共用 Transcript 编解码

现有 Transcript 的 Resume 记录编解码直接执行同步投影、协作式扫描和输入定位。Writer 接入同一实例，删除 Coding 的扫描转接类和一组内部协议。只读入口沿用同一历史格式。输入定位仍完整扫描选定分支，后续未知版本继续使早先匹配失效，提交状态由原 Writer 验证。

相对 `7db6e8982`，Coding 减少 55 行至 61,005 行，其中 Resume 减少 35 行，Session 减少 20 行。Package 为 16,549 行。Harness 增加 8 行至 416,113 行，Hosting 和其他生产 Python 分别为 14,577 行和 165,161 行。系统生产 Python 净减 47 行至 656,856 行。测试源码持平。Coding 和 Package 距上限分别还差 41,005 行和 14,549 行。

Linux 上 110 项既有回归和 3 项 Transcript 架构检查通过。覆盖历史分支、未知版本、Writer 输入回执和恢复后的发布。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### Worker Resume 父意图与 C5 结算绑定

现有 Harness Worker 在父意图登记与结算绑定之间共用回执身份、作用域及协议摘要校验。结算绑定继续额外核对 Session 身份，并在原锁内保留唯一的 C5 owner。Coding 删除原构造与绑定转接，保留公开类型、产品错误和意图版本规则。

相对 `ddcfec24b`，Coding 和 Package 均减少 16 行，分别为 60,989 和 16,533 行。Harness 增加 8 行至 416,121 行，Hosting 和其他生产 Python 分别为 14,577 行和 165,161 行。系统生产 Python 净减 8 行至 656,848 行。测试源码持平。距 Coding 与 Package 上限分别还差 40,989 行和 14,533 行。

Linux 上 130 项既有回归通过，覆盖 Worker 父意图登记与回执丢失、精确结算及 Embedded Resume。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### Workspace 准入与分支摘要接线

独立 Workspace CLI 和 multiagent worktree 租约复用 Harness Git Workspace 的工作目录校验。租约继续在首次访问时打开原 Git 管理器，Coding 保留状态目录与 checkout 布局。会话分支摘要删除一层转接，在调用时使用现有 Coding 摘要 Profile 接口，再由 Harness Transcript 执行。

相对 `d01860955`，Coding 减少 17 行至 60,972 行，其中 Session 减少 18 行，Workspace 因引入共享校验增加 1 行。Package 为 16,533 行。Harness 增加 6 行至 416,127 行，Hosting 和其他生产 Python 分别为 14,577 行和 165,161 行。系统生产 Python 净减 11 行至 656,837 行。测试源码持平。距 Coding 和 Package 上限分别还差 40,972 行和 14,533 行。

Linux 上 34 项既有回归通过，覆盖 CLI 列表与交接、worktree 保留与取消、分支摘要提交、覆盖和取消。分支摘要保留会话创建后替换执行器的原有行为。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### CLI 模型引用解析

常规启动、恢复后会话配置和多代理命令直接使用 Harness CLI 的模型引用解析。启动仍在资源选项准备后解析显式模型，恢复后仍由原入口按当前注册表应用模型。Coding 保留脚本模型和产品启动规则。精简参数对象继续允许缺少模型或 Provider 字段。

相对 `e155aaeb0`，Coding 减少 16 行至 60,956 行，全部在 CLI。Package 为 16,533 行。Harness 增加 13 行至 416,140 行，Hosting 和其他生产 Python 分别为 14,577 行和 165,161 行。系统生产 Python 净减 3 行至 656,834 行。测试源码持平。距 Coding 和 Package 上限分别还差 40,956 行和 14,533 行。

Linux 上 42 项既有回归通过，涵盖 CLI 启动、恢复模型及多代理模型选择。Ruff 和文档检查通过。定向 mypy 对照得到与父提交相同的 43 条既有诊断。原生 Windows 和 macOS 未执行。

### CLI 固定计划提交与终端结果

Coding 的固定 MethodPlan 提示入口直接复用已有 HarnessWork Session 提交接口。Work owner 统一验证计划步骤并执行前后回调，按原时点读取 Session 身份。普通提示和固定计划的终端失败投影共用 HarnessTUI 的同一个实现。Coding 保留终端呈现和模型准备策略。

相对 `51b1e9cdf`，Coding 减少 9 行至 60,947 行，Package 为 16,533 行。Harness 和 Hosting 分别为 416,140 行及 14,577 行。其他生产 Python 净减 2 行至 165,159 行，其中 HarnessWork 增加 5 行，HarnessTUI 减少 7 行。系统净减 11 行至 656,823 行。测试源码持平。距 Coding 和 Package 上限分别还差 40,947 行和 14,533 行。

Linux 上 41 项既有回归通过，覆盖普通提示、失败呈现、固定计划及工作记录。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### Windows 私有数据恢复历史的只读保管

恢复确认复核与备份过期预览共用 Harness Package Product 的历史保管。由现有目标访问组件取得只读围栏、借用现存状态描述符，并在释放描述符和围栏前关闭历史视图。Coding 保留 Arch 的回执类型、字段、目录约定和产品接线。写入、恢复和清理仍从原写入事务获得权限。

相对 `8b905d156`，Coding 和 Package 各减少 10 行，分别为 60,937 和 16,523 行。Harness 增加 19 行至 416,159 行，Hosting 为 14,577 行，其他生产 Python 为 165,159 行，系统生产 Python 增加 9 行至 656,832 行。本批归位的是两条既有读链的句柄寿命。测试源码持平。

Linux 上现有私有数据回归与历史轨迹共 63 项通过，其中 44 项核对两条 Windows 预览的正常、失败和关闭路径。Ruff、定向 mypy 和文档检查通过。原生 Windows 尚待验证。

### 独立 CLI 命令的解析入口

LSP 状态与诊断、AppHost canary、Git 工作区和机器资源命令共用现有 Harness CLI 解析器。解析器处理使用说明、帮助退出和文本／JSON 格式参数。各命令继续决定命令路径、工作区、权限及业务输出，AppHost 仍按原路径延迟加载。

相对 `9291377b8`，Coding 减少 17 行至 60,920 行，Package 为 16,523 行。Harness 减少 2 行至 416,157 行，Hosting 为 14,577 行，其他生产 Python 为 165,159 行，系统净减 19 行至 656,813 行。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上，最终源码的四条 CLI 入口和 Harness Profile 测试通过 32 项，导入边界和 AppHost 快速入口定向验证通过 3 项。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### AppHost 前台与 Worker 的 Product 绑定

前台 Session、Worker 候选与 Coding Profile 共用 AppHost 的绑定读取及类型校验。前台 Session 和 Worker Runtime 复用同一份绑定视图实现，Profile 继续只获得绑定键和数据，关闭由原 Session 或 Worker owner 负责。AppHost 路由仍通过静态接口复核来源。Coding 保留产品标识、Worker 回执和已占用执行权的准入，以及原错误类型。

相对 `2fc0884a6`，Coding 减少 28 行至 60,892 行，Package 为 16,523 行。Harness 和 Hosting 分别为 416,157 行及 14,577 行。其他生产 Python 增加 1 行至 165,160 行，增量在 AppHost。系统净减 27 行至 656,786 行。测试源码持平。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 81 项现有回归通过，覆盖 AppHost 路由、Profile 挂接和分离、前台 Session、Worker 回执、回滚和失败释放。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### Resume 历史与 Writer 的 Profile 解码

只读历史预览和 Session 恢复共用现有 Harness Transcript Profile 读取逻辑。该 owner 按原顺序解码 Runtime 和 Capability 快照，拒绝其他 Product 的身份，并保留只读预览与恢复各自的错误信息。Coding 继续提供历史元数据键和组合来源说明。

相对 `3aad7446b`，Coding 减少 19 行至 60,873 行，Package 为 16,523 行。Harness 增加 18 行至 416,175 行，Hosting 为 14,577 行，其他生产 Python 为 165,160 行，系统净减 1 行至 656,785 行。相对远端 main `d5192a624`，Coding、Package 和系统分别少 17,037、6,556 和 807 行。测试源码持平。

Linux 上 160 项现有回归通过，覆盖只读历史、Session 恢复、Writer 能力及接管。50 组父提交对照核对两类元数据的缺失、空值、有效值、格式错误和外部 Product 身份，比较了返回值、错误类型及信息。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### Windows Worker 后端候选与当前 Product 的复核

Windows Worker opt-in、后端审阅、批准 journal、安装、读取和 closure reader 共用 Harness Package Product 的候选校验。安装和读取由既有后端 owner 在事务前复核当前 GC 权威，读取保留原错误映射范围。Coding 保留产品标识、公开记录类型、错误类和 Wheel 预算。Windows receipt 与 POSIX 流程各自使用原生保管。

相对 `c44103b20`，Coding 和 Package 各减少 21 行，分别为 60,852 和 16,502 行。Harness 增加 15 行至 416,190 行，Hosting 为 14,577 行，其他生产 Python 为 165,160 行，系统净减 6 行至 656,779 行。测试探针净增 5 行，用于在共用 owner 处注入平台事实并保留旧探针入口。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 37 项既有回归通过、1 项平台跳过。当前和父提交的 80 组后端故障轨迹逐项相同。固定历史夹具的 67 组差异在父提交复现，保留原夹具。Ruff、定向 mypy 和文档检查通过。原生 Windows 待验证。

### Package 事务共用经校验的日志投影

Harness Package Lifecycle Journal 在原事务锁内从同一快照返回请求和状态。交接、事务持有、载荷获取与重新获取、闭包执行、暂存发布与恢复、旧版收养接入这条读取路径。只读检查沿用原共享锁和禁止修复的读取策略。Retention Handoff 在验证历史时生成当前回执索引，重复提交仍按有序历史判断。

本批复用本地提交 `550e3cf9e`，并将同一读取路径接到另外七处已有调用。相对 `3f8f4c731`，Coding 为 60,852 行，Package 为 16,502 行，Harness 净减 8 行至 416,182 行，Hosting 为 14,577 行，其他生产 Python 为 165,160 行，系统净减 8 行至 656,771 行。测试源码无变化。

Linux 上 390 项现有回归通过，覆盖日志、事务、保留交接、暂存和恢复，以及 Coding 的旧版安装与切换。Ruff、定向 mypy 和文档检查通过。现有 PLC9b 架构契约 46 项通过，入口和效果两份清单及 Worker 历史导入清单各有一项失败。三项均在隔离父提交以相同差异复现。原生 Windows、macOS 和宿主运行时专项未执行。

### Windows Worker 清理证据与剩余规模

Harness Worker 的 Windows 清理证据统一拒绝从当前运行证据推断换启动周期后的 Job 缺失，或推断已登记租约过期。Coding 保留原证据身份、回执 owner 和产品接线。完整、部分、未启动和崩溃四条退休事务已由现有 Harness Package Product owner 执行。

相对 `6f2a66161`，Coding 和 Package 各减少 7 行，为 60,845 和 16,495 行。Harness 增加 6 行至 416,188 行，Hosting 14,577 行，其他生产 Python 165,160 行，系统净减 1 行至 656,770 行。测试源码无变化。Linux 上清理证据、恢复、各退休分支和产品激活共 127 项现有回归通过。Ruff、定向 mypy 和文档检查通过。原生 Windows 和宿主运行时专项未执行。

50 个 Windows Worker Package 文件剩余 3,151 行，其中去重后的函数体语句物理跨度为 238 行，函数体外导入为 863 行。整个 Package 的 188 个文件中，函数体跨度为 2,523 行，函数体外导入为 4,017 行。统计排除了函数文档字符串。它包含本地包装函数以及可能必须保留的实现，供判断迁移上限，不能作收益统计。即使所有 Package 函数体都能退出，仍有 13,972 行源代码需要审视，其中包括产品接线、历史类型、导入和模块级声明。下一轮沿现有调用及历史解码逐组核实类型和入口身份。仅有内部消费者的绑定优先合并，公开签名和历史名义身份先用对照证据冻结。

达到 Package 2,000 行后，Coding 仍需从其他组件再减 26,350 行。Hosted、Composition、Adapters 分别为 7,740、7,033、5,415 行，应按完整能力并行盘点；Coding 的编辑、代码工作流和产品信任边界仍作为保留约束。

### Hosted 写入候选的模型与标题

AppHost 的既有候选在 Writer 保管期间解析已有会话记录的模型。新 Session 的清理先交给候选，再写入解析后的模型和思考等级，最后才交给 Live Binding。公开的 Coding Hosted Session 继续使用原入口。GUI 连续性标识的默认标题判定和标题提示移到 AppHost，与实时生成和历史展示共用。Coding 保留产品工厂、产品权限和运行时配置。

相对上节，Coding Hosted 减少 25 行至 7,715 行，Coding 为 60,820 行，Package 16,495 行，Harness 416,188 行，Hosting 14,577 行。其他生产 Python 增加 13 行至 165,173 行，系统净减 12 行至 656,758 行。含上节 Windows Worker 的同批改动相对 `6f2a66161` 共减少 32 行 Coding 和 13 行系统生产 Python。测试源码无变化。

Linux 上 Hosted 会话、标题、模型、Writer 保管与 AppHost 边界共 81 项通过、1 项跳过。最终源码复验模型、标题及失败回收 8 项通过。Ruff、定向 mypy 和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

同口径统计全部 461 个 Coding Python 文件，函数体语句物理跨度为 23,436 行，函数体外导入为 10,377 行。即使所有函数体都能退出，距 20,000 行仍差 17,384 行。需要同时核对模块级绑定、类型和导入的实际消费者。Composition 的 `bootstrap.py` 仍有 2,126 行，其中函数体跨度 1,398 行，下一轮优先核对普通创建与 Resume 的 Package factory 交接、构造后发布及失败回收。

### 普通 Runtime 的 factory 交接与 Resume 的选择校验

普通 Runtime 通过既有 Harness Session 准入 owner 保管应用借出的 factory。先检查 Writer 的未结 Resume，再借用 factory 并构造 Session。未交接的 factory 在同一范围内回收。Resume 的两个阶段继续分别校验，从打开 Writer 前到构造候选都由既有 Harness Package Product 判断原应用 owner 和所选 Worker。Coding 提供具体产品类型、配置、factory 来源及构造器。

相对 `c04f1ff25`，Coding 净减 33 行至 60,787 行，其中 Composition 净减 22 行至 7,011 行，Resume 净减 11 行至 2,543 行。Package 为 16,495 行。Harness 增加 14 行至 416,202 行，Hosting 14,577 行，其他生产 Python 165,173 行，系统净减 19 行至 656,739 行。测试源码净减 2 行，原有 Writer 拒绝断言沿用。职责复核采用本地架构方法 `0f9bd3f`。

320 组父提交对照覆盖无 owner、无效 owner、正确及派生 owner、Worker 开关与插件名，返回值、异常类型及消息完全一致。普通 factory 另有 7 组父提交轨迹，覆盖拒绝、借用、构造、回收错误与中断，调用顺序和失败附注一致。Ruff、定向 mypy 和文档检查通过。

Linux 上普通启动、Resume Writer、候选构造与发布回归 211 项通过。最终源码对 Application owner、Worker 选择及 Plugin parent 复验 31 项通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Plugin Manager 配置来源读取与投影

Harness Plugin Management 承接普通 CLI 启动和只读管理查询的配置来源读取、校验、身份冲突和投影。Coding 仍声明产品 scope、设置接口、错误类型和错误码。旧名义类、构造参数、字段和 slots 保留。只读端继续走原端口限权，fenced Product 的来源继续由其既有 Catalog owner 读取。

相对 `b51a5a6ed`，Coding 和 Plugin Manager 各净减 31 行，分别为 60,756 和 2,119 行。Package 为 16,495 行。Harness 增加 44 行至 416,246 行，Hosting 为 14,577 行，其他生产 Python 为 165,173 行。系统增加 13 行至 656,752 行，增量来自共用流程的产品绑定声明与必要的错误转换。测试源码持平。

Linux 上 CLI、Continuity 和配置来源投影回归通过 84 项、平台跳过 5 项。构造签名、字段、slots 和 6 种 pickle 协议验证通过。Ruff、定向 mypy 和文档检查通过。

fenced CLI、SDK 与 RPC 管理重放定向回归 5 项通过。既有架构检查 2 项通过，Continuity 旧源码位置的断言在隔离父提交以相同错误复现。原生 Windows、macOS 和宿主运行时专项未执行。

### Plugin 管理与 POSIX 备份 SDK 共用工作区身份

Harness Workspace 为管理读 SDK、管理命令 SDK、POSIX 私有数据备份 SDK 共用已有的工作区身份复核。捕获与复核使用同一份直接目录观察，错误继续由各 SDK 按原类型和错误码映射。各路仍按原顺序捕获身份、检查 Product 围栏、取得端口或释放 owner。Windows 候选依照原有单独的身份及错误语义。

相对 `8c8eaeb4e`，Coding 减少 15 行至 60,741 行。Plugin Manager 减少 9 行至 2,110 行，Package 减少 6 行至 16,489 行。Harness 增加 13 行至 416,259 行，Hosting 为 14,577 行，其他生产 Python 为 165,173 行，系统净减 2 行至 656,750 行。测试源码无变化。

10 组父提交对照核对存在、缺失、替换、链接、普通文件及自定义读取的结果、异常类型和原因。三个 SDK 的构造签名、字段、slots 和共 18 组 pickle 往返通过。Ruff、定向 mypy 与文档检查通过。

Linux 上 Workspace、管控 CLI、备份和修复 SDK 回归 72 项通过、5 项跳过。实际 fenced CLI、SDK 与 RPC 回归 11 项通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Package 修复的同步和异步 SDK 入口

CLI 和 TUI 直接用同一同步 SDK 入口，RPC 继续使用异步 SDK。两条 SDK 路径统一调用现有 Harness Package Product 修复 owner，删除原同步与异步两层私有转发。CLI 的版本读取顺序、SDK 参数、动作准入、工作区复核和回放权限沿用。失败探针改在真正的 Product 应用打开处注入，正常 SDK 入口覆盖原失败断言。

相对 `835ebd26b`，Coding 净减 38 行至 60,703 行，其中 Package 减少 29 行至 16,460 行，CLI 减少 9 行至 4,444 行。Harness 416,259 行，Hosting 14,577 行，其他生产 Python 165,173 行，系统净减 38 行至 656,712 行。测试源码行数持平。

Linux 上修复 SDK、TUI 和 RPC 定向回归通过 16 项。客户端和结果数据类的构造字段、slots、方法签名与父提交一致。检查和结算结果共 12 次 pickle 往返通过。Ruff、定向 mypy 和文档检查通过。

真实 fenced Product 跨运行时回放先通过 41 项。初跑的另外 7 项在旧 CLI 模块上的故障注入点失效，改到 SDK 实际打开 Product 的位置后，原有全部 7 项断言通过。原生 Windows、macOS 和宿主运行时专项未执行。

重新核对剩余实现量。Package 的 `product_worker*` 文件为 7,455 行，函数体物理跨度为 821 行。`private_data*` 文件为 3,174 行，函数体跨度为 649 行。Composition 的 `bootstrap.py` 为 2,104 行，函数体跨度为 1,386 行。后续优先核对 C01 的能力装配与失败释放，Package 同时按已有 owner 接管的完整接口核查旧绑定是否仍有真实消费者。这里的函数体跨度包含包装和必须保留的规则，作为排序证据，实际迁移量以交接完成后删除的源码为准。

### 启动发布从已准备的 Capability 选择 Tool 模式

Harness 的现有 Workspace Plugin 绑定根据已准备的 Provider authority 选择 Tool 模式，然后沿原路径绑定能力和 Base。Coding 提供 LSP 与 Arch 的配置模式。保留未知能力的拒绝顺序、发布顺序和未交付时的清理。

相对 `87a41d405`，Coding 和 Composition 分别为 60,690 和 6,998 行，各净减 13 行。Package 为 16,460 行。Harness 增加 8 行至 416,267 行，Hosting 为 14,577 行，其他生产 Python 为 165,173 行，系统净减 5 行至 656,707 行。测试源码无变化。

Linux 定向启动回归 15 项通过，Resume 与架构回归 25 项通过。48 组父提交对照覆盖模式选择、发布顺序和异常。Ruff、定向 mypy 和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Worker 历史与恢复剩余职责

以 `3738834b4` 为准，Package 的 188 个 Python 文件为 16,460 行，包含 319 个顶层类。按 AST 对函数体语句的物理行跨度去重，排除首个文档字符串、单独的 `pass` 和 `...`，函数体覆盖 2,508 行。Worker 的 106 个文件为 7,455 行，函数体覆盖 819 行，包含 185 个顶层类。该计数包含产品规则和共享调用，用于区分实现与兼容面的规模。

| 调用入口 | 当前执行 owner | Coding 的剩余职责 |
| --- | --- | --- |
| Linux CLI 已注册尝试恢复及 C5 结算 | Harness Package Product 的 `_linux_worker_recovery`，重开证据、逐步修复 lease 和载荷并结算 | 原 RecoveryBindings、错误类型、记录和入口 |
| Windows CLI 崩溃恢复 | `WindowsProductWorkerCrashRecovery.recover`，重审每阶段证据后依次结算 Supervisor、native、lease、载荷和 C5 | 选择 Product、运行平台及记录类型 |
| Windows 持久历史与切换预检 | `WindowsProductWorkerHistoryCommands` 与 `read_windows_product_worker_persisted_bases`，复核固定文件、围栏和重读结果 | 六类 Base、checkpoint 与 marker 的原名义类型和编解码绑定 |

剩余 Package 行数比目标高 14,460 行。即使删掉所统计的全部 2,508 行函数体，Package 仍有 13,952 行。要逼近 2,000 行，后续按完整公开面核查，结合生产消费者、历史模块路径和记录兼容验证，再判断能否退出一整组类型、导入及接线。Windows 的恢复与切换未获原生验证，本批仅核对当前源码的调用边界。

对这 106 个 Worker 文件核对静态导入后，组外生产源码直接使用其中 34 个，涉及 9 个调用文件。测试直接引用 105 个。其余模块仍可能经组内调用、历史别名和动态查找触达。下一批先从这 34 个入口沿恢复、回执和启动链追到各自的真实 owner，核查哪些组内路径可以随整条链一起退出。

Linux Worker 状态查询删去只供测试使用的 CLI 私有别名。三个状态复核用例直接调用 CLI 当前使用的 Harness operator。Coding 和 CLI 各减 1 行，分别为 60,689 和 4,443 行，Package 为 16,460 行。Harness 为 416,267 行，Hosting 为 14,577 行，其他生产 Python 为 165,173 行，系统净减 1 行至 656,706 行。测试源码行数持平。四项状态查询回归通过，包括未围栏工作区的只读拒绝。

### Linux Worker 的普通 Session 与显式查询共用 Supervisor 退出判断

普通 Session 和显式查询的持有方统一调用现有 Worker Supervisor，健康时走原协议关闭，启动未完成时按原错误码围栏，终态直接返回。各调用方仍按原有顺序交接 Session、Hosting、载荷和 C5 的清理。显式查询复用原 POSIX 启动端口的共同声明，保留从当前产品重读 native material 的检查。Coding 启动直接使用传入的工具注册表。

相对 `3738834b4`，合计 Coding 减少 2 行至 60,688 行，其中 CLI 和 Composition 各减 1 行。Package 为 16,460 行。Harness 减少 10 行至 416,257 行，Hosting 为 14,577 行，其他生产 Python 为 165,173 行，系统净减 12 行至 656,695 行。测试源码行数持平。

Linux 上 Supervisor、Provider 交接和显式查询及清理回归 28 项通过，Coding 启动回归 16 项通过，Worker 与 Hosting 边界检查 10 项通过。16 组父提交对照逐项比较两条旧路径的所有 Supervisor 状态、调用选择、围栏错误码及异常传播。Ruff、定向 mypy 与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Hosted Resume 的模型设置准入归 AppHost 控制

AppHost 的现有 Deferred Session Control 在转换锁内捕获原 AppService subject，统一复核关闭状态、附件身份和原始历史源。Coding 提供历史源检查和当前产品 Plan 的 Writer 打开方式。在 Plan 准备完成后和持有 Writer 时，仍调用同一个准入检查。模型和推理级别的验证、记录追加、历史刷新及 Writer 回收继续由现有 Harness Transcript 操作执行。

相对 `065f3efc0`，Coding 和 Hosted 各减 3 行，分别为 60,685 和 7,712 行。Package 为 16,460 行，Harness 为 416,257 行，Hosting 为 14,577 行。其他生产 Python 在 AppHost 增 15 行至 165,188，系统增加 12 行至 656,707。既有架构测试的私有实现清单补记前序批次已经新增的 AppHost 前台启动模块，测试源码增加 1 行。

Linux 上 Hosted 模型、启动与目录回归 22 项通过，已有 AppHost 架构检查 21 项通过。模型回归覆盖附件替换后拒绝写入、历史修订持久化和第一次输入的幂等重放。Ruff、定向 mypy 和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### CLI 提示与 HarnessWork 共用首条消息的上下文规则

现有 SessionWorkTurn 统一决定首条提示保留哪些图片和 Method/Work 元数据，续问构造成普通文本轮次。CLI 和 Work 执行器共用该规则。CLI 按原顺序逐条提交和渲染，独立 Work 记录照旧。Work 执行器的首条回调继续收到原 Turn 实例。

相对 `e6736e683`，Coding 和 CLI 各减 5 行至 60,680 和 4,438 行，Package 为 16,460 行，Harness 为 416,257 行，Hosting 为 14,577 行。其他生产 Python 在 HarnessWork 净增 6 行至 165,194 行，系统净增 1 行至 656,708。测试源码无变化。

CLI 提示、Plain Host、Channel 和 HarnessWork Session 共 22 项回归通过，原有 CLI Work 边界检查 1 项通过。最终版本复验 CLI、HarnessWork 和边界检查 12 项通过。额外本地验证确认完整 Work 事件流中只有首条提示携带 Method 元数据。Ruff、定向 mypy 和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### 两平台的备份保留查询共用过期记录

Harness Package Product 直接读取现有备份过期事件，并从事件取得 Plan 和确认来计算墓碑名。POSIX 与 Windows 的 Coding 备份查询直接提供同一个命名函数，移除了分别拆解事件的适配和 Harness 内重复定义的记录接口。墓碑标识、保留投影、读围栏及各平台核验顺序沿用原行为。

相对 `b244b6ea6`，Coding 和 Package 各减 2 行，分别为 60,678 和 16,458 行。Harness 减 9 行至 416,248 行，Hosting 为 14,577 行，其他生产 Python 为 165,194 行。系统净减 11 行至 656,697 行。测试源码无变化。

Linux 上 POSIX 备份保留、过期日志与拓扑回归通过 92 项，Windows 过期投影、日志、owner 及恢复中可在 Linux 执行的用例通过 8 项。Ruff、定向 mypy 和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Package 应用候选准入归现有 Harness owner

Harness Package Product 在现有应用打开和工作区选择构造中复用候选开关的显式类型校验。直接打开应用仍先检查 Worker 开关，再检查 Windows 开关，然后处理 Windows 原生准入，随后才解析布局和打开 epoch。工作区选择构造继续先检查 Windows 开关。Coding 沿用原入口和类的构造参数，提供产品标签、布局及原有绑定。

相对 `f4a9a038e`，Coding 和 Package 各减 20 行，分别为 60,658 和 16,438 行。Harness 增 18 行至 416,266 行，Hosting 为 14,577 行，其他生产 Python 为 165,194 行，系统净减 2 行至 656,695 行。测试源码无变化。

29 项 Package 切换、修复和工作区兼容回归通过。10 项受测生命周期用例均已通过，其中两项初跑发生子进程握手超时，单独串行复验通过，父提交也复现其中一项超时。18 组父提交对照覆盖构造签名、两项非法参数的拒绝优先级、Windows 准入门以及打开和交接轨迹。2 项既有职责边界检查通过，另 1 项的 ExtensionRunner 循环导入在隔离父提交复现。Ruff、定向 mypy 和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Extension Runner 导入与 Profile 字段收敛

修复前序架构检查复现的循环导入。共享 Runner 可以先加载 Agent hooks，Agent 包延迟解析原 Runner 子类，保留公开导出、类身份及 Loader 选择。Coding 的名义 Profile 类型直接继承 Harness 的冻结字段，保留原构造和 pickle 路径。

相对 `816e96337`，Coding 和 Composition 各减 4 行，分别为 60,654 和 6,993 行。Package 为 16,438 行。Harness 增 19 行至 416,285 行，Hosting 为 14,577 行，其他生产 Python 为 165,194 行。系统增加 15 行至 656,710，增长来自解除循环导入并保留包级导出的兼容实现。测试源码无变化。

Extension 与 Coding Profile 回归 99 项通过。既有架构检查 6 项通过，包含此前独立运行失败的 Harness Product Runtime 检查。四种新进程导入顺序保持公开 Runner 类身份、继承与 Loader 绑定。父提交对照覆盖 Profile 签名、字段、类型、repr 和冻结赋值，六种 pickle 协议保持原名义类型。Ruff、定向 mypy 和文档检查通过。

### Session 刷新前的插件管理版本核对

Harness Session 的插件生命周期组件根据现有管理快照选择首个需要重启的插件，并构造钉住版本变化的诊断。按原顺序完整读取 Capability 的管理变化，再决定是否读取基础插件。Coding 保留诊断代码、异常类型和文案，只有管理状态允许时才继续刷新资源。

相对 `69894ade8`，Coding 与 Session 各减 16 行，Coding 剩 60,638 行，Package 为 16,438 行。Harness 增 40 行至 416,325，Hosting 为 14,577 行，其他生产 Python 为 165,194 行，系统增 24 行至 656,734。新增行数来自现有生命周期 owner 接收两组管理快照、投影重启诊断及保留产品错误所需的接线。测试源码无变化。

Linux 上 Session 资源刷新、Catalog 刷新和插件钉住版本相关回归 49 项通过。与父提交逐项对照 9 条刷新轨迹，覆盖无变化、无租约、基础插件变化、Capability 优先、读取失败与诊断失败。Ruff 和定向 mypy 通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Hosted Worker canary 复用同一个尝试生命周期

Coding canary 直接继承现有 Harness Worker 的构造和启动、回滚、恢复、关闭操作，删除了完全转发的子类方法。初次选择及后续状态更新共用回执指纹与尝试身份投影。Coding 保留名义状态类型、产品错误和入口规则。调用参数及结果保留，内部类继承的方法类型注解来自 Harness。

相对 `0e33311b9`，Coding 与 Hosted 各减 81 行，Coding 剩 60,557 行，Hosted 为 7,631 行，Package 为 16,438 行。Harness 增 40 行至 416,365 行，Hosting 为 14,577 行，其他生产 Python 为 165,194 行，系统净减 41 行至 656,693 行。既有架构测试净增 2 行，改为允许 Windows 载荷绑定省略早已由共享 owner 接管的旧导入。

Linux 上 Worker canary、AppHost 和职责边界回归通过 80 项。原生 Windows AMD64 跳过 28 项。父提交对照核实六个调用的参数形状及异步性质、默认状态投影、旧导入路径和六种 pickle 协议。Ruff、定向 mypy 和文档检查通过。

### Linux Worker 原生审批日志绑定

现有 Harness Package Product 的 rooted approval owner 校验候选资格，并定位原有状态根、审批文件和工作区作用域。写入仍先持 Product GC 锁，再使用原有日志持久化设置。Coding 保留候选拒绝文案、名义记录、编解码和错误代码。

相对 `5b5f515b4`，Coding 与 Package 各减 18 行，分别为 60,539 和 16,420 行。Harness 增 13 行至 416,378 行，Hosting 为 14,577 行，其他生产 Python 为 165,194 行，系统净减 5 行至 656,688 行。测试源码无变化。

Linux 上 Worker 候选、Windows 历史检查点的可移植用例和职责边界通过 46 项，存档的双平台审批与 Linux 原生发布兼容探针另通过 224 项。与父提交对照确认构造签名、类型注解及错误保持一致。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

Package 当前 188 个生产 Python 文件。按文件名前缀盘点，Worker 110 文件共 7,654 行，其中 1,002 行位于函数体；私有数据 30 文件共 3,451 行，其中 782 行位于函数体；旧工作区兼容和切换 33 文件共 3,059 行，其中 685 行位于函数体；其余 15 文件共 2,256 行，其中 537 行位于函数体。函数体按 AST 取行号并去除嵌套重复。这一口径反映仍需审查的布局、类型、接线和兼容入口规模，函数体也包含产品政策与适配。

仅按函数体衡量，即使全部退出也还有 13,414 行。接下来需按实际调用方成组核对 Worker 和私有数据的名义记录、存储布局及产品接线，确认哪些能直接复用既有共享类型或绑定，哪些承载旧标识和公开契约。

### Worker 历史记录共用名义类型与线格式的绑定步骤

十一种已有 Worker 历史记录通过 Harness Worker 的 schema owner 一次完成名义 dataclass 构造和线格式绑定。POSIX V2 的语义基底、切换、准备、删除和无效果归档，与 Windows 的准备、检查点和切换记录共用这一步。每个 Coding 名义类继续提供原字段、历史路径和业务校验。

相对 `a4cf360c2`，Coding 与 Package 各减 29 行，分别为 60,510 和 16,391 行。Harness 增 7 行至 416,385 行，Hosting 为 14,577 行，其他生产 Python 为 165,194 行，系统净减 22 行至 656,666 行。测试源码无变化。

Linux 上历史读写、准备与切换、既有架构检查及兼容探针共通过 1,011 项。探针覆盖原样本、构造和字段、pickle、线格式及首个错误。Ruff、定向 mypy 和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Session 启动核对子会话委派和插件 owner 身份

现有 Harness Session 启动组件核对受委派子会话的工具集合和批准身份，并负责给同一 SessionManager 的托管插件阶段分配稳定的进程内 owner ID。实际调用方为 Coding 的基础插件、Capability 插件及子会话启动。历史属性名、锁的单例身份、产品级错误与启动时序继续沿用。

相对 `f10be1d16`，Coding 和 Composition 各减 26 行，分别为 60,484 和 6,967 行。Package 为 16,391 行。Harness 增 35 行至 416,420 行，Hosting 为 14,577 行，其他生产 Python 为 165,194 行，系统增 9 行至 656,675 行。增长来自共享调用的类型签名及保留旧身份的接线。测试源码无变化。

Linux 上启动、恢复、子会话、SDK 和插件生命周期回归通过 214 项。45 组委派准入结果与父提交一致，64 次并发 owner 读取返回同一身份。Ruff、定向 mypy 和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Catalog 与 Workspace 插件装配共用启动交接

Harness Session 启动交接现在按原顺序取走 Catalog 适配器、复核选择、绑定 Workspace 与插件，并在基础插件绑定或 Session 构造失败时回收已绑定的 Capability。回收函数只在交接作用域内持有。原有独立装配入口和共享对象上的临时清理字段退出。Coding 提供 Workspace 授权和插件组合，并继续构造产品 Session 及接线延迟 LSP 和 Worker。

相对 `f96d828fc`，Coding 和 Composition 各减 1 行，分别为 60,483 和 6,966 行。Package 为 16,391 行。Harness 减 5 行至 416,415 行，Hosting 为 14,577 行，其他生产 Python 为 165,194 行，系统净减 6 行至 656,669 行。测试探针新增 1 行，补齐既有构造请求的历史恢复字段。

最终代码在 Linux 上的启动、Resume、Hosted、Catalog 发布失败相关定向批次中通过 29 项；其中另有 3 项清理探针因旧测试请求缺字段而初跑失败，补齐后独立运行全部 15 项清理探针通过。6 条交接阶段追踪验证了回收时序。Ruff、定向 mypy 和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Windows 私有数据恢复、删除与到期共用写入交接

Harness Package Product 接管 Windows 恢复和删除日志共同使用的 Product 绑定、离线写围栏、状态目录描述符与关闭顺序。Coding 保留名义日志类型、具体事务构造和删除确认。到期日志直接借用恢复事务，移除了中间的重复转发。只读恢复预览仍走原观察围栏。

相对 `072861ec8`，Coding 和 Package 各减 16 行，分别为 60,467 和 16,375 行。Harness 增 12 行至 416,427 行，Hosting 为 14,577 行，其他生产 Python 为 165,194 行，系统净减 4 行至 656,665 行。测试源码无变化。

Linux 上可移植的 Windows 私有数据 CLI、历史与效果兼容回归通过 111 项。4 条父提交对照轨迹覆盖活跃运行拒绝、成功、构造失败和操作失败，并核对两个名义日志的字段、slots 和构造参数。日志的继承事务方法使用 Harness 的泛型注解。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### POSIX 私有数据读取统一工作区准入和读取租约

Harness Package Product 的 Installation Roots 从固定工作区开始校验，解析原 Product 布局，然后开启只读 epoch、绑定只读 Desired State 并复核状态目录后交还读取租约。读取租约字段共用已有 Harness 定义，Coding 保留名义类、布局类型以及备份、恢复和到期预览结果。

相对 `bd864f49c`，Coding 和 Package 各减 18 行，分别为 60,449 和 16,357 行。Harness 增 5 行至 416,432 行，Hosting 为 14,577 行，其他生产 Python 为 165,194 行，系统净减 13 行至 656,652 行。测试源码无变化。

Linux 上工作区替换、缺少读取锁和历史恢复兼容的定向回归通过 6 项。5 条路径对照准入顺序，父提交对照确认构造、类型注解、slots、repr 和 pickle 兼容。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### 初始 Catalog 和 Workspace 插件图的构造交接

已有 Harness Session 启动 owner 在持有未发布的 Workspace 插件图时，将所选 Catalog 与资源包绑定到同一次 Session 构造。Catalog 输入回滚仍先于插件图清理。旧版 Catalog 准备直接调用同一 owner 的适配器构造。Coding 继续提供 Session 工厂、产品工具选择、Worker 准入、延迟 LSP 接线及工作区策略。

相对 `b473a7ec5`，Coding 净减 6 行至 60,443 行，Package 为 16,357 行。Harness 为 416,432 行，Hosting 为 14,577 行，其他生产 Python 为 165,194 行，系统净减 6 行至 656,646 行。测试源码无变化。

最终源码在 Linux 通过 12 项定向测试，覆盖初始发布、失败回滚、Catalog 刷新和 Resume。一项配置插件测试因共享虚拟环境的 editable 安装指向其他工作树失败。同一用例和抽查的四项 LSP 用例在父提交对照中也触发相同的来源校验错误。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### 旧版 Package 的兼容成本和 AppHost 有序关闭

以 `8c948c04b` 为基线，按 AST 去重统计函数和方法体的物理行跨度，排除首个文档字符串、空实现和省略号。Package 的 188 个跟踪源码共 16,357 行，其中函数体覆盖 2,466 行。30 个 `legacy_*.py` 共 2,703 行，函数体覆盖 488 行，显式导出 110 项。106 个 Worker 文件共 7,408 行，函数体覆盖 813 行，显式导出 300 项。即使移除整个 `legacy_*.py` 文件组，Package 仍有 13,654 行。代码跨度用于衡量候选规模，包含产品约束和对 Harness 的调用。

内置、禁用和已移除插件的围栏审阅和采用继续经 `loushang-package-cutover` 进入 Harness Package Product。本地数据的接受、来源消费、安装和重放也已由 Package Product 执行。Coding 声明命令路由、产品准入、历史名义类型和错误身份。整个旧版组的退出取决于既有工作区的升级入口和公开导出能否退出。Windows 新版 Worker、备份和恢复还共用其中的回执配置。

本批 AppHost 直接复用 Foundation 的有序关闭遍历。原任务接合方式、继续尝试其余关闭、失败优先级和错误身份仍由调用者决定。Coding 60,443 行、Harness 416,432 行、Hosting 14,577 行，其他生产 Python 减少 6 行至 165,188 行。系统净减 6 行至 656,640 行。测试源码无变化。

Linux 上 canary、组合关闭及架构边界共 30 项通过。旧版库存和 CLI 审阅及重放用例共 40 项通过，三项在后续 Session 启动阶段因共享虚拟环境的 editable 来源不符失败。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Canary 临时会话的附接和结算

AppHost 的现有组合生命周期持有一次临时 Resume。先校验绑定，再释放 Profile 租约、关闭 Session 和关闭组合。异常路径继续按原顺序尝试可用的关闭操作。遇到取消时等待已启动的清理，清理失败仍先于取消返回。Coding 提供 canary 的构造、绑定类型、进程证据、失败码和公开报告。原 Journal 锁与 Hosting 进程观察沿用现有实现。

相对 `02d4d807e`，Coding 净减 18 行至 60,425 行，Package 为 16,357 行。Harness 为 416,432 行，Hosting 为 14,577 行，其他生产 Python 增加 46 行至 165,234 行，均在 AppHost。系统净增 28 行至 656,668 行。接收端增加的代码用于临时 Resume 的类型约束、结果以及关闭失败交接。测试源码无变化。

Linux 上 canary、控制 Journal、组合与 CLI 回归通过 43 项。最终版本复跑其中的原生入口、后端失败和取消共 3 项通过。40 组父提交对照逐项核对正常执行、失败重试和取消的关闭顺序、对外错误及报告。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### 跨平台 Worker 历史引用的回执投影

现有 Harness Worker History 为 Linux 保留审阅和 Windows 恢复库存共用五个引用字段及一次回执投影。Linux 继续要求 gate 与原策略一致。Windows 继续先核对启动意图、回执、原生状态与 Supervisor 证据。Coding 保留两个名义记录类及各自的平台字段。

相对 `48da5c9a7`，Coding 和 Package 各减 6 行，分别为 60,419 和 16,351 行。Harness 增 30 行至 416,462 行，Hosting 14,577 行，其他生产 Python 165,234 行，系统净增 24 行至 656,692 行。增长用于共享字段定义、投影与类型兼容绑定。测试源码无变化。

Linux 上 Worker 历史、恢复库存和兼容探针通过 142 项。父提交对照核对两类构造签名、字段注解、slots、模式匹配和六种 pickle 协议。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Session 启动的选包凭据与命令预检

启动发现和 Session 挂载从同一个原 Base 插件装配对象取得 Harness 选包凭据。两处继续在各自原时点校验同一选包和来源绑定。普通 Session 命令完成一次运行时预检后，直接交给现有命令控制器；LSP 留在 Coding 命令路径。覆盖带空白和斜线的调用，两类命令分别验证一次预检和原调用参数。

相对 `068511d4e`，Coding 净减 7 行至 60,412 行，Package 16,351 行，Harness 416,462 行，Hosting 14,577 行，其他生产 Python 165,234 行。系统净减 7 行至 656,685 行。测试源码增加 22 行。

Linux 上 32 项通过，覆盖命令分派和预检、新旧启动、Catalog 发布与失败回滚。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### CLI 首屏交接与交互 Resume 准入

空命令和独立 `--tui` 在终端可用时继续跳过参数解析。其他冷启动先分流显式 AppHost 命令，再识别首屏候选，最终共用同一个首屏交接。裸 `--resume` 由交互启动入口检查终端，Harness 保管选择器、会话接续和失败清理。指定会话和 `--continue` 直接沿用标准会话解析。

相对 `091eb7f00`，Coding 净减 11 行至 60,401 行，Package 为 16,351 行。Harness 416,462 行，Hosting 14,577 行，其他生产 Python 165,234 行，系统净减 11 行至 656,674 行。测试源码无变化。

Linux 上 CLI 首屏、冷启动、AppHost、版本和裸 Resume 回归通过 114 项。指定会话与 `--continue` 另通过 5 项。Ruff 和文档检查通过。同模块路径的 mypy 对照前后均为原有 43 条诊断。原生 Windows 与 macOS 未执行。

### Hosted Goal 恢复与 AppHost 集成边界

AppHost 的 Session 控制持有只读 Goal 恢复的来源核对。读取前后复核 detached 状态、切换锁和原历史身份。HarnessWork 继续观察冻结的 Goal 与 Work 日志，AppHost 将事实投影为已有客户端报告。Coding 绑定日志命名、归属和读取预算。实时 Goal 观察沿用其原控制与投影。旧导入入口指向同一读取实现。

同批修正 AppHost 核心的依赖。在可选的 Session 集成中执行临时 Resume canary。核心关闭操作继续依赖标准库。工作区模型类型和 Goal 外部报告由现有 Session 控制组件提供。

相对 `081d52dcd`，Coding 减少 39 行至 60,362 行，Package 16,351 行，Harness 416,462 行，Hosting 14,577 行。其他生产 Python 增加 106 行至 165,340 行，全部在 AppHost。系统净增 67 行至 656,741 行，接收端增量包括来源复核接口、报告投影和集成边界修正。测试源码无变化。

最终源码在 Linux 通过 19 项 Goal 历史恢复和 AppHost 架构验证，另有 32 项 canary、组合和恢复协议回归通过。现有架构检查通过，门禁配置及测试未修改。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### C01 Session 构造完成后的交接

新建和 Resume 经同一个 Harness Session 构造组件完成交接。先完成原有 Catalog、插件图、运行时和模型范围的准备，再交给产品绑定工作区服务审计及所选子代理策略。交接失败时，构造组件保留已经接管底层资源的同一个 Session，供调用方重试清理。启动守卫据此跳过未发布资源的清理路径。

相对 `a3c54f8fe`，Coding 净减 2 行至 60,360 行，Package 16,351 行。Harness 增加 10 行至 416,472 行，Hosting 14,577 行，其他生产 Python 165,340 行，系统净增 8 行至 656,749 行。接收端增量用于在原有构造结果上运行产品交接并保留失败所有权。测试源码无变化。

Linux 定向回归通过 48 项，覆盖新建、失败清理与重试、Resume 和 Harness 构造。架构、Coding 启动与公开 SDK 的扩大回归为 135 项通过、8 项失败，8 项在未改动的父提交均复现共享虚拟环境的 editable 安装来源校验错误。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### C01 旧版 Catalog 计划与插件启动状态去重

旧版初始 Catalog 与刷新共用同一次计划合并。刷新仍先取得仅含资源的 Base 计划，缺少该计划时沿用原有回退。受管 Capability 启动从原准备结果取得清理操作，并由同一个构造调用绑定产品政策版本。既有 Harness Catalog 选择、发布和回滚机制继续负责执行。

相对 `612d89812`，Coding 净减 15 行至 60,345 行，Package 16,351 行。Harness 416,472 行，Hosting 14,577 行，其他生产 Python 165,340 行，系统净减 15 行至 656,734 行。测试源码无变化。

Linux 定向回归通过 10 项，覆盖启动、默认 Base 发布、刷新、失败和取消回滚。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Session 回执与 Hosted 执行请求

Harness Session 从已选择的计划和实际 owner 直接生成完整回执。Coding 传入计划身份、Catalog 版本及产品选择。新建启动和 Resume 复用同一个字段投影实现。

Hosted 固定 Method、计算器 Goal 和仓库 Goal 直接构造所需的前台请求。专用路径省掉此前创建普通执行绑定、校验请求并替换请求的步骤。普通及 managed 路径仍绑定原执行适配器。请求的公开字段及 AppHost 发布入口沿用原合同。

相对 `aeafa798e`，Coding 增加 10 行至 60,355 行，Package 16,351 行。Harness 增加 3 行至 416,475 行，Hosting 14,577 行，其他生产 Python 165,340 行，系统净增 13 行至 656,747 行。测试源码增加 3 行，用于按现有架构断言识别普通绑定的选择分支。

Linux 上 Session 回执与 Resume 发布通过 33 项，Hosted 启动和三种专用入口通过 9 项。G11 完整用例在原有的 `loushang.harness.events` 导入断言停止，受检的 Service Adapter 与父提交相同。独立执行了该用例的请求构造断言并通过。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Package 私有数据删除事件编解码

POSIX 删除日志和 Windows 删除事务继续共用名义事件类型。Harness Plugin Management 定义包括目标快照在内的日志字段，Coding 提供 Arch 目标快照的编解码与原错误标识。各平台沿用已有写入和回读事务。

相对 `5ab463b11`，Coding 和 Package 各净减 7 行，分别为 60,348 和 16,344 行。Harness 增加 2 行至 416,477 行，Hosting 14,577 行，其他生产 Python 165,340 行，系统净减 5 行至 656,742 行。测试源码无变化。

Linux 定向回归通过 23 项，覆盖 POSIX 日志回读、损坏识别、故障恢复、CLI 重放及 Windows 删除事件模拟。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Package Product 的 Session 工作区身份

Harness Package Product 的应用选择和原生 Session 工厂直接读取 Session 提供的 Product 工作区。工作区选择继续在原锁内读取旧布局来源，工厂在签发时保留原工作区检查。Coding Session 继续决定普通路径、Hosted 锚点和历史来源。删除了 Coding 的三处转发以及 Harness 的旧默认分支。

相对 `3e9a1f967`，Coding 和 Package 各净减 9 行，分别为 60,339 行和 16,335 行。Harness 净减 9 行至 416,468 行，Hosting 14,577 行，其他生产 Python 165,340 行。系统净减 18 行至 656,724 行。测试源码无变化。

Linux 定向回归通过 17 项，覆盖新版首次启动、旧工作区保留、失败重试、Hosted 及 Resume。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Package 旧工作区审阅的快照绑定

禁用项、内置插件和本地移除审阅从同一个 Harness 快照绑定读取工作区作用域。绑定保留原快照、Source 读取器和作用域读取时点。Harness 直接组装禁用项审阅结果，继续使用 Coding 的名义记录和错误类型。pre-B Source、完整快照和旧启用状态读取直接返回各自既有 owner 的上下文，退出时按原所有权释放。

相对 `ebd1f6eca`，Coding 净减 14 行至 60,325 行，Package 净减 11 行至 16,324 行。Harness 增加 6 行至 416,474 行，Hosting 14,577 行，其他生产 Python 165,340 行。系统净减 8 行至 656,716 行。测试源码无变化。

Linux 定向验证覆盖 72 个不同用例，含三个审阅入口、快照接线和插件启用兼容。复测时使用任务工作树自带的 editable 虚拟环境，5 项 CLI 用例通过。共享虚拟环境指向另一工作树，两项来源校验失败在父提交复现，改用正确环境后均通过。扩大运行在 81 项通过、1 项失败时中止。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Hosted 工作区的运行绑定与历史目录

现有 AppHost 工作区 Transcript Catalog 负责历史存储根的选择、留存检查和运行绑定。新建、重开、注销及删除前的历史保留判定使用同一目录布局。受管存储依据历史数据目录或存储见证识别原目录，Windows 与 macOS 的原生写入保留独立 CWD 和 USER_HOME 目录。运行绑定按原注册顺序选择工作区，冻结可用路径的身份，并保留旧默认工作区的独立 anchor。Coding 提供原目录构造器、运行记录、错误类型和模型策略。

相对 `3f88e9aa9`，Coding 净减 30 行至 60,295 行，Package 为 16,324 行。Harness 416,474 行、Hosting 14,577 行。其他生产 Python 增加 64 行至 165,404 行，变化全在 AppHost。系统净增 34 行至 656,750 行，测试源码增加 1 行。距离 Coding 的 20,000 行目标还差 40,295 行。

Linux 定向回归通过 47 项，覆盖已有历史目录、工作区目录丢失与重绑、注销、历史删除、Hosted 启动及导入边界。Windows 目录布局用现有模拟夹具验证。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### 原生 canary 的 Python 探针启动

现有 Hosting ProcessProbe 模块负责 Python 探针启动请求，保留当前虚拟环境的解释器路径，并明确设置最小环境和受限的标准流。Coding 提供已安装的 canary 模块、挑战 nonce、超时、批准、状态与产品错误映射。真实 canary 继续通过现有 ProcessProbe 验证输出、退出和 Hosting 观测。

相对 `487aa985a`，Coding 净减 36 行至 60,259 行，Package 保持 16,324 行。Harness 保持 416,474 行，Hosting 增加 32 行至 14,609 行，其他生产 Python 保持 165,404 行。系统净减 4 行至 656,746 行，测试源码增加 2 行。距 Coding 的 20,000 行目标还差 40,259 行。

Linux 通过现有 canary 套件 10 项，覆盖真实进程、失败与取消清理、最小环境及子进程协议。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### Hosted Resume 首输入标识

AppHost 的 Hosted 执行工作负责从 continuity、Session 和提交 ID 生成持久请求与记录标识。激活和历史设置更新复用 AppHost 控制的关闭检查，并保持原校验顺序。Coding 继续选择首输入影响和批准策略。Embedded 保留原独立标识生成方式。

相对 `0f8700529`，Coding 净减 9 行至 60,250 行，Package 保持 16,324 行。Harness 保持 416,474 行，Hosting 保持 14,609 行，其他生产 Python 增加 12 行至 165,416 行，变化全在 AppHost。系统净增 3 行至 656,749 行。测试源码持平。

Linux 定向回归通过 52 项，覆盖稳定提交重试、发现与恢复、模型切换及权限确认。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### 20,000 行目标的剩余结构

以 `95d6cd6d7` 为统计基线，已核对远端 main `d5192a624` 和 lane/harness `01f5715c5` 均已纳入工作树。Coding 461 个跟踪的生产 Python 文件共 60,250 行。按 AST 统计行跨度，函数或方法体覆盖 23,030 行，函数体外的导入覆盖 10,309 行，其余 26,911 行含签名、记录、模块级装配、注释及空行。函数体按语句首尾物理行去重，排除首段文档字符串及空实现。即使上述全部函数体及导入都能删除，余下也比目标多 6,911 行。这是统计上的反证，用于排除只迁移函数体与精简导入的路线。实际留存成本仍需逐项核实。

| Package 文件组 | 文件 | 生产 Python 行 | 函数体跨度 | 函数体外导入 |
| --- | ---: | ---: | ---: | ---: |
| Worker | 110 | 7,619 | 814 | 2,019 |
| 私有数据与备份 | 30 | 3,410 | 668 | 881 |
| 旧版升级与快照 | 32 | 2,946 | 512 | 638 |
| 其他 | 16 | 2,349 | 460 | 442 |
| 合计 | 188 | 16,324 | 2,454 | 3,980 |

按文件名归组，Worker 优先，旧版升级包含 `legacy_*`、`pre_b_*` 和 cutover，私有数据包含剩余 `private_data` 或 `backup` 文件。Package 即使删尽函数体和函数体外导入，仍余 9,890 行。POSIX 的恢复发布已由 Package Product 的 offline 保管和 Plugin Management 的归档实现执行。Windows 恢复与过期复用同一原生写入事务，独立只读预览保留自己的权限。试改把 POSIX 两入口的确认复验再包一层，Coding 增加 6 行，系统增加 16 行，已撤回。

下一批以 Worker 的历史回执、载荷和 Windows 恢复库存为一组，分别核实记录的旧模块查找、精确类型、历史编解码和真实生产入口。三个代表文件共 650 行。现有基类已经持有通用机制，优先消除可直接使用同一 Harness 合同的重复绑定，保留有具体证据的名义兼容。旧版升级仍保留已安装的 `loushang-package-cutover` 及历史工作区接入，相关代码退出须有已支持的升级入口及历史读取证据。本次盘点生产代码和测试源码无变化。

### 两平台 Worker 的载荷准备绑定

现有 Harness Package Product 回执 authority 从同一套准备绑定取用 POSIX 或 Windows 的载荷保管。计划、物化和启动绑定共享该选择，Windows 启动意图提交同时使用该绑定中的 journal 与载荷保管。Coding 保留两平台的实际 owner 选择、原有记录和错误身份。生产调用使用现有保管实例。

相对 `5ebdecc9f`，Coding 和 Package 各净减 8 行，分别为 60,242 和 16,316 行。Harness 净减 1 行至 416,473 行，Hosting 14,609 行及其他生产 Python 165,416 行持平。系统净减 9 行至 656,740 行，测试源码无变化。

Linux 定向运行通过 24 个不同用例，覆盖原 Supervisor、载荷债务重试、选包回执和 Windows 历史契约。删除最后一处转发后复验 Windows 历史与回执的 10 项用例，并验证两个回执 owner 都取到原平台载荷保管实例。Ruff、定向 mypy 和文档检查通过。原生 Windows、macOS 及受管 host-runtime 路线未执行。

### 插件管理入口的产品身份与会话装配

Package 和 Plugin Manager 的 12 个模块直接从 Coding 的惰性包入口读取同一产品 ID，原 Composition Plan 导出保留。插件生命周期冷导入无需构造会话装配计划。现有管理读写 SDK 和 Package 入口仍能经产品预览、选包等实际依赖传递加载计划。依赖图中的 Package 与 Composition 双向边仍存在，需要继续处理真实装配路径。

相对 `b77aa718d`，Coding 增加 2 行至 60,244 行，Package 为 16,316 行。Harness 416,473 行、Hosting 14,609 行、其他生产 Python 165,416 行，均无变化。系统增加 2 行至 656,742 行。此批改动用于解除直接导入，测试增加冷进程回归。

测试增加 11 行。Linux 定向回归通过 11 项，覆盖冷导入、公开 SDK 签名、生命周期和修复入口。Ruff、定向 mypy 与文档检查通过。原生 Windows 与 macOS 未运行。

### 围栏 Catalog 的 Capability 准备交接

Harness Session 的 Catalog 启动保管在同一次准备中接收编译后的 base、Capability 预备对象和可用于绑定工作区的 builtin 预备对象。Coding 直接接入既有围栏编译器，删除额外的结果分派和闭包状态。Capability 单独准备和 builtin 准备的公开入口继续返回原名义类型，失败清理仍由原 Harness 启动保管负责。

相对 `3642fc498`，Coding 净减 34 行至 60,210 行，Package 仍为 16,316 行。Harness 增加 3 行至 416,476 行，Hosting 14,609 行和其他生产 Python 165,416 行持平。系统净减 31 行至 656,711 行。测试源码持平。

Linux 定向回归通过 15 项，覆盖 fenced base 与 Capability 装配、延迟 LSP、禁用 base 的资源投影、Hosted 构造与清理重试、Resume 准入。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未运行。

### Goal 审阅的当前依据和历史重放

HarnessWork 的既有审阅记录负责命令与审阅 ID 的精确重放，以及同一验证候选的冲突检查。仓库和交互式 Goal 共用当前依据及忙碌状态复核。交互入口通过原 Session 观察范围刷新，在等待后复核 Session 与 Goal 序列，再由 Coding 投影操作者可见的审阅身份。仓库仍执行完整验证与 closeout 规则、审批覆盖及候选库存比较。历史记录格式与命令入口签名保留。

相对 `d01917263`，Coding 净减 36 行至 60,174 行，Package 保持 16,316 行。Harness 416,476 行与 Hosting 14,609 行持平。其他生产 Python 增加 67 行至 165,483 行，变化位于 HarnessWork。系统增加 31 行至 656,742 行，增量来自共享的历史审阅合同及 Session 观察边界。测试源码持平。

Linux 定向回归通过 22 个不同用例，覆盖审阅命令重试、冲突、证据过期、交互与 Hosted 取消。最终源码复验其中 3 项仓库和交互入口，均通过。Ruff、定向 mypy 与文档检查通过。原生 Windows 与 macOS 未运行。

### Goal 的宿主显式验证准入

现有 HarnessWork Session Goal owner 先判断持久命令是否精确重放。新请求才读取当前 Goal 版本、epoch、执行状态及 Session 排队输入，返回同一次准入的依据。Coding 继续校验仓库库存、Work 容量、closeout 与审批规则。重放和新命令都使用原 advance 入口，复用原 Work 与收尾路径。

相对 `4e1893bc1`，Coding 净减 13 行至 60,161 行，Package 为 16,316 行。Harness 416,476 行、Hosting 14,609 行持平，其他生产 Python 增加 20 行至 165,503 行，变化全在 HarnessWork。系统净增 7 行至 656,749 行。测试源码持平。

Linux 定向回归 9 项通过，覆盖宿主验证重放、容量与来源契约、失败拒绝及取消等待者后的原 Work 结算。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未运行。

### Goal 历史文件名与 Hosted 冷恢复

HarnessWork 的 JSONL Goal Store 持有原 Goal 与 Work 日志的文件名规则。Hosted 冷恢复直接读取此规则，减少路径传递。Transcript Catalog 直接复用同一文件分类，继续排除 Goal 与 Work 日志。Coding 旧模块保留兼容导入及产品 Writer 身份。

相对 `a83b364fc`，Coding 净减 10 行至 60,151 行，Package 保持 16,316 行。Harness 416,476 行、Hosting 14,609 行持平。其他生产 Python 增加 9 行至 165,512 行，其中 HarnessWork 增加 11 行、AppHost 减少 2 行。系统净减 1 行至 656,748 行，测试源码持平。

Linux 定向回归通过 15 项，覆盖 Hosted 冷投影、只读重开、原日志保留、损坏日志及读取时来源变化。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未运行。

### Windows Worker 崩溃载荷的独立审阅与退休

现有 Harness Package Product 的崩溃载荷退休组件负责独立审阅入口的 Product 与尝试准入，读取仍走离线只读锁。退休入口核对精确审阅类型后，沿用原锁、持久凭据及重放路径。完整崩溃恢复也直接调用同一组件，独立入口无需构造原生清理、租约修复和 C5 结算的恢复程序。Coding 保留兼容入口、记录类型与已有线格式。

相对 `b7658f98b`，Coding 和 Package 各净减 11 行，分别为 60,140 行和 16,305 行。Harness 净减 7 行至 416,469 行，Hosting 14,609 行与其他生产 Python 165,512 行持平。系统净减 18 行至 656,730 行。测试源码持平。

Linux 运行 Windows Worker 崩溃恢复、载荷退休和兼容探针，共 201 项通过。覆盖失败后重试、活跃租约拒绝、历史或载荷变化、分步删除和回执重新读取。原生 Windows 与 macOS 未运行。

### Resume 原生插件登记与封存

Harness Session 的首次输入事务直接对既有插件父记录执行登记与封存。它在意图落盘后准备产品目录和登记父记录，候选图准备完毕后封存同一目录下的原日志，两阶段前后均复核现有准入。Coding 选择实际父记录和状态目录。v2 Writer 预检和获取 Writer 共用既有版本能力声明。

相对 `86507a274`，Coding 净减 13 行至 60,127 行，Package 为 16,305 行。Harness 增加 12 行至 416,481 行，Hosting 14,609 行与其他生产 Python 165,512 行持平。系统净减 1 行至 656,729 行。测试源码持平。

Linux 上 Writer、原生插件登记与封存、失败清理和 Embedded 回归通过 93 项，Hosted 稳定提交及历史续接另通过 8 项。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未运行。

### Hosted 新建与恢复共用交互安装

新建及恢复后的会话共用 AppHost 活动会话呈现组件，先安装批准呈现，再按产品选项启用用户选择。活动会话的资源记录读取也由该呈现组件直接使用原 Transcript。Coding 保留工具和工作区可用性判断，以及历史阶段的来源复核。

相对 `09325aae4`，Coding 净减 8 行至 60,119 行，Package 为 16,305 行。Harness 416,481 行、Hosting 14,609 行持平，其他生产 Python 增加 6 行至 165,518 行，变化全在 AppHost。系统净减 2 行至 656,727 行。测试源码持平。

Linux 上 Hosted 新建、续接、原资源范围及交互回归共 46 项通过。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 与 macOS 未运行。

### Windows 私有备份到期沿用 Restore 的归档目录

既有 Harness Windows 到期组件从借用的 Restore 读取归档目录。预览复用该路径检查清单和归档快照。执行在同一个目录句柄下校验、改名并恢复待删除目录，改名后继续使用原路径。Coding 复核借用的 Restore 属于当前 Product 和布局，保留原记录类型和权限入口。

相对 `4c6315f79`，Coding 和 Package 各净减 3 行至 60,116 行和 16,302 行。Harness 净减 2 行至 416,479 行。Hosting 为 14,609 行，其他生产 Python 为 165,518 行。系统净减 5 行至 656,722 行。测试源码净增 2 行。

Linux 模拟 Windows 文件操作的到期、恢复预览与删除凭据回归通过 44 项。复验到期日志的 5 项用例，包含借用方不匹配时拒绝确认且不写入回执。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未运行。

### 启动 Catalog 的时钟与会话配置路径

Harness Session 围栏 Catalog 直接使用当前保管对象的时钟。Coding 的受管插件、兼容设置和 Arch 私有数据初始化共用会话布局解析，保留历史工作区来源，并在各自原有阶段读取。即时和延迟 LSP 启动共用配置路径规则，延迟启动在首次装配时读取当时的设置。

相对 `6c1d57201`，Coding 净减 5 行至 60,111 行，Package 仍为 16,302 行。Harness 净减 1 行至 416,478 行，Hosting 为 14,609 行，其他生产 Python 为 165,518 行。系统净减 6 行至 656,716 行。测试源码持平。

Linux 启动、围栏 Catalog、即时和延迟 LSP、失败回收及 Resume 的现有回归共 142 项通过。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 与 macOS 未运行。

### 扩展与 Wheel 的隔离 Product 初始化

扩展源码、数据 Wheel 和 Worker Wheel 的入口复用 Harness Package Product 的 `FreshProductBootstrap`，由它绑定临时设置、工作区布局和现有切换事务。扩展保留源码摘要与固定版本，Wheel 使用原随机命名空间和已安装版本，Windows Worker 候选继续显式选择候选路线。各入口沿用原冒烟报告和清理程序。

相对 `aa7f81f16`，Coding 净减 24 行至 60,087 行，其中 Authoring 净减 33 行，Package 的产品布局绑定增加 9 行至 16,311 行。Harness 增加 29 行至 416,507 行，Hosting 14,609 行与其他生产 Python 165,518 行持平。系统净增 5 行至 656,721 行，测试源码持平。

Linux 离线作者链回归通过 9 项，覆盖扩展工具、数据 Wheel、原生 Worker 候选和失败阶段。1 项 Windows Worker 冒烟跳过，1 项按现有选择器排除。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未运行。

### Hosted 历史预览与原 Writer 交接

AppHost 工作区检查读取现有的有界历史预览，直接以所选分支的记录计算文件变更。Coding 去掉只为此检查提供消息的单独入口。历史候选使用目录初始化时已绑定的 Writer 类型与工厂。现有测试增加精确对象身份的断言。

相对 `3da9f1f52`，Coding 净减 5 行至 60,082 行，Package 为 16,311 行。Harness 416,507 行、Hosting 14,609 行持平。其他生产 Python 增加 6 行至 165,524 行，变化全在 AppHost。系统净增 1 行至 656,722 行，测试源码净增 1 行。

Linux 上 Hosted 目录、原 Writer 交接和工作区相关现有测试通过 85 项。66 项历史快照探针在未改的父提交和最终源码逐项对照，均为 22 项通过、同一组 44 项失败。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未运行。

### Hosted Goal 的命令计数与返回检查

普通 Goal 与仓库 Goal 共用 AppHost 原调用对象上的命令计数，进入原 Goal owner 前消耗一次配额，返回后立即检查截止时间和取消状态。Coding 仓库路径继续决定审阅、验证、推进及收尾的时机，并保留原命令 ID 和进入命令前的检查。

相对 `6dc762180`，Coding 净减 8 行至 60,074 行，Package 为 16,311 行。Harness 416,507 行、Hosting 14,609 行持平，其他生产 Python 增加 8 行至 165,532 行，变化全在 AppHost。系统仍为 656,722 行，测试源码持平。

Linux 上命令配额、完整验证与审阅、记录失效、超时和取消相关的 22 项 Hosted Goal 回归通过。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未运行。

### Goal Work 报告绑定原操作与运行身份

HarnessWork 的既有 Goal 报告发布路径直接从原操作与执行上下文填入版本、操作 ID 和运行 ID，再用原 Blob 格式和 Work 证据角色发布。计划报告、检查报告、仓库变更报告、仓库审阅与交互式任务报告共用该入口。Coding 继续提供各报告的正文和规则，审阅仍在发布前后复核原库存。

相对 `b1eb23d94`，Coding 净减 28 行至 60,046 行，Package 为 16,311 行。Harness 416,507 行、Hosting 14,609 行持平，其他生产 Python 增加 5 行至 165,537 行，变化全在 HarnessWork。系统净减 23 行至 656,699 行。测试源码持平。

Linux 定向回归通过 22 项，覆盖计划证据、历史记录、审阅重放、发布确认丢失及 Hosted 原会话关闭。最终源码复验了绑定原 Work 的计划报告用例。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未运行。

### Windows Worker 检查点的读取与发布

Coding 的两个公开检查点入口接入同一个 Harness Package Product 操作。该操作持有原运行时围栏和 GC 门，统一生成检查点证明、回读发布字节和复核所有权。读入口仍先验证可见检查点再取得 GC 快照。发布和重试仍先取得快照，再检查已发布和暂存字节。六份语义基的发布复用准备记录与检查点使用的暂存读取，纯读取仍拒绝暂存状态。

相对 `f67ec3673`，Coding 60,046 行和 Package 16,311 行持平。Harness 与系统各净减 15 行，分别为 416,492 行和 656,684 行。Hosting 14,609 行、其他生产 Python 165,537 行持平。测试源码持平。

Linux 上 190 项既有回归通过，42 项 Windows 原生用例跳过，7 项按原选择器排除。704 组父提交对照覆盖守卫、GC 快照、解码、写入、回读的顺序和失败结果。原生 Windows、macOS 及宿主运行时专项未执行。

### Session 构造期间的绑定与失败回收

Harness Session 的原构造组件接管资源候选准备、侧问绑定，以及构造失败时的回收顺序。SDK、Runtime、Hosted 和 Resume 使用的 Coding Session 构造函数进入同一保管范围。已有候选和侧问绑定继续由原调用方保管。构造内部只释放自身新建的绑定，并按序回滚已暂存的 Worker 工具、Capability Plugin 和 base Plugin。Coding 保留扩展准入、工具默认值和各产品名义类型。

相对 `02892ac94`，Coding 减少 33 行至 60,013，全部位于 Session。Package 保持 16,311 行。Harness 增加 31 行至 416,523。Hosting 14,609 行和其他生产 Python 165,537 行持平。系统净减 2 行至 656,682。测试源码净增 11 行，用于将现有架构断言接到实际构造归属。

Linux 宽回归通过 158 项。运行启动时加载的旧构造位置断言失败，更新后与其他 17 项架构断言一同通过。另有 96 组故障注入，覆盖自建或借用绑定、构造前后失败、原始异常身份及清理失败注记。原生 Windows、macOS 和宿主运行时专项未执行。

### Capability 插件的 Resume 父上下文与 LSP 工具定义

旧版来源与围栏来源已共用批准后的 Capability 编译。两条路线仍分别提供来源证明和产品准入。Resume 构造和结算共用 Harness 的 Definition、Activation 父上下文绑定，构造分支继续独立验证原生阶段和 Worker 参与。结算仍从原日志核对封存成员。

LSP 的已启动工具和惰性工具发现共用产品工具定义，符号查询与文档大纲复用同一份有界整数校验。LSP 的协议处理继续留在 Coding。

相对 `6be3e221b`，Coding 减少 16 行至 59,997，Package 保持 16,311 行。Harness 增加 11 行至 416,534。Hosting 14,609 行和其他生产 Python 165,537 行持平。系统净减 5 行至 656,677。测试源码持平。

Linux Resume 原日志与构造回归 17 项通过，LSP 运行、按需启动及工具注册故障探针 57 项通过。516 组 LSP 输入与父提交对照，错误类型、消息和优先级一致。更明确的产品类型声明使 Capability 与 LSP 变更通过联合 mypy 检查，Ruff 与文档检查也通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Resume Writer 的工作区绑定与交付

Harness Transcript 在核对选中分支后、原 Writer 工厂交付之前完成产品工作区绑定。绑定失败沿同一次取得事务回收暂存 Writer。Coding 删除交付后的单独赋值，并在原生协议协商时固定参与者集合，供 Writer 协议和后续 Session 构造共用。旧版协议继续使用原入口。

相对 `bb6d5a39f`，Coding 减少 4 行至 59,993，Package 为 16,311 行。Harness 增加 3 行至 416,537。Hosting 14,609 行、其他生产 Python 165,537 行持平，系统净减 1 行至 656,676。测试源码持平。

Linux 上 71 项既有回归通过，覆盖 Writer、Embedded、Hosted 首轮提交和重复提交。另有 1 项工作区绑定故障探针确认原异常身份、暂存集合清空、历史字节一致及原 Writer 可重新取得。Ruff、定向 mypy 和文档检查通过。原生 Windows、macOS 及宿主运行时专项未执行。

### 旧版审阅共享首道围栏快照读取

Harness Package Product 的禁用项、builtin、已移除本地来源及活动本地来源审阅，在各自操作内共用一个首道围栏快照读取对象。来源投影、目录成员、安装清单和封存审阅仍沿原顺序读取，每次读取继续重验围栏与快照回执。本地来源消费与采用重放直接请求冻结清单，删去先生成查询函数再调用的接线。Coding 保留名义记录、产品准入、旧诊断和命令入口。

相对 `d6b208a62`，Coding 与 Package 各减少 1 行，分别为 59,992 和 16,310。Harness 增加 7 行至 416,544，增加部分用于让旧版源证据的独立入口和复用快照入口共用同一读取实现。Hosting 14,609 行及其他生产 Python 165,537 行持平，系统净增 6 行至 656,682。测试源码持平。

Linux 上 62 项既有回归通过，覆盖冻结来源、库存读取、各类审阅、显式采用及重放。4 项 Windows 原生用例跳过，104 项按定向范围及现有选择器排除。Ruff、定向 mypy 与文档检查通过。原生 Windows 和 macOS 未执行。

### 旧版管理 CLI 的启动租约与兼容发布

Harness 的原管理装配作用域覆盖 CLI 装配、兼容视图发布和返回绑定。Coding 命令路径只请求一次启动租约，锁内继续复验原私有目录。发布失败时仅释放本次取得的租约。原 Harness CLI 策略仍可由既有调用方使用，Coding 使用由装配保管租约的路径。

相对 `22100ef3c`，Coding 减少 1 行至 59,991，Package 为 16,310 行。Harness 增加 17 行至 416,561，用于保留原公开策略并接入装配内发布。Hosting 14,609 行及其他生产 Python 165,537 行持平，系统净增 16 行至 656,698。测试源码持平。

Linux 定向运行 64 项通过、5 项跳过。覆盖兼容发布失败时回滚状态，且仅释放本次取得的租约。另有一项既有架构断言仍要求调用方直接解析布局，父提交已经改用会话布局入口。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### Windows 私有数据的只读 Product 复核

现有 Harness Package Product 的只读入口在解析并打开 epoch 前校验工作区作用域。已迁移的工作区继续按历史来源计算作用域。Windows 普通 Product 与只读 Product 共用原生复核顺序，依次观察 epoch、校验工作区身份、观察已有状态目录，再复核 epoch。只读 Product 进一步比较打开时捕获的状态目录身份。Coding 提供已部署的作用域规则、Arch 备份类型和 SDK 入口。

相对 `54a63ab52`，Coding 和 Package 各净减 1 行，分别为 59,990 和 16,309 行。Harness 增加 16 行至 416,577 行，来自共用的原生复核及作用域校验。Hosting 14,609 行，其他生产 Python 165,537 行。系统生产 Python 增加 15 行至 656,713 行。测试源码行数持平。

Linux 上最终源码的 45 项既有 Windows 私有数据回归和 5 项临时故障探针通过。探针检查历史工作区、错误优先级和复核顺序。调整作用域绑定参数前，含 POSIX CLI 的较宽回归共 62 项通过。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows 和 macOS 未执行。

### 启动 Catalog 的后续刷新

现有 Harness Session 保管组件从同一启动绑定复核 Product 选择、读取当前工作区的资源凭据，并按原启动路线准备下一代 Catalog。已启用和禁用 base 的围栏路径继续使用启动时选定的编译结果。旧版路线按原时钟重新生成资源计划。Coding 提供启动编译结果及旧版产品计划编译器，原中间适配方法退出。

相对 `35b587e73`，Coding 和 Composition 各净减 12 行，分别为 59,978 和 6,890 行。Package 为 16,309 行。Harness 净减 9 行至 416,568。Hosting 为 14,609 行，其他生产 Python 为 165,537 行。系统生产 Python 净减 21 行至 656,692 行。测试源码持平。

Linux 上 15 项 Catalog 刷新及扩展重载回归、3 项 Harness 启动测试及 4 项临时路线探针通过。探针覆盖启用和禁用 base 的围栏、旧版路线及过期证据提前拒绝。Ruff、定向 mypy 与文档检查通过。原生 Windows 和 macOS 未执行。

### Session 构造的工作区 Provider 和能力图选择

围栏 Base 和 Capability 装配复用 Harness Session 对标准工作区 Provider 的准入校验，沿用各自错误类型和消息。Session 构造由同一个 Harness 选择逻辑按原顺序采用 Worker 完整图、Capability 图、旧版 Base 图或围栏 Base 图，只读取选中图。Coding 保留产品名义记录和各路径的能力贡献。

相对 `40a98199e`，Coding 净减 12 行至 59,966 行，其中 Composition 减 2 行至 6,888，Session 减 10 行至 2,487。Package 为 16,309 行。Harness 增加 30 行至 416,598，增量来自共享规则及类型约束。Hosting 为 14,609 行，其他生产 Python 为 165,537 行，系统增加 18 行至 656,710。测试源码持平。

Linux 上 16 项既有回归和 8 项临时探针通过，覆盖围栏 Base、旧版禁用、仅 Capability、最小 Session、构造失败回收、Worker 工具绑定、图优先级及 Provider 拒绝路径。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### CLI Session 配置与模型默认值持久化

现有 Harness CLI 应用协调器负责解析模型引用、应用 Session 配置和报告默认值保存失败。Harness Session 在切换当前模型成功后才请求 Settings 保存默认值。Coding 的既有模型选择入口复用同一实现，继续提供产品推荐模型。CLI 的扩展选项、会话名称、模型、思考等级仍按原顺序应用。

相对 `f1fb5d9c6`，Coding 净减 58 行至 59,908，其中 CLI 减 44 行至 4,383，Interaction 减 14 行至 776。Package 为 16,309 行。Harness 增加 64 行至 416,662，Hosting 为 14,609 行，其他生产 Python 为 165,537 行，系统增加 6 行至 656,716。测试源码持平。

Linux 上 37 项既有回归和 3 项临时故障探针通过。覆盖模型引用、旧会话替换模型、切换失败不保存、保存失败提示以及随后应用思考等级。Ruff 和文档检查通过，目标文件的 mypy 诊断与父提交一致，仍有 43 项既有 Coding CLI 诊断。原生 Windows 和 macOS 未执行。

### CLI 交互 Resume 的启动准入

现有 Harness CLI 应用协调器负责判断无引用的 Resume 是否可开启交互选择器，并沿原 Continuity 生命周期完成激活、取消和失败清理。选中的 Session 直接交给后续 CLI 阶段。Coding 提供已配置 Continuity 的产品装配和关闭入口。

相对 `b7b776aae`，Coding 和 CLI 各净减 35 行，分别为 59,873 和 4,348。Package 为 16,309 行。Harness 增加 45 行至 416,707，Hosting 为 14,609 行，其他生产 Python 为 165,537 行，系统增加 10 行至 656,726。测试源码持平。

Linux 上 12 项既有 CLI 回归通过，覆盖非交互拒绝、取消选择、绑定失败清理、激活及显式恢复。Ruff 和文档检查通过。定向 mypy 与父提交的 43 项既有诊断一致。原生 Windows 和 macOS 未执行。

### CLI 独立命令的早期分派

现有 Harness CLI 解析组件接管命令提取后的首次匹配、标准流绑定和执行。常规 Coding CLI 与轻量 AppHost 入口共用分派器。Coding 保留命令表、各命令的服务和工作区参数，以及旧资源拒绝、Wheel 预检和插件管理的优先级。独立命令完成后直接返回状态。

相对 `42bbff156`，Coding 和 CLI 各净减 5 行，分别为 59,868 和 4,343。Package 为 16,309 行。Harness 增加 26 行至 416,733，Hosting 为 14,609 行，其他生产 Python 为 165,537 行，系统增加 21 行至 656,747。测试源码持平。

Linux 上 29 项既有回归和 10 项临时探针通过，覆盖五类独立命令的工作目录和标准流、轻量入口的选项优先级和普通 Resume 路线。Ruff 和文档检查通过，定向 mypy 与父提交的 43 项既有诊断一致。原生 Windows 和 macOS 未执行。

### Hosted 仓库审阅复用已验证的原 Work 报告

仓库 Goal 的审阅依据和材料使用同一次原 Work 证据投影。Hosted 从该投影取得完整验证报告和绑定身份，随后按记录中的库存读取候选文件。原始文件摘要、材料大小上限和审阅返回后的当前依据复核继续生效。HarnessWork 的既有可信审阅记录把响应绑定到宿主指定的审阅者和命令身份，并沿用原内容验证。

相对 `ddfca7a05`，Coding 净减 21 行至 59,847，其中 Hosted 净减 26 行，Adapters 增加 5 行。Package 为 16,309 行。Harness 416,733 行和 Hosting 14,609 行持平。其他生产 Python 增加 15 行至 165,552 行，增量全在 HarnessWork。系统生产 Python 净减 6 行至 656,741。测试源码净减 10 行，原材料大小验证沿用新证据入口。

Linux 上 Hosted 仓库 Goal 和独立仓库 Goal 共 105 项通过，覆盖实际验证和审阅、证据变化、越界响应、取消、超时和写入重试。Ruff、定向 mypy 和文档检查通过。原生 Windows 与 macOS 未执行。

### 协作 CLI 的临时 Session 运行时准备

现有 Harness 协作 CLI 准备一次 Recipe 的 Session 目录、工具注册和执行设置，随后在原生命周期内打开及释放非持久 Session。Coding 提供脚本模型及流、协作角色和原运行时构造入口。目录准备失败和运行失败仍走各自原有的 CLI 错误路径。

相对 `c4530bbd4`，Coding 和 CLI 各净减 34 行，分别为 59,813 和 4,309。Package 为 16,309 行。Harness 增加 36 行至 416,769，Hosting 为 14,609 行，其他生产 Python 为 165,552 行。系统生产 Python 增加 2 行至 656,743 行。测试源码持平。

Linux 上 16 项既有协作 CLI 回归通过，覆盖真实并行审阅、角色模型、无凭据脚本模型和清理。最终绑定方式复验其中 4 项脚本及清理用例，均通过。Ruff、定向 mypy 和文档检查通过。原生 Windows 和 macOS 未执行。

### POSIX 私有数据确认删除的事务保管

既有 Harness Plugin Management 删除 Journal 从 CLI 调用的实际 Coding owner 接管已确认命令的校验和离线围栏寿命。先校验命令，再定位 Installation 并取得原 Product 围栏，持有围栏复核确认和 Desired 移除状态，直至已有回执重放或新回执发布。Coding 保留产品准入、目标捕获政策、墓碑与回执域及名义类型。只读 SDK 和 Windows 原生事务沿用各自原路径。

相对 `4b2319949`，Coding 和 Package 各净减 12 行，分别为 59,801 和 16,297 行。Harness 增加 7 行至 416,776，Hosting 为 14,609 行，其他生产 Python 为 165,552 行。系统生产 Python 净减 5 行至 656,738 行。测试源码行数持平。距 Coding 的 20,000 行上限还差 39,801 行。

Linux 既有定向回归通过 40 项，覆盖确认删除、原生 POSIX 阶段中断与重试、回执重放、只读 SDK 和 Windows CLI 合同。另有 5 组定向探针通过，覆盖取锁前拒绝、共享确认与 Desired 校验顺序，以及成功和回执失败后的围栏释放。Ruff、定向 mypy、包依赖事实和文档检查通过。原生 Windows 和 macOS 未执行。

### AppHost 关闭与回滚完成判定

AppHost 在显式 Product 关闭和回滚、前台应用关闭、Continuity 保留及退休中共用一份完成判定。运行时生成的报告和各报告类型的构造校验都使用该判定。各层仍提供自己的前置状态与失败事实，包括回滚闩锁、Product 清理、Continuity 记录退休和租约释放。Coding 保留其公开报告类型和错误文本。

相对 `d825f0484`，Coding 净减 2 行至 59,799，均在 Hosted。Package 为 16,297 行。Harness 为 416,776 行，Hosting 为 14,609 行，其他生产 Python 净减 8 行至 165,544，均在 AppHost。系统生产 Python 净减 10 行至 656,728。测试源码行数持平。距 Coding 的 20,000 行上限还差 39,799 行。

Linux 定向回归通过 49 项，覆盖关闭和回滚、取消、闩锁与清理重试、前台应用、Continuity 保留及退休。定向 mypy、Ruff、静态包依赖和文档检查通过。原生 Windows 和 macOS 未执行。

### Arch 与 LSP Provider 的 Workspace Facet 准入

Harness Capability Provider Binding 取得已声明的 Workspace 依赖视图，按调用方给出的顺序取得全部 Facet，再校验各 Facet 的操作。Arch 与 LSP 的实际 Provider 构造共同使用该路径，保留各自的配置编解码、权限需求、校验错误和运行时。已发布的内置 Wheel 继续使用原字节及摘要。

相对 `4cafc5931`，Coding 净减 13 行至 59,786，其中 Arch 净减 11 行至 877，LSP 净减 2 行至 4,833。Package 为 16,297 行。Harness 增加 14 行至 416,790，Hosting 为 14,609 行，其他生产 Python 为 165,544 行，系统净增 1 行至 656,729。增量用于共享两个 Provider 的准入路径。测试源码行数持平。距 Coding 的 20,000 行上限还差 39,786 行。

Linux 上 Provider、插件激活、Wheel 和作者声明测试通过 70 项，实际 Session 装配与 Workspace launcher 补充回归通过 13 项。8 组父提交对照核实了 Facet 取得顺序、方法拒绝顺序和成功投影。Ruff、定向 mypy、静态包依赖和文档检查通过。真实 LSP 服务器、原生 Windows 和 macOS 未执行。

### 旧版插件管理的装配与启动准入

Harness Plugin Management 从实际装配入口推导只读、完整 Lifecycle 与发布前私有状态复核，并将这三个条件交给 Package Product 的现有启动租约。账本恢复、兼容投影和发布仍发生在同一个租约范围内。Coding 提供历史布局、原租约取得与释放策略、版本及名义类型。

相对 `046be04d6`，Coding 净减 8 行至 59,778，全部位于 Plugin Manager，该组件现为 2,098 行。Package 为 16,297 行。Harness 为 416,790 行，Hosting 为 14,609 行，其他生产 Python 为 165,544 行。系统生产 Python 净减 8 行至 656,721。测试源码行数持平。距 Coding 的 20,000 行上限还差 39,778 行。

Linux 定向回归通过 66 项，覆盖已存在的只读账本、缺失锁、启动失败后释放登记、兼容投影和迁移重放。定向 mypy、Ruff、静态包依赖及文档检查通过。5 项原生 Windows 用例跳过，macOS 未执行。

### Continuity 旧版启动登记交接

Harness Session 已有的 Continuity 插件生命周期负责旧版启动登记的准入、失败回收和向兼容设置写入器交接。新取得的登记随启动失败回收。兼容写入器接手后沿用原有登记寿命，已有插件发布继续持有自己的登记。Coding 提供布局、启动标识、设置写入器及设置重载，并保留受围栏 Product 的路由选择。

相对 `4a3b6e543`，Coding 净减 18 行至 59,760，均在 Composition。Package 为 16,297 行。Harness 增加 35 行至 416,825，Hosting 为 14,609 行，其他生产 Python 为 165,544 行。系统生产 Python 净增 17 行至 656,738，成本来自生命周期接收登记和写入器的类型约束与交接。测试源码无变化。距 Coding 的 20,000 行上限还差 39,760 行。

Linux 定向回归通过 120 项，覆盖登记早于兼容投影、启动失败回收、重复进入及已发布生命周期。Ruff、定向 mypy 和静态包依赖检查通过。5 项原生 Windows 测试按平台跳过，macOS 未执行。

### Windows Worker 的载荷库存与物化复核

现有 Harness Package Product 的 Windows 历史 owner 在一处绑定暂存目录扫描。恢复库存和独立 Product 查询在原只读历史守卫下使用它，载荷物化在原 GC 与目录保护期内使用它复核已固定的根句柄。保留两次观测、复核顺序、错误优先级、拒绝码和 Product 名义记录。Coding 保留目录预算、错误及兼容入口。

相对 `f6ef36824`，Coding 减少 4 行至 59,756，Package 减少 4 行至 16,293。Harness 增加 4 行至 416,829，Hosting 为 14,609 行，其他生产 Python 为 165,544 行，系统生产 Python 为 656,738 行。现有故障探针接到实际扫描绑定，测试源码增加 3 行。距 Coding 的 20,000 行上限还差 39,756 行。

Linux 定向回归通过 313 项，44 项跳过，7 项依既有选择器排除。公开查询与载荷入口的签名、目录库存记录的字段、slots 及六种 pickle 协议与父提交一致。Ruff、生产源码定向 mypy、包依赖事实、文档和 C50 方向检查通过。C54 对恢复库存的 `_retention` 导入断言在父提交同样失败，三份修改的 Coding 源文件的 Worker 导入与父提交一致。原生 Windows 和 macOS 未执行。职责复核采用本地架构方法 `0f9bd3f`。

按文件名前缀，Package 的 106 个 `product_worker_` 源文件剩余 7,375 行，含 185 个顶层类。对函数体语句跨度去重并扣除函数文档字符串和占位语句后，占 801 行。Package 全部 188 个文件按同一方法有 2,431 行函数体。Windows 历史回读、崩溃恢复与四类退休的执行主体已归现有 Harness owner。后续按真实调用和存量记录核查可整组退出的内部接口，同时推进保有较多实际执行体的 Hosted 新建与恢复。上述库存只用于排序。

### Hosted 恢复的模型与思考等级控制

AppHost 原 Deferred Session Control 负责列出可用模型、投影当前模型和思考等级、校验客户端恢复主体，并在原过渡锁内调用 Transcript 的设置更新事务。验证、追加、历史刷新和 Writer 释放沿用原事务，激活后同一控制对象将设置修改交给实时 Session。Coding 删除私有控制子类，继续提供产品默认模型、恢复 Plan、原 Writer 工厂和历史解码。

相对 `09eaf3595`，Coding 减少 56 行至 59,700，Hosted 减少 56 行至 7,403。Package 为 16,293 行，Harness 为 416,829 行，Hosting 为 14,609 行。其他生产 Python 增加 44 行至 165,588，增量位于 AppHost。系统生产 Python 净减 12 行至 656,726。测试源码无变化。距 Coding 的 20,000 行上限还差 39,700 行。

Linux Hosted 会话、执行、模型设置和 Work 保管回归通过 106 项，跳过 1 项。将 AppHost 接线收窄到实际使用的模型目录和设置管理器后，实际模型设置及 AppHost 依赖约束复验通过 26 项。Ruff、定向 mypy、包依赖事实和文档检查通过。原生 Windows 与 macOS 未执行。职责复核采用本地架构方法 `0f9bd3f`。

### Hosted 工作区工具和恢复资源交接

AppHost 原资源工具组件统一判定新建和恢复的工作区工具可用性。无附加工作区沿用本地工具，附加工作区没有根目录时只可用明确启用的会话资源工具。用户选择和会话资源的工具配置共用同一份启用与允许列表判定。AppHost 的恢复呈现持有同一个资源访问对象，激活前读取经复核的原历史，激活后读取实时 Transcript。Coding 继续选定工作区、资源启用和允许列表，并提供原历史读取与复核。

相对 `2c8535587`，Coding 减少 4 行至 59,696，Hosted 减少 4 行至 7,399。Package 为 16,293 行，Harness 为 416,829 行，Hosting 为 14,609 行。其他生产 Python 增加 35 行至 165,623，增量位于 AppHost 的资源交接与类型约束。系统生产 Python 增加 31 行至 656,757。测试源码无变化。距 Coding 的 20,000 行上限还差 39,696 行。

Linux 资源、会话、模型和用户选择回归通过 46 项，跳过 1 项。受管目录与架构检查通过 38 项。96 组工作区、资源启用及工具名单的对照结果一致，资源交接探针核对了同一访问对象及历史和实时读取顺序。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows 和 macOS 未执行。职责复核采用本地架构方法 `0f9bd3f`。

### Hosted 与 Canary 的 AppHost 准入登记

前台 Hosted、Continuity 和显式 Canary 通过现有 AppHost 验证登记端口。两条 Profile 登记路径从同一个 profile ID 构造描述和代际主体。前台 Profile 继续先读取并复核原 Session 绑定，再拒绝已有执行 owner 的绑定，借用租约由 AppHost 发放。Coding 保留显式激活、Profile 名称、产品配置和请求类型。

相对 `9ae19bea6`，Coding 和 Hosted 各减少 26 行，分别为 59,670 和 7,373 行。Package 为 16,293 行，Harness 为 416,829 行，Hosting 为 14,609 行。其他生产 Python 增加 44 行至 165,667，增量位于 AppHost 端口校验、登记及租约辅助。系统生产 Python 增加 18 行至 656,775，测试源码无变化。距 Coding 的 20,000 行上限还差 39,670 行。

173 组父提交对照覆盖前台和 Canary 请求的错误及拒绝优先级，公开构造签名、字段、slots 和登记身份一致。Linux 应用、显式组合、Canary 和 AppHost 合同回归通过 91 项，现有架构检查通过 24 项。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows 和 macOS 未执行。职责复核采用本地架构方法 `0f9bd3f`。

当前 Hosted、Composition 和 Adapters 的非占位函数体去重跨度分别为 3,302、3,294 和 3,401 行，Package 为 2,431 行。比较大块候选时继续以真实入口和完整职责核算。Package 的大量存量类型、装配与历史契约需要独立的兼容证据，函数体跨度只用于排序。

### Goal 委托 Work 报告、调用失败与额度

HarnessWork 的原委托 Work 在子会话完成且原轮次匹配后直接构造并发布原报告。Work 的 Agent 记录组件从同一完成事件格式读取模型调用失败，仓库 Goal 继续决定暂停和重试。宿主验证和仓库收尾共用未提交本次意图前的额度核算，分别复核自己的准入证据。仓库的实时检查、计划余额和历史拒绝共用阶段计数，保持原阶段上限、批准和验证要求。

相对 `4b079bb07`，Coding 和 Adapters 各净减 40 行，分别为 59,630 和 5,297。Package 为 16,293 行，Harness 为 416,829 行，Hosting 为 14,609 行，其他生产 Python 增加 43 行至 165,710，增量位于 HarnessWork。系统生产 Python 净增 3 行至 656,778。测试源码无变化。距 Coding 的 20,000 行上限还差 39,630 行。

最终源码的预算、模型调用失败、原生 Work 事件和委托运行探针共通过 58 项。788 组父提交对照覆盖收尾额度、过期和重复意图、外来 Work 及错误编码。Ruff、包依赖事实和文档检查通过。四个生产文件定向 mypy 通过，Agent Work 模块保有与父提交一致的一项现存诊断。原生 Windows 和 macOS 未执行。职责复核采用本地架构方法 `0f9bd3f`。

### C01 发布绑定、信任记录和计划种子

内置和受管 Base、发布后的 Capability 及 Continuity 从同一个 Harness Resources 入口记录已绑定来源的信任事实。Coding 继续决定来源信任类别和修订。Base 用 Harness Session 已有的种子构造按已发布绑定和 owner 形成计划，Coding 组装层最后一处直接构造计划种子的代码退出。

相对 `20eb65e08`，Coding 和 Composition 各减少 6 行，分别为 59,624 和 6,864 行。Package 为 16,293 行。Harness 增加 6 行至 416,835，Hosting 为 14,609 行，其他生产 Python 为 165,710 行，系统生产 Python 持平于 656,778 行。测试源码无变化。距 Coding 的 20,000 行上限还差 39,624 行。

用 Git 跟踪的 461 个生产文件重新核算。AST 对非占位函数体的物理语句跨度去重并排除首段文档字符串后，共 22,509 行，体外还有 37,115 行。Package 的 86 个函数体跨度至多 5 行的文件合计 4,754 行，其中 Worker 63 个文件、3,247 行。要追近目标，需要按真实历史读写和公开入口证明哪些记录、导入和接线能随整组文件退出。这些数字只度量库存。

本批 Linux 共通过 112 项，包括冻结启动轨迹、围栏 Product 单一租约和受管禁用历史。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows 和 macOS 未执行。上批仓库 Goal 较宽回归最终通过 184 项。职责复核采用本地架构方法 `0f9bd3f`。

### C07 Windows 持久历史读取与切换审阅

Package Product 的同一读取入口在预切换读取、已切换读取与切换候选审阅中借用 Product 根描述符。初读和复读使用相同的检查点、基础文件与切换标记读取配置。切换标记结果校验归现有读取命令，仍在关闭根描述符、复核 GC 权限和退出外层 guard 后判定。审阅保留重建检查点前后的两次独立读取。Coding 保留历史记录名义类型、解码器绑定和两个公开读取入口。

相对 `63a665f66`，Coding 和 Package 各净减 2 行，分别为 59,622 和 16,291 行。Harness 净减 2 行至 416,833，Hosting 为 14,609 行，其他生产 Python 为 165,710 行，系统净减 4 行至 656,774。测试源码行数持平。此次边界整理未退出整组历史记录，距 Coding 20,000 行上限仍差 39,622 行。

Linux 回归 333 项通过，包含 171 项固定持久历史回放，43 项跳过，8 项按标记排除。额外的 Harness 与架构回归通过 25 项，32 项跳过，C50、C51、C55 的三项消费者位置断言在干净父提交上同样失败。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

按 AST 对函数和方法体跨度去重，Package 共 2,429 行，其中名称含 Worker 的文件合计 800 行。其余行包括兼容类型、导入、公开签名和模块级的产品绑定。较集中的函数体在 Composition 的启动装配和 Adapters 的仓库 Goal，分别为 1,329 和 864 行。后续按完整事务对照现有 Session、HarnessWork 和 AppHost 的执行边界，单列仍有消费者的 Package 兼容记录。

### C12 仓库 Goal 可信审阅记录

现有 HarnessWork `TrustedReviewRecord` 按当前修订、epoch 和库存选择最后一条全量验证，并用同一身份构造处理当前审阅和历史回放。它还校验审阅 Work 的记录内容、已有验证、命令、意图摘要和批准所需的验证结果。直接入口、Hosted 审阅及冷读共用这些规则。Coding 保留仓库范围、审阅覆盖要求、文件读取和执行授权。旧记录字段、摘要计算、报告角色和 Work 操作身份沿用原格式。

相对 `8af8c2739`，Coding 减少 71 行至 59,551，均在 Adapters，该组件现为 5,226 行。Package 保持 16,291 行。Harness 为 416,833 行，Hosting 为 14,609 行，其他生产 Python 在 HarnessWork 增加 87 行至 165,797 行，系统增加 16 行至 656,790 行。增量用于把实时命令和历史报告的身份边界放在同一个类型化记录组件中。测试源码无变化。距 Coding 20,000 行上限还差 39,551 行。

本批 Linux 定向回归通过 144 项，覆盖仓库、Hosted、预算、当前会话和交互 Goal。与父提交的 144 组验证筛选及审阅历史对照一致，覆盖验证阶段、修订、epoch、库存、命令、摘要和验证通过状态。架构依赖回归 5 项通过。离线 AI 检查 943 项通过，覆盖率 90.44%。Ruff、定向 mypy、包依赖和文档检查通过。职责复核采用本地架构方法 `0f9bd3f`。

### C12 Hosted 可信审阅命令事务

现有 AppHost Goal 调用对象负责读取候选证据、调用受信审阅器、使用 HarnessWork 原记录校验响应、复核当前验证，再通过原有命令计数入口提交审阅。审阅前后继续复用同一取消、绝对期限和记录可用性判断。Coding 保留仓库材料范围和校验、已配置审阅器、产品执行阶段与仓库 Goal 命令接口。

相对 `f8b1120a9`，Coding 减少 27 行至 59,524，均在 Hosted，该组件现为 7,346 行。Package 为 16,291 行，Harness 为 416,833 行，Hosting 为 14,609 行。AppHost 增加 49 行至 28,453，其他生产 Python 合计 165,846 行，系统增加 22 行至 656,812。新增部分使调用对象显式接收不含产品配置的审阅端口。测试源码无变化。距 Coding 20,000 行上限还差 39,524 行。

Linux 非 live 回归 73 项通过，覆盖 Hosted 仓库 Goal、预算和标准 Hosted Goal。27 组父提交对照的检查点、记录复核顺序、审阅请求和命令字段一致，覆盖审阅拒绝、证据过期、记录异常、提交失败和各检查点的取消。现行依赖方向 3 项断言通过。G11 的旧适配器导入断言仍失败，其测试文件与被检查的适配器均经 Git 核对与父提交逐字一致。Ruff、定向 mypy、包依赖和文档检查通过。职责复核采用本地架构方法 `0f9bd3f`。

### 插件租约 Desired State 复核和诊断

现有 Harness Session 插件租约从同一 Desired State 快照判断 Base 与 Capability 是否要重启，并生成固定顺序的诊断字段。Coding 的管理变更记录保留原类名、模块、字段与 slots，两个产品调用方继续沿原租约读取。插件准入、禁用及更新政策由现有产品和管理入口处理。

相对 `1967aeae9`，Coding 减少 34 行至 59,490，均在 Plugin Manager，该组件现为 2,064 行。Package 为 16,291 行。Harness 增加 45 行至 416,878，Hosting 为 14,609 行，其他生产 Python 为 165,846 行。系统增加 11 行至 656,823。接收端增量用于共享记录字段和生成原名义类型的接口。测试源码无变化。距 Coding 20,000 行上限还差 39,490 行。

Linux 上 56 项插件生命周期回归和 4 项依赖检查通过。父提交对照核对了 27 种 Desired 状态与修订组合的结果和诊断字段，以及 6 种 pickle 协议的反序列化。公开构造签名、注解、slots 和模式匹配字段一致。Ruff 和包依赖检查通过。定向 mypy 报告已有的私有 `_CODING_PRODUCT_ID` 注解缺口，原文件复验相同。原生 Windows、macOS 和宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### C08 Windows 归档客户端工作区复核

Windows 私有数据客户端的只读预览与修改命令使用既有 Harness Package Product 保管入口，在操作成功后、原生描述符或应用租约关闭前复核绑定的工作区。Workspace 使用同一身份读取程序，Windows 客户端仍可收到原生查找异常。只读入口继续使用只读 epoch、已有状态根和 GC 读取，Arch 产品范围及写入批准仍由原 Coding 路线决定。

相对 `e91283de3`，Coding 和 Package 各减少 8 行，分别为 59,482 和 16,283 行。Harness 增加 16 行至 416,894，Hosting 为 14,609 行，其他生产 Python 为 165,846 行。系统增加 8 行至 656,831。接收端增量用于保留平台异常差异和明确定义成功返回前的检查时机。现有测试净增 5 行。距 Coding 20,000 行上限还差 39,482 行。

Linux 相关回归通过 81 项，架构依赖检查通过 4 项。72 组目录身份对照和 14 组读写保管对照与父提交一致，包含目录变化、查找异常、回查失败和清理失败的错误顺序。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows 与 macOS 未执行。职责复核采用本地架构方法 `0f9bd3f`。

### 旧版库存的本地安装定位和内置意图投影

Harness Package Product 的库存事实统一按 Plugin ID 定位第一个已安装的本地记录，供实时 Source 重新取得和冻结批准复核共用。内置意图记录的投影同时供公开库存和三个审阅入口复用。Coding 保留名义记录、旧公开读取入口，以及原有绑定对象的身份。两路审阅继续各自复核原有围栏、回执和历史。

相对 `040c5f8f5`，Coding 和 Package 各减少 2 行，分别为 59,480 和 16,281 行。Harness 增加 5 行至 416,899，Hosting 为 14,609 行，其他生产 Python 为 165,846 行。系统增加 3 行至 656,834。测试源码行数持平。距 Coding 20,000 行上限还差 39,480 行。

Linux 上 41 项旧版库存、锁证据和 Source 回归通过，依赖检查通过 4 项。32 组父提交对照覆盖已安装状态、冻结与名义绑定、内置意图、移除集合和 Desired 摘要，并核对定位缺失和首条匹配语义。Ruff、定向 mypy 和包依赖检查通过。原生 Windows、macOS 和宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### Extension 作者工具的离线试跑

现有 Harness Plugin Authoring 接管源码捕获与摘要、临时工作区的准备和清理、离线试跑阶段报告，以及实际 Session 上的 Extension 发现、工具选择与结果核验。它复用已有源码捕获、临时 Home 和工具结果校验。Coding 提供源码目录和命名规则、Product 引导、Session 配置及作者 CLI。公开报告字段、失败阶段、临时目录清理顺序和原有信任假设保持一致。

相对 `25eb4bd33`，Coding 减少 79 行至 59,401，均在 Authoring，该组件现为 464 行。Package 为 16,281 行。Harness 增加 108 行至 417,007，Hosting 为 14,609 行，其他生产 Python 为 165,846 行。系统增加 29 行至 656,863，增量用于共用入口的类型边界和产品参数。测试源码行数持平。距 Coding 20,000 行上限还差 39,401 行。

9 组父提交对照的报告键顺序、Product 调用和工作区清理一致，覆盖无效或缺失源码、名称校验、引导失败和三个试跑阶段。Linux Authoring 与相邻回归通过 172 项，1 项跳过，1 项按选择器排除。最终目录绑定复验通过 3 项，另有 4 项依赖断言通过。插件读写边界清单有一项失败，与干净父提交的差异一致。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### Worker CLI 的 Product 打开与 Windows 锁标记

Linux 和 Windows Worker CLI 用同一 CLI 执行入口按原关键字打开绑定的 Product，Coding 仍选择平台、候选模式和产品类型。Windows Supervisor 已用 C5 及其他 Windows 日志共用的 `WindowsJournalFileIO.mark_initialized` 写入锁内提交标记。Supervisor 原有的标记冲突和短写错误由同一文件操作按原顺序报告。

相对 `9a89b2636`，Coding 减少 4 行至 59,397，均在 CLI，该组件现为 4,305 行。Package 为 16,281 行。Harness 减少 2 行至 417,005，Hosting 为 14,609 行，其他生产 Python 为 165,846 行。系统减少 6 行至 656,857。测试源码行数持平。距 Coding 20,000 行上限还差 39,397 行。

Linux 上 Worker Journal、Supervisor、激活状态与双平台 CLI 定向回归通过 202 项，1 项跳过，2 项按选择器排除。最终代码在 Journal I/O 兼容探针和现有架构检查中通过 194 项，其中包含前一轮的兼容探针。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### Session 启动工厂交接与资源预览

SDK 的独占工厂由 Harness Package Product 转移，CLI 运行时借用应用工厂，Hosted 通过 AppHost 保有原 Writer 和失败后待清理的 Session。普通入口共用 Harness 的 Writer 准入和未绑定工厂回收，Resume 另有按原阶段执行的当前批准复核。三个入口的基础 Catalog 构造、Workspace 接线和刷新由现有 Harness Session 执行。合并保管范围会改变模型准备、批准或交付失败的清理责任。

SDK 和 CLI 的服务预览现从 Session 构造绑定取用同一份 Extension Runner 工厂，实际 Session 构造和预览继续各自管理资源与诊断。曾尝试合并基础 Product 扩展外部资源和加入 Capability 后的名义记录更新。两条路线已使用 Harness 的资源字节捕获和编译证据复核。额外的记录组装方法增加 12 行生产代码，试改已撤回。

相对 `418fd1b3a`，Coding 净减 2 行至 59,395，均在 Composition，该组件为 6,862 行。Package 为 16,281 行，Harness 为 417,005 行，Hosting 为 14,609 行，其他生产 Python 为 165,846 行，系统净减 2 行至 656,855。测试源码持平。距 Coding 20,000 行还差 39,395 行。

重新核算 461 个 Coding Python 文件，函数或方法体语句物理跨度覆盖 22,348 行，函数体外的导入覆盖 10,259 行，余下 26,788 行含签名、记录、模块级接线、空行和注释。即使删除上述全部函数体与导入，仍超过目标 6,788 行。Package 的 110 个 Worker 文件共 7,594 行，函数体覆盖 802 行，函数体外的导入覆盖 2,014 行。仍需核对能够随现有共同实现一起退出的内部记录和调用路径。旧版升级仍由已安装的 `loushang-package-cutover` 使用，相关入口的退出需要已支持的替代升级路径。

Linux 上 36 项启动与交接定向回归、4 项 CLI 扩展参数回归通过。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### Worker V2 历史回读与 Windows GC 引用

现有 Harness Worker Preparation 统一执行准备记录的重读及缺失判定，Start Gate、Receipt、Activation 和 Opt-in 调用原读 owner，继续用各自的错误类型与消息。Start Gate 单条查询和库存共用一次读取及归档拼接。原 V1/V2 选择、归档覆盖顺序、库存排序和交付前的权限复核保持原样。Windows Package Product 的 GC 库存与 Linux 保留查询共用按 attempt 匹配 Package 引用的实现，仍只借用读权限。

核对了名义兼容的可退出条件。Coding 的两个私有历史访问别名仍接收早期协议 4/5 序列化的查找，原基线留有 8 条旧路径的对照。当前恢复和读取入口依赖的公开记录仍保留原名义类型。本批收益全部来自共享历史内部去重。

相对 `f890603a0`，Coding 59,395 行，其中 Package 16,281 行。Harness 减少 19 行至 416,986，Hosting 14,609 行，其他生产 Python 165,846 行，系统净减 19 行至 656,836。测试源码持平。距 Coding 的 20,000 行上限还有 39,395 行。

Linux 上 200 项 V2 读写、归档与 Windows 库存合同回归通过。第二组含归档接管、源段退休、恢复和现有架构检查，共 226 项通过。C50 的 Hosted Canary 消费集合和 C54 的 Windows 库存依赖白名单各有一项失败，用父提交的源码输入复查后，断言位置与差异一致。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### 托管服务并发启动与输出采集结算

现有 AppHost 服务控制在单次启动收回本地 owner 后，按原预算观察并发启动获准的实例。Coding 命令选择该路径，仍负责产品身份、启动参数、平台预算和公开错误映射。观察只调用原状态入口，保持首次错误、清理失败时提前退出和状态为 starting 时的预算延长。现有 AppHost 本地应用启动 owner 接管应用关闭后的输出采集工厂结算。应用已经关闭时，可通过同一命令重试尚未结算的采集，保持独立的结算状态。

相对 `b47c46e1d`，Coding 减少 47 行至 59,348，均在 Hosted，Hosted 为 7,299 行，Package 为 16,281 行。Harness 为 416,986 行，Hosting 为 14,609 行，其他生产 Python 增加 58 行至 165,904，增量均在 AppHost。系统生产 Python 增加 11 行至 656,847，成本用于保留 AppHost 单次控制的现有默认行为和显式启用并发观察。测试源码持平。距 Coding 20,000 行还有 39,348 行。

Linux 定向验证通过 132 项，1 项跳过、3 项按宿主运行时选择器排除。10 组父提交对照覆盖并发观察的状态、错误、截止时间及命令顺序，最终代码另外复核默认行为和带清理失败备注的原错误。Ruff、定向 mypy、包依赖与文档检查通过。原生并发启动、Windows 和 macOS 专项仍待验证。职责复核采用本地架构方法 `0f9bd3f`。

### 协作 CLI 的确定性模型与标准运行时

现有 Harness 多代理 CLI 接管显式 `--provider scripted` 的模型选择与运行时装配。固定模型通过现有 Model Catalog 注册，原 Coding 的两层选择和运行时转发退出。脚本响应对应 Harness 自有协作配方。Coding 保留角色上下文、产品 Session 构造和三个兼容导出。父提交的模型、Provider 快照、六类完整事件序列和两个旧函数 pickle 路径对照一致。普通模型继续由标准选择器解析，确定性模型仍按需加载。

相对 `d21674978`，Coding 减少 174 行至 59,174，全部来自 CLI，该组件为 4,131 行，Package 为 16,281 行。Harness 增加 156 行至 417,142，Hosting 为 14,609 行，其他生产 Python 为 165,904 行。系统生产 Python 净减 18 行至 656,829。测试源码持平。距 Coding 的 20,000 行上限还差 39,174 行。

Linux 上最终代码的 Coding 与 Harness 协作定向回归通过 37 项，通用 Coding CLI 回归通过 266 项。真实 CLI 的 `parallel-review` 与 `debate` 均完成。普通命令导入和缺省模型解析保持 scripted 模型未加载。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 及宿主运行时专项未执行。职责复核采用本地架构方法 `0f9bd3f`。

### Hosted Resume 历史刷新与视图保管

AppHost 的 canonical Transcript Catalog 持有从原 Writer 更新到替换历史视图的完整流程。挂接时沿原路径复核 Catalog 准入和历史修订。修改模型或思考级别后，由现有 Harness Transcript 证明新的 Header 和记录对应原 Writer，AppHost 发布新视图再关闭旧视图。Coding 保留原 Resume Source 名义类型、字段、读取预算、错误类型和历史投影。

相对 `3403a3f07`，Coding 减少 15 行至 59,159，均在 Hosted，该组件为 7,284 行。Package 为 16,281 行，Harness 为 417,142 行，Hosting 为 14,609 行。其他生产 Python 增加 56 行至 165,960，增量位于 AppHost 的保管边界和类型配置。系统生产 Python 增加 41 行至 656,870。现有测试增加 13 行。Coding 距 20,000 行仍差 39,159 行。

同一版本的 Package 中，106 个 Worker 模块有 7,373 行，函数体语句覆盖 801 行。30 个旧版模块有 2,693 行，函数体覆盖 479 行。函数体覆盖含已共享调用，两组数字用于核对可整组退出的入口、历史记录和绑定，实际收益按消费者切换后核算。职责复核采用本地架构方法 `0f9bd3f`。

Linux 的 Hosted Catalog、会话、模型、工作区接线、Resume 规划和 AppHost 集成回归通过 97 项，跳过 2 项。现有真实 Writer 回归增加了旧修订拒绝、更新后记录一致和旧视图关闭的核对。两组历史冻结探针在隔离父提交及本批均为 22 项通过与 44 项失败。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 及宿主运行时专项未执行。

### 旧版数据迁移的管理历史核验

围栏前的数据迁移准入、内建插件准入和围栏后的库存读取共用 Harness Package Product 的 Legacy Inventory Reader 核验管理操作、退休及 Instance runtime 记录。保留旧文件字节上限、锁标记检查、各入口原始异常类型和诊断，以及读取发生在各自围栏两侧的时点。前三条路线继续调用同一个既有管理历史解码器。18 组父提交对照的读取端点、错误类型、诊断参数及记录输入完全一致。

相对 `023feff75`，Coding 59,159 行，其中 Package 16,281 行。Harness 减少 12 行至 417,130，Hosting 为 14,609 行，其他生产 Python 为 165,960 行，系统净减 12 行至 656,858。测试源码持平。距 Coding 的 20,000 行上限还差 39,159 行。

Package 的 30 个旧版模块中，首道围栏的审阅和接受占 8 个文件、657 行，本地数据采用占 11 个文件、966 行，证据和库存占 11 个文件、1,070 行。离线 CLI 仍实际接入本地确认、首次采用以及已接受操作的重放。读回与重放还依赖既有 Source 作用域、固定记录字段、批准回执和原始事务身份。后续核对整组兼容入口是否能退出时，需同时覆盖存量工作区恢复与原名义记录。职责复核采用本地架构方法 `0f9bd3f`。

Linux 的离线切换 CLI、旧库存与 Source 证据回归通过 159 项，跳过 42 项，执行选择排除 7 项。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### 双平台备份保留投影

Harness Package Product 的备份保留投影共用一个产品协议绑定，统一到期墓碑、版本摘要及保留记录生成。POSIX 继续在原 Epoch 复核后计算修订，Windows 在原 GC 读锁内计算摘要、退出后复核读权限再交付。保留 Windows 对暂存日志、已重命名档案及 Product 历史的检查。Coding 保留 Arch Installation、原档案编解码和到期日志类型，以及现有摘要域、前缀和平台诊断。

相对 `c5c9e6587`，Coding 和 Package 各减少 13 行，分别为 59,146 和 16,268 行。Harness 减少 3 行至 417,127，Hosting 为 14,609 行，其他生产 Python 为 165,960 行。系统净减 16 行至 656,842。兼容探针净增 10 行，继续从等价边界注入原档案清单并与冻结结果比较。距 Coding 的 20,000 行上限还差 39,146 行。

21 组父提交差分对照覆盖无档案、正常保留、到期各阶段、重新出现的档案、收据缺失、跨 Installation、I/O 失败和 Windows 暂存及目录身份变化。返回状态、修订输入、读操作和守卫顺序一致。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 33 项备份、CLI、到期状态和历史归档兼容回归通过。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### 已围栏 Base 与外部资源的声明编译

Harness Session 的 Product Composition 在同一个编译入口读取已选数据声明、投影候选、绑定所有者并编译到标准 Agent Host。真实 Base-only、独立外部资源及 Base 扩展均使用此入口。Base 仍核对声明是否覆盖整个已选计划，外部路线保留自身的信任合并和所有者排序。Coding 保留具体 Base 选项、Product 错误、名义结果类型和编译后的资源记录。

相对 `6c5bde93e`，Coding 减少 5 行至 59,141，均在 Composition，该组件为 6,857 行。Package 为 16,268 行。Harness 增加 2 行至 417,129，Hosting 14,609 行，其他生产 Python 165,960 行，系统生产 Python 净减 3 行至 656,839。测试源码持平。距 Coding 的 20,000 行目标还差 39,141 行。

12 组父提交对照覆盖主要成功路径、遗漏或重复声明、未选声明、各阶段异常与最终结果顺序。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上真实 Base 启动、围栏 Product 外部数据、Base 禁用后的外部资源以及历史声明投影回归共 41 项通过。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### Goal 的 Session Work 提交

HarnessWork 的现有 Session Turn Executor 生成原始 Work Operation、步骤规格及可选 Transcript handoff。计算器修复、仓库修复与交互任务共用该入口。交互任务仍只记录逐步骤作用域，计算器保留初始作用域，仓库保留单次修复规格及独立子 Session 委托准入。Coding 持有原有 Method 选择、工具边界、工作区、审阅与执行配置。

相对 `a3b14f97b`，Coding 减少 43 行至 59,098，均在 Adapters，该组件为 5,183 行。Package 为 16,268 行，Harness 为 417,129 行，Hosting 为 14,609 行。其他生产 Python 在 HarnessWork 增加 29 行至 165,989，系统生产 Python 净减 14 行至 656,825。测试源码持平。距 Coding 的 20,000 行上限还差 39,098 行。

18 组父提交差分对照核对单步、多步、三类原始记录形状及 Transcript 来源的成功和拒绝结果。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 78 项 HarnessWork Session、旧记录、真实计算器及仓库修复、委托和交互 Goal 回归通过。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### Goal 单步检查与审阅的 Work 候选

HarnessWork 在同一处构造报告 Work 的 Operation 和单步规格。仓库与交互任务的检查、审阅共用原执行器与取消绑定；计算器检查先构造不可变候选，再以该候选绑定证据复核，沿用原来的仅执行绑定。保留各路线的计划 ID、步骤 ID、原始输入和失败报告规则。

相对 `14695e5c8`，Coding 减少 7 行至 59,091，均在 Adapters，该组件为 5,176 行。Package 为 16,268 行，Harness 为 417,129 行，Hosting 为 14,609 行。其他生产 Python 在 HarnessWork 增加 13 行至 166,002，系统净增 6 行至 656,831。测试源码持平。距 Coding 的 20,000 行目标还差 39,091 行。

15 组父提交对照核对检查及审阅记录、无效输入和执行器／取消绑定。曾尝试合并报告执行器，仓库与交互路线的失败后写入策略不同，原型会使系统净增约 40 行，该实现已撤回。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 32 项现有回归通过，覆盖历史记录、计划、仓库与交互审阅、关闭和真实 Hosted 路线。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### 插件预览与操作说明的只读请求

Harness RPC 使用同一条工作区读取和输出流程解析预览与操作说明，继续按各命令自己的公共错误码发送结果。Coding 的同名 SDK 查询使用 Harness Workspace 的身份复核包住绑定与投影。RPC 在绑定前构造请求，SDK 在绑定后构造，沿用各入口的失败顺序。Coding 保留具体 Product 查询、配置和修复提示。

相对 `91070f943`，Coding 减少 10 行至 59,081，均在 Plugin Manager，该组件为 2,054 行。Package 为 16,268 行，Harness 增加 11 行至 417,140，Hosting 与其他生产 Python 分别为 14,609 与 166,002，系统增加 1 行至 656,832。测试源码持平。距 Coding 的 20,000 行上限还差 39,081 行。

Linux 上 44 项既有回归通过，覆盖 RPC 投影、错误脱敏、CLI/SDK 只读和工作区替换。30 组父提交调用轨迹一致。Ruff 和依赖事实检查通过。定向 mypy 对 SDK 的既有 `_CODING_PRODUCT_ID` 存根错误在父提交同样复现。原生 Windows、macOS 与宿主运行时专项未执行。

复核剩余 Package 188 个文件、16,268 行，其中函数体语句覆盖 2,416 行。文件名包含 `worker` 的 110 个文件共 7,594 行，其中函数体语句覆盖 800 行。按 AST 语句跨度去重，排除首个文档字符串和单独的 `pass`、`...`。这两项包含产品规则和对共享 owner 的调用。Package 要到 2,000 行，即使全部 2,416 行函数体退出，仍需从绑定和契约等其余源码退出 11,852 行。应沿外部调用和历史记录继续核对完整的兼容入口，按真实可删除量排序。职责复核采用本地架构方法 `0f9bd3f`。

### Session 的压缩策略与 Provider 上下文

现有 Harness Session Composition 在执行普通、单调用和 Provider 压缩时统一读取当前 CompactionSettings，并在 Provider 路线从原 Agent 状态投影提示、工具和窗口。单调用容量预判复用同一设置来源和 Coding 的容量查询。Coding 保留摘要模板、文件操作标记与既有替换入口。

相对 `68a1c1647`，Coding 减少 64 行至 59,017，均在 Session，该组件为 2,423 行。Package 为 16,268 行，Harness 增加 61 行至 417,201，Hosting 与其他生产 Python 分别为 14,609 与 166,002，系统净减 3 行至 656,829。测试源码持平。距 Coding 的 20,000 行上限还差 39,017 行。

Linux 上 78 项既有回归通过，覆盖 Provider 和本地压缩、会话队列与中断、分支摘要、Hosted 命令及 Harness Session Composition。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### 私有数据操作的计划文件读取

Harness CLI 的现有 Package Operator Record Input 统一打开 CLI 路径并校验删除、恢复和备份过期的计划指纹。三个入口继续使用各自的记录解码器。Coding 保留 Installation 选择、POSIX 和 Windows 的 Product 准入、恢复确认输入与提交顺序。

相对 `b5cf2fc65`，Coding 减少 9 行至 59,008，均在 CLI，该组件为 4,122 行。Package 为 16,268 行。Harness 增加 9 行至 417,210，Hosting 与其他生产 Python 分别为 14,609 与 166,002，系统合计 656,829 行。测试源码持平。距 Coding 的 20,000 行上限还差 39,008 行。

按 Git 跟踪的 461 个 Coding Python 文件重新统计，函数体语句覆盖 22,028 行，函数体外导入覆盖 10,227 行，其他声明、签名、绑定、注释和空行为 26,753 行。函数体跨度按文件去重，排除首段文档字符串和单独的 `pass`、`...`。Composition、Adapters、Hosted 的函数体语句分别覆盖 3,281、3,253 和 3,228 行，包含产品语义和共享调用。以剩余可执行编排排序，优先核对三者的实际入口与 Harness 或 AppHost 的现有 owner。Package 继续按公开类型、历史记录和外部调用核对能退出的整组绑定。该统计是盘点证据，职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 17 项既有回归通过，含 CLI 删除与重放、恢复、过期、工作区替换和 Windows 候选合同。30 组输入对照覆盖三个计划类型的成功、缺失、编码失败、重复键、上限和指纹不符。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### 本地与托管 Hosted 的启动准入

AppHost 统一检查私有连接目录、持久存储及准入状态的目录隔离，最后复核闭合监听记录。普通前台与托管默认路径也复用原有的路径重叠判断。AppHost 通过现有预算校验保持首次启动与重试的同一上限。Coding 保留 Product 启动类型、托管 Mux 身份、根目录选择和原错误信息。

相对 `949c02132`，Coding 减少 13 行至 58,995，均在 Hosted，该组件为 7,271 行。Package 为 16,268 行，Harness 为 417,210 行，Hosting 为 14,609 行。其他生产 Python 在 AppHost 增加 12 行至 166,014，系统净减 1 行至 656,828。测试源码持平。距 Coding 的 20,000 行上限还差 38,995 行。职责复核采用本地架构方法 `0f9bd3f`。

Linux 上 153 项既有回归通过，覆盖真实本地 Hosted、托管启动、连接与持久根目录隔离、断线和关闭。120 组父提交对照的启动验证结果一致，包含无效端点、链接、缺失目录和多种根目录重叠。Ruff、定向 mypy、包依赖及文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### Continuity 索引的历史预览

Harness Indexed Session Continuity 统一把转录 Header 与索引身份复核、只读分支选择、尾段降级和数据规划状态投影为预览结果。沿用 Transcript 原有来源复核与只读格式化。Coding 保留历史元数据解释及原生 Runtime 和轻量读取路线选择。尾段可显示，后台 Resume 规划仅在完整观察通过后启动。

相对 `6a63314d6`，Coding 减少 49 行至 58,946，均在 Session，该组件为 2,374 行。Package 为 16,268 行。Harness 增加 71 行至 417,281，增量包含跨组件读取结果的结构类型和展示契约。Hosting 与其他生产 Python 分别为 14,609 与 166,014，系统增加 22 行至 656,850。测试源码持平。距 Coding 的 20,000 行上限还差 38,946 行。

Linux 上 120 项既有回归和兼容探针通过，覆盖索引预览、历史分支、超出预算的尾段、换代、后台规划、取消与 Hosted 模型选择。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Resume Plan 的 owner 引用复核

现有 Harness Resume 计划校验集中验证输入与选择的 owner ID 和摘要，并使用原有排序、唯一性和名义类型检查复核缓存以及 Writer 准入的输入。Coding 保留公开记录、产品 Owner 名称、选择代号和错误类型。当前引用先通过形状检查，再与原 Plan 比对，仍按原次序判定类型、顺序和过期错误。

相对 `f82d8be91`，Coding 减少 12 行至 58,934，均在 Resume，该组件为 2,513 行。Package 为 16,268 行。Harness 增加 29 行至 417,310，Hosting 与其他生产 Python 分别为 14,609 与 166,014，系统增加 17 行至 656,867。测试源码持平。距 Coding 的 20,000 行上限还差 38,934 行。

Linux 上 68 项规划、缓存、Writer 准备和首条输入回归通过。最终错误文案调整后复验其中 39 项，115 组父提交对照的引用构造和过期结果一致。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Resume 规划的历史组合证据

Harness Resume 统一判定历史身份、组合来源、选中祖先、Binding 和未完成激活记录。同步与异步 Plan 继续以该判定决定是否向原有 ResourceLoader 读取目录输入。Coding 保留其组合注册表、产品身份认定和原公开比较记录。

相对 `4e9925859`，Coding 减少 33 行至 58,901，均在 Resume，该组件为 2,480 行。Package 为 16,268 行。Harness 增加 48 行至 417,358，Hosting 与其他生产 Python 分别为 14,609 与 166,014，系统增加 15 行至 656,882。测试源码持平。距 Coding 的 20,000 行上限还差 38,901 行。

Linux 上 87 项既有比较、同步和异步规划、历史预览与 Continuity 回归通过。512 组父提交对照覆盖不同来源、Binding、激活记录与多个冲突同时存在时的结果优先级。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Resume V1/V2 Binding 的字段与意图校验

Harness Transcript 的原有 Resume 编解码器统一处理两版 Binding 的公共字段与历史组合来源，同一 owner 检查 V2 Binding 与其准确意图的类型、摘要和记录 ID。Coding 保留原有 DTO、元数据键、版本预算和 Product 域摘要。Session 规划与 Transcript Binding 共用同一个历史组合来源结构。

相对 `0a1f85920`，Coding 减少 41 行至 58,860，均在 Resume，该组件为 2,439 行。Package 为 16,268 行。Harness 增加 56 行至 417,414，Hosting 与其他生产 Python 分别为 14,609 与 166,014，系统增加 15 行至 656,897。测试源码持平。距 Coding 的 20,000 行上限还差 38,860 行。

Linux 上 98 项既有 Binding、版本续接和历史读取回归通过。15 组父提交校验、错误与线路文档对照一致，包含 pickle 往返。扩展投影套件的前 18 个通过结果与 12 个失败在父提交和候选一致。失败来自旧注入位置及调度断言复现，两次扩展运行均停在后续等待并手动终止。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### Hosted Writer 的构造前配置与 Factory 保管

AppHost 的现有可写候选在原 Factory 保护范围内解析已记录模型，并绑定工作区工具策略。模型解析先于策略绑定，失败由原 Package Product guard 释放 Factory 并保留首个异常。Coding 保留 Factory 选择、工作区策略来源、Session 构造与产品接线。

相对 `54942da03`，Coding 减少 7 行至 58,853，均在 Hosted，该组件为 7,264 行。Package 为 16,268 行，Harness 为 417,414 行，Hosting 为 14,609 行，其他生产 Python 在 AppHost 增加 26 行至 166,040。系统增加 19 行至 656,916。测试源码持平。距 Coding 的 20,000 行上限还差 38,853 行。

Linux 上 42 项既有模型选择、托管启动、Factory 回收和命令回归通过。48 组对照覆盖模型先于策略的顺序、原异常及失败释放行为。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Goal 工作区库存观测

Harness Workspace 负责普通目录的递归观测、链接拒绝、文件摘要和预算执行。Coding 计算器继续决定目录深度、条目和字节上限，并要求 `calculator.py` 是普通文件。仓库 Goal 与交互 Goal 共用 Git 路径的文件、链接与缺失分类，保留各自的 Git 查询、外部链接处置及字节预算。

相对 `d09bdc390`，Coding 减少 30 行至 58,823，均在 Adapters，该组件为 5,146 行。Package 为 16,268 行。Harness 增加 54 行至 417,468，Hosting 与其他生产 Python 分别为 14,609 与 166,040 行。系统增加 24 行至 656,940，增量包含普通目录观测的预算和错误契约。测试源码持平。距 Coding 的 20,000 行上限还差 38,823 行。

Linux 上 Harness Workspace、计算器库存、仓库 Goal、交互 Goal 和 Goal 重构兼容套件的定向回归通过。12 组父提交对照覆盖正常目录、缺少入口、链接、四种预算、Git 和非 Git 目录，结果与错误类型及文本一致。Ruff、定向 mypy 和包依赖检查通过。原生 Windows、macOS 及宿主运行时专项未执行。

### Worker 回执与恢复入口复核

Coding 的跨平台回执、Windows 历史来源与恢复库存、POSIX 注册恢复及检查点共六个代表模块，合计 880 行。现有 Harness Package Product 执行回执发布与复核、Windows 历史关联和只读库存，Harness Worker 执行回执及检查点的编解码。实际 Coding 启动使用对应平台的回执 owner，Windows 崩溃恢复读取同一库存 owner。保留部分涉及 Coding 记录与错误身份、历史 codec 绑定、原生平台能力和产品选择，公开入口还由历史回执、孤儿修复及 Windows 不可观测状态的既有兼容用例覆盖。

对 Coding Package 与上述 Harness 两个 owner 的函数做 AST 对照，12 行及以上的函数没有发现完全相同的函数体。下一轮从兼容入口逐一核对现有消费者、旧模块路径和持久记录，优先整组退出可证明已无运行用途的入口。六个模块的库存没有计入精简量。职责复核采用本地架构方法 `0f9bd3f`。

在 `4626b6e56` 上复核 POSIX 注册、闸门及 C5 恢复和 Windows 崩溃恢复全链。13 个模块共 775 行。POSIX 的租约审阅、修复、载荷意图、重放及 C5 提交由 Harness Package Product 的 `_linux_worker_recovery` 执行。Windows 的 Job 缺席复核、原生和 Supervisor 结算、租约修复、退休及 C5 由既有 `WindowsProductWorkerCrashRecovery` 串联。Windows 历史预备另有可落盘的检查点与基准，恢复库存会拒绝遗留的未完成检查点，故普通启动缺少发布调用不足以证明这组可以删除。

从旧根模块导入复核 13 项模块身份，35 个导出的全局函数和类型通过 pickle 往返身份检查。Linux 上 Windows 检查点关联和退休重放合同 7 项通过，POSIX 原孤儿与 V2 恢复的 3 项实际宿主用例按既有选择器排除。原生 Windows 未运行。这组已有 Harness 执行 owner，整组退出仍需明确兼容支持范围和存量记录处置。

两套 POSIX 冻结探针首轮通过 142 项，另有一项反射断言仍指向 `add18b085` 迁移前的五个方法实现。将五项实现位置校正到现有 owner 后，受影响的 57 项值和接口探针全部通过。原冻结 API、签名、字段、字节和行为预期保留。生产 Python 与测试源码持平，方法实现位置的测试夹具净增 29 行。

继续查验 `Composition.bootstrap` 的 Session 构造到发布链。该入口同时消费普通、围栏和显式 Worker 准备结果，可对照 `SessionStartupCustody`、`AgentProductConstructionRuntime` 与实际 Hosted / SDK 调用，优先核实工作区资源交接、构造失败释放和发布后的资源接管是否还有重复实现。Coding 的 Composition Profile、Worker 显式选择、工具与语言服务配置仍属于产品。

### SDK 与 Hosted 的 Session 构造交接复核

以 `ab45a57ca` 为准。Coding `_create_agent_session` 跨度 946 行，其中嵌套的 `_create_session` 为 241 行，包含 74 行名义 Session 构造和 59 行延期 LSP 与 Worker 工具绑定。Hosted `create_session` 为 121 行，覆盖只读与可写候选分流、工作区工具、产品服务、已打开 Writer 和发布。上述跨度包含已迁移机制的调用点、产品配置及名义构造合同。

SDK 和 Hosted 都由 Harness 的 Writer 准入与工厂保管进入普通构造。Hosted 使用产品内部构造入口，工厂只在该入口外被守护一次。AppHost 构造前的模型与工具策略读取另有独立失败区间。Harness `SessionStartupCustody` 释放仍未发布的 Catalog 插件，`AgentProductConstructionRuntime` 负责完成构造后才失败的 Session。AppHost 在发布前保留可等待关闭的 Session 和原 Writer，包括初始模型写入失败后的清理重试。分别拥有这些区间是原生资源保持、批准和 Transcript 交付的现有契约。产品构造剩余的主要内容是可用工具、LSP、显式 Worker、工作区与多代理配置。

Linux 定向回归 20 项通过，覆盖未绑定工厂的释放、插件准备失败、Catalog 与 owner generation 回滚、Hosted 失败后清理重试，以及外部异常携带其他 Session 回收状态的情况。原生 Windows、macOS 与宿主运行时专项未执行。本轮生产和测试代码持平。Coding 为 58,823 行、Harness 417,468、Hosting 14,609、其他生产 Python 166,040，系统共 656,940 行。距 Coding 上限还有 38,823 行。

后续优先核对较大的 CLI 命令分派和会话外演进流程，按真实命令入口比较 SDK 与 Hosted 的共同执行层。构造后缀继续按产品边界逐项查验，已存在的回收守护范围保留。

### CLI 报告命令的帮助与输出选项

Harness CLI 的 `RaisingArgumentParser` 统一注册带非退出式帮助和 text/json 选项的报告子命令。Coding 的 AppHost canary、LSP 和 Harness 的 storage 共用同一组实现。Workspace 复用帮助选项，按原顺序继续登记特有位置参数、确认选项和格式。命令树、工作目录选项、请求策略及结果仍由原 CLI 决定。

相对 `2633857dc`，Coding 减少 7 行至 58,816，CLI 为 4,115 行。Harness 增加 12 行至 417,480，Hosting 与其他生产 Python 分别为 14,609 和 166,040，系统增加 5 行至 656,945。测试源码持平。距 Coding 的 20,000 行上限还有 38,816 行。

Linux 上四个入口的定向回归 22 项通过。与父提交对照了四组完整帮助文本和 69 种解析结果，涵盖默认选项、未知参数、帮助、非法格式和子命令 `cwd` 优先级。Ruff、定向 mypy 及文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### Hosted 前台客户端的进程准入

AppHost 既有前台控制器负责 mux 选择、完整启动请求的身份准备、剩余预算计算及唯一进程 owner 构造。Coding 继续在导入进程控制模块前检查命令期限，并提供程序入口、参数、终端 UI、工作区 scope 与产品 ID。终端模块的首次导入仍在进程 owner 构造之后，进程启动仍发生在原有控制任务内。

相对 `8846d3b63`，Coding 减少 18 行至 58,798，CLI 为 4,097 行。Harness 与 Hosting 分别为 417,480 与 14,609 行。其他生产 Python 增加 31 行至 166,071，增量在 AppHost 的前台启动绑定及其类型契约。系统增加 13 行至 656,958。测试源码持平。距 Coding 的 20,000 行上限还有 38,798 行。

Linux 上 Coding 前台客户端、发现入口和原行为对照通过 42 项。另有 AppHost Launcher、前台发现和 Hosted 目录回归 68 项通过。原探针继续验证两次期限读取、导入顺序、异常身份和清理重试。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### App 隧道凭据的生成与读取

AppServer 连接记录 owner 负责 app-only 隧道凭据的格式、文件命名、独立目录生成和读取。普通端点与隧道记录共用名称派生。托管 Mux 直接读取 AppServer 记录，Coding 保留适用的工作区判定、产品身份和旧模块入口。生成沿用独占目录与文件、写入同步、失败回收及重复生成拒绝。

相对 `e2f74d139`，Coding 减少 39 行至 58,759，Harness 与 Hosting 分别为 417,480 和 14,609。其他生产 Python 增加 44 行至 166,115，增量在 AppServer。系统增加 5 行至 656,963。测试源码持平。距 Coding 的 20,000 行上限还有 38,759 行。

Linux 定向回归 101 项通过、1 项按原生平台条件跳过、1 项按宿主运行时选择器排除。托管入口改为直接读记录后复验 29 项通过。对照父提交验证了记录字节、文件与目录权限、重复生成、损坏记录和注入同步失败后的回收及重试。原生 `lmux server provision-tunnel` 在私有临时目录通过首次生成与重复拒绝检查。Ruff、定向 mypy、包依赖与文档检查通过。Rust 隧道端到端、原生 Windows 与 macOS 专项未执行。

### 托管服务命令的预算、部署与错误转换

AppHost 托管服务协调器负责已安装入口的默认部署解析、启动与重启时限、启动竞争观测及客户端错误转换，再进入原服务事务。Coding 提供应用和端点身份、惰性启动请求以及兼容错误类型。Windows 启动及重启仍保留子进程准入的额外预算，非启动操作继续不解析启动工厂。

相对 `3a4e5aaef`，Coding 减少 37 行至 58,722，Harness 与 Hosting 分别为 417,480 和 14,609。其他生产 Python 增加 40 行至 166,155，增量在 AppHost。系统增加 3 行至 656,966。测试源码持平。距 Coding 的 20,000 行上限还有 38,722 行。

Linux 定向回归 81 项通过、1 项按原生平台条件跳过、3 项按宿主运行时选择器排除。26 组父提交对照覆盖预算及其计时顺序、未识别操作、工厂选择和错误原因。原生 `loushang-mux service status --json` 在独立空环境返回 `not_running`，没有创建服务状态。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows、macOS 和宿主运行时生命周期专项未执行。

### 外部服务管理器的前台 Mux 启动

AppHost Local Application 准备连接目录、发布就绪端点，并用同一个前台 Mux provisioner 在停止时关闭外部准入。Coding 保留原产品启动类型、应用和端点身份、历史路径及 Session 存储选择。原服务接管和清理由现有 `run_under_service_manager` 执行。

相对 `2fcdc9522`，Coding 减少 10 行至 58,712，Harness 和 Hosting 分别为 417,480 和 14,609。其他生产 Python 在 AppHost 增加 28 行至 166,183，系统增加 18 行至 656,984。增量用于显式的产品命令构造和前台 Mux 准入绑定。测试源码持平。距 Coding 的 20,000 行上限还有 38,712 行。

Linux 受管回归 44 项通过，包含真实前台进程重启、工作区连接与命名 Mux 延续。8 组父提交对照验证目录、构造、就绪与停止顺序及原异常身份。Ruff、定向 mypy、包依赖和文档检查通过。原生 macOS launchd、Windows 和宿主运行时专项未执行。

### Plugin 管理的 CLI、SDK 与 RPC 工作区准入复核

以 `e1f47f2dc` 为准。`management_binding.py`、`read_sdk.py`、`command_sdk.py` 及 RPC scope 合计 684 行。CLI 修复先核对已绑定的工作区和围栏，再固定身份并打开原管理端口。写 SDK 先解析布局和围栏，再取得目录身份。读 SDK 在解析布局前取得身份，并在返回客户端前复核。RPC 先清除上一 Session 的绑定，再用实际 Session 重新授权读和写。Harness 已持有路径与身份校验、RPC 工作区固定、管理端口、Desired State 修复重放以及支持状态的证据关联。Coding 壳中的顺序和产品 actor、policy revision、稳定错误与旧模块路径均参与现有契约。

试改将 CLI 修复的准入拼接移入现有 Harness Product，实现涉及唯一调用方、额外的 fence／port／authority 三个绑定，Coding 减少 9 行而系统增加 23 行，已撤回。后续优先处理能整组退出的内置制品、配置与历史读取链，再复核工作区壳是否能随整组迁移。当前 Package 为 16,268 行，Plugin Manager 为 2,054 行，Coding 58,712 行、Harness 417,480、Hosting 14,609、其他生产 Python 166,183，系统共 656,984 行。生产和测试源码持平。

Linux 受管回归 87 项通过、5 项跳过，覆盖旧工作区更换、无副作用读取、围栏拒绝、状态投影、RPC 分派和写入边界。原生 Windows、macOS 与宿主运行时专项未执行。

### 内置与旧版 Wheel 共用元数据封装

现有 Harness Package Product 打包器统一生成 `METADATA`、`WHEEL` 和 `RECORD`，内置制品和旧版工作区使用同一封装。两条链路保留各自的 Generator 标识，旧版路径仍在写入 ZIP 成员前读取可执行位。Coding 提供内置插件清单、固定摘要和公开入口，使用已有制品 owner。

相对 `566a8c10f`，Coding 和 Package 各减少 8 行，分别为 58,704 与 16,260 行。Harness 增加 8 行至 417,488，Hosting 为 14,609 行，其他生产 Python 为 166,183 行。系统生产 Python 共 656,984 行，测试源码持平。

Linux 受管回归与父提交加载对照均为 68 项通过、43 项历史探针失败及 1 项平台跳过，失败用例相同。对照验证三个内置 Wheel、包含可执行文件的旧版 Wheel 逐字节一致，以及旧版源文件缺失时的异常一致。原生 Windows 与 macOS 未执行。

### Hosted 仓库 Goal 的推进、验证与审阅

现有 AppHost Goal invocation 直接观察原 HarnessWork 批次和 Work 运行结果，按已完成修复、待验证、待审阅及最终证据调度原命令。命令预算、最终命令后的观察、记录可用性、取消检查和收尾时间沿用同一个调用对象。Coding 保留受保护仓库的读取、验证与审阅命令、评审材料、审阅人及批准策略。职责复核采用本地架构方法 `0f9bd3f`。

本批复核的 Windows Worker 历史库存与载荷入口已由 Harness Package Product 负责读取、事务和回收核对，Coding 对这些入口的剩余实现主要是名义类型、错误和产品准入绑定。该既有共享量计入基线。

相对 `70a51eae2`，Coding 减少 77 行至 58,627，Hosted 为 7,101 行，Package 为 16,260 行。Harness 417,488 行，Hosting 14,609 行，其他生产 Python 在 AppHost 增加 103 行至 166,286。系统增加 26 行至 657,010，增量为明确接收验证、证据和审阅的接口及调用点。测试源码持平。

Linux 非 live 回归 64 项通过。两项 G11 断言失败，分别检查原 Coding 服务适配器导入和 AppServer 行数预算，相关源码及断言与父提交一致。父提交对照的 144 组调度、命令字段及取消检查点轨迹一致。最终源码复验真实验证审阅和取消后拒收审阅结果，共 2 项通过。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows 和 macOS 未执行。

### 旧版 Catalog 的启动与刷新计划选择

Harness Session Startup Custody 在同一个入口选择补入已配置资源、编译显式 Product、准备启动能力插件或绑定 Base。初始化允许在没有 Base 计划时合并已配置资源，刷新仅从已固定的 Base 资源计划补全，保持无 Base 时的显式 Product 路线。缺少必需 Base 的拒绝仍先于显式 Product 与能力插件的冲突检查。刷新不创建新能力插件，也不替换启动时保留的 Base 准备。Coding 提供 Base 的资源计划、已配置资源准入、产品错误及名义准备类型。职责复核采用本地架构方法 `0f9bd3f`。

相对 `403d6600f`，Coding 减少 14 行至 58,613，Composition 为 6,843 行。Harness 增加 8 行至 417,496，Hosting 14,609 行，其他生产 Python 166,286 行。系统净减 6 行至 657,004。测试源码持平。

Linux 非 live 回归通过 53 项，覆盖 Catalog 初始化、组合准入、刷新发布、刷新取消、回滚和重试。父提交对照的 192 组计划选择、调用顺序、错误与保留对象一致。Ruff、定向 mypy、包依赖与文档检查通过。原生 Windows 和 macOS 未执行。

### Hosted 交互 Goal 的命令、审阅锁与状态

AppHost 的既有 Goal 附接对象同时持有命令提交和重放、已附接状态投影、审阅锁，以及审阅返回后的原 owner 和调用权限复核。Coding 提供当前模型、工具、工作区和 Transcript 的产品准入，以及审阅证据的原读取函数。历史只读查看继续通过原产品入口。职责复核采用本地架构方法 `0f9bd3f`。

相对 `0ceb9b89a`，Coding 减少 47 行至 58,566，Hosted 为 7,054 行。Harness 417,496 行和 Hosting 14,609 行均持平，其他生产 Python 在 AppHost 增加 67 行至 166,353。系统增加 20 行至 657,024。已有依赖断言增加一行，允许原 AppServer Goal 状态、审阅与视图契约由新的实际使用方导入。

Linux 非 live 回归 70 项和 AppHost 架构检查 6 项通过，覆盖命令断线与重放、审阅期间身份变化、附接清理失败后重试以及 Embedded 首次输入。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows 和 macOS 未执行。

### 备份到期的 Restore 确认与重放证据

Harness Plugin Management 统一定位最新 Restore 确认记录，调用方为 POSIX 确认读取、Windows 确认读取和 Windows 到期重放。两平台的到期历史共用确认身份、备份、Restore 完成摘要及目标的比对。Windows 到期事务接管借用 Restore 时的 Product 对象身份、布局和计划类型检查，确认与重放共用借用绑定。Windows 继续要求原生目录身份、暂存债务和已恢复字节证明。Coding 保留原记录类型、产品准入和兼容恢复入口。职责复核采用本地架构方法 `0f9bd3f`。

相对 `dc4518073`，Coding 与 Package 各减少 6 行，分别为 58,560 和 16,254。Harness 增加 23 行至 417,519，Hosting 为 14,609 行，其他生产 Python 为 166,353 行。系统增 17 行至 657,041。增量包含 Windows 事务使用的显式布局和 Product 绑定，以及原兼容入口需要的错误和类型参数。测试源码持平。

最终源码的 Linux 非 live 到期、恢复与冻结兼容回归通过 58 项。交叉批次的 Windows 合同、POSIX 备份与 CLI 端到端回归通过 37 项。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows 和 macOS 未执行。

### 仓库 Goal 的验证与可信审阅命令提交

HarnessWork 的既有 Session Goal owner 统一识别普通、验证与审阅命令的日志身份。独立验证先判断是否为原命令重放，只有新命令才交给产品核对库存、容量与预算。可信审阅沿原日志复核候选身份、验证通过状态与重复审阅，随后提交同一个 Goal 推进入口。调用方为仓库 Goal SDK 与 Hosted 路线。Coding 保留仓库读取、审阅范围、预算、批准政策、命令互斥和暂存清理。职责复核采用本地架构方法 `0f9bd3f`。

相对 `be383b8e6`，Coding 减少 24 行至 58,536，Harness 417,519 行，Hosting 14,609 行。其他生产 Python 在 HarnessWork 增加 46 行至 166,399，系统增 22 行至 657,063。增加的代码用于显式接收仓库证据和预算，并把重放、复核和提交接到原事务。测试源码持平。

Linux 仓库 SDK、Hosted 与预算非 live 广回归通过 126 项。父提交对照的 18 组准入、重放、拒绝与暂存清理轨迹一致。最终源码的审阅重放、独立验证与预算拒绝定向回归通过 4 项。Ruff、定向 mypy、包依赖和文档检查通过。原生 Windows 和 macOS 未执行。

### 产品工厂与 Resume 的剩余量复核

以 `573a4daaa` 为基线。普通 SDK 和 Hosted 都通过 `ResumeBootstrapAdmission.guard_ordinary_factory` 先核验 Writer，再保管未绑定工厂。应用内借用与单会话转移已经由 Harness Package Product 的 `FencedProductApplicationSelection` 完成。Resume 仍需在产品选择前后检查原批准主体，并在候选构造后复核，随后才能交接。Coding 在这条链上保留候选范围、平台与持久性选择、配置和稳定入口。复核采用本地架构方法 `0f9bd3f`。

Embedded 和 Hosted 共用 Harness Session 的后台计划槽和 Resource 的前台观测。Embedded 前台计算结束后仍由 Root 保留计划槽。Hosted 在前台计算完成后重新读取当前分离历史，复核匹配后关闭自己的计划槽。试改把两种策略塞进同一入口，Coding 少 4 行、系统增 18 行，并增加了延迟选择用的回调，已撤回。Hosted 关闭路径仅删除始终为空的私有交互表。

| 范围 | Python 文件 | 物理行 | 函数体跨度 | 其余物理行 |
| --- | ---: | ---: | ---: | ---: |
| 全部 Coding | 461 | 58,536 | 21,668 | 36,868 |
| Package | 188 | 16,254 | 2,415 | 13,839 |
| 其中 `product_worker_*.py` | 106 | 7,373 | 801 | 6,572 |
| Hosted | 48 | 7,054 | 3,048 | 4,006 |
| Composition | 20 | 6,843 | 3,277 | 3,566 |
| Adapters | 25 | 5,122 | 3,196 | 1,926 |
| Plugin Manager | 16 | 2,054 | 570 | 1,484 |

表以 Git 跟踪文件为准。函数体跨度以 AST 中函数和方法语句覆盖的物理行取并集，排除首段文档字符串，包含跨行语句内部空行。它用于辨认待核查的实现和边界，尚无据推导保留量下界。按基线算术，即使 Package、Hosted 和 Composition 三组全数退出，Coding 仍有 28,385 行。Package 自身比 2,000 行目标多 14,254 行，比整个组件的函数体跨度还多 11,839 行。

大批次需要沿一条真实消费链同时核对执行入口、记录族和依赖边。Package 的 Worker 分组含 185 个顶层类，其中 169 个已有基类，另有 1,919 行模块级导入和 432 行显式导出声明。Linux 已注册孤儿恢复和 Windows 历史语义读取可分别从 Harness Package Product 的 `_linux_worker_recovery` 和 `_windows_worker_history` 向调用方追溯。已冻结的记录、方法 owner 及导入路径见 `worker_registered_recovery_values_v1.json`、`worker_history_composite_values_v1.json` 和 `worker_c07_inherited_method_owners_v1.json`。Windows 的检查点与六类历史基线入口共 8 个文件、432 行，主体已由共享历史 owner 执行，GC 也接入原共享清单；Linux 的已注册载荷修复、C5 结算和清理证据共用 `RecoveryBindings`。下一批应从这些真实消费者追踪哪些内部转换可以成组退出，并按冻结记录核对仍需保留的名义类型。剩余减量需要同时从 Catalog 启动、Hosted 与 CLI 的执行入口着手。

本批 Coding 和系统生产 Python 各减 2 行，分别为 58,534 与 657,061。Harness 为 417,519，Hosting 为 14,609，其他生产 Python 为 166,399。测试源码持平。距 Coding 目标还差 38,534 行。

Linux 受管非 live 回归通过 71 项，覆盖 Hosted 模型恢复与首次输入、Embedded 的后台计划与前台复核、Writer 和工厂准入，以及失败释放。Ruff、定向 mypy、包级依赖事实和文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### 普通终端 Session 命令的消费路径

既有 HarnessTUI Conversation 控制器接管普通 Session 命令从 Catalog 解析、区分本地命令与会话命令、执行同步或异步端口到结果展示的流程。实际调用方是 Coding 的普通终端和 Screen 共用的控制器。Coding 提供当前 Session 的原命令端口，保有 Goal 与 Plugin 命令的产品准入、附件拒绝和优先级。别名使用 Catalog 已解析的调用名，状态展示沿用 `display`、`message` 与默认提示的优先级。职责复核采用本地架构方法 `0f9bd3f`。

本轮另核对 Windows Worker 检查点、六类基线和切换预检。旧日志、待发布阶段、精确重放与切换标记的核验由现有 Harness Package Product 的 `WindowsProductWorkerHistoryCommands` 承担。Coding 入口仍绑定冻结记录和明确读写动作，现有执行体计入基线。Linux 已注册 Worker 的预检、修复和结算亦由现有 Harness 事务执行，剩余 `RecoveryBindings` 主要提供具体历史记录与错误。盘点范围没有新增经验证的成组退出量。

相对 `61ffe942a`，Coding 净减 36 行至 58,498，UI 为 1,814 行。Harness 417,519，Hosting 14,609。其他生产 Python 在 HarnessTUI 增加 40 行至 166,439，系统生产 Python 增 4 行至 657,065，增量包含共享命令入口及其显式执行端口。测试源码持平。距 Coding 目标还差 38,498 行。

Linux 受管非 live 回归通过 133 项，覆盖普通终端、Screen、Goal 命令与导入边界。父提交对照的 360 组结果一致，其中 80 组实际调用命令，覆盖原调用名、别名、同步与异步执行、返回值封装、错误与提示优先级。Ruff、定向 mypy、包级依赖与文档检查通过。原生 Windows、macOS 和宿主运行时专项未执行。

### 包物化的同步与异步路径

Harness Resources 的现有 Package Materializer 统一生成远端安装记录、选择待更新记录、按原来源政策准入后端并结算进度和锁文件。实际调用来自旧工作区同步启动，以及 CLI 的安装、更新和临时物化入口。同步入口继续拒绝需等待的后端，异步入口继续等待后端。拒绝仍只产生一条错误进度，临时物化保持无持久化。CLI 的运行前设置检查与运行后安装共用现有包来源拒绝诊断。职责复核采用本地架构方法 `0f9bd3f`。

相对 `1bc5a33f5`，Coding 减少 2 行至 58,496，Harness 减少 22 行至 417,497。Hosting 14,609 和其他生产 Python 166,439 均持平，系统净减 24 行至 657,041。测试源码持平。Package SDK 的公开修复与当前 Plugin 查询已经由现有围栏 owner 执行，本批削减来自后端同步和异步重复流程。距 Coding 目标还差 38,496 行。

Linux 非 live 回归通过 68 项，覆盖物化、更新、CLI 来源拒绝和旧工作区启动。32 组父提交对照的结果、锁文件字节及守卫与进度顺序一致。Ruff、包级依赖和文档检查通过。定向 mypy 对照中，CLI 的两个诊断回调类型错误已消除，另外 41 条既有错误仍在，Materializer 无类型错误。原生 Windows、macOS 和宿主运行时专项未执行。

### 启动、挂载和列表的包来源路径

Harness Resources 的 Package Sources 统一按原设置层解析相对路径。调用方为同步启动的来源解析、挂载范围认证及 CLI 的包目录。解析与挂载共用声明读取，沿用项目、用户、会话的读取顺序。目录仍先读用户层，再读项目层和会话层，随后按原优先级选择重复来源。远程标识、旧键回退、会话层无基准目录的行为及过滤字段继续按既有规则处理。旧工作区的冻结 Source 快照保留独立的准入与只读协议。职责复核采用本地架构方法 `0f9bd3f`。

相对 `feff908ff`，Harness 净减 50 行至 417,447。Coding 58,496、Hosting 14,609、其他生产 Python 166,439，系统生产 Python 共 656,991 行。测试源码持平。Coding 距 20,000 行目标仍差 38,496 行。

Linux 非 live 回归通过 84 项，覆盖来源解析、包目录、资源挂载、CLI 列表和实际旧工作区启动。128 组父提交对照的来源输出、范围映射和设置读取轨迹一致。原生 Windows、macOS 和宿主运行时专项未执行。

### AppHost 托管 mux 的命令准入

AppHost Managed 持有 `lmux` 的命令语法、终端与确认校验、服务 ID 和操作 ID 校验。现有执行 owner、事件日志和参数解析共用追踪时长与日志条数上限。解析继续先处理范围、终端和确认要求，再检查托管标识，拒绝后不进入执行。Coding 保留入口、产品启动和终端绑定，以及隧道凭据的产品接线。职责复核采用本地架构方法 `0f9bd3f`。

相对 `92b7f1afa`，Coding 净减 91 行至 58,405。Harness 为 417,447，Hosting 为 14,609。其他生产 Python 在 AppHost 增加 137 行至 166,576，系统增 46 行至 657,037。成本来自轻量命令模块、显式终端端口和原 `lmux` 入口。测试源码持平。Coding 距 20,000 行目标还差 38,405 行。

Linux 非 live 回归 208 项通过。G9 与 G10 各有一项历史依赖断言失败，父提交复现同一文件、导入与断言位置，均指向已有的 `_foreground_client_control.py`。372 组父提交对照的解析输出、终端访问、分派和退出码一致，隧道分派在对照中使用替身。Ruff、定向 mypy、包级依赖与文档检查通过。原生 Windows、macOS 与宿主运行时专项待验证。

### AppHost 显式本地 Mux 的命令准入

现有 AppHost 前台启动集成持有本地 Mux 的连接选项、操作语法、关闭确认和终端准入，与同一集成已有的前台启动参数配合。实际入口为 `loushang-mux`，从连接信息和终端检查通过后才规范化路径、接入原客户端或产品启动。Coding 提供产品默认应用、服务子命令的安装策略和真实终端绑定。职责复核采用本地架构方法 `0f9bd3f`。

相对 `32a793a9d`，Coding 净减 43 行至 58,362，CLI 为 3,961 行。Harness 417,447，Hosting 14,609。AppHost 增加 64 行，其他生产 Python 为 166,640，系统净增 21 行至 657,058。成本来自前台集成公开给产品入口使用的注册与准入函数。测试源码持平，距 Coding 目标仍差 38,362 行。

304 组父提交对照的参数错误、帮助、终端探测顺序、输出和分派状态一致。Linux 非 live 回归共 21 项通过，含实际子进程启动、跨客户端创建、确认关闭和停止。Windows 服务回归跳过。两条 G17 测试等待恢复后的会话输出超时，换回父提交的两份源码复跑仍在同一等待阶段超时。Ruff、定向 mypy、包级依赖和文档检查通过。原生 macOS 和宿主运行时专项未执行。

### 托管应用启动的存储范围

AppHost 的前台启动集成接管托管应用路径准入。先验证应用 ID、规范路径和父目录，再检查应用状态与 Session 目录、附件目录和 Writer 目录的隔离，最后验证存储准入状态目录。AppHost 的部署调用方与前台启动共用 Session 存储范围检查。Coding 保留产品启动记录、Session Catalog 选择和调用者绑定。职责复核采用本地架构方法 `0f9bd3f`。

相对 `f87d2a2e6`，Coding 减少 13 行至 58,349，Hosted 为 7,039 行。Harness 417,447，Hosting 14,609，其他生产 Python 在 AppHost 增加 23 行至 166,663，系统净增 10 行至 657,068。测试源码持平，距 Coding 目标仍差 38,349 行。

另核对初始 Catalog 接口、托管插件准备和已安装 Capability 装配三个文件，现有 731 物理行，函数体语句跨度去重后覆盖 291 行。初始 Catalog 成功发布和失败释放已由 Harness Session 保管。试合并外部资源扩展和 Capability 装配的快照重建会因各自保留捕获证据增加代码，因而撤回。此次仅将启动存储隔离计为交付。

Linux 托管启动、Catalog 和存储发现回归通过 111 项，最终源码的托管启动与隔离回归复验通过 47 项。父提交对照的 11,232 组应用路径准入和 4,352 组部署路径校验结果一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows、macOS 与宿主运行时专项未执行。

### Package SDK 与修复命令的工作区身份复核

备份 SDK 的只读查询、备份状态和写入事务共用一次产品路线准入，先复核原工作区身份，再检查 POSIX/Linux 与现有围栏。每种入口继续获取原本的读或写所有权。Desired State 修复命令改用 Harness Workspace 现有的身份复核，保留目录身份不一致时跳过路径解析、保留原异常链以及外围守卫的调用顺序。职责复核采用本地架构方法 `0f9bd3f`。

相对 `52928ad1d`，Coding 减少 3 行至 58,346，Package 为 16,251 行。Harness 增加 3 行至 417,450，Hosting 为 14,609，其他生产 Python 为 166,663，系统总量 657,068 行。测试源码持平。距 Coding 目标仍差 38,346 行。

重新核对 Package 的 188 个文件。按文件名归组，Worker 110 个文件共 7,594 行，私有数据 29 个文件共 3,219 行，旧版迁移 30 个文件共 2,693 行，其他 19 个文件共 2,745 行。按 AST 中函数和方法体语句的物理行跨度去重，去除首段文档字符串和空实现，四组分别覆盖 800、611、479 和 521 行。私有数据有 48 个顶层类，35 个已有基类。冻结的 9 个私有数据记录和 Worker 历史、恢复样本仍需逐项证明兼容。全部 2,411 行函数体即使退出，Package 距 2,000 行仍差 11,840 行。该数量说明后续审查需要涉及绑定和兼容契约，也包含在产品层应当保留的函数体。

真实 CLI 中断修复及重放通过，另外 11 项定向用例覆盖工作区替换、围栏、部分状态与路径操作。较长回归完成首个端到端备份、删除与重放场景后主动停止，其余参数组合未完成。与父提交对照的 4,096 组工作区守卫和 198 组备份 SDK 调用轨迹吻合，覆盖拒绝、原错误及资源释放。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 和 macOS 未执行。

### 旧版接受回执与 Worker 历史复用可选文件读取

Harness Journal 在现有根目录描述符的读取接口上统一处理可选叶文件。已接入旧版本地接受回执、Source 消费回执、Worker 激活状态、原生批准、检查点锚点和 V2 历史。Worker V2 准备、读取和发布共用 Product owner 索引的读法和字节上限。上层保持原有权限错误、缺失记录、空文件、损坏判定和发布策略。兼容探针仍通过原 `read_bytes` 接口注入记录，无需改变冻结证据。职责复核采用本地架构方法 `0f9bd3f`。

相对 `981e03a16`，Harness 减少 6 行至 417,444。Coding 为 58,346，Hosting 为 14,609，其他生产 Python 为 166,663，系统减少 6 行至 657,062。测试源码持平。Coding 距 20,000 行目标仍差 38,346 行。本批清理发生在已经共享的 owner 内，Package 的 16,251 行未变。

70 组真实根目录文件对照的结果一致，覆盖缺失、空文件、读限额、硬链接、符号链接和目录。初次回归发现两个历史调用仍使用被替换的私有入口，并发现原生批准探针只提供原有 `read_bytes` 接口。已改接全部调用，读取实现在原接口上统一完成。 最终源码的 Worker、Journal 与原生批准兼容回归通过 172 项，两条旧版迁移端到端用例通过，覆盖已接受来源消失后的重开以及配置消费和重放。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 和 macOS 未执行。

### 旧版首次快照准入交给 Package Product

Harness Package Product 的既有首次快照读取器接管原生 epoch owner 准入、当前代际检查和新鲜工作区权限匹配。Coding 的历史清单、源证据和离线快照入口继续使用原有产品布局、错误类型和允许读取的记录域。

相对 `635265f11`，Coding 减少 24 行至 58,322，Package 为 16,227 行。Harness 增加 26 行至 417,470，Hosting 为 14,609 行，其他生产 Python 为 166,663 行。系统净增 2 行至 657,064。测试源码持平。距离 Coding 20,000 行和 Package 2,000 行分别还有 38,322 和 14,227 行。

Linux 的旧版来源、首次快照、离线围栏重放和启动兼容回归共通过 36 项。216 组新旧绑定对照结果一致，覆盖两种原生 owner 类型、输入拒绝、权限变化、失败次序和动态解析入口。原生 Windows 与 macOS 未执行。

### Session 启动边界复核与进程 JSON-RPC 重试

从 SDK 普通入口、围栏 Product 入口与 Resume 入口复核了 `bootstrap`、`base_plugin`、`capability_plugins`、`product_capability_plugins`、`package_catalog` 和 `managed_plugin_preparation` 六个模块，共 4,605 行。公开创建入口的四个函数共 272 行，包含各自的签名、参数转交和结果组装。内部 `_create_agent_session` 共 946 行，其中实际构造子会话及其延迟所有者绑定的闭包占 241 行。Harness Session 已拥有 Catalog 选择、准备、刷新与工作区交接，以及旧版管理状态的回收。Coding 仍负责首选 LSP 配置、工具选择、首次 Worker 绑定和产品会话字段。围栏能力和外部数据的合并编译记录分别使用本次重新捕获与原先捕获的基座清单，必须保留记录构造和失败的先后顺序。合并两条记录构造路径的原型净增 5 行，且改变异常求值顺序，已撤回。后续以现有子会话构造与发布入口为界，检查普通、Hosted 和 Resume 是否保留了重复的执行事务。

Hosted 直接调用同一子会话构造入口，使用 AppHost 已有 Writer 保管和首次模型记录；Resume 由 Harness Session 持有候选和发布。含签名的 `AgentSession.__init__` 共 368 行。下一批核对这 368 行与上述 241 行闭包内的 Tool 注册、所有权接线和失败交接，先分离已由现有 Session owner 执行的事务与必须保留的产品字段。

现有 Harness 工作区进程 JSON-RPC 传输接管发送后的有限重试、调度让步和最终失败计数。Coding LSP 保留 Content Modified 响应识别、两次重试上限、初始化和退出协议。传输仍逐次使用原超时和取消路径，退出请求沿用单次发送。职责复核采用本地架构方法 `0f9bd3f`。

相对 `978022bce`，Coding 减少 23 行至 58,299，LSP 为 4,810 行。Harness 增加 20 行至 417,490，Hosting 为 14,609，其他生产 Python 为 166,663，系统净减 3 行至 657,061。Package 保持 16,227 行，测试源码持平。Coding 距 20,000 行目标还差 38,299 行。

Linux 的传输定向验证通过 58 项，覆盖真实子进程、重试成功与耗尽、取消、超时和关闭。插件集成初次运行受另一工作树的 editable 安装影响。以同一虚拟环境的解释器和依赖，用独立的当前工作树分发登记重新执行，通过全部 29 项。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 与 macOS 未执行。

### Session 插件租约绑定与所有者回执

现有 Harness Session 发布器接管基座与能力插件的原始租约绑定。准备、提交、重试和退休继续按原先顺序执行。写入目标在构造时固定，挂载的资源贡献与参与的能力插件在捕获回执时读取。Coding 保留基座插件标识、原有诊断以及与会话／恢复入口的接线。首次图准备、延迟 LSP 槽、Worker 查询工具和 Catalog 交接仍有各自既有的发布边界。职责复核采用本地架构方法 `0f9bd3f`。

相对 `cc943b5c7`，Coding 减少 32 行至 58,267，Session 为 2,342 行。Harness 增加 24 行至 417,514，Hosting 为 14,609，其他生产 Python 为 166,663，系统净减 8 行至 657,053。Package 为 16,227 行，测试源码持平。Coding 距 20,000 行目标尚差 38,267 行。

最终源码通过 176 项发布与退休兼容探针及 12 项 Linux 启动和 Resume 回归，覆盖租约目标保留、故障交接、图发布失败回滚与存量 Header。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 和 macOS 未执行。

### Package 体量复核与离线 Backup 工作区守卫

重新从 Package 最大的运行时、Wheel、私有数据客户端、迁移、管理绑定和 Worker 恢复文件追踪到实际调用方。围栏运行时、Wheel 存档、制品发布、备份／恢复事务和旧历史分类分别接入现有 Harness owner。Windows Backup 客户端改用 Workspace 已有的绑定目录守卫。原工作区身份变化仍返回原产品错误，原生查找失败保留原来的操作系统异常。Windows 候选入口的上线状态、只读预览与可写事务仍各自通过原有准入。CLI Desired 修复原型将准入接线移到 Package Product 后，Coding 仅少 6 行，系统多 26 行，也没有减少实际重放实现，已经撤回。职责复核采用架构方法 `0f9bd3f`。

按 AST 统计函数与方法的语句物理行并集，排除首段文档字符串和空实现。Package 的 16,225 行中，函数体跨度为 2,391 行，Plugin Manager 的 2,054 行中为 568 行。Composition、Adapters、Hosted 的函数体跨度分别为 3,274、3,196、3,024 行，均含产品语义与既有共享调用。即使 Package 的全部函数体都退出，仍有 13,834 行在函数体之外。Package 的 2,000 行目标需要让整组重复记录、入口或接线退出，且必须先证明历史数据和公开路径仍受支持。下一个大批次优先沿 Composition 和 Hosted 的真实创建与恢复入口核对执行体，并以实际退出的完整机制估算减量。

相对 `e6855a5f7`，Coding 减少 2 行至 58,265，Package 为 16,225 行。Harness 增加 2 行至 417,516，Hosting 为 14,609，其他生产 Python 为 166,663，系统生产 Python 为 657,053 行。测试源码持平。距 Coding 20,000 行目标还差 38,265 行。

Linux 上 25 项现有用例通过，包含目录守卫、Windows 候选路径的模拟调用以及 POSIX 备份预览拒绝。62 组父提交对照一致，覆盖当前目录、替换、非目录、缺失、符号链接及原生查找错误。构造签名、数据类字段与 slots 一致。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 与 macOS 未执行。

### Hosted 已确认模型与推理偏好的保存

在普通和受管 Hosted 入口核对 Writer 保管、启动和失败回收。Canonical Catalog 已拥有 Writer 借用、会话接管与失败回收，Deferred Session Control 已拥有 Resume 的交接。该批使现有 AppHost Session 控制同时持有模型或推理级别变更、确认实际投影及保存全局偏好。Coding 选择启用保存并保留原日志归属。偏好写入继续在现有模型锁内通过受管 IO 执行。保存出错保留已确认的会话选择并记录警告，取消继续传播。职责复核采用架构方法 `0f9bd3f`。

相对 `c455a7706`，Coding 减少 19 行至 58,246，Hosted 为 7,020 行。Harness 为 417,516，Hosting 为 14,609。AppHost 增加 20 行，其他生产 Python 为 166,683，系统净增 1 行至 657,054。测试源码持平。Package 为 16,225 行，距 Coding 20,000 行目标还差 38,246 行。

Linux 会话、执行和兼容回归通过 98 项，1 项按条件跳过。普通和托管的模型选择及 Resume 场景各通过一项。托管用例首轮在等待首条执行结果时超时，单独重跑通过。72 组父提交行为对照一致，涵盖模型和推理级别、可用性拒绝、偏好写入错误、警告以及取消。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 与 macOS 未执行。

### Resume 绑定格式与意图记录构造

沿 Hosted 与 Embedded 首次输入核对 Writer 获取、记录构造、提交、发布和失败清理。现有 Harness Session 已持有候选与发布事务，Transcript 持有持久记录。本批将旧版 RuntimeBinding 的命名空间、格式版本与字段校验归入现有 Transcript 编解码；V1 和 V2 意图共用按原始 ID 与父节点创建记录的路径。Coding 保留名义类型、版本键和准入规则。V1 仍回读校验构造结果，V2 沿用直接构造。未来的绑定版本在历史投影中仍保留为未知。职责复核采用架构方法 `0f9bd3f`。

相对 `2879b81fa`，Coding 减少 20 行至 58,226，Resume 为 2,419 行。Harness 增加 40 行至 417,556，Hosting 为 14,609，其他生产 Python 为 166,683，系统净增 20 行至 657,074。增量来自两种记录入口的类型和版本契约。测试源码持平。Coding 距 20,000 行上限还差 38,226 行。

Linux 的绑定、意图和模型回执定向回归通过 102 项，真实首次输入、Writer 和启动回归通过 29 项。历史投影及冻结探针在候选和确认加载四份原源码的父提交上，均为 44 项通过、同一组 20 项失败。初次对照在两版本中均卡在等待原故障注入模块钩子的用例，后续本地对照排除了该测试的 4 个参数。Ruff、定向 mypy、包级依赖和文档检查通过。原生 Windows 和 macOS 未执行。

### 旧版 Package 保留边界与下一批排序

在 `2d438bc2e` 按实际入口复核。POSIX 旧版 CLI 的 disabled、builtin、removed 和 typed data 路线仍能触发首道围栏、读取审阅、提交接受回执及重放。Windows CLI 通过显式候选开关支持 builtin 审阅。普通 Session 在尚无围栏且检测到旧状态时仍选用旧存储。移除这些路径会改变已有工作区的启动选择，并切断已经围栏但尚未完成的操作员接手。现有 `LegacyProductSnapshotCutover`、`FreshProductBootstrap` 和 `PosixLegacyProductReplay` 分别持有围栏、启动选择及接受后重放。Coding 现在主要绑定旧名义类型、错误、设置键、允许的旧来源和产品操作员政策。两次试合并绑定锁读取或局部编解码都增加了间接层，已撤回。

| Package 文件族 | 文件 | 物理行 | 函数和方法体跨度 |
| --- | ---: | ---: | ---: |
| `product_worker_*` | 106 | 7,373 | 801 |
| `private_data_*` | 28 | 3,083 | 595 |
| `legacy_*` | 30 | 2,669 | 463 |
| 外部 Wheel、旧名清单及其他 | 24 | 3,100 | 534 |
| 合计 | 188 | 16,225 | 2,393 |

函数或方法体按 AST 语句的物理跨度去重，排除首个文档字符串。跨度包含共享调用与产品逻辑。全 Coding 有 21,387 行落在函数或方法体范围内、36,839 行在范围外。即使退出全部这些语句跨度，仍需减少至少 16,839 行其他物理行才能达到 20,000。在现行计量规则下，这需要让整组冗余入口、记录和装配退出 Coding。保留边界需要逐条追到调用方、历史输入及错误合同。这个计算反映了剩余工作的形态，尚未证明目标可达或不可达。

下一批优先验证两条仍成块的执行链。Session 启动在 `composition/bootstrap.py` 保留了 Catalog 准备、工作区绑定、子 Session 交付和 Worker 或延迟 LSP 接管的同一闭包。先审查 `SessionStartupCustody.hold_catalog_workspace` 是否能直接承接这些交接状态，同时保留 Coding 对能力选择、产品批准和私有 Arch 根的约束。Hosted 普通和恢复入口继续核对候选、Writer 交付和失败回收，以已有 AppHost 和 Harness Session 为接收者。Package 后续按可退出的完整记录族及兼容入口计量，现有共享目录和回执执行器直接复用。

### Catalog 启动与刷新共用编译证据

同一 `SessionStartupCustody` 现在保管围栏选择、Base 编译、外部资源编译和内置 Capability 准备。原流程在 Harness 完成 Catalog 准备后把三个对象交给 Coding，再让 Coding 把其中两个传回 Harness 的刷新入口。刷新现在直接使用原保管者的编译结果，仍先复核围栏选择，再读取最新 Loader 输入。Coding 提供原来各具体编译器、资源准入策略和 Session 装配。

相对 `87e068b94`，Coding 净减 6 行至 58,220，Harness 增加 3 行至 417,559。Hosting 为 14,609，其他生产 Python 为 166,683，系统净减 3 行至 657,071。Package 保持 16,225 行。距 Coding 的 20,000 行目标还有 38,220 行。

四项 Linux 围栏集成观察通过，覆盖未安装 Capability 的拒绝、禁用 Base 后刷新、以及已采用 Skill 和 Theme 的刷新。刷新递增 Catalog 版本，外部资源仍可用。额外刷新断言只用于本地观察，测试源码与 PR 门禁持平。Ruff、定向 mypy 和包级依赖检查通过。原生 Windows 与 macOS 未执行。

Catalog、启动、Hosted、Resume 和架构边界的选定回归共 210 项通过、4 项失败。四项失败均在独立父提交工作树复现，分别涉及核心层导入、AI／Agent 白名单、Harness 组件环和 RPC 命令目录清单。父提交与本批的架构组均为 161 项通过、4 项失败。

## Hosted 执行与 Goal 交付候选

以 `c3581c798` 为基线。AppHost 持有显式应用准入与失败交接、Hosted 工作区目录和资源权限、交互选择恢复、会话标题请求，以及 Goal 命令与断线后的任务寿命。HarnessWork 处理工作计划准备、验证证据投影、事务关闭与历史回放。Coding 保留仓库验证和批准规则、产品默认值、会话及工作区的具体绑定。合并时保留 Windows 与 macOS 原生存储的检查路径，执行提交和资源字节保管沿用基线已有实现。

本批 Coding 减少 1,892 行，Harness 增加 140 行，AppHost 增加 1,425 行，HarnessWork 增加 790 行，AppServer 增加 4 行，系统生产 Python 增加 467 行。共享的命令、资源与工作记录机制在现有组件内实现。六批候选比 `546b209f6` 的 Coding 少 7,479 行，系统生产 Python 少 397 行。

Linux 定向回归通过 41 项，覆盖交互选择、资源权限、启动与失败交接、Goal 计划，以及保留原始会话日志的只读回放和历史工作区隔离。回放与隔离的三项复验保持原超时和断言。原生 Windows 与 macOS 路线仍需验证。

## C01 启动装配与 Continuity 交付候选

以旧版切换候选 `12fc10042` 为基线。Harness Session 接管已围栏、历史和初始工作区的 Catalog 准备、刷新与失败交接，并统一能力插件的已批准输入绑定。Harness Package Product 负责已安装来源的身份与工厂交接。Harness Continuity 接管已安装 Provider 的启动、发布、状态复原与关闭。Coding 保留 CompositionSet、产品默认值、批准和工作区执行上限。只读资源预览沿用基线的围栏复核和句柄寿命，并复用 Harness Plugin Management 的资源编译。

本批 Coding 减少 838 行，Harness 增加 886 行，系统生产 Python 增加 48 行。接收端增量用于复用三条 Catalog 启动路径、刷新和 Continuity 发布及清理。五批候选合计比 `546b209f6` 的 Coding 少 5,589 行，系统生产 Python 少 867 行。职责复核采用本地架构方法 `0f9bd3f`。

Catalog 的后续交付以 `d5192a624` 为基线。Harness Session 保管同一次围栏启动取得的选择证据、编译结果和 Capability 准备，并在刷新时先复核选择再复用编译结果。Base 已停用和 Base 已选中两条路线沿用各自的清理顺序。Coding 保留具体编译器、Catalog 策略和 Session 接线。Coding 净减 21 行，Harness 增加 47 行，系统生产 Python 增加 26 行。

## 旧版插件首次切换交付候选

以合并候选 `b4aff3388` 为基线。Harness Package Product 接管冻结 Source 准入、首次快照与围栏的资源寿命、审阅证据校验、接受回执及已提交事务重放。离线迁移和普通会话启动共用围栏与重试机制。Coding 保留迁移允许范围、历史成员映射、具体命令、批准要求及公开记录类型。

本批 Coding 减少 576 行，Harness 增加 431 行，系统生产 Python 减少 145 行。首次围栏的投影清理由离线命令与 Session 两个入口复用，其额外代码已计入 Harness 成本。四批候选合计比 `546b209f6` 的 Coding 少 4,751 行，系统生产 Python 少 915 行。

## 历史索引与会话恢复交付候选

以私有数据生命周期候选 `a61f5b431` 为基线。Harness Session 接管历史索引和预览投影、恢复准入、运行时准备与发布。Harness Transcript 接管存量恢复记录的编解码与校验、首条输入的历史证明以及分离会话的模型选择落盘。嵌入式与 Hosted 入口共用准备和提交规则，Coding 保留批准、产品选择、记录的公开类型和历史错误语义。

本批 Coding 减少 700 行，Harness 增加 667 行，系统生产 Python 减少 33 行。基线已有的 Hosted 首条消息元数据绑定继续复用。三批候选合计比 `546b209f6` 的 Coding 少 4,175 行，系统生产 Python 少 770 行。

## 私有数据生命周期交付候选

以合并候选 `baab116f7` 为基线，集中交付备份归档、独立确认删除、恢复与备份过期。Harness Plugin Management 接管归档操作、存量记录编码、已完成事务选择和失败回放。两平台继续各自使用原生读写权限与回执；Coding 保留 Arch Installation、操作员准入、产品路径及命令合同。

本批 Coding 减少 749 行，Harness 增加 420 行，系统生产 Python 减少 329 行。基线中已接入的 POSIX 恢复事务单独计在原交付。移植共享 Product 打开逻辑时保留基线中的首次启动事务，复用统一的已安装版本和协议参数。

## 2026-11-25 本地插件发现

普通 Catalog 和备用原生扫描由 Harness Plugin Management 统一投影资源身份。备用扫描沿用 Resources 的目录检查、预算和关闭顺序。Coding 保留产品范围、预算和原错误类型。两条路线各自保留能够证明的选择与诊断字段。

这一步让 Coding 减少 37 行，Harness 增加 32 行，系统生产 Python 减少 5 行。

## 2026-11-18 阶段交付后的候选评估

阶段交付已通过任务 PR #901、集成 PR #902 合入 main `4100b4f65` 并同步本地；该提交下 Coding 为442份Python源码、100,763物理行。上游功能增长单列，不计入 C07 迁移收益。原 C07 Goal 继续：已交付版本剩余13,104行，距离多数退出仍差2,972行，整组未完成。以下为后续独立大块的候选顺序，不表示已开始 C01 或结束 C07。

2026-11-18按用户反馈调整：**C01 → C04 → C10／C02 → C13**。优先考虑职责是否通用、跨产品复用价值、完整机制能否退出 Coding，再比较已有 owner、系统净成本和兼容／验证负担。此前将 C13 排首位，过于看重已有传输接缝；LSP 的领域归属应降低其迁移优先级。组行数仅表示审计范围，不能预先当作迁移预算；所有适配和 Harness 增长均计入成本。

| 顺序 | 当前范围 | 首个完整候选链 | 已有能力与保留边界 |
| --- | ---: | --- | --- |
| 1．C01 启动／Plugin／资源装配 | 22文件／12,145行 | 准备根保管→产品审批／选择→依赖构图与装配→发布→失败交接与资源释放 | 优先复用 `PreparationRootCustody`、`SelectedProductPreparationScope` 和现有 Construction／Product composition。Harness 持有通用装配事务；Code 保留默认组合集、信任／批准、模型／工具选择及 Profile。历史高成本原型作为约束，不重复同形搬运 |
| 2．C04 Continuity | 2文件／2,809行 | 配置源获取→启动重放→准备／发布→失败交接 | 复用 Continuity staging、binding lifetime、Plugin Management 与 RuntimeProfileBinder；Code 保来源／限额／cwd和 canonical restore 政策，已共享 shutdown／Task 不重计，保真实 Path／FileCopy／引用支持 |
| 3．C10 Product runtime／C02托管接入 | 分别5,185／9,175行 | 剩余 freshness／open／repair／release 或普通／Resume交接 | 分别接既有 Package Product／Session／Transcript 或 AppHost owner；已共享 Catalog 读取、factory release、托管进程控制不重计，不把 AppHost 职责塞进 Harness |
| 4．C13 LSP | 21文件／5,228行 | 只审查仍有明确跨产品消费者的进程、传输或通用实例寿命机制 | JSON-RPC 传输及 `ProcessClientSupervisor` 已共享，不重复计益。LSP 初始化／请求语义、文档版本与诊断关联、服务器选择和 Tool 呈现可保留 Coding；不因协议代码量大就新增 Harness LSP 框架 |

C01 首轮应围绕一条真实启动链核实政策与机制边界，复用既有接收组件接管完整事务，实际调用方接入后同步删除旧协调体。不能把整个 `bootstrap` 文件都视为通用机制，也不能以大量回调把原函数拆散搬迁。若完整迁移的通用化成本过高，应记录具体边界和替代方案，而非用薄转发充作大块收益。

C13 已有 [`LspClient`](../../../../src/loushang/harness/workspace/process/_lsp_client.py) 复用 [`ContentLengthJsonRpcProcessTransport`](../../../../src/loushang/harness/workspace/process/json_rpc.py)，[`LspServerSupervisor`](../../../../src/loushang/harness/workspace/process/_lsp_supervisor.py) 复用 [`ProcessClientSupervisor`](../../../../src/loushang/harness/workspace/process/supervision.py)。这些事实支持继续复用底层能力，不足以说明其余 LSP 领域实现都应下沉。Harness 通用 DiagnosticsService 与带文档版本的 LSP 诊断收件箱也不能仅凭名称合并。

C08／C09的归档、恢复、接受事务已有共享owner，余量应优先证明具体旧流程可退出；C11／C12包含真实语法、呈现、仓库检查和评审政策，不按整目录行数排序。C07继续保留未完成清单，不能依靠字段搬运、压行或薄转发达到多数目标。

## 历史优先队列

以下保留2026-11-15的排序和当时“收尾交付后暂停Goal”的交付说明，供追溯；它不控制本轮状态，也不表示本轮收到新的暂停指令。

2026-11-15，按用户要求优先完整可迁移职责。排序依据是实际尚未共享的操作体、现有
owner能否完整承接、旧实现退出和全部适配成本；目录行数只作审计范围，不作可删除预算。
当前计量见[逐文件清单](coding-responsibility-inventory.md)，完整P1–P4范围见
[剩余责任账](coding-responsibility-remaining-audit.md)。

2026-11-15补充准则：优先直接复用已有组件，系统净减优先；若完整职责归属改善，
可接受必要且适度的共享通用化/Code适配增量，不要求必须另有重复机制退出。
历史否决保原证据；接口税过高、Code不减或未接完整旧体的实证仍有效，不能只因无去重
重下结论，也不按新准则机械重跑全部原型。

## 当前执行顺序：先完整大块，再局部精简

用户2026-11-15要求大块可迁移优先。下表列本批交付和剩余大块设计/成本审查队列，
不是已接受实施、预计删行或把目录换owner；验证无新完整接缝时跳到下一项，不回填字段小项。

| 顺序 | 完整交付边界与源码审查池 | 现有接收组件与Code保留 | 先解决的问题与退出条件 |
| --- | --- | --- | --- |
| 本次 A219整形不采用 | C07四源2460行池；Windows payload完整358span族及唯一mint registry试型 | 原PackageProduct attempt/authority；Code保名义/产品恢复政策 | 全税Code−228/Core+451/sys223 raw=uniform，8roles/7T/wide profile不值；1视角支持有限old-first、2建议整拒，Root整不采，无生产收益/pytest0 |
| 当前交付边界 | 用户要求完成本批后commit/push/PR/merge/sync local再暂停goal | 已接受A218及此前任务提交；A219仅拒绝记录 | 不开启下一批；必须验证发布/合并/本地同步后再标暂停，不提前称Goal完成或已暂停 |
| 已完成 A218 | C03整个应用级Transcript四操作绑定 | 原ProductTranscriptSession；Code保两个实际factory引用和配置/Resume政策 | Code−34/Harness+52/系统+18 raw=uniform，原/新同序111全过；16观察含在111内，0新T/Role/Task/gate，整C03未完成 |
| 已完成 A217 | 普通/Deferred Hosted完整审批展示与撤回两程序归一 | 原AppHost；Broker/Resolver权威复用，Code保原map接入与reply/close政策 | Code−58/AppHost+72/系统+14raw（uniform−75/−3），旧新89过/1原skip；32观察含在89内，非raw系统净减 |
| 已完成 A216 | C02 deferred control完整订阅/事件/激活委托/close-retry及同对象四状态 | 原AppHost Session control；Code保binding/identity/settings/model五政策成员和2纯profile | Code−82/AppHost+108/系统+26，uniform−84/+24；46不同节点/API/八旧观察通过，0新Protocol/T/Task、基类identity hook全计，非系统净减 |
| A215完整形状不采用 | C01捕获资源族169行池及external-only投影，完整五源原型 | 原Records/Snapshot/Session均接完整程序；Code保公共字段/工厂/错误薄桥 | 全税Code−111/Core+276/系统+165 raw=uniform；4roles/1T/3接收面分散，2视角价值否决、1支持有限old-first；Root整拒，生产收益0/pytest0，不救小片 |
| 已完成 A214 | C01三路线双root/preparation/legacy启动标记及outer失败消费 | 原Construction与cleanup family；四字段单一holder，Code保领域配置/工厂 | Code−86/Harness+139/系统+53，uniformCode−84/sys55；原202/14与九旧观察齐，实际202+24交集1，225不同节点过 |
| 已完成 A213 | C01两Product preparation253行的完整中性custody/第二capture/lineage/recheck | 原PackageProduct selected-revision family；Code在with内保领域体与nominal factory | Code−33/Harness+94/系统+61 raw=uniform；1T/0Role/所有薄口全计，实际验证见执行记录，不称全部253行迁出 |
| A209完整历史形状不采用 | C02三binding/source类+四catalog历史入口，并包含稳定snapshot读完整四源 | 原AppHost canonical family/Transcript源，Code保历史投影/名义构造/17公开方法属性入口 | 全税Code−20、接收+339、系统+319（uniformCode−38/sys301）；四源shadow静态过但成本不值，不安装/不跑矩阵，不摘close/fence |
| 已完成 A210 | C08 Windows retention snapshot原110行完整程序 | 原PackageProduct完整读/GC/目录/历史证据custody；Code保DTO/codec/构造薄绑定 | Code−72/Harness+151/系统+79（raw=uniform），原91/边界71及另31旧观察同；A184历史拒绝保留，不称去重 |
| 已完成 A211 | C01 managed Base208与Capability198完整装配池 | 原PM assembly直接执行两固定程序；Code保准入/领域选择与profile | Code−235/Harness+401/系统+166（uniform172），3roles/4T/错误数据与所有薄绑定全计；最终测试范围见执行记录，不计406为删行 |
| 已完成本批 A208 | C13/C14两完整reserved Tool owner准入/绑定/capture | 原Session tool_owner_binding，保Code五字段/域Consumer/工具工厂/nominal family | 六操作实例合三共享程序，Code−72/Harness+88/系统+16（raw=uniform）；原注册/释放机制复用不重计 |
| 已完成本批 A207 | C01公开SDK default完整137span三方法 | 原PM assembly及same desired/management；Code保原12字段/名义class/8profile事实 | 32次CAS、latest-own历史、command提交及部分commit原样；Code−128/Harness+181/系统+53（raw=uniform）；非活跃Base路线、未重造A51 |
| 已完成本批 A206 | C10完整factory/release家族，原3类8操作实例 | 原Package Product local Wheel runtime；Code保名义dataclass/Selection政策/构造桥 | 8→7实际执行体，两Worker lookup归一；Code−63/Harness+114/系统+51（raw=uniform）；原native机制与A155不重计 |
| 已完成本批 A205 | C11受管命令完整run/close/probe及native退出，原829行 | 原AppHost managed组件；Code保准入/选择/输出/UI/既有Runner | 39同self字段、8完整程序接入；Code−147/AppHost+439/系统+292（uniform192），原引擎不重计；A193静态拒绝保历史 |
| 已完成本批 A204 | C07完整双平台receipt authority及相邻Windows opt-in，13源 | 原Package Product/History/Windows Records/native readers；Code保DTO/codec/constructors/policy与八公开门面 | 按新准则接受完整职责价值，Code−514/Harness+944/系统+430（uniform+432）；五journal门面真实复用Core，原native机制不重计；A178历史静态拒绝保留 |
| 已完成本批 A203 | C02共享连接配置完整read/mutate/write/list，原173行文件 | 原AppHost client navigation与原Harness Config writer；Code保平台/临时工作区/请求政策与五公开绑定 | Code−107/AppHost+123/系统+16（uniform+14），无新对象/Role/T或gate；原40及另7局部对照通过，A149原writer不重计；Rust入口仍独立，不称Python dead |
| 已完成本批 A202 | C02完整多workspace集合协调，原183行文件 | 原AppHost canonical integration、WorkspaceRegistry与child Transcript；Code保构造/历史/平台/open政策和薄回复 | 同一实例完整接管集合/路由/retirement，Code−85/AppHost+170/系统+85（uniform+52），无新manager/Task/lock/gate；原native IO不重计，client_settings已有writer不再迁益 |
| 已完成本批 A199 | C09旧安装review→acceptance→binding catalog→source消费及崩溃恢复；原local_acceptance542/source_consumption397/binding_catalog391，共1330行原审查池 | 原Package Product/Resources、Journal/Config；Code保历史格式/产品支持范围、操作员选择与精确领域复核 | A199已完整接管accept/reopen/consume/consumed原双锁/parent身份/发布、prepared/settled重放、Settings事务及live source CAS；Code−340/Harness+480/系统+140，原74项实际过。1330并非迁出量，原分类/准入保Code；binding catalog已有_LegacyLocalSourceCatalog直接复用，A168已共享的Wheel重捕获不重做计益 |
| 已完成本批 A201 | C05 durable canary control Journal，567行完整文件为审查池 | 原Harness Journal持锁/严格读写；Code保G10启停/代际/历史/准入、路径与名义记录 | 已接完整neutral Journal scope，Code−148/Harness+284/系统+136，原34与另5本地对照过。Code状态/代际/历史仍原权威，scope保全部FNF/consumer异常差异和跨run锁；无新gate、无leaf IO重复收益 |
| A200完整形状不采用 | C03 Plan→隔离Writer→V1/V2 attempt→首输入commit→runtime publication及失败custody；continuation486/SessionManager783/activation_plan400，共1669行主要审查池 | 原Transcript/Session/Resume effects；Code保composition选择、授权和版本化产品记录 | 四源整原型raw Code+4/Core+277/系统+281，统一格式Code−54/系统+223；十个必要域/creation口及typing/facade税过高，无第二机制/依赖退出，不采用/不runtime/不摘fence。原97非pure领域构造保Code且寿命已Core，不重计397 |
| 后续条件设计 | C01/C15装配交接；先比较原Base/Capability两完整函数406行，不将bootstrap3626当预算 | 原Construction/Resources/Session | A183确认与A112同源，A51系统+202形状仍拒绝。只有新的完整事务接缝能显著减少适配才重开；无新接缝则继续下一未处置簇 |
| A205已接受 | ManagedMuxCommand完整驱动 | 原AppHost；Code保选择/输出/UI与既有Runner桥 | 13个值/效果/UI/Runner端口与2T/2roles全计，固定Core程序真实执行、无第二command/Task/state；A193历史不覆盖当前采用状态 |
| 后置 | 字段声明、薄公开adapter、prompt/profile | 保当前领域内容和必要兼容入口 | A196/A197已接受收尾；C19四源440行按A198源核执行已Core，不继续以局部十几行精简替代大块主线 |

A199已完成第1项的接受/消费固定事务，保原领域政策及catalog绑定；不是整C09完成。
A200已核完整outer handoff四源形状，所有适配后Coding raw+4/系统+281（uniform−54/+223），
静态通过但整形价值不足，不安装/不测；不是C03保留成本下界，也不重试同形参数压缩。
A201已完成C05中性lock/store整接缝，G10启停/代际/历史政策仍Code；实际Code−148而非567。
A202完成新原集合协调接缝，原183不是迁出量；Code保98行实际领域/兼容成本。
A209已实作完整历史custody/reader四源形状并按全税拒绝；不把其196行方法池作迁出预算，
后续先核下一完整Windows retention读，再从剩余完整职责选择，C01同形仍条件暂缓、A200不重试；不以小timeout/字段片代主线。
可迁移性排序优先于名义行数；完整剩余责任账中其余簇仍开放，不被本队列排除。

排序先比较能够整体退出的旧操作体和真实复用，再比较全部适配后Coding及系统的净值；
失败/取消/重试和资源交接必须一起替换。最近A171、A173、A174、A176合计Coding−680、
生产系统+422，属于职责收敛，不能作为系统净精简的证据。A179另Code−128/AppHost+224/
系统+96；A180完整前台控制另Code−116/AppHost+275/系统+159（统一格式+137）。
A181再Code−116/Harness+268/系统+152；A182再Code−76/Harness+115/系统+39；A185再Code−13/Harness+41/系统+28；A187再Code−88/HarnessWork+138/系统+50；A189再Code−71/Harness+102/系统+31；A190再Code−83/HarnessTUI+124/系统+41；A195四consumer整guard去重Code−29/Harness+21/系统−8；A196六流字段契约去重Code−46/Harness+12/系统−34；A197四类字段契约再Code−39/Harness+7/系统−32；A199完整接受/消费事务Code−340/Harness+480/系统+140；A201完整Journal scope再Code−148/Harness+284/系统+136；当前Coding107998行，距15K尚92998行，仍须按完整工作件推进。

| 顺序/状态 | 完整工作件 | 接收者及Coding保留边界 | 进入条件或实际处置 |
| --- | --- | --- | --- |
| 已完成 A171 | LSP进程传输完整生命周期 | 原Process拥有buffer/锁/Future/reader Task/request/cancel/close；Code保LSP初始化、诊断、服务器请求与优雅握手 | Code−274/Core+391/系统+117；126项通过；属于职责迁移，不是系统净精简 |
| 已完成 A173 | 配置兼容发布完整authority | 原Config LegacyProjection owner承接cache/issuer、writer与projection注册、聚合、Condition/deque、逐请求receipt和异常结算；Code保存量迁移政策/领域capture、guard和薄profile | 整物Code317→159（−158）/Core+246/系统+88；原135及固定旧29项覆盖通过，保持5原平台skip；不复用异常合同不同的普通Config通知队列，属于职责迁移 |
| 已完成 A174 | 根运行时关闭及Continuity完整绑定寿命 | 原Session Runtime接根关闭/两drain，原Continuity接composition/reservation/Task/identity-delete；Code保领域DTO、准入与薄profile | Code−153（含1行导入布局）/Core+301/生产系统+148（统一格式+139）；320项通过，持久55重放另验不重复累计；该片未含子Session113，后续见A176 |
| 已完成 A176 | Session profile完整失败保留链 | 原AgentProductSession接完整113退休程序，实际Slot/Registration/Publication/Assembly/Graph/Sandbox直接复用；Code保六字段/诊断绑定及两个纯状态hook | Code−95/Core+164/系统+69；原Core关闭Task/cancellation wrapper保原晚调用；BaseAssembly.close19仍Code，不据此关闭C01或C15整组 |
| 已完成 A179 | Hosted Continuity完整准备及失败清理 | 原AppHost Continuity共享两actual attempt的固定open/close；原Core ownership接完整清理，optional callers显式供应原join；Code保准入及薄profile | Code−128/AppHost+224/系统+96（统一格式+95）；原78+固定22+Core缓存1+既有join10过，原A0/G12–G14架构33项。两scope/14slots/失败债务保留；未关闭C02/KD011整组 |
| 已完成 A180 | G17 foreground CLI客户端完整启动/交接/关闭及Runner恢复 | 原AppHost optional integration接唯一控制状态，复用原launcher与terminal；Code保argv、准入、公开门面及两UI绑定 | Code−116/AppHost+275/系统+159；原135+旧观察6共141不同项过，显式portable6另重放不重复计。无另一算法退出，不称净精简；未关闭整C11 |
| 已完成 A181 | C13 LSP Supervisor完整实例寿命 | 原Process supervision显式子模块拥有同实例10事实，Code保LSP构造/initialize及状态诊断政策 | Code−116/Harness+268/系统+152（无格式差异）；原97+旧观察6共103不同项过。10hook/4T/2roles全计，无第二FSM退出，不称净精简或整C13完成 |
| 已完成 A182 / 仅中性投影闭包 | C10 Catalog→typed selection/admission/bundle evidence | 原current_preview直接使用既有Catalog/Input/Admission/Bundle与DTO；Code保产品选择/编译/open及中间复核/最终profile | 原84行两投影完整退出；Code−76/Harness+115/系统+39，35不同项过。单producer无第二算法退出；不是whole preview/open或整C10完成 |
| A183已核 / 当前形状暂缓 | C01 managed Base/Capability装配 | 原Resources/PM/Session机制已直接使用；剩余完整选择和失败custody仍在Code | 两完整函数208+198及整文件与A112逐字同；现有owner没有新整入口，不重做A51系统+202形状。重开须有不同整事务接缝及全成本 |
| A184完整原型不采用 | C08 Windows保留快照110行 | 既有PackageProduct backup family的stateless完整读入口；Code保实际typed/profile绑定 | 全税Code−72/Core+151/系统+79（raw=uniform），静态通过但无第二算法/实际依赖退出，不安装/不oracle；C08仍开放 |
| 已完成 A185 | C08 POSIX删除checkpoint | 原PrivateDataDeletionJournal完整27行phase统调，Code保确认/Desired准入和三窄绑定 | Code−13/Harness+41/系统+28（raw=uniform，含Code doc+1），同原14实际回归过；无新roles/T/锁，不重计physical remove或Windows去重 |
| A186已核 / 不造整类原型 | C12 Repository Goal command facade | 原Goal/Work/Delegation已接实际执行和取消；Code保trusted verification/review政策 | 204类/195方法/7methods完整核完；没有新Task/IO/关闭链可退出，busy与Core门控不等价，不摘busy helper或用宽政策callback整搬 |
| 已完成 A187 | C12 CodingGoal资源寿命 | 原Session Goal同self拥有18字段/9完整程序；原Scope Task/stages复用，Code保2SDK叶/tasklabel与领域准入 | Code−88/HarnessWork+138/系统+50（uniform42），同原163实际过/7deselect，1role/0T；Ctor私序/MRO/帧差异明示，C12仍开放 |
| A188已核 / 不重造A38 | C13 deferred LSP generation | 原Slot/Component/Graph/owner-generation/assembly机制已直接复用；Code保LSP选择/准入与原协调 | 19 own fields/230类/181方法；5源同throughA63生产切点，Process新API未替本层整路径。A38原型缺失，+142仅历史账，不假重新实核或该类不可迁 |
| 已完成 A189 | C12 workspace observation | 原Workspace Git家族；Code保GoalError/预算/消息与薄公开入口 | 两完整64/20程序退出，Code−71/Harness+102/系统+31；原118实际过，保不同观测合同，无第二算法退出 |
| 已完成 A190 | Screen SDK预热完整寿命 | 原HarnessTUI screen application host同self接timer/可见Task/切换/缓存/提示/关闭；Code保SDK政策及薄门面 | 六完整程序84span/8字段，Code−83/HarnessTUI+124/系统+41；130不同项129过/同1旧G11失败，无新gate，AI importTask不重计 |
| A191完整原型不采用 | systemd JSON控制/状态及通知信号寿命 | 原AppHost optional deployment adapter；Code保CLI/unit/错误与路径命名政策 | 两完整37+33程序全税Code−56/Core141/系统+85（uniform67）；逆AST/静态过但无第二机制或整依赖退出，短外壳税不足值。不安装/不测，不拆helper，非whole171/backend |
| A193历史拒绝 / A205已接受 | ManagedMuxCommand资源/失败完整驱动 | 同self接完整run/close/probe/原生父资源；Code保准入/选择/输出/UI | 全税Code−147/AppHost+439/系统+292（uniform192）；A193旧静态拒绝保留。A205按完整职责与必要增量准则接入并验证；13端口/2roles/2T均计，不重复计原机制，不判领域下界 |
| 已完成 A195 | 四消费者完整workspace身份协议 | 原Workspace.paths；Code保错误工厂/薄入口，原字段不变 | 原66span四kernel归一，Code−29/Harness+21/系统−8；原34实际过，不合CLI captureNone/Windows短路异合同，无新state/Role/T |
| 已完成 A196 | 六Windows semantic record中性字段 | 原Core空slots/schema基类；Code保原physicalslots/FQN/profile/peer types | Code−46/Harness+12/系统−34，原212实际过；constructor/fields/ownslots/wire/12旧pickle原期待不变，ownannotations/ClassVar字段dict演进有界披露，不增加DSL或影子槽 |
| 已完成 A197 | 四类中性record完整字段契约 | 原Core空slots/schema-only；Code保7名义类型覆写及原公开值类 | Code−39/Harness+7/系统−32，原1138实际过；37重复声明退出。另25类209字段有原ownannotations固定观察，不硬套 |
| A198源核 / 降低迁移优先级 | C19 compaction四源440行 | 四完整执行操作已直接Core，Code保266行内容profile与公开绑定 | 未发现新的整运行机制可退出；不造partial改公开签名，不计新增收益，不作永久保留下界 |
| A204已接受 / A169、A178为历史比较 | Worker Product完整收据authority | 原Package Product/Resources；Code保政策、验证与兼容DTO | A178原13源静态原型−512/+944/系统+432的否决保历史。A204按明确新准则核必要接口税，并将五Code journal门面接实际Core，完整−514/+944/系统+430（uniform432）接受；并非仅无第二引擎就永久拒绝，也不重计原native/History |

G17与C13本批实例寿命、C10两段中性证据投影已完成；后续核实顺序为：
**C09接受/消费固定事务按A199完成；A200完整Resume形状按成本拒绝，C05中性持锁/存储整链按A201完成，余大块继续重选**；A197已完成四类契约，停止连续挑字段和薄适配器作主线。C19按A198降优先级；固定ownannotations不能直接套A196。A188子图原接口未变；A187完成Goal寿命，A186命令门面无新替代；
C08 checkpoint按A185完成，
C01按A183暂缓，
Windows完整快照按A184全成本拒绝，systemd两程序按A191完整原型拒绝；
这是进入完整接缝验证的顺序，不是已接受迁移或
预计减量。A182确认preview/open其余主体为Code产品政策及既有Core IO接入，
不以厚compile/open回调强搬；A183实证C01与A112原件未变，不自动重试同池；C08先剔除已经共享的
restore/archive，不能再计搬迁收益。
Worker两次旧原型的否决保历史；A204已按新准则完成完整authority接受，其余Worker政策/平台工作仍按实际接缝排序。

其它较大操作体按下表保留比较；有阻断的范围不是排在小项之前无限等待的实施任务。
A178历史上完成Worker新接缝成本决策并拒绝接入；A204已按明确新准则完成接受及实际对照，非永久暂缓。A179曾完成202行审计范围的
完整prefix替代；A180完成foreground整控制，A181完成C13实例寿命，A182完成两段证据投影。
A183确认C01原成本阻断，A184完整快照形状不采用，A185完成POSIX checkpoint；
A186明确领域命令，A187完成Goal具体资源寿命；A188据当前及历史生产API不重启
A38同形原型，A189已完成两条Workspace实际IO观察完整合同及全成本，A190再完成Screen SDK整寿命，A191 systemd两条完整native程序全成本不采用，A193完整ManagedMuxCommand驱动当时不采用、A205重核后已接受，A195多消费者真实重复已消；A196六流标准字段契约已接受，A197四类已按真实注解/旧数据合同完成，后续改按大块混合职责重新排序，
不按目录总量承诺迁移收益。

A178核对A169最终原件确认，其POSIX authority已经继承ReceiptHistory；直接继承本身
不是新方案或收益。待比较的是实际初始化/新鲜历史读取绑定、Windows原Records公共
操作与构造、泛型不变量，以及双侧facade/profile的全部成本。原Code薄构造可以保留，
不为迁出几次字段赋值再增加一轮初始化回调；必要读取顺序优先于减少参数数量。

| 核实顺序与较大比较范围 | 当前完整范围实数 | 已有复用与不能立即迁移的原因 | 重新进入条件 |
| --- | --- | --- | --- |
| A183核实后暂缓 / C01 managed Base/Capability装配 | 两完整函数208+198=406行，函数/整文件与A112逐字同 | Resources、PM、Session已共享；try边界、显式reconcile、禁用关闭、replay异常和lease先持有/失败custody仍不同。A51完整形状系统+202已拒，无新整入口 | 原owner提供有据且全成本更小的整事务API；不恢复阶段回调Context，不把当前bootstrap3626行作可删预算 |
| 5 / C08私有数据三类owner | 三类合计549行/方法510：Read195/172、Restore170/161、WindowsBackup184/177 | 原DeletionCoordinator、POSIX archive及Windows事务已共享；RestoreOwner.restore83行已调用Core完整restore。31源扫描所见直接native调用多为路径/身份检查，不是未迁物理事务 | 先证明一条尚在Code的完整事务及窄codec边界；整组仍开放，不按当前6665行整包搬迁 |

A182审计原preview271/open122与462方法行：只有84行Catalog身份连接和admission/bundle
投影可在不吞Code编译/信任政策、无厚IO回调的前提下整体交给原证据owner；其余保留
并非最终不可压缩下界。完整字段/clock/复核顺序保留，不据方法总量承诺整类减量。

A181核对A38原件：其拒绝对象是另一类`CodingDeferredLspGeneration`延迟子图，
不是`LspServerSupervisor`。前版将该决定紧邻C13描述，只能表示泛化适配成本的风险，
不能作为当前Supervisor曾被拒绝的证据。本类已按A181独立完成完整接缝与成本验证。

A184已完整试算Windows snapshot110，保GC/Desired/state pin/staged debt/reappearance、
原FD关闭和晚权威/hash后，全接口税系统+79；没有第二机制或实际依赖退出，未采用。
不直接并POSIX snapshot63，也不摘小status切片挽救。expiry recovery102及preview91
仍主要是产品授权join，底层复制/rename/收据事务已Core，路径/身份读取仍在Code原点。
A185已完成POSIX delete_confirmed52中原27行checkpoint的Journal接管；Code准入/offline
和三个原窄端点保留，完成用terminal renamed。既有remove_started与restore83不重计；
Code净减13不是27，C08整组仍非最终领域下界。下一C12需先区别原Goal/Work协调与
Code领域verification/review准入；A117 cold事实已有owner，不重新搬迁或计益。

上述类/方法范围有包含关系，不能相加作可删量。跨簇扫描覆盖434份当前Code源码的
长函数/owner导航，并深核表列实际程序及Core调用，不等于全树语义重复证明或领域下界。
A179/A180/A181按不同完整接缝接续交付，不将其包含范围相加作可删预算；803方法行
Worker不同接缝已作完整原型并因全部成本不足以抵相称复用而拒绝，不承诺直接搬走
803行，也不回到零碎helper。

A175实查已确认activation policy/receipt/witness及多数manifest/candidate事实早已Core；
仅换剩余DTO不能消掉A169完整authority接口成本。A178曾连具体journal/最少中性facts、
generated/duck reader及整Windows opt-in事务作完整比较并保外部。A204在新价值准则下
将完整形状接入，并让五journal门面执行Core公共体；原A178历史证据不改写。

不再排作待整池搬迁的范围：A170核查的inventory/snapshot712行，其root/bundle/member/
list/recheck/finally已由SnapshotEvidenceStore拥有；Code保存量分类、支持政策与新鲜度时点。
A173核查的HostedCatalog943行，其canonical list/open/create/discovery/candidate custody已
在A80–A85的AppHost/Transcript实现。两者仍有未处置边界，但不能重搬或重复计益。
A172对C01/C15/C17共15720行的调查同样确认主构造、Task、Slot和历史读取寿命已共享；
没有证据可把整组判为可删除或永久保留。

每项先核真实消费者、旧操作体、失败/取消/重试/恢复与资源结清，再作完整替换。窄政策
接口可以保留，但Code领域capture/guard回调不冒称纯函数，也不把已共享IO重计为本片收益。
没有已证明可直接承接的更大完整替代程序时，继续设计下一完整接缝，不填虚构的大块
承诺，不连续以局部十几行去重替代主任务。

C04 Continuity的KD003、托管历史KD011等明确待确认边界保持原状态；其余C05/C06、C08、
C10、C12–C28继续在责任账中，不因排序退出P1–P4。领域能力、内容与产品政策换目录后
仍计 Coding 归属成本。每批报告 Coding、接收组件、兼容适配和系统源码净值，新增测试和探针另列。
完整 Goal 要求完成 P1–P4 端到端验收及归属复核，Coding 归属代码不超过 10,000 物理行。
此前按 15,000 行记录的差额保留为各批次的历史证据。
