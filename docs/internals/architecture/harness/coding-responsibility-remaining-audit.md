# Coding 全量剩余职责与保留成本复核

## 主线剩余执行链与目录外计量复核

固定基线 `5d88cb405` 的 Coding 归属为 59,467 物理行，现行验收上限为
11,800 行。按 Git 跟踪的生产 `.py` 计目录内行数，另计 Coding 在其他目录
持有的产品职责。主线 `8e2f28be7` 为 11,157 目录内行加 640 目录外归属行，共
11,797 行，低于现行上限 3 行，较基线减少 47,670 行。P1 两项原生验收已通过。
历史快照表沿用当时的验收上限。

### 主线 Goal 历史读取与兼容复验

[PR #1040](https://github.com/zhnt/loushang/pull/1040) 将调用 Profile 的形状校验、
终端的两条剪贴板输入装配和 Goal 委派校验归入原来的 Harness Session、HarnessTUI
和 HarnessWork。计入保留 Goal 公开构造和 attach 签名后，Coding 净减 9 行，
Harness 增 33 行，HarnessTUI 增 20 行，HarnessWork 净变化为零，系统净增 44 行。
本地 Coding 4,410 项、Coding UI 620 项、终端回放 319 项及 Harness 5,975 项通过。
[PR 必需检查](https://github.com/zhnt/loushang/actions/runs/49274579787)通过。

[PR #1041](https://github.com/zhnt/loushang/pull/1041) 让旧证据读取和库存探针直连
原 HarnessWork、Harness Workspace 所有者，删去 56 行私有转口。Goal 的只读回放
仍经原 HarnessWork reader，写入时才加载 Coding Session 和子代理构造，增加 7 行。
本批兼容记录和公开入口继续由 Coding 绑定，Coding 与全系统生产 Python 各净减 49 行，
Harness、HarnessWork 和目录外 Coding 归属的净变化均为零。

精确候选 `d6b68b4a5` 的 69 项定向测试通过，覆盖跨进程冷读、原有证据、失败清理、
工作区拒绝及写入路径。跨进程用例保持原超时，并确认只读路径未加载会话启动和
多智能体模块。本地正式检查通过 4,408 项 Coding 用例及两项端到端烟测。
独立远端首轮有三项 Hosted 用例因子进程找不到 bubblewrap 失败，同三项本地复测
通过，远端失败作业重试后通过。GitHub 合并结果与受检候选的生产、测试、脚本、
工作流及依赖锁一致。[独立 Quality](https://github.com/zhnt/loushang/actions/runs/49281717007)
与 [PR 必需检查](https://github.com/zhnt/loushang/actions/runs/49287927800)均已通过。

[PR #1026](https://github.com/zhnt/loushang/pull/1026) 已合并。合并提交与
PR 受检提交 `7be979c03` 的生产、测试、检查脚本、工作流及依赖锁一致。
[远端检查](https://github.com/zhnt/loushang/actions/runs/49224957480) 通过了
四个 Coding 分片、AppHost Linux 和 Windows 检查、三平台 Resume、
HarnessWork、HarnessTUI 和 POSIX/ConPTY 原生终端检查。本地 61 项定向
用例通过，整批检查在按授权采用远端结果交付后停止。
在合并主线上另外通过 8 项 P4 检查，覆盖根 SDK 固定公开签名、CLI 冷启动
路由，以及六类历史 Windows 记录反序列化后的原始字节一致性。

[PR #1028](https://github.com/zhnt/loushang/pull/1028) 使休眠 LSP 选用和原装配
视图都从 Harness Session 已接纳的 Plugin 装配读取。Coding 删除一条重复记录声明与
两条启动回调，生产 Python 净变化为 Coding −3、Harness +2、系统 −1。
32 项本地定向用例通过，覆盖休眠激活、关闭重试、历史恢复及 Base/Arch/LSP 所有者发布。
[PR 必需检查](https://github.com/zhnt/loushang/actions/runs/49229010033) 和
[合并后的 Quality](https://github.com/zhnt/loushang/actions/runs/49229986875) 均通过。
本地整批依照本批授权在合并后停止。

同一主线的 6 项 P2/P3 用例补验了 Base 提交失败恢复全部所有者、LSP 工具暂存失败
回滚、Resume 首次输入和不受支持的所有者在接纳前被拒绝，以及 Hosted Goal 关闭失败
后的重试。P1 原生 Worker 的平台证据仍按下表验收。

### P1 原生 Worker 验收

一次性分支使用现有 Linux 重启和 Windows Worker 工作流。独立入口只在该分支运行，
本批 PR 未调整主线门禁。原生运行暴露了两个生产问题。Windows Wheel 的必需源码仍指向
已删除的转发文件，校验改为绑定当前 Harness Package Product 实现。Windows 历史检查点
写入沿用了日志中的操作顺序，与原有规范排序约束冲突。检查点现在直接采用历史基座的
规范序列，保留日志回放顺序和原有持久校验。Linux 重启、Windows CLI、Hosted 和清理探针
也改为调用现有实现，原有原生断言继续执行。

Linux 的 [真实重启报告](https://github.com/zhnt/loushang/actions/runs/49438828335/job/152182708774)
来自与交付 PR 一致的生产源码和 Linux 演练脚本。起止内核 boot ID 不同，QEMU PID、
Worker attempt ID 和 Product store ID 一致。重启后状态为 settled，noEffect 为 true，
GC prepare 通过，重新打开得到同一结清结果。

Windows 的 [原生报告](https://github.com/zhnt/loushang/actions/runs/49442967559)
对应 PR 的生产和测试源码，共 40 项通过，零失败、零跳过。覆盖原生准入及结清 19 项，
公开 Session 直接入口、Hosted 恢复、直接恢复和生命周期分别 1、2、2、12 项，
正常退出与更新后 GC 3 项，崩溃恢复后 GC 1 项。本地定向回归为 33 项及 12 项，
此外从源分发包构建的实际 Wheel 通过了完整性检查，核对 1,928 个成员。
本批 Coding、目录外 Coding 归属、Harness、Hosting 和全系统的生产 Python 净变化均为零。

### 当前闭合条件及证据

| 路线 | 当前生产控制点 | 已核对的行为 | 原生复验 |
| --- | --- | --- | --- |
| P1 Worker 选用、恢复和结清 | Package Product 提供工厂，Harness Session 接管会话和结清，Worker History 读写原始记录 | Linux 已安装 Hosted 首次会话、跨进程重开、注册后孤儿恢复及分段历史结清 | Linux 真实系统重启与 Windows 原生普通及 Hosted Worker 的开放、停用、崩溃重开和更新后 GC 均通过 |
| P2 会话构造和 Plugin 生命周期 | SDK、Hosted、Resume 共用 `SessionStartupCustody`，Plugin 发布和释放归 Harness Session | 新建、恢复首输入、目录和 Plugin 世代回滚，三平台 Resume 的持久化与取消后继续；最终生产树已复测 Resume | P1 已复验 Worker 会话发布与结清 |
| P3 Hosted、Continuity 和 Goal | AppHost 持有请求准入、候选和资源释放，HarnessWork 持有 Goal 生命周期 | 最终主线 Hosted 创建、恢复、失败关闭重试与 Goal 跨进程回放通过；此前 Linux 工作区重绑定和 Windows Hosted 原生报告仍按原提交记录 | P1 已复验 Windows Hosted Worker 会话 |
| P4 CLI、SDK、UI 与存量 | Harness CLI 和 Plugin Management 持有操作，SDK 路由维持 Coding 原有模块身份 | 最终主线公开签名、CLI 冷导入和历史值反序列化通过；目录内外归属已复核 | P1 已复验 Windows Worker 历史记录、检查点和 GC |

最终主线 `d8a1fac79` 与 PR #1041 受检提交的生产、测试、脚本、工作流和依赖锁
一致。在该主线上直接追加两组 Linux 非 live 回归，共 54 项通过、零跳过。
P2/P4 的 25 项覆盖 [Resume 首输入](../../../../tests/coding/test_resume_continuation_versions.py)、
[公开 SDK 签名和历史 pickle](../../../../tests/coding/test_sdk_surface.py)、
[CLI 冷导入](../../../../tests/coding/test_cli_loading_boundary.py)与原 Goal 记录。
P3 的 29 项覆盖 [Hosted 创建、恢复和关闭](../../../../tests/coding/test_hosted_application.py)、
[Repository 执行、审查和结清重试](../../../../tests/coding/test_hosted_repository_goal.py)、
[本地托管交接](../../../../tests/coding/test_hosted_local_ownership.py)与
[Goal 跨进程冷读](../../../../tests/coding/test_work_shell.py)。这些结果补齐同一主线的
定向证据。两项 P1 原生路线及其相关平台成果见本节原生报告。

Plugin 的直接 CLI 经 `run_standalone_plugin_management` 固定工作区后走已有查询和修复。
SDK 的 `WorkspacePluginManagementReadClient` 用同一布局绑定预览与解释，RPC 的
`open_workspace_plugin_rpc_scope` 从已接纳 Session 固定作用域，再复用同一读客户端。
CLI 的修复执行使用 CLI actor，RPC 的 Desired 写入使用 RPC actor，TUI 使用其自身 actor。
应保留这三种权限输入和 Coding 的目录选择、Wheel 校验与错误合同。本轮对照源码确认此链
已复用通用实现，可确认的新增生产减量为零。

现有 Linux 重启和 Windows Shell 工作流在 Quality 选择器中仍处于暂停状态。
本次 P1 使用一次性分支上的隔离平台运行，结果链接见上文。

### 主线 P3 Hosted 启动、交接和结清复验

主线 `964466d7d` 在 Linux 通过 25 项定向用例，零跳过，耗时 17.49 秒。
[前台应用用例](../../../../tests/coding/test_hosted_application.py#L531)从真实装配
验证创建、输入、重开和关闭，并核对失败关闭保留原绑定的清理责任。
[本地托管用例](../../../../tests/coding/test_hosted_local_ownership.py#L98)覆盖启动时限、
预备与发布之间取消、AppHost 接管、重复关闭及取消后加入原结清。
[关闭围栏与重试用例](../../../../tests/coding/test_hosted_session.py#L811)验证拒绝新候选
及撤销未发布的恢复绑定。生产入口仍由
[AppHost 本地启动](../../../../src/loushang/apphost/local_application.py#L503)负责建立尝试、
交接和释放。Coding 的本地与托管构造函数选择产品尝试，保留各自的公开参数。

组合候选 `79e48393e` 以相同入口复跑这 25 项，并补验 SDK 与 Goal 的公开签名、
CLI 冷导入及历史入口身份、Plugin 状态和命令权限，共 45 项通过，零跳过，
耗时 57.28 秒。[该提交的独立远端 Quality](https://github.com/zhnt/loushang/actions/runs/49255840302)
通过 55 个作业，另有 6 个跳过。候选本地整批及交付仍单独跟踪。本节记录
Linux 已验证的 P3 行为和组合候选的相应 P4 证据，生产代码及主线归属行数零变化。

### 主线 P2 会话启动与恢复复验

主线 `ac18f0db3` 在 Linux 通过 62 项定向回归，零跳过，耗时 1,386.36 秒。
使用仓库的本地测试入口和原有非 live 选择器。用例覆盖以下生产调用链。

- [普通启动与交接](../../../../tests/coding/test_bootstrap.py#L5571) 覆盖新建时单次恢复、
  证据先于会话构造、失败阶段释放启动资源、Base 提交和 LSP 暂存失败回滚、
  以及围栏预检拒绝后释放未绑定的租约。
- [恢复准入](../../../../tests/coding/test_resume_bootstrap.py#L33) 与
  [运行时准备](../../../../tests/coding/test_resume_runtime_preparation.py#L31)
  覆盖保持历史头、拒绝过时或未知意图、构造后撤销与清理失败。
- [恢复发布](../../../../tests/coding/test_resume_runtime_publication.py#L66) 和
  [Plugin 世代记录](../../../../tests/coding/test_plugin_owner_generations.py#L24)
  覆盖原提交与当前图复核、重复输入、取消、撤销、重开重放及损坏记录拒绝。

本轮生产源码及归属行数均无变化。覆盖范围为当前 Linux 主线的 P2 启动与恢复；
候选整批回归及 P1 的系统重启和 Windows 原生 Worker 仍使用各自的验收路线。

### 主线 Linux 原生 Worker 和存量记录复验

在 Linux x86-64 上以 `f0c466cea` 运行原非 live 安装与恢复路径，共 4 项
通过、零跳过，耗时 1,381.45 秒。该提交到主线 `ca2fb2c4b` 的生产、测试、
检查脚本和依赖锁一致。

- [已安装 Hosted Worker 的首次会话](../../../../tests/coding/test_package_worker_candidate_wheel.py#L7391)
  从现有 Product 入口验证显式候选选用与查询。
- [已注册孤儿在首个效果前恢复](../../../../tests/coding/test_package_worker_candidate_wheel.py#L6636)
  重开原已登记尝试，验证收据与结清。
- [V2 混合和活跃历史重开](../../../../tests/coding/test_package_worker_candidate_wheel.py#L7178)
  覆盖 `mixed-before-v2` 和 `v2-active` 两个参数，验证保留记录与重试。

[冻结恢复观察修复](https://github.com/zhnt/loushang/commit/5a29bf78e)
仅识别已退役的 Python 路径。对照 `49da8ff22` 的四个代表性恢复结果后，
按原指纹比较的 86 项轨迹均通过。值与历史探针有 995 项通过，唯一原反射失败
经修正后单项通过。原冻结 JSON 和生产源码均一致，探针补件仍待交付。
Linux 真实系统重启及 Windows 原生 Worker 两项继续按 P1 原生范围验收。

### 主线目录外归属复核

在 `039e2fb8a` 核对目录外保守计量的七条生产路径。以历史分项 653 行为起点，
扣除已交付 `e9db8d92c` 删除的私有 Worker Wheel 文件名转接 13 行。
当前四个作者配方合计 341 物理行，余下 99 行沿用混合 CLI 与 SDK 的产品
行段边界。此后 Plugin 源码树与该交付提交一致。

| 生产路径 | 目录外计量 | 当前调用方与负责人 |
| --- | ---: | --- |
| Plugin 作者命令和 SDK | 440 | 公共 Plugin CLI 和 SDK 提供 Coding 作者配方。制品编译与独占发布由 [Harness Plugin Authoring](../../../../src/loushang/harness/plugin_authoring)完成。 |
| Plugin 命令 SDK | 65 | 公共 SDK 与 TUI 的产品 actor 进入[共同工作区命令客户端](../../../../src/loushang/harness/cli/plugin_management.py)。 |
| Package 围栏、旧工作区接纳与重放 | 24 | [Package CLI](../../../../src/loushang/harness/cli/package_lifecycle.py)与 Package Product 使用同一已接纳重放入口，Coding 保留路由和旧工作区范围。 |
| Package 修复与 Arch 私有数据 | 50 | 同一 Package CLI 执行原修复、备份、恢复与删除流程，产品范围和错误继续计量。 |
| Worker 候选、收据与查询 | 45 | [Session Worker](../../../../src/loushang/harness/session/_worker_provider.py)与 Package Product 执行准入、查询和收据结清，产品收据及工具契约继续计量。 |
| Hosted 入口 | 2 | [AppHost Continuity](../../../../src/loushang/apphost/integrations/_continuity_preparation.py)执行 Linux Writer 的平台条件。 |
| Resume 首输入 | 14 | [Harness Session](../../../../src/loushang/harness/session/_resume_continuation.py)持有首输入事务，Coding Attempt 与接纳记录的类型绑定继续计量。 |
| 合计 | **640** | 沿用已交付的历史行段口径。 |

Coding 目录内 11,215 行，合计 11,855 行。按相同 Git 范围比较，
`57e14373f` 到此次复核主线的生产源码完全一致。这轮对账的归属调整及生产
净变化均为零。

### Plugin 命令归属和 Windows 原生缺项复核

在 `d87668039` 重核目录外命令 SDK 的 65 行借记。历史提交 `868f05cf3`
将公开客户端类型、两个 actor 配置、拒绝错误和旧模块身份绑定到
[Harness 的 Coding Plugin 适配](../../../../src/loushang/harness/cli/_coding_plugin_management.py)。
SDK 和 TUI 的入口都调用同一个
[`WorkspacePluginManagementCommandClient._open_workspace`](../../../../src/loushang/harness/cli/plugin_management.py)。
共享客户端和 Workspace 管理组件负责目录身份复核、围栏打开、Desired 命令与恢复。
历史新增块主要是产品名义类型、权限输入和兼容签名。继续保留原借记，源码与归属总量零变化。

主线 13 项 SDK/TUI 用例通过。覆盖固定所有者前后目录替换拒绝、替换后禁止继续恢复、
预览打开 epoch 后禁止读取变更目录、只修复当前 actor 的中断操作以及 TUI 本地命令分派。

委派候选 `edb758ac2` 的
[Windows 定向报告](https://github.com/zhnt/loushang/actions/runs/49230721783/artifacts/16724652327)
收集 60 项，50 项通过，10 项因缺少原生 Windows backend review 跳过。跳过项涵盖
普通和 Hosted Worker 首次选用、主动停用后的围栏、两类崩溃重开和结清、正常退出证据、
依赖闭包保持惰性及更新后 GC。该报告仍留下 P1 的 Windows 原生缺项。

### 当前主线的验收复测与全系统成本

主线 `a70193c9f` 的 89 项定向用例覆盖普通和受管 Hosted 交接、取消、
关闭失败后重试、会话快照回滚和 Resume 首次输入，以及 Goal 存量记录和 CLI
冷导入。88 项通过。历史 CLI 对象身份用例触发既有 60 秒子进程时限，
独立复测 1 项通过，整条命令耗时 54.84 秒。真实重启与 Windows Worker 原生
覆盖仍按 P1 表核对。

以下由 `scripts/dev/harness_reduction_report.py` 的 Git 树计量口径复核。生产 Python
总行数与 Coding 归属行数独立计量。候选的
640 行目录外借记继续沿用主线；兼容适配行数零变化。

| 口径 | 固定基线 `5d88cb405` | 主线 `a70193c9f` | 委派启动候选 `0e635a7a1` | 候选较主线 |
| --- | ---: | ---: | ---: | ---: |
| Coding 归属 Python | 59,467 | 11,855 | 11,845 | −10 |
| Coding 目录内 Python | 58,232 | 11,215 | 11,205 | −10 |
| Harness Python | 419,327 | 457,182 | 457,215 | +33 |
| 全仓生产 Python | 659,024 | 663,768 | 663,791 | +23 |
| 四生产根多语言源码 | 675,208 | 680,400 | 680,423 | +23 |

主线四根多语言源码较固定 Git 基线增 5,192 行，较旧 Goal 的工作树快照
634,794 行增 45,606 行。该工作树快照比当前固定 Git 基线早，包含当时未提交
文件，两组差值分别保留。委派启动候选删除 Coding 原校验体，Harness
沿已有启动准入完成标识与开关形状校验，Catalog 策略及公开类型仍由 Coding
提供。候选待通过交付检查。

### 委派启动的 Hosted 本地失败对照

按原选择器重新收集 4,432 个 Coding 节点，确认候选 `0e635a7a1` 整批前两个
失败分别是受管模型恢复和 Repository Goal 的跨等待撤销。主线 `77d8e001c`
与候选的 Hosted、AppHost、HarnessWork 以及两个用例源码一致。候选和
`edb758ac2` 的生产、测试、检查脚本、工作流和依赖锁也一致。

| 用例 | 主线原参数 | 候选原参数 | 同源码的远端逐项报告 |
| --- | --- | --- | --- |
| Hosted 模型恢复 `managed` | 触发原 60 秒时限 | 触发原 60 秒时限 | [Coding 分片 3](https://github.com/zhnt/loushang/actions/runs/49230721783/artifacts/16724672662) 通过，4.140 秒 |
| Repository Goal 跨等待撤销 | 等待 reviewer 进入时触发原 20 秒时限 | 单项通过，含启动及收尾共 64.89 秒 | [Coding 分片 1](https://github.com/zhnt/loushang/actions/runs/49230721783/artifacts/16724893053) 通过，1.991 秒 |

本地整批仍在执行。Repository Goal 的候选整批堆栈待最终汇总。远端逐项结果
和本地复测随验收记录保留，候选尚未交付。

### Hosted 公开构造与关闭路径复验

`4c53b472b` 与上述主线的生产源码一致。本地 13 项定向用例通过，
包括 Base 发布、准备失败后的释放、Hosted 未发布候选的清理债务，以及
关闭失败后保留原绑定供重试。另有 5 项通过 Resume 首输入、拒绝变更后的历史、
确认丢失后的防重放、重试和关闭。

冻结的 Continuity 探针发现构造器参数由原 `CodingHostedContinuityRequestV1`
变成了 AppHost 的泛型名。普通和 Managed Local 的历史签名也各有差异。
候选 `7f68fff19` 恢复三个公开构造签名，两个 Local 路线仍调用同一个
AppHost 初始化方法。AppHost 多余的私有入口与五份旧转口退出，Coding
生产 Python 净增 24 行，AppHost 净减 27 行，全系统净减 3 行。
Coding 增量包含恢复签名的 51 行薄适配，已计入总量。

候选本地 38 项定向用例通过，包含冻结 Continuity 探针、公开签名、惰性
启动以及 G11/G13 架构合同。两个 G16 参数在本地候选和主线都于首次打开
Mux 成员超时。两个 Managed Child 用例在本地被工作区祖先目录权限拒绝。
相同组合候选的 [G16 逐项报告](https://github.com/zhnt/loushang/actions/runs/49217010828/artifacts/16719941144)
与 [Managed Child 逐项报告](https://github.com/zhnt/loushang/actions/runs/49217010828/artifacts/16719617462)
分别确认两个真实入口场景都通过，另验证了恢复后的构造签名。
组合候选仍待交付，主线行数及 P1 原生平台待验收项按本页开头记录。

### Goal 修复 Work 执行器归属复验

候选 `a6a2afc6f` 在交互 Goal、Repository Goal 与固定验证 Goal 的
修复提交处直接创建原 `SessionTurnExecutor`。既有 HarnessWork Agent
Session 集成负责绑定事件投影。Coding 用原 `SessionWorkProfile` 提供
产品 domain 与 operation kind，产品任务要求、Method、验证和准入仍由原
各策略提供。候选删除三个 Coding 工厂回调及其共享绑定，Coding 减 5 行，
HarnessWork 增 22 行，生产 Python 全系统净增 17 行，兼容适配零增量。

基线 `0931fa6a2` 与 `b0f95fe66` 的生产、测试、脚本、工作流与依赖锁
一致。在[基线分片](https://github.com/zhnt/loushang/actions/runs/49205683055)
和[候选分片](https://github.com/zhnt/loushang/actions/runs/49219594046)
中，同一组 20 项均通过。覆盖交互 Goal 原历史和模型传输、Repository
真实写入和独立检查、拒绝关闭、规划或修复取消、保留来源和新进程重读。
候选本地 HarnessWork 的事件、Session 和 transcript 三个套件共 38 项通过。
本地主线对照另有 10 项通过，Repository 的 model、host 和 host_rejected_review
三个参数在独立核验处返回 `paused`。候选本地组合通过 20 项，失败 4 项。
其中 model 与 host 在主线复现，host_failed_check 出现在候选，
host_rejected_review 出现在主线，失败均发生在独立核验返回 `paused`。
候选另有新进程冷读触发原 30 秒时限。远端同一用例在基线和候选均通过，
随后按相同配置串行复测。Repository 的 host_failed_check 两版均通过，
冷读在两版均触发原 30 秒超时。候选适用检查仍待交付。

### 组合交付树计量

`eb2717c76` 以主线 `dc5903530` 合并 Hosted、Mux、Continuity 转口和
Goal Work 四个候选。61 项本地联合定向用例通过，覆盖 Hosted 公共构造签名、
Continuity 冻结行为、Mux 启动失败后的原所有者结清，以及 HarnessWork Session。
[独立 Quality](https://github.com/zhnt/loushang/actions/runs/49223197223)
按组合源码另行运行。

组合树的 Coding 目录内为 11,218 行，目录外沿用 640 行归属账，共
11,858 行，距 11,800 行上限差 58 行。对主线的生产 Python 净变化为
Coding +8、AppHost −31、HarnessWork +22、HarnessTUI 0，系统净减 1 行。
Coding 计入 Hosted 公共签名的 51 行兼容适配。以 `5d88cb405` 为基线，
主线 `src/loushang` 跟踪的生产 Python 净增 4,746 行，组合树净增 4,745 行。

使用仓库 `analyze_import_graph.py` 的全类别模块边折叠到 Coding 一级组件，
主线与组合树均为 93 条内部有向边。同一生成包级图确认 Coding 到 AppServer
的直接静态边退出。组合交付已进入主线，P1 现行树原生验收仍待完成。

### 历史快照

| 快照 | 目录内 | 目录外 | 归属合计 | 较基线减少 | 距目标 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 固定基线 `5d88cb405` | 58,232 | 1,235 | 59,467 | 0 | 49,467 |
| 主线 `3558b9d6b` | 11,510 | 673 | 12,183 | 47,284 | 2,183 |
| 交付候选 `20f7af471` | 11,398 | 653 | 12,051 | 47,416 | 2,051 |
| 后续候选 `cfae82ca0` | 11,330 | 640 | 11,970 | 47,497 | 1,970 |
| Worker 入口候选 `191df0bcb` | 11,344 | 640 | 11,984 | 47,483 | 1,984 |
| Resume 直连候选 `4abd40ff6` | 11,331 | 640 | 11,971 | 47,496 | 1,971 |
| Hosted 直连候选 `4532f9917` | 11,330 | 640 | 11,970 | 47,497 | 1,970 |
| CLI 与委派候选 `be644c1fc` | 11,329 | 640 | 11,969 | 47,498 | 1,969 |
| 主线 `a6b187c6a` | 11,510 | 673 | 12,183 | 47,284 | 2,183 |
| 纳入主线修复的候选 `1cae292b8` | 11,329 | 640 | 11,969 | 47,498 | 1,969 |
| 主线 `db475e23f` | 11,510 | 673 | 12,183 | 47,284 | 2,183 |
| 同步 #1013 的候选 `4e855e416` | 11,329 | 640 | 11,969 | 47,498 | 1,969 |
| 前台终端候选 `ed839815a` | 11,319 | 640 | 11,959 | 47,508 | 1,959 |
| 原生 Worker 准入候选 `55a0ce0c2` | 11,322 | 640 | 11,962 | 47,505 | 1,962 |
| 工作区服务构造候选 `46cb97dc7` | 11,325 | 640 | 11,965 | 47,502 | 1,965 |
| 私有转口清理候选 `c59a17fff` | 11,316 | 640 | 11,956 | 47,511 | 1,956 |
| 运行来源采集候选 `0d85757f3` | 11,308 | 640 | 11,948 | 47,519 | 1,948 |
| 委派 Profile 候选 `d9c0fa7b8` | 11,283 | 640 | 11,923 | 47,544 | 1,923 |
| 补齐委派绑定类型的候选 `6cff09d8a` | 11,288 | 640 | 11,928 | 47,539 | 1,928 |
| Catalog 来源策略候选 `1d01e1231` | 11,280 | 640 | 11,920 | 47,547 | 1,920 |
| 共用已选资源编译候选 `6e8374aed` | 11,280 | 640 | 11,920 | 47,547 | 1,920 |
| Hosted stdio 命令候选 `decadb64e` | 11,272 | 640 | 11,912 | 47,555 | 1,912 |
| Local Mux 命令候选 `b27b8cee3` | 11,247 | 640 | 11,887 | 47,580 | 1,887 |
| Package cutover 候选 `ab53475f4` | 11,240 | 640 | 11,880 | 47,587 | 1,880 |
| Managed Base 启动候选 `db58c9042` | 11,238 | 640 | 11,878 | 47,589 | 1,878 |
| Managed 子进程候选 `bd2dc97fc` | 11,233 | 640 | 11,873 | 47,594 | 1,873 |
| Resume Worker 延迟加载候选 `d0e6e0aa8` | 11,229 | 640 | 11,869 | 47,598 | 1,869 |
| 主线 `444f4374f` | 11,219 | 640 | 11,859 | 47,608 | 1,859 |
| 主线 `af3f64499` | 11,213 | 640 | 11,853 | 47,614 | 1,853 |

### `af3f64499` 剩余启动执行链复核

普通 SDK 通过 `PackageStartupProfile.construct_direct` 使用 Harness 的
`construct_ordinary_agent_session`。Hosted 的 AppHost Catalog 从候选取得 Writer
和工厂后进入同一函数。Resume 则由 `ResumeBootstrapAdmission.construct_candidate`
在获取工厂前后以及候选交接后核对同一提交尝试。三条路径继续汇入
`PackageStartupProfile.construct_session` 与 `SessionStartupCustody`。Coding 侧
`bootstrap.py` 保留配置、能力和工厂绑定。`base_plugin.py` 保留声明的贡献、信任
规则、错误及名义类型。macOS 未准入工作区的兼容选择归 Harness Package Product。
选中的旧 Base 计划编译、Catalog 投影、所有者发布和释放归 Harness Session 与
Plugin Management。移除这条路线会影响现有 macOS 工作区入口及拒绝语义，路径
本身已经由接收组件执行。

同一主线通过 3 项平台选择测试，使用 Darwin 条件验证旧工作区路径、保留设置和
拒绝损坏围栏。本地另有 5 项从普通会话、Hosted 和 Resume 入口覆盖 Base 发布、
LSP 准备失败后关闭 Base、临时租约及目录释放、Hosted 失败后重试清理、Resume
首次准备时重查禁用设置。平台条件选择测试运行于 Linux。原生 Linux 重启及
Windows Worker 恢复和 GC 仍是 P1 独立验收项。

Repository 与 Interactive Goal 的打开、附着、观察与生命周期同样已经进入
HarnessWork `integrations.session_goal`。Coding 持有任务要求、文件范围、Method
和验证绑定。目录内函数体的非导入、非纯字符串语句共覆盖 1,188 个去重物理行。
即使把它们全部扣除，按现有归属口径仍余 10,665 行，其中还包含必须保留的
产品行为。下一轮按类和模块级声明的生产消费者定位可删除的重复装配。此轮归属
复核与测试均计零生产减量。

`d0e6e0aa8` 将 Worker 效果结清调用直接交给 Harness Resume Session。
普通 CLI 加载 Coding Session 时退出原 Provider 导入和静态转接，实际 Resume
到达原效果检查后加载同一个 Worker 结清函数。V2 精确类型、唯一性和拒绝码仍由
原函数校验。原冷入口探针已有兼容模块名断言，本次补充两个实际执行模块名。
Coding 与系统生产 Python 各净减 4 行，Harness 净变化与兼容适配增量均为零。
三个改动模块通过 mypy。独立 CLI 导入探针确认两个执行模块均保持未加载。
[当前 Quality](https://github.com/zhnt/loushang/actions/runs/49133293595) 已通过
架构作业。Linux、macOS、Windows 的逐项 Resume 报告确认真实 Session 工具结果持久化、
恢复和关闭均通过，取消工具后续发消息并退出也均通过。macOS 另外验证恢复读取当前
资源而不重写历史，以及 CLI 恢复使用原 Session 生命周期。上述用例共 8 项，独立于
Windows 原生 Worker 与真实重启路线。随后 Quality 总检查通过，55 个作业通过、
6 个跳过。四个 Coding 分片的逐项报告未列出 `test_default_application_import_keeps_worker_session_composition_dormant`，
本地定向组合 46 项通过，包括该冷入口探针（整个节点 59.603 秒，子进程仍使用
原 60 秒时限）、Resume 发布和所有者校验、Plugin 结清、否决与恢复分支。
同一源码的 Linux 定向 13 再次通过真实 Worker CLI 跨进程重开（91.829 秒），
定向 5 通过注册后崩溃恢复及两种 V2 历史恢复。Windows 定向 17 通过显式候选
准入及两个平台标记的事务用例，10 项真实 backend 场景仍按缺少 review 跳过。
Windows Shell Compatibility 和 Registered Worker Reboot Drill 都只接受
`workflow_call`，现有 Quality 选择器暂停这两个入口。本机也没有 QEMU。
按 `db58c9042` 本地整批日志的同一参数重新收集，4,434 个选中节点的第 1,294 项
为 `test_foreground_workspace_and_named_mux_survive_restart`，对应整批首个失败标记。
本地 pytest 汇总为 4,409 项通过、24 项跳过、82 项未选和 1 项失败。该用例等待
前台端点发布失败，随后终止子进程时观察到退出值 −15。当前源码的[远端 Coding 分片 1](https://github.com/zhnt/loushang/actions/runs/49133293595/artifacts/16684367876)
实际执行同节点，用时 5.394 秒通过。此前本地候选和主线的原时限对照仍见下文。
当前候选使用原选择器单独重跑该节点通过，整轮耗时 32.55 秒。两次独立进程
启动和停止仍各使用原 20 秒预算，并验证命名 Mux 在重启后沿用原身份。

当前源码的 Hosted 工作区丢失、历史恢复及重绑定完整用例在本地通过（70.83 秒），
沿用原 15 秒单次等待。该用例同时验证既有默认会话恢复和新会话使用新的资源世代。
[远端 Coding 分片 2](https://github.com/zhnt/loushang/actions/runs/49133293595/artifacts/16684945834)
的同节点 8.547 秒通过。
[远端 Coding 分片 3](https://github.com/zhnt/loushang/actions/runs/49133293595/artifacts/16683918637)
的原托管 Goal 只读重开节点 2.147 秒通过。以上是当前 P3 对照，整体本地回归仍在运行。

Package 修复的正式 CLI 中断恢复对照在同一生产源码上通过，用时 107.07 秒。
`loushang-package-repair` 先由 Harness CLI 解析动作，再加载安装的 Package 绑定。
CLI 在工作区准入前读取安装版本，SDK 默认则在工作区确认后读取。二者随后进入同一
`FencedPackageRepairClient`，由它固定工作区并打开原应用执行修复、关闭资源。
保留读取顺序，以维持安装元数据缺失和工作区无效同时发生时的错误优先级。
`b7b79a295` 将 CLI 专用的安装版本选择交给现有 Harness Package 客户端绑定。
CLI 解析后延迟加载一个 opener，原版在 CLI 与产品 SDK 之间传递的 bootstrap
和 SDK 二元组退出。仍先读取版本再检查工作区，直接 SDK 默认路径继续在准入后读取。
同一生产 CLI 中断恢复用例迁移后 84.93 秒通过。Coding、Harness 与兼容适配净变化
均为 0、−1、0 行，系统生产 Python 减 1 行。
四个变更模块通过 mypy，依赖图校验通过。六组 CLI 探针通过，帮助及两种无效参数
在阻断 Product 模块导入时仍由原解析器完成。安装元数据缺失先于工作区类型拒绝。
元数据可读时，普通文件作为工作区返回原目录类型错误，路径缺失返回原通用拒绝码。
[Package 修复 Quality](https://github.com/zhnt/loushang/actions/runs/49136379160) 总检查通过。

`db41df12f` 沿用 Harness CLI 的 Arch 私有数据参数、平台和工作区准入。在完成这些检查后，
才从原 Package 绑定装载现有 POSIX 与 Windows 客户端。帮助、未知插件及不存在的工作区
经阻断 Product 模块导入的探针通过。已准入操作仍使用原备份、恢复与清理所有者。
Coding 与兼容适配净变化为零，Harness 和系统生产 Python 各增 3 行。
两个生产模块通过 mypy，仓库依赖图检查通过。
[首轮 Windows 定向 17](https://github.com/zhnt/loushang/actions/runs/49137091849/artifacts/16686221060)
的真实备份到期测试在调用前遇到旧的 CLI bootstrap 注入点。`b2b3bab70` 将该套件的两处
版本注入接到实际的 `package.product_runtime`，继续使用原 CLI 及原存量记录断言。
[修复后 Quality](https://github.com/zhnt/loushang/actions/runs/49137876890) 总检查通过，
55 个作业通过，6 个跳过。后续记录提交与该检查的 `src`、`tests`、`scripts` 和
`.github` 树一致。原本地整批仍在运行。
当前交付树的 Coding SDK 固定公开签名通过原测试（12.10 秒），
`pyproject.toml` 的已安装命令入口与主线一致。
本地两份私有数据 CLI 套件合计 17 项通过。POSIX 真实围栏覆盖预览、确认、删除、
重放和只读拒绝，另有 Windows 路由对照覆盖只读 Product、恢复计划与确认。
Windows 的本地对照通过路由注入执行，原生备份到期另由远端作业验证。
[Windows 定向 17 复验](https://github.com/zhnt/loushang/actions/runs/49137876890/artifacts/16685614208)
通过 50 项，跳过 10 项。原失败的真实备份到期节点用时 12.591 秒通过，同一份报告
还通过原生 ACL、确认缺失目标、重命名后删除恢复和跨进程重开同一安装。

`db21140d8` 的生产 `.py` 再计量为 11,229 行，目录外账仍为 640 行。沿用
仓库 `analyze_import_graph` 的 `module` 粒度和 `imports=all`，折叠至一级组件后
有 93 条 Coding 内部有向边和 68 条组件至外部包的边。静态外部入边为 0。
最大的四组为 Composition 2,096 行（入 11、出 12）、Hosted 1,379 行（入 1、出 10）、
Adapters 1,300 行（入 3、出 4）和 CLI 1,157 行（入 2、出 16）。Package 为
557 行（入 10、出 5），Plugin Manager 为 283 行（入 2、出 4）。这些数字用于定位
调用边界，沿完整操作验证的可退出执行行仍单独计量。

### 本地终端验收与剩余产品绑定

与当前交付相同的生产及测试源码通过本地 HarnessTUI Ruff、143 个生产文件的
mypy 和 1,078 项 pytest，按原选择器未选 87 项。Coding UI 的 Ruff 和
17 个生产文件的 mypy 已通过，运行时回归通过 620 项、未选 68 项。
同一源码的 TUI 单元通过 1,322 项、未选 243 项，终端渲染合同通过
319 项、未选 8,359 项。Make 续跑显式指定控制工作树的既有虚拟环境及
`UV_NO_SYNC=1`，继续用同一磁盘测试运行目录和原选择器。仓库文档检查
通过 9 项，依赖图检查通过。

针对 PR 快速路由实际选中的两个端到端用例，在同一交付源码上本地单独复跑。
真实 Session 的工具结果跨重开持久化、Resume 与关闭通过，终端取消工具后的
继续发消息与退出也通过。两项继续使用原 `e2e_smoke and not live` 选择器。

Harness 本地整批在第 6,397 个节点遇到 PLC9B effect 清单断言失败。
同一节点在候选定向复现，在主线通过。原目录的 `PackageMaterializer` 兼容转导出
已随迁移退出，清单仍记录了一次模块级出现。修复提交 `a5c2806f8` 删除该项，
保留源代码扫描和剩余 139 项、158 次出现的全量等值检查。修复后完整 PLC9B
架构文件 49 项通过，Ruff 和文档检查也通过。生产、脚本和工作流源码无变化。
[修复候选 Quality](https://github.com/zhnt/loushang/actions/runs/49146951320/attempts/2)
在第二次尝试通过。首轮三个 macOS 作业被取消，第二轮补跑后通过。
原整批 pytest 正式汇总为 6,394 项通过、113 项跳过、1 项失败，
用时 51 分 16 秒。唯一失败是上述已修正的 PLC9B 断言。Hosting、AppHost、
AppService 的原 Make lint 和 mypy 入口也均通过。Hosting 原 Make 回归
通过 525 项，按原条件跳过 58 项。AppHost 本地整批通过 3,264 项、跳过 23 项。
原 G8、G9、G10 报告校验分别通过 20、16、13 项，Linux 已安装 G10 canary
以原 POSIX process-group 后端通过。AppService 本地运行时继续验收。

当前生产及测试源码另通过 29 项本地 P2/P3 定向用例。Catalog 刷新覆盖发布失败后恢复旧
资源与修订、取消后等待候选回收，以及根会话与子会话共用锁时隔离暂存变更。Hosted
覆盖构造失败后保留清理责任、关闭时先禁止新候选再重试清理，以及关闭失败后保留确切
绑定供重试。这组覆盖可定位到原 Session 和 AppHost 所有者。

复核最大的三组绑定时，从生产消费方追到实际所有者：

| 产品入口 | 已持有完整操作的所有者 | 需要保留的产品输入或合同 |
| --- | --- | --- |
| 普通 SDK、Hosted 可写创建、Resume 候选 | Harness `SessionStartupCustody` 持有 Catalog、Plugin 准备、发布和清理 | 三个入口共用原构造绑定。Composition set、Kernel Prompt、未设围栏时的 Base 选择和公开签名仍按产品合同提供。 |
| Hosted stdio、前台和受管 Session | AppHost `_InstalledContinuityLaunch`、`HostedCandidateConstruction` 和 `_WorkspaceTranscriptCatalogMethods` 持有尝试、候选、历史打开和资源生命周期 | Coding 提供兼容身份、候选类型、会话构造和 Goal／Method 配置。 |
| Hosted Repository Goal 与本地 Repository Goal | HarnessWork `RepositoryGoalProfile`、`RepositoryCloseoutPolicy` 和 `_RepositoryGoalLifetime` 持有规划、结清和借用 Session 生命周期 | Coding 提供目标、可编辑范围、复核及提示词。Hosted 借用现有 Session，本地入口可独立打开。 |

根兼容表的 23 个旧入口中，13 个未在生产 Python、存根、TOML 和 JSON 文件
中找到同名引用。其中 `coding._base_plugin` 在源代码引用扫描中也只出现在路由
表，但原 Catalog 贡献拒绝的 JSONL 对照记录固化了该路径下的
`CodingBasePluginAssemblyError`。剩余 69 个共享所有者别名另有存量记录兼容职责。
不能依据静态引用数量把这两组路径计作可删除执行体。本轮复核未变更生产代码或
归属账。

Plugin CLI 四条管理操作已经在 Harness 的 `run_standalone_plugin_management`
统一执行。它在派发前固定工作区身份并打开同一个管理读客户端，预览和解释
复用该客户端，修复使用 `WorkspacePluginManagementCli.repair_desired` 的原
围栏、授权和重放。原生发现由 `discover_local_plugins` 联合 Catalog 和安装状态。
Coding 的剩余装配给出目录诊断、数据 Wheel 校验、Catalog 策略和有限错误合同。

当前交付源码的 8 项定向回归均通过。旧启动覆盖显式本地 Git Package 安装、
配置来源拒绝及 Base 提交故障后恢复 Catalog 和已发布世代。Plugin 入口覆盖
预览、解释、修复在原工作区被替换后的拒绝，以及未设围栏的只读预览和发现
未安装的原生资源。旧路线依然提供可观察的生产行为。未发现第二套通用派发
可直接删除。未改动生产代码或归属计量。

### 修正候选的平台逐项验收

以 Quality 实际运行的 `a5c2806f8` 为准，本地交付分支的生产、测试、脚本、
工作流树与它一致。[Linux 定向 13](https://github.com/zhnt/loushang/actions/runs/49146951320/artifacts/16689149014)
有 26 项通过，1 项 Windows 路径用例跳过。真实 Worker CLI 跨进程恢复并查询
通过，用时 90.678 秒。空 pre-marker stage 的跨进程修复也通过（14.311 秒）。
[Windows 定向 17](https://github.com/zhnt/loushang/actions/runs/49146951320/artifacts/16690097910)
有 50 项通过，包含原生备份到期恢复（12.828 秒）与普通候选跨进程重开。
直接和 Hosted 的公开 Worker、停用、崩溃重开和更新后 GC 等 10 项仍因缺少
backend review 跳过。真实注册后重启也未在此路由运行，P1 保持开放。

Linux、macOS 和 Windows 的三份 Resume 报告各通过两项，覆盖工具结果持久化、
恢复、关闭及终端取消后的继续执行。[macOS 报告](https://github.com/zhnt/loushang/actions/runs/49146951320/artifacts/16689699882)
另有两项平台专测通过，覆盖恢复时使用当前资源且不改写历史，以及 CLI 恢复沿用
Session 生命周期。这些是本轮 P2、P4 的平台证据。

同次 [AppHost Linux 报告](https://github.com/zhnt/loushang/actions/runs/49146951320/artifacts/16690640314)
为 2,772 项通过、21 项跳过，包含原路径重绑定以及失败关闭后的重试。
Linux G8、G9、G10 的派生报告分别有 20、16、13 项通过，与 AppHost 主报告
重叠。[Windows 原生报告](https://github.com/zhnt/loushang/actions/runs/49146951320/artifacts/16689948332)
中 Hosted G13 的 45 项、G9 的 16 项、G10 的 15 项及 Harness 跨界 1 项
通过。该组支持 P3 的平台验收，单独保留完整 P3 和本地 AppHost 运行时结果。

### #1014 合并验收

`f4520bb61` 已包含此批启动和操作链。相对上一主线，Coding 目录净减
281 行，目录外归属减 33 行，Harness 增 59 行，AppHost 增 30 行，Plugin
减 11 行，生产 Python 净减 203 行。Coding 当前归属 11,869 行，较固定
基线少 47,598 行，距 10,000 行差 1,869 行。

合并所用的 [Ubuntu 定向报告](https://github.com/zhnt/loushang/actions/runs/49152485633/artifacts/16693620309)
通过 457 项，包括已注册 Worker 崩溃后重新打开并定位原孤儿记录，以及已标记
和未标记 Worker 载荷的部分删除恢复。该 crash 用例没有进行系统重启。
[Linux](https://github.com/zhnt/loushang/actions/runs/49152485633/artifacts/16692605724)、
[macOS](https://github.com/zhnt/loushang/actions/runs/49152485633/artifacts/16692763044)
及 [Windows](https://github.com/zhnt/loushang/actions/runs/49152485633/artifacts/16692107214)
的真实 Session Resume 汇总为 8 项通过，涵盖持久化、关闭、取消后继续执行及
Darwin 两项兼容行为。Windows Worker 完整原生链与 Linux 真实重启仍待验证。

历史 [Windows 原生作业](https://github.com/zhnt/loushang/actions/runs/34245326921)
虽成功，所用源码早于当前 Worker、Package Product 及 Hosting 迁移。
历史 Linux 重启首轮的准备与恢复失败，随后
[PR #660 的最终演练](https://github.com/zhnt/loushang/actions/runs/38066579686)
在 `72b3d527` 验证了两次 OS boot identity、同一 Store 和尝试、无效果结清、
Package GC 准备及幂等重开。该报告对应迁移前的实现。当前 P1 仍需在现行源码上
取得 Windows 原生会话、恢复和 GC，以及 Linux 注册后的真实重启证据。

主线 `6533fee6a` 的 Linux 原生 Worker 定向验收通过 4 项、零跳过。
既有路线覆盖注册后首个效果前的孤儿恢复、切换前混合历史与 V2 活跃历史的
重开结清，以及通过已安装 Product 实际打开 Hosted 首次会话。沿用原非 live
选择器，四项合计 260 秒。P1 的真实 OS 重启和 Windows 平台路径仍单列。

### LSP 会话语义视图

独立后续分支的 `37ee62256` 让普通和按需 LSP 会话共同使用 Harness LSP
Provider 的语义视图校验。共享 Provider 使用同一个语义 facet 标识发布该视图。
Coding 提供确切的 Capability requirement、原错误文案和原类型入口。共享校验仍
从同一个 generation lease 取值，关闭与失败重试沿用原 Session 和 Provider。

迁移前 34 项本地回归通过。两版的定向探针均取得同一个借用对象，并以相同错误
拒绝错误 requirement 和缺少 status/stop 的视图。构造签名、dataclass 字段、
类型 pickle 解析一致。Ruff、两文件 mypy 和 Capability Catalog 校验均通过。
迁移后同组 34 项通过，涵盖真实 LSP 查询、失效世代拒绝、历史恢复、按需激活及关闭失败重试。
[独立 Quality](https://github.com/zhnt/loushang/actions/runs/49145209511) 在
`aa1b6baf4` 通过，55 个作业成功，6 个按现有路由跳过。Linux、macOS 和
Windows 的原生 Resume 作业均通过。更改记录后的生产、测试、脚本及工作流树
与该次验收相同。

相对交付候选，Coding 减少 10 行，Harness 增加 18 行，全系统净增 8 行。
兼容入口复用原类声明，适配成本包含在 Coding 的净变化内。目录内 11,219 行，
目录外 640 行，共 11,859 行，已随 [PR #1016](https://github.com/zhnt/loushang/pull/1016)
合入主线 `444f4374f`。PR 的四个 Coding、四个 Harness 分片、三平台 Resume 和
四个真实语言服务器作业均通过，`quality-gate` 通过。
[PR 验收结果](https://github.com/zhnt/loushang/actions/runs/49176076306)

在以 `062f85d4a` 为基线的交付候选上，Harness 本地 Ruff、mypy 和非 live
全量用例通过，运行结果为 6,392 项通过、113 项跳过、3 项未选中。Coding
整批有 4,407 项通过、24 项跳过、82 项未选中，另有三项 Hosted 失败。
主线复现了模型恢复两个变体的原 60 秒时限，候选后续按原顺序运行时两项均通过。
工作区重绑定在整批及三项组合回归中，从恢复后的默认会话发送 `default-after`
时返回 `session_unavailable`。独立复跑以及带异常记录的同序复跑通过，
目前尚无原始异常证据。三项用例均在同一 LSP 源码的远端 Coding 分片中通过。

交付分支按原选中范围串行复跑，4,410 项通过、24 项跳过、82 项未选中。
两项模型恢复和工作区丢失后的原会话恢复、目录重绑定均在整批通过。
合并后的 `444f4374f` 另通过 19 项 P4 本地用例，覆盖根 SDK 签名和冷导入、
名义类型与 pickle 解析、普通与 Hosted Resume 规划配置绑定、旧设置和 Package V4
工作区及会话重开，以及 Resume 遇到存量存储切换时的拒绝。该组沿用现有非 live
选择器和测试运行目录。Linux 真实重启及 Windows 原生 Worker 的证据要求仍见 P1。

### LSP 取消结清与终端等待

合入 #1014 后，原 LSP 定向组合通过 39 项，Esc 变体在原 20 秒时限内
未显示结清。单独对照当次主线通过、候选失败。失败时 LSP 已转为 active，
输入也已收到 Esc 后的文本。共享 TUI 输入等待存在一个独立可复现的竞态。
任务在状态轮询后完成时，原等待集合可能漏掉该任务，且在清理渲染等待后
只检查原返回的集合。原实现用确定性输入回归复现超时。

`e4e16d62c` 在原共享等待集合中保留活动任务，并在退出等待时读取任务当前
完成状态。已到达的用户输入仍优先，既有渲染等待清理与 LSP 世代生命周期
继续沿用。修复分支的终端输入及 LSP 源用例通过 43 项。
两项改动的组合 `10a4929de` 通过 55 项，覆盖终端输入、原 LSP Esc 两个
参数及 Provider 接口。此修复不计 Coding 归属减量。

### Worker 查询与恢复的逐项证据

Linux 已安装 Worker 操作入口 `package_worker_native.main` 先由 Harness CLI
`NativeWorkerCandidateOperator` 准入，再延迟读取 Coding 的查询绑定。绑定由
`OrdinaryWorkerSessionPreparation.bind_operator_query` 使用同一准备对象的
Transcript 类型、POSIX 收据所有者和符号查询 Profile 构造。Harness Session 的
`SelectedWorkerOperatorQuery` 持有 Transcript、激活、监督及 C5 结清顺序，
实际收据读取复用 Package Product 所有者。普通 Session 图也使用同一个收据签发
操作。Coding 留存符号限制、显式 opt-in、工具名称、产品记录身份与绑定。现有调用
链未发现可退出的 Coding 查询运行体。

[Linux 定向 13](https://github.com/zhnt/loushang/actions/runs/49130403549/artifacts/16683196525)
的真实 CLI 跨进程重新打开 Product 并查询通过，用时 97.360 秒。该分片也执行
两个失败清理参数以及候选选择发生变更时的拒绝。
[Linux 定向 5](https://github.com/zhnt/loushang/actions/runs/49130403549/artifacts/16682818098)
单列通过已注册 Worker 崩溃前置效果恢复与两种 V2 活跃历史重新打开。
[Windows 定向 17](https://github.com/zhnt/loushang/actions/runs/49130403549/artifacts/16683137945)
的直接、Hosted 与宿主崩溃重新打开仍标记缺少原生 backend review 并跳过。
真实 Linux guest reboot 也仍需独立验证。本地对照 57 项通过，覆盖公开签名、
Worker Session 装配、只读查询工具、拒绝与资源结清。两项跨进程用例从本地组合
排除，其中完整 CLI 跨进程查询采用上面的远端实测。此次复核不计新增迁移行。

### 托管服务的旧 macOS 登记与连续性

`loushang-mux service start`、`lmux server start` 与 `lmux new` 都经同一个
`InstalledManagedLaunchProfile` 进行启动准入。Coding 提供旧服务标记和 job
命名，AppHost 的 `LegacyForegroundApplicationCutover` 负责查询旧作业和选择
旧应用目录。若旧作业仍登记，准入在创建启动代次前拒绝。子进程进入 AppHost 的
`_prepare_managed_local_child` 后，旧目录冲突、Mux 收据导入与原目录绑定由同一个
启动所有者处理。旧作业解除登记与已运行实例复用是不同阶段。保留原持久路径与
准入绑定，生产源码和归属行数均无变化。

Linux 上的非宿主运行时对照 5 项通过，包含首次启动、旧作业拒绝、状态冲突和连续性
恢复。另用真实 Linux AppHost 进程及模拟 Darwin 作业状态验证三条命令，`service`
与 `lmux new` 通过。`lmux server start` 两版都在模拟卸载后的启动首次返回
`local_operation_failed`，候选与 `db475e23f` 主线失败于同一个断言。该报告不覆盖
原生 macOS `launchd`。

`649d7658c` 让外部监督器的前台 Mux 和内部受管子进程共用原 Product
命令的延迟加载。在生产模块冷导入中验证两端接到同一对象，且未加载命令实现。
前台绑定仍交给 AppHost 已有的 Mux 发布、启动与关闭所有者，原模块入口保留。
前台及受管组合 57 项通过，前台真实重启用例在两版均等待端点至原时限，
随后进程收到 SIGTERM 并以 −15 退出。相关四份生产文件通过 mypy。
Coding 归属与兼容适配成本持平，AppHost 及系统生产 Python 各增 1 行。
[组合 Quality](https://github.com/zhnt/loushang/actions/runs/49128577066)
的 Linux 定向 2 发现故障注入未拦截相对导入，提前抵达 Bootstrap。
`6395f426e` 恢复旧的绝对后端导入，保留共享加载函数和完成前端点清理。
原故障节点独立通过，受管参数与导入组合共 19 项通过。源码归属不变。
[修复后 Quality](https://github.com/zhnt/loushang/actions/runs/49130403549)总检查通过。
55 个作业通过，包括原失败的 Linux 定向 2，另有 6 个作业跳过。后续
`831fb9276` 只更新审计与 Catalog 对照证据，`src`、`tests`、`scripts` 和
`.github` 与该次验证提交相同。本地整批在 `db58c9042` 启动，候选工作树的
进程 `3697586` 仍在运行，其输出尚无失败标记或最终结论。并行的其他工作树
出现的失败标记不计入该候选。该次整批尚不构成当前候选的本地通过证明。
先前修复的 Mux 观察者故障注入已在
[远端 Coding 分片](https://github.com/zhnt/loushang/actions/runs/49126998116)逐项执行并通过。

`bd2dc97fc` 让原受管子进程入口在 AppHost 托管继承端点后，直接绑定已有
Coding 本地 launch 和 managed 应用准备。Coding 保留安装 Profile、应用命令类
和旧 macOS 目录策略。AppHost 继续持有注册、输出捕获、连续性迁移及退出清理。
Coding 净减 5 行，AppHost 增 15 行，全系统生产 Python 净增 10 行，
兼容适配净增量为零。两份生产文件通过 mypy。旧版定向 26 项通过，候选组合
44 项通过。启动、准入、应用根边界与重试关闭的另一组 47 项通过。
真实模块入口的空参数和不合法参数都返回原错误文本与退出码 1。
两版真实服务用例均在等待连接记录时达到原 20 秒时限，启动、重连
和停止的端到端验收仍待现有远端路线复验。
[本轮 Quality](https://github.com/zhnt/loushang/actions/runs/49128060562)
已通过，三平台 Resume 报告均生成。Linux 定向 6 执行了受管端点身份、
未发布阶段、超时和取消结清。真实受管服务启动、重连和停止的逐项通过证据
来自此前的 `228cca2f5`，当前生产差异仍需从同一真实节点取得证据。
[相同候选的 macOS 定向报告](https://github.com/zhnt/loushang/actions/runs/49128060562/artifacts/16682911138)
中，入口、发布取消、恢复取消和强制退出四项全部通过。当前候选在 Linux 调度
macOS 专属 Resume 和原语用例时跳过 8 项。该记录不替代真实 macOS 路线。

`db58c9042` 让普通、Hosted 和 Resume 共用的 Catalog 启动直接取得已绑定的
Harness managed Plugin 启动所有者。Base 准备与 Capability 编译随同原租约和
临时工作区在同一入口装配，Coding 提供 Base 构造、准入和错误绑定。
迁移前 5 项通过，迁移后 13 项通过，覆盖围栏路线拒绝旧 Base、
LSP 准备失败关闭 Base、临时租约释放、Hosted 构造失败后重试关闭及 Resume。
两份生产文件通过 mypy。Coding 净减 2 行，Harness 净增 2 行，
全系统生产 Python 与兼容适配净变化均为零。
[本轮 Quality](https://github.com/zhnt/loushang/actions/runs/49127610408)使用现有路径。

`ab53475f4` 让已安装的 cutover 命令从 Harness CLI 直接绑定原 Package 审查、
采纳和重放所有者。Coding 保留已安装 Product bootstrap，移除私有操作工厂及
相关导入。参数和工作区准入沿用原路径，只读备份状态仍在加载 Product 前返回。
两版生产模块入口的帮助、缺失工作区及未初始化备份状态，退出码分别为 0、1、1，
标准输出及错误输出逐字节一致。两份生产文件通过 mypy。Coding 与全系统生产
Python 各净减 7 行，Harness 与兼容适配净增量为零。
本地旧版对照 8 项通过，1 项在重新打开普通 Session 时因 Arch 审批查询被拒绝。
候选 10 项通过，包括原失败参数及备份从原快照读取，Windows 原生用例按平台跳过。
两轮测试的单次差异仍需按远端结果复核，未将其记作审批行为修复。
[候选 Quality](https://github.com/zhnt/loushang/actions/runs/49126621933)的
Windows 定向 17、18 与 macOS 定向 0 已通过。Windows 定向 17 的报告记录 50 项
通过、10 项跳过，包含原生 CLI 拒绝未准入的旧状态、Windows 候选成功初始化
与两项 GC CLI 路线。原生 Worker 端到端崩溃和更新后 GC 仍跳过。
该轮 Coding 分片 0 的唯一失败为下文已修复的 Mux 测试注入点。

同一源码树共有 174 个 Coding Python 文件。排除导入和纯字符串表达式后，
函数体占 1,194 个去重物理行，全部删除的算术假设仍余 10,686 行归属。
目前已确认的函数体迁移无法独立达到 10,000 行。剩余复核需要追到模块级装配、
声明和外部合同。未设围栏的 macOS 普通启动、公开 SDK 参数及持久记录身份
分别有独立的验证要求。

`b27b8cee3` 让原 `loushang-mux` 入口由 AppHost 持有本地服务派发、
前台命令准备与 systemd 交接，并复用原服务控制和进程所有者。Coding 只提供
命令名、Product 命令类、服务控制与终端呈现绑定，退出前台准备函数、服务
partial 及仅供测试使用的进程别名。迁移前 20 项定向通过，迁移后 21 项通过，
含真实 Mux 服务在 stdin EOF 后由独立管理客户端列出、创建、拒绝关闭已附着
的空间、关闭及停止。Coding 净减 25 行，AppHost 净增 9 行，全系统生产
Python 净减 16 行，兼容适配增量为零。旧版同一子进程用例在等待服务就绪时触发原
35 秒时限。候选通过该用例，测试与超时配置未改动。Linux 定向用例另行
通过，覆盖服务注册后发送 systemd READY 通知、SIGTERM 结清和连接记录清除。
变更的两份生产文件通过仓库常用的 mypy 导入模式，生成的依赖文档检查通过。
[首轮候选 Quality](https://github.com/zhnt/loushang/actions/runs/49125470328)
的 Coding 分片 0 发现一项测试仍向已退出的私有别名注入启动失败。
`228cca2f5` 将注入点接到观察者实际调用的 AppHost 进程所有者，
保留原故障和资源结清断言。更新后的观察者及 Mux 命令组合 34 项通过。
[修复后 Quality](https://github.com/zhnt/loushang/actions/runs/49126998116)已启动。

`decadb64e` 让原 `loushang-hosted` 入口从 AppHost 参数准入直接创建原
`_InheritedStdioForeground`，并在同一个所有者执行 stdio 和结清。Coding
保留旧启动类型与解析入口以及延迟加载 Product attempt 的绑定，退出原私有命令工厂。
迁移前 17 项、迁移后 26 项定向通过，涵盖无副作用的 describe、显式发现、
无效激活先于 bootstrap 拒绝及缺失端口后的结清。Coding 净减 8 行，AppHost
净减 4 行，系统生产 Python 净减 12 行，兼容适配增量为零。

`6e8374aed` 让只读预览和围栏 Session 在现有 Package 组件一次绑定同一个
资源编译器组。Base、独立数据和 Base 扩充都使用已绑定的编译器。预览仍借用只读
租约，Session 仍保管能力准备、刷新与失败释放，两个路线保留各自的采集时钟和阶段顺序。
迁移前冻结预览与围栏 Session 共 7 项通过，迁移后 11 项通过，含准入拒绝后释放
只读租约，三份源码通过 mypy。两端退出重复传递编译器的调用参数，
Harness 及全系统生产 Python 各净减 4 行，Coding 归属没有变化。

`1d01e1231` 将来源策略的名义类型和精确值准入归入现有 Harness Catalog 收据
所有者。SDK/普通会话、委派、Hosted 恢复及收据绑定使用同一个检查。Coding
保留策略 ID、权限位、源信任和错误标签，收据归属与写入顺序保持。迁移前同路线
3 项通过，迁移后本地共 14 项通过，含预览及 Hosted 恢复。伪造只读策略允许本地
资源的启动入口回归另行通过，相关三份源码通过 mypy。
Coding 净减 8 行，Harness 净增 14 行，生产 Python 净增 6 行，兼容适配增量为零。

`d9c0fa7b8` 将 CLI 委派和嵌入运行时使用的 Profile ID 解析、类型和精确值校验
移入现有 Harness Session Bootstrap。Coding 保留只读 Profile、目录与工具策略及
构造字段验证。迁移前 9 项通过，迁移后同一委派路线与 Harness 启动组合共 22 项通过。
额外回归验证错误 ID、错误类型及权限扩大均被拒绝。`6cff09d8a` 为导出的绑定补齐
显式类型，三份相关生产文件通过 mypy。本批最终 Coding 净减 20 行，Harness 净增
30 行，兼容适配增量为零，全系统生产 Python 净增 10 行。

`0d85757f3` 将 CLI 来源信息、启动诊断及 Debug 报告共用的主包和关联模块
加载移入已有 Harness Runtime Provenance 组件。Coding 保留公开函数签名、报告
标签、模块配置及随附 Renderer 绑定。Python 仅在实际采集时按同一顺序加载这些模块。
迁移前 8 项通过，迁移后 17 项通过，涵盖原 CLI 文本、JSON、组件来源和诊断桥。
Coding 净减 8 行、Harness 净增 5 行、兼容适配增量 0 行、系统净减 3 行。

`c59a17fff` 退出只被测试使用的启动计时和宿主启动标识转口，以及无消费者的
服务准备、Plugin 检索辅助转口。测试从现有 Harness Session 所有者读取时钟与
宿主标识，保留公开 SDK 签名及并发导入验证。Coding 和生产 Python 各净减
9 行，Harness、目录外归属和兼容适配增量均为 0。存量持久记录的模块路由仍在。

`46cb97dc7` 让普通 CLI、Installed Hosted 新建/恢复，以及 SDK 的 cwd-bound
服务走同一个 Harness `create_standard_agent_bootstrap_services` 获取 Settings。
显式传入的 Settings 仍优先，目录和资源加载策略由 Coding 声明，原服务入口签名保留。
变更前 7 项代表用例通过。变更后 22 项定向回归通过，包含相同入口、Harness
服务构造及实际 Hosted Resume。Coding 增 3 行、Harness 增 4 行、兼容适配增 0 行，
退出两个调用方自行取得 Settings 的写法，生产 Python 净增 7 行。
[独立 Quality 49121642904](https://github.com/zhnt/loushang/actions/runs/49121642904)
已全绿。变更涉及的三份生产文件通过 mypy。

`55a0ce0c2` 将 Linux 和 Windows Worker 操作依赖的装配纳入现有
Harness CLI `NativeWorkerCandidateOperator`。两个已安装命令继续使用各自原入口，
由 Harness 先解析参数并准入平台及工作区，再装配查询、恢复和发布所需的原所有者。
`candidate-capture` 仍只走已有的来源目录，Linux `candidate-status` 仍使用只读租约。
Coding 退出两条入口中预先装配的动作表，保留 Product bootstrap、查询和错误类型的绑定。
本次 Coding 净变化为 0，Harness 及全系统生产 Python 净增 14 行，兼容适配净增 0 行。
本地两条入口的帮助及拒绝路径已验证三个 Product 和恢复模块保持未加载。
Windows CLI 在 Linux 可执行的 7 项回归通过，1 项原生用例跳过。
旧版和候选在两个实际命令的帮助、无效参数及工作区拒绝上，六组退出码及输出逐字节一致。
针对延迟装配的两项独立冷进程回归也已通过。首轮远端
[Quality 49119651951](https://github.com/zhnt/loushang/actions/runs/49119651951)
发现 Windows 快照套件还引用旧动作表，致多个作业在收集阶段失败。
`aa6a891fd` 将该套件接到现有 Harness 动作绑定，保留通过原 CLI 入口执行的断言。
本地已成功收集该套件 49 个节点，远端
[Quality 49120447691](https://github.com/zhnt/loushang/actions/runs/49120447691)
的 Linux 和 Windows 确定性渲染作业，以及
[Windows 定向平台作业 #17](https://github.com/zhnt/loushang/actions/runs/49120447691/job/151100645035)
均已通过。Windows ConPTY 首次等待 Session idle 达到原 30 秒时限，同一提交
单独复跑以原时限通过，Quality 总门槛随后通过。迁移前 Linux 对照通过 13 项，
跳过 1 项，两项失败发生在子进程已输出预期的修复和查询结果后等待退出期间。
迁移后本地组合通过 14 项、跳过 1 项，4 项触发原时限。两个 Linux 跨进程
节点的限时分别为 30 和 90 秒，与迁移前失败节点相同，这次未观测到超时前的
预期输出。两项 60 秒冷导入用例独立复跑通过。P1 继续按整条闭环验收。

`ed839815a` 将公开 `loushang-hosted-tui` 入口的命令构造交给现有
AppHost `run_foreground_terminal_entry`。AppHost 从参数准入、工作区解析和
描述模式接到原 `_ForegroundClientControl`，沿用同一个启动时限、子进程所有者
及退出清理。Coding 保留固定子进程入口和延迟加载的呈现配置，退出原私有
`_build_command` 执行体。与前一候选相比 Coding 减 10 行，AppHost 增 6 行，
系统生产 Python 净减 4 行。本地 G17 命令和架构定向验证通过 37 项，
两份生产文件的 mypy 和生成的依赖图检查均通过。另跑的两个真实子进程用例
分别触发原启动预算和 35 秒回收信号预算。本地共享虚拟环境中的隔离子进程
仍解析到主线安装，不能作为候选端到端安装验收。当前主线 `db475e23f`
同机复现回收信号超时，另一个真实子进程用例通过。候选[远端定向作业 2](https://github.com/zhnt/loushang/actions/runs/49115305527/job/151084307765)
逐项执行两例，分别用时 3.458、3.282 秒通过。本地已另行构建候选 Wheel，
核实隔离解释器从该安装读取 Loushang，并启动原两个节点的复验。
[整轮 Quality](https://github.com/zhnt/loushang/actions/runs/49115305527)已通过。
使用主线安装与候选 Wheel 的隔离解释器，从同一生产模块入口分别执行帮助、
描述、非终端拒绝和无效 Mux 名拒绝。两版退出码依次为 0、0、2、1，标准输出
和错误输出逐字节一致，四条命令均未在测试工作区生成状态。
补齐原虚拟环境的依赖路径后，两项本地候选 Wheel 复验分别用时 26.417、
27.225 秒通过。隔离子进程从候选 Wheel 加载生产代码，依赖复用本地虚拟环境，
原测试时限保持不变。

`049a7ece7` 让原 Harness CLI 执行 GC 参数、平台及工作区准入后再读取
已安装 Package 所有者，repair 在参数校验通过后读取原有客户端及版本。
真实模块入口的四项前后对照覆盖两条帮助、GC 无效工作区、repair 缺少操作 ID，
退出码、标准输出和错误输出逐字节一致。候选在四条命令中都通过阻止导入
`coding.package.product_runtime` 的探针。Coding 与 Harness 各增 3 行，
全系统净增 6 行，此项改善操作准入边界，单列为成本。
本地定向 7 项通过，包括原公开命令更新的 CAS 后交接故障、修复重放，
以及工作区替换拒绝和工厂失败释放。[组合候选 Quality](https://github.com/zhnt/loushang/actions/runs/49117018042)
与仓库原有本地变更检查均已启动。
组合 Quality 已通过，四个 Coding 分片均通过。分片 0 和 2 的逐项报告
确认工作区分别在打开 Package 前及打开后被替换时均被拒绝。四个变更的
生产文件也通过本地 mypy。公开 CLI 的交接故障与修复重放使用上文定向证据。

候选比主线少 112 行目录内代码和 20 行目录外归属。同期 Harness 减 1 行，
AppHost 增 3 行，Plugin 增 2 行，生产 Python 合计减 108 行，类型存根另增 4 行。
候选的源码、测试、脚本和工作流与通过独立 GitHub Quality 的 `cb2198220` 一致。

后续候选相对主线 Coding 目录减 180 行，Harness 减 12 行，AppHost 增 3 行，
Plugin 减 11 行，全仓生产 Python 净减 200 行，类型存根另增 4 行。
`cfae82ca0` 的终端 Plugin 读写直接绑定原管理客户端及共享终端执行器，移除
两个调用转接，6 项定向通过。这项调整物理行数及兼容成本均无变化。

`a9e6c4dc0` 把 Worker CLI 的 Product bootstrap 读取移到既有 Harness
操作入口完成参数解析及平台准入之后。Linux 和 Windows 命令与 cutover
共用一个 Coding 已安装配置读取点。Harness 继续持有来源捕获、只读查询、
操作租约与结清。基线与候选的两条帮助及拒绝输出逐字节一致。Linux 上通过
9 项定向回归及两条帮助冷启动用例，五文件 mypy 通过。原生 Windows 写入和
恢复待平台复验。本批 Coding 增 14 行、Harness 增 2 行、全仓生产 Python
净增 16 行，兼容适配增量为零，作为启动边界改善计入全系统成本。

`4abd40ff6` 的 `ResumeContinuationBinding` 直接使用原 Session 构造器，退出
一层转导出。Resume 构造、首输入与 Linux Product 架构共 20 项通过，Coding
净减 3 行。该生产与测试快照的[独立 Quality](https://github.com/zhnt/loushang/actions/runs/49108168038)
已启动。生产快照 `06c8b18b3` 的 Linux Worker CLI 两项跨进程回归已通过。
真实空暂存修复用时 246.238 秒，公开 Worker 安装、重开、查询、停用、移除重放
和物理回收用时 1,001.568 秒。未修改用例超时，测试运行目录已由原租约回收。

`06c8b18b3` 的 Embedded 与首输入扩展回归通过 60 项。`4abd40ff6` 的远端
Coding 分片中，Windows Worker 测试仍在原 CLI 模块替换已移除的 bootstrap
属性。`36b350a71` 将既有故障注入移至 Package 配置所有者。本地复验通过
8 项、跳过 1 项，源码归属无变化，原生 Windows 验收另列。
[修复后的 Quality](https://github.com/zhnt/loushang/actions/runs/49108859052) 的
四个 Coding 分片均通过。逐项 JUnit 证实原五个失败用例全部通过，Windows
原生执行用例依旧按运行平台选择器跳过。该轮绑定测试提交为 `36b350a71`。
整轮已成功结束，55 项作业通过、6 项按现有选择策略跳过。相对该快照，当前
生产差异只有 Hosted Session 直连的两个文件，另有下方同入口定向证据。

`4532f9917` 令 AppHost `HostedCandidateConstruction` 的 Coding 构造绑定直接
调用与 Resume 共用的 Session 构造器，删除一条 Coding 转导出。真实 Hosted
会话流式投递、历史移交和构造失败清理重试共 11 项通过。Coding 与全仓生产
Python 各净减 1 行，共享组件和兼容适配成本无变化。

`be644c1fc` 将 CLI 和 Goal 委派直接绑定同一个原会话运行时构造器。普通
CLI 装配、委派子会话复用、历史和关闭重试共 12 项通过，Coding 和全仓生产
Python 再各减 1 行。改动只退出一条转导出，原执行与清理责任继续由既有组件持有。

`9573099ea` 的[独立 Quality](https://github.com/zhnt/loushang/actions/runs/49109787031)
验证了 Hosted 直连及此前的生产修改，55 项作业通过、6 项按现有选择策略跳过。
`1cae292b8` 含随后 CLI 与 Goal 直连和主线 #1012 的模型推理偏好持久化修复。
相比最新主线净减 181 行 Coding 生产 Python，另减 33 行目录外产品归属。
[合入后 Quality](https://github.com/zhnt/loushang/actions/runs/49111142583)
与模型首启、Hosted 会话和 TUI 定向回归已启动。

首轮合入验证发现主线 #1012 从 HarnessTUI 直接导入 Foundation 推理类型，
同一架构断言已在 `a6b187c6a` 复现。修复 `c3c407711` 让 TUI 从
现有 Harness 模型偏好模块引用同一类型。原导入边界断言及三个推理用例通过，
并在合入修复后的[远端 HarnessTUI 作业](https://github.com/zhnt/loushang/actions/runs/49112051216/job/151074006040)通过。
同一轮候选 `80c6de370` 的[定向作业 2](https://github.com/zhnt/loushang/actions/runs/49112051216/job/151074006588)
原样运行两个 G14 Mux 和 Transcript 恢复节点，JUnit 分别记录 5.561、5.500 秒通过。
独立 Harness 分片 0 在安装 bubblewrap 前因 runner 的微软 APT 录得 403 退出，
该分片未生成测试报告。只复跑失败作业后，整轮 Quality 通过。

主线 [#1013](https://github.com/zhnt/loushang/pull/1013) 已将终端推理类型
导入改为从原 Harness 模型偏好模块取值。`4e855e416` 纳入主线的导出和
模型目录，与 `db475e23f` 在这两项生产实现上完全一致。相对最新主线，
候选 Coding 生产 Python 减 181 行、Harness 减 11 行、AppHost 增 3 行、
Plugin 减 11 行，全仓生产 Python 净减 200 行，类型存根另增 4 行。
[最新主线组合验收](https://github.com/zhnt/loushang/actions/runs/49113606950)
独立验证本次合入的生产和测试源码。
其中[定向作业 2](https://github.com/zhnt/loushang/actions/runs/49113606950/job/151078942226)
逐项确认原 G14 当前目录、用户目录的恢复用例分别在 5.860、5.756 秒通过。
同轮 HarnessTUI 与 Coding UI 作业通过。
整轮 Quality 已通过。相同生产和测试源码的本地模型与终端定向组合通过
14 项，两个 Hosted 模型路径达到原 60 秒端到端时限。它们在远端 Coding
分片 3 和 1 分别用时 4.979 和 5.616 秒通过，覆盖 managed 与 deferred
的模型选择持久化、恢复和输入拒绝。本地主线 `db475e23f` 用原节点和
60 秒预算复现两个超时，均发生在最后一次重开后等待已提交的执行结清时。
两项合计 183.27 秒包含测试启动及取消后的清理，八项独立模型启动和推理
设置的主线对照均通过。生产行为与测试超时配置未因这次对照更改。

早期主线 `508bee95c` 的 Coding 目录为 11,540 行 Python。目录外历史交付账为
772 行。扣除已经复核的 39 行共享 Channel 和 Work 结构以及 26 行
Session Runtime 共享交接净额、13 行 AppHost 启动结构、17 行 Worker
共享构造及 4 行 Package 修复客户端共同构造后，保守的 Coding 归属计量为
12,213 行，距 10,000 行还差 2,213 行。

### 当前候选的 Resume、Hosted 与 SDK 验收

生产源码 `422759697` 的 Linux 定向验收通过 26 项。Embedded 和 Hosted
均通过既有 Harness Resume 规划及继续执行的接口，前者持有当前 Root 审批，
后者由 AppHost 持有分离的历史来源及当前策略。该组覆盖计划与原 Header
绑定、发布与拒绝、预检取消、提交状态未知、清理债务及重试，同时验证真实
Hosted 消息的流式投递和持久化、构造失败后的关闭重试及 Goal 清理重试。
此结果对应本机 Linux 非 live 路线。

公开 SDK 的正向和负向静态检查在主线 `3558b9d6b` 与候选
`37bc8f2e8` 的相同用例中均达到原 120 秒时限，退出前没有类型诊断。
用相同 mypy 参数做独立诊断，主线和 `422759697` 的正向断言分别在
183.43 秒和 178.53 秒后通过。随后两边各自复用已预热的缓存，负向断言
返回相同的三个预期诊断。原测试时限继续适用，诊断补充了类型行为对照。

当时的验收候选目录内为 11,370 行，目录外保守计量为 653 行，总计 12,023 行。
与主线相比目录内净减 140 行，Harness 净减 1 行，AppHost 增 3 行，
Plugin 增 2 行，全系统生产 Python 净减 136 行，类型存根另增 4 行。
签名清单和上述定向用例覆盖部分 P2–P4，P1 原生结清及各平台完整验收
仍待汇总。

### 主线与阶段候选的组件清单

主线 `3558b9d6b` 与候选 `37bc8f2e8` 均以 Git 跟踪的生产 Python
文件统计物理行。依赖使用仓库导入图的模块粒度，纳入延迟和类型导入，
折叠至 Coding 的一级目录与根组件。表中入度和出度按 Coding 内部去重
有向边计算，排除组件内边。目录外归属单独核对。

| 组件 | 主线行数 | 候选行数 | 行数变化 | 主线入度/出度 | 候选入度/出度 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `composition` | 2,175 | 2,173 | -2 | 11/12 | 11/12 |
| `hosted` | 1,383 | 1,390 | +7 | 1/8 | 1/10 |
| `adapters` | 1,302 | 1,302 | +0 | 3/4 | 3/4 |
| `cli` | 1,234 | 1,195 | -39 | 2/16 | 2/16 |
| `ui` | 704 | 682 | -22 | 2/7 | 2/8 |
| `lsp` | 571 | 571 | +0 | 6/1 | 6/1 |
| `package` | 576 | 554 | -22 | 10/5 | 10/5 |
| `session` | 606 | 554 | -52 | 8/8 | 8/8 |
| `arch` | 443 | 443 | +0 | 3/1 | 3/1 |
| `resources` | 384 | 384 | +0 | 5/5 | 6/5 |
| `plugin_manager` | 292 | 285 | -7 | 2/4 | 2/4 |
| `resume` | 256 | 256 | +0 | 4/4 | 4/4 |
| `authoring` | 236 | 236 | +0 | 0/6 | 0/6 |
| 根组件 | 210 | 214 | +4 | 10/1 | 11/1 |
| `interaction` | 200 | 200 | +0 | 2/1 | 2/1 |
| `runtime` | 131 | 131 | +0 | 2/5 | 2/5 |
| `prompt` | 121 | 121 | +0 | 3/0 | 3/0 |
| `control` | 116 | 116 | +0 | 3/0 | 4/0 |
| `diagnostics` | 110 | 110 | +0 | 3/1 | 3/1 |
| `_compat` | 107 | 107 | +0 | 1/0 | 1/0 |
| `_plugins` | 74 | 74 | +0 | 1/2 | 1/2 |
| `domain` | 68 | 68 | +0 | 3/0 | 3/0 |
| `workspace` | 63 | 63 | +0 | 3/0 | 3/0 |
| `presentation` | 51 | 51 | +0 | 2/0 | 2/0 |
| `platform` | 50 | 50 | +0 | 0/0 | 0/0 |
| `compaction` | 47 | 47 | +0 | 1/0 | 1/0 |
| 合计 | 11,510 | 11,377 | -133 | 91/91 | 94/94 |

候选比主线少 133 行目录内生产源码，内部边由 91 增至 94。
Hosted 工作区目录直接读取 Coding 的设置和资源构造，退出间接调用启动服务的
路径。UI 的终端 Plugin 绑定直接读取 Coding 的产品 ID。Package 与 Session
的组件出入度维持主线数值，后续按实际执行体和已存在的接收组件选择迁移批次。

以 `36736324d` 复算，Coding 物理行数为 11,398，内部去重边仍为 94。
下表列出最大八个组件。外部出度按不同 `loushang` 顶层包计，同一包内的
多个目标折叠。当前静态图没有其它顶层包导入 Coding 子组件的边。

| 组件 | 物理行 | Coding 内入度/出度 | 外部入度/出度 |
| --- | ---: | ---: | ---: |
| composition | 2,173 | 11/12 | 0/4 |
| hosted | 1,390 | 1/10 | 0/10 |
| adapters | 1,300 | 3/4 | 0/6 |
| cli | 1,211 | 2/16 | 0/7 |
| ui | 682 | 2/8 | 0/6 |
| lsp | 571 | 6/1 | 0/1 |
| session | 568 | 8/8 | 0/4 |
| package | 554 | 10/5 | 0/1 |

冷 CLI 版本读取与完整 CLI 的版本展示均走 Foundation 的已安装版本解析与
同一 fallback。冷入口使用延迟读取以避免加载应用，完整入口走 Harness CLI
的版本绑定。两条终端分支共用同一屏幕工作区选择器和屏幕运行器，分别把冷启动
和已装配状态交给同一 HarnessTUI 执行体。该段剩余为入口和产品配置。

### 兼容导入与摘要的剩余产品职责

在 `90891bc6c` 的隔离进程里逐一先导入旧路径，再导入当前实现，22 条根模块身份
路由和 69 条历史来源路由均返回同一个模块对象。现行对象未使用旧 `__module__`
的两个历史路由也有存量消费者。分段历史探针直接用默认 `pickle.loads` 打开四个
原对象，opt-in 路径曾在真实旧样本里因删除路由而失败，`f29701242` 恢复后通过。
因此这两个路由的退役需要变更明确的存量契约。模块发现和身份恢复由现有
Harness `SdkModuleImports` 执行，Coding 只声明原名称表。

`coding.compaction` 共 47 物理行。普通 Session 为原 `TranscriptSummaryRuntime`
提供三个 Coding 摘要 Profile。标准模板和 schema 由 Harness Context 构造，摘要执行
由 Harness Transcript 持有。Coding 的剩余源码为产品提示词、Profile ID、装配及
已有导出。两处职责复核都计零生产减量。

### Fenced Catalog 选用与资源读取的职责

后续开发快照 `c05024c64` 相对交付候选 `7a63a1018`，Coding 减 60 行，
其中 composition 减 45 行、package 减 15 行。Harness、目录外归属和兼容
适配增量均为零，全仓生产 Python 减 60 行，测试净增 2 行。目录内 11,338 行，
归属 11,991 行，距目标还差 1,991 行。使用现有导入图按模块复算，Coding 内部
去重有向边仍为 94，其它 `loushang` 顶层包对 Coding 的静态入边为零。

Base 资源选用直接绑定原 `ProductBasePluginPolicy.bind_owners`，退役私有转口。
Plugin 预览的工作区替换用例在 Harness epoch 所有者注入故障，同时退出 Coding
的中间类型转口。各提交定向验证分别覆盖 Catalog 投影、Base 开关、预览拒绝
与 epoch 释放、CLI 冷启、Resume 配置、SDK 身份及 Base、LSP、Arch 共用租约。
最后一批定向通过 7 项，前置提交另有 49 项 Catalog、11 项预览、43 项启动与
架构、7 项 SDK 身份通过。已查的 TUI、RPC 和 CLI 仍分别使用各自公开入口和
工作区准入，实际读写走原 Plugin Management 与 Package 修复所有者。

候选 `3087e8274` 上，普通及 Hosted Session 的实时装配由 Harness Session
的 `SessionStartupCustody.prepare_fenced_catalog` 持有。Plugin 当前预览由
Harness Resource Catalog 的 `preview_fenced_product_resources` 持有。两者使用
同一 `FencedResourceCompilers` 和 `FencedSelectedResourceInputs` 捕获与编译
安装来源。Coding 提供 Base 与外部资源策略、产品错误和公开结果类型。

启用 Capability 时，Harness Package 的 `open_selected_resolution` 持有首次
快照。`SelectedProductPreparationScope` 在构造依赖和绑定后重新捕获，并对照
内容摘要、贡献索引、来源身份和信任证据。实时路径的重新捕获还在 Store 锁内
验证物理根和结清记录并读取成员。`ProductSelectedRevisionHandle.verify` 通过
`assert_selected_root_current` 复核选择、提交和结清引用，沿用已固定的成员字节。
两个操作的验证范围有差异，复用首份快照前需要对同一入口验证构造期间物理成员
被替换、结清撤销及失败后的关闭行为。这个机会属于 Harness Package 的共享
实现，本轮职责核对计零 Coding 减量。

#### Plugin 发现、预览和 Session 的 Catalog 读取边界

| 真实入口 | 共用所有者 | 该路线的失败语义 |
| --- | --- | --- |
| `loushang --discover-local-plugins` | Harness Plugin Management 读取已安装来源，Resource Loader 取得 Catalog 输入收据，Product Catalog 绑定投影 | 捕获到收据后，普通投影故障还能回退到受限的原生元数据。来源权限失败直接阻断。 |
| 当前 Plugin composition preview | Harness Plugin Management 打开原只读 epoch，Harness Catalog 投影已选来源 | 复核原有围栏、设置和所选来源，失败由原 epoch 所有者释放。 |
| SDK cwd-bound services 与实时 Session | Harness Session 使用原 Resource Loader 输入收据，再交给 Product Catalog 投影或原发布所有者 | 缺少或无效收据触发 Product 准入拒绝，按原 Session 回滚路径清理。 |

三条路线已使用同一收据读取和投影机制。发现需要在投影失败后保留原收据，
预览需保持两次围栏观察，实时启动使用原有 Loader 和发布过程。Coding 仍提供
Loader Profile、来源策略、已选资源编译和产品错误。合并这三段外层控制流程
会改变各自的失败语义，因此本次复核计零 Coding 减量。以 `32f542a75` 为源码切点，
本地发现、预览证据探针和 SDK cwd 服务组合 18 项通过，覆盖部分来源、
来源替换拒绝、预览 epoch 清理、准确收据的投影顺序和真实 SDK 会话。

### 目录外归属按生产路径对账

以 `8aafc0576` 为源码切点。目录内 11,398 行，目录外保守计量 653 行，
合计 12,051 行，距 10,000 行差 2,051 行。较基线少 47,416 行。
下表将历史接收净额和已核销项按职责汇总，便于按生产链路复核。
其中带混合职责的项目仍按保守净额计，实际系统源码减量按 Git 差异计算。

| 生产路径 | 目录外归属 | 剩余 Coding 职责 |
| --- | ---: | --- |
| Plugin 作者 CLI 与 SDK | 453 | 四个产品配方 354 行。命令注册、产品帮助及 SDK 导出 99 行。 |
| Plugin 命令 SDK | 65 | SDK/TUI actor、名义类型和工作区错误。 |
| Package 围栏 CLI、旧工作区接纳与重放 | 24 | 操作命名空间、预算、命令名称及具体布局。 |
| Package 修复与 Arch 私有数据 | 50 | Arch 策略、备份记录、产品错误及修复结果身份。 |
| Worker 候选、收据与查询 | 45 | 明确选用、Coding Base 准入、符号查询产品约束。 |
| Hosted 入口 | 2 | Linux 原生 Writer 条件及其导入。 |
| Resume 首输入 | 14 | Coding Attempt、Admission 和输入记录的接收端类型。 |
| 合计 | **653** | |

生产快照 `3087e8274` 仍沿用这 653 行，目录内为 11,398 行，归属共
12,051 行，距 10,000 行差 2,051 行，较固定基线少 47,416 行。
CLI Runtime、AppHost Canary 与 Multiagent 的原函数签名恢复和主线一致，
仍由各自的 Harness 函数执行。恢复三个调用边界相对 `c6bfd56d6` 增 34 行，
对应 41 项 CLI 和 Multiagent 定向用例通过。此前 `b022eb823` 的 CLI 冷入口、
Plugin 发现及预览围栏等 54 项定向用例也已通过。

P3 的 Hosted Repository Goal 用例发现私有 `_view` 转口删除后仍有一个
生产导入。`3087e8274` 让 `RepositoryProfile` 直接把原 `CodingGoalView`
绑定到 `HarnessWork` 的 `project_goal_view`，延续同一投影、状态与拒绝判定。
这项修复相对签名恢复快照增 1 行。本批相对 `3558b9d6b` 的生产 Python
净变化为 Coding −112、Harness −1、AppHost +3、Plugin +2，系统净减
108 行。类型存根另增 4 行。

`3087e8274` 的 Linux 非 live P3 复验中，35 项 Hosted Repository Goal 用例
全部通过，覆盖真实会话的验证和审核、取消、分离后的权限复核、清理失败重试和
结清。另一个工作区用例在候选和 `3558b9d6b` 主线均触发同一 15 秒时限，
堆栈均停在恢复默认会话后等待 `default-after` 执行结清。两边均已通过当次的
目录缺失识别及原项目会话恢复，目录重绑定之后的断言未执行。保留该 P3 缺项。

在相同生产源码上，用仓库外的临时阶段计时探针对原测试再做一次对照，
保留原 15 秒时限。默认会话恢复时，主线计划读取 0.007 秒、激活 14.375 秒，
开始执行已发布输入后被测试超时取消。候选计划读取 0.013 秒、激活 8.613 秒，
同一输入的执行与结清完成，包含目录恢复与重绑定的整个用例通过（67.99 秒）。
单次耗时受并行负载影响。证据证明候选能完成该路径，以及失败时主要时间花在
激活阶段；稳定性和完整 P3 验收仍待复核。五个改动模块的定向 mypy 通过。

`d69b338d2` 的正式本地 Coding 回归在同一个重绑定用例出现失败标记。按本次
原选择器和 `--collect-only` 核对顺序，失败标记对应第 2,175 个用例，最终堆栈
以整批汇总为准。候选 `cb2198220` 的[远端 Coding 分片 2/4](https://github.com/zhnt/loushang/actions/runs/49095849915/job/151022683368)
在同一生产与测试源码上执行该用例，JUnit 记录 8.242 秒通过。

较早交付快照 `1887d9e7a` 的 Harness pytest 通过 6,395 项、跳过 113 项。
本地运行提交 `09d2b6a12` 的 Git 树与该快照完全一致。测试显示完成后，
受管运行器仍在原工作区的隔离目录内执行回收，进程文件描述符表明操作位于
该次测试自己的 `.gc-*` 目录。最终候选在该快照之后改过 Coding 消费方、
Harness CLI 绑定和架构用例，仍以自身对 `3558b9d6b` 的正式检查验收。

#### 当前候选的 P1–P4 验收范围

较新候选 `f6a20d236` 的 P1 操作员对照 12 项通过、1 项按平台跳过。
验证范围包括过期 Desired 和 opt-in 证据、未设围栏拒绝、查询后释放临时 Runtime。
[更早的合并候选 Quality](https://github.com/zhnt/loushang/actions/runs/49126998116)
中，Linux 定向 13 的已安装 Worker 重开和结清用例通过，Linux 定向 6 的受管服务
启动、重连和停止通过。Windows 定向 17 的普通直接及 Hosted 崩溃重开、宿主崩溃
与更新后回收仍要求 Windows backend review，全部跳过。
暂停配置继续生效，Windows 原生闭环与原注册后重启仍是缺项。
[Windows 逐项报告](https://github.com/zhnt/loushang/actions/runs/49126998116/artifacts/16682355300)
还将首次直接和 Hosted Worker 会话、停用围栏、正常退休、原生退出清理、
选中依赖闭包及更新后 GC 标为跳过。正式完成 P1 需要这些节点实际通过。

同一 `f6a20d236` 的 P4 第一轮通过 SDK 导出、固定公开签名、真实 SDK
Session 与冷入口测试。默认应用的 Worker 冷导入隔离节点达到原 60 秒时限，
未执行最后的模块断言。候选单项复测与主线同配置对照均达到同一 60 秒时限，
没有改动时限或选择器。
候选归属为 11,873 行，较主线减少 310 行。目录内净减 277 行，
Harness 增 57 行，AppHost 增 30 行，Plugin 减 11 行，全系统生产 Python
净减 201 行。同一 Git 树的 174 个 Coding Python 文件，含 3,089 行
导入、1,190 行函数体语句和 742 行签名。统计通过 AST 按物理行去重，函数体
排除导入、签名和纯字符串表达式。即使算术上扣除整组函数体，仍有 10,683 行归属。
Composition、Hosted、Adapters、CLI 四组共 5,933 行，其中函数体语句
分别为 137、111、156 和 188 行。余量须沿公开签名、产品 Profile、
模块级装配和目录外职责继续复核，不能按目录总量承诺下沉。

最新候选的 P2、P3 组合 25 项通过。从真实 Session 入口验证 Catalog 交付和
Base 回滚、Resume 首输入只调用原生传输一次、Hosted Goal 并发准入及清理重试。
[同一生产树的 Linux 定向 6](https://github.com/zhnt/loushang/actions/runs/49128577066)
实跑受管子进程启动、连接发布、重连和停止，用时 2.800 秒。
同一候选的 Coding 分片 1 实跑独立前台服务两次启动，验证工作区注册、同一命名 Mux 跨重启复用和关闭，用时 5.294 秒通过。保留本地两版的连接发布超时对照。


| 波次 | 已取得的证据 | 尚待验收 |
| --- | --- | --- |
| P1 Worker | `682f613cd` 的 Linux 停用、更新及 Hosted 各一项通过。`e3406088c` 的 Linux 公开会话复验覆盖查询、两种启动身份下的崩溃结清、历史和 GC，按原时限通过。 | Windows 原生会话、恢复和 GC，及实际注册后主机重启。现有暂停配置不变。 |
| P2 Session | `422759697` 的 51 项计划及 Embedded Resume 用例通过，同快照有 26 项 Embedded 与 Hosted 的失败清理、恢复和结清对照。 | 正式候选整批及仍受支持的原生平台启动、Plugin 刷新和 Program 入口组合。 |
| P3 Hosted | `3087e8274` 的 35 项 Repository Goal 通过。生产源码相同的候选另完成目录丢失后恢复和重绑定。 | 整批 AppHost、AppService 和原有平台路线。工作区单项首次超时及主线对照保留。 |
| P4 入口与存量 | CLI 管理及签名的两组定向共 95 项通过。Package 探针 54 项通过，4 项旧 Wheel 快照断言与主线一致失败。当前公开构建 Wheel 字节一致。 | 当前 PR 的完整检查、旧入口最终归属和 10,000 行目标。冻结 SDK 类型用例的原时限失败仍另列。 |

`e3406088c` 至 `6d8a03d25` 的生产 Python 差异限于 Coding 的 Goal、CLI、
Multiagent 和 Harness CLI AppHost 绑定。Linux 原生证据仍按其精确提交与场景引用。

`cb2198220` 的[独立 GitHub Quality](https://github.com/zhnt/loushang/actions/runs/49095849915)
通过 54 项，六个流程按现有选择策略跳过。四个 Coding 测试分片共通过 4,405 项，
跳过 24 项。Linux AppHost 通过 2,771 项，跳过 21 项，三平台原生 Resume 均通过。
Windows 两个定向平台作业通过 68 项。逐项核对 `targeted-17.xml`，其 10 个跳过项
均要求原生 Windows backend review，涵盖公共 Session Worker 查询、Hosted 首次
运行、停用、直接与 Hosted 崩溃恢复、正常结清、主机崩溃恢复、依赖闭包及 GC。
Windows AppHost 的 G8、G9、G10 与 G13 已另行通过。真实重启钻演在此快照跳过，
项目原 [PR #660 的隔离 VM 证据](plugin/plugin-worker-registered-recovery.md#isolated-host-reboot-drill)
继续按原提交引用。本候选的正式本地回归仍需独立核对。

冻结批次 `09d2b6a12` 与 `1887d9e7a` 的 Git 树一致。其本地整批已结束，
AppHost 通过 3,262 项、跳过 23 项，唯一失败为 G17 双作用域 Picker。整批
堆栈确认该失败也触发等待助手记录的 30 秒内层时限。
当前 `e2ece71b1` 与主线 `3558b9d6b` 在本机分别单独运行同一测试，使用相同
选择器与原时限，均在提交恢复输入后等待助手记录的 30 秒内层时限失败。两次
pytest 用时分别为 60.97 秒和 63.31 秒。`cb2198220` 的 GitHub Quality 定向
集成作业 #9 在同一生产与测试源码上运行该节点，逐项 JUnit 记录为 4.781 秒通过。
本地与远端结果独立保留，产品、用例和时限均未因这次对照改动。

#### Package 命令与存量 Wheel 对照

当前 CLI 的安装、更新和卸载从 `run_agent_cli_entry` 预检进入
`FencedPackageCliRoutes.run_selected`，由 Harness 持有围栏、来源捕获、打开、
关闭和结果输出。`coding.package.product_runtime` 提供原 Session 类型、已安装
来源目录、Settings 路径和协议版本，Worker 提供查询准入及回执记录绑定。
已检查的安装与删除路径没有第二个 Coding 执行体可退出。

候选 `d69b338d2` 的两个既有 Package 探针文件共 54 项通过，覆盖公开对象、
原记录和存量来源重开，另有 4 项 Arch/LSP 旧 Wheel 字节断言失败。主线
`3558b9d6b` 在相同配置复现全部四项。另在各自进程调用原公开构建入口，
主线和候选重新生成的 Base、Arch、LSP 三种 Wheel 分别具有相同的长度和
SHA-256。解包比较时，两份历史夹具和当前 Arch/LSP Wheel 的成员列表一致，
只有各自的 `definition.py` 和由它导出的 `RECORD` 字节不同。主线与候选的
声明源码均与已合并的 `a00725e91` 一致。两份夹具分别记录了更早的不同声明
内容，保留为旧来源打开和回放的输入。历史字节断言继续单列为既有失败。

#### 未设围栏的 Session 与旧格式退役边界

当前 `FreshProductBootstrap.select_session_workspace` 会调用
`prepare_session_workspace`。未设置围栏时，现行平台策略禁止原生 B 或者
检测到旧配置与状态，均会返回 `LegacyProductWorkspace`。在 macOS，
`native_product_session_blocked` 对当前 POSIX 路径恒为真。因此即使是新工作区，
也可能沿 `SessionStartupCustody.prepare_legacy_catalog` 完成普通启动。

`coding.composition.bootstrap` 向该路径提供原始 Base、Catalog 和 Capability
策略。`base_plugin.py` 的 251 行中，旧 Base 名义类型、准备错误和委托入口
仍有实际消费者。相同模块的 `_BASE_PLUGIN`、注册策略及 Store 计划绑定还服务
于已设围栏的 Base、外部资源与正常 Session。整包移动会保留这些产品成本。
未来要退出旧执行链，须先让仍受支持的未设围栏会话有等价入口，并分别验收旧
配置是否仍按已约定范围接纳、现存会话恢复、拒绝和关闭重试。单独退休旧格式
无法消除 macOS 的普通启动依赖。

同一生产快照按 Git 文件与 AST 行段重新计量。Coding 目录内 11,398 行中，
导入语句占 3,193 行，去除导入及纯字符串表达式后的函数体语句占 1,224 行，
另有 754 行函数签名。最大的四个组件为 composition、hosted、adapters 和 CLI，
其函数体语句分别为 148、115、156 和 193 行。即使把 1,224 行全数从归属账扣除，
也还有 10,827 行。该算术用于说明函数体迁移单独无法完成目标。实际可退役范围需
按生产消费者审查，涵盖模块级装配、能力声明和跨包产品绑定，并保留公开契约。

删除 `_view` 后续接入修正落地后，以主线为基线比较改变的生产模块。对 24 个
模块消失的 80 个顶层名称，逐个扫描生产源码中的显式绝对与相对导入，未再找到
指向已删除名称的 `from ... import ...`。此静态检查不覆盖动态属性查找和序列化。

#### Plugin 作者配方的目录边界

后续开发提交 `e9db8d92c` 删除了 Plugin 私有 Worker 配方中无消费者的文件名转发。
公开 SDK 的构建和写入及 Developer CLI 仍由同一个 Harness
`prepare_worker_candidate_wheel` 计算文件名、核对平台标签、生成制品，再经原
`AuthoredWheel.write` 独占写入。作者 SDK 和 Linux、Windows Worker 制品定向共
31 项通过，涵盖制品重现和拒绝替换。该提交减少 Plugin 目录及 Coding 归属各
13 行，Harness 和兼容代码无增量。与前续调用绑定清理合计，候选目录内
11,333 行、目录外保守计量 640 行，共 11,973 行，比固定基线少 47,494 行，
距 10,000 行还差 1,973 行。

在 `5c8898aff` 的源码上，以独立 Python 进程的导入拦截器拒绝
`loushang.coding` 及其全部子模块。通用 Plugin SDK 仍能编译一项 Skill 声明，
Coding Prompt 作者 SDK 仍能生成 Wheel，`loushang-plugin --help` 仍列出
Coding Worker 子命令。探针直接调用现有公开 SDK 和 CLI `main`，覆盖冷导入、
通用编译与一个 Coding 配方。完整 CLI、四个配方及跨平台行为仍由各自的回归覆盖。

四个配方共 354 行。当前 Plugin 根 SDK 会直接导入其中三个，开发者 CLI
装配时会加载全部四个。Skill、Prompt、Theme 配方使用 Plugin SDK 的
`compile_resource_artifacts` 完成制品编译，而 Coding 默认 Arch 和 LSP
插件也使用该公开 SDK。若直接搬文件并从 Plugin 重新导入，通用 SDK 的
冷入口会新增 `Plugin → Coding`，与当前 `Coding → Plugin` 形成双向依赖。
配方归位的验收条件包括保留通用 SDK 的独立加载、Coding 专用命令与公开签名，
以及原制品字节、拒绝和写入失败行为。保持 Harness 的既有作者执行体和
唯一 Wheel 写入路径。仅变更目录位置计零归属减量。

`8aafc0576` 的普通终端仍经
[工作区分派](../../../../src/loushang/harness/cli/plugin_management.py)
选择当前 Session。对应
[产品绑定](../../../../src/loushang/coding/ui/product_binding.py)
仅为现有执行器提供 Client 和产品 ID。
退出的命令转发由 `1d0ce58d3` 引入，位于 `868f05cf3` 的
65 行原借记之外。按此计量不重复扣减 653 行。实际 Python 变化为
Coding 增 8 行、Harness 减 22 行、全系统减 14 行。

### 10,000 行历史目标下的剩余差额

`b4962ba23` 以原导入图的 module/all 口径计算，Coding 有 94 条去重的内部
有向边。下表按同一个生产树复核当前几个候选组件。函数体统计排除导入、签名和
纯字符串语句，其中包含产品策略和呈现，不能直接计作可迁移行数。

| 组件 | 物理行 | 内部入度 / 出度 | 函数体语句占行 | 生产链复核范围 |
| --- | ---: | ---: | ---: | --- |
| composition | 2,122 | 11 / 12 | 148 | 普通、Hosted、Resume 共享启动绑定，及未设围栏时的 Base 装配 |
| hosted | 1,384 | 1 / 10 | 115 | Catalog、前台、受管、恢复及应用关闭，执行所有者在 AppHost |
| adapters | 1,300 | 3 / 4 | 156 | Calculator、Repository、交互 Goal 的任务和证据策略，生命周期在 HarnessWork |
| cli | 1,198 | 2 / 16 | 191 | 入口与产品路由绑定，Package CLI 的准入和执行在 Harness |
| package | 556 | 10 / 5 | 29 | Worker 查询准入和收据类型、已安装 Package 源及公开客户端绑定 |
| plugin_manager | 285 | 2 / 4 | 27 | 预览、支持和修复提示的产品绑定，共享执行由 Harness 持有 |

这一口径下先检查普通、Hosted 和 Resume 是否能共同退出一组启动装配。
未设围栏的 macOS 启动和存量会话恢复仍需保持同一正式入口。Package 与
Plugin Manager 的整个组件规模不作为这一批减量估计。

当前 SDK 直接创建、Hosted 可写创建和 Resume 候选已汇入同一个
`PackageStartupProfile.construct_session`，然后由 `SessionStartupCustody`
接管 Catalog、Plugin 及失败释放。SDK 在调用前通过 `construct_direct`
取得 Package 工厂，Hosted 通过 AppHost 的候选构造取得工厂，Resume 先核对
规划、原 Writer 和效果所有者。三处调用前步骤的准入条件各有生产用途。
这一轮复核未发现第三个公共 Session 构造实现。继续核对的范围是共享启动
Profile 里可退出的重复字段和回调。

早期组合 `1cae292b8` 的 285 项本地模型、Hosted、协议和终端组合回归已结束，
281 项通过、1 项跳过、3 项超时。两项 Hosted 模型超时已在当前主线复现。
另一项是在等待后台标题启动的原 5 秒限时触发，主线单独执行两个参数均通过。
当前组合的远端 Coding 分片 3 逐项执行两个标题参数，分别用时 1.399 和
1.391 秒通过。当前组合的本地单独对照正在执行。

后续候选 `cfae82ca0` 的 174 个生产 Python 文件有 11,330 行。其中去除导入、
函数签名和纯字符串后的函数体语句仍为 1,224 行，导入 3,131 行，函数签名 754 行。
即使把全部函数体语句从现行归属账扣除，仍有 10,746 行。这个算式说明剩余差额
至少涉及模块级装配、产品与兼容声明及目录外账，函数体中有效产品行为仍须保留。
按本地架构方法 `0f9bd3f` 复核具体责任和契约边界后，当前选项为：

| 操作 | 接收方及依据 | 对目标的可验证贡献 |
| --- | --- | --- |
| Plugin 作者产品配方归位 | Harness Plugin Authoring 已持有编译、核验及写入，Coding 可提供配方。通用 Plugin SDK 的冷导入和既有作者入口决定配方装配位置。 | 目录迁移计零减量。旧转接删除按实际物理行计算。 |
| 收敛普通、Hosted 和 Resume 的会话绑定 | Session Startup、AppHost 的候选构造及 Harness Resume 已分别持有准入、发布及失败释放。Coding 仍提供配置、公开签名和记录身份。 | 按可退出的绑定与重复声明计算。较大的 legacy/Base 分支须先验证 macOS 新工作区与恢复的等价替代入口。 |
| 复核目录外的混合账 | 保留产品策略、错误和公开身份，按实际调用对象区分共有执行与 Coding 输入。 | 对共享代码只能修正归属。即使假设整笔 640 行均退出归属，目录内仍超目标 1,330 行。 |

当前没有实证表明删除某个共享实现即可补齐 1,970 行差额。继续按生产调用链逐段
验证可交付的合并，并将可能影响既有公开入口或原生平台的退役范围单列。

`6a6d6d3eb` 的 Linux 定向复核共通过 7 项。既有用例使用 Darwin 选择条件验证
旧工作区、保留设置及损坏围栏的拒绝，并执行 Linux 新工作区的原生 B 初始化、
中断后的重试及 Hosted 读取旧设置。实际入口从 `select_session_workspace` 进入
Harness Package 的 `prepare_session_workspace`；未设围栏时，非 Linux POSIX 的
平台条件先于旧数据探测命中。随后仍可进入 Harness Session 的
`prepare_legacy_catalog`，由原所有者持有 Base、Plugin、兼容对账及清理。
因此即使退役旧工作区格式，现有 macOS 启动仍需要这条执行路径或完整替代。
这批没有改变平台准入或格式，也没有取得原生 macOS B 路线证据，计零迁移行。

以候选 `7749943aa` 为快照。Git 中 Coding 的 174 个生产 Python 文件共
11,475 物理行。目录外历史账经下文核销后为 651 行，候选在 Plugin 作者配方
净增 2 行，合计 653 行。归属为 12,128 行，距目标差 2,128 行。
相对 `3558b9d6b`，Coding 净减 35 行，Harness 增 15 行，AppHost 增 3 行，
Plugin 增 2 行，生产 Python 合计净减 15 行。类型声明另外增加 4 行。

按同样的 AST 口径，目录内有 3,254 行导入和 1,228 行函数体语句
（排除纯字符串表达式和导入）。与 `3558b9d6b` 相比，函数体语句数相同。
即使算术上减去全部函数体语句，仍有 10,912 行归属。这个算式只说明函数体
清理不足以满足目标，其中也包含必须保留的产品行为。

| 调用链 | 当前接收方 | 仍在 Coding 的主要成本 |
| --- | --- | --- |
| CLI 普通、管理和屏幕启动 | Harness `run_agent_cli_entry` 和 `AgentCliApplicationBinding` 执行预检、独立路由、会话生命周期和交付 | CLI 的 `run_cli` 有 85 行语句，绑定 Product 路由、兼容的 runner 默认参数及显示策略 |
| SDK 和 Hosted 会话创建、发布与恢复 | Harness `construct_ordinary_agent_session` 和 AppHost `HostedCandidateConstruction` 保有 Writer、候选发布和失败清理；Resume 与原 Session Runtime 协同 | SDK 的明确公开签名，产品设置、资源计划、历史类型和 Callable 绑定 |
| Plugin 工作区预览与支持状态 | AppHost 保有工作区准入；Harness Plugin Management 保有围栏、证据读取与投影；模型预览使用 Harness ModelCatalog | Product 专属计划、读边界和诊断。单独检查的模型预览接管累计需要多 4 行生产源码 |
| Worker 选用、收据核验、恢复与结清 | Harness Package 和 Session 保有原生收据、查询、持久状态及收尾 | 编码查询契约、公开错误、默认配置与工具文案。Package 子组件剩 557 行，函数体语句 28 行 |
| Hosted Goal、固定 Method 和普通会话 | AppHost 和 HarnessWork 持有发布、控制、执行、关闭与恢复 | Goal、Method 和 Repository 的产品 Profile、提示、授权范围与证据策略 |

下一轮先验证实际调用方能否直连现有组件并删除整组绑定和导入。在每条链上
核对公开签名、历史导入和失败动作，再估算净减量。若差额需要退役已证明仍被
支持的 SDK 或持久格式，先列出具体契约及每个选项的成本，原验收阈值待裁决。

### Hosted Goal、固定 Method 和普通会话

| 生产路径 | 现有执行与资源所有者 | 仍由 Coding 提供 |
| --- | --- | --- |
| Calculator / Repository Goal 应用 → Scoped Session → 提交、查询、推进和关闭 | AppHost `_InstalledForegroundPreparation.open_scoped_goal` 核对作用域并发布应用；`_ForegroundSessionResolver` 持有原租约和一次性 Session 准入；`_HostedScopedGoalExecution` 持有应用调用与结清；HarnessWork `_GoalSessionAssembly` 与 `_SessionGoalLifetime` 持有 Work 装配、持久状态及关闭 | 任务、预算、Profile、工具政策、提示词、Repository 审核输入及可见步骤 |
| 固定 Method 应用 → Scoped Session → 提交、查询、取消和关闭 | 同一 AppHost 应用和租约路径；`_HostedFixedMethodExecution` 绑定原 HarnessWork Runtime，并持有调用状态；AppHost 执行适配器负责失败时释放已取得的执行权及关闭重试 | 固定 Method 选择、Coding Method 领域 Profile、公开类型及默认提交上限 |
| 普通 Hosted → 交互 Goal → 附着、推进、重开和结清 | AppHost 交互命令通过原 Hosted Session 的 Goal 附着对象选用所有者；HarnessWork `_InteractiveGoalLifetime` 持有 Work 和恢复状态 | Coding 任务输入、Method 选择、工具与验证 Profile |

三条路径都从原有所有者执行业务链。剩余 Hosted 代码还提供产品输入和
兼容类型。先前的 Goal 装配实验 `48209cdd5` 增加了 16 行，未退出原 AppHost
发布路径，已回退。当前也没有证据支持把 Hosted 与 adapters 的目录总量
计作可迁出规模。以原测试分别核对应用创建、作用域拒绝、取消、关闭失败重试
及重开后的日志读取，生产链证据按具体行为登记。

在候选 `ab1ae0d08` 对 P3 复验了六项 Linux 非 live 用例。真实
AppHost 应用从原 Session 执行并查询固定 Method。Method 与 Repository Goal
遇到清理失败后，原执行所有者保留 Work，重试关闭期间没有再次执行业务。
两个 Continuity 取消场景分别验证原消费放弃只执行一次，以及关闭句柄前等待
取消后的清理完成。结果覆盖上述调用链的局部故障，平台和完整 P3 验收继续独立核对。

### 当前启动与原生 Worker 验收

在主线 `f58b83e96` 复验四项 Linux 原生 Worker 用例。注册后、首个外部
效果前的独立进程崩溃重开通过，切换前混合历史与 V2 活跃历史的两项恢复通过。
公开会话用例完成切换后查询，在随后同次启动的崩溃探针中超时。子进程已报告
`runtime-prepared`，未在原 90 秒内报告首轮工具结果。较早的本机
`28330357c` 回归在运行时准备完成前触发同一时限，远端该版本的用例通过。
当前复验未能证明两次超时同因。Windows 原生缺项见
[当前 Worker 处置](c07-worker-current-dispositions.md#当前主线的-p1-原生验收)。

启动清理候选 `f47c8533d` 的四项实际 Coding Session 复验通过。Catalog
投影发布失败保留原目录及资源视图，准入拒绝释放候选权限。Deferred LSP 在
退出前或退出后发生失败时，两条用例均验证父 Graph 保持打开，第二次关闭
重试同一候选并依次释放子、父资源。四项分别验证刷新和关闭。
另在同一源码树 `af6075776` 用一次性探针将两个故障串入同一实际会话，
退出前和退出后的两种 LSP 故障均通过。探针确认刷新失败后保留原 Catalog
快照、版本与存活的 LSP 候选，第一次关闭失败保留父 Graph，第二次关闭
重试原候选并按顺序释放。探针使用原测试夹具和隔离目录，运行后移除。
证据限于 Linux 非 live 会话及注入的发布、关闭故障，未扩充 CI 路线。

### 启动清理候选的公开入口对照

主线 `3e2035b57` 和同一生产树的候选 `f16a6d8c9` 分别从独立 Python
进程加载公开 SDK。48 个根导出及 6 个根入口参数列表一致。对受影响的 Hosted
CLI、Hosted Catalog、Resume Continuation 和 Plugin Support Status 另核对 15 个
公开名称的模块与对象身份，以及可调用项的参数种类、顺序、注解、默认值和返回
注解。默认绑定按函数名和参数值比较，所有结果一致。该对照验证本批入口形状，
存量行为和冷入口仍以各自的运行时回归为证。

### 当前目录内的可迁移规模

以 `a4529685f` 的 11,561 行为快照。对 Git 中的 Python 源文件按
AST 统计函数和方法的语句行，同一文件内按物理行去重，排除纯字符串表达式。
签名计从函数定义到首条语句之前，扣除已计入语句的行。此统计用于寻找操作体。
类和模块级声明仍计入物理总量，也需要按实际职责核对。

| 组件 | 物理行 | 函数体语句 | 函数签名 |
| --- | ---: | ---: | ---: |
| composition | 2,203 | 158 | 188 |
| hosted | 1,400 | 140 | 73 |
| adapters | 1,302 | 168 | 52 |
| cli | 1,231 | 243 | 93 |
| ui | 704 | 163 | 81 |
| session | 606 | 117 | 64 |
| package | 579 | 29 | 10 |
| 其余目录及根组件 | 3,536 | 344 | 197 |
| 合计 | 11,561 | 1,362 | 758 |

最大的函数体是 `coding.cli.application.run_cli`，有 86 行语句。它组装
CLI 入口和运行器，实际 preflight、路由、运行和 IO 生命周期由
`harness.cli.agent_host.run_agent_cli_entry` 与现有 Application 执行。
需要和 CLI 选用、Plugin 预览及 Session 启动一起验证同一个
composition 决定，避免为装配声明再加一层通用接口。

普通 Hosted 候选的可写 Session 由 AppHost 的
`HostedCandidateConstruction` 执行，Coding 工厂将已准入的输入交给普通
`create_agent_session`。首次 Resume 则由 AppHost 的
`_HostedDeferredSession.activate` 与 Harness 的
`_ApplicationAgentRuntime` 各持有自己的宿主状态，两者使用同一个
`ResumeContinuationBinding` 准备并发布。产品层提供不同的入口绑定，
同一 Writer、Plugin effect 和首输入写入机制已有共享所有者。

函数体 1,362 行包含产品提示词、准入、CLI 装配和 UI 呈现。即使把它们
全部视为候选，仍覆盖不了当前 2,294 行差额。后续验收需要一并核对模块级
声明、公开签名和目录外产品成本，列明可退役的绑定及其消费者证据。
上表不计作迁移减量，也不作为产品保留成本的下限。

### 目录外 772 行的历史账

下表按[执行记录](coding-responsibility-convergence-progress.md)复算历次记入的
增量。历次接收成本曾整批保守计入，所以该值仍用于交付统计。当前行段、
实际调用和职责须逐个核销；历史增量不能直接作为仍存源码的数量。

| 记账来源 | 已计行数 | 对应生产路径或合同 |
| --- | ---: | --- |
| `08ddd4d90` 交付记录沿用金额 | 456 | Plugin 作者 SDK 与 CLI 的产品入口及四个作者配方，见下表 |
| `868f05cf3` | 65 | RPC 和 TUI 的 Plugin 命令客户端，含 Coding 错误及 SDK 身份 |
| `4d6932bb9`、`2ec847836`、`94deb0079` | 25 | 带围栏的 CLI 安装、更新、卸载和旧工作区接纳、回放 |
| `6d871cf31`、`0e8c84df2` | 66 | CLI、RPC、TUI 修复及 POSIX、Windows 私有数据备份和恢复 |
| `853927a94`、`30d017b41`、`9cfa73eee`、`fc741f754` | 69 | Worker Provider、Transcript 发现、候选准入、查询授权和工具注册 |
| `7bd597c84`、`f2b40c0c1` | 54 | AppHost Continuity 启动、HarnessWork Session Work、Channel 运行 |
| `e566663d8` | 40 | Harness Session Runtime 的 Resume 首输入交接 |
| `1253b55ae`、`8c5e51363` | −3 | Plugin 中 Coding Wheel 作者入口的重复路径和分派退出 |
| 历史交付账合计 | **772** | 保留历次交付记录 |
| 现行归属调整 | **−39** | `f2b40c0c1` 的 Channel 21 行与 HarnessWork 18 行均是共用入口结构 |
| Resume 归属调整 | **−26** | `e566663d8` 的 40 行净额中，保留 14 行明确引用 Coding 格式的接收端成本 |
| Hosted 启动归属调整 | **−13** | 保守保留 Linux 原生 Writer 条件及其导入 |
| Worker 归属调整 | **−17** | 原 Transcript 类型绑定 8 行、原 Session 查询工具的通用构造净增 9 行。 |
| Package 修复归属调整 | **−4** | 原共享修复客户端净增 4 行，原 Coding 记录身份与产品绑定另计。 |
| 原主线快照目录外保守计量 | **673** | `508bee95c` 的交付口径 |
| Plugin 作者账复核 | **−2** | 补记 `1253b55ae` 在三个产品行段的实际净减，见下节 |
| Worker Provider 归属复核 | **−2** | `853927a94` 的共享 Session 构造净额，见 Worker 收据一节 |
| Package CLI 路由复核 | **−1** | `94deb0079` 引入的 `open_management` 产品绑定已在 `f8d9ea1d8` 删除 |
| Worker 收据授权复核 | **−5** | `9cfa73eee` 中直接复用既有 Package 收据和 Base 核验契约的五行，见下节 |
| Arch 私有数据客户端复核 | **−12** | POSIX 和 Windows 现有 Package 客户端的应用打开与源目录注入，见下节 |
| 本轮目录外保守计量 | **651** | 其余混合来源保留原借记，待核对剩余产品成本 |

### Plugin 作者入口的期初余额

[所有者图](current-owner-map.md#author-wheel-publication-and-coding-attribution-inside-the-public-plugin-sdk)在
`36045e3f4` 记入已定位的四个作者配方 487 行、混合 CLI 78 行和 SDK
26 行。到 `f319a875a`，配方从 487 行减到 352 行，混合 CLI 的八行
替换和 SDK 的共同导出没有净变化。`08ddd4d90` 的交付实现
`ef1bee7f8` 与 `f319a875a` 的 Plugin 源码一致。因此账本期初 456 行
由 352 行配方和 104 行混合文件中的产品部分构成。

| 源码位置 | 期初 `ef1bee7f8` | 主线 `f98c19bdf` | 职责 |
| --- | ---: | ---: | --- |
| Plugin `_coding_data_scaffold.py` | 63 | 58 | Skill、Prompt、Theme 源模板和 Coding 作者命令 |
| Plugin `_coding_data_skill_wheel.py` | 136 | 136 | 三种资源的产品配置和公开构建、写入入口 |
| Plugin `_coding_data_wheel_validation.py` | 46 | 48 | 不激活 Wheel 的校验预算、资源种类和安装命令 |
| Plugin `_coding_local_worker_wheel.py` | 107 | 107 | Worker 平台、标签、查询 ABI 和公开作者函数 |
| Plugin `__main__.py` 的产品部分 | 78 | 76 | Coding 专用子命令、帮助、参数默认及 Harness 作者绑定 |
| Plugin `__init__.py` 的产品部分 | 26 | 26 | Coding 作者类型和函数的公开导入与导出 |
| 合计 | **456** | **451** | 源码变化按原归属边界归集 |

四个配方按完整 Git 文件逐行计数。混合 CLI 与 SDK 沿用所有者图记录的
行数边界，分别在对应提交核对 Coding 子命令的变动以及 SDK 文件未变。
配方和 CLI 共少 5 行。以 `ef1bee7f8` 和 `d02b48081` 按原边界对照，
`1253b55ae` 在 scaffold 去掉 5 行，在校验配方加入 2 行，在 CLI 净加 1 行，
合计净减 2 行。三处均在 Coding 作者职责内。
`8c5e51363` 从 CLI 净减的 3 行已经登记。保留原 772 行历史交付账供追溯，
现行 Plugin 作者归属由 453 调整为 451 行，目录外总估算由 673 调整为
671 行。调整 2 行只修正归属账，当前批次的生产源码减量另计。

Worker 作者 CLI 和 SDK 都由既有 Harness 作者流程编译并发布制品。
`8a1bedcd1` 将 CLI 平台默认标签归进现有 Coding 作者配方。
Windows 严格标签校验取同一标签值，Linux 继续按原范围验收显式标签。
此项移除 CLI 中独立维护的默认标签表，Plugin 生产 Python 和归属合计均零净变化。

作者 SDK 和 CLI 的通用源读取、编译、核验、独占写入及结果报告已经走
Harness 的 Plugin Authoring。现存源码中的默认路径、预算、产品身份、
提示内容和公开入口继续按 Coding 归属核对。这次定位历史余额不产生迁移减量。
## CLI Worker 选用与 Plugin 设置路径组合候选

普通 CLI 让 Harness CLI 从同一规范装配计划读取 Worker 准入需要的 ID，
并将原计划交给运行时。退出把计划临时转成字符串再写回的流程和仅供旧测试
使用的 ID 查询转口。原 Package 与 Session 仍分别持有 Worker 准入及运行时
构造。定向覆盖了显式 standard 覆盖、推断到 Arch 时拒绝及 Worker 查询。

CLI 单独提交 `a795e80c2` 的 9 项定向回归、定向 lint 和类型检查通过，
[独立 Quality](https://github.com/zhnt/loushang/actions/runs/48997418021) 通过。
与下一节的 Settings 候选合批后，相对 `c17e762ce` 的 Coding 净减 6 行、
Harness 净减 9 行、全仓生产 Python 净减 15 行，兼容代码零增量。
目录外沿用 772 行口径，组合候选归属 12,327 行。两个独立候选的
检查证据按原范围保留，组合回归另记。

组合候选 `28330357c` 的 Ubuntu Worker 定向报告共 49 项通过，无跳过。
公开 Session 的已安装 Worker 路线耗时 99.187 秒，覆盖查询、独立进程崩溃
以及同次与前次启动的重开和结清。公开停用、更新围栏和 Hosted 首次会话也通过。
本机同一提交在独立子进程创建 Session 后、准备模型运行时完成前触发了原 90 秒
时限。两次执行均保留原测试阈值。Windows 完整原生路线继续单列。
[Ubuntu Worker JUnit](https://github.com/zhnt/loushang/actions/runs/49001439660/artifacts/16628960314)

## 工作区设置路径共用

从主线 `212102d28` 对照，普通 CLI、SDK 与 Hosted 仍使用
`SettingsManager.for_workspace` 打开 Product 设置。Plugin 预览的有界读取和
Package Product 的旧工作区准入读取同一对实时默认路径，继续由各自的 Harness
组件维护来源证据、校验顺序及失败处理。目录外归属沿用 772 行口径。

主线和候选在相同的 Linux 定向组各通过 146 项、跳过 5 项。另一个定向用例
在主线复现预览漏读当前设置路径，在候选验证预览与普通启动的全局、项目设置及
覆盖顺序一致。Ruff、定向 mypy 和生成依赖检查通过。Coding 减 5 行，Harness
减 3 行，全仓生产 Python 减 8 行，兼容代码零增量。候选归属 12,328 行，
内部去重有向边 91 条。完整平台与 P1–P4 验收仍在进行。

同一生产和测试源码的候选 `3b2c87239` 通过 Linux 原生公开 Worker 会话
用例，耗时 875.40 秒。覆盖已安装 Worker 的显式选用、只读查询、崩溃重开、
保留证明和资源结清。使用原用例及超时阈值。

[独立 Quality](https://github.com/zhnt/loushang/actions/runs/48993504956)
通过。Windows 两份定向 JUnit 共 68 项通过、10 项跳过。完整 Worker 路线的
17 项中，9 项已在定向报告通过，6 项因原生 Worker 环境准入条件跳过，2 项
未收集。未验收项是直接和 Hosted 公开 Worker 选用、两种崩溃重开、停用围栏、
正常退出 C5 清理、C5 记录丢失拒绝，以及 Hosted 普通 Session 进入新 Product。
Windows AppHost 报告没有补齐这 8 项。四组完整执行入口保留在
`scripts/ci/windows_worker_session_cases.py`，其工作流仍处于暂停状态。

补验可在独立验证分支复用已注册的手动 Quality 入口。只执行原 Windows Worker
Session 的 direct、recovery_hosted、recovery_direct、lifecycle 四组及原报告
校验，共 17 项。平台为 windows-2022，四组并行，单组原上限 45 分钟。历史
[原生 Worker 单作业](https://github.com/zhnt/loushang/actions/runs/37520786728)
耗时约 63 分钟。GitHub 手动触发要求工作流在默认分支已有注册，独立分支可复用
Quality 的相同路径。执行前须取得本批授权，验收后删除专用验证分支。

### Hosted 启动和 Channel / Work 的 54 行

在 `c17e762ce` 对照原提交差异、现行源码和实际调用者。历史记账使用
接收端净增，现存行数使用 Git blame 追踪原提交的行。两列回答的问题不同。

| 历史来源 | 记入行数 | 现存原提交行 | 当前职责 |
| --- | ---: | ---: | --- |
| `7bd597c84` AppHost 启动 | 15 | 34 | `_InstalledContinuityLaunch` 负责普通与托管目录选择、会话发现、租约请求构造。原生 Writer 仍只在 Linux 启用。Coding 在 `hosted/bootstrap.py` 提供具体目录类型、Profile、请求和 Attempt 构造器。后续 `46dedc87b` 让普通目录直接来自前台配置，删除重复配置端口。 |
| `f2b40c0c1` HarnessWork | 18 | 18 | `create_agent_session_work_runtime` 与 Coding 固定 Profile 的绑定汇入同一个 Work 构造操作，复用现有后端时校验配置，创建时绑定事件投影。公开关键字入口与固定 Profile 的产品绑定都有调用者。 |
| `f2b40c0c1` Channel | 21 | 21 | 公开 Channel 入口与 Coding 的固定 Profile 绑定汇入同一个活动会话操作。Channel 选择活动 Session、复用或打开 Work、运行事件协议并在结束时关闭端口。 |

从 `coding/cli/application.py` 的 Channel runner 及 Prompt / Work 入口，
可直接追到 `coding/adapters/harnesswork.py` 的两个固定 Profile 绑定。
实际运行由 [Channel](../../../../src/loushang/channel/adapters/harnesswork.py)
和 [HarnessWork](../../../../src/loushang/harnesswork/integrations/agent_session.py)
执行。后两项的 39 行是产品中立的共享调用结构。Hosted 的 15 行历史净额
同时含通用启动接缝和原生平台条件，仍需按实际当前语句拆账。
在 `ee887476d` 复核 `f2b40c0c1` 的两个新增行段和现行入口。
两个公开入口和 Coding 固定 Profile 绑定直接调用同一共享操作，
增量行段只接收调用方提供的 Profile 和操作端口。Coding 的产品输入仍由
`coding/adapters/harnesswork.py` 提供，目录内继续全额计入。
因此从当前目录外归属扣除 39 行，保留原 772 行历史账作为对照。
这一调整只消除重复归属，物理源码零变化。

在 `704887e13` 复核 Hosted 部分。原接收端的 36 条新增行中，34 条声明
AppHost 启动的类型、目录工厂和请求入参，并最终进入同一个
`_InstalledContinuityLaunch.from_foreground`。原接收端删除的 21 行全数
抵扣这 34 行，得到 13 行共享净额。新增的 Linux Writer 条件及
`sys` 导入共 2 行仍保守计入产品归属。当前 Coding 提供具体目录、产品
Profile 和 Attempt 构造器，目录内继续全额计入。现行普通目录工厂来自
已有 foreground 配置，托管路由调用现有 `prepare_launch_catalog`。
本次核销只调整归属，保留原 15 行历史净额供对照。

### SDK 工作区审计与 Plugin 状态路径入口

候选 `cb427ab8e` 退出 Coding 测试专用的 cwd 审计转发。原来通过该转发
检查的工作区匹配与错配场景，现在由公开 `create_agent_session_result`
读取 Harness Session 构造时生成的审计和诊断。工作区身份仍由原审计验证。
另外退出无消费者的 Plugin 状态路径别名。原序列化使用的私有名称仍解析至
Harness Approval 的同一函数，并已核对 pickle 往返。

Coding 与生产 Python 均净减 12 行，共享实现与兼容适配零增量，测试增 6 行。
旧审计两项、SDK 结果三项及 Resume 和 Plugin 父账本十四项定向测试通过。
候选相对 `3e2035b57` 的 Coding 归属为 12,201 行，含目录外 673 行。
仅计本独立候选的差异，启动清理批次另记。

### Worker 收据、查询准入和工具的 69 行

在 `aae41473b` 对照提交差异、Git blame 和现行调用。历史净增包含已被
后续修改替换的行。现存原提交行的计数也包括空行、类型注解和产品契约。

| 来源 | 历史净增 | 现存原提交行 | 当前职责 |
| --- | ---: | ---: | --- |
| `853927a94` | 2 | 5 | `WorkerSessionInputPreparation.for_coding_symbol_query` 将同一收据类型交给 Provider 输入核验，实际图登记与释放仍走 Session。 |
| `30d017b41` | 8 | 6 | `WorkerReceiptPreparation.bind` 使用同一 Transcript 类型建立两套原生收据读取器；发现、记录核验和读取归 Package 所有者。 |
| `9cfa73eee` | 50 | 51 | `bind_coding_worker_query_authorities` 同时创建候选和查询授权绑定。公共机制核对确切收据；其中的 Coding Base 标识、领域错误和查询绑定仍属于产品。 |
| `fc741f754` | 9 | 16 | `WorkerSymbolQueryToolExecution` 统一持有工具标识、查询 Profile、已绑定 Session 和调用入口。Coding 提供工具文本、查询 Profile 及启用策略。 |

生产入口由
[Coding Worker 绑定](../../../../src/loushang/coding/package/product_worker_session_composition.py)
进入 [Session 准备](../../../../src/loushang/harness/session/_worker_provider.py)，
读取 [Package 收据和授权](../../../../src/loushang/harness/package_product/_worker_product_authority.py)，
随后由 [Session 查询工具](../../../../src/loushang/harness/session/agent_product.py)
在已绑定的会话上执行。该链仍需保留现有的查询权限、准确的产品错误以及 Native
恢复验收。以 `a6edf959c` 核对原交付的两个完整构造改动和现行调用：

- `30d017b41` 新增的 8 行全部在 `bind_worker_transcript_discovery`，
  只把传入的 Transcript 类型交给同一个发现类。现行 POSIX 与 Windows 收据
  路线均经 `WorkerReceiptPreparation.bind` 使用该构造器。
  Coding 传入具体 `SessionManager` 的绑定仍按目录内源码计入，原有发现类的
  Coding 错误映射也未从历史借记中扣除。
- `fc741f754` 在原 `WorkerSymbolQueryToolExecution` 内把类级绑定改为
  构造输入，净增 9 行。Session 由同一工具接管会话绑定和查询执行。
  工具名称、描述和查询 Profile 仍由 Coding 提供，继续按目录内源码计入。

扣除上述 17 行共享接收成本后，Worker 这组仍保守计入 52 行。准入与查询
授权构造中的混合成本继续保留。Git 生产源码和系统物理行数无变化。

在 `3558b9d6b` 对照 `853927a94` 的接收端差异及当前 Session 生产调用。
该提交在 `_worker_provider.py` 增 8 行、删 6 行。8 行将原本由调用方传入的
Provider 类型改为由 Session 从收据所有者、授权类型和候选读取器构造。6 行是原
类型入参和已退役的身份转设。现行 `for_coding_symbol_query` 仍由 Session 调用
`bind_coding_worker_provider_host`，使用同一候选读取器准备 Provider 和会话装配。
后续 `dfdf7dcc9` 让这一步从现有 Package 授权构造取得读取器。
Coding 的 Base、查询 Profile 和具体收据所有者仍在产品调用点计入，接收端绑定
内部的错误和指纹命名也仍保留。此处只核销 `853927a94` 的共享构造净额 2 行，
`9cfa73eee` 的 50 行混合成本继续保守归 Coding。
连同上文独立核销的 Plugin 作者账 2 行，目录外保守估算从 673 调整为 669 行。
两个核销均为归属调整，候选的实际生产源码变化另计。

在 `eeb6e18d0` 用 Git blame 复核 `9cfa73eee` 的 50 行净额。原提交的
五行仍直接用于 Package 的内部核验契约：Base 事实字段、激活收据字段、
Base 类型槽及候选准入和查询授权各自的收据所有者类型槽。
[Coding 装配](../../../../src/loushang/coding/package/product_worker_session_composition.py)
把具体 Base、查询 Profile 和收据所有者类型交给
[Session 准备](../../../../src/loushang/harness/session/_worker_provider.py)，后者一次构造
候选与查询授权。两条路径分别由
[Package 授权](../../../../src/loushang/harness/package_product/_worker_product_authority.py)
按同一已绑定的所有者类型核验。五行只保存已有的输入和类型约束，产品调用点
继续承担具体类型的归属。原提交唯一删除行是 `dataclasses` 导入替换，已随净额
计入。剩余 45 行保留原借记，包含产品 ID、错误、查询 Profile 和具体载荷类型。
这次只调整归属，未改变收据接受条件、运行时路径或生产物理行数。

### Resume 首输入交接的 40 行

`e566663d8` 在 Harness Session Runtime 新增 65 行、删除 25 行，接收端
净增 40 行曾整批计入 Coding。到 `0248e15c6`，Git blame 仍可追溯 64 行
到该提交，其中导入 13、清理异常类型槽 1、延迟加载及交付构造 10、入口签名
与说明 24、操作体 16。现行完整操作还包括后续提交和已有的生命周期逻辑。

| 调用段 | 现行所有者与职责 |
| --- | --- |
| Embedded 准备与交付 | [Harness Agent Runtime](../../../../src/loushang/harness/session/agent_product_runtime.py) 从原历史视图复核候选，在 Session 生命周期槽持有已准备会话，失败时交给原候选清理所有者。消费或取消要求原 Runtime 身份，首输入只能在发布后由对应会话执行。 |
| 首输入的持久事实与 Hosted 调用 | [Resume Continuation](../../../../src/loushang/harness/session/_resume_continuation.py) 协调 Writer、持久输入、候选恢复与结清。Hosted 从 [产品绑定](../../../../src/loushang/coding/hosted/resume.py) 取得同一 Continuation，由 AppHost 落到自己的交付槽。 |
| 产品输入 | [Coding Runtime](../../../../src/loushang/coding/runtime/agent_session_runtime.py) 提供延迟加载、原交付结果类型和清理错误；[Coding Continuation 配置](../../../../src/loushang/coding/resume/continuation.py) 绑定实际 Writer、计划、批准及产品选用。 |

在 `7ea5cdcdb` 复核原始差异及现行调用。按原借记基准，65 行接收端新增
行中，明确引用 Coding 格式的有 14 行。两个具体记录类型的导入占 6 行，
入口的 attempt、admission、epoch settlement 与 input lookup 注解占 7 行，
内部 admission 回调注解占 1 行。这 14 行继续归 Coding，仍由现有 Runtime
按原类型验收与交付。其余 51 行是通用参数、候选交接、清理和发布。
原接收端删除的 25 行全数抵扣这 51 行，得到可确认的通用净额 26 行。
这项调整只修正当前归属账，保留原 40 行借记作为历史对照，生产源码零变化。

### Plugin 命令、Package 接纳与私有数据的 156 行

以 `27870851b` 为快照。历史借记按原交付账保留，存续行使用
`git blame` 追踪原提交，包含导入、注解、文档和空行。后续改写的同一职责
另按当前调用链识别。

| 历史来源 | 已计行数 | 原提交存续行 | 当前归属 |
| --- | ---: | ---: | --- |
| `868f05cf3` 命令 SDK | 65 | 64 | 产品部分是 SDK 名义类型、错误、SDK/TUI actor 和历史模块身份。共享命令客户端负责固定工作区、打开围栏所有者并执行命令。 |
| `4d6932bb9`、`2ec847836`、`94deb0079` 接纳和围栏 CLI | 25 | 28 | 3 行导入原中断回放绑定，9 行为精确 Package bootstrap 类型及导入，16 行是 CLI 路由绑定及导入。产品提供命令名称、操作命名空间、移除预算及历史布局；现有 Package owner 持有接纳、重放和新装操作。 |
| `6d871cf31` 修复 | 32 | 30 | 14 行仍在共享 `FencedPackageRepairClient` 所在的应用 Runtime，16 行仍在 Coding Package 状态绑定中。共享客户端持有修复操作，产品指定错误、结果类型、源输入预算和已安装 bootstrap。 |
| `0e8c84df2` 私有数据 | 34 | 57 | 2 行 CLI 分派、35 行 POSIX SDK、20 行 Windows SDK。产品部分包括 Arch 类型、策略版本、错误及状态布局。共享底层负责固定原工作区、备份读取、恢复计划及应用；两条原生平台路线各使用现有实现。 |

[RPC](../../../../src/loushang/coding/plugin_manager/read_sdk.py) 和
[TUI](../../../../src/loushang/coding/ui/product_binding.py) 汇入同一个
[Plugin 命令绑定](../../../../src/loushang/harness/cli/_coding_plugin_management.py)。
安装、更新和移除由 [CLI application](../../../../src/loushang/coding/cli/application.py)
选用同一个 [Package CLI 路由](../../../../src/loushang/harness/cli/package_lifecycle.py)。
显式接纳与中断后重放都取自
[同一回放绑定](../../../../src/loushang/harness/package_product/_coding_legacy_source_consumption.py)。
修复 CLI、RPC、TUI 及原生备份的客户端，从
[同一已安装 Package bootstrap](../../../../src/loushang/harness/package_product/_coding_product_state.py)
取得布局、版本和打开操作。

历史合计 156 行混有产品绑定、共享机制和已改写的语句。重算归属时，
按上述入口区分执行和产品契约，并与当前 POSIX、Windows 路线验收对应。
按原变更细分 `6d871cf31` 的 32 行净额。原
[共享修复客户端](../../../../src/loushang/harness/package_product/_application_runtime.py)
把原子类接入点改为显式传入布局、版本读取及打开函数，新增 14 行、删去 10 行，
共享净额为 4 行。该客户端仍负责先固定工作区、打开后复核、执行修复及关闭原应用，
CLI、RPC 和 TUI 经同一入口调用。另有 7 行删除来自该文件的旧记录身份设置及
专用导入，留在产品兼容账抵扣。Coding 侧修复类型、源读取上限和已安装
[Package 绑定](../../../../src/loushang/harness/package_product/_coding_product_state.py)
继续按产品归属计量。于是该历史项的保守归属为 35 − 7 = 28 行，
本组合计为 152 行。其他混合历史项沿用原借记，生产源码无变化。

在 `3558b9d6b` 复查安装、更新与卸载的同一生产路径。`94deb0079`
在 `_coding_plugin_management.py` 新增的 16 行中有一行将
`CodingFencedProductManagementApplication` 单独传给 `FencedPackageCliRoutes`。
`f8d9ea1d8` 删除了这行。现行安装与更新共用 `run_fenced_package_wheel_action`，
卸载通过 `run_fenced_package_removals`，均从原 `WorkspacePluginManagementCli`
的 `bind_fenced_owner` 取得同一个应用持有者。此处补扣已删除的 1 行产品绑定，
保留产品命令名、移除预算和操作命名空间；同一改动在通用路由内部删除的参数
和协议不计入本次归属修正。该组归属余 151 行，目录外账由 669 降至 668。

### Arch 私有数据客户端的应用打开与源目录注入

在 `1887d9e7a` 复核 `0e8c84df2` 的 34 行历史净额。两条平台入口从
[同一个已安装 Package bootstrap](../../../../src/loushang/harness/package_product/_coding_product_state.py)
取得已选定的布局和应用打开操作。POSIX 使用原 `open_installed_application`，
Windows 使用原 `open_application` 及 `source_catalogs`。客户端均通过已有
`open_workspace_product_client` 固定目录身份，之后由原私有数据托管机制对
读、写、验证及恢复操作执行围栏检查并管理应用所有权。

| 平台 | 从历史净额核销 | 仍在使用的接收端代码 |
| --- | ---: | --- |
| [POSIX](../../../../src/loushang/harness/package_product/_coding_posix_private_sdk.py) | 7 | `_application_opener` 字段 1 行，`_open_application` 委托 2 行，`open_application` 入参 1 行及构造闭包 3 行 |
| [Windows](../../../../src/loushang/harness/package_product/_coding_windows_private_sdk.py) | 5 | `_source_catalogs` 与 `_open_application` 字段 2 行，两个注入入参 2 行及构造交接 1 行 |

以上行由 Git blame 定位到原交付。每一行仅传递已选定的共享 Package 组件，
Arch 安装键、策略版本、错误、记录类型及调用点的具体 Product 配置继续
计入产品成本。其余 22 行保留原净额口径，包括该提交原有的删除抵扣，未
把完整 SDK 类或备份动作整体核销。生产源码、公开入口和运行时路径无变化。
同一组合候选的目录外保守计量由 665 行调整为 653 行，Coding 目录内
11,456 行，合计 12,109 行，距 10,000 行差 2,109 行。此项只修正归属。

## 当前候选的总量与后续选择

主线 `3f80ba762` 已合并 #987，Coding 归属 12,361 行。后续候选
`8a018c716` 从 Session 装配计划读取 Capability 默认挂载模式，普通启动、
历史 Resume 和 LSP 的 status/doctor 继续由 Harness 读取 Settings 覆盖。
原 Coding 默认值表和装载解析退出。旧导入路径保留薄转发及函数身份，延迟读取计划。
同一前后探针核对了缺省、有效覆盖、非法覆盖、未知能力及三个装配计划指纹，
输出一致。Plugin CLI 的过期配置拒绝同时归原预览操作负责，沿用原诊断和退出码。

本批 Coding 减 26 行，Harness 净增 13 行，生产 Python 净减 13 行。
按既有目录外归属口径，候选归属 12,335 行，距 10,000 行差 2,335 行。
Linux 原生 Worker 的混合历史与已激活 v2 历史两项重开回归均通过。
同一生产源码上的 Linux 原生 `test_explicit_worker_public_coding_session_reaches_installed_product`
也已通过（1 项，973.52 秒），从已安装 Worker 的公共 Session 选用、查询及持久化
走到独立崩溃重开、保留证明和资源结清。旧的代表性 90 秒失败在本次没有出现，
用例及原超时阈值原样执行。Windows 原生链路仍按现有平台证据单列。

`d271157fc` 的 [GitHub Quality](https://github.com/zhnt/loushang/actions/runs/48965907786)
通过。查验两个 Windows Targeted Platform 作业的实际选择器，覆盖 Windows 安装
记录、pre-B 快照以及 Continuity，共 68 项通过、10 项跳过。这组结果不能覆盖
[完整原生 Worker Session 路线](../../../../scripts/ci/windows_worker_session_cases.py)
要求的公共 Session 查询、Hosted 与直接 Session 崩溃重开、停用和结清。
这些用例由现有 Windows Shell workflow 执行，其路由处于暂停状态。
最终候选定向组另通过 33 项，覆盖 LSP CLI、历史装载决策及预览设置漂移拒绝。

复核 Plugin 发现、当前预览和启动服务的资源预览。三者已调用同一个
`ProductCatalogReceiptBinding.project`，由它统一编译、绑定输入和投影。
Plugin 发现和当前预览还分别提供其观察到的 Product ID，底层按实际 Package
和资源准入逐项校验；启动服务使用绑定的 Product ID。仅删除 ID 参数会丢失
现有来源检查的输入，无法退出重复运行机制，因此这条路径没有计算新减量。
候选源码目录 11,563 行，内部 91 条去重有向边，沿用目录外归属 772 行。
相对固定基线 `5d88cb405` 已减少 47,132 行。

### CLI 预览、启动与 Resume 共用所选计划

后续候选 `2c8df0665` 让现有 Harness Package Startup Profile 为普通 CLI 与
Plugin 当前预览返回同一个规范装配计划。预览请求从该计划读 ID 和指纹，
普通 CLI 以同一 ID 完成 Worker 准入检查，运行时构造和 Embedded Resume
直接接收计划。退出 Coding 的额外预览回调，以及 Harness 在 CLI 内把 ID 再
解析为计划的重复步骤。运行时的权威校验和预览的设置漂移检查保留。
旧的 ID 查询入口继续可用。

CLI 构造、委派和预览定向 5 项通过。相对 `8b5a56e5b`，Coding 净减 2 行，
Harness 净减 3 行，生产 Python 净减 5 行，无新增兼容适配。含前一候选，
Coding 归属 12,333 行，距目标 2,333 行。迁移前后同组各通过 36 项，
覆盖 CLI 装配选择、Plugin 预览、Worker 准入与恢复。五个变更源码的 mypy 通过。

候选已合入主线 `5601d0e9d`。原版主线与组合候选在同两个持久化推理用例触发
Transcript Writer 目录权限拒绝。将两个用例的工作目录和 Product Home 一并放入
现有独立工作区 fixture，显式创建私有工作目录后，七项推理回归全部通过。
生产源码未因该测试修正改动，权限和断言沿用原行为。
同一生产源码的 [GitHub Quality](https://github.com/zhnt/loushang/actions/runs/48970839027)
通过。含测试修正的 [GitHub Quality](https://github.com/zhnt/loushang/actions/runs/48971988821)
也已通过。较早的本地整批被最终组合候选的整批验证替代。
本地架构与 Capability 组另通过 38 项，覆盖 Catalog 源边界、构造所有权、
异步准备后的权威重验、反序回滚、失败清理重试及单次代际释放。

`4e66742e3` 的 P4 Linux 定向组 81 项通过。该组从公开 Coding SDK
核对签名、导出、模块与 pickle 身份，并验证 SDK 预热、UI 冷导入、旧
Resume 绑定读取与 continuation 回放。沿用非 live 和跳过 host-runtime
的选择器。远端主线 `72733ea5d` 新增变更限于模型目录及对应文档和测试，
相对 `5601d0e9d` 的 Coding、Harness、Plugin 和 Coding 测试源码相同。

对照最新主线，组合批次 Coding 减 28 行、Harness 增 10 行、生产 Python
净减 18 行。测试 fixture 净增 4 行，目录外归属无变化。

### 余量与下一批的规模依据

对该候选的 174 个目录内 Python 文件按 AST 统计物理行。导入占 3,319 行。
去掉导入和函数说明后，函数与方法体共 1,233 行，含产品选择、提示词组装和兼容
转发。即使把这 1,233 行全部从 Coding 归属账扣掉，仍有 11,102 行。
所以至少还要从签名、类级装配、声明和目录外归属等范围减少 1,102 行。
这是一项代码形状统计，函数体外也有执行语句，目录外仍有可归并的候选，
并未据此认定必要保留成本或变更目标。

| 组件 | 物理行 | 函数与方法体行 | 实际生产接管位置 |
| --- | ---: | ---: | --- |
| composition | 2,202 | 149 | Harness Session Startup Custody 和 Package Startup Profile |
| hosted | 1,400 | 113 | AppHost Catalog、前台发布和 Resume 控制 |
| adapters | 1,302 | 156 | HarnessWork Goal、Method 和验证运行时 |
| cli | 1,234 | 198 | Harness Agent CLI 和 AppHost 命令所有者 |
| package | 579 | 28 | Harness Package Product、Worker History 和 Recovery |
| plugin_manager | 301 | 27 | Harness Plugin Management 和 Workspace Read Client |

Plugin CLI 的原始目录观察和打开客户端后的身份复核跨越两个时点。
现有测试在打开前及绑定后分别替换工作区，并覆盖绑定后改变产品布局，
三种情况下都应拒绝且不创建状态。这些检查保留；后续若要去掉一次路径解析，
需维持同样的观察时点、错误映射和替换前后的验证。

普通服务由 Harness `SettingsManager.for_workspace` 应用显式设置路径覆盖。
旧工作区切换由 `FreshProductInputs` 先查已加载状态，再按顺序核对默认及
显式路径。`FreshProductBootstrap` 在重新通过准入之后打开安装所需设置。
当前预览由 `PreviewSettingsReader` 使用不创建锁的受限读取，并由 Plugin
Management 核对发布前漂移。路径声明可共用，三个操作的读取时点、路径
并集和拒绝规则各自服务于原调用合同。本轮未修改这些路径。


主线 `8cbe0549d` 已合并 #985，Coding 归属 12,466 行。下一批
`4f443ac60` 将 Capability composition request 的两个发行端口检查交给现有
Harness Approval issuer。Coding 保留请求名义类型、错误标签与产品准入配置，
原审批日志和冻结的恢复记录继续使用原 owner。最终提交对端口拒绝、Definition
拒绝、Activation 拒绝与默认授权的定向复测 5 项通过，Ruff 与两文件 mypy
通过。Coding 减 2 行，Harness 增 8 行，兼容适配零增量，全仓生产 Python
净增 6 行，归属合计 12,464 行，距 10,000 行还差 2,464 行。

随后 `866f4195d` 让现有 Session reserved Tool Pack owner 按声明顺序创建 Arch 与
LSP 定义。普通注册与休眠 Tool 呈现复用同一组工厂，原运行端口、身份校验与
generation 回滚责任保留。Coding 的两个定义构造体退出，仍声明领域工具、
执行入口与错误。真实网关、注册顺序、按需激活和部分失败回滚的同组用例在
两版各通过 6 项，Ruff 与三个源码文件的 mypy 通过。该项 Coding 减 8 行，
Harness 增 2 行，兼容适配零增量。累计候选 12,456 行，较主线减 10 行，
全仓生产 Python 净变化为零。

`ce1d86d8e` 删除普通 Worker 查询与准备路径的六个私有转口。普通 Session
仍由 Harness 的原 Worker 绑定选择和签发收据，探针对照直接取自原 Query Profile
和 Preparation owner。Wheel 产品事务、查询释放及 Worker turn 的定向回归共
5 项通过。Windows 同组 49 项成功收集，原生运行尚未验收。额外选择普通 Session、
Hosted 与崩溃恢复的 7 项在本地按 `--skip-host-runtime` 跳过。
本项 Coding 与全仓生产 Python 各减 14 行，Harness 与兼容适配零增量。
累计候选 Coding 归属 12,442 行，较主线减 24 行。全仓生产 Python 净减 14 行。

以 `0d16aaf67` 为上一候选，架构边界、Arch/LSP Provider 和 Worker 组合回归
206 项通过，已启动该候选的本地 `check_changed.py --base origin/main`。
该候选的本地 Coding 整批结束于 4,383 项通过、14 项失败、24 项跳过。
从失败中选择五项，涵盖 lmux 连接、服务启动与跟踪、受管执行及示例 CLI 帮助。
这五项在固定主线 `8cbe0549d` 与原候选 `0d16aaf67` 的定向复跑均通过。
其余九项同组对照两版各通过六项、失败三项。两版都在
`test_automatic_selection_does_not_replace_frozen_observation[instance-args0]`
的初始创建阶段报 `busy`，另外两项失败随运行变化。原整批仍未通过，
不能据此确认每个失败节点均已排除迁移回归。

后续候选 `1d4b2f1c0` 将 Capability 配置类型和 Tool owner 的投影归到
现有 Harness Session 组合器。受管 Plugin 与 Store 选用继续使用原顺序和原
配置清单。Coding 只向组合器提供原 Arch/LSP 两条声明，退出配置映射和 Tool
owner 入参组装。Coding 再减 6 行、Harness 增 19 行、兼容增量为零，生产
Python 净增 13 行。累计候选 Coding 归属 12,436 行。

`ab93d29b4` 将类型依赖限定为 Tool Pack 的 owner 工厂，Harness 再增 1 行，
本项生产 Python 净增 14 行。最终提交的统一组合器、LSP 精确准入和 base
owner 注册三项定向回归通过。

最终窄类型端口的两个受影响源文件 mypy 通过。

`70b72b169` 与 `d4a17f920` 让 Windows Worker 的检查点、六类语义基底、
持久基底集合与两类引用证据直接从现有 Harness Package Product owner 导入。
退役 10 个 `coding.package.*` 源码转口，保留对象实际使用的
`coding.package_*` 序列化模块名。迁移前后同组各通过 32 项。独立进程
核对 10 条旧源码导入消失，22 个类使用原模块名通过所有当前 pickle 协议的
往返。旧 pickle 样本两版均通过五类，opt-in 样本两版均因更早的
`coding.package_product_worker_opt_in` 模块缺失失败。回归在 Linux 执行，
Windows 原生未复验。本项生产 Python 物理行净变化为零。

额外历史回放探针在候选 169 项通过、4 项历史快照不一致。第一个失败在
变更前对照复现，相同位置的既有 History Source Snapshot 模块名与冻结夹具不同。

`f29701242` 恢复 opt-in 样本所需的单一序列化模块名，直接绑定现有
Harness Worker History 类型。复测六类历史 pickle 全部通过，且重新编码的
记录字节与原夹具一致。此项增加 1 行 Coding 兼容路由，Harness 零增量，
合计 Coding 归属 12,437 行，距目标 2,437 行。

复核 Package 的四条已安装 CLI。Cutover、GC、修复、私有数据均由原 Harness
CLI 执行参数解析及操作分派，再交给原 Package Product owner。Coding 入口只
提供已安装 Product、客户端和平台准入。其中 GC 与 Cutover 的 Windows 准入
在现有差异测试中仍被运行时读取。本轮保留函数入口，不以将入口改写为
`partial` 的形式变化计入迁移量。四条 `python -m` 帮助输出均与前次捕获
逐字节一致。守护进程、状态写入与端到端退出行为另以原回归验证。

四条入口的既有 Package 操作定向组共 21 项通过，覆盖只读备份、无围栏拒绝、
查询释放与 Plugin 支持证据。此批验收未覆盖全部平台、守护进程与写入路径。

`cd560450c` 退役 Resume 的七个组件别名。同仓源码已通过原 Harness Session 或
Transcript 直接读取激活、持久绑定、首次输入和模型结果，定向测试也跟随原 owner。
独立进程核对七个源码别名全部退出，13 个现有类型仍可使用原序列化模块名通过
所有当前 pickle 协议的往返。本轮 Coding 物理行减少 4 行，Harness 与系统其余
生产代码零增量。候选 Coding 归属 12,433 行，距 10,000 行目标还差 2,433 行。

`bf48933d7` 从 Goal 冷读接线移除无消费者的内部重导出。原 HarnessWork
Goal Store 继续负责冷读、锁和失败后关闭重试。Coding 保留三个产品 policy
ID、选用解码器和两个实际使用的历史名义类型。Coding 与生产 Python 各减
15 行，Harness、兼容新增为零。候选归属 12,418 行，距目标还有 2,418 行。
42 项冷读与原关闭 owner 回归全部通过，包括读失败、取消和关闭失败后的重试。

`6e99fc81a` 删除 Goal 委托模块三处内部转口。仓库 Goal 的取消探针与
历史行为探针直接使用原 HarnessWork `DelegatedChildRuntime`。生产的
子会话创建、取消与结清早已由原组件执行。Coding 和生产 Python 各再
减 6 行，候选归属 12,412 行。

Goal 委托 31 项通过，其余一项是既有历史 API 夹具差异，改动前后的实际
API 快照一致。前述 Resume 回归共 123 项通过。

`34dbeb175` 将 Hosted Goal 与 Method 的精确会话和配置准入合并进原
AppHost execution owner，准入通过后由原组件一次认领、挂接、失败解绑与
释放。Coding 提供类型、错误文案与原策略回调。候选四项回归通过，覆盖
失败释放、二次认领拒绝与关闭重试。Ruff、三文件 mypy 通过。迁前首轮
并发读到编辑中的源码，结果作废，固定树对照已启动。Coding 减 3 行，原
AppHost 增 15 行，兼容零增量，全仓生产 Python 净增 12 行。
累计候选归属 12,409 行。

固定迁前源码的 Hosted 对照四项全部通过，与 `34dbeb175` 结果相同。
`60c779811` 进一步将准入合并到原执行初始化函数，清掉中间入口。
相对于本片迁前源码，Coding 减 3 行、AppHost 增 5 行、系统净增 2 行，
累计 Coding 归属仍为 12,409 行。最终候选的同组四项复测全部通过。

`112953b94` 退役 Resume History、Continuity 和 Plugin 的四个组件别名。
仓库用例直接引用现有 Harness owner。独立进程确认四条源码别名已退出，
四条原序列化路由仍解析到同一个 owner，19 个类型通过所有当前 pickle
协议的往返检查。定向回归 59 项通过、1 项跳过，导入顺序检查通过。Coding
兼容路由和全仓生产 Python 均减 4 行，Harness 零增量。候选归属 12,405 行，
距 10,000 行目标还差 2,405 行。

`5b93186aa` 退役 `hosted.product` 和 `hosted.composition` 两条重复导入。生产
已直连 AppHost 的原 Product 与 Composition owner，三个仓内探针也改用该入口。
独立进程确认两个源码别名已退出，原 `apphost_product`、`apphost_composition`
解析到同一个 owner，13 个类型通过所有当前 pickle 协议的往返检查。失败后重试、
取消、跨 Profile 复用和不可控制的绑定投影同组前后各 8 项通过。本项 Coding
兼容路由与全仓生产 Python 各减 2 行，接收方零增量。候选归属 12,403 行，
较 `8cbe0549d` 减少 63 行，距 10,000 行还差 2,403 行。按生产 Python 目录
计，候选较主线 Harness 增 30 行，AppHost 增 5 行，全仓净减 28 行。

`0b55408a8` 退役 Package 的 44 条组件内重复导入。生产代码已直接使用
Harness 的 Worker 历史、Package Product、私有数据和原生恢复组件，114 个测试
及探针文件改为沿原 owner 导入。独立进程确认原 44 条根路径仍与原 owner 是同一
模块，80 个历史类身份通过所有当前 pickle 协议往返。Worker 历史检查点、预备
记录、Windows 恢复与到期日志、私有数据删除日志，前后同组各 24 项通过。Ruff
通过。此项 Coding 兼容表净减 1 行，接收方零增量。候选归属 12,402 行，距目标
2,402 行。本地对照采用 Linux，原生 Windows 路线另验。

`918fc43d3` 将 Managed 与 Store 启动的 Capability 选择归到原 Harness
Session `CapabilityWorkspacePlanPolicy`。原准备组件按同一顺序索引 Provider、
工具准入与 Store 修订。Coding 保留两个 Capability 声明和顺序，退出原选择函数。
两路的空选择、单项、双项、重复和未知 ID 对照逐项一致。Coding 减 18 行，
Harness 增 3 行，兼容适配零增量，生产 Python 净减 15 行。候选归属
12,384 行，距目标 2,384 行。
固定树的迁前、迁后定向回归各 5 项通过，覆盖双 Provider 共用 Session Graph、
工具与私有状态的关闭、注册失败回滚和既有架构边界。依赖图生成检查及文档
检查通过。

`4db1186e3` 将 Hosted Repository Goal 的审查回调与清单路径准入归到
AppHost 原前台启动组件。Coding 保留命令数上限、错误文案与仓库 Profile。
直接构造的 8 组结果完全一致，包括合法请求、回调拒绝、清单拒绝、预算
上限及多个输入同时失效时的错误优先级。固定树定向回归前后各 13 项通过，
涵盖预算、配置与实际仓库 Goal 验证。Coding 减 4 行，AppHost 增 12 行，
兼容增量为零，生产 Python 净增 8 行。候选归属 12,380 行。

`991ab02f9` 将 Package Store 修订选择的输入收窄为 Session 已排序的
Plugin ID。Store 不再读取 Capability 规格对象。实际入口探针验证 Arch/LSP
的声明顺序，以及空、重复、未知 ID 均在打开 Store 之前拒绝。Coding 和
兼容层行数无变化，Harness 和生产 Python 各再减 3 行。上一选择改动的
四文件 mypy 检查用可用缓存复测通过，固定对照树同组也通过。

`72c8a1c79` 与 `95f379760` 将普通资源加载器和 Session Catalog 视图的
系统提示词投影统一交给原 Harness Resource Profile。Coding 声明原默认提示词，
退出中间装配回调。Harness 复用原 Prompt Assembler，按需读取当前视图的资源包，
保留既有自定义回调优先级。固定树的提示词输出和资源读取次数对照 24 组一致，
同组定向回归两版各 4 项通过。最终资源、生产 Session 与架构清单组合共 48 项
通过。Coding 减 8 行，Harness 增 14 行，兼容零增量，生产 Python 净增 6 行。
候选归属 12,372 行，距目标 2,372 行。
Package 修订入口和资源提示词的最终五文件 mypy 检查通过。

候选 `80b97e77e` 同步了独立的 Python 3.14 启动修复。PR #983 的
`bcd92bfe83` 将配置工厂改为 `partial`，作为类属性经实例读取时会绑定
额外的位置参数。CLI 和 Hosted 将工厂显式声明为静态，使用原配置类型与
规划组件。Linux Python 3.14 在主线复现报错，修复后两处实际工厂调用均通过。
独立修复分支的定向回归 44 项通过，归属行数无变化。
随后用 Python 3.14 从真正的 CLI 默认运行时构造器复测。同一套离线输入在
主线进入具备权限指纹的 Resume 配置分支后抛出原错误，修复树完成配置并释放
运行时。Python 3.14 的两条绑定回归和真实历史预览后台规划共 3 项通过。
初次终端探针到达欢迎页，验证窗口内停在会话打开阶段。随后使用原生
Python 3.14.4 虚拟环境，在 Linux PTY 从独立修复树运行离线 CLI，进入显示
会话 ID 的界面并达到 `idle`。原异常和 `Session unavailable` 均未出现。
探针结束时终止进程，正常终端退出及 macOS 原生行为未由该次验证覆盖。AppHost Goal 附件也使用
`partial`，生产通过类访问该工厂，因此调用时没有隐式的实例参数。

在 `c873d5b2b` 复核 P1 当前候选。Worker 普通会话准入、历史发现和
重开、结清确认与 GC 拒绝共 22 项通过。其中结清覆盖原请求认领、收据
丢失后的幂等重试和未封存历史拒绝。此组为 Linux 离线路线，原生
Worker 进程及平台验证另计。
附加的操作者查询释放和注册历史重开通过 2 项，另有 2 项跳过。
P4 公共 SDK 签名、导出和 CLI 冷入口组合通过 6 项。历史函数身份探针在
并行检查时触发原 60 秒子进程时限。主线 `8cbe0549d` 与候选同配置依次
复测均在该时限触发 `TimeoutExpired`，测试总耗时分别为 62.51 和 62.33 秒。
此对照确认主线也能复现。随后在候选 `519a6d536` 按原 60 秒限额复跑，
历史入口身份与委托、Worker 装配延迟导入三个探针全部通过。

当前候选的 P2/P3 组合回归 34 项通过，覆盖 Base owner 注册提交失败后的
Catalog 与 generation 回滚、Resume 交付、G12 前台真实路径及 Hosted owner
释放失败后重试。P2/P3 的完整波次和原生平台验收继续沿下方处置账核对。

普通 CLI 跨工作目录重建和公开 SDK 均进入原 Harness Session
`AgentProductConstructionBinding.prepare_standard_agent_session_services`。
委托 CLI 使用同一构造器的额外输入 `resource_catalog_source_policy`，将只读
调用的资源准入投影到新工作目录。公开 SDK 的稳定签名不含该参数。两路保留
各自入口，共用原操作及 Catalog owner。

Arch/LSP 内置 Wheel、精确来源授权及安装发布组合回归 16 项通过。
生产 Wheel 来源由 Harness `InstalledProductWheelInventory` 解析，
来源身份由原 `ExactSourceDependencyGrantResolver` 核验，依赖锁由原
`PackageMaterializer` 组装。Coding 提供保留的来源 ID、发布策略和拒绝码。
试改共用来源声明后增加 8 行且未退出任何重复执行，已撤回。

候选 `d827e50cd` 将启动挂载所需的 Plugin/Capability 对，以及 Session
工具注册所需的 Plugin/Tool Pack 映射统一从原 Harness Session
`CapabilityWorkspacePolicy` 取得。Coding 继续声明两个内置 Plugin 及其顺序。
生产入口核对了原 Plugin 顺序、Capability ID 和 Tool Pack 对象身份。
Coding 减 5 行，Harness 增 7 行，兼容代码零增量，全仓生产 Python 净增 2 行。
候选归属 12,367 行，距 10,000 行目标还差 2,367 行。

后续 `3c3ea2e82` 将普通启动和子代理筛选使用的 Arch/LSP 保留工具名
直接取自注册 owner 的同一份身份。两份重复清单退出，原工具名和顺序沿用。
Coding 和全仓生产 Python 各减 8 行，Harness 和兼容代码零增量。
当前候选归属 12,359 行，距目标还差 2,359 行。

`442fa6901` 让即时 LSP 和延迟激活共用原 Session Capability 发布组件的
语义端口构造、Plugin 身份、精确要求和 Tool owner。两路仍由原 Harness
Graph 管理发布、失败回滚及退役。Coding 再减 2 行，Harness 与兼容代码
零增量，候选归属 12,357 行。

`1253b55ae` 将 Skill、Prompt、Theme 的脚手架文档路径和 Wheel 内文档
路径统一到原 Harness Plugin Authoring Profile。构建报告和验证报告读取同一个
Coding 安装命令。原作者 SDK/CLI 对照两版各通过 29 项，涵盖生成、拒绝、构建、
验证和禁止覆盖。四个变更文件的 Ruff 与 mypy 通过。Coding 目录内行数不变，
目录外归属净减 2 行，Harness 增 4 行，兼容零增量，生产 Python 净增 2 行。
沿用上一候选 775 行的目录外计量基数增量核算，候选合计 12,355 行。

`8dbed1a12` 让 Wheel 构建只计算一次文档 locator，Harness 增 3 行。
`8c5e51363` 将公开 CLI 的数据 Wheel 验证命令注册和分派接入原
`DataWheelAuthorCli`，由同一组件负责脚手架、构建、验证和报告。
Coding 继续提供命令名称与帮助文本。后一项 Coding 目录外净减 1 行，
Harness 增 5 行。累计候选 12,354 行，距 10,000 行还差 2,354 行。

合并新主线 #986 后，候选保留原 CLI 和 Hosted Resume 的 Python 3.14 修复。
`329f36ee1` 消除了 Resource Loader 对 Capability Prompt Assembly 的反向依赖。
Coding Profile 注入原 Prompt Assembler，Harness 的两个资源视图保留同一套延迟读取。
AppHost 仓库审核消费清单补齐所用的具体方法。架构、资源和 Hosted 仓库回归共
74 项通过，另有 Plugin 架构和启动绑定定向检查 57 项通过。

`8971bb055` 修正了旧包导入读取设置路径的时机。现有 SettingsManager 在打开时
求值 Coding 的工作区策略，使预览校验和已捕获的来源证据使用一致路径。
Linux 上主线可复现的旧包采用用例及相关定向组共 8 项通过，GitHub Windows
原生旧包审核批次通过。本地 GUI 全量出现失败，其中 i18n 切换及两个 Work Dock
代表性用例在相同 GUI 源码的主线复现 5 秒超时。

相对当前主线，本批 Coding 目录内 Python 减 102 行，Plugin 中 Coding 归属减
5 行，Harness 增 57 行，AppHost 增 17 行，生产 Python 净减 33 行。
Coding 兼容根名表净减 10 行，保留所需序列化根名。当前候选在既有目录外归属
口径下共 12,361 行，距 10,000 行还差 2,361 行。

候选 `b2deb1dc4` 重新运行仓库导入图脚本。统计 Coding 内部去重静态边，
包含延迟和类型导入，顶层文件折叠到根组件，排除组件自依赖。Coding 源目录
11,589 物理行，共 91 条组件间有向边。当前重点组件如下。

| 组件 | 物理行 | 入度 | 出度 | 生产链路核对 |
| --- | ---: | ---: | ---: | --- |
| composition | 2,224 | 11 | 12 | 启动和 Capability 挂载由原 Session owner 执行，余下选择和装配输入是下一轮候选 |
| hosted | 1,400 | 1 | 8 | 前台、执行与 Continuity 生命周期已复用 AppHost，剩余为目录类型绑定、审核规则及产品输入 |
| adapters | 1,302 | 3 | 4 | Goal 读写、委托、验证和结清走 HarnessWork，计算器和仓库策略仍在 Coding |
| cli | 1,238 | 2 | 16 | Harness CLI 持有入口执行，需按启动和会话入口核查重复装配 |
| package | 579 | 10 | 5 | Worker 准备、重开和结清复用原 Package、Session 和 Worker owner |
| plugin_manager | 301 | 2 | 4 | 预览、解释和修复走既有 Harness 管理 owner |

同一候选上的 P1 定向组覆盖 Worker 的证据发现、已附着重开、遗失确认的重试、
结清拒绝和原生 Profile 桥接，共 55 项通过、2 项跳过。跳过项及已安装 Worker
端到端验证沿原平台路线另核。此组没有新增迁移行数。

生产与测试源码同一棵树的 [独立 GitHub Quality](https://github.com/zhnt/loushang/actions/runs/48954079440)
已通过，包含 Windows 旧包审核与 Linux、macOS、Windows 的 Resume 端到端。
在 `803aab76d` 上，本地 P2/P3 定向 32 项通过，覆盖新建、构造失败释放、
Catalog 和注册代际回滚、按工作目录重新装配、Hosted 创建到恢复及关闭，以及
恢复后的首次输入。P4 定向 17 项通过，覆盖公开 SDK 签名、进程间模块身份与
序列化、模型设置和存量 Resume 格式的拒绝策略。本地整批 Coding 尚在运行。

CLI、直接 SDK 和 Hosted 的普通会话已汇入同一个 Harness
`construct_ordinary_agent_session`。CLI 经既有 `OrdinaryAgentProductRuntimeBinding`，
SDK 经 `PackageStartupProfile.construct_direct`，Hosted 经原 AppHost Catalog 构造器。
三条入口的工厂获取方式和入参仍不同。实际写入检查、工厂交接和释放由同一操作执行。

复核 Plugin CLI 发现、当前预览、解释与 Desired 修复。现有 `run_standalone_plugin_management`
已负责工作区校验、操作排他、错误映射和保护下发布，`discover_local_plugins`
负责合并目录证据，`WorkspacePluginManagementCli.repair_desired` 复用原恢复 owner。
原 CLI 上 19 项发现、预览与拒绝以及 1 项中断后重试和已结清重放通过。将余下
策略参数转接给共享 binder 的试改未消除重复执行，已撤回。Coding 继续声明数据
类型、目录与组成策略。此链路的验证不计入新迁移减量。

Capability Plugin 装配对照的测试进程已正常结束。基线 36 项通过，候选
37 项通过，额外一项是原 PLC7 统一组合器检查。

对该候选的 11,661 行目录内源码做 AST 复核。每份文件合并重复计数的行，
去掉 docstring 以及函数体中的导入后，函数和方法体共 1,253 行。全部导入占
3,356 行。即使将全部函数体行都扣除，按原归属口径仍有 11,183 行，其中还
没有扣回函数体所包含的领域策略和公开行为。剩余 2,436 行目标需要同时核对
声明、转口和目录外归属，继续迁移函数体本身无法补足差额。
这只是源码形状核算。类级表达式可能执行操作，某些声明依赖也可随完整链路退出。

对当前候选重新运行 `scripts/arch/analyze_import_graph.py`，使用子系统粒度，
纳入延迟和类型导入。各方向的同一邻居只计一次。Package 的五个 Coding 出边
是 `_plugins`、composition、control、resources、session。它们传递内置
工件、组成选择、设置、目录投影和 Session 类型。现有 Harness owner 已接管
查询与普通启动，这些入边和出边不能直接换算为可退执行体规模。

| 组件 | 物理行 | Coding 内入度 | Coding 内出度 |
| --- | ---: | ---: | ---: |
| composition | 2,251 | 11 | 12 |
| hosted | 1,407 | 1 | 9 |
| adapters | 1,323 | 3 | 4 |
| cli | 1,238 | 2 | 16 |
| package | 579 | 10 | 5 |

现有 Startup Custody 同时支撑普通 Session 的构造、资源准备和清理。后续可从
CLI、直接 SDK 和 Hosted 三条入口查同一阶段反复绑定的输入，优先合并同一
操作的两处组装。保留公开签名、精确恢复类型及产品准入，不为压行数将它们
移入共享组件。Hosted 的目录和会话交付沿原 AppHost owner 核对。


主线 `1dc813912` 已合并 #983。按 Git 树复核，Coding 源目录 11,842 行，
目录外沿用 775 行的归属口径，合计 12,617 行，距目标 2,617 行。
下一批 `1d3ed0ca6` 将压缩、转折前缀与分支摘要的模板配对和校验配置归入
原 Harness Context。Coding 继续提供三个 Profile ID 和共用的 Coding 系统提示词，
原 Transcript Runtime 执行模型调用及摘要投影。前后序列化对照的三个 Profile
逐字段一致，四个现有摘要与 Session 测试文件各有 63 项通过。
Coding 减 25 行，Harness 增 35 行，兼容适配增量为零，生产 Python 净增 10 行。
原 Profile 构造体退出，复用同一份标准模板、段落和标签。前缀 Profile 继续只校验
其三个标准段落。候选归属 12,592 行，P1–P4 整体验收仍在进行。

后续 `1c8b30062` 的内置 Arch 与 LSP Plugin 使用原声明路径。两个工厂和两个
释放回调直接绑定原 Harness Provider owner；Coding 保留各自配置、依赖声明和
准入策略。Coding 再减 18 行，Harness、兼容适配零增量。这批归属合计 12,574 行，
全仓生产 Python 较主线净减 8 行。现有 Capability Catalog 的生成检查及四个
受影响源码文件的类型检查通过。
原 Provider 配置、插件声明、运行时注册、失败后关闭重试及历史重开组合，
迁移前后各 41 项通过。

`0b90732ab` 将 `loushang-tui service` 直连 AppHost 的已安装服务命令启动器，
删除经 Coding Mux 的私有转口，并将终端控制器的 Goal 取消直连 HarnessWork
的原运行命令。入口对照确认 argv 和退出状态原样传递。Coding 和全仓生产 Python
各再减少 5 行，未新增接收端或兼容代码。候选归属 12,569 行。

`60f6a380b` 让根命令预检、屏幕冷启动和正式 CLI 解析从同一个 Harness
参数绑定取得退役选项和插件管理选项。Coding 声明额外退役的长选项和旧短选项
前缀，现有消费端仍用原入口。迁移前后相同 CLI 组各 27 项通过，三个源码文件
类型检查通过。Coding 再减 16 行，Harness 增 20 行，兼容新增为零。
候选归属 12,553 行，全仓生产 Python 较已合并主线净减 9 行。
终端、Mux、冷加载和 G16 的同一组合在改动前后各 91 项通过，均有两项
冷启动子进程触发原 60 秒时限。两个失败节点在当前 CLI 绑定下按原时限串行
复测均通过，共 74.21 秒。保留整组超时记录。

`65d55ea71` 将 CLI、Hosted 及 Package 的工作区设置打开直接绑定到现有
`SettingsManager.for_workspace`。Coding 保留用户与项目默认路径，既有显式
路径输入、锁和读写由原配置组件执行。定向类型检查通过，使用隔离目录核对
无工作区、项目默认及显式覆盖三种输入。Coding 与全仓生产 Python 各减 8 行，
候选归属 12,545 行。
Hosted 模型恢复及 CLI 设置组合前后各 13 项通过、254 项未选。两次均在
同一个模型恢复用例的 managed、deferred 两个参数上触发既有时限。

`b4bd8812a` 退出原 Package Source 配置投影的两个私有导入拼写。所有生产
调用已经通过 Harness Package Product 的投影绑定读取配置，原投影的设置锁、
限制、文件名和预迁移记录均由原组件负责。旧 Windows 到期预览和 POSIX 私有数据
快照仍有兼容对照或旧 pickle 类型名，需要保留目前的路由。Coding 减 1 行，
候选归属 12,544 行。

`037fc656d` 将普通 Runtime、直接创建 Session、Resume 和 Hosted 的本机
Windows Package 路线判定统一交给既有 `FencedProductApplicationSelection`。
Runtime 仍显式传入用户选定的 Worker opt-in，Hosted 沿用默认关闭。构造器和
显式 Windows 候选接口保留原签名，存量状态、借用及释放继续由原选用组件持有。
同一组生产入口用例改动前后各通过 6 项，模拟 Linux、macOS、Windows 的
接线检查验证四条入口的路由结果。Ruff 和三个受影响源文件的 mypy 通过。
Windows 原生 Hosted 结果仍待远端 CI。此项 Coding 物理代码减 5 行，Harness
增 13 行，兼容适配零增量，全仓生产 Python 净增 8 行。当前候选归属
12,539 行，较主线减 78 行，全仓生产 Python 较主线净减 10 行。

在该项迁移前，Package 旧 Source 导入退出的同一组离线及预览 CLI 对照共
6 项，两版均通过。

`73ef2f262` 将查询、预览、解释、Desired 命令与 Package 修复的 RPC 路由
装配交给现有 Harness Plugin management 绑定。它复用同一
`RpcWorkspaceManagementScope` 固定 Session 工作区并校验读写 owner。
Coding 提供见证类型、拒绝错误及既有 read/repair client，RPC actor、策略版本
和 POSIX 修复开放范围沿用原设置。工作区被替换时拒绝、CLI/TUI/SDK/RPC 共读
写同一 Desired 状态及中断后修复的同组 3 项在改动前后均通过。
Coding 减 10 行，Harness 增 34 行，兼容适配零增量，生产 Python 净增 24 行。
累计候选归属为 12,529 行，较主线减 88 行，生产 Python 净增 14 行。

`cc605ed49` 将已安装 Package GC 的操作标识和 cutover 的延迟操作装配归入各自
现有 Harness CLI 组件。Coding 提供已安装的 Package bootstrap 和显式 Windows
候选准入。命令名、参数与 `python -m` 入口保留，GC 仍由原组件持有回收状态，
cutover 的只读备份状态不触发启动。GC 不支持平台的拒绝、活跃会话排除及精确回收、
cutover 原备份读取和不写入，在两版共 3 项均通过。两条命令的帮助文本相同。
四个源码文件的 Ruff 与 mypy 通过，Windows 原生结果仍待远端。
此项 Coding 减 16 行，Harness 增 19 行，兼容代码零增量，全仓净增 3 行。
累计候选归属 12,513 行，较主线减 104 行，生产 Python 净增 17 行。

后续候选 `06397ba6e` 将 cutover 的两级延迟转发收敛为一个绑定。公开 CLI 选中
需操作的路由后，才从 Coding 取得已安装 bootstrap 并绑定原 Harness
`PackageCutoverOperations`。备份状态和帮助保持冷入口，接纳及中断重放仍复用
原 Package 所有者。公开入口、备份状态、拒绝、移除后接纳及重放等 19 项通过。
Coding 减 3 行、Harness 减 11 行，兼容适配零增量，生产 Python 净减 14 行。
沿用 640 行目录外保守账，候选 Coding 归属共 11,970 行。

`a549073d3` 让现有 HarnessWork 委托组件直接构造完整 Goal 子会话族，复用
原 Session 与 MultiAgent 控制器。Coding 声明子会话工厂及工作区、工具和模型
策略。原 Coding 构造函数和 HarnessWork 的二次初始化入口退出。
改动前后同组各 68 项通过，覆盖委托类型与执行恢复探针、保留子会话、复用、冷读
与关闭重试。两版唯一失败均为历史 API 快照，当前主线和候选的 API 与 wire
输出逐字节相同。差异限于快照较旧的 Goal 构造和 attach 类型标注，以及之后加入
的仓库审查证据入口。Ruff 与两文件 mypy 通过。
Coding 减 14 行，HarnessWork 减 3 行，兼容适配零增量，全仓净减 17 行。
累计候选归属 12,499 行，较主线减 118 行，生产 Python 全仓净变化为零。

`84f43b0e7` 删除 8 个 Coding 源文件中的 11 个无仓内消费者的历史转导出。
涉及启动、Hosted、CLI 和 Goal 装配，原 Harness 与 AppHost 定义继续被实际调用。
公开 SDK 导出、CLI 版本与 RPC、Hosted 目录及托管进程参数组合在主线和候选各
38 项通过，现有架构依赖图生成检查通过。Coding 与全仓生产 Python 各减 33 行。
累计候选归属 12,466 行，较主线减 151 行，全仓生产 Python 净减 33 行。

候选 `36c8b97b4` 的补充验收通过 21 项。P1 覆盖 Linux 上真实 Worker Wheel 安装
到 Product、独立查询释放、Resume 记账重试与原结清事实。P2 覆盖启动见证交接及
启动租约释放、命令注册失败回滚、资源 Refresh。P3 覆盖真实目录创建与忙碌后的
Resume、关闭后的候选隔离，以及 Hosted Goal 清理失败后的原 owner 重试。
Plugin CLI 的发现、预览和解释定向检查另有 21 项通过。这些记录只覆盖已执行的
Linux 路径。四个波次的完整验收仍按原完成条件逐项核对。

当前候选剩余 11,691 行 Coding 目录 Python。上一提交的 AST 快照以导入、函数签名和函数体分类，
分别为 3,404、779 和 1,456 行。函数体含产品保证、提示词、委托和测试冻结的
错误投影。即使这 1,456 行全部退出，归属仍有 11,088 行，所以后续交付还需逐条
收敛多处重复装配与声明，并核对公开 SDK、旧数据与插件精确符号预算。
| 组件 | 物理行 | 导入 | 函数签名 | 函数体 |
| --- | ---: | ---: | ---: | ---: |
| composition | 2,261 | 604 | 192 | 196 |
| hosted | 1,416 | 472 | 73 | 146 |
| adapters | 1,340 | 364 | 62 | 176 |
| cli | 1,266 | 412 | 95 | 230 |
| package | 593 | 193 | 10 | 34 |

固定计量基线 `5d88cb405` 的 Coding 归属为 59,467 行。主线 `0a3c172c5`
为 16,318 行。候选 `c4fc4db33` 的 Coding 目录内有 12,897 行，按既有口径另计
目录外归属 775 行，合计 13,672 行。较固定基线减少 45,795 行，距 10,000 行
还差 3,672 行。该候选已推送，等待适用检查。#979 的旧候选尚未合并。

从主线到该候选的生产 Python 行数净变化如下。目录外 Coding 归属计量沿用
既有口径，这批目录外生产 Python 变动也按物理目录列入全仓成本。

| 目录 | 净变化 |
|---|---:|
| Coding | −2,646 |
| Harness | +961 |
| AppHost | +209 |
| HarnessTUI | +309 |
| HarnessWork | +200 |
| Foundation 与 Method | +25 |
| 全仓生产 Python | −942 |

本批实际调用及职责交接：

- Package 安装布局由同一 Package Product bootstrap 提供给启动、修复、私有
  数据和原生 Worker 命令。原 Package owner 持有 epoch、租约与恢复；
  Coding 调用方退出重复的布局拼装。旧路径仍有支持时由既有 SDK 导入表处理。
- 普通与托管的前台应用复用 AppHost 的 Session 交付、租约和关闭，Coding 提供
  产品设置、作用域和具体会话工厂。前台创建、交互、恢复、关闭和拒绝替换 owner
  的定向组 18 项通过。
- Arch、LSP 工具注册统一由 Harness Session 读取已准入 facet 并持有注册代际。
  Coding 提供包标识、准入策略和工具定义。真实会话激活、注册、部分失败回滚和
  释放共 53 项通过。工作区授权与沙箱接线 24 项通过。
- CLI 工作区交接与隔离子代理直接调用同一个 Harness Git 工厂。改动捕获、
  应用、丢弃、失败时保留与显式确认共 10 项通过。

- Resume 首条输入的预检、提交前校验和落盘复用原 Transcript Writer 的同一个
  摘要机制，Coding 会话转发已删除。类型检查通过。
- `loushang -ps` 直接绑定现有 Harness Scenario，原 `coding.workflow` 包已退出。
  迁移前后同一组 CLI、超时、取消、执行服务及输出回归各 11 项通过，另有
  Scenario 所有权架构检查通过。
- `loushang-mux service` 直接调用现有 AppHost 服务分派。旧 Python 转口退出，
  Coding 继续提供部署控制和日志入口。命令、Web 服务状态及架构回归共 40 项通过。
- 删除生产分派已不调用的 Workspace 和 LSP 参数提取入口。Harness 执行根命令语法，
  Workspace 和 LSP 的产品命令回归共 10 项通过。
- P1 离线定向组 15 项通过。包含 Worker 操作者查询和租约释放、附着后恢复的
  Transcript 定位、V2 收据在结清后的重读，以及正常关闭只结清当前尝试。
  这组结果同时包含真实 Transcript 和受控 Worker 执行，完整原生 Worker 路线另验。
- 托管 Plugin 启动在 Session 装配入口直接绑定原 Harness 生命周期及编译器。
  单独的 Coding 转发模块退出。启动、准入及清理定向回归通过 19 项，架构断言通过 1 项。

`ce1125a33` 的 GitHub Quality 已通过，包含原生续接平台路线。这份远端结果
对应较早提交。随后 `85885d592` 的 macOS Resume 作业在排队后取消，Quality
总门槛随之失败。后续候选的本地与远端整批证据仍待收齐，P1–P4 整体验收及
归属收尾仍按原目标执行。

本地 `a9d28ed94` Coding 整批结果为 4,389 项通过、4 项失败、24 项跳过。
失败包括前台子进程退出、两项 Hosted 工作区连续性超时、Package 修复的模拟
工作区替换。最后一项的注入点已在 `15096f334` 切到实际打开应用的入口，
当前候选的修复前后工作区替换两项均通过。主线控制组也复现了工作区丢失后
重新绑定那项超时，主线的遗留历史删除用例通过。当前候选重新运行三项
Hosted 失败节点，全部通过。现有 CI 选择规则 107 项通过，轻量文档检查
9 项通过。

后续定向验证中，CLI 工具注册与审批 5 项、解析和帮助 34 项、插件本地发现
与原生回退 253 项、终端设置与 UI 依赖边界 111 项、LSP CLI 6 项、SDK 导出
与签名 2 项通过。远端 `3b0525cdd` Quality 完成，GUI 与 Linux、Windows、
macOS 原生续接均通过。`3e7644a6a` 的远端 Quality 总门槛也已通过，
含 Linux、Windows、macOS 原生 Resume。`5a531572c` 的三平台原生 Resume
也全部通过，另一个 macOS 定向作业被取消，导致
[总门槛失败](https://github.com/zhnt/loushang/actions/runs/48841077611)。
包含架构修复的生产候选 `c4fc4db33` 已通过
[Quality](https://github.com/zhnt/loushang/actions/runs/48845339398)，含 Linux、Windows、
macOS 原生 Resume。仅补充审计的候选 `8e7422c95` 已推送，尚未开 PR。

交付候选 `1d865bdd9` 的本地整批复核进入 Coding 后出现失败标记。定向对照中，
Hosted 模型恢复的 managed 参数在候选与 `main` 均触发原有 60 秒上限。
候选的失败发生在最后一次恢复输入提交后的执行查询循环。deferred 参数
和 Hosted Repository 两条真实验证路线均在候选单独运行时通过，deferred
参数在主线单独运行也通过。远端 Quality 的四个 Coding 分片与三个原生
Resume 作业通过。后续出现两项 LSP 屏幕激活超时，候选初次定向复现后，
相同两项在主线和候选分别通过复测。工作区历史删除的非 legacy 参数也在候选
单独通过。

本地 Coding 整批最终为 4,388 项通过、5 项失败、24 项跳过。失败包括
Hosted 模型恢复的 deferred 参数、工作区丢失后重新绑定、两项 LSP 屏幕激活，
以及离线扩展能力替换示例。候选定向重跑再次复现工作区重绑定的 15 秒超时和
示例子进程的 30 秒超时。同配置下，主线也复现示例的 30 秒超时。
绕开 pytest 的 30 秒外层监控，候选和主线独立运行示例均正常退出，输出相同，
包含替换 Provider 的创建、绑定、调用与释放。pytest 的超时记录保留。
HarnessTUI 1,078 项、Coding UI 619 项、TUI 单测 1,322 项、回放 319 项通过。
Harness 检查通过，pytest 通过 6,395 项、跳过 113 项。Hosting 检查通过，
pytest 通过 525 项、跳过 58 项。随后在主线
`0a3c172c5` 按原时限串行复验，工作区重新绑定和 Hosted 模型恢复的
managed、deferred 共三项通过，用时 152.64 秒。此前超时记录保留。

AppHost 本地整批通过 3,261 项、跳过 23 项，G17 双作用域 Picker 恢复一项
在场景 120 秒外层时限内未完成。按同一用例、原时限和测试选择，在主线与候选
各单独复测一次，两版均在提交首条输入后等候助手记录的 30 秒内层时限失败。
主线用时 110.71 秒、候选 123.97 秒。复测复现了同一个本地交付用例及内层
等待点，整批的外层超时也保留。原平台路线继续引用生产树一致的远端通过结果。

AppService 本地整批通过 2,659 项、跳过 18 项，三项失败。双作用域 Picker
恢复为上述同一个 G17 节点。另两项分别在终端 Picker 用户目录恢复等待输出和
Hosted 重复业务选择等待下一次输入时超时。按相同选择分别在 `main` 和交付候选
复测这两项，两版均通过。主线用时 168.42 秒、候选 167.74 秒。
CI 选择机制与 Foundation 本地检查已通过。

此次本地整批运行已结束。快速 Harness 单元路线 5,975 项通过、113 项跳过、
3 项未选。快速 Hosting 路线 405 项通过、57 项跳过、5 项未选。Agent、
AppServer、AppService 和 Foundation 的快速单元路线均通过。整批记录中
CI 文档路径失败已在当前提交按原计划复验通过。Coding、AppHost 和 AppService
整批仍保留各自上述本地失败记录。

G17 双作用域 Picker 用例在交付生产树按原时限单独复验通过，用时 35.51 秒。
两作用域均观察到用户记录、运行状态、助手记录，并通过重新打开后的历史断言。
该次运行仅使用仓库外临时观察器记录窗口状态，产品、门禁和时限均未变动。
整批及先前单独复测的超时记录仍有效。

同一交付生产树随后串行复测 G17 双作用域恢复、Hosted deferred 选模、工作区
丢失后重新绑定和离线扩展替换示例，四项均按原时限通过，共耗时 93.03 秒。
连同已有的两项 LSP 场景，以及终端 Picker 和 Hosted 业务选择定向对照，原本地
整批的失败节点均已在候选上获得单独通过记录。整批失败和远端检查结果分开保留。

本地 `207c6ff65` 的整批入口停在 GUI，178 项通过、8 项失败。候选与主线
的 GUI Git 树相同，主线也复现了桌面回放中恢复面板状态的 5 秒超时。
Harness 与 AppHost 检查已从实际脚本分别启动。AppHost 本地整批通过 3,242 项，
失败 20 项，跳过 23 项。两个代表性节点在主线也失败，分别是托管日志 fsync
清理断言和 stdio Resume。后者在候选整批和单独复跑中均在事件读取时报连接关闭，
在主线对照里超时。`5a531572c` 的 GitHub JUnit 中，同一 stdio Resume 用例通过，
用时 5.949 秒，日志 fsync 清理用例也通过。远端结果与本地失败均保留。
Resume 定向迁移前组 87 项全过。迁移后含附加 Hosted 用例的 98 项中 97 项通过，
旧版 Hosted Resume 在准备历史阶段遇到 30 秒时限。相同时限单独复验通过，
耗时 29.14 秒。

本地 Harness 暴露了五项架构失败，分别涉及能力目录生成器对共享 Provider
声明入口的识别、插件副作用台账的旧位置，以及 Session 对 Worker 私有类型的
引用。修复后五项全部通过。Transcript 8.9 MB 加载在整批中超过原阈值，
候选和主线串行复验均按原阈值通过。P4 的 SDK 导出与签名、真实会话启动、
插件更新及失败恢复共 9 项定向通过。

#979 首次使用控制工作树的虚拟环境复查时，64 项中 63 项通过，Transcript 性能
断言失败。Hosted 的 4 项中有两项失败。同一个主线虚拟环境的主线对照为 5 项全过。
随后在 #979 工作树用锁定依赖独立安装 PR 头，代表性的 Transcript 性能、Hosted
Resume、双写者拒绝、审批刷新和工作区恢复 5 项全过。精确 PR 头的本地检查在 GUI
停止，180 项通过、6 项失败。文档和架构独立通过。主线的同组三个 GUI 文件用原
5 秒时限复现三个同名超时，GitHub 原有 GUI 与必需门槛通过。

## 迁移候选与后续开发分支

交付候选 `8e7422c95` 已推送，包含前述 Coding 减 2,646 行。
对应生产提交 `c4fc4db33` 的 [GitHub Quality](https://github.com/zhnt/loushang/actions/runs/48845339398)
已完成并通过。本地 GUI 单核串行回归在 5 秒阈值下通过 181 项，5 项超时。
GUI 和 GUI 检查脚本的 Git 树与主线一致。该候选尚未开 PR。

后续开发分支 `a00725e91` 额外减少 Coding 262 行，目录内 12,635 行。
加上原口径计量的目录外 775 行，共 13,410 行，距 10,000 行仍差 3,410 行。

| 生产目录 | 较 `8e7422c95` |
|---|---:|
| Coding | −262 |
| Harness | +211 |
| AppHost | +10 |
| Plugin | +15 |
| 全仓生产 Python | −26 |

- 自动压缩、分支摘要和截断续写调用同一个 Harness Context 模板与校验词表。
  Coding 保留 Profile 标识、专属系统提示词与旧公开导入。三种 Profile、六种渲染模式
  及原导出逐项相等。摘要、资源、模型调用与架构组合 322 项通过。
- LSP 实时与休眠工具由同一个 Harness Workspace 工厂提供定义和执行。
  Coding 保留两项 SDK 的签名、序列化身份和原模型可见工具描述。
  定向执行、释放、失败回滚、重开及无环检查 5 项通过。较广组 32 项通过，
  两项失败在最终提交上串行复验均通过。
- 内置 Arch 和 LSP 继续以原符号激活和释放，并复用同一 Plugin 声明构建器。
  内置包、声明与作者 API 61 项通过。
- TUI service 继续启动同安装目录的 Mux 子进程，AppHost 接管程序定位和退出状态。
  Mux 与架构 30 项通过，安装命令的帮助及两种拒绝输出一致。

## 剩余组件依赖

使用 `scripts/arch/analyze_import_graph.py` 分别扫描主线 `0a3c172c5`、交付候选
`1d865bdd9`、后续开发提交 `803ce52f3`。以 Coding 为扫描根，粒度设为
`subsystem`，包含函数内及类型检查导入。三个版本分别有 31、29、29 个节点，
133、128、128 条边。主线的三个循环组大小为 8、5、2，两个候选均缩为 6、3。
此节采用仓库脚本的子系统折叠口径。

六组件组包含 composition、package、resources、resume、runtime 与 session，
仍有 22 条 eager 边、6 条延迟边和 5 条类型边。启动路径已由 Harness Startup
Custody 执行。Package、Resume 和 Session 之间剩余的产品候选、配置和精确
恢复类型由这一组传递。CLI、Interaction 和 UI 的另一组有 5 条 eager 边和
2 条延迟边。History Screen 适配的当前仓库调用者来自专项回归，生产路径继续
使用其现有连续性选择入口。

后续提交将 Method/Work 的启动投影和缺失方法诊断交给已有的 Harness 和
HarnessWork CLI。迁移前后同一组 71 项通过，此外两项架构检查通过。
Coding 再减 12 行，当前归属为 13,398 行，距 10,000 行还有 3,398 行。

同一分析器另以文件粒度复核主线 `0a3c172c5` 和开发提交 `caa098d6c`。
两个版本的即时导入均无文件级循环。纳入函数内、类型和延迟导出后，两版各有
六个文件级循环组。开发提交仍有六个子系统参与启动和恢复组，形成该链路
文件级循环的五个节点是 `composition.bootstrap`、`resume.continuation`、
`runtime`、`runtime.agent_session_runtime` 和 `session.multiagent`。
根包的产品 ID 已由 Runtime 直接读取，Runtime 仍通过 composition set 取得
产品配置。旧 `domain.work` 转口已退出，现有适配器回归验证旧模块不可发现。

启动和恢复链路优先复用原 Session [启动托管](../../../../src/loushang/harness/session/bootstrap_construction.py)、
[产品运行时](../../../../src/loushang/harness/session/agent_product_runtime.py)及
[恢复协调](../../../../src/loushang/harness/session/_resume_continuation.py)。
[当前产品恢复绑定](../../../../src/loushang/coding/resume/continuation.py)已将
Writer、候选核验和 Session 构造交给同一个 `ResumeContinuationBinding`。
后续按真实入口核算尚可直接合并的发布、失败归还和关闭操作，并在现有绑定中
消除同一操作的剩余转发，保留具体候选、提示词、审批参数和旧入口契约。

开发分支 `300e19fbf` 让普通启动与 Goal 委派共用 Harness 子会话运行时端口。
多代理配置继续按需加载，文件级启动与 Resume 循环组由五个节点缩到四个。
迁移前后同一组 33 个多代理用例通过。Coding 再减 1 行，现为 13,296 行。
本次也沿首条输入复核了两种 Resume 路线。Embedded 的现用协调在 Harness
Agent Product Runtime，Hosted 的选模、批准、附着和发布在 AppHost 原控制器，
两者已复用 Harness Session 的首条输入准备与恢复协调。后续按剩余产品绑定的
实际可删执行体计量，保留各入口的权限与关闭顺序。

开发提交 `22008ece7` 删除仅由专项回归使用的私有历史屏构造转发，
现有用例直接调用 [HarnessTUI 历史屏](../../../../src/loushang/harnesstui/conversation/agent_application.py)。
普通 CLI 仍经原连续性选择入口。Coding 和全仓生产 Python 各净减 76 行，
无新增共享代码或兼容入口。Coding 归属为 13,220 行，距目标还有 3,220 行。
同口径子系统图从 128 条边减至 125 条，原三组件循环组剩 CLI 和 UI 两个节点。

开发提交 `a5ede5fa5` 删除仅由专项测试使用的 Embedded 首条输入转发。
同组行为断言已直接使用 [原 Root Runtime](../../../../src/loushang/harness/session/agent_product_runtime.py)
和 [原批准呈现](../../../../src/loushang/harness/session/approval_interaction.py)。
41 项通过，含 Worker 义务、失效主体、效果参与者、图片和权限。移除的一个测试
只检查被删适配器的字段赋值，实际 Worker 选择仍由参数化用例验证。Coding 和全仓
生产 Python 各再净减 105 行，归属为 13,115 行，距目标还有 3,115 行。

历史屏切换后，含原历史场景、Work 路径检查和公开 SDK 的 26 项组合回归通过。
插件支持状态 CLI 直接使用只读 SDK。产品投影与旧入口继续使用同一个 Harness
证据五段投影，`read_sdk` 与 `support_status` 的文件级循环退出。16 项通过，
Coding 和全仓生产 Python 各净减 3 行，Coding 归属为 13,112 行。

开发提交 `04ef71a36` 退出仅供测试的快捷键转发，三项原策略断言通过。
`947e3646b` 将持久历史性能示例接到 [HarnessTUI 原加载器](../../../../src/loushang/harnesstui/conversation/agent_binding.py)，
示例继续传入 Coding SessionManager，并已现场读取真实持久 Transcript。
两条私有路径由原 UI 模块清单核对退役。两个改动合计净减 48 行生产 Python，
Coding 归属为 13,064 行。

## 当前开发分支与交付候选差异

开发提交 `f1180f35a` 的 Coding 目录内为 12,039 物理行，加既有目录外
归属 775 行，共 12,814 行。交付候选 `dbdef62fa` 为 13,672 行。
开发提交较固定基线 `5d88cb405` 少 46,653 行，距 10,000 行还有 2,814 行。

| 生产目录 | 开发提交较交付候选 |
| --- | ---: |
| Coding | −858 |
| Harness | +352 |
| AppHost | +32 |
| HarnessWork | +8 |
| Plugin | +15 |
| 全仓生产 Python | −451 |

- Package 工作区选择和 Worker Resume 效果所有者直连原 Package 组件。
  原权限拒绝、无恢复及无写入断言从实际 opener 注入故障。原 100 项对照中，
  首轮通过 98 项，切换注入点后余下两项通过。无新增兼容入口。
- 普通启动和 Goal 委派复用原 Harness 子会话构造，原产品工厂签名继续可用。
  同组 55 项前后均通过。
- 已无生产调用的 Resume 权限确认转口退出。原 Harness 确认机制及复测配置
  覆盖既有批准、拒绝、撤销、首次输入和发布断言。定向及边界组 58 项通过，
  补充 83 项通过。TUI 安装入口经原 Mux 分派，实测参数及退出码并通过三个边界断言。
- Coding 私有摘要转口退出，生产 Session 和基准脚本直接绑定原 Harness
  Transcript 摘要运行时。迁移前 63 项通过，迁移后同组及两项架构断言共 65 项通过。
- LSP 私有命令转口退出，三个入口继续使用原 Harness Session 和 AppHost。
  同组六项前后均通过。Plugin RPC 则改从现有只读 SDK 绑定原 Harness workspace
  scope，迁移后 10 项通过，含跨入口 Desired State、替换拒绝和 Package 修复。

开发提交 `70ae7733f` 将普通 Prompt、计划 Prompt、多代理、Workspace 和 LSP
接到同一个 Coding CLI 装配入口。Prompt 执行仍由 HarnessWork 与 HarnessTUI 持有。
多代理、Workspace 和 LSP 直接绑定原 Harness CLI 命令。删除四个私有转接模块，
另复用原解析器的用法错误类型。迁移前 60 项，迁移后同组加既有边界断言共 64 项，均通过。
Coding 和全仓生产 Python 各净减 63 行，共享组件和兼容适配新增均为 0 行。
Coding 目录内为 11,946 行，归属合计 12,721 行，距 10,000 行差 2,721 行。
相对交付候选 `21965a975`，Coding 减 951 行，Harness 增 352 行，
AppHost 增 28 行，HarnessWork 增 8 行，Plugin 增 15 行，全仓生产 Python 减 548 行。

同口径 import graph 的开发提交有 29 个节点、119 条边。启动恢复组仍有
六个组件，组内 28 条边。CLI 和 UI 组有两组件、四条边。P1–P4 整体验收与
剩余归属复核继续按原结果和 `≤10,000` 行执行。

## 普通 Session 的 Plugin 启动策略

`1d0499ed0` 中，普通托管 Plugin 启动和围栏启动复用
[Harness Capability 装配策略](../../../../src/loushang/harness/session/product_composition_assembly.py)。
两个入口读取同一个默认策略修订版本，原管理禁用错误码由同一策略生成和识别。
Coding 保留错误类型和批准策略。托管管理态禁用仍允许原回退，围栏路径仍守住原选中 Package，
Resume 继续重验当前选用，原准备失败及清理重试通过。

同组迁移前后各通过 123 项。该组未选的 SDK 扩展标记用例已在候选补测通过，
另有 14 项覆盖托管禁用、围栏禁用、Resume、Hosted 清理及架构约束。
改动文件的 Ruff、mypy 和仓库依赖图检查通过。Coding 净减 2 行，Harness 净增 12 行，
全仓生产 Python 净增 10 行，兼容适配新增为 0。Coding 归属为 12,719 行。

## 普通启动与 Resume 首输入使用同一插件声明

`e16eefdcd` 将普通 Session 启动与 Hosted Resume 首输入的配置插件标识、
Capability 对应关系、最小组合和挂载读取统一到
[原 Harness Package Startup Profile](../../../../src/loushang/harness/session/bootstrap_construction.py)。
Hosted 首输入与恢复事务直接使用 [原 continuation 绑定](../../../../src/loushang/coding/resume/continuation.py)，
旧私有首输入模块退出。现有的 Provider 租约、Writer、事务结清和清理链照原入口执行。

固定基线 47 项通过。同组和增加的两项 LSP 历史模式、CLI 冷导入共 50 项通过。
Ruff、定向 mypy 和文档检查通过。Coding 净减 11 行，Harness 净增 14 行，
全仓生产 Python 净增 3 行，无新增兼容适配。Coding 目录内 11,924 行，
归属合计 12,699 行，距 10,000 行差 2,699 行。

## 后续候选累计复核

开发提交 `d2e9e9dca` 的 Coding 目录内为 11,865 物理行，目录外归属 775 行，
合计 12,640 行，距 10,000 行差 2,640 行。相对交付候选 `21965a975`，
Coding 减 1,032 行，Harness 增 388 行，AppHost 增 28 行，HarnessWork 增 8 行，
Plugin 增 15 行，全仓生产 Python 减 593 行。仍保留的公开兼容入口沿用既有绑定。

Package 离线切换和旧来源回放使用现有 `FreshProductBootstrap.open_settings`。
命令与回放之间的第二个设置工厂入口已经退出。原清点、回放及禁用拒绝用例
共 34 项通过。Plugin RPC 直接打开原 Harness 会话工作区作用域，查询、状态变更
和修复继续使用该作用域及原有 Package owner。Coding CLI 的二次开作用域转发
已删除，兼容适配新增为零。这一项 Coding 减 6 行，Harness 增 3 行，全仓净减 3 行。
仓库导入分析未发现 Harness 反向依赖 Coding。

[`6f4467bb6` 的 GitHub Quality](https://github.com/zhnt/loushang/actions/runs/48913179104)
通过 55 项，包含原生 Resume 和 Package 集成分片。该版本修复 Hosted 导出类型、
HarnessTUI 静态检查清单里的已退役文件、显式围栏策略修订参数和 Prompt 参数回归入口。
本地原围栏与 Prompt 行为复测共 7 项，独立参数契约 1 项，均通过。

随后 Arch 和 LSP 的 Capability 规格复用现有 Session Tool Pack 记录。准入的
集合与贡献标识取自同一个 Tool owner，Session 注册复用原 owner 和 slot。该改动
Coding 减 1 行，Harness 增 3 行，兼容适配新增为零。定向类型检查 6 个文件通过，
同一组启动、LSP 延迟激活、代际注册与失败回滚探针，改动前后各 53 项通过。

`90c4707e9` 的 Coding 目录内为 11,863 行，归属合计 12,638 行，
距目标差 2,638 行。较 `21965a975` 减少 1,034 行，Harness 增 395 行，
全仓生产 Python 净减 588 行。Plugin 本地发现使用原工作区预览 Query
在 Catalog 投影前后读取禁用 Skill 设置及其修订号，保留无围栏发现能力。
同一组发现、预览和替换拒绝用例，前后各 66 项通过、5 项跳过；
相关四个文件的类型检查通过。
[当前生产候选 GitHub Quality](https://github.com/zhnt/loushang/actions/runs/48915024762)
仍待结束。

`022cdd21b` 的 Coding 归属为 12,637 行，低于 `21965a975` 1,035 行；
Harness 增 403 行，全仓生产 Python 减 581 行。Plugin 本地发现全程共用一个
绑定到工作区的预览 Query，原只读 epoch 仍在用途边界内关闭。定向发现及围栏
投影 16 项通过。该提交另有 35 项组合回归通过，覆盖选中 Worker 工具和 CLI 准入、
Hosted 原有 owned Catalog 关闭与重开、清理失败后的重试、Resume 发布与拒绝，
以及 Coding SDK 的签名和实际构造。原生平台结果见
[`eb718924d` 的 Quality](https://github.com/zhnt/loushang/actions/runs/48915712790)，
其中 Linux、Windows 和 macOS 的原生 Resume 均已通过。完整 P1–P4 和目标行数仍待验收。

`c1b48eebd` 的 Coding 归属为 12,628 行，较 `21965a975` 减 1,044 行，
Harness 增 403 行，全仓生产 Python 净减 590 行。CLI Resume 直接引用普通启动
已经选用的 Session Runtime 类型，Harness 保留精确类型检查及原批准者绑定。
CLI 构造、Worker 准入和 Resume 确认组 50 项通过，原批准者绑定与冷加载组
另 13 项通过。此前 `eb718924d` 的 55 项 Quality 已全部通过。

`f14ef1c0b` 修正 Windows ConPTY 检查所覆盖的终端输入测试。测试将输入保持待定
直到原终端期限触发，避免短计时器同时醒来改变测试前提。终端输入文件 40 项本地通过。
[修复提交的 GitHub Quality](https://github.com/zhnt/loushang/actions/runs/48917644882)
通过原 Windows 路线及其他作业，共 55 项通过。该结果对应 `f14ef1c0b`。

交付候选 `21965a975` 的本地 Coding 整批重新运行完成，4,378 项通过、
15 项失败、24 项跳过、82 项未选。失败包括 14 项 lmux 启动及随后的
连接、选择和关闭检查，以及一项 Repository Goal 评审后的推进。
多数 lmux 失败在建立测试会话时出现，部分诊断为 `ManagedStorageError: busy`；
Repository Goal 返回 `paused`，测试预期 `work_finished`。定向复测 14 项通过、1 项失败。剩余失败为自动选择保留观测的
`reservation-args0`，实际在创建测试 Mux 时返回 `busy`，还未执行保留观测断言。
主线的三项代表性用例通过。同一个剩余参数按原时限单独复验，候选和主线均通过，分别耗时 11.42 和 11.76 秒。整批本地失败记录仍保留。
当前开发候选另通过 9 项，覆盖历史回放、拒绝写入、并发退役和清理重试。
修复版 Windows ConPTY 原生作业已经通过。交付候选的本地门槛仍未通过。

后续 `e60cc758b` 归属为 12,615 行，较交付候选减 1,055 行，
Harness 增 415 行，全仓生产 Python 净减 589 行。早期预检和普通解析
由 Harness CLI Profile 的同一组选项记录确定退役项和默认值，已有 44 项验证通过。
普通启动与 Plugin 预览复用 Coding 的规范组成集选项，相关行为复测另行执行。

## Package 预览证据与 Git 工作区交接

Plugin 管理预览和 Worker 状态使用 Package 原有只读 Epoch 所有者生成的同一候选
证据。旧模块名、构造签名、运行时注解与 pickle 往返通过。相同入口组迁移前后
各通过 52 项，各有两项跨进程用例未选。Coding 和全仓生产 Python 各净减 7 行。

隔离子代理租约和 CLI 手动交接复用同一个 Git 工作区工厂。租约仍在首次使用时
打开 Git 管理器。前后各通过 10 项，含修改捕获、失败时保留、应用、丢弃和显式
确认。Coding 行数持平，Harness 和全仓生产 Python 各净减 1 行。

## Hosted 应用执行发布

普通与托管 Continuity 请求直接调用现有 AppHost 执行发布绑定。
同一绑定供原 resolver 发布会话与校验托管执行选择。
显式 Method 和 Goal 直接使用现有前台应用绑定，保留产品工厂、公开入口和原
作用域发布次序。Coding 减 7 行，AppHost 增 5 行，全仓生产 Python 减 2 行。
迁移前定向组 62 项通过。迁移后 61 项通过，唯一失败为原库存仍要求已经退出的
Coding bootstrap → AppService 依赖。修正原库存后同文件 8 项通过。独立的 #979
Harness 回归 6,388 项通过、113 项跳过。

## #979 的本地对照与剩余迁移规模

独立 Coding 回归通过 4,387 项，失败 6 项，另有 24 项跳过。用既有非 live
选择器逐项复跑六个节点。主线 3 项通过，候选 4 项通过，两次的失败节点没有
重合。候选失败的是前台 Mux 进程重启与 Managed 模型恢复。再只选这两个节点
串行复跑时，主线两项也发生超时。前台命令的 `--help` 在两侧都成功，
Managed Local 导入耗时均约 18.3 秒，接近前台测试等待端点的 20 秒。
候选用相同两项串行复测在 99.50 秒内均通过。本机同一节点结果随运行变化。

对 `99d9f69c5` 的 13,521 行目录内源码按物理行去重，导入占 3,806 行，
函数签名占 978 行，函数体占 1,883 行，其余声明、文档等占 6,854 行。
普通 Session 的 Plugin 启动重点涉及 Composition、Package 和 Plugin
Manager，三者全组件函数体合计 294 行，包含产品逻辑及已调用 Harness 的薄绑定。
现有 Session Startup Custody 持有普通启动，Package Product 持有选用及
epoch，Plugin Management 持有生命周期及只读查询。下一批须按真实消费者
核对重复的启动声明、私有记录与已迁移旧入口，跟着整条调用链退出。即使目录内
全部函数体退出，仍须减少 2,413 行其它 Coding 归属源码才能达标。

## Package 运维入口复用同一版本与布局

离线 cutover 的审阅、采纳、重放与 Repair 和 Windows 私有数据命令共用
原 Package bootstrap 的已安装版本来源。cutover 的备份状态仍从原只读所有者
读取。离线 cutover、重放和只读状态 3 项通过，Repair 中断恢复 1 项通过，
Windows 私有数据模拟分派 5 项通过，Package GC 3 项通过。

Linux 和 Windows Worker CLI 由现有 Harness Worker CLI 调用原 Package
布局解析器。平台拒绝、离线恢复及架构组合 8 项通过、2 项按本地选择器跳过。
Arch 与 LSP Provider 和 Package 装载共用既有分发证据工厂，定向 6 项通过。

## SDK 串行对照与 Hosted Goal 实验回退

SDK 四个本地超时节点在主线与候选串行运行。两侧相同的三个冷导入、
公开导出与 pickle 用例全部通过。负向类型用例在两侧均失败，候选仍需
完成该子进程的类型验证。六个根导出直接取得 Harness 原对象的定向探针通过。

Hosted Goal 装配实验增加 16 行，且原 AppHost 入口已掌握根目录检查、
准备和应用发布顺序。回退恢复原入口和配置代码，两个文件与实验前逐字节一致。

## Theme 屏幕应用与作者用例共用同一组件

Coding 以既有 Profile 提供主题标签、后备样式、选择记录和不可用诊断。
主题解析、目录准入后的选择、屏幕应用及作者验证均直接绑定已使用的
HarnessTUI PluginThemeBinding，退出三个 Coding 转发。主题应用、禁用回退、
非法选择及离线作者用例共 7 项通过。Coding 和全仓生产 Python 各减 13 行。

CLI 的 Method 查找、计划查看和实际输入编排复用同一 MethodDomainRuntime。
原有 CLI 和架构对照 41 项通过。Coding 减 8 行，Method 增 8 行。
本地与 Hosted Repository 共用原 HarnessWork 校验绑定下的同一产品任务声明，
Hosted 任务准入、评审拒绝和清理重试定向回归 23 项通过。

## Goal 证据写入与预算解码

Calculator、Repository 与委派报告写入复用原 Goal Blob 写入操作，Coding 保留
媒体用途和来源标志。Hosted 与本地的预算解码共享相同约束值，各自保留拒绝文案。
检查结果使用原校验函数。旧 digest 与校验导出直接绑定原实现。
Coding 和全仓生产 Python 各减 5 行，Harness 及 HarnessWork 无新增。

## Goal 规划响应证据

规划回合捕获和历史报告重放都使用活跃规划策略绑定的 HarnessWork
PlanningResponseProof。Coding 保留调用预算及错误文案，删除原私有转发模块。
冻结报告、真实 Work、输入拒绝与旧证据重放定向回归通过 26 项。
Coding 和全仓生产 Python 各减 10 行，Harness 及 HarnessWork 无新增。

## Goal 委派报告重放

Repository 评审和冷读 Work 来源直接从原委派绑定取得同一个 HarnessWork
证据对象，删除只转发这两个调用的内部模块。固定基线与候选均为 73 项通过、
5 项失败，失败节点相同，涉及旧委派类型的名义快照。冷读探针通过，
其中校验解码异常、取消及关闭结算次序。另有 31 项证据校验通过、1 项跳过。
Ruff、mypy 通过。Coding 和全仓生产 Python 各减 3 行，Harness 无变化。

后续由 Repository Closeout 直接用同一个委派证据对象确定批次选择键、核对活跃
选择并重放已持久化的委派报告。Coding 传入原证据绑定，退出单独的查询键和
历史观察转发。Coding 减 6 行，HarnessWork 增 4 行，全仓生产 Python 减 2 行。
委派、取消、原子结算与生产冷读定向回归通过 90 项。

兼容修复从 HarnessWork 原记录恢复两个 Coding 类型的类本地注解，并将报告绑定
工厂恢复为内部方法。冻结委派值回归从 5 项失败改善为 1 项失败，另有 28 项通过。
剩余快照差异涉及既有 Goal 构造与 attach 注解，以及 AppHost 使用的评审请求方法。
本次兼容适配为 Coding 和全仓生产 Python 各增 13 行，HarnessWork 持平。

## Base Plugin 工具声明

Managed 与 Fenced 两条已有 Base 装配路径直接从同一个 Workspace Tool Profile
取平台工具名，与工具注册使用同一产品工具声明。删去 Coding 的平台选择转发和
已无调用方的旧 peer 工具筛选。固定基线与候选各通过同一组 15 项，含 Wheel、平台工具选择、
禁止未请求的 Base 及 Tool 注册和调用。Ruff、mypy 通过。

Coding 减 7 行，Harness 增 1 行，全仓生产 Python 净减 6 行。

## Agent Runtime 的 Resume 初始化和交付

现有 Harness Agent Runtime 初始化规划槽、构造交付结果并调用原 Continuity
关闭操作。Coding 提供对应的规划槽、原具体结果及恢复异常类型。Session 清理、
规划关闭、历史读取结算、Transcript 工厂释放、Continuity 关闭与 Product
Owner 释放沿用原次序。冷导入、Ruff 和定向 mypy 通过。

Coding 减 19 行，Harness 增 3 行，全仓生产 Python 净减 16 行。
规划、首次输入、发布和 Embedded 恢复迁移前后同组均通过 99 项。

## Hosted 和 Embedded Resume 规划比较

现有 Harness Resume Planner 在生产路径直接使用原共享比较，并由同一模块保管
比较结果。Coding 提供可接受的产品组合和公开函数入口，既有返回类型、原模块名和
pickle 解析沿用。历史不完整、绑定未知以及不可恢复的比较结果仍由现有逻辑产生。

Coding 减 17 行，Harness 增 20 行，全仓生产 Python 净增 3 行。Ruff、mypy
和公开签名及序列化探针通过。比较、规划、取消和两条生产入口的同一组回归迁移前后均通过 77 项。

## CLI 和 Plugin 预览的组合选择

普通 CLI 启动与只读 Plugin 预览都直接使用现有 Session Package Startup Profile
处理显式选择与设置推断的先后顺序。Coding 提供组合目录和 Arch 键推断策略，
删除旧 CLI 选择模块。原预览设置漂移拒绝和 Session 组合固定责任沿用。

同一组 10 项迁移前后均通过，覆盖显式优先、未知集合拒绝、普通启动、只读预览及
设置漂移拒绝。Ruff 与定向 mypy 通过。Coding 减 22 行，Harness 增 8 行，
全仓生产 Python 净减 14 行，未新增兼容适配。

## Session 组合声明与首写

现有 Harness Transcript Writer 从 Coding 取得组合解析器与原始头部构造绑定。
Writer 调用同一个 Composition Startup Evidence，负责首次持久化前固定组合、
分支保留原声明、发布准备证据和普通输入的首写检查。Coding 保留默认组合和
名义 CodingCompositionSetPlan 的 SDK 签名。旧执行体随生产调用切换退出。

Coding 减 36 行，Harness 增 55 行，全仓生产 Python 净增 19 行。
迁移前后同一组直接新建、分支、首条输入、拒绝和冷恢复回归均通过 19 项。
定向 Ruff 与 mypy 通过。

## 内置 Plugin 安装来源

内置 Wheel 构建、Base Plugin 启动与 Capability 来源授权及重放，均从现有
`InstalledProductWheelInventory` 读取原资产位置。保留 Base、Arch、LSP 的
既有路径、未知 ID 拒绝、严格目录解析和各自已有的权限检查。当前 Managed
子进程继续使用 `loushang.coding.hosted.managed.process`，退出已无仓库源码
或测试消费者的旧扁平模块路径。

Coding 减 4 行，其中旧路径适配减 1 行。Harness 增 12 行，生产 Python
净增 8 行。原路径、拒绝行为及当前 Managed 入口探针通过。定向 Ruff 和
mypy 通过。迁移前定向组通过 35 项，迁移后包含 Catalog 的扩大组通过 78 项。

## 终端进程入口

`loushang` 的原入口使用 Harness Product Host 的同一分派处理进程参数、显式
runner、版本快路径、提前命令与首屏、应用回退和中断退出。普通版本输出和完整
CLI 共用已有发行版本查询。Coding 保留入口签名、路由与首屏绑定。旧进程执行体
退出，Coding 减 13 行，Harness 增 21 行，生产 Python 净增 8 行。

迁移前定向组 77 项通过，迁移后包含独立冷启动路由回归的扩大组 110 项通过。
单独从公开入口确认 `--version` 输出正确，未加载完整应用、语法解析和 CLI host
operations。定向 Ruff 和 mypy 通过。

## 外部 Resource Store 选择重验

Live Catalog 和只读预览使用同一个外部数据编译对象。该对象直接使用
Harness Resource Catalog 的原 Store 重验方法，Coding 删除同签名的透传。
保留原编译记录、匹配的读取边界和可解析类型提示。Coding 减 6 行，
Harness 物理行持平。迁移前的定向组 7 项通过。

## Repository 验证重放

Repository 冷读继续复用共享报告重开入口，并按原顺序拼接报告引用的输出。
尝试改用固定验证的 stdout 选择后，跨进程拒绝评审用例在重读时无法解析原结果，
已撤回该选择，恢复原输出顺序和异常行为。该尝试的 Coding 减量为零。

## 终端 Goal 命令

终端 Goal 直接调用 HarnessWork 原有解析和执行入口，Coding 保留帮助文案、
呈现以及挂接交互 Goal 的选择。Coding 与生产 Python 各减 3 行，HarnessWork
无新增。[HarnessWork 命令](../../../../src/loushang/harnesswork/integrations/goal_run.py)

## Managed 服务控制与 macOS 连续性发现

原 Coding 服务命令直接调用 AppHost 的已安装服务控制工厂，macOS 连续性
根查询直接调用同一切换组件持有的方法。Coding 保留命令入口、失败类型和
历史标记配置。两处移除透传后，Coding 与全仓生产 Python 各减 9 行，
AppHost、Harness 无新增。定向 mypy 与 Ruff 通过。迁移前后管理与发现的同组
回归均为 24 项通过、6 项跳过。

## 计算器和 Repository Goal 提案解码

两类 Goal 的实时规划和历史重放直接复用 HarnessWork 的
`PlanningProposalDecoder`。Coding 保留各自的动作、证据、提示词、异常与
历史提案类型，退出三个转发函数。当前批次 Coding 与全仓生产 Python 各减
14 行，Harness 和 HarnessWork 无新增。定向 mypy 与 Ruff 通过。
[共享解码器](../../../../src/loushang/harnesswork/goal/proposal.py)

## 本地与 Managed 连续性启动工厂

两种本地入口将连续性启动工厂直接交给 AppHost 的原应用启动所有者。
Coding 删除两个透传方法，保留各自公开命令类、启动类型和工厂选择。
启动所有者在原有类型和预算检查后调用对应工厂，保留原清理责任。

固定基线 `096af4e8f` 与变更后各有 54 项通过。两版均在同一个 Managed
执行注册表用例打开 Mux member 时触发原 30 秒超时，候选独立复测重现。
三个变更模块的定向 mypy 与 Ruff 通过。Coding 减 7 行，AppHost 减 2 行，
生产 Python 净减 9 行。该 Managed 执行路径仍待通过验收。

## 普通 Worker 会话准备与回合查询工具

Session 启动从现有的 `OrdinaryWorkerSessionPreparation` 准备 Worker 并构造
回合查询工具。两步共享同一个查询合同，Coding 删除单独的启动工具工厂和
准备回调，保留工具名称、说明与延迟加载入口。Workspace Graph 仍在原 Session
启动托管范围中完成发布、回滚与资源释放。SDK/CLI 的公开签名和原 Worker
绑定签名沿用。

`3dd56dda3` 与 `6dd71bf5e` 各通过相同的 53 项定向用例，覆盖未就绪
Transcript 的拒绝、对等工具冲突、原会话绑定及查询参数约束。原生用例可
收集，原生平台实际执行仍需单列。最终包含类型导入边界修复，Coding 减 9 行，Harness 减 17 行，
生产 Python 净减 26 行。没有新增兼容入口。
[普通 Worker 准备](../../../../src/loushang/harness/session/product_composition_assembly.py)
[会话启动调用](../../../../src/loushang/harness/session/bootstrap_construction.py)

## CLI 根命令工作区

现有 Harness CLI 分派器统一给原 AppHost、资源、Workspace、LSP 和多代理根命令
提供工作区。Coding 保留命令顺序和各命令需要的产品服务输入。

`57494b2bc` 的 Coding 减 2 行，Harness 增 4 行，生产 Python 净增 2 行。
Coding 归属 14,498 行，距目标差 4,498 行。两版同组各通过 34 项，Ruff 与 mypy 通过。

## CLI 参数编排

Harness CLI 从同一 Profile 构建入口解析器、隔离扩展旗标、处理原命令别名，
并投影标准 Agent 参数。Coding 保留语法、产品私有选项及公开构造结果类型。

`514b9b23a` 的 Coding 减 20 行，Harness 增 21 行，全仓生产 Python 净增 1 行。
Coding 归属 14,500 行，距目标差 4,500 行。迁移前后同组各通过 28 项，
涵盖模式、命令别名、Method 与 Work 参数和公开签名。Ruff 和 mypy 通过。

## 工作区工具创建

三个 Coding SDK 工厂保留原签名与工具 Profile。Harness 工作区选择组件统一从调用的
ToolsOptions 解析平台 Profile，再交给原单个定义、定义列表和执行工具工厂。

`7f7bfdc11` 的 Coding 减 15 行，Harness 增 31 行，全仓生产 Python 净增 16 行。
Coding 归属 14,520 行，距目标差 4,520 行。迁移前后同组 132 项测试各通过，
包括平台命令名、工具顺序、公开类型和产品文案。两个变更文件的 Ruff 和 mypy 通过。

## Package 只读预览租约

原 CLI、RPC 和 SDK 预览沿既有 Package manifest owner 获取、校验并释放只读 epoch。
Coding 保留布局、Worker 选用和返回类型的公开签名，并提供产品来源和 Catalog 策略。

`43246a858` 较 `7e61c83fe` 的 Coding 减 4 行，Harness 增 18 行，生产 Python 净增 14 行。
Coding 归属 14,535 行，距目标差 4,535 行。基线与最终候选各通过 21 项，包括精确来源、
工作区替换与 epoch 清理。两个变更生产文件的 Ruff 和 mypy 通过。

## 多代理工具协议与角色清单

普通会话启动和多代理工具说明复用原 Harness Session 组件的工具协议及生命周期文案。
Coding 保留角色描述与权限，分析、普通实现、共享实现和测试角色复用同一份工具清单。

`e9db5b003` 较 `e78b6db7e` 的 Coding 减 83 行，Harness 增 52 行，生产 Python 净减 31 行。
Coding 归属 14,539 行，距目标差 4,539 行。迁移前后同一组 CLI 和会话多代理回归各通过
45 项，完整提示 SHA-256 及九种角色的默认模型、工具权限、子代上限和工作区模式一致。
两个变更文件的 Ruff 和 mypy 通过。

## Goal Work 历史来源

计算器与仓库 Goal 的原冷读入口直接绑定 HarnessWork 的 journal。该组件继续持有
journal 获取、关联验证及失败清理，Coding 传入历史 policy 和委派证据解码器。
调用方继续持有 Transcript reader，原签名和来源记录不变。

`ac9f23ae2` 较 `804d33d7c` 的 Coding 减 20 行，HarnessWork 增 32 行，全仓生产 Python
增 12 行。Coding 归属 14,622 行，距 10,000 行差 4,622 行。两版相同的提案、冷读、
结清及取消回归各通过 47 项。旧探针依赖已移除的 Coding 替换点，迁移前可复现失败。
`eed91162e` 把探针接到原 journal，保留冻结结果，39 项全部通过。Ruff 和 mypy 通过。

## Hosted Goal 与 Method 启动准入

计算器 Goal、仓库 Goal 与固定 Method 从原公开入口进入 AppHost 的
Installed Foreground Preparation。AppHost 执行精确请求准入、打开应用并发布作用域，
复用相同的资源交付和清理。Coding 提供配置类型、原错误内容、执行工厂与产品准备策略。

`2ca300434` 较 `fe75e5b49` 的 Coding 减 2 行，AppHost 增 23 行，全仓生产 Python 增 21 行。
Coding 归属 14,642 行，距 10,000 行差 4,642 行。迁移前后同一组 Hosted Method、Goal、
仓库 Goal、会话命令及架构回归各通过 82 项。四个变更文件的 Ruff 和 mypy 通过。

## 普通 SDK 启动的 Package Profile

普通直建和独立 Session Runtime 使用原 Harness Package Profile 归一化 Composition。
直建的 Writer、Worker 准入及 Package 工厂交接继续通过同一个 Session 构造守卫，
并保留准入、取租约、解析 Composition、交付的原有顺序。Coding 保留公开函数签名和产品绑定。

`660e99526` 较 `e7fca1c03` 的 Coding 减 6 行，Harness 增 6 行，生产 Python 总量持平。
Coding 归属 14,644 行，距 10,000 行目标差 4,644 行。同一安装路径上的固定基线和候选
各通过 49 项，另有两项架构检查通过。使用原虚拟环境配合归档副本时，三个 Plugin
用例因 editable 安装记录指向原路径而拒绝来源，已在同一真实安装路径复测通过。
三个变更生产文件的 Ruff 和 mypy 通过。

## Resume 构造交接

Embedded 与 Hosted Resume 通过原 continuation 进入同一个 Harness Session 候选构造入口。
Harness 持有输入转接、Package 工厂借用、Writer admission、候选构造与失败清理。
Coding 提供 composition 核验、产品工厂、平台选择及清理错误类型。原 Coding 私有构造转发退出。

`14c26a28a` 较 `489ab7d4e` 的 Coding 减 41 行，Harness 增 25 行，生产 Python 净减 16 行。
Coding 目录内 13,875 行，另计目录外归属 775 行，共 14,650 行，距离 10,000 行差 4,650 行。
两版相同的 SDK 和启动回归各通过 21 项，覆盖 Worker 拒绝、原租约释放、原 Header、
撤销 admission、清理失败后重试以及公开签名。两个生产文件的 mypy 和 Ruff 通过。

## 终端诊断报告与导出命令

普通屏和原调试入口从同一 Harness 绑定获取状态与导出命令。Coding 注入产品身份、命令名和
输出路径，原调试状态报告与 Shell 引号处理由同一诊断组件完成。

相对 `ec1d090b0`，Coding 减 19 行，Harness 增 28 行，生产 Python 净增 9 行。Coding
归属 14,708 行，距目标差 4,708 行。原诊断组合迁移前 14 项通过，迁移后加入终端报告用例
共 15 项通过，两个变更文件 mypy 通过。

## Work 验证证据复读

HarnessWork 的原执行组件把同一份验证 Profile 和证据编解码器用于写入与复读。Coding
继续提供报告类型和持久字段值，独立验证与 Goal 的调用入口均复用此绑定。

相对 `d062e5ac7`，Coding 减 16 行，HarnessWork 增 18 行，生产 Python 净增 2 行。
Coding 归属 14,727 行，距 10,000 行差 4,727 行。相同的验证、取消与跨进程重放回归
在两版均为 21 项通过、1 项跳过。两个变更文件 mypy 通过。

## Plugin 发现查询协议

Harness 的发现组件统一提供类型、来源、默认结果数和读取上限。CLI 参数和 Coding 发现
入口共用原协议，读取仍经过原工作区、设置重查和目录身份保护。旧限额名称保留为原值引用。

相对 `945f38249`，Coding 行数持平，Harness 增 19 行，生产 Python 净增 19 行。
迁移前的发现与支持状态 26 项通过。迁移后加入 CLI 预览和绑定，82 项通过、5 项跳过。
三个生产文件的类型检查通过。

## Plugin RPC 工作区路由

Harness 从现有 Session workspace witness 绑定读取客户端和两个写入入口。管理快照、预览、
解释、期望状态写入与 Package 修复继续沿原路由重查工作区。产品层提供现有客户端、行动者、
策略版本和错误契约，两处原始动作入口保留同一底层调用对象供现有回归使用。

相对 `f1a3e4286`，Coding 减 14 行，Harness 增 54 行，生产 Python 净增 40 行。
Coding 归属 14,743 行，距 10,000 行差 4,743 行。五项 Coding RPC 生产入口对照在迁移前后
均通过，覆盖工作区替换拒绝、共享期望状态与中断恢复。另有 15 项 Harness 路由检查通过，
三个变更文件 mypy 通过。

## Arch 与 LSP 的 Provider 声明

两套首方 Plugin 从同一个 Harness 声明组件构造 Provider 版本、来源和选择规则。
Coding 继续提供能力集合、权限要求、构造和释放入口。Arch 和 LSP 两份序列化声明
与 `7da0e14b5` 逐字节一致，保留已安装声明入口及包内 symbol。

Coding 减 6 行，Harness 增 20 行，生产 Python 净增 14 行。Coding 归属 14,757 行。
迁移前后同组各 51 项通过，LSP Esc 结清的同一用例均达现有 20 秒时限。
Harness 声明及 Component Host 另有 40 项通过，三个变更文件 mypy 通过。

## Resume 首输入与 Writer 协议

Embedded 和 Hosted 的首输入在 Harness Session 绑定既有 V2 Attempt、Approval 状态根、
失败类型和 Writer 能力要求。Coding 提供组合选择、插件准入及会话类型。原 `partial` 的绑定
键、事务函数和 Writer 能力值通过运行时确认。

相对 `9c12a38be`，Coding 减 21 行，Harness 增 49 行，生产 Python 净增 28 行。
Coding 归属 14,763 行，距 10,000 行差 4,763 行。迁移前后同样 56 项 Embedded、Writer
与 Plugin 结清回归均通过，四个生产文件 mypy 通过。合跑时两项 Hosted 模型恢复触发原有的
60 秒时限。用相同入口独立复测，两项在迁移前 `9c12a38be` 和迁移后均通过。

## Fenced Package 启动、管理与私有数据命令

普通和 Hosted 会话、离线切换、修复客户端和作者工具从现有 Package 状态模块取得同一份
启动绑定。应用打开与启动共用 Source、fence 及状态恢复。备份、作者工具和离线管理
各自继续调用原权限和资源所有者。Coding 提供产品策略、Session 类型、设置和版本读取。
私有数据 CLI 的平台准入、记录解码与读写分派归 Harness Package CLI，保留原命令入口。
原生 Worker 回归沿用旧动作表引用，引用指向 Harness 发布的同一个对象。

相对 `df6ae6f2d`，Coding 减 45 行、Harness 增 66 行，生产 Python 净增 21 行。
兼容类型声明占 Coding 新增 6 行。目录内 14,009 行，另计目录外归属 775 行，共 14,784 行。
首次启动、历史保留、启动重试和切换重放的相同 9 个用例在迁移前后通过。
另有 2 个备份拒绝用例通过。Windows 模拟、作者工具和修复共 20 项通过、2 项跳过，
21 项架构检查通过。八个变更生产文件按仓库 mypy 口径分组通过。
私有数据和架构组合回归共 33 项通过、1 项跳过。原生 Worker 与私有数据的 Windows
运行证据仍需远端回归。

## 原生 Worker 命令绑定

Linux 与 Windows 的已安装命令由原 Harness Worker operator 同时装配动作和执行入口。
Linux 保留产品 Session 查询选择，Windows 保留离线恢复和平台拒绝。Coding 保留入口模块、
错误类型、工作区解析和启动输入。两个入口不再分别持有动作分派表。

`5e71ca6c7` 相对 `1e539862e` 的 Coding 减 11 行，Harness 增 19 行，生产 Python 净增 8 行。
Coding 目录内 14,054 行，目录外按既有归属计 775 行，合计 14,829 行，距 10,000 行差 4,829 行。
最终提交对 Linux 查询和 Windows 模拟操作通过 13 项，1 项平台跳过，另有 21 项架构检查通过。
Linux 原生跨进程的阶段标记补写通过，完整的原生发布与重开按现有本地选择器跳过。
Windows 原生另行验收。六组相同 CLI 输入的退出码、标准输出和错误输出与 #979 对照一致。

## 当前候选的剩余行数与执行范围

对 `4014c22b7` 的 Git 跟踪生产 Python 重新计量，Coding 目录内 14,125 行。
按既有口径另计目录外归属 775 行，合计 14,900 行。相对固定基线
`5d88cb405` 减 44,567 行，相对已合并 `30441152b` 减 1,418 行。
同一候选相对已合并版本的 Harness 增 232 行，HarnessTUI 增 261 行，
HarnessWork 增 122 行，AppHost 增 169 行，Method 增 16 行。全仓生产
Python 净减 618 行。

| 组件 | 物理行 | 导入 | 函数签名 | 函数体 | 其余 |
| --- | ---: | ---: | ---: | ---: | ---: |
| composition | 2,500 | 644 | 260 | 267 | 1,329 |
| cli | 1,612 | 524 | 130 | 329 | 629 |
| adapters | 1,466 | 378 | 97 | 236 | 755 |
| hosted | 1,457 | 483 | 88 | 153 | 733 |
| package | 694 | 203 | 21 | 49 | 421 |
| 全目录 | 14,125 | 3,914 | 1,097 | 2,187 | 6,927 |

用 Python AST 按物理行去重，优先计导入，其次计函数签名和函数体。函数体包含
产品策略、提示词构造和委托，表中数值不能直接计作可迁移执行量。即使全部
函数体都能退出，归属仍有 12,713 行。要达到 10,000 行，至少还须从函数体外
实际退出 2,713 行。应先复核同一启动或操作链上的重复声明、已有共享记录和
无独立消费者的私有入口，再按公开入口和历史数据的实际依赖核算可退出量。

SDK 直接构造和预装服务入口由 Harness Session 提取设置与扩展参数，原
Package 租约和 Session 清理顺序复用。已有定向回归 11 项通过。Windows
私有数据命令在 Harness Package CLI 解析布局和运行时版本后直接打开原
备份 SDK，本地模拟分派 5 项通过。该版本的 Linux 代表性路线 214 项通过、
8 项跳过，覆盖 Worker 查询与跨进程恢复、Resume 首输入、Hosted Goal/Method、
Plugin 终端命令及 Work 证据。此结果未覆盖全部原生平台，P1–P4 完成条件
与 10,000 行口径继续适用。
[最新生产版本 Quality](https://github.com/zhnt/loushang/actions/runs/48706342454)

## CLI 命令分派与 Resume 首输入结清

现有 Harness CLI 宿主沿同一入口完成参数预检、独立命令分派、标准流与宿主
生命周期装配、预备 Screen 交接及普通应用启动。Coding 提供命令顺序、产品准入、
展示入口及可注入 runner。宿主和应用之间的独立工厂转发已退出。
Hosted 与 Embedded Resume 的共同首输入直接使用原 Approval 结清绑定，
复用原审批 Journal 和已记录的 effect owner。

相对 `053e16684`，Coding 净减 9 行，Harness 净减 7 行，全仓生产 Python
净减 16 行。此处没有新增兼容适配。CLI 入口回归 109 项通过，3 项冷导入
在 60 秒结束等待。同一 3 项在 #979 的生产基线上以相同配置复现。变更涉及的
4 项架构断言和 51 项 Embedded Resume／Plugin 结清回归通过。按仓库口径对 4 个
变更生产文件执行 mypy，关闭增量缓存后通过。

## Hosted 执行服务发布

普通 Hosted、固定 Method 和受限 Goal 通过同一个 AppHost 执行服务绑定发布端口。
AppHost 保留当前 Session 的执行选择，沿用各模式已有的能力与限额；Coding 仍提供
Method、Goal 和产品权限输入。原绑定导入路径转到同一个函数。

`eccca85b3` 的执行、Goal、Method、会话命令及 G11 组合回归 70 项通过。
另有 27 项 AppHost 边界断言通过，两个生产文件的 mypy 通过。Coding 和全仓生产
Python 物理行数持平。

## Package 修复与私有备份绑定

修复、POSIX 私有备份和 Windows 私有备份的调用由现有 fenced Package 管理组件
从同一个安装启动绑定派生。CLI、RPC 和 TUI 继续使用原入口，重用现有工作区
保护、平台读写路径和受管 Runtime。调用参数、默认值类型和底层函数对照一致，
修复的版本回调定义随其所有者迁到 Harness。

`0fd0dfc79` 的 Package 管理定向回归 22 项通过，覆盖修复的工作区替换拒绝及
创建失败释放、POSIX 备份和 Windows 模拟 CLI。Coding 减 19 行，
Harness 增 39 行，全仓生产 Python 增 20 行。Windows 原生验证另计。

## 模型选择与推理旧入口

现有 SDK 加载器直接向三个旧导入入口提供 Harness Session 和 HarnessTUI 的
推理与模型选择符号，三个物理转发文件退出。实际导入核对了三个旧路径、八个
导出对象、`__all__` 顺序及可读取的模块源码。导出对象仍由原组件持有。 `cb1090185`
通过 32 项模型列表、状态线和相关架构回归。架构检查用模块加载器提供的源码
维持原依赖断言。

相对 `2cb43f970`，删除 41 行物理转发，兼容声明增加 20 行。
Coding 与全仓生产 Python 各净减 21 行，Harness 和 HarnessTUI 持平。

## Plugin lifecycle 与 Worker 兼容转发文件退出

已在 Harness 执行的 Plugin lifecycle、依赖 Wheel、Windows 私有归档与
阶段审阅，以及 Linux Worker opt-in 和启动门 Journal，共退出 6 个 Coding
转发文件。原平面及组件导入路径由既有 SDK 加载器提供明确的导出清单。
两个真实 Windows 审阅调用方直接读取原 Recovery Inventory 的阶段所有者。

`1987d7cbf` 和 `e1ac89cb0` 的两种导入顺序对照通过，覆盖完整导出、
文档字符串、可读签名和 pickle 协议 4/5。进程启动标识单独核对为原 Harness
值。旧叶模块仍可读取加载器源码，源码路径使用虚拟位置。
Ruff 和文档检查通过，完整 Worker、Plugin 及架构回归待运行。

本批退出 228 行转发文件，兼容声明和接线等共增 190 行。
Coding 与系统生产 Python 均净减 38 行，Harness 生产行数持平。
候选目录内 27,151 行，Coding 归属合计 27,672 行。
[现行 Plugin 管理绑定](../../../../src/loushang/harness/cli/_coding_plugin_management.py)
Package 兼容声明

## 交互 Goal 状态从原所有者读取

HarnessWork 的既有前台 Goal 命令负责缺失日志、未选 Goal、已关闭和活跃 Goal
的读取分派。原 Goal 生命周期提供当前额度、Work 数量和未结清状态。
嵌入式命令和 Hosted 共享原 Session 的只读日志入口，Coding 保留原输出文案
及旧 `read_task_history` 导入。

迁移前 `42a8a9b57` 的显示逻辑与候选的 6 种前台状态及 3 种 Hosted 历史视图
对照一致。实际读取缺失和空日志时，未创建文件或改写日志字节。Ruff 通过。
完整交互 Goal 和 Hosted 回归待运行。

相对 `42a8a9b57`，Coding 减 34 行，HarnessWork 增 60 行，AppHost 增 3 行，
系统生产 Python 增 29 行。Coding 目录内 27,189 行，归属合计 27,710 行。
[前台命令](../../../../src/loushang/harnesswork/integrations/goal_run.py)
[原日志入口](../../../../src/loushang/harnesswork/integrations/goal_store.py)

## Hosted Resume 首次输入由 AppHost 接管

AppHost 的原会话控制入口加载已声明的产品准入和构造回调，在同一转换锁内
绑定首次输入并发布恢复会话。历史视图在模型变更后由原 AppHost 历史源刷新。
Coding 保留原激活签名及结果类型，兼容入口直接调用 AppHost。

`ee91acfa4` 的 39 项同组基线通过。`80fb5256c` 的 49 项职责及执行顺序探针
通过，并通过四个生产文件的 mypy；同组复测暴露两项首输入超时与一项 G11
消费者清单失败。补回公开入口签名后，`4f53ec6c1` 在停止其他长跑时串行通过
受管和分离历史的两项模型恢复用例、G11 边界及三份公开签名对照。

相对 `ee91acfa4`，Coding 增 2 行，AppHost 增 9 行，系统生产 Python 增 11 行。
兼容入口占新增 21 行，保留原调用及反射契约。
[AppHost 首输入所有者](../../../../src/loushang/apphost/integrations/session_control.py)

## 受管 Plugin 启动复用 Package 准入记录

普通 Session 启动由 Harness 的 Package 选用记录一次保留产品请求。
Workspace 能力、受管 Base、旧禁用事实及清理份额均从该记录导出。
Coding 提供已准入的 Composition、Base 工厂和产品声明。在受管启动恢复完成后，
原所有者才打开 Base，已安装 Product 仍走原有 fenced 路线。

固定基线 `d5bc5383c` 与最终候选 `ee91acfa4` 上相同的 10 项离线回归均通过，
覆盖普通启动、受管 Plugin 准备失败释放、LSP 禁用、已安装 Package 拒绝旧
materializer、以及原生命周期 fence。Ruff 与三个生产文件的 mypy 通过。
Coding 减 32 行，Harness 增 18 行，系统生产 Python 净减 14 行。
该候选从 `d5bc5383c` 分出，尚未合并；目录内 27,303 行，归属合计 27,824 行。
[启动所有者](../../../../src/loushang/harness/session/bootstrap_construction.py)

## Session 工具与命令注册交接

Harness 复核 Catalog 交接后，将旧式直接调用提供的 Capability 装配归入同一份
已准入记录。基础工具与命令注册、Workspace 默认工具选择、Capability 图和
Worker 暂存均从这份记录取值。Coding 保留产品工具和注册槽的选用。

`c3b7293fc` 和 `0614d1c62` 的同组回归各通过 12 项，覆盖会话构造失败释放、
注册发布和三种失败回滚，以及 Worker 与 Package 选用拒绝。既有唯一构造入口
检查、Ruff 和定向 mypy 通过。Coding 减 6 行，Harness 增 7 行，系统生产
Python 净增 1 行。候选 Coding 归属 27,856 行。

另核对 Package 里只有单一 Harness 来源的 16 个转发模块。其中 14 个保有
明确的部分导出，另 2 个还含历史名称。整模块别名需要先确保这些旧导出边界。
[注册所有者](../../../../src/loushang/harness/session/tool_owner_binding.py)

## LSP 旧叶模块源文件退役

Coding 的生产入口直接导入 Workspace 的 LSP 所有者，删除原有 12 个重复
的转发源文件。现有兼容加载器继续解析旧叶模块路径，保留包已公开的对象及
导入时提供的子模块属性。静态类型检查使用 `loushang.coding.lsp` 的公开
入口或当前实现路径，旧叶路径只提供运行时兼容。

`df403c0cc` 与 `2c9321b63` 的同组 LSP、懒加载和架构边界回归各通过
106 项。两种导入顺序分别对照了 12 个旧路径、52 个包级导出、61 个叶级
导出和 97 个可序列化引用，导出清单、签名和 pickle 观察一致。Ruff、
定向 mypy、文档和依赖图检查通过。Coding 和系统生产 Python 各净减
36 行，Harness 持平。候选 Coding 归属 27,862 行。

## Worker 查询 Provider 声明

普通 Session 与显式查询沿原有 Worker 装配进入 Harness 的查询 Profile。
该 Profile 用同一份能力定义、Provider ID 和选用规则创建声明并约束授权。
Coding 提供产品 Profile、实现版本与原调用入口。

`1cd274843` 与 `957350b74` 上同组受管非 live 回归各通过 61 项。六种输入的
声明、拒绝、签名和 pickle 身份一致。Ruff 与定向 mypy 通过。Coding 减 10 行，
Harness 增 9 行，系统生产 Python 净减 1 行。候选 Coding 归属 27,898 行。
[共享查询 Profile](../../../../src/loushang/harness/worker/facet_owner.py)

## Package 选用后的数据资源编译

只读预览和 Session 启动各自在 Harness 根据已选用的 Base 路线直接调用
独立数据编译或 Base 扩展。Coding 原中间分派退出。原编译入口继续提供
产品选用策略和资源类型，预览与 Session 各自沿用原采集时点和出错处理。

`ddcf979e5` 和 `59d9715cd` 的同组 Package 用例各通过 4 项，覆盖预览、
普通启动、禁用 Base 和资源冲突。Linux Resume 首次输入用例各通过 2 项，
覆盖已完成提交和 Skill 变更。Ruff、定向 mypy 和架构依赖图通过。
Coding 减 16 行，Harness 增 20 行，系统生产 Python 净增 4 行。候选
目录内 27,387 行，目录外归属 521 行，合计 27,908 行，距目标 17,908 行。
[预览编译](../../../../src/loushang/harness/resource_catalog/bootstrap_projection.py)
[Session 编译](../../../../src/loushang/harness/session/bootstrap_construction.py)

### 当前源码余量

按 `59d9715cd` 的物理 Python 行扫描，Coding 目录内有 7,472 行导入、
1,208 行文档字符串、4,241 行空行及注释、5,665 行其余函数体语句和
8,801 行其余源码。分类按上述顺序排除重叠。`package` 的 5,597 行中
有 388 行函数体语句，`composition` 为 4,074 行中 1,230 行，`hosted`
为 3,228 行中 691 行。函数体包含委托语句，组件行数不能作为可迁移执行量。
即使假设移除全部导入和函数体语句，计入目录外归属仍有 14,771 行。下批需同时
核对共享记录的单一归属、同一产品绑定的重复声明，以及有明确替代入口的旧路径。

## Catalog 启动交接

Harness 的 `SessionStartupCustody` 将准备完成的 Base、兼容 Plugin、Capability、
Worker 和 Package 证据封装成一份记录。Session 复用现有准入和租约收尾流程，
Coding 启动删除了逐项重组这些证据的回调。直接构造 Session 的原有调用参数沿用
既有路径，同时提交这两套证据会在认领前拒绝并清理准备阶段的资源。

在 `e97876e22` 与 `d20e2077f` 上通过同一组定向入口复核 Catalog 交接顺序、
准备失败和构造失败的清理、LSP 与 Base 所有者发布、Worker 选用拒绝以及
Resume 运行时发布。迁移前 37 项通过，迁移后 38 项通过。新增项覆盖混用
两套证据的拒绝，并验证原管理根和启动租约释放。

本批 Coding 减 14 行，Harness 增 4 行，系统生产 Python 净减 10 行。
Coding 原装配回调退出 29 行，Session 直接调用兼容及交接接线净增 15 行。
候选目录内 27,403 行，目录外归属 521 行，合计 27,924 行，较固定基线少
31,543 行，距 10,000 行目标还差 17,924 行。P1–P4 整体验收和 Windows
原生验证仍待完成。
[启动所有者](../../../../src/loushang/harness/session/bootstrap_construction.py)
[回归用例](../../../../tests/coding/test_bootstrap.py)

## Workspace 语言服务器会话

Coding Capability Provider 直接启动 Harness Workspace 的语言服务器绑定。
原 Workspace 选择器、进程监督、JSON-RPC、文档版本和诊断所有者继续处理
启动、查询及退出。Coding 保留服务器准入、配置规则、Tool 文案和提示词。
原模块通过 SDK 兼容入口转发，其中 12 个模块与实际所有者共用同一对象。
13 个模块的导出清单、42 个公开对象及方法签名的前后对照一致，旧路径
pickle 往返与 Workspace 独立冷导入通过。
[会话绑定](../../../../src/loushang/harness/workspace/process/_lsp_binding.py)
[原入口](../../../../src/loushang/coding/lsp/_provider_api.py)

相对 `85f4f058a`，Coding 减 922 行，Harness 增 1,092 行，生产
Python 净增 170 行。Coding 新增 72 行生产源码，包含静态导出、
SDK 路由和直接调用接线。原实现已退出 12 个旧模块及 Coding 查询工具
实现，原工具描述继续保留。候选目录内 27,510 行（归属共 28,031 行），
比当前主线少 2,247 行。生产入口同组回归和冻结探针仍在运行。

固定到迁移前 `fd1350011` 的 Plugin 复验中，两项通过，进程中止恢复在原
20 秒子进程握手处超时。完整 Plugin 对照两侧仍在运行。

## Plugin 管理启动与 Session 租约

普通启动、配置的 Continuity 和管理命令直接使用 Harness Plugin 生命周期
绑定。原管理启动租约、Session membership、Owner 证据和变更投影继续使用
同一组既有对象。Coding 的原模块保留导出，六个迁移对象的签名与名义路径
对照一致，注解可解析，旧路径的 pickle 往返成功。
Harness 实现可在 Coding 未加载时独立导入。
[生命周期绑定](../../../../src/loushang/harness/session/plugin_lifecycle/_coding_lifecycle.py)

相对 `fd1350011`，Coding 减 111 行，Harness 增 182 行，系统生产
Python 净增 71 行。原兼容模块保留 114 行，公共导出表一致。Plugin 架构
检查通过 10 项，生命周期和管理回归的同组迁移前后运行仍在进行。
与该组件独立的候选 Goal、冻结来源和 HarnessWork 回归已通过 97 项。
目录内 28,432 行，加目录外 521 行共 28,953 行，较当前主线少 1,325 行。

## 会话资源刷新与退役

Harness Session 在原刷新入口读取当前 Capability 和 base 管理租约，先检查
是否需要重启，再重载设置与 Package 资源根。退役由同一 Session 入口调用既有
所有者关闭程序，继续按原顺序保留失败后可重试的资源。Coding 提供诊断和产品绑定。

刷新与重启的同组用例在迁移前后各通过 8 项，冻结退役回归通过 120 项，覆盖
关闭顺序、部分失败、取消与重试。相对此前候选，Coding 减 11 行、Harness
增 16 行，生产 Python 净增 5 行。公开入口和兼容适配增加 0 行。
[会话所有者](../../../../src/loushang/harness/session/_resume_continuation.py)

[交付 PR #962](https://github.com/zhnt/loushang/pull/962) 已合并到
`781ce661a`，38 项 Actions 检查通过，6 项由原路由跳过。控制工作树与
Harness 集成分支已同步。主线 Coding 归属 30,278 行，较冻结基线减
29,189 行，距 15,000 行还差 15,278 行。

## 会话运行所有者的预检与认领

Harness Session 按原顺序复核工作区见证、Package 选择及已激活的延迟
Capability，然后认领准备好的运行所有者。回执与认领均通过原会话的实时
Capability 读者取得证据。Coding 继续提供重启诊断策略与运行认领标识。
回执、撤销准入与冻结发布兼容共 59 项通过，Ruff 与定向 mypy 通过。

相对 `13e801c6d`，Coding 减 28 行、Harness 增 15 行，生产 Python
净减 13 行。目录内 28,554 行，加目录外 521 行共 29,075 行，距目标差
14,075 行。[会话运行预检](../../../../src/loushang/harness/session/_resume_continuation.py)

## Hosted Resume 读取与脱离 Writer

AppHost 的实时会话绑定负责检查关闭状态和原 Transcript 身份，并调用原
Transcript 读者。脱离控制器从原历史读取同一条 Resume 记录，在交接完成
后沿已经发布的实时绑定继续读取。两条路径沿用原记录摘要、尝试投影和
公开查询类型。脱离模型设置现在由同一控制器读取原 Plan、重验当前准入，
然后经 Harness 打开原 Writer。原设置提交、历史刷新和关闭继续复用现有所有者。

相对 `08f04ead4`，Coding 减 47 行、AppHost 增 12 行，生产 Python
净减 35 行。目录内 28,582 行，加目录外 521 行共 29,103 行，较固定基线
少 30,364 行，距目标差 14,103 行。原入口的 10 项迁移前用例、定向 Ruff
和 mypy 已通过。读取接管后，同组 10 项与另外 5 项存量输入查找均通过。
另两项 Hosted 模型设置用例在打开首个新会话时均达到原 60 秒时限。
迁移前版本 `08f04ead4` 的同组两个用例也达到原时限，超时发生在更靠后的
步骤。最终 Writer 提交的实时读取用例通过，脱离模型设置用例再次在首个
新会话打开时达到时限。完整模型设置路径的前后行为仍待核验。
另有两个定向探针通过，验证原 Plan、原事实输入与 Writer 句柄的传递，
以及当前准入失效时拒绝打开 Writer。
[实时读者](../../../../src/loushang/apphost/integrations/_session_projection.py)
[脱离控制](../../../../src/loushang/apphost/integrations/session_control.py)

## 普通与 Resume 启动回执

Harness Session 使用同一组已绑定的 Catalog、Worker 和发布证据生成普通
启动与 Resume 的装配回执。原生产入口覆盖的装配选择、准入撤销、提交前后
失败和取消场景在迁移前后同组各通过 75 项。
[回执观察与发布](../../../../src/loushang/harness/session/_resume_continuation.py)

## 交付分支的本地复核

交付候选 `67e71f939` 已推送。原 Hosting 检查通过 Ruff 和 41 个源码的
mypy，运行结果为 520 项通过、58 项跳过、2 项失败。两处失败分别是共享
LPAC 标识和 AppHost 模块的旧静态清单。修正清单后按原测试文件复测，
15 项通过。交付候选的 AppService 229 项、HarnessWork 54 项、Agent
167 项、Foundation 112 项、AppServer 910 项、文档检查 9 项与 CI 路由
150 项亦已通过。
在固定的交付候选上，原 Harness 五个失败项与兼容探针共 139 项全部通过。
原 Harness 完整回归仍在先前的固定工作树运行。

原 Linux Worker 产品 C54 通过 29 项与证据校验。C52 的本地 Make 入口
沿用 Linux Actions 原选择器，省去单独走 Windows 路线的两项用例。Linux
C52 复测通过 36 项，所需证据无跳过，证据清单校验通过。

Worker 默认禁用和依赖边界检查的主要扫描由 2,202 次语法解析合并为
1,061 次。原断言及允许清单沿用，单项复测通过。本机并行负载不同，
尚无可比的耗时结果。

## POSIX Worker 注册与围栏恢复

Package Product 统一绑定已注册尝试的租约维修、载荷维修、C5 结清和
启动围栏恢复，复用一份当前历史与载荷读取配置。原清理证据身份、已安装
原生闭包复核、历史保留与备份策略输入沿原链路使用。Coding 保留产品备份策略、
回执类型接线与原入口。孤儿审阅记录可由 Harness 冷加载，旧模块与 pickle
路径仍解析到同一个值。 [POSIX 恢复所有者](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)

相对 `6a4f9cc94`，Coding 减 63 行、Harness 增 62 行、生产 Python
净减 1 行。目录内 28,648 行，加目录外 521 行共 29,169 行，较固定基线
少 30,298 行，距目标差 14,169 行。迁移前后的同组 209 项回归一致通过，
另通过 C50、C54 架构检查及定向 Ruff、mypy。

## Windows Worker 离线阶段恢复

Package Product 统一装配阶段审阅、历史读者和原退休所有者，同一份历史读者
读取它们的结清证明。Coding 提供备份种类策略及原调用名。承诺无原生效果的
审阅记录和错误归入同一个共享组件，保留旧数据、类型注解和 pickle 路径。
迁移前同组 54 项通过。迁移后补齐冻结探针发现的历史构造注解，原路径、
冻结兼容和架构共 306 项通过，定向 Ruff、mypy 通过。
[阶段恢复绑定](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py)

相对 `73aa49315`，Coding 减 44 行、Harness 增 61 行、生产 Python
净增 17 行。Coding 目录内 28,711 行，加目录外 521 行共 29,232 行，
较固定基线少 30,235 行，距目标差 14,232 行。以上为本地验证，实际
Windows 宿主运行仍待原生平台证据。

## Worker Resume 原回执结清

Harness Session 的既有 Worker Provider 负责校验恢复意图与原回执的匹配、
保留原 C5 所有者和映射结清失败。待启动输入、会话装配及发布前的实际检查均
直接使用共享绑定。旧入口继续导出同一对象。迁移前后的 38 项回归均通过，
另通过 C50、C51、C54 架构检查及定向 Ruff、mypy。实现的语法树、三个生产
调用方的非导入代码、旧签名和 pickle 路径对照一致。
[Worker Provider](../../../../src/loushang/harness/session/_worker_provider.py)

相对 `b8e6d9518`，Coding 减 38 行、Harness 增 56 行、生产 Python 净增
18 行。Coding 目录内 28,755 行，加目录外 521 行共 29,276 行，较固定基线
少 30,191 行，距目标差 14,276 行。

## Linux 与 Windows Worker 启用决定

Package Product 的既有 Worker authority 持有两平台的决定读取、允许和撤销
所有者。普通操作员 CLI、Windows 回执以及 Linux 历史保留直接使用共享所有者，
沿用原选择复核、GC 围栏、原生事实读取和决定日志。Coding 保留产品命令、准入
与旧导入。两个旧入口的对象身份、方法签名、原模块和 pickle 一致。
[Worker authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py)

相对 `a8fdb51f6`，Coding 减 67 行、Harness 增 60 行、生产 Python 净减
7 行。Coding 目录内 28,793 行，加目录外 521 行共 29,314 行，较固定基线
少 30,153 行，距目标差 14,314 行。迁移前后的同组用例均为 7 项通过、
9 项跳过，另通过 C50、C54 架构检查及定向 Ruff、mypy。被跳过的宿主用例
仍需原生平台证据。

## Goal 历史来源与日志结清

HarnessWork 的既有 Goal Store 创建普通及仓库 Goal 使用的日志和 Transcript
读者，并直接创建冷读结果与需要重试的清理错误。冷读入口保留原日志路径、
持久所有者 ID、借用读者的边界与原关闭顺序。Coding 提供允许的历史策略、
选择证据解码与兼容入口。旧类型和函数与共享实现保持对象同一性。
[Goal Store](../../../../src/loushang/harnesswork/integrations/goal_store.py)

相对 `2794f4d67`，Coding 减 56 行、HarnessWork 增 65 行、生产
Python 净增 9 行。Coding 目录内 28,860 行，加目录外 521 行共 29,381 行，
较固定基线少 30,086 行，距目标差 14,381 行。冻结的迁移前后同组 49 项
通过。保留旧签名、名义路径、类型注解解析和 pickle，7 个源码文件的 Ruff
与定向 mypy 通过。

## Hosted Session 桥接与原始 Resume 查询

AppHost 的现有会话控制同时持有具名 Hosted Session 桥接和 Resume 输入
查询。Coding 保留产品 Goal 读入与旧 SDK 重导出。查询继续通过原作用域
检查、Transcript 记录映射和关闭门。两个旧会话类型的签名、模块、pickle
以及查询注解与日志名称对照一致。[会话控制](../../../../src/loushang/apphost/integrations/session_control.py)

相对 `b185ee9d2`，Coding 减 38 行、AppHost 增 50 行、生产 Python 净增
12 行。Coding 目录内 28,916 行，加目录外 521 行共 29,437 行，较基线少
30,030 行，距目标差 14,437 行。

交付验证同时定位到会话发布尚未装配时的清理回归。共享 Session 将未装配
的发布对象和读者初始化为空状态，保留底层原始失败及沙箱关闭顺序。主线
三个原测试通过，交付提交在相同三个用例均因缺少发布读者提前终止。修复
候选的清理和冻结发布回归共 123 项通过。固定交付提交的修复分支也通过
这 123 项，另两个代表性 lmux 用例在主线和修复分支均通过。原交付提交
`ba01a5d9e` 的完整 Coding 回归结束，4,360 项通过、24 项跳过、21 项
失败，另有 82 项被选择器排除。失败包括 16 项 lmux、2 项 LSP 输入及
3 项会话清理。两项 LSP 输入用例在独立正确的主线 editable 环境通过，
也在修复分支的独立复跑中按原时限通过。其余 14 项 lmux 按原选择器复跑，
9 项通过，5 项失败。失败集中在真实服务启动。用正确绑定到 `87a5e82bf`
的独立 editable 环境复跑两项代表用例时，带过期 trace 的服务启动同样没有
输出可解析的 JSON，空服务启动同样返回 `managed_storage_busy`。这两项
仍计入本地门槛。完整回归结束后，同两个用例在修复分支上独立复跑，
均按原时限通过。其余三项尚无对应的主线复测结果。完整回归的
21 个失败用例已在修复分支按原选择器串行复测，全部通过。修复分支文档检查、
150 项 CI 路由检查及定向 Ruff、mypy 均通过。AppHost 已有检查清单移除两个
已经迁走的路径，新位置已由原 AppHost 目录覆盖。复跑通过 Ruff 和 184 个
源码文件的 mypy。AppHost 回归在 `690c58793` 结束，共 3,255 项通过、
23 项跳过、2 项失败。Hosted 用户选择的混合工具变体触发原有异步时限，
同一修复分支定向复跑时三个变体均通过。另一项为 A0.4 静态清单仍指向
已迁出的身份协议值。现有清单已对新模块逐项核对 `SessionIdentityV1`
和 `SessionScopeV1`。最新候选和交付分支的定向架构复测均通过。交付
分支的 G8、G9、G10 用例及清单核验依次通过 20、16、15 项，G10 的
Linux 已安装 canary 也通过。随后 Harness 门槛的原有 lint 清单发现一条
保留的恢复探针别名和三处测试导入顺序，修复已推送。复跑通过 Ruff 和
1,066 个文件的 mypy，Harness 运行时回归仍在进行。

## Hosted 快照与事件契约

AppHost 的现有投影组件同时持有快照、事件的记录定义和入参检查。
Coding 的 Hosted Session 继续提供产品呈现输入，并从原 SDK 路径重导出
两个记录。构造签名、字段、名义模块、注解及 pickle 对照一致，AppHost
投影可冷导入。17 项 AppService 适配和 G11 依赖检查通过。
[投影所有者](../../../../src/loushang/apphost/integrations/_session_projection.py)

相对 `bec93d890`，Coding 减 23 行、AppHost 增 36 行，生产 Python
净增 13 行。兼容成本包括原类型重导出和可解析注解所需的协议类型。
目录内 28,954 行，加目录外 521 行共 29,475 行，较基线少 29,992 行，
距目标差 14,475 行。

## Package 与 Resume 的 SDK 导入路由去重

63 对 Package 路由和 7 对 Resume 路由共用各自的模块目标声明。
现有 Harness SDK 导入器继续接收相同路由。对照迁移前的完整映射，
85 条根路由、2 条所有者覆盖和 154 条别名的键和值均一致。逐对导入
证明组件路径、旧扁平路径和实际所有者均返回同一模块。24 项公开导出
和 SDK 预热回归通过。[路由表](../../../../src/loushang/coding/_compat/root_names.py)

相对 `0bd3e9262`，Coding 与全系统生产 Python 均净减 58 行，Harness
增量为 0。目录内 28,977 行，加目录外 521 行共 29,498 行，较固定基线
少 29,969 行，距目标差 14,498 行。

## Fenced Package 状态打开与备份拓扑

普通会话打开 fenced Product、插件管理打开状态，均经 Package Product
绑定同一份 Worker opt-in、GC、desired、管理恢复与私有数据日志。备份
拓扑的文件名、格式、边界及版本摘要也由 Package Product 固定。Coding
继续提供允许的备份类型，并保留原状态打开入口。现有 epoch 及日志所有者
继续执行原重验、恢复和锁顺序。
[状态绑定](../../../../src/loushang/harness/package_product/_coding_product_state.py)
[备份拓扑](../../../../src/loushang/harness/package_product/_backup_topology.py)

相对 `ace07b6de`，Coding 减 26 行、Harness 增 93 行，生产 Python 净增
67 行。保留状态记录名义身份、原打开入口和拓扑测试入口。目录内 29,035 行，加目录外
521 行共 29,556 行，较基线少 29,911 行，距目标差 14,556 行。
四个源文件定向类型检查通过。两个旧 SDK 对象的签名、名义模块、注解解析
和 pickle 往返一致。Harness 状态绑定可独立冷导入。
迁移前后各通过同一组 84 项拓扑、确认和删除回归。
三项 Resume 原入口回归通过，覆盖既有及新 epoch 的恢复前准入撤销，以及
备份 GC 围栏后、发布前的准入撤销。

## 双平台 Worker 会话图准备

普通 Session 启动经原 Worker 选择把 Product 回执所有者、暂存输入类型和
错误类型交给现有 Harness Session Worker Provider。其固定绑定选择对应的
原生准备、清理任务和关联标识。Windows 在准备原生资源前复核原 C5 恢复状态
并要求精确回执所有者。Coding 继续提供 Worker 准入与产品能力 Profile。
原两份会话图装配退出，公开准备入口沿用原绑定对象与参数。
[会话图准备](../../../../src/loushang/harness/session/_worker_provider.py)

相对 `21fe1b72c`，Coding 减 24 行、Harness 增 40 行，生产 Python 净增
16 行。原兼容入口保留两条策略对象引用和 Windows C5 测试错误构造器。
目录内 29,061 行，加目录外 521 行共 29,582 行。较固定基线少 29,885 行，
距目标差 14,582 行。迁移前后的六组探针轨迹一致，包括非法图代次、Windows
C5 未结清拒绝和成功交接。两个旧准备入口的签名相同，关联标识、原生准备
函数和清理任务标签保持原值。探针在原生执行边界注入结果。
基线及候选同组 31 项既有回归通过，各跳过 1 项。候选额外通过 C54 架构
检查。三模块定向类型检查通过。Windows 原生执行仍需既有平台验收。

## 插件启用状态兼容协调

普通会话准备、configured Continuity 和插件管理 CLI 直接调用 Package
Product 的同一兼容绑定。现有 Plugin Management capture 按原锁顺序读取
desired 与 migration 日志，现有 Config registry 持有设置所有者缓存、写入
围栏及逐请求发布。原 Coding 写入器、注册表及固定 capture 绑定的执行体退出。
CLI 与启动选择继续由 Coding 提供。旧扁平和组件路径指向同一模块，生命周期
门面保留三个原绑定。[兼容协调绑定](../../../../src/loushang/harness/package_product/_coding_plugin_enablement.py)

相对 `b0e37a295`，Coding 减 160 行，Harness 增 191 行，生产 Python 净增
31 行。兼容适配为两条路由及三个生命周期重导出。目录内 29,085 行，加目录外
521 行共 29,606 行，较固定基线少 29,861 行，距目标差 14,606 行。
六个原接口的签名、类型注解、名义模块及 pickle 往返对照一致。Harness
实现可独立冷导入。两个既有架构检查及两源文件定向类型检查通过。
候选 FIFO 回归触发 20 秒子进程时限。用相同生产读入口进行成对冷启动，
两侧均耗时约 46 秒并以相同的 unsafe 异常拒绝 FIFO；包导入约 38.6 秒
和 38.8 秒。独立的设置冷读取修复保留原用例时限。

修正候选工作树的 editable 安装后，原报失败的 11 项插件生命周期用例中
9 项通过。两项跨进程用例在基线和候选均触发 20 秒握手时限。使用原测试
子进程和独立私有 workspace 运行同一 product-hold 路径，带导入计时的
基线和候选分别耗时 23.44 秒和 22.38 秒，并发布相同的四个租约字段。
仅运行这两项候选测试时仍复现原时限。原用例时限和 Windows 平台验收
口径保持。

## Worker 历史保留证明与注册后恢复

原 Coding 检查点、POSIX 回收历史和注册后恢复入口继续使用同一调用合同。
Package Product 统一提供检查点命令、快照历史读者、保留证明和 Linux
注册后恢复绑定。Coding 提供产品准入、备份证明及运行权威输入。历史与恢复
沿用原持久记录、锁和清理顺序。[历史保留](../../../../src/loushang/harness/package_product/_linux_worker_history.py)
[注册后恢复](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)

相对 `396152eb6`，Coding 减 109 行，Harness 增 205 行，生产 Python 净增
96 行。原固定绑定执行体退出，保留原 SDK 入口和名义身份。目录内 29,245 行，
加目录外 521 行共 29,766 行。较固定基线少 29,701 行，距目标差 14,766 行。
基线和候选的相同 103 项回归通过，候选额外两项既有架构检查通过。15 个旧
SDK 对象的签名、名义模块、类型注解解析结果和适用的 pickle 对照一致。
Harness 可独立冷导入，两条产品路径复用同一历史快照实例。P1–P4 端到端验收
及本机未运行的原生平台验证仍待完成。

## Worker 两平台载荷与原生准备绑定

原普通 Session 的 POSIX 和 Windows 准备入口从 Package Product 获得固定载荷、
C5、Supervisor 和 Windows 启动意图绑定。Windows 继续共用原 payload program、
历史读者和意图存储。Coding 提供当前候选回执类型、证据、启动门、provisioning
以及载荷限额；原两套 SDK 路径与生产准备引用同一实例。
[POSIX 载荷与日志](../../../../src/loushang/harness/package_product/_posix_worker_journals.py)
[Windows 载荷](../../../../src/loushang/harness/package_product/_coding_windows_worker_recovery_inventory.py)
[原生准备](../../../../src/loushang/harness/package_product/_worker_product_authority.py)

相对 `292432e3e`，Coding 减 68 行、Harness 增 129 行、生产 Python 净增
61 行。两个原 SDK 门面保留别名与反射能力，保留原生限额的产品输入；旧固定绑定
执行体退出，未新增平行载荷存储。Coding 目录内 29,354 行，目录外 521 行，归属
共 29,875 行，较固定基线少 29,592 行，距目标差 14,875 行。七个载荷方法的签名、
名义身份和 pickle 表现一致。七模块定向类型检查通过，Windows 载荷所有者可独立
冷导入。原 Windows 冻结探针使用已退出的收据注入点，迁移前后均因该注入点失败。
改用实际收据所有者后，前后 124 组实际轨迹全部一致，候选 124 项原冻结断言
全部通过。两侧另各通过 161 项既有回归，候选追加两项架构检查通过。Linux 原生
Host 用例按现行选择器跳过，Windows 原生平台验收仍待完成。

## Windows Worker 崩溃结清及两平台 C5 状态

Package Product 持有 Windows 崩溃恢复的固定组装、原审查值和两平台 C5 状态
入口。崩溃恢复仍经同一 native cleanup、Supervisor、Package lease 和 payload
retirement 所有者，沿用原锁顺序。Coding 继续提供当前 Product 的 cleanup
evidence 和 stage-retirement 准入。普通 Worker 准备和 POSIX 注册后恢复
直接打开共享 C5 Store。Windows 历史读取直接复用原两类 Windows Journal。
[Windows 恢复组装](../../../../src/loushang/harness/package_product/_coding_windows_worker_recovery_inventory.py)
[POSIX C5](../../../../src/loushang/harness/package_product/_worker_history_access.py)
[Windows C5](../../../../src/loushang/harness/package_product/_coding_windows_worker_activation_state_journal.py)

相对 `7fa086088`，Coding 减 88 行、Harness 增 125 行、生产 Python 净增
37 行。其中 C5 兼容入口占 17 行，Windows 崩溃审查的两条旧路径继续提供
原嵌套类型注解。Coding 目录内 29,422 行，目录外 521 行，归属共 29,943 行，
比固定基线减 29,524 行，距目标差 14,943 行。13 项 SDK 签名、可解析注解、
名义身份和 pickle 往返一致，Harness 执行体可独立冷导入。11 个模块的定向类型
检查通过。迁移前后相同的 8 项定向回归通过，包括崩溃审查、锁内 lease 修复、
原生结清模拟与回执读取。候选追加的 2 项既有架构检查通过。原生 Windows 用例
在两侧均跳过，Windows 原生运行及 P1–P4 整体验收仍待完成。

## Worker 七条持久日志的固定绑定

普通候选、原生 Worker CLI 与离线恢复直接取得既有 Harness Journal。POSIX 侧
包含 opt-in、回执、C5、启动门、Supervisor，Windows 侧包含 opt-in 与回执。
沿用同一 retained reader、记录 codec、Product 访问与 GC 围栏。Coding 继续提供
候选选择、准入和 Profile。各日志类的两个原 SDK 路径共用同一实现。
[POSIX 启动门与 Supervisor](../../../../src/loushang/harness/package_product/_posix_worker_journals.py)
[POSIX 回执访问](../../../../src/loushang/harness/package_product/_worker_history_access.py)
[Windows opt-in 和回执](../../../../src/loushang/harness/worker/history/_windows_record_journals.py)

相对 `7350c9052`，Coding 减 160 行、Harness 增 198 行、生产 Python 净增
38 行。已退出七处 Coding 日志执行或固定绑定，六个独立兼容模块共 103 行，
原回执模块保留共享类的引入。Coding 目录内 29,510 行，目录外 521 行，归属共
30,031 行，较固定基线减 29,436 行，距目标差 15,031 行。

原 POSIX opt-in 和回执及受控 Windows 的相同 265 项用例在迁移前后通过。八项
启动门冻结探针改在实际激活日志绑定处注入故障后通过。Supervisor 的 changed-scope
冻结探针在迁移前后均多观察到一次 Store 身份读取，原断言保留。八个 SDK 名称的
签名、注解、codec 类型、旧模块身份及适用的 pickle 一致。24 个模块的类型检查
通过，Harness 日志可以独立冷导入。Windows 原生执行与 P1–P4 整体验收仍待完成。

## 普通启动与首条 Resume 输入的批准目录

Harness Approval 持有会话批准目录的稳定身份与原生准备。普通启动、首次 Resume
输入和后续交接走同一目录计算；Harness Session 在首输入确认时准备目录后调用原
Definition 与 Component 日志校验。产品仍提供受审批准入和 Capability 集合。
现有 POSIX 私有权限、Windows 私有子目录、无 Plugin 分支和原结清先后顺序沿用。
[原生批准目录及日志](../../../../src/loushang/harness/approval/_plugin_resume_parents.py)
[首输入结清](../../../../src/loushang/harness/session/_resume_continuation.py)

相对 `b8f6ef8be`，Coding 减 33 行、Harness 增 49 行、生产 Python 净增 16 行。
两条旧函数导入通过 6 行显式重导出保留同一实现，删除 Coding 的目录准备与结清包装。
目录内 29,670 行，加目录外 521 行共 30,191 行，较固定基线少 29,276 行，距目标
15,191 行。两套导入的名义身份、签名、注解、pickle 和固定会话相对路径一致。
六个模块的定向类型检查通过，Harness Approval 冷导入无需加载 Coding。
`ba01a5d9e` 与 `044f16942` 上同一 110 项回归均通过，覆盖首输入、批准日志及
85 组受控 Windows 目录行为。Windows 原生运行仍待验证。

## Plugin 进程启动标识与 Session 租约

普通 Session 构造、配置式 Continuity 与管理 CLI 共用 Session Plugin Lifecycle 的
进程启动标识、启动租约、成员策略和 Host 退役策略。配置式 Continuity 与 CLI
直接取得同一启动对象。继续复用 Package Product 的启动租约恢复和持久化实现。
Coding 提供首次启用的产品准入、策略、会话名义类型和现行 SDK 入口。
[共享进程与成员状态](../../../../src/loushang/harness/session/plugin_lifecycle/_coding_owner_generations.py)
[产品生命周期入口](../../../../src/loushang/harness/session/plugin_lifecycle/_coding_lifecycle.py)

相对 `ba01a5d9e`，Coding 减 36 行，Harness 增 53 行，系统生产 Python 净增
17 行。三个原私有绑定名称继续导出既有对象，旧路径无需新模块；本批迁移了
原启动绑定的唯一执行体。Coding 目录内 29,703 行，加目录外 521 行共 30,224 行，
比固定基线少 29,243 行，距目标 15,224 行。

相同的 7 项生产入口用例在迁移前后通过，覆盖进程互斥与重试、最后租约释放、
启动锁故障、显式准备，以及 Continuity 和 CLI 的管理启动清理。现有 10 项
PLC9A1 架构回归通过。19 项成对观察一致，包括两套导入、可解析注解、
原有未解析注解、签名、字段、适用的 pickle 和共享启动对象。冷导入共享执行体
无需加载 Coding。Windows 原生证据及 P1–P4 整体验收仍待完成。

## POSIX 插件私有归档、删除、恢复与回收

原 `plugin private-data` CLI 和备份 SDK 调用 Harness Package Product 的
归档读者、删除日志、恢复和过期回收。四条链路共用原安装根、归档编解码、离线围栏、
确认记录和重放逻辑。Coding 继续提供备份写入准入、工作区应用入口和操作员策略。
[归档与备份读取](../../../../src/loushang/harness/package_product/_coding_posix_private_archive.py)
[删除](../../../../src/loushang/harness/package_product/_coding_posix_private_deletion.py)
[恢复](../../../../src/loushang/harness/package_product/_coding_posix_private_restore.py)
[过期回收](../../../../src/loushang/harness/package_product/_coding_posix_private_expiry.py)

相对 `aa3d715a2`，Coding 减 485 行、Harness 增 574 行、生产 Python 净增 89 行。
14 条兼容映射覆盖两套旧路径，18 个 SDK 对象的签名、注解、字段和适用的 pickle
对照一致。Harness 可独立加载回收执行器。Coding 目录内 29,739 行，加目录外
521 行共 30,260 行，比主线少 7,330 行，比固定基线少 29,207 行，距目标 15,260 行。

## Worker 原生发行物审查、批准、安装及读回

原 Linux Worker CLI 和 Windows 候选 CLI 直接调用 Harness Package Product 的
发行物审查、批准和安装入口。运行时从同一组件重新读取原生闭包，现有批准 Journal
继续持有决策代次与撤销，原生安装继续校验保存的 Wheel 和当前宿主材料。Coding
保留 Worker 选择、产品准入和激活策略。旧扁平和组件 SDK 路径指向同一对象。
[Linux 已安装发行物读者](../../../../src/loushang/harness/package_product/_coding_worker_installed_native.py)
[Windows 发行物审查](../../../../src/loushang/harness/package_product/_coding_worker_windows_backend_release.py)
[Windows 原生安装与重开](../../../../src/loushang/harness/package_product/_coding_worker_windows_installed_backend.py)

迁移前后相同的 245 项候选检查、DTO、批准与读者合同全部通过。修复了通过组件路径
首次导入时旧类型注解无法解析的问题，并保留冻结 pickle。相对 `07f8b2120`，
Coding 减 565 行、Harness 增 651 行，生产 Python 净增 86 行。与上一批旧安装
迁移合计 Coding 减 1,423 行。目录内 30,224 行，加目录外 521 行共 30,745 行，
比主线少 6,845 行，比固定基线少 28,722 行，距目标 15,745 行。

跨进程 CLI 恢复在迁移前、后均于同一个 `review-empty-payload-debt` 命令
触发原有 30 秒时限，未调整测试超时。补充冻结探针在迁移前有 67 项 Windows
发行物保管差异，包含旧 Wheel 成员及摘要，Linux 发行物保管探针在该轮通过。
冻结数据继续保留，Windows 原生执行尚待平台证据。
使用独立私有工作区从原生产 CLI 复验空暂存目录。迁移前后的审查、拒绝过期计划、
修复、重放、再次拒绝均符合相同合同，两侧均验证暂存目录仅在修复成功后退出，
重放返回同一回执。五条命令耗时分别为 41.40、37.52、36.38、36.18、34.39 秒，
以及 46.09、67.53、55.32、57.04、53.67 秒。这组实测覆盖空暂存目录路径。
两项 Worker 架构清单检查在迁移前也有路径差异。按实际引用更新精确清单后均通过，
原 Hosting 检查改用现有实现路径，Actions 语法验证通过。

## 已部署旧安装的审查、接纳与快照重放证据

原 Package Cutover CLI 读取第一道围栏下的不可变快照。Harness Package Product
持有旧配置投影与分类、安装和移除历史清点、四路审查、接纳回执及已接纳 Source 的
消费证据。复用已有快照读者、接纳 Journal 和 Source 重放协议；Coding 继续提供
当前设置、安装准入、内置插件策略及产品启动工厂。现行 CLI 仍可读取这里的旧记录，
因此本批保留旧格式、数据路径和两套 SDK 导入路径。
[快照证据入口](../../../../src/loushang/harness/package_product/_coding_legacy_snapshot_member.py)
[已接纳 Source 的消费证据](../../../../src/loushang/harness/package_product/_coding_legacy_source_consumption.py)
[Package Cutover CLI](../../../../src/loushang/coding/cli/package_cutover.py)

相对 `471489fd4`，Coding 减 858 行，Harness 增 1,054 行，生产 Python 净增
196 行。40 条旧路径映射复用现有 SDK 导入器。62 个 SDK 对象的签名、注解、
名义身份和适用的 pickle 对照一致，Harness 可独立加载 Source 消费执行体。目录内
30,789 行，加目录外 521 行共 31,310 行，比主线少 6,280 行，比固定基线少
28,157 行，距目标 16,310 行。现有 Windows 路由的路径随原执行体迁移，路由回归
105 项通过，Actions 语法检查通过。该原生 workflow 仍处于既有暂停状态。

## Package Product 私有数据根与 Windows 恢复

原 `plugin private-data` CLI 和 Windows candidate SDK 继续选择各自的平台入口，
直接绑定 Harness Package Product 的删除、恢复和过期回收执行器。共享组件持有安装根
代次、归档编解码、原生回执及历史读取。恢复和过期回收沿用原 Product 离线围栏、
状态描述符和原生交易，过期回收仍借用 Restore 的交易。Coding 保留备份类型准入、
操作员策略和平台选择。原记录路径和两套 SDK 导入仍可访问同一实现。
[安装根与代次](../../../../src/loushang/harness/package_product/_coding_private_installation.py)
[Windows 恢复交易](../../../../src/loushang/harness/package_product/_coding_windows_private_restore_journal.py)
[过期回收交易](../../../../src/loushang/harness/package_product/_coding_windows_private_expiry_journal.py)
[Coding CLI 操作员入口](../../../../src/loushang/coding/cli/plugin_private_data.py)

14 个旧模块的 29 个 SDK 导出已对照签名、可解析注解、名义身份及适用的 pickle
往返。冷启动加载 Harness 执行器时无需导入 Coding。相对 `890d8f9bd`，Coding
减 1,127 行，Harness 增 1,348 行，生产 Python 净增 221 行。28 条兼容导入映射
复用现有 SDK 导入器并覆盖旧扁平和组件路径。归属迁移沿用同一个执行体。
Coding 目录内 31,647 行，目录外归属 521 行，共 32,168 行，比主线少 5,422 行，
比固定基线少 27,299 行，距目标 17,168 行。

原生归档替身和过期回收投影的 43 项冻结场景通过，16 个受影响模块的定向
mypy 检查通过。Windows 的路径选择跟随同一执行体，现有 Windows 任务、平台和
测试范围沿用，路由回归 105 项通过，Actions 语法检查通过。当前 PR 路由暂停
Windows Shell workflow，Windows 原生运行仍待独立平台验收。
另将早先迁移的历史 Resume 组合证据类型归入 Transcript 记录，消除
Transcript 到 Session 的导入。原类型身份和 pickle 往返不变，原共享组件无环用例
和三项历史证据读写用例均通过。

## Continuity 导入暂存与启动绑定

原 `bind_coding_configured_continuity` 入口继续选择产品 Provider、权限和路径。
原导入链的暂存、恢复准备与清理由 Harness Session 持有。同一组件拥有绑定预留、
释放及安装状态布局，旧入口继续提供原 SDK 名义身份与序列化路径。
[Harness Session 执行入口](../../../../src/loushang/harness/session/_coding_continuity_lifetime.py)
[Coding 配置绑定](../../../../src/loushang/coding/composition/continuity.py)

26 个 SDK 对象的名义身份、适用的签名、字段、注解和 pickle 往返与迁移前一致。
独立导入 Harness 实现不加载 Coding。相对 `4f08c7840`，Coding 减 124 行，
Harness 增 196 行，生产 Python 净增 72 行。归属迁移沿用同一个执行体。
目录内为 32,774 行，目录外归属 521 行，共 33,295 行，比主线少 4,295 行，
比固定基线少 26,172 行，距 15,000 行还差 18,295 行。

迁移前 88 项通过、1 项跳过，候选附加四项现有架构契约后 92 项通过、1 项
跳过。工作区丢失并重新绑定用例在两侧均触发既有 15 秒超时，候选在模拟目录
丢失后超时，迁移前在重新绑定后超时。完整场景仍待独立复测。

## 显式 AppHost Product 接管与 canary 结清

原 `loushang apphost canary` 入口仍注入原生进程宿主。已选 Product 的
接管、注册、显式组合构造、rollback latch 和关闭报告由 AppHost 持有。
Harness Worker 持有有界 readiness 记录。Coding 的普通 Worker 准入与
CLI 平台选择仍使用原 Profile 和公开入口。
[显式产品接管](../../../../src/loushang/apphost/integrations/_coding_explicit_product.py)
[显式 runtime 构造与回滚](../../../../src/loushang/apphost/integrations/_coding_explicit_composition.py)
[canary 执行](../../../../src/loushang/apphost/integrations/_coding_explicit_canary.py)
[原 CLI 绑定](../../../../src/loushang/apphost/integrations/_coding_explicit_canary.py)

31 项 SDK 公开入口对照一致，包括固定字段、适用的 pickle 往返、
可解析注解和默认进程工厂。两侧 51 项非 live 合同用例通过。原生 CLI
固定时限在迁移前和候选均触发。候选从同一 Linux 生产 CLI 在私有目录
完成 enable/run/rollback/status，耗时分别为 43.42、37.88、30.34、
27.15 秒。启用及运行代次为 1，运行返回 posix-process-group-v1，
并观察到 published/exited/closed；回滚及读回代次为 2。既有 30 秒
原生门禁保持，候选在本工作树的独立 editable 环境下通过原门禁用例。
Windows 原生仍待验收。上一批 Hosted 历史 75 项通过，跨进程 Writer
用例的 20 秒时限在迁移前及候选的原入口复现。

七项历史架构检查复验通过。精确检查追踪真实的 Worker 消费者及
AppHost 反向依赖，删除已经迁走的 Coding 路径，并核对现有绑定的
导入模块。共享实现未增加新的门禁、用例或平台。
独立安装候选重跑先前受 editable 来源影响的 18 项 Arch／LSP 用例，全部通过。

相对 `47a7f7a0c`，Coding 减 507 行、AppHost 增 586 行、Harness
增 36 行，系统生产 Python 净增 115 行。Coding 目录内 32,898 行，
目录外归属 521 行，共 33,419 行。比主线少 4,171 行，比固定基线少
26,048 行，距目标差 18,419 行。

## Hosted 作用域与只读 Resume 历史

Hosted 创建、历史候选和发现继续通过原 Coding Catalog 入口。AppHost 持有
原作用域、记录身份、工作区指纹与 transcript 路径规则。Hosted 与原生历史
界面的模型结果观察使用同一 Harness 读者。Session 持有有界历史快照、
选中路径和模型事实关联，Coding 传入原识别 Profile 与 composition
证据，并提供原界面呈现。
[Hosted 持久身份](../../../../src/loushang/apphost/integrations/_coding_hosted_identity.py)
[有界历史读取](../../../../src/loushang/harness/session/_coding_resume_history.py)
[模型结果观察](../../../../src/loushang/harness/session/_coding_resume_model_outcome.py)
[原 Hosted 入口](../../../../src/loushang/coding/hosted/catalog.py)

迁移前 69 项 Hosted、AppService 与历史用例通过。18 项旧 SDK 路径、
名义身份、签名、注解和适用的 pickle 往返对照一致。候选的定向回归
单独记录，完成前仍保留原 PR fast 路线。

相对 `96737bb93`，Coding 减 130 行、Harness 增 148 行、AppHost 增
102 行，系统生产 Python 净增 120 行。Coding 目录内 33,405 行，目录外
归属 521 行，共 33,926 行。比主线少 3,664 行，比固定基线少
25,541 行，距目标差 18,926 行。

## Windows Worker checkpoint 与六类历史基座

Harness Package Product 持有原源文件捕获、六类语义基座、引用闭包、
checkpoint 与 cutover 的记录和读写绑定。保留原共享 history wire、持久回执、
锁围栏、阶段文件重放及 cutover 校验。Coding 向共享实现提供受保护的恢复清点、
备份观察、native approval Journal 和实际 GC 准入。运行时还没有切换到该
cutover 读写链，这批验收的是既有 SDK 和历史文件合同。
[checkpoint 与发布绑定](../../../../src/loushang/harness/package_product/_coding_windows_worker_checkpoint.py)
[保留历史读回](../../../../src/loushang/harness/package_product/_coding_windows_worker_persisted_bases.py)
[cutover 记录](../../../../src/loushang/harness/package_product/_coding_windows_worker_history_cutover_record.py)

迁移前 47 项 Linux 用例通过，候选 75 项通过。覆盖六类基座、
checkpoint/旧 cutover 解析、拒绝篡改的记录与不完整历史、引用观察和 launch
intent。Windows 原生验收保留至既有平台路线。

相对 `9a401bea6`，Coding 减 610 行、Harness 增 845 行、系统生产 Python
净增 235 行。11 个旧模块的两套导入路径共用原 SDK 别名表，3 个配置模块
保留原入口和必要的可解析注解。目录内 33,535 行，目录外归属 521 行，
共 34,056 行。比主线少 3,534 行，较固定基线少 25,411 行，距目标差
19,056 行。此批记作归属迁移，无重复执行体净删除。

## Windows Worker 恢复清点、launch intent 与状态日志

原 Worker 准备入口写入共享 launch intent，离线恢复和预留审查从同一
Package Product 组件读回该记录。Harness 持有恢复 attempt、孤立租约、快照、
GC 引用和 C5／Supervisor Journal 类型与绑定。Coding 提供原 opt-in 与
receipt Journal、备份准入和当前绑定的退休证明。保留原回执大小限制、
先写意图后取得原生效果的顺序、读取围栏和失败路径。
[恢复清点与持久记录](../../../../src/loushang/harness/package_product/_coding_windows_worker_recovery_inventory.py)
[launch intent 的记录与编解码](../../../../src/loushang/harness/package_product/_coding_windows_worker_launch_intent.py)
[原 Worker 准备入口](../../../../src/loushang/coding/package/product_worker_session_composition.py)

基线 58 项用例通过，候选扩充受影响日志的既有测试后 66 项通过、1 项跳过。
对照覆盖 intent 读写、预留/退休、恢复清点和保留历史。Windows 原生验收
保留至既有平台路线。两套旧 Journal 模块路径指向实际 Harness 实现，其他
旧入口保留类型身份和原注解命名空间。

相对 `ec06bed29`，Coding 净减 222 行、Harness 增 336 行、系统生产 Python
净增 114 行。目录内 34,145 行、目录外归属 521 行，共 34,666 行。较
`87a5e82bf` 主线少 2,924 行，较固定基线少 24,801 行，距目标差
19,666 行。较迁入 Resume 前的 `8e959abc6` 累计减 1,002 行。

## Windows Worker 清点、审查与退休

原离线清点入口直接调用 Harness Package Product 绑定的 payload 清单读者。
完整、部分、崩溃和未启动四路退休使用同一组件持有的记录、审查和执行绑定。
原 Worker History 编解码、平台回执 I/O 及现有退休执行体复用，Coding 提供
已选 Product 的历史清单和预留记录类型。清点仍只返回观察，退休继续在原锁内
重验审查、读回写入意图和重试，恢复清点取得当前绑定的四路证明。
[退休执行绑定](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py)
[清点读者](../../../../src/loushang/harness/package_product/_coding_windows_worker_payload_inventory.py)
[原 SDK 退休入口](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py)

迁移前 76 项 Linux 可运行用例通过，候选合并额外四个文件共 94 项通过。
14 个旧路径公开对象的导出、名义身份、签名、注解、数据字段和适用的 pickle
往返对照一致。原生 Windows 验收保留至既有平台路线。

Windows 批次 Coding 减 170 行、Harness 增 237 行、系统生产 Python 净增
67 行。另有上批 Resume 中两处相对导入切至 Harness，Coding 增 3 行。
相对 `5deeb1e7c` 合计 Coding 减 167 行。目录内 34,367 行，目录外归属
521 行，共 34,888 行，较主线少 2,702 行，较固定基线少 24,579 行，
距目标差 19,888 行。原 SDK 薄入口保留，payload 清点旧执行体退出 Coding。

## Resume 首条输入的持久记录与历史投影

Session Manager、Hosted、普通 Worker 和 Resume 继续从原生产入口运行，直接
调用 Harness Transcript 的 V1/V2 attempt、首条输入 binding、选中路径投影与
持久输入查询。接收方沿用现有记录编解码、路径证明和有界查询，Session 的
Composition Evidence 持有历史 set 身份。Coding 的组合选择、产品准入和插件
效果策略仍由原入口提供。
[Session Manager 生产调用](../../../../src/loushang/coding/session/manager.py)
[Hosted Resume 生产调用](../../../../src/loushang/coding/hosted/resume.py)
[Harness Transcript 记录与投影](../../../../src/loushang/harness/transcript/_coding_resume_projection.py)
[历史组合身份](../../../../src/loushang/harness/session/composition_evidence.py)

冷加载 Harness 时不载入 Coding。38 个公开类与函数的名义身份、签名、
可解析注解和 pickle 往返与基线一致。原六个模块退出 Coding 执行树，两组
历史导入路径通过既有 SDK 兼容表指向相同模块。

相对 `8e959abc6`，Coding 减 613 行，Harness 增 734 行，系统生产 Python
净增 121 行。兼容表替换六条旧路由并新增六条现用模块别名，Coding 净增
6 行路由。Coding 目录内 34,534 行，目录外归属 521 行，共 35,055 行。
较 `87a5e82bf` 主线少 2,535 行，较固定基线少 24,412 行，距目标差
20,055 行。Coding 内依赖从 108 条变为 107 条，退出 Package 到 Resume
的依赖。该批属于职责迁移，重复执行体净删除量为零。

## Plugin Session 所有者证据与结清

普通 Plugin Session 通过原 Coding 生命周期入口取得同一 Harness Session 租约。
Harness Session 直接持有成员身份域、所有者证据日志及退休和直接 Host 结清绑定。
沿用原锁、精确实例族重放和最后一个成员释放的顺序。Coding 提供启动准入、
布局、错误映射和产品实例选择。两条旧证据模块路径均解析到同一 Harness 模块。
[证据与结清持有方](../../../../src/loushang/harness/session/plugin_lifecycle/_coding_owner_generations.py)
[实际 Coding 入口](../../../../src/loushang/harness/session/plugin_lifecycle/_coding_lifecycle.py)

前后四项公开对象的名义身份、签名和 pickle 往返一致。成员身份域、退休错误
及结清字段逐项一致。基线的 12 项用例通过，候选通过同一批加两项启动围栏
用例，共 14 项。覆盖旧记录回放、重入和互斥、解锁失败收敛以及并发最后关闭。

相对已推送的 `ca755e030`，`9951eea4c` 中 Coding 减少 147 行，Harness 增
176 行，全系统生产 Python 净增 29 行。Plugin Manager 为 1,319 行，入度 4，
出度 5。Coding 目录内 35,147 行，目录外归属 521 行，共 35,668 行。较
`87a5e82bf` 主线少 1,922 行，较固定基线少 23,799 行，距目标差 20,668 行。
本批在独立工作树验证，已推送候选继续使用原源码树运行 PR fast 检查。

## 外部 Wheel Source 和共享 Windows Product 回执

外部数据、依赖、POSIX Worker 的捕获及重开从原 Product 入口使用 Harness
Package Product 的同一组 Wire 类型和 Source 目录。原发布、持久校验及
只读预览实现继续由同一组件执行。Windows Worker 目录继承共享的记录、
限额和事务绑定，Coding 注入原 Product 文件与原生回执提供方。旧安装接纳、
私有数据及 Worker 恢复直接使用 Harness Packages 的 Windows 回执模块，
两条历史导入路径映射到同一个模块对象。
[三类 Wheel Source](../../../../src/loushang/harness/package_product/_coding_wheel_sources.py)
[Windows 回执](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_windows_product_receipt.py)
[Product 生产调用](../../../../src/loushang/coding/package/product_runtime.py)

十个 Wheel 公开对象的前后签名、可解析注解及 pickle 往返一致。依赖目录
有一处基线已存在的继承注解解析问题。四个 Windows 回执公开对象可通过
旧导入路径往返。基线和候选各通过 93 项冻结 I/O 用例，覆盖捕获、重读、
短写、清理和错误优先级。含真实捕获、重开和预览的候选组合共 90 项通过，
另有 1 项 Windows 原生用例按平台跳过。Linux 上的回执故障探针提供可移植证据。

相对 `357392f1f`，Coding 减少 175 行，Harness 增加 281 行，系统生产
Python 净增 106 行。Coding 目录内 35,294 行，目录外归属 521 行，合计
35,815 行。较 `87a5e82bf` 主线少 1,775 行，较固定基线少 23,652 行，
距 15,000 行目标还差 20,815 行。Coding Package 10,429 行，入度 12、
出度 6。已复核现有 PR fast 计划仍选择 Windows 和 Host Runtime 路线。

## 旧安装首个围栏的审查记录和接纳日志

禁用、内置、移除及本地安装四路在原 CLI、SDK 和 Product 重开入口绑定
Harness Package Product 持有的审查记录、存量接纳回执和读写日志。原 Harness
事务继续执行先记录回执后变更 Desired State 的顺序，沿用现有编解码、原生
Windows 回执端口及诊断。Coding 提供冻结 Source 投影、原审查入口、Epoch
布局和产品准入。历史内置 ID 由同一记录所有者提供给 Source 预留规则。
[审查记录与四路日志](../../../../src/loushang/harness/package_product/_coding_legacy_records.py)
[本地接纳与重开](../../../../src/loushang/harness/package_product/_coding_legacy_local_acceptance.py)
[内置接纳](../../../../src/loushang/harness/package_product/_coding_legacy_builtin_acceptance.py)

相对 `588a0c19d`，`bb63a7d01` 中 Coding 删除 444 行并增加 113 行入口、
配置和兼容导入，净减 331 行。Harness 增加 496 行，系统生产 Python 净增
165 行。冷加载 Harness 后核对 22 个对象的旧路径、名义身份、签名、注解
及 pickle 往返，结果与迁移前一致。Coding Package 10,606 行，入度 12、
出度 6。Coding 目录内 35,469 行，加目录外归属 521 行共 35,990 行。
较 `87a5e82bf` 主线减少 1,600 行，较固定基线减少 23,477 行，
距 15,000 行目标还差 20,990 行。

精确基线的 69 项对照用例通过，候选通过同一批及补充的重开、清点和 Source
绑定用例，共 109 项。覆盖回执编码、重试、部分失败清理及闭合后的读回。
Ruff、定向 mypy、文档和仓库依赖图检查通过。Windows 发布证据来自 Linux
上的受控 I/O，Windows 原生仍待验证。

## 显式 Hosted canary 选用与结清

已安装 canary 的准入、启用和回滚继续由 AppHost 的原生 canary 执行链协调。
执行链现在直接打开 AppHost 持有的选用 Journal。原 Harness Journal 管理
读写、回放、互斥和重试。显式 AppHost 关闭及回滚使用同一模块中的锁存值和
结清报告。Coding 提供默认持久路径、产品准入、Hosting Profile 和公开入口。
历史记录、错误代码、读写顺序及类型身份沿用原合同。
[AppHost 选用与结清记录](../../../../src/loushang/apphost/integrations/_explicit_canary_state.py)
[显式 canary 生产入口](../../../../src/loushang/apphost/integrations/_coding_explicit_canary.py)

冷加载 AppHost 后核对两条 Coding 导入路径，8 个对象的类型身份、签名、
运行时注解和 pickle 往返与迁移前一致。基线和候选各通过 32 项控制、
结清与依赖边界检查。Linux 本机安装 CLI 完成启用、原生
运行、回滚和状态读回。启用及运行的代次为 1，回滚及读回为 2。运行返回
`posix-process-group-v1`。固定 30 秒子进程用例在基线和候选上均触发时限。
单独的完整 CLI 链路测得各调用约 29 至 32 秒。Windows 原生仍待验证。

相对 `0ae38635a`，Coding 净减 117 行，AppHost 增 196 行，系统生产 Python
净增 79 行。Coding Hosted 3,911 行，入度 1，出度 10。Coding 目录内
35,800 行，目录外归属 521 行，共 36,321 行。较 `87a5e82bf` 主线少
1,269 行，较固定基线少 23,146 行，距 15,000 行目标还差 21,321 行。

## Arch 私有数据记录和恢复日志

POSIX 与 Windows 的备份、删除、恢复和归档过期从原 CLI、SDK 的路径进入。
Harness Plugin Management 用现有的快照、归档和日志实现持有持久记录类型及
编解码。POSIX 的恢复、恢复确认、归档过期 Journal 和归档读回也直接使用该
组件。Windows 原生事务沿用已绑定的 Product offline gate、状态句柄和原锁序。
Coding 提供安装范围、产品准入以及预览和执行的绑定。
[私有数据记录与日志](../../../../src/loushang/harness/plugin_management/_arch_private_data_records.py)
[POSIX SDK](../../../../src/loushang/harness/package_product/_coding_posix_private_sdk.py)
[Windows SDK](../../../../src/loushang/harness/package_product/_coding_windows_private_sdk.py)

相对 `055443c52`，迁移和兼容调整后 Coding 净减 310 行，Harness 增 462 行，
系统生产 Python 净增 152 行。原路径兼容使用同一对象，两个 SDK 的生产代码
直接引用共享定义。先加载 Harness 的前后对照通过，核对 25 个对象的名义身份、
签名、运行时注解、dataclass 字段及 pickle 往返。保留原数据合同和错误映射。
Coding 目录内 35,917 行，目录外归属 521 行，合计 36,438 行。
较 `87a5e82bf` 的 main 减少 1,152 行，较固定基线减少 23,029 行，
距 15,000 行目标还差 21,438 行。

私有数据 CLI、SDK 与恢复合并回归通过 99 项。原归档清点探针的 3 项旧替身
故障已用下述两边对照复验。基线与候选各通过 17 项存量记录、Journal 和恢复
历史合同探针。归档清点
探针切到共享归档枚举入口后，基线与候选另各通过 3 组，覆盖 26 个场景。
清点探针从已解析的归档父路径开始，保留冻结结果及枚举、读取、关闭和失败
顺序。Ruff、28 个模块的定向 mypy、文档和仓库依赖图检查通过。
Windows 原生验证未包含在本地合同探针中。

从 `87a5e82bf` 运行整批现有检查，GUI TypeScript 检查通过，GUI playback
报告超时，最终 135 项通过、46 项失败。候选与 main 的 `gui` 和 `scripts/gui` Git 树一致。
在 GUI 树与 main 相同的已装检出中以单 worker 复跑，临时 Session 工件揭示和
Session 切换滚动位置两项均触发原 5 秒时限。保留现有配置并继续运行
变更计划要求的独立离线检查。独立 AI 检查通过，946 项通过、7 项按选择器
排除，覆盖率 90.50%。

## Worker 载荷、原生定位与登记修复记录

普通 Linux 和 Windows Worker 待处理操作、历史证据验证及启动门控恢复直接
使用 Harness Package Product 持有的载荷、定位、孤儿恢复和登记修复记录。
Linux 载荷继续用同一个存储合同，登记修复继续复用原无效果结清匹配逻辑。
Coding 保留平台和产品选择、现有公开入口与仍使用的持久化身份。
[Package Product 记录](../../../../src/loushang/harness/package_product/_worker_payload_records.py)
[Linux 待处理入口](../../../../src/loushang/harness/session/_worker_provider.py)
[Windows 待处理入口](../../../../src/loushang/harness/session/_worker_provider.py)
[启动门控恢复](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)

相对 `a6be1f58d`，`6b75681ea` 中 Coding 净减 128 行，Harness 增 243 行，
系统生产 Python 净增 115 行。17 项迁移对象共用原兼容身份，前后通过冷加载
对照核实名义类型、签名、运行时注解、记录字段和 pickle 往返。
Coding 目录内 36,227 行，目录外归属 521 行，共 36,748 行。
较 `87a5e82bf` 的 main 减少 842 行，较固定基线减少 22,719 行，
距 15,000 行目标还差 21,748 行。

候选 525 项定向兼容与恢复用例通过。唯一失败为登记恢复的冻结 API 快照，
精确基线同一项也失败，实际签名对照一致。Ruff、十个模块的定向 mypy
和文档检查通过。Windows 载荷捕获在 Linux 上复核，Windows 原生验收仍开放。

## Continuity 屏幕引用边界与上一批架构复测

HarnessTUI 的屏幕启动只依赖提供 `StableContinuityReference` 的端口。
创建和管理进程 Hub 的职责仍归 Harness Continuity，原屏幕启动方法的
签名与方法体逐项一致。Coding 行数仍为 36,876 行，HarnessTUI
增加 3 行。Continuity 唯一进程 owner 与类型化引用的原有架构用例通过。
[屏幕绑定](../../../../src/loushang/harnesstui/conversation/agent_application.py)

Session 发布批次的组合复测已输出全部 211 项结果，与未修改基线复现相同的
两项架构失败，分别为 Capability Catalog 的 Worker Profile 声明发现，
以及屏幕层引用具体 Hub 类型。用例结果输出后由于本机换页压力中断旧
报告整理进程，已清理临时基线 worktree。

识别现有 Worker Profile 的实验让目录生成器继续发现原有
`RESOURCES_CAPABILITY_DEFINITION_V5` 未入清单。已回退实验改动，
目录生成器和现有门槛保持原样。这项目录验收仍待处理。

## Session 能力图、插件发布记录和退休

Harness Session 在原构造点绑定基础插件与能力插件发布记录，在原能力图
准备前取得受管程序集，复用已有证据保护、图发布和退休逻辑。两类发布
记录由同一 Session 保存，供图提交、恢复回执和退休重试读取。关闭路径用
原程序集读取端口获取最新状态，保留基础插件、能力插件和沙箱的释放
顺序。Coding 继续提供插件身份及 LSP 访问投影。
[Harness Session](../../../../src/loushang/harness/session/agent_product.py)
[Coding 入口](../../../../src/loushang/coding/session/agent_session.py)

相对 `cac16f60e`，Coding 减 28 行，Harness 增 25 行，全系统生产 Python
净减 3 行。6 个声明的公开 Session 方法签名一致，包括构造函数。
Coding 目录内 36,355 行，加目录外归属 521 行为 36,876 行。
较 `87a5e82bf` 的 main 减少 714 行，较固定基线减 22,591 行，
距 15,000 行目标还差 21,876 行。

精确基线与候选各通过 4 项真实 Session 用例，覆盖基础插件发布失败回滚、
LSP 能力图挂载与关闭、工具暂存失败回滚。原发布、退休与基础插件用例
189 项在两边通过。探针改读 Harness 的私有字段，冻结预期保留原内容。
Ruff、定向 mypy 与文档检查通过。

## 普通与恢复启动的工作区准备

普通 Session 和恢复候选从同一生产入口调用 Harness 的 Package Startup
选用结果准备工作区。Harness 从原 Transcript 读取一次历史，用同一快照
决定能力挂载和恢复，再依次核对产品准入、冻结能力配置、准备共享工具注册表、
选用 legacy materializer、读取会话 ID。Coding 提供可挂载的能力、恢复
参与方准入、LSP 配置和产品提示词。后续插件挂载、发布和失败回滚继续由
现有 Session Startup Custody 持有。
[工作区准备](../../../../src/loushang/harness/session/bootstrap_construction.py)
[Coding 生产入口](../../../../src/loushang/coding/composition/bootstrap.py)

相对 `f19499610`，Coding 减 9 行，Harness 增 37 行，生产 Python
净增 28 行。Harness 增量包含带类型的准备结果；三个原执行步骤的调用顺序
集中在同一个方法，原独立能力准备函数退出。支持中的 Coding 公开入口
保持原签名。Coding 目录 36,383 行，目录外归属 521 行，共 36,904 行。
较 `87a5e82bf` 的 main 减少 686 行，较固定基线减少 22,563 行，
距 15,000 行目标还差 21,904 行。

精确基线和候选各通过 24 项定向检查，覆盖 8 个恢复场景、原 Header
保留、按需 LSP、工具限制、非法资源策略拒绝、插件发布回滚和启动租约释放。
使用各自 checkout 的 editable 安装元数据复跑，排除了共享开发环境初次
触发的 LSP 来源核验错误。8 个公开函数签名、Ruff、定向 mypy 和文档
检查均通过。

## Hosted Catalog 的受管视图、创建和恢复

普通和受管 Hosted 入口继续构造原 Coding Catalog。AppHost 现有 Catalog
绑定原 Writer 工厂和类型，在检查根目录创建授权后构造两种受管视图。
新建和恢复已经打开的 Writer 都经同一个 AppHost 方法构造候选。
新建会话头先生成已登记的身份元数据，再合入 Coding 提供的 Composition
元数据。Coding 保留公开类、构造签名、Scope 属性、产品默认值与错误契约。
[AppHost Catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
[Coding Catalog](../../../../src/loushang/coding/hosted/catalog.py)
[受管入口](../../../../src/loushang/coding/hosted/managed/catalog.py)

相对本批基线 `7ce245274`，Coding 减 25 行，AppHost 增 38 行，生产
Python 净增 13 行，保留原公开入口未新增兼容层。Coding 目录内 36,392 行，
目录外归属 521 行，共 36,913 行。较 `87a5e82bf` 的 main 减少 677 行，
较固定基线减少 22,554 行，距 15,000 行目标还差 21,913 行。

31 项公开值、签名、pickle 往返及新建和重试后的 transcript 字节与精确
基线一致。105 项既有回归通过。跨进程 Writer 忙碌与重新打开用例在并行
运行时两边均触发原 20 秒子进程时限，最终候选单项复跑通过。Ruff、
定向 mypy 和文档检查通过。旧冻结快照在基线上已有差异，保留原快照文件。
32 项创建、拒绝、取消与清理轨迹和精确基线一致，其中并发创建、重复历史
拒绝改用同权限输入串行复核。临时采集器的三项 Store 观察轨迹在基线
目录被判为 unsafe；三个对应的既有 Store 回归在候选中通过。

## 五流 Worker 的保留历史与切换读回

最后一条 opt-in 流的输入值、决策、编码和回放归入 Harness Worker。两种
原生 profile 的值校验复用同一个列表，Coding 继续决定产品准入、是否
摆脱默认关闭状态以及何时签发 Worker 权限。Windows 历史源文件、快照和
结清证明的具体类型也由 Worker 历史维护。两平台原生和 Product 锁序沿用
各自既有 Owner。
[Worker 产品证据](../../../../src/loushang/harness/worker/product_facts.py)
[Opt-in 历史](../../../../src/loushang/harness/worker/history/_opt_in.py)
[Windows 源证明](../../../../src/loushang/harness/worker/history/_windows_sources.py)

Linux 的 checkpoint、退役预览、无效果证明、切换索引、准备意向和删除账本
由同一个 Worker 历史链构造及读回。快照、普通日志、提交检查和恢复引用
检查直接复用同一个 V2 reader。原 Coding 延迟选择 reader 的函数和五处
绑定回调退出，发布、离线准入、释放和权限依然经原 Package Product Owner。
保留原名义类型、公开调用及现存编码。
[准备与原索引读回](../../../../src/loushang/harness/worker/history/_preparation.py)
[V2 保留历史](../../../../src/loushang/harness/worker/history/_read_v2.py)
[Product 发布和恢复](../../../../src/loushang/harness/package_product/_linux_worker_history.py)

相对 `fbd1774d2`，`73ceef578` 的 Coding 减 344 行，Harness 增 504 行，
系统生产 Python 净增 160 行。Coding 目录内 36,417 行，加目录外归属
521 行后共 36,938 行。较 `87a5e82bf` 的 main 少 652 行，较固定基线
减少 22,529 行，距目标还差 21,938 行。

两边按既有退役决定修正冻结的 stage 类型标识，只更新三处类型名字，原
写入文件散列、错误次序和重试轨迹继续对照。两边各通过 8 项发布轨迹回归。
最终候选通过 1,039 项定向检查，覆盖五种日志入口、准备、提交、退役和
状态恢复。早期复测发现四处恢复检查仍以旧回调方式读取，已改用共享实例，
其中实际失败的退役后引用检查在最终复测中通过。Ruff、定向 mypy、
兼容注解解析和文档检查通过。导入图扫描 2,049 个模块、11,179 条分类边，
Harness 和 AppHost 到 Coding 的反向导入为零。Windows 源证明用例由
Linux 上的受控 I/O 验证，Windows 原生验收仍待独立平台。

## Worker 历史记录、Checkpoint 与原生审批值

Harness Worker 的现有历史组件持有 checkpoint anchor、stream snapshot、
C5 保留记录、Supervisor、签发收据、Start Gate 以及原生审批值的定义。
C5、Supervisor、签发收据和 Start Gate 的 V2 回放直接使用这些值和原编解码器。
Checkpoint、V2 切换和恢复入口已改用 Harness 定义。Coding 继续传入原 opt-in
政策、Product Journal 准入和切换命令绑定。
[Checkpoint anchor](../../../../src/loushang/harness/worker/history/_anchor.py)
[Supervisor 值和回放](../../../../src/loushang/harness/worker/history/_supervisor.py)
[签发收据值和编解码](../../../../src/loushang/harness/worker/history/_receipts.py)
[V2 切换入口](../../../../src/loushang/harness/package_product/_linux_worker_history.py)

原 Coding 模块路径使用同一组类型和函数对象。六个纯导出模块合计 85 行，
其余兼容导出与原产品接线同存。历史数据的字段、校验及记录字节沿用原合同。
相对 `4dceb380b`，候选 `ce15e4429` 中 Coding 减 118 行，Harness 增
289 行，系统生产 Python 净增 171 行。增量来自保留的旧路径、名义身份和
生产调用方的直接导入。已有编解码算法和 Journal 执行只用原实现。
Coding 目录内 36,761 行，目录外归属 521 行，共 37,282 行。较固定基线
少 22,185 行，距目标 22,282 行。

冷加载对照先加载 Harness，再从两个原路径核对同一对象，确认 22 个迁移
对象的名义类型、公开签名和注解结果一致。候选通过 1,076 项定向用例，
覆盖冻结字段和字节、当前及仍受支持的存量 pickle、损坏记录拒绝、断点
恢复、V2 发布和读回。基线通过其中 1,075 项，另一项是冻结探针仍尝试读
`795bc4402` 已退役的旧 stage 模块 pickle。探针对其核实原拒绝行为，并
继续验证当前 pickle 往返及同一记录的原 wire 编码。修正后的探针在精确
基线也通过。最后的兼容导出调整通过 26 项定向复测。Ruff、定向 mypy 和文档
检查通过。全类别导入图中 Harness 和 AppHost 到 Coding 的反向导入为零。
Windows 原生验证仍需独立平台。

## Fenced Package Product 应用的开立和交接

首次启动、已安装 Product 重开、旧版本接纳后重开和 Package 管理 SDK 继续
从原 Coding 公开函数进入。Harness Package Product 在同一个开立作用域中
解析布局、调用原状态 owner、复验准入、直接绑定已选 Session 运行时、交接
应用。Coding 提供原布局、Journal 和 Product 记录构造。只用于显式构造
基础或内置 Product 的公开入口继续调用同一绑定。
[Coding 应用入口](../../../../src/loushang/coding/package/product_runtime.py)
[Harness 应用开立](../../../../src/loushang/harness/package_product/_application_runtime.py)

相对 `12a9018d8`，Coding 减 3 行，Harness 增 37 行，生产 Python 净增
34 行。Harness 增量包括两处窄回调的类型合同，以及开立中传递状态、平台和
运行时输入的固定步骤。Coding 原先的三处调用绑定退出，普通开立直接进入
共享 Session 绑定。保留兼容入口未增加。候选 Coding 目录内 36,879 行，
目录外归属 521 行，合计 37,400 行。较固定基线减 22,067 行，距目标还差
22,400 行。

36 组公开开立轨迹与入口签名对照一致。轨迹覆盖原成功、参数和平台拒绝、
两次准入失败、epoch 或状态打开失败、运行时绑定失败、发布失败，以及清理
错误附注。Windows 分支对照用的是 Linux 上的替身。 基线和最终候选各
通过 12 项既有回归，覆盖依赖 Wheel、旧来源重开、私有数据确认、现场
Session 与 Store GC 的相互排斥。Ruff、定向 mypy 和文档检查通过。
全类别导入图扫描 2,048 个模块，Harness 和 AppHost 到 Coding 的反向
导入为零。

### Package 剩余体量

按候选 Git 跟踪的 167 份 Package Python 源文件，以带行号的 AST 直接函数体
语句范围去重，排除导入和函数文档字符串。单调用转发列统计函数体只有
`return` 调用（含 `await`）的物理范围。完整文件仍按换行统计。

| Package 文件组 | 文件 | 物理行 | 导入行 | 函数体行 | 单调用转发行 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Worker 与其准备绑定 | 93 | 5,872 | 1,619 | 320 | 159 |
| 旧包迁移与源快照 | 30 | 1,830 | 469 | 126 | 63 |
| 安装私有数据 | 30 | 2,382 | 739 | 104 | 67 |
| 其余（含开立、预览、管理、兼容映射） | 14 | 1,753 | 363 | 199 | 138 |
| 合计 | 167 | 11,837 | 3,190 | 749 | 427 |

按此口径，Package 还有 7,898 行位于导入和函数体之外。下一轮若要有较大
减量，应从 Worker 五流历史和结清的记录族开始，沿原读取、持久序列化和
恢复消费者核实哪些字段合同可以共用，哪些名义身份有公开或存量调用证据。
文件体量用于排序复核，实际减量以可退出的实现和合同为准。

## 普通与受管 Hosted Continuity 启动

普通与受管 Hosted 启动都由 AppHost 选用原 Catalog、分配发布代次、准备
前台请求并绑定 Continuity attempt。AppHost 沿用受管 Catalog 的精确类型和
Mux 身份校验，以及原先按平台和注入工厂选择 Writer 的规则。原 attempt
继续执行持久状态准备和失败后的资源结清。Coding 提供 Product Profile、
Catalog 和 Session 工厂及模型和工具输入。原 Coding 中间构造函数已退出。
[普通启动](../../../../src/loushang/coding/hosted/bootstrap.py)
[AppHost 启动 owner](../../../../src/loushang/apphost/integrations/_continuity_preparation.py)

相对 `c9532d3d3`，`42e9f3b8c` 中 Coding 减 26 行、AppHost 增 40 行，
系统生产 Python 净增 14 行。Coding 目录内 36,882 行，目录外归属 521 行，
合计 37,403 行。较固定基线减少 22,064 行，距 15,000 行目标还差 22,403 行。
本批未增加兼容入口。

两条公开启动签名一致。基线与候选的 60 组观察结果一致，涵盖普通和受管
Catalog 的选用、平台与工厂组合、参数拒绝和构造前后的目录状态。
Linux 运行中以替换平台标志覆盖 macOS 和 Windows 分支，该证据属于选用
规则对照。定向 Ruff、mypy 及文档检查通过。

共用虚拟环境的 editable 安装指向另一份工作树，初次运行在基线与候选均
出现恢复或清理失败。用各自唯一的 editable 安装元数据复跑，精确基线和
候选各通过 9 项原用例，包括未打开时的关闭、构造失败时租约先于运行时释放、
普通与受管恢复中的模型选择及原 Goal 的只读重开。另有 8 项既有 G11 架构
检查通过。

## 普通 Prompt 和固定 MethodPlan 的终端入口

HarnessWork 现在为普通 Prompt 和固定 MethodPlan 绑定终端执行与 Work 提交，
并从原参数组装首条输入的附件和 Work 元数据。两条入口共用渲染器、模型准备
及清理回调的装配。Coding 继续提供原渲染器、模型准入和 Work Profile。
[Coding Prompt 入口](../../../../src/loushang/coding/cli/application.py)
[HarnessWork 提交与终端绑定](../../../../src/loushang/harnesswork/integrations/session.py)

相对 `87b597634`，候选 `7ba0d6fe5` 中 Coding 减 72 行，HarnessWork 增
101 行，全系统生产 Python 净增 29 行。候选的 Coding 目录内有 36,908 行，
目录外归属 521 行，合计 37,429 行，较固定基线减少 22,038 行，距
15,000 行目标还有 22,429 行。

两处异步入口仍由原模块导出，参数签名、类型注解和默认值的直接比较一致。
主线和候选各通过 12 项 Prompt、固定计划和 Work 日志的既有用例，候选
另通过 12 项终端 Host、Work 适配和架构检查。定向 Ruff 和 mypy 通过。

## CLI 会话操作与包来源策略

Harness CLI 从现有会话上下文取得 Method 列表请求、包清单所需服务和输出流，
继续按原顺序执行导出、列举和包操作。启动前的插件来源配置和会话建立后的包安装
共用同一套来源拒绝策略及服务诊断。Coding 提供 Method 发现和编译。
[Coding CLI 入口](../../../../src/loushang/coding/cli/application.py)
[Harness 会话操作](../../../../src/loushang/harness/cli/host_operations.py)
[Harness 包生命周期](../../../../src/loushang/harness/cli/package_lifecycle.py)

相对 `96add3801`，`1b7137a34` 中 Coding 减 34 行、Harness 增 30 行，
系统生产 Python 净减 4 行。候选目录内 36,980 行，目录外归属 521 行，
合计 37,501 行，较固定基线少 21,966 行，距 15,000 行目标还差 22,501 行。

公开 CLI 的 15 项定向回归在主线和候选均通过。两条不安全来源拒绝入口的
退出码、诊断、文案和运行时创建次数一致，且均无设置写入和包安装调用。
候选的 CLI 冷加载、操作和架构检查另有 42 项通过，定向 Ruff、mypy 和
文档检查通过。

## 保留型 Git 工作区初始化

`workspace` 命令和隔离子代理继续走同一个 Git 管理器。Harness Workspace
现在解析默认状态根及显式覆盖，并选择默认 checkout 目录。Harness
MultiAgent 在租约创建前检查工作目录和时限，再按需打开原 Git 管理器。
Coding 提供产品目录名、错误文案和原入口。原记录和补丁格式沿用。
[Coding 入口](../../../../src/loushang/coding/workspace/worktree.py)
[Git 工作区管理器](../../../../src/loushang/harness/workspace/git_handoff.py)
[MultiAgent 租约](../../../../src/loushang/harness/multiagent/workspace.py)

相对 `ef820a02e`，`34d47e02e` 中 Coding 减 25 行，Harness 增 42 行，
全系统生产 Python 净增 17 行。候选目录内 37,014 行，目录外归属 521 行，
合计 37,535 行。较固定基线少 21,932 行，距 15,000 行目标还差 22,535 行。

迁移前后各通过 12 项 Git 工作区、CLI 和隔离子代理回归。三处公开签名
和 11 组对照结果一致，覆盖默认目录、路径覆盖、懒初始化、重复借用和拒绝
顺序。Harness 原 Git 管理器的 13 项定向用例、Ruff 和定向 mypy 均通过。

## Resume 保留操作的交付

原生 Resume 仍从 `AgentSessionRuntime.prepare_resume_continuation` 进入，
由原 Session lifecycle 持有候选。Harness 现在也持有交付句柄的消费、取消、
已提交首条输入的运行入口及消费状态投影。Coding 保留原具名返回类型和
审批、效果结清等产品输入。交付仍交给原 runtime 检查当前 Session、
操作归属与事件循环。
[Coding 入口](../../../../src/loushang/coding/runtime/agent_session_runtime.py)
[Harness 交付](../../../../src/loushang/harness/session/agent_product_runtime.py)

相对 `fd10245cb`，`2beeb0cb0` 中 Coding 减 19 行、Harness 增 16 行，
系统生产 Python 净减 3 行。合计目录内 37,039 行，目录外归属 521 行，
候选共 37,560 行。较固定基线少 21,907 行，距 15,000 行目标仍有
22,560 行。公开准备入口、返回对象构造签名和字段顺序的实测一致。
使用替身字段的两种 pickle 协议也得到相同字节并可回读。

前后相同的本地 Linux 用例各通过 74 项，涵盖 37 项 Resume 运行和规划
回归、37 条冻结轨迹。回归覆盖候选交付、拒绝、取消、关闭失败、错误 Root、
清理重试和首条输入的运行。另有 3 项既有架构检查通过，定向 Ruff、mypy
和文档检查通过。证据来自本地非 live、跳过 host-runtime 的路线，P1–P4
整体验收仍在进行。

## CLI 启动与运行前操作

以合并后的 `87a5e82bf` 为切点，普通 CLI 与首屏启动使用同一个
Harness CLI Session Host 绑定。该绑定从标准 CLI 参数读取 Work 日志和
Workflow 选项，并装配原终端探测和会话观测。Coding 提供 Work 后端、
产品输入准备与诊断来源。运行前阶段从同一参数对象应用能力开关和选择
Workflow，继续按原顺序先处理插件只读列表和包操作。
[Coding 入口](../../../../src/loushang/coding/cli/application.py)
[Harness Host](../../../../src/loushang/harness/cli/agent_host.py)
[运行前操作](../../../../src/loushang/harness/cli/host_operations.py)

迁移提交 `f168b750f` 使 Coding 减 27 行、Harness 增 30 行。原运行前
转发函数退出，私有调用路径由预绑定保留。前后对照暴露了主线已有的冷启动
边界问题，`1eec4691a` 恢复 `--version` 与注入 runner 的轻量入口，
普通命令和首屏仍走 Harness 分发。两次提交合计 Coding 减 11 行、Harness
增 8 行，系统生产 Python 净减 3 行。目录内 37,058 行加目录外 521 行，
Coding 归属共 37,579 行，较固定基线少 21,888 行，距目标还差 22,579 行。

定向前后对照中，能力开关、注入的 Workflow runner、模拟 Workflow 和插件待处理
记录的只读列表四项均通过。主线七项首屏交接、终端恢复和 Work Host 用例
全部通过，候选合并运行同七项与八项冷启动检查，共 15 项通过。随后串行运行
完整的 CLI 加载边界、首屏启动和 Harness Host 调度用例，共 102 项通过。
Ruff、定向 mypy、文档检查和导入图边界检查通过。沿用本地架构方法提交
`0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`。

## 本地候选的体量复核

在候选 `241d9b12f` 上按物理 Python 行复算，Coding 目录有 37,898 行，
目录外已归属 Coding 的作者 SDK 与配方等代码有 521 行，共 38,419 行。
相对固定基线 `5d88cb405` 减 21,048 行，距 15,000 行目标还差 23,419 行。
本地 `main` 的 `c1d7a2f15` 为 39,391 行。以下历史快照中的“当前”指各自记录的提交。

### 当前候选的全系统计量

按 Git 跟踪的 `src/loushang` Python 文件，以换行计物理行。Coding 目录与目录外
归属量分别计入，表中模块数字按实际路径计。基线到候选间还包含其他已进主线
变更，因此该列是全树差额。

| 路径 | 固定基线 `5d88cb405` | 本地 main `c1d7a2f15` | 候选 `0b43ffb6a` | 较基线变化 | 较本地 main 变化 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Coding | 58,232 | 38,846 | 37,898 | −20,334 | −948 |
| Harness | 419,327 | 437,653 | 438,104 | +18,777 | +451 |
| AppHost | 29,063 | 33,034 | 33,168 | +4,105 | +134 |
| HarnessTUI | 30,595 | 31,730 | 31,734 | +1,139 | +4 |
| HarnessWork | 10,640 | 15,300 | 15,332 | +4,692 | +32 |
| Plugin | 2,841 | 2,149 | 2,125 | −716 | −24 |
| 全部生产 Python | 659,024 | 667,226 | 666,875 | +7,851 | −351 |

Coding 归属从本地 main 到该候选减少 972 行，包含目录内的 948 行和目录外的
24 行。上表已有全系统差值，无需另加目录外归属行。

`4f4e25df9` 退役独立的 Coding 工具注册入口后，目录内为 37,847 行，计入
目录外 521 行后为 38,368 行。较本地 main 减少 1,023 行，较固定基线减少
21,099 行，距 15,000 行相差 23,368 行。该批 Harness 生产源码持平，
系统生产 Python 净减 51 行至 666,824，测试源码净增 51 行。

在 `94415e877` 的生产树上复用下节的 AST 计量。438 个 Coding 文件包含 9,416 行导入、
7,153 行函数体语句和 21,380 行其余源码。即使假设可以扣除全部导入和函数体，
计入目录外的 532 行后仍有 21,912 行，超过目标 6,912 行。该测算用于说明仅迁移
执行路径的规模上限。其余源码还需逐项核对运行时类型、记录读写和产品策略。

| Package 文件组 | 文件 | 物理行 | 导入 | 函数体 | 其余行 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Worker (`product_worker*`) | 91 | 5,930 | 1,667 | 336 | 3,927 |
| 私有数据（含安装根、备份种类） | 29 | 2,436 | 753 | 106 | 1,577 |
| 旧工作区与切换（含首次快照与备份） | 30 | 1,860 | 476 | 137 | 1,247 |
| Package 全部 | 168 | 12,110 | 3,327 | 785 | 7,998 |

Windows 私有数据的删除、恢复及过期日志已经调用 Package Product 的事务和读取
围栏，Coding 文件仍绑定 Arch 的目标、证据类型、记录前缀和错误。删除旧叶模块
导入路径还会影响按旧模块名保存的 pickle。现有组件迁移记录验证过 1,118 个这类
协议 4/5 引用，需逐组证明退出条件。[旧模块兼容合同](../coding/reports/package-component-migration.md#compatibility-edge)

### 旧导入与切换数据的退役成本

源于 `e5c023330` 的生产树中，Coding 的别名安装和三个清单共 337 行，包含 278 条
不同模块路由。162 条来自 Package，13 条来自 Plugin Manager，95 条来自根组件，
2 条用于已改归属模块，8 条提供额外的源路径别名。其中前四组共同建立 270 条
历史模块身份映射，额外别名不加入身份映射。Harness SDK 已承担通用导入解析。
即使四个文件全部退出，也只覆盖当前 23,419 行差额的约 1.4%。

对 Git 跟踪的 `src`、`examples` 和 `scripts` 下的 Python 文件解析显式导入，
包含相对导入，未查到这些旧模块名的静态导入。路由定义之外，六处完整字符串字面值
涉及五个旧模块名，均用于固定导出对象的 `__module__`。静态结果未覆盖外部 SDK
用户、运行时拼接名称和盘上已保存的 pickle。退役时需同时处理这些身份赋值与导入路由。

已发布的 `loushang-package-cutover` 命令仍从禁用状态、内置插件、已移除本地插件和
本地资源四条路径审查并接受旧状态。Coding 装配这些入口，Harness 执行围栏、接收与
恢复。聚焦的已有回归确实读入旧管理日志，另有围栏后的重放用例。删旧模块别名与
停止读取旧日志影响的合同不同，前者涉及导入及 pickle，后者涉及用户升级和中断恢复。
这两类仍有证据约束的路径保留在当前交付，后续按使用方和已有替代路径逐批退役。
[Coding 切换命令](../../../../src/loushang/coding/cli/package_cutover.py)
[已有切换回归](../../../../tests/coding/test_package_cutover_cli.py)

独立工具注册的旧入口 `register_coding_builtin_tools` 没有产品、示例或脚本调用者，
且已退出稳定 SDK。测试夹具直接复用现有 `WorkspaceToolRegistry.register_profile`
与 Coding 工具 Profile。原夹具的参数、默认值、选项组装和调用顺序保持一致。
Coding Session 的 Catalog 继续承担基础工具发布。仓库中旧名称的剩余引用均为
验证稳定 SDK 和架构边界的测试断言。
前后相同的 122 项工具注册和架构检查通过。迁移后定向回归共 216 项通过、
1 项失败。失败用例是单子代理的 TUI 审批回放，迁移前后分别单独复跑，
均在显示审批面板时于同一断言失败。并发子代理审批回放通过。Ruff、
定向 mypy 和文档检查通过。
[工具 Profile](../../../../src/loushang/coding/resources/tool_pack.py)
[测试夹具](../../../../tests/coding/workspace_tool_support.py)

### TUI 子代理审批回放恢复

`650aad6b1` 使单子代理审批回放在绘制审批面板后发送原有按键，并在提示任务
结清后结束输入。按键仍走原终端解码和审批分派，保留原 2 秒等待、审批对象、
工具调用、权限结清、渲染和资源释放断言。共享回放器复用原输入读取端口，
也保留固定时间脚本入口。

原失败用例与并发审批用例均通过。37 项既有定向回归及 1 项临时诊断复验通过，
临时探针已删除。系统物理 Python 行数增加 3 行至 666,827，增量位于
HarnessTUI 测试回放器。测试源码增加 25 行，Coding 的 38,368 行归属量持平。
本次补齐这一审批回放证据。
[共享回放器](../../../../src/loushang/harnesstui/testing/screen_loop_playback.py)
[子代理审批场景](../../../../tests/coding/tui_support/scenarios/multiagent.py)

### 私有转发入口退役

`5e1390b16` 退出八个私有入口。Continuity 的暂存、清理和平台探测使用同一个
Harness 暂存 owner，原公开能力探测沿用。原生 Resume 的父证据和 Writer 协议由
生产入口已绑定的 `ResumeWriterAdmission` 校验。插件原生资源发现由原 Harness
只读读取器处理，沿用 Coding 的行数限额及产品错误类型。既有测试和冻结探针转而
观察实际参与生产调用链的代码。

本批 Coding 和系统物理 Python 均净减 43 行，Harness 生产源码持平，
测试源码净减 1 行。Coding 目录为 37,804 行，加目录外 521 行，共 38,325 行。
较固定基线减 21,142 行，距 15,000 行目标还差 23,325 行。
前后逐项核对 336 个相同用例，均为 335 项通过、1 项跳过。覆盖暂存文件和
描述符释放、取消与清理重试、Writer 打开前拒绝、首条输入提交、发现目录换位
与公开 CLI 查询。Ruff 和定向 mypy 通过。

在同一源码上用仓库导入图脚本扫描全部导入类别。全图有 2,049 个模块和 11,244 条
导入边，Coding 内不同一级组件之间有 108 条去重边。Harness、HarnessTUI、
HarnessWork 和 AppHost 到 Coding 的静态反向导入均为 0。

| Coding 组件 | 物理 Python 行 | 内部入度 | 内部出度 |
| --- | ---: | ---: | ---: |
| Package | 12,079 | 12 | 6 |
| Composition | 4,393 | 12 | 14 |
| Hosted | 4,138 | 1 | 10 |
| CLI | 2,682 | 2 | 16 |
| Adapters | 1,934 | 4 | 4 |
| Resume | 1,925 | 6 | 5 |
| LSP | 1,877 | 6 | 1 |
| Session | 1,751 | 9 | 9 |
| Plugin Manager | 1,527 | 4 | 5 |
| 根组件 | 209 | 8 | 3 |

### Hosted Catalog 的身份探针

`b24ff03dc` 移除 Hosted Catalog 中只供探针调用的两个私有转发。普通和受管 Catalog
继续调用 AppHost 的原身份策略。探针直接验证该策略的创建 ID 和历史 Header，
继续使用同一个 Coding 错误类型。迁移前的实际函数与撤出后的调用比较了 44 组
输入，包括工作区与用户范围、创建操作变更、缺失元数据和篡改身份，观察完全一致。

常规 Catalog 回归 15 项均通过。把原历史探针一起执行时，前后 81 项分别都是
37 项通过、44 项失败，失败用例和首个断言信息一致。差异包括历史 source ID
与当前范围指纹、类型反射和保管轨迹。原冻结期望沿用，Hosted 整体验收仍待核实。
Ruff 和定向 mypy 通过。

Coding 和系统生产 Python 各净减 14 行，接收方生产源码持平，测试源码净减 12 行。
Coding 目录为 37,790 行，目录外归属 521 行，共 38,311 行。较固定基线减
21,156 行，距 15,000 行还有 23,311 行。
[AppHost 身份策略](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)

在 `0ca7fa2f4` 复核 P3 的冻结用例，Hosted Work 的 48 项和恢复准备交接的 37 项
全部通过。Catalog 的两个旧探针合计 22 项通过、44 项失败。四个有代表性的场景
正常完成，事件计数一致，冻结轨迹中仍有当前 scope 新增字段、创建身份路径和 source ID
差异。原冻结结果保持原样，以上差异仍计入 Catalog 整体验收缺口。

`a52743e69` 将 Continuity 的存储布局观察改为沿继承链读取真实字段。原探针曾只读
Coding 子类这一层，AppHost 接管字段后该层为空。现有字段、无实例字典、接口签名和
原清理轨迹仍以同一份冻结夹具核对，全部 23 项通过。当前逻辑工作区通过 3 项生产入口
回归，覆盖目录丢失、重新绑定和删除。
[Continuity 冻结探针](../../../../tests/coding/probe_hosted_continuity_prefix_compatibility.py)

### 配置型 Continuity 启动设置与安装身份

`67eacb6e0` 将配置型 Continuity 从设置读取到启动绑定的固定步骤归入原
Harness Session 插件生命周期。共用的配置读取器仍在围栏前取一次设置，在兼容
写入器结清后按原条件重读。安装所有者构造原工作区布局和来源信任记录，并在未给定
身份时生成原格式的进程 ID。原生命周期继续负责安装、发布、失败清理和重试。
Coding 保留产品策略、指纹域、错误和公开入口。删除五个私有转发或本地构造函数。
[Harness 启动所有者](../../../../src/loushang/harness/session/plugin_lifecycle/_continuity_installed_plugins.py)

`328630223` 和 `67eacb6e0` 上相同的 40 项 Continuity 启动与架构检查全部通过，
覆盖围栏、兼容日志恢复、错误脱敏、重试、已安装插件重开和不重新读取已退役来源。
另有 48 组前后指纹与两种来源信任记录逐值相同，两个公开入口签名和缺省表达式一致。
Ruff 和两个生产源文件的定向 mypy 通过。本批证据来自 Linux。

Coding 减 67 行，Harness 增 21 行，系统生产 Python 净减 46 行。未新增兼容外观。
Coding 目录为 37,069 行，归属合计 37,590 行，较固定基线减 21,877 行，距目标
还差 22,590 行。

### 受管 Catalog 直接复用注册工作区指纹

`235d6f799` 使冻结的构造失败和历史交接观察走实际 AppHost 路径。构造失败使用
真实清理凭据，历史探针的两处修订标识从同一源取得。原冻结夹具不变，值探针从
22 项通过增至 24 项，另有 7 项原有差异。保管探针的 35 项差异仍待核实。
生产目录的 Catalog 回归在迁移前通过 101 项。

`884f0ee3c` 让 AppHost 直接根据原始 scope 和逻辑工作区 ID 计算受管历史指纹，
共用创建侧的同一公式。先检查原 Header，再按原路径规则重新验证目录，支持明确
标记的历史位置。原路径范围的历史仍使用原目录指纹，继续沿用原拒绝类型。
同父提交比较 160 组输入，覆盖两种范围、已注册与未注册工作区、目录移除及损坏
Header，成功值和拒绝类型、参数一致。候选 46 项 Linux 回归通过，覆盖受管及
已拥有的 Catalog 和逻辑工作区的重绑、删除。三个修改文件的定向 mypy 与 Ruff
均通过，全传递导入的 mypy 仍报告其他组件的已有错误。
[受管历史身份与范围复核](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)

本次受管 Catalog 变更 Coding 净减 7 行，AppHost 净增 2 行，系统净减 5 行。
与本批起点 `0ca7fa2f4` 相比，Coding 共净减 9 行，AppHost 净增 2 行，
HarnessWork 净增 11 行，系统净增 4 行。Coding 目录为 37,564 行，计入目录外
521 行共 38,085 行。较固定基线少 21,382 行，较本地 `main` 少 1,306 行，
距 15,000 行还差 23,085 行。包依赖事实检查通过。按所有导入类别计算，
Coding 一级组件之间仍有 108 条去重边，Harness、HarnessTUI、HarnessWork
和 AppHost 到 Coding 的静态导入均为 0。

按当前树复核用户提到的旧格式与旧调用。历史导入涉及的四个文件共 403 行，
按路径纳入切换命令、Package 旧状态与快照、插件启用兼容的 31 个文件共
2,034 行。两组合计 2,437 行，其中有公开 SDK 导出、首次启动和中断恢复。
即使把全文件都算作可删除，仍比目标多 20,648 行。实际退役需要按旧调用、
成功状态和中断状态分别核对，不能把整个审查范围算成收益。Worker 91 个
`product_worker*` 文件共 5,887 行，仍按选用、历史、结清与恢复的实际 owner 比较。

### 普通和一次性工作区共用设置装配

`d1cb19147` 将全局与项目设置的覆盖顺序、Path 归一化和 SettingsManager 构造
归入 Harness Config。同一入口供 Coding SDK、CLI、Hosted 和一次性作者工作区使用。
Package Bootstrap 提供隔离的全局设置文件，并调用 Coding 传入的同一设置入口。
项目设置路径、布局核验、切换参数与先后次序保持一致。
相同的 10 项既有定向用例前后均通过，覆盖普通启动、Hosted 模型选择、
一次性作者工作区的正常接纳和拒绝，以及旧工作区的设置读取。另有 34 组源码对照
核对公开签名、默认路径、覆盖参数、失败类型和切换顺序。Ruff 与定向 mypy 通过。

Coding 净减 2 行，Harness 增加 23 行，系统生产 Python 净增 21 行至 666,791。
Coding 归属为 38,309 行，较固定基线减少 21,158 行，距目标相差 23,309 行。

同一提交的 438 个 Coding 文件中，函数体语句和导入分别覆盖 7,080 行与
9,391 行，两者统计互斥。即使假设全部导入和函数都退出，连同函数定义、装饰器
及其注释，仍有 16,218 行留在目录中，加目录外归属 521 行后为 16,739 行。
其中 Package 占 7,040 行，Hosted 占 1,492 行，Composition 占 1,303 行。
这是只移动函数和导入的假设下界。要继续向 15,000 行收敛，需要逐组核实剩余
记录、公开类型、策略及 Profile 声明中哪些可以退出或归到已有共享组件。

### Base Plugin 的发布、受管重开与 Store 选用

`23c99df9d` 将源码发布和受管重开的 materializer 准入、来源与宿主探测
绑定到既有 Harness Base Plugin 策略。两条路径继续先按各自原顺序准入，
然后由同一个已发布根编译入口产生修订标识。已围栏 Store 在校验选用根之后，
由同一策略将选用的提交集合纳入修订标识。Coding 保留来源和宿主选择、
贡献规则、原修订前缀、公开入口与错误。Plugin 包源和冻结夹具原样保留。

三条公开入口的签名一致。36 组调用轨迹对照覆盖两种宿主、贡献开关、无效
参数、受管停用和已围栏选用。观察到的身份、修订标识及校验先后顺序一致。
迁移前后相同的 31 项 Linux 回归均通过，覆盖管理重放、中断后再接纳、
并发 lease、损坏根及损坏权威日志拒绝。Ruff 和两文件定向 mypy 通过。

Coding 与系统生产 Python 均净减 7 行，Harness 物理行持平。候选的 Coding
归属为 38,046 行，其中目录内 37,525 行、目录外 521 行。较固定基线少
21,421 行，较本地 `main` 少 1,345 行，距 15,000 行目标还差 23,046 行。
[已发布的 Base 编译与准入](../../../../src/loushang/harness/session/product_composition_assembly.py)

### Linux Worker 发布物的根与 GC 绑定

`fbc3cdf6a` 让生成目录和已安装目录的两个发布物读取器共用现有 Package Product
绑定。Harness 完成绝对路径、GC gate 校验和保存。两条 Coding 入口继续使用各自
验证器和公开签名。原有的 Product 批准、收据和启动权限分别由原 owner 持有。
构造、读取和 GC 属性签名逐项一致，6 组输入拒绝的错误类型与内容一致。
235 项读取和发布保管探针前后通过，Linux x86-64 原生 Launcher 构建与包含约束用例
前后独立通过。Ruff 与定向 mypy 通过。

Coding 减少 4 行，Harness 增加 5 行，系统生产 Python 净增 1 行。Coding 归属
为 38,305 行，距 15,000 行目标还差 23,305 行。

按实际文件前缀复算 Package 的剩余声明，导入与整个函数仍按物理跨度扣除。
带记录修饰器的类按语法识别，类型赋值包含 ClassVar，普通赋值包含编码器和产品绑定。

| Package 文件组 | 文件数 | 物理行 | 导入与函数外行数 | 记录类 | 记录类类型赋值行 | 记录类普通赋值行 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Worker，含 `worker_*` 与外部 Worker Wheel | 95 | 6,138 | 3,686 | 98 | 148 | 161 |
| 私有数据，含安装根与备份类型 | 30 | 2,456 | 1,418 | 39 | 108 | 173 |
| 旧工作区切换，含快照、来源与备份 | 30 | 1,836 | 1,066 | 24 | 57 | 49 |
| 其他 | 13 | 1,649 | 870 | 21 | 30 | 32 |
| 合计 | 168 | 12,079 | 7,040 | 182 | 343 | 415 |

Worker 仍有 611 行模块级赋值及 362 行导出清单。较集中的是 Windows 载荷程序、
恢复清单、通用 Worker 选用策略以及原生发布物保管组装。这些数值用于定位逐组复核，
可退出的范围仍由生产调用和历史类型合同证明。

### Worker 启动请求与失效错误交接

`620b60443` 与 `ff276f45a` 将 Linux 和 Windows 选定载荷的启动请求构造归入
Harness Worker。已有请求路径统一生成启动身份、复用待处理身份及转换交接后的
选用失效错误。各平台继续执行原授权检查。Windows 在原锁内用同一个请求校验器
完成弱引用登记，Coding 继续提供四个产品错误类型。

44 组前后对照覆盖新建身份、重试复用、启动请求指纹、锁内登记、授权失效、
异常因果和取消。四组现有离线用例逐项比较均为 184 项通过、同 90 项失败。
失败均来自归档载荷恢复探针，涉及历史保管轨迹和状态投影。Ruff 和定向 mypy 通过。
Linux 原生 `v2-active` 从实际 Coding Session 执行 Worker 查询并重新打开历史，
`ff276f45a` 的原生用例通过。Windows 原生用例仍待执行。

Coding 减少 10 行，Harness 增加 22 行，系统生产 Python 净增 12 行。
Coding 目录 37,774 行，目录外归属 521 行，共 38,295 行。相对固定基线减少
21,172 行，距 15,000 行还差 23,295 行。
[Harness 启动请求](../../../../src/loushang/harness/worker/payload/_selected_payload.py)
[Windows 请求交接](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)

### 普通启动和恢复的同入口基线

在 `d60d2b35a` 上通过 19 项既有离线场景。普通 Session 的恢复预检、基础插件
和 LSP 准备失败回滚、Catalog 与 owner generation 恢复、未交付的 Package
工厂释放、SDK 服务装配、错误的 composition set 拒绝，以及现行 Plan 下恢复并
保留原 Header 均有结果。此批无生产代码变动。

入口复核确认普通路径先经 Harness Writer 准入和 Package 工厂保护，再进入
`InitialCatalogHandoff.construct_startup`。恢复路径由 Harness
`construct_candidate` 在装配前后复核已提交 Plan，失败时由同一 Harness
清理未交付的候选。两个入口共享 Catalog 生效与撤销。Coding 向这条链路提供
composition set、可启用插件、资源策略和产品 Session 类型。
[普通和恢复入口](../../../../src/loushang/coding/composition/bootstrap.py)
[恢复候选](../../../../src/loushang/harness/session/_resume_continuation.py)
[Catalog 交接](../../../../src/loushang/harness/session/bootstrap_construction.py)

### 应用 Writer 与只读预览工厂

`1c26cb2ef` 将普通会话的应用 Writer 工厂构造归入既有 Harness Session Runtime，
由它核对所有权选项并从产品模板开出工厂。普通启动和后续 Resume 使用同一个 Harness
Transcript 绑定操作，将应用工厂与独立的只读预览工厂安装到产品会话类型。Coding
提供会话类型、产品标识和编解码模板。迁移前后的类型名称、继承和入口签名一致，
模板、工厂隔离及只读 Header 和快照配置也逐项一致。

普通 Writer 基线有四项因工作区祖先目录允许组写入而被权限守卫拒绝。`f920701c5`
让该测试模块复用原生 Transcript 的私有目录夹具，继续使用受管 pytest 路线和原有
Writer 准入规则。
[会话 Runtime 所有者](../../../../src/loushang/harness/session/agent_product_runtime.py)
[Transcript 工厂绑定](../../../../src/loushang/harness/transcript/product_session.py)

普通 Runtime 的 16 项及 Resume 与 Transcript 的 72 项基线均通过。候选上的
88 项用例标识和结果逐项一致，覆盖新建与重开、只读预览、存量入库、独占 Writer
拒绝、所有者撤回、未交付清理及关闭重试。两组基线各自在收集时载入原模块，运行
后段与候选提交重叠。候选整轮使用同一份提交后的生产代码。定向 Ruff、mypy 与
文档检查通过。

Coding 净减 4 行，Harness 增 20 行，系统生产 Python 净增 16 行。Coding 归属
38,094 行，其中目录内 37,573 行、目录外 521 行。较固定基线少 21,373 行，
较本地 `main` 少 1,297 行，距目标还差 23,094 行。

### Embedded Resume 复用应用 Writer 绑定

`8e596895a` 让普通新建和 Embedded Resume 使用启动时已经绑定到同一应用
Transcript 工厂的 Writer 类型。Harness Session 在历史检查、当前 Product
准入和原保留操作开始后，将已绑定的类型交给 Coding 的 Resume 构造入口。
Coding 的准备路径退出逐次生成名义 Manager 类及只读预览工厂的调用。工厂、
Writer 独占锁、Plan 与历史复核以及清理的实现和顺序沿用。

Linux 上迁移前后同一组 57 项全部通过，另有一项既有架构检查通过。证据覆盖
真实 Embedded Resume 的交付、准入撤回、取消、过期、部分失败、Writer 释放
和清理重试。新增断言核对普通新建与 Resume 的 Writer 类型相同。Ruff、定向
mypy 及包依赖边界检查通过。原生 Windows 和 macOS 本批未执行。

Coding、Harness 及系统生产 Python 行数均持平，测试源码净增 2 行。Coding
归属 38,045 行，其中目录内 37,524 行、目录外 521 行。较固定基线少 21,422
行，较本地 `main` 少 1,346 行，距目标还差 23,045 行。
[应用 Session 与 Resume 交接](../../../../src/loushang/harness/session/agent_product_runtime.py)

### Hosted Writer 工厂与受管 Header 验证

`fc2e830f3` 让 AppHost 从已选 Catalog 模板创建独立的 Writer 工厂。
Harness Transcript 沿用原文件命名、编解码和 Store 准入，锁、关闭与恢复
留在原所有者。Coding 退出原工厂创建回调。前后相同的 11 项回归通过，
候选另有 5 项受管根目录场景通过，覆盖首次创建授权、已有根观察和撤回授权。

`30931fd4e` 让 Managed Catalog 的 Header 验证使用已选 Writer 工厂的
Profile 准入。Writer 重开、导入以及删除和分叉时读取源会话均复用这份校验。
Coding 退出重复接线与三个组件内部导入名，仍提供原 Profile、编解码和
Header 合同。28 份压缩或 pickle 夹具未发现这三个名字。前后相同的 4 项
受管历史回归通过，候选另有 21 项通过，覆盖 Writer 独占、导入、重开、
失败后清理与重试。Ruff、定向 mypy 和文档检查通过。原生证据来自 Linux。

两笔合计 Coding 净减 21 行，Harness 增 18 行，AppHost 增 6 行，系统
生产 Python 净增 3 行。Coding 归属 37,949 行，较固定基线少 21,518 行，
距目标还差 22,949 行。
[Hosted Catalog](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)
[Writer Profile 与工厂](../../../../src/loushang/harness/transcript/session_factory.py)

### Resume Binding 的解码与历史投影

`8a5b2b680` 把 V2 记录的共同字段组装和 V1 选中分支投影的会话 ID 准入
归入 Harness Transcript。V2 仍先按 V1 合同验证历史字段与容量，再核对
当前格式的 intent 摘要并构造 V2。Coding 保留名义记录、摘要域与公开入口。

前后相同的 120 项回归通过，候选另有 5 项通过，覆盖实际首条输入提交和不支持
的效果所有者拒绝。Ruff 与定向 mypy 通过。Coding 减 11 行，Harness 增 7 行，
系统生产 Python 净减 4 行。
[Resume 记录所有者](../../../../src/loushang/harness/transcript/_resume_records.py)

### 启动时的语言服务器读取准入

`de448a820` 将旧读取器的拒绝归入 Harness 语言服务器发现。Coding 提供已选的
启用状态和原用户错误文本。拒绝仍在恢复准入之后、读取 LSP 配置之前发生。
同一个组件继续冻结启动配置，并在延迟启动时重新读取当前配置。

24 组源码前后对照覆盖启用、延迟、禁用及读取失败，配置结果、调用次序和错误一致。
启动基线的同 19 项回归全部通过，另有 11 项 LSP 聚焦回归全部通过，
两组去重共 29 项。Ruff 通过。迁移前后定向 mypy 均报告同 9 项启动服务
可空类型问题，`f1735220f` 区分传入与已绑定的服务变量后两份源文件的
定向 mypy 通过。源码树核对确认该修正只改变局部变量名称。
最终源码上的普通启动、SDK 服务装配和旧读取器拒绝共 3 项复验通过。
Coding 净减 1 行，Harness 增加 5 行，系统生产 Python 净增 4 行。
Coding 归属 38,294 行，较固定基线减少 21,173 行，距目标还差 23,294 行。
[语言服务器发现](../../../../src/loushang/harness/workspace/process/language_server_discovery.py)

### 独立 Goal 的 Session 启动和工具作用域

`f41bd077b` 使独立 Goal 和仓库 Goal 的 Session 所有者直接从现有
`SessionGoalExecutionProfile` 生成工具作用域。HarnessWork 用同一 Profile
装配和核对会话，并在原清理围栏内创建 SDK、创建或恢复 Session。Coding 提供
原模型、composition set、审批接口和按场景选择的提示词。SDK 签名与三条提示词
分支逐项一致。`ca3b5dab9` 使私有关闭端口接受同一运行时返回的具体 Session 类型。

10 组 SDK 替身对照覆盖新建、恢复、模型和仓库规划、无效输入、取消、构造失败
及清理失败，调用次序、参数和结果一致。迁移前后相同的 9 项定向回归和
1 项拒绝用例通过。Linux 本机持久化用例前后均在 Transcript Writer 目录所有权
检查处返回 `transcript_writer:unsafe`。当前执行用户为 1001，文件系统根目录
的所有者为 65534。本机持久化成功路径仍待合适环境验证。Ruff 和定向 mypy 通过。

Coding 减少 6 行，HarnessWork 增加 20 行，系统生产 Python 净增 14 行。
Coding 归属 38,288 行，较固定基线减少 21,179 行，距目标还差 23,288 行。
[HarnessWork 会话归属](../../../../src/loushang/harnesswork/integrations/session_goal.py)
[Coding Goal 配置](../../../../src/loushang/coding/adapters/goal.py)

### Worker 已选清单的读取限额

`55d0b3b3d` 将普通 Session 启动、Linux 和 Windows 收据签发、原生候选观察的
已选 Worker 清单读取统一接到 Package Product。原清单读取入口继续使用
16 文件、16 MiB 上限。只读候选沿用原 Manifest Reader，并从同一组件取限额。
收据后续载荷复核保留原独立限额。Coding 移除启动和收据层的重复配置。
[Package Product 的读取入口](../../../../src/loushang/harness/package_product/product_worker_candidate.py)

`22ae3ae5f` 和 `55d0b3b3d` 上各有 58 项通过、7 项按原选择器跳过。
相同普通启动公开签名及五组前后对照一致，涵盖选用成功、收据不匹配、只读候选
未绑定和两条读取错误路径。对照核对实际传入的读取上限和围栏检查顺序。
Ruff 和六个源文件的定向 mypy 通过。Windows 原生未在本批运行。

Coding 减 5 行，Harness 增 8 行，系统生产 Python 净增 3 行。未新增兼容外观，
已退出 Coding 两处限额配置。Coding 目录 37,136 行，加目录外 521 行共
37,657 行，较固定基线减 21,810 行，距 15,000 行差 22,657 行。

### 私有数据 Journal 的存储名称与容量

本批将 POSIX 恢复、恢复确认和备份过期的日志名与缺省容量交还给现有
Harness Plugin Management Journal。Windows 的删除、恢复、确认、发布和
过期继续使用各自的读取、写入和重放组件，并由这些组件提供原配额。
Coding 提供 Arch 的记录类型、身份、原生前缀和产品错误。没有新增兼容入口。

定向 103 项通过，包含原有日志文件字节、权限、超限拒绝、追加重试和重放。
初次切换揭示 POSIX 的持久解码类型必须独立于失败的执行记录工厂，已恢复
该绑定。Windows 测试直接在原写入口验证 16 MiB 旧限额。Windows 相关探针
运行在 Linux 上，原生宿主验收另需证据。一次 CLI 基线尝试和源码切换重叠，
子进程读到混合版本并提前退出，前后对照采用冻结的日志字节和错误样本。
候选的三种真实 CLI/SDK 回放均通过，覆盖删除、恢复、过期及重复执行。
这组 CLI 回放与故障探针修正重叠，修正后的 103 项定向检查另行完整复跑。
Ruff、14 个生产文件的 mypy 和文档检查通过。

相对 `59a780b36`，Coding 减 28 行，Harness 增 12 行，系统生产 Python
净减 16 行。Coding 目录 37,141 行，计入目录外 521 行后为 37,662 行，
较固定基线减 21,805 行，距 15,000 行目标差 22,662 行。

### Windows 备份保留和验证入口

`dd03843c9` 让 Windows 备份候选客户端直接使用原 Harness Package Product
所有者的保留和验证方法。Coding 的两处私有所有者转发退出。入口继续接收原参数，
包括验证的 `backup_id_value` 关键字。产品记录类型、备份种类、历史检查、
离线锁、归档恢复和过期规则沿用原实现。

同一组 48 项既有定向用例前后全部通过，涵盖归档读写、部分发布、描述符释放、
过期状态投影和 CLI。归档动作探针直接观察 Harness 的实际验证方法，冻结期望
保持一致。Ruff 和定向 mypy 通过。此批证据来自模拟 Windows IO，
原生 Windows 备份和恢复仍待相应平台验收。

Coding 和系统生产 Python 各净减 12 行，Harness 生产源码净变化为 0，
测试源码净增 1 行。Coding 归属 38,276 行，较固定基线少 21,191 行，
距目标还差 23,276 行。
[Windows 备份所有者](../../../../src/loushang/harness/package_product/_private_data_custody.py)

### POSIX 私有数据只读入口

`171638391` 让删除预览、归档校验、恢复预览、恢复确认校验和过期预览共用
原 Harness 只读所有者的 `open` 入口。Coding 提供 Installation roots 和归档策略。
源码逐项对照确认从工作区身份复核到只读 epoch 交接的操作体一致。实测关键字参数
保持一致，历史模块路径仍解析到原读取类，类引用 pickle 往返一致。
退出的还有 7 个在本模块无使用、未列入模块导出表且仓内无调用方的旧重导入。
迁移前后相同的 24 项回归均通过，覆盖 Linux 归档、删除中断重开和过期操作，
以及 SDK/CLI 在部分状态、缺锁和工作区被替换时的只读拒绝。
Ruff 和定向 mypy 通过。

Coding 和系统生产 Python 各净减 34 行，Harness 源码净变化为 0。
Coding 归属 38,242 行，较固定基线少 21,225 行，距目标还差 23,242 行。

同一提交静态定位到 978 行同名重导入。筛查条件为当前模块无名字读取，且名字
不在字面量导出表内。这个范围仍包含供其他模块、动态测试替身或历史导入使用的
入口。按实际调用方复核后才能计入可退出规模。
[POSIX 读所有者](../../../../src/loushang/harness/package_product/_private_data_custody.py)

### 启动与恢复的旧重导入

`8f87671c8` 移除 Composition 与 Resume 七个模块中的 26 个旧重导入。
原动作已从 Harness 或当前 Coding 所有者调用。仓内源码、测试、文档和
28 份压缩历史夹具未发现对这组旧入口的依赖。源码树对照只有所列导入退出。

48 个显式导出和 6 条历史模块路径核对一致。46 个可读取的签名和
47 个导出对象的协议 4/5 pickle 一致，原重导入涉及的 24 个可序列化对象
仍由原所有者按同字节恢复。
两组回归从相同入口分别比较 58 和 8 项，累计 64 项通过及同 2 项基线失败。
基线失败是未知 SDK 名称触发 Harness 提前导入，以及 Linux Worker 架构检查的
导入清单与当前接口路径不符。Ruff 通过。此批为导入兼容面清理，原生平台整体验收另计。

Coding 和系统生产 Python 各净减 78 行，Harness 源码净变化为 0。
Composition 减少 57 行至 4,335 行。Resume 减少 21 行至 1,904 行。
Coding 归属 38,164 行，较固定基线少 21,303 行，距目标还差 23,164 行。

### Resume 编解码旧重导入退役

`42279132f` 删除八个 Resume 模块中的 31 个旧重导入及 5 个无消费者的
私有转发。仓内调用扫描与 28 份压缩或 pickle 夹具核查未发现依赖。
33 个保留函数和类的签名、历史模块解析与协议 4/5 pickle 字节一致。
前后同一组 48 项 Linux 回归通过，覆盖历史预览、输入查询、模型结果和
Writer 恢复。Ruff、定向 mypy 和文档检查通过。

`66064a360` 让 C50 与 C54 已有检查接受 Resume 到 Worker Journal 的旧导入
边退出。C54 继续限制原模块准许的 Worker 导入。C50 进一步核对时发现
`7675e9282` 已迁入 AppHost 的 `ProcessLaunchRequest` 类型依赖遗漏在
原清单中。`7fce62c19` 让清单接受已存在的公开类型边，C50 和 C54 的
相关检查均已通过。架构测试源码净增 10 行。

Coding 与系统生产 Python 各少 89 行，Harness 源码持平。含本轮 Binding
解码迁移后，Coding 归属 37,849 行，较固定基线少 21,618 行，距目标还差
22,849 行。

### Base 与 Resource Catalog 的旧重导入

`ee961fa3b` 删除 Base 和 Catalog 中九个已无消费者的重导入。静态检查与
28 份压缩或 pickle 夹具扫描未发现依赖，18 个保留对象的签名、历史模块
别名及协议 4/5 pickle 字节对照一致。Coding 与系统生产 Python 各少 21
行，Harness 行数持平。Coding 归属 37,977 行，较固定基线少 21,490 行，
距目标还差 22,977 行。

同一组 47 项检查在修改前后均为 46 项通过和 1 项失败。失败项仍强制要求
`11d025f56` 已退出的普通 Worker 导入边。`7896a7ee5` 放宽这一条既有
清单条件，其余约束沿用，单独复跑通过。测试源码净增 3 行。Ruff、定向
mypy 和文档检查通过。

### Plugin Lifecycle 的历史重导入

`902db32b2` 退出十个旧重导入。管理执行、状态投影和文件读取已有 Harness
Plugin Management 与 Journal 所有者。两处 Windows 描述符读取检查直接
导入原 Harness Journal 函数。仓内消费者扫描和 28 份压缩历史夹具未发现
其余九个名字需要从原 Lifecycle 模块导入。原模块别名、显式导出和有历史
模块身份的布局函数继续可用，14 个对象的签名及协议 4/5 pickle 字节一致。

相同定向集合前后均为 4 项通过、2 项原生 Windows 跳过。候选另有 11 项
通过，覆盖启用状态迁移、缺失锁及既有状态树读取。两项 Linux 跨进程身份
与孤儿修复用例在基线运行和候选独立复跑中均触发原 20 秒子进程握手时限。
基线宽跑在记录到 30 项通过及这两项超时后停止。一项定向诊断保留原 20 秒
时限，在第 12 秒捕获到子进程正在首次安装的 staging 后读取并重放 Harness
Package 生命周期日志。诊断确认进入了安装事务，完整握手和恢复仍待验证。
Ruff 和定向 mypy 通过。

Coding 和系统生产 Python 各净减 26 行，Harness 和测试源码行数持平，
未新增兼容适配。Coding 归属 38,019 行，其中目录内 37,498 行、目录外 521 行。
较固定基线少 21,448 行，较本地 `main` 少 1,372 行，距目标还差 23,019 行。

### 工作区插件成员键与旧导入

`cb99f51e8` 让旧管理装配与已安装 Continuity 准备从 Harness Session
构造工作区插件键。成员证据、进程 owner 和 runtime claim 复用同一校验。
Coding 提供产品身份及原错误策略。39 组有效或拒绝的键结果、序列化字段及公开签名
与父版本一致。迁移前后同选的 50 项插件生命周期用例全部通过，另有 6 项
原生平台场景本轮未运行。

`73c8db6ad` 退役 28 个已无调用的 Worker 和 Plugin Management 重导出。
保留其 Harness 定义和正在使用的产品记录、命令、读写及旧数据入口。
同一组 Worker 历史、回执、启动门和 Windows 恢复模型回归前后各 59 项通过，
各跳过 1 项。两个已有依赖检查确认允许这些旧导入退出。C50 还核对了六个先前已
接管 Worker 调用的 Harness 文件，许可范围按实际模块和符号记录。

相对 `957c9fddb`，Coding 减 93 行，Harness 增 10 行，生产 Python 净减
83 行。Coding 目录 37,235 行，目录外归属 521 行，共 37,756 行。较基线
`5d88cb405` 减 21,711 行，较本地 `main` 减 1,635 行，距目标差 22,756 行。
仓库脚本观察到 11,198 条分类导入边和 108 条 Coding 一级组件间依赖，扫描范围内
没有其他 Loushang 顶层包对 Coding 的反向导入。Package 对 Coding 内仍有 6 个
直接依赖组件，共 24 对去重模块依赖，已没有到 Plugin Manager 的直接依赖。

### Worker 历史限额统一归入原 Journal

`e976666fb` 将 Linux 检查点读取、发布、修复和回滚使用的缺省限额绑定到
Harness 检查点 Journal。Windows 的 Supervisor 复用既有 Supervisor 配额，
C5 Journal 接管记录、字节和 Head 限额，Windows 历史源 owner 同时约束记录
解码和原生文件枚举。受益入口包括普通会话选用的收据 Reader、当前状态读取、
离线恢复和已保留历史的校验。Coding 只传原业务记录类型、作用域及错误。
废弃的私有 History Access 别名已移除，真实读写继续使用同一个 Harness 类型。

迁移前后同选回归各 259 项通过、1 项跳过。Windows Journal 的故障探针已从旧
Coding 常量转到实际 Journal 的限额端口，原文件内容、错误、描述符关闭顺序与
资源泄漏断言继续通过。候选另通过 14 项 SDK 检查和 C54 单向依赖检查。Ruff、
10 个生产文件的 mypy 与文档检查通过。Windows 探针在 Linux 上模拟原生调用，
Windows 宿主验收另需证据。

相对 `f4f0a8304`，Coding 减 54 行，Harness 增 12 行，系统生产 Python
净减 42 行。Coding 目录内 37,181 行，计入目录外 521 行后为 37,702 行，
较固定基线减 21,765 行，距 15,000 行目标差 22,702 行。

### Fenced Catalog 直接绑定 Store base 与能力插件

普通 Coding Session 由 `SessionStartupCustody` 持有当前 Store base 与已准备的
能力插件，直接用 `ProductWorkspaceBaseSession` 绑定。联合绑定在同一个 Provider
构造事务内交付，独立 base 及仅能力插件也沿原有 Binder。原生产路径中的 builtin
准备对象、Session 对象和 Catalog 中的重复字段退出。公开兼容构造仍在原
Selected Product Scope 内创建原名义类型。Coding 提供具体 base 类型和产品策略。

相同的 13 项生产入口用例前后通过，候选另通过仅 Store base 的公开会话恢复。
测试覆盖同一运行租约的 base/LSP/Arch、能力构造失败释放与禁用或移除 base 后
仍绑定 LSP。两个兼容入口在替代 Store 上的返回类型及字段检查一致。
首轮漏接具体 binder 的运行时导入，已修正并重跑。Resource Catalog 原依赖检查
允许已退役的单一导入边退出，复验通过。Ruff、定向 mypy 和文档检查通过。

相对 `164fce66a`，Coding 减 12 行，Harness 减 32 行，系统生产 Python 净减
44 行。未新增兼容适配，移除五个旧重导出与私有审批目录转发。Coding 目录
37,169 行，计入目录外 521 行后为 37,690 行，较固定基线减 21,777 行，
距 15,000 行目标差 22,690 行。

### Worker 编解码入口与 SDK 懒加载

`9cf5cf252` 将收据、启动门、原生批准和选用日志切到 Harness 编解码函数的
直接导入，并移除 13 个 Worker 模块里无调用方且未列入显式导出表的旧重导入。
迁移前后相同 52 项离线回归均通过。13 个模块的显式导出、历史导入、可读签名
及可 pickle 对象的协议 4/5 往返结果逐项一致。
[Harness Worker 编解码器](../../../../src/loushang/harness/worker/history/_base_codec.py)

`ac20faa30` 将未知 SDK 名称拦在 Coding 导出表上。已声明名称仍由 Harness 解析。
19 项懒加载、入口导出及签名检查通过。`9ad26e93d` 将 C54 清单中七项已退出
的具体导入改为可缺省，并允许恢复清单直接调用既有 `_RecoveryFacts` 类型。
7 项 C54 检查全部通过。仓库导入图扫描 2,049 个模块及 11,228 条边，Harness、
AppHost 和 HarnessWork 到 Coding 的反向导入均为 0。原生 Windows 的整体验收另计。

Worker 批次净减 23 行，SDK 修复增 3 行，Harness 源码净变化为 0。
本批 Coding 与系统生产 Python 各净减 20 行。Coding 归属 38,144 行，其中目录内
37,623 行，目录外 521 行。较固定基线少 21,323 行，较本地 `main` 少 1,247 行，
距目标还差 23,144 行。

### Worker Supervisor 直接打开原日志

`1041dd0ed` 将 POSIX 启动、载荷恢复和历史保留绑定到原 Package Product 的
`open_current` 方法。Windows 启动与恢复清单直接构造原 Supervisor，现有显式导出
保持原入口。POSIX 旧模块名仍能调用同一方法，内部转发函数的反射名称和返回注解
随目标方法变为 `open_current` 和 `Self`。两端无效 Product 的异常类型与文案均一致。
Coding 继续提供现有产品标识、日志限额和保留历史读取器，持久格式和日志状态机沿用。
迁移前后同一批 58 项回归均通过，覆盖 Linux 分段、重开和检查点，及 Windows
恢复清单的离线模拟。迁移后另通过 7 项 C54 检查。Ruff 与四文件定向 mypy 通过。
[POSIX Supervisor 所有者](../../../../src/loushang/harness/package_product/_posix_worker_journals.py)

Coding 和系统生产 Python 各净减 6 行，Harness 源码净变化为 0，没有新增兼容层。
Coding 归属 38,138 行，其中目录内 37,617 行、目录外 521 行。较固定基线少
21,329 行，较本地 `main` 少 1,253 行，距目标还差 23,138 行。

### 恢复 Worker 载荷的冻结验证

归档探针曾替换 Coding 中的 Product 类型别名和 Supervisor 工厂。
`1041dd0ed` 之后旧 Product 类型别名已经退出，探针在调用实际恢复操作前就会失败。
更早的 Worker 交接批次也记录过同一载荷探针的 90 项失败，当时原打开入口仍在，
但探针替换的工厂无法执行 Harness 的 `open_current`。

`c84605716` 在现有 Harness Product 与 Supervisor 边界设置原来的测试输入。
真实 `open_current` 仍负责类型和当前性检查，探针只给真实 RootedSupervisorJournal
提供原来的受控访问与故障注入。未重新捕获任何夹具。113 组原始冻结结果全部匹配，
包括持久记录字节模板、调用顺序、故障触发、部分删除、重开及重试。原 RepairJournal
的 40 个场景也全部通过。这些 Linux 结果覆盖受控异常与真实文件操作，原生 Windows
和实际进程竞争仍需独立证据。
[冻结恢复探针](../../../../tests/coding/probe_worker_payload_recovery_compatibility.py)

按 JUnit 用例标识，将当前结果与旧 Worker 交接回归逐项对照。原 274 项全部通过，
包括原先失败的 90 项。另有 40 项修复日志及 7 项 C54 架构检查通过。

本次只调整验证代码，Coding 归属仍为 38,098 行，距目标还差 23,098 行。

### 主要组件的体量与依赖

在 `94415e877` 对 Git 跟踪的 438 个 Coding Python 文件取 AST 行跨度。
函数体统计直接语句，剔除函数文档字符串，与所有导入行互斥，嵌套跨度按文件去重。

| 组件 | 物理行 | 导入 | 函数体 | 其余行 | 入度 | 出度 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Package | 12,110 | 3,327 | 785 | 7,998 | 12 | 6 |
| Composition | 4,393 | 920 | 1,352 | 2,121 | 12 | 14 |
| Hosted | 4,138 | 1,017 | 951 | 2,170 | 1 | 10 |
| CLI | 2,682 | 784 | 813 | 1,085 | 2 | 16 |
| Resume | 1,962 | 520 | 341 | 1,101 | 6 | 5 |
| Adapters | 1,939 | 446 | 459 | 1,034 | 4 | 4 |
| Session | 1,760 | 410 | 578 | 772 | 9 | 9 |
| Plugin Manager | 1,539 | 416 | 249 | 874 | 4 | 5 |
| Runtime | 423 | 112 | 95 | 216 | 6 | 4 |
| 根组件 | 209 | 30 | 36 | 143 | 8 | 3 |
| Coding 目录合计，含其余组件 | 37,949 | 9,416 | 7,153 | 21,380 | — | — |

函数体含产品规则和委托，余量含声明、签名、注释与空行。后续预算需要核查
Package 的 7,998 行，以及 Composition、Hosted 合计的 4,291 行，逐项确认声明
由谁提供，以及哪些产品记录必须保留身份、字段和读写入口。

按当前 Package 文件名前缀定位后续候选。Worker Windows 的 42 个文件中有
1,701 行在导入和函数体之外。Worker 共用及 POSIX 的 49 个文件中有 2,224 行。
两组共定义 180 个类，其中 151 个显式列于本模块的 `__all__`。下一步沿普通
Session、原生 CLI 和历史读写器追踪两组共用的记录、校验配置与类型消费点，并用
项目的导出清单和存量读写回归验证能退出的旧声明。显式导出计数用于定位，支持范围
仍以发布合同和持久读写入口为准。

沿真实生产入口复核了三个候选。`composition/bootstrap.py` 的常规启动跨度中，
插件工作区准入、工厂与 Catalog 交接、启动完成已分别由 Harness 接管。其前置
`prepare_managed_plugins` 提供 Coding 布局、类型、审批和错误，Harness 已执行
锁、恢复、暂存目录和所有者交接。`package/product_runtime.py` 的开库、围栏、
候选选用和普通 Session 工厂同样接到现有 Harness Package Product。
`hosted/bootstrap.py` 的发现、原生 Writer 选择和未交付清理已接到 AppHost。
三处仍有产品选择及对接成本，未将外层函数跨度计入可删预算。

相对本地 `main`，组合候选的 `src/loushang` 跟踪 Python 净减 494 行。Coding
目录减 792 行，Harness 增 213 行，AppHost 增 94 行，HarnessTUI 增 4 行，其余
净减 13 行。归属计量计入目录外变化后，Coding 相对本地 `main` 减 805 行。

同一提交使用仓库导入图脚本扫描全类别导入。图含 2,049 个模块、11,252 条边，
Harness 和 AppHost 到 Coding 的反向导入均为 0。表中出入度仅含 Coding 内部，
按不同一级组件间的有向依赖去重，全图共 108 条组件间边。

### 历史候选与验证

在 `9a49799e9` 上按 AST 覆盖统计合并导入和函数体语句（含文档字符串），Coding 目录有 20,880 行
落在两者之外，包含字段、类型、公开签名、产品配置、注释与空行。Package 目录有
12,082 行。移除全部函数体和导入仍不能达到 15,000 行，剩余声明的归属与实际保留
成本需按真实消费者和数据合同核实。

自 `f741dad7e` 起，Coding 减 437 行，Harness 增 20 行，AppHost 减 3 行，
系统生产代码净减 420 行。AppHost 接管 Hosted 连续性请求校验和尝试状态，
历史回调打开路径退出。Harness Transcript 接管普通和 Hosted Resume 的同一
Writer 获取过程。旧 Package Materializer 的回退构造归 Session 启动选择，
POSIX 备份投影与恢复共用 Installation 根。Windows Worker 的检查点、持久基座、
清单和崩溃审阅沿用现有 Harness owner，冗余转发入口退出。保留 Worker 历史记录、
文件名和预备日志的公开兼容路径。

Hosted 43 项通过，Resume 与 Hosted Catalog 46 项通过，前台 Catalog、启动与架构
检查 27 项通过。旧 Hosted 冻结探针前后同为 22 项通过、9 项失败。实际观察值对比
发现 Catalog 记录移动会修改 pickle 类名和 Resume Source 的构造签名，已撤回该
候选（`e76681783`）。Windows Worker 定向回归 230 项通过，原生相关用例跳过
50 项。Linux Worker 真实候选事务与错误平台拒绝两项通过。Linux 公开 Session
与崩溃恢复两项的宿主运行时结果见下文。私有数据 CLI 删除、重放、错误存储状态与
保留归档 6 项通过，备份根直连之后的格式和归档检查另有 3 项通过。
正常和 fenced Capability 的同一审批时钟校验归原 Harness Approval。使用各自可编辑
安装元数据且来源校验实际启用时，迁移前后同一批 16 项均通过。全量静态导入图没有
发现 Harness 或 AppHost 反向导入 Coding。
P1–P4 整体验收与最终归属复核仍待完成。

### 插件入口与旧工作区切换边界

候选 `4e82c30f0` 的 Coding 目录有 38,064 行，目录外归属 532 行，共 38,596 行。
相对固定基线减 20,871 行，距目标还差 23,596 行。相对上一候选，Coding 减
10 行，Harness 增 39 行，系统生产 Python 增 29 行。新增代码用于统一持久 Plugin
布局入口及独立状态命令的工作区读取、参数解析、错误输出和 JSON 序列化。没有新增
兼容入口。Windows 原生恢复用例直接调用已接管生产检查的状态 owner。

真实旧工作区与持久布局的定向检查共 12 项通过，Windows 原生用例跳过 1 项。
插件状态的 15 项现有回归通过。独立命令与父提交的 7 组结果一致，覆盖帮助、缺参、
默认及显式组合、工作区不可用和错误码。相关源码类型检查通过。

按本地架构方法 `0f9bd3f` 复核旧切换入口。若退役 `loushang-package-cutover`
的旧审阅与接纳选项，三条首次围栏前的快照准入及一条本地接纳入口共 70 行函数
跨度，已确认其源码中仅由这些选项调用。另有 CLI 参数绑定和测试需要随选项调整，
尚未计入删除量。Package 内 27 个 `legacy_*.py` 共 1,706 行，其中包括默认
切换仍使用的审阅、接受收据、复读和续跑。已围栏用户可能需要这些操作来恢复部分
完成的接纳。ARD-008 要求未围栏旧工作区仍可正常启动。当前生产选项均保留，以上
数字用于决定可退役范围。

本次从真实 CLI 和管理 SDK 入口复测 13 项，全部通过。覆盖首次围栏后重放、
活跃与已移除插件混合迁移、旧 Theme 接纳并在当前 Session 可见、拒绝未就绪状态时
无写入、只读审阅，以及工作区被替换时拒绝读取与拒绝恢复待完成写入。用例中模拟目录
替换的入口已经在 Harness。目录身份复核仍约束当前 Product 的读写，不宜随旧格式退出。
这组 Linux 验证从 `7ec910d19` 启动，运行期间提交了独立的 Worker Supervisor 直连。
[管理 SDK 准入](../../../../src/loushang/harness/cli/plugin_management.py)

### 终端会话的操作绑定与取消

`5e6a6267c` 让普通终端、全屏终端及历史恢复入口复用 Harness 的会话操作绑定。
动态模式的命令与 Shell 从同一个当前会话读取器取值。操作入口继续在调用时检查活跃
会话，无法使用时沿用原拒绝分支。固定模式仍在构造时捕获控制口。HarnessTUI 通过原有
命令、Shell 和取消绑定装配控制器，Coding 提供 `/goal` 与 `/plugins` 的产品命令及呈现。
现有 Coding 操作解析器保留原签名，委托同一个 Harness 绑定。
[Harness 会话操作绑定](../../../../src/loushang/harness/session/operations.py)
[HarnessTUI 控制器](../../../../src/loushang/harnesstui/conversation/controller.py)

迁移前后同一批 53 项回归的用例标识与结果一致。覆盖能力拒绝、旧会话结果丢弃、
当前工作区重验、Shell 输入与取消。定向 Ruff 与 mypy 通过。
候选另通过 62 项终端入口与边界回归，覆盖普通终端、全屏终端、历史只读显示、
首条恢复输入，以及恢复拒绝、取消和 Writer 交接。
三个模块的现有公开函数签名和显式导出逐项一致。全树导入图共扫描 2,049 个模块、
11,230 条边，Harness、HarnessTUI、AppHost 和 HarnessWork 到 Coding 的反向导入为 0。
Coding 净减 28 行，Harness 增 17 行，HarnessTUI 增 28 行，系统生产 Python 净增
17 行。Coding 归属 38,098 行，其中目录内 37,577 行、目录外 521 行。较固定基线少
21,369 行，较本地 `main` 少 1,293 行，距目标还差 23,098 行。

### 前台 Hosted stdio 的解析、子进程请求与准入

`7675e9282` 把 stdio 参数解析、终端客户端的子进程启动请求编码，以及应用
attempt 调用前的开关和时限检查归入 AppHost 的现有前台组件。`e66ceac2c`
修正初次接线的参数名。CLI 和子进程共用相同的路径选项顺序。旧解析入口继续
拒绝其返回值无法表达的发现开关。前台应用只在显式执行路径准备 Session 根，
仍由原运行及清理作用域接管。Coding 保留帮助文案、命令及 Product 构造。

对照父提交，18 组解析和 7 组准入案例的观察一致。公开函数和构造签名、完整子
进程请求及其解析结果一致，覆盖错误、派生开关、路径重叠和无写入。Ruff、
四文件定向 mypy 和包依赖事实检查通过。选中的 47 项回归中，迁移前有 45 项
通过。迁移后其中 44 项在同组运行通过，真实进程结清用例在同组运行触发 35 秒
时限，随后保持原时限独立复跑通过。另两项受管 Mux 崩溃恢复在前后两轮均因
验证环境缺少项目的 `loushang-mux` console script 而提前退出。按项目声明
临时补齐该入口后，当前候选的两个原生 Linux 场景均通过，覆盖 cwd 与 user_home
历史的跨进程恢复。47 项选定用例在候选及定向复跑中均通过，临时入口已清理。

Coding 净减 30 行，AppHost 净增 54 行，系统生产 Python 净增 24 行。
Coding 归属 38,053 行，其中目录内 37,532 行、目录外 521 行。较固定基线
少 21,414 行，较本地 `main` 少 1,338 行，距目标还差 23,053 行。
[AppHost 入口解析与子进程请求](../../../../src/loushang/apphost/integrations/_foreground_launch.py)
[继承 stdio 的启动与清理](../../../../src/loushang/apphost/integrations/_foreground_stdio.py)

### Hosted 产品命令直接使用 Session 的注册绑定

`1193e9e19` 让 AppHost 从现有 Harness Session 的命令绑定执行 Hosted
`/lsp`，与普通 Session 共用同一处理函数。Coding 声明该命令的只读与
变更准入，并保留状态展示。AppHost 在已有的执行 guard 下继续加入被中断的
停止操作，释放 guard 前取得实际结果。Coding 的独立调用分支退出。

前后相同的 8 项回归均通过，覆盖 Hosted 与 RPC 命令发现、只读状态、忙碌拒绝、
工作区路径拒绝、服务器停止与原回显。另有 3 项临时探针通过，确认实际调用
注册的处理函数、只读调用响应取消、停止已经开始后先结清，以及缺少绑定时拒绝。
Ruff、定向 mypy 和文档检查通过。
Coding 净减 8 行，AppHost 增 17 行，Harness 行数持平，系统净增 9 行。
Coding 归属 38,005 行，较固定基线少 21,462 行，距目标还差 23,005 行。
[Hosted 命令分派](../../../../src/loushang/apphost/integrations/_session_commands.py)

### 普通提示词和 MethodPlan 的终端生命周期

`57376caa1` 让普通提示词与固定 MethodPlan 共用同一个 HarnessTUI 准备、
监听、退订与释放过程。普通提示仍逐轮提交，计划仍由原 Work owner 提交。
取消继续沿原清理出口传播，退订失败仍优先保持原错误边界。两条 Coding 入口
继续选择原渲染器、模型和 Work Profile。HarnessWork 在调用者省略会话 ID
读取器时提供原延迟行为。Harness Host 共用一个读取实现，分别保留运行时的严格
读取和终端所需的降级值。

迁移前后相同的 20 项定向回归通过，另有 2 项既有架构检查通过。44 组调用
轨迹对照覆盖普通与固定计划、取消、错误呈现、释放开关、退订与释放失败。
10 组会话标识输入的结果和异常一致。两条 Coding 命令和原严格读取入口的
公开签名一致。首次基线广跑在 118 项通过后收窄，本批验收采用前后相同的
定向集合。Ruff 和五文件定向 mypy 通过。

Coding 净减 1 行，Harness 增 22 行，HarnessWork 增 5 行，HarnessTUI
减 26 行，系统生产 Python 行数持平。Coding 归属为 38,045 行，其中目录内
37,524 行、目录外 521 行。较固定基线少 21,422 行，较本地 `main` 少
1,346 行，距目标还差 23,045 行。
[终端准备与销毁](../../../../src/loushang/harnesstui/conversation/plain_prompt_host.py)
[Work 提交与会话读取器](../../../../src/loushang/harnesswork/integrations/session.py)

### Hosted 启动准入与剩余范围

候选 `e2ad1d4f9` 的 Coding 目录有 38,030 行，目录外归属 532 行，共 38,562 行。
相对固定基线减 20,905 行，距目标还差 23,562 行。本批 Coding 减 34 行，AppHost
增 92 行，系统生产 Python 增 58 行。AppHost 接管 Hosted Goal 配置的路径、预算
和截止时间准入，以及显式本地监听的连接根准入、发现范围和启动描述。Coding 保留
两类 Goal 的产品预算、仓库审阅策略、公开构造及原错误顺序。没有新增兼容入口。

Hosted Goal 配置检查 25 项通过，两条公开构造签名和 1,080 组前后观察一致。显式
监听启动 7 项通过，一条公开构造签名和 180 组前后观察一致，其中包含无写入、拒绝
重叠目录、无效端点以及发现开关。定向类型检查通过。

真实 Hosted Goal 的计划、Method 和验证查询用例通过。本地发现后从两条历史范围
恢复、接收回复并分离的真实用例最初在等待回复时超时。诊断确认共享虚拟环境的
editable 安装指向另一源码根，Capability 的原始分发来源校验拒绝了恢复。在各自使用
同一工作树的本地安装元数据、保留原调用和时限时，迁移前监听方法和当前实现各通过
同一用例。临时测试环境已清理，生产来源校验保持生效。

最新体量按跟踪的 Python 文件统计。函数体仅计直接语句的物理范围，去除导入和函数
文档字符串，嵌套范围去重。表内的函数体也包含委托调用和产品逻辑。

| 组件 | 文件 | 物理行 | 导入 | 函数体 |
| --- | ---: | ---: | ---: | ---: |
| Package | 168 | 12,078 | 3,334 | 811 |
| Composition | 19 | 4,399 | 920 | 1,370 |
| Hosted | 48 | 4,162 | 1,024 | 971 |
| CLI | 27 | 2,676 | 781 | 821 |
| Resume | 18 | 1,962 | 520 | 341 |
| Adapters | 25 | 1,957 | 447 | 462 |
| LSP | 20 | 1,877 | 376 | 342 |
| Session | 5 | 1,778 | 410 | 593 |
| Plugin Manager | 16 | 1,583 | 390 | 268 |
| Coding 目录合计 | 438 | 38,030 | 9,401 | 7,283 |

同一候选的全类别模块导入图有 2,049 个节点，未发现 AppHost 或 Harness 对
Coding 的反向导入。按 Coding 一级目录将来源和目标去重，Package 入度 12、
出度 7，Composition 为 12/14，Hosted 为 1/10，Adapters 为 4/4。
Package 到 Plugin Manager 的 36 条去重模块依赖适合优先检查。布局、读写门面
与实际执行分别追溯，避免把改变导入方向误计为减少 Coding 归属。

按此统计，导入和函数体的并集最多覆盖 16,684 行。两者之外至少还有 21,346 行，
其中包括标准签名、数据类、Profile 和注释。要达到 15,000 行还需要对声明、产品
策略与兼容合同逐组归属，不能把上述语句跨度当作实际可删除量或领域下界。

### Package 的工作区布局与私有目录

Package 读取、归档和 Installation 准备直接复用 Package Product 的布局与私有目录
策略。Harness 统一生成工作区 scope ID，在启动、安装、备份和恢复中执行私有目录
准备。Coding 的 Package 保存产品路径绑定及既有名义类型。Plugin Manager 沿用原来
的导入入口，旧 pickle 解析到同一类型和函数。真实旧布局 pickle、五个布局入口签名
以及三组目录权限与拒绝结果均与父版本一致。

相对 Hosted 候选，Coding 增 41 行、Harness 增 6 行，系统生产 Python 增 47 行。
增量来自显式直连导入、历史身份绑定和两条调用链共用的私有目录策略。去重模块图中
Package 到 Plugin Manager 从 36 条直接依赖降为 0，依赖方向检查通过。已有的布局
及兼容检查 11 项通过，目录权限、Git 源启动和归档回归 5 项通过。

从 `55b422eca` 候选启动的 Linux 原生宿主专项两项通过，涉及已安装 Product 的公开
Worker Session 入口，以及注册后、执行效果前崩溃并恢复。上述布局和目录迁移随后
分别通过定向检查。Windows 原生与 P1–P4 整体验收仍待完成。

### 旧本地包结清直接打开已选清单

旧本地包采用与默认切换复用 Harness Package Product 的只读 Epoch 和已选清单读取。
结清仍先关闭接纳与来源消费检查的读取器，再获取清单租约核对 Desired State、安装
身份和交接证据。清单打开、锁与关闭沿用同一执行体。Coding 仅提供原布局类型和
来源目录策略。独立导入结清路径时不会装载 Coding 的资源预览和基础组合编译器。

相对 `5b0b6416a`，Coding 增 9 行、Harness 增 16 行、系统生产 Python 增 25 行。
增量用于同一租约下提供结清所需的清单接口。Coding 的预览继续持有 Worker 和资源
预览入口，原构造字段和持久类型身份沿用。

父提交与候选的同一批回归均为 5 项通过、6 项失败。通过项覆盖旧包采用后的默认切换、
类型准入、启用和重放。失败项均为旧预览探针的输入收据缺失，逐病例对照一致。另有
2 项公开 SDK 预览和发现用例在候选上通过，其中覆盖只读 Epoch 打开后工作区被替换。
另两项完整资源路径通过，覆盖外部提示词进入持久会话与重复 Skill 冲突时拒绝候选。
独立对照确认预览类的构造签名、字段、slots、pickle 导入身份和 Epoch 开关逻辑一致。
全类别导入图中 Package 的 Coding 内入度为 12、出度为 6，仍无到 Plugin Manager
的直接依赖，也无 Harness 或 AppHost 到 Coding 的反向依赖。

切换、GC、Linux Worker、Windows Worker 和私有数据五条独立命令绑定同一个布局
解析器。切换与 GC 的冷导入不会加载 Plugin Manager 生命周期。CLI 和 SDK 的定向
回归 6 项通过，覆盖已有工作区切换重放、GC、错误平台、未围栏拒绝及无写入行为。

### 旧本地 Source 绑定的单次日志读取

`a1458f398` 将重复 JSON 键检查接到 Harness Journal 的原始读取。已接受旧
绑定的发布、重开和只读策略复核使用同一次解析的记录与重复键证据。
Package Product 仍在独占写锁下处理原允许修复的尾部，只读路径仍拒绝
未提交尾部，随后执行原绑定链检查。Coding 退出重复键检查回调，保留产品
类型、权限和记录字段。系统生产 Python 净减 11 行，其中 Coding 减 6 行，
Harness 减 5 行。Coding 归属 38,013 行，较固定基线少 21,454 行，距目标
还差 23,013 行。

Linux 上迁移前后相同的 8 项用例全部通过。候选另有 32 项通过，覆盖实际
采用、安装库存和旧输入准入。重复键拒绝、只读尾部拒绝且无写入、原绑定与
策略重放均有回归结果。Ruff、定向 mypy 和文档检查通过。

### Session 启动的可执行文件来源观测

`20a67b4a1` 将 SDK 正常启动时的可执行文件与导入来源事件交给 Harness
Diagnostics 构造。Coding 继续提供自己的来源 Profile、组件事实和来源路径。
原构造入口在原时点生成相同的启动事件。前后相同的 7 项用例通过，候选另有
2 项 CLI 文本与 JSON 回归通过。Ruff 和定向 mypy 通过。

Coding 减 7 行，Harness 增 21 行，系统净增 14 行。Coding 归属为 37,998
行，较固定基线少 21,469 行，距目标还差 22,998 行。
[Harness 来源诊断](../../../../src/loushang/harness/diagnostics/runtime_provenance.py)

### 子代理的空历史与重复安装准入

`c73c731e9` 让无历史配方和会话 fork 使用 Harness Multi-Agent 同一份空
历史构造。原请求历史等级、水位和空结果诊断沿各自路径传入。Harness Session
统一拒绝重复安装，保留现有运行时和 Coding 错误文案。Coding 继续决定角色、
工具范围、模型和提示词。原 Coding 公开签名沿用，Harness 增加可选的产品标签。

前后同一组 11 项用例通过，覆盖历史分支、无历史配方、根队列复用、工具注册和
隐藏通知。重复安装断言核对错误和原运行时身份。Ruff 和定向 mypy 通过。
Coding 减 7 行，Harness 增 5 行，系统净减 2 行。测试增加 8 行。Coding
归属 37,970 行，较固定基线少 21,497 行，距目标还差 22,970 行。
[历史构造](../../../../src/loushang/harness/multiagent/context.py)
[会话安装](../../../../src/loushang/harness/session/multiagent.py)

### Session 工作区服务与组合准入

普通 SDK、CLI 新建和恢复、Hosted 新建与恢复沿原构造入口进入 Harness Session。
`CompositionStartupEvidence` 先取得服务并应用工作区 Skill 边界，再读取 canonical
组合、历史 Header、当前设置和 Resume 准入，最后绑定指定组合。Coding 保留组合
解析、产品设置解释及原失败文案。原拆分的启动顺序退出 Coding，成本为 Coding
减 3 行、Harness 增 4 行、系统生产 Python 增 1 行。

144 组父提交对照核对配置、读取、拒绝与 Header 绑定顺序。6 项现有回归通过，
覆盖旧会话拒绝切换组合、CLI 按设置推断组合、未知组合拒绝和 Hosted 私有根下的
Skill 边界。工作区划分方法采用本地 `archmethod` 提交 `0f9bd3f`。

### Catalog 接管受管插件启动和清单回滚

Harness `SessionStartupCustody` 调用现有的 `ManagedPluginStartup`，在读取首个
Package 清单前取得受管插件启动租约，并负责后续 Session 交接与失败清理。
Coding 提供插件选择、平台布局、状态根和准入策略。相对 `7651dc4bc`，Coding
减 3 行、Harness 增 5 行，系统生产 Python 增 2 行。

使用同一公开 Session 构造入口注入 Package 清单读取失败。父提交遗留临时插件
根与进程启动租约，当前候选释放租约。成功交接、清单读取失败、证据收集失败、
构造失败、围栏 Product 和旧 Git Package 启动共 10 项定向回归通过。
四个交接用例再核对了临时根的实际删除，均通过。

### Linux Worker 状态直连只读 Product 租约

`loushang-worker-native candidate-status` 由 Harness Package Product 取得并持有
只读 Epoch，复用原已选清单、候选证据和 opt-in 读取。CLI 状态算法和输出沿用原实现。
只有主动执行 Worker 查询才导入该查询需要的会话组合。冷启动独立命令时无需装载
Coding 资源预览、基础组合编译器及插件管理生命周期。相对 `4cc562a13`，Coding
增加 7 行、Harness 增加 35 行，系统生产 Python 净增 42 行，用于可复用的状态读取
租约和显式 Product 绑定。Coding 资源预览入口仍使用原来的名义类型。

5 项现有回归通过，覆盖未围栏拒绝、观测中 Desired State 或 opt-in 变化、opt-in
身份不匹配、以及 Worker 单次查询在未选中时释放运行时。
使用真实围栏和惰性 Worker 候选包，从同一 CLI 比较原预览租约与现行直连租约。
未安装、已安装未启用、已启用三个阶段的 JSON 输出逐字一致，状态读取前后文件清单一致。
用相同解释器独立导入命令时，已加载的 Coding 子模块从 186 个减至 136 个。
全量导入图检查了 2,049 个节点、11,249 条边，未发现三条受检方向的违规。

### Linux Worker Provider 复用同一受保护清单

`7651dc4bc` 上的公开 Session 原生验收完成首个 Runtime 准备，在独立进程的
Worker 崩溃注入阶段超过既有 90 秒时限。两次栈采样显示子进程仍在推进 Product
围栏复核和 Provider 候选选择。`5adaf0109` 让 Linux Provider 在同一 GC 写租约内
使用初次取得的已选清单校验载荷，同时保留原生发行物、执行字节和返回候选前的
实时收据复核。独立清单与载荷读取继续沿用原入口。该处理删除第二次清单捕获和
重复候选解析。Coding 行数持平，Harness 与系统生产 Python 各增加 25 行。

真实 Product 选用及只读查询失败清理两个既有定向用例通过。随后在 `7f3e40413`
复跑相同的 Linux 宿主原生用例，沿用子进程 90 秒时限，公开 Coding Session
到已安装 Worker 的用例通过，完整用例耗时 993.66 秒。

### SDK 导出统一由 Harness 解析

Coding 与 Harness 的根包和 Session 入口复用 `harness.sdk_surface` 解析导出。
四处重复的原对象查找、错误处理和成功缓存退出。逐项对照的 348 个名称、顺序、
目标模块和目标属性一致，Coding 保留产品导出声明。独立解释器核对了 Harness
冷导入、未知名称错误、成功缓存及对 Coding 的独立性。本批 Coding 减 14 行、
Harness 增 3 行，系统生产 Python 减 11 行。
10 项既有 SDK 回归通过，覆盖并发首次导入、旧导入名称、公开入口签名与 pickle 身份。

### 直接 Session 构造统一保管注册和 Profile 解析

Harness 在启动清理范围内准备 Catalog owner 注册、解析扩展 Profile 并取得运行时。
Coding 继续提供产品注册输入。注册准备、Profile 解析或运行时准备提前失败时，
现在会中止未发布的 Capability 并关闭 Base 准备。内建 Session 与传入的运行时
沿用原有归属规则。相对 `fdcc1d7c2`，Coding 增 1 行、Harness 增 4 行，系统生产
Python 增 5 行。

父提交与候选的直接对照中，4 组成功及构造后期失败的调用和清理顺序一致。6 组更早的
失败中，候选补齐 Capability 和 Base 清理，借入的运行时仍由原调用方管理。
7 项既有回归通过，覆盖 Catalog 交接、owner 提交失败回滚及独占发布边界。

### Session 产品命令共用 Harness 分发

Harness Session 接管产品命令的描述补全、运行时准备和分发，Coding 提供 `/lsp`
描述和处理函数。同名时，命令列表继续显示已有注册描述，执行继续调用 Coding `/lsp`。
其余命令以原输入交给控制器。相对 `cc8c09eb2`，Coding 减 14 行、Harness 增
20 行，系统生产 Python 增 6 行。Coding 移除重复的两个方法，无新增兼容入口。

6 项既有定向回归通过，覆盖准备仅执行一次、Hosted LSP 停止、RPC 发现和执行、
以及 UI 分发。父提交与候选的两个公开方法签名、四组命令列表结果一致。

### Worker 日志记录共用 Harness 编解码绑定

Harness Worker History 将既有记录的 `to_dict`、`from_dict` 绑定到原 Journal 编解码
和异常映射。Linux 启用决定、收据、启动门和原生发布审批的四处绑定退出 Coding，
Windows 启用决定、收据和原生发布审批继续复用对应编解码器。记录类、持久格式、
错误码以及底层读写、锁和恢复责任沿用原入口。相对 `ab4a92952`，Coding 减
14 行、Harness 增 23 行、系统生产 Python 增 9 行，无新增兼容入口。

294 项定向回归通过，覆盖原生审批冻结对照、Windows 日志 I/O 模拟，以及源码已退休
后通过 Linux V2 入口读取和追加启用决定、收据及启动门记录。
迁移前后同一组 16 个编解码对照一致，包含正常记录、缺字段、无效修订和多余字段，
保留编码字段顺序、错误链与四类记录的 pickle 往返。定向 Ruff 与 mypy 通过。

### Goal 提案记录和报告投影归入 HarnessWork

计算器、仓库和交互 Goal 的生产入口继续使用原提案解析器。HarnessWork 同时持有
共用的提案数据结构和报告投影，Coding 提供既有名义类型、领域动作、证据要求、
错误和提示词。Coding 移除重复字段及没有调用方的 JSON 私有转发。
相对 `a7201b44f`，Coding 减 18 行、HarnessWork 增 19 行、系统生产 Python 增 1 行。

计算器和仓库的两份历史提案与父提交结果一致。核对了构造签名、数据类字段和注解、
报告键顺序、表示形式及 pickle 往返。定向 Ruff 与 mypy 通过。
41 项定向回归通过，覆盖历史提案与 Work 证据重放、拒绝及重试，以及真实交互 Goal
的运行、审阅和取消路径。

### Hosted Goal 运行与审阅分发归入 AppHost

原 AppHost 命令任务直接调用 HarnessWork 的有限运行和审阅提交，Coding 提供可审阅
的名义类型。命令准入、回执、任务和取消仍由同一个 AppHost 对象负责。复用 HarnessWork
的 600 秒默认时限，保持单步 1 次及运行和恢复最多 24 次推进。相对 `830f3f59b`，
Coding 减 13 行、AppHost 增 15 行、系统生产 Python 增 2 行。

父提交与候选均通过同一组四项公开 Hosted 回归。7 组直接分发对照一致，覆盖运行、
单步、恢复、接受、驳回和类型不符的两种审阅拒绝。定向 Ruff、mypy 及两项 Coding
预算检查通过。

三个历史导入清单在父提交与候选的同一断言处失败，均遗漏了 `161639278` 已迁入
AppHost 的 Hosted Goal 启动校验调用。更新现有清单仅列入两个文件使用的精确符号，
三项复跑均通过。

### Hosted Profile 校验与借用归入 AppHost

AppHost 校验前台 Profile 标识，并沿原借用流程核对 Session 绑定及执行占用。Coding
保留默认 Profile、公开类型与字段、失败码和对真实 Coding Session 的占用判据。
相对 `4df94f057`，Coding 减 11 行、AppHost 增 25 行、系统生产 Python 增 14 行，
无新增兼容入口。

迁移前后两处公开签名及注解、五组标识输入和五组租约结果一致。最终候选的 13 项
检查通过，覆盖只读历史转交、来源变化、错误绑定键、Catalog 围栏、真实前台新建和
恢复。旧 G11 检查曾要求 Coding 服务适配器直接导入 AppHost 根包。该文件在本批
父提交中已使用 AppHost 子组件，现有检查匹配 AppHost 包前缀后通过。定向 Ruff
与 mypy 通过。

### 旧工作区的设置和成员分类归入 Package Product

Harness 的同一个分类绑定处理独立设置读取、显式工作区分类和首次围栏快照的结果组装。
现有设置校验与成员分类继续复用。Coding 保留准入所需的成员类型、三种名义记录和
拒绝文本。分类保留全局与项目禁用记录顺序，快照继续使用原来源和持久格式。
相对 `8f2fa42bf`，Coding 减 16 行、Harness 增 47 行、系统生产 Python 增 31 行。
新增行包含三个调用方共用的分类与构造签名，兼容入口数量持平。

两处公开签名及 20 组分类前后结果一致，覆盖空工作区、禁用、配置来源、旧成员、
错误成员类型和异常来源。23 项定向回归通过，4 项 Windows 原生用例在 Linux
跳过。定向 Ruff 与 mypy 通过。
另有两项实际离线 CLI 回归通过，覆盖持久工作区首次围栏与重放，以及旧版被禁用
Skill 的选择保留。

### 旧本地插件接纳结果由 Package Product 重放 owner 组装

Harness 在原接纳、安装、启用及内置插件重放成功后组装结果。Coding 保留公开接纳
入口、产品设置与名义收据类型。保持无启用时返回空值，保持失败先于结果投影。
相对 `237c99f15`，Coding 减 26 行、Harness 增 50 行、系统生产 Python 增 24 行。
增量包括两种收据的共享字段及构造合同，无新增兼容入口。

三处公开签名及两类收据字段、注解与 slots 一致，两份按原定义生成的 pickle 仍经原路径
读回。九组重放前后对照一致，覆盖三类资源、启用与禁用、无效资源和两种失败顺序。
两项实际离线 CLI 回归通过，覆盖旧本地 Skill 的启用、保留禁用以及重复接纳时收据
内容不变。定向 Ruff 与 mypy 通过。

### Windows Worker 日志共用 Product 准入

普通 Worker 准备及恢复清单使用的 Supervisor 和 C5 激活状态日志，从 Harness
Package Product 取得同一个构造流程。该流程先核对 Product 身份，再确认状态根
授权，最后交给原日志引擎。两个 Coding 入口保留各自的类型、签名和拒绝文本。
相对 `d32b4b70b`，Coding 减 7 行、Harness 增 24 行、系统生产 Python 增 17 行，
无新增兼容入口。

两处签名及六组迁移前后对照一致，覆盖已准入、身份拒绝和状态根失效。定向回归
278 项通过，1 项 Windows 原生用例在 Linux 跳过。I/O 探针改为在真实 Harness
owner 模拟 Windows，原期望结果保持一致。定向 Ruff 与 mypy 通过。

### P1–P4 选定路线的组合回归

组合批次覆盖已退休起跑记录删除后追加、五流历史重开、预检拒绝、普通启动和
Catalog 失败释放、Hosted Writer 平台分支、Continuity 重试、切换 CLI 与 SDK。
首轮 152 项通过，5 项在验证 editable 安装来源时失败。共用虚拟环境的安装元数据
指向另一工作树，运行时实际源码位于当前候选。以 `94415e877` 的本地安装元数据
和相同的源码目录复跑，5 个相同测试标识全部通过。首轮运行跨越后续小批提交，
两轮证据覆盖选定的 157 项。完整 P1–P4 验收与 Windows 原生验证仍待完成。

随后在相同的安装环境下，其余选定的 P2/P3 生命周期场景 37 项通过。涉及 Catalog
取消与失败回滚、会话恢复发布和拒绝、并发关闭插件，以及真实 Hosted 会话的启动、
执行、恢复、关闭和执行结清重试。

### 前台 Goal 与 Method 的租约内交付

`5aec74886` 将前台 Goal 和 Method 的精确绑定检查与交付归入 AppHost 的现有
`_ForegroundSessionResolver`。Coding 向其提供配置，并在选定路径上延迟加载对应适配器。
交付继续在原租约上下文内发生，工厂抛错和取消仍走原清理路径。现有普通、托管和限域
会话走原入口，前台公开签名与持久记录格式无变化。11 个受控迁移前后对照一致，覆盖
普通与限域交付、拒绝替代绑定、工厂失败和取消时的顺序。
[AppHost 前台交付所有者](../../../../src/loushang/apphost/integrations/session_control.py)

迁移前启动的回归和候选回归均通过同一批 74 项。覆盖真实 Hosted Goal 与 Method、
创建后恢复与关闭、租约替换拒绝、执行适配器构造失败及 G11 边界。前一轮的行为测试
在收集阶段已载入原适配器，尾部 G11 源码读取与实现提交时间重叠。候选整轮使用提交后
的生产源码。定向 Ruff、mypy 与文档检查通过。

Coding 净减 12 行，AppHost 净增 14 行，系统生产 Python 净增 2 行，无新增兼容层。
Coding 归属 38,126 行，其中目录内 37,605 行、目录外 521 行。较固定基线少
21,341 行，较本地 `main` 少 1,265 行，距目标还差 23,126 行。

### Goal 提案的动作作用域统一由 HarnessWork 校验

计算器、仓库和交互式 Goal 复用原提案组件的目标作用域校验。该组件统一核验目标
是否允许、数量是否符合要求，并按原顺序规则生成动作。已允许动作、目标、正确
数量和错误文案继续由各自的 Profile 提供。保留名称与目标输入的拒绝顺序、原提案
记录格式和入口签名。

相对 `1241e4a0c`，Coding 减 5 行，HarnessWork 增 13 行，系统生产 Python 增 8 行。
三条路径共 759 组迁移前后对照一致。定向 Ruff 与 mypy 通过。
计算器与仓库的候选回归 38 项通过，覆盖严格 JSON、拒绝、重试及历史提案重放。
最终候选的交互式 Goal 与兼容回归 15 项通过，包含 TUI 和 Hosted 生产入口。

### Hosted Repository Goal 的冻结清单准入

`7b667c085` 将 Hosted 任务的需求集合、正文和必需预算检查归入原 HarnessWork
任务准入，`2dbc50f68` 通过任务类型读取预算解码器。独立的产品 Profile 提供
需求 ID、拒绝文案和限额，提案和 Hosted 准入复用同一套 ID。清单摘要、需求校验、
预算和工作区读取沿用原顺序。16 组修改前后对照的签名、接纳、拒绝类型和文案一致，
包含需求重复、错误预算及多项输入同时无效。相同的 24 项仓库回归在迁移前后通过，
最终解码器调用形式另通过真实 Hosted 成功和预算缺失拒绝两项回归。
[HarnessWork 任务准入](../../../../src/loushang/harnesswork/integrations/repository_task.py)

Coding 净减 2 行，HarnessWork 净增 11 行，系统生产 Python 净增 9 行。Coding
归属 38,092 行，其中目录内 37,571 行、目录外 521 行。较固定基线少 21,375 行，
较本地 `main` 少 1,299 行，距目标还差 23,092 行。

### Package Product 直接从接纳记录推导旧插件状态

内置插件、仅禁用记录、已移除插件和本地资源四条入口复用 Package Product 的
选择投影。Harness 从已接纳的审查记录读取禁用和移除项，在原位置使用原操作 ID
重新应用状态。普通内置和移除回放保留严格历史核验，本地资源仍保留既有的历史
复用规则。Coding 保留入口、准入、类型和错误文本，存量记录格式与锁交接顺序
保持一致。

相对 `91f2ee6af`，Coding 减 27 行，Harness 增 12 行，系统生产 Python 净减
15 行，无新增兼容适配。18 组接纳与回放对照及 3 组本地资源选择结果一致，覆盖
空选择、旧禁用、内置和本地移除、执行失败与关闭。定向 Ruff 与 mypy 通过。
候选 `01b7863d3` 的 13 项真实 CLI 与 SDK 回归通过。涉及旧本地多插件移除、
部分墓碑已写入后的重放、移除与仍启用来源的顺序、内置移除及仅禁用设置的重开。

### 预检和首次围栏共用 Package Product 成员清单

Harness Package Product 以同一对原清单读取器为预检和首次快照绑定旧安装状态根、
包根以及对应的成员。Coding 提供原有清单类型及目录规则，两个入口继续按各自的
顺序读取。预检可在既有调用条件下跳过缺失根，快照仍在原 Source 锁内读取。
相对 `9e86158ac`，Coding 减 4 行，Harness 增 9 行，系统生产 Python 增 5 行。
72 组根目录状态、是否含旧成员及读取失败顺序的前后对照一致。Ruff 与 mypy 通过。
8 项定向回归通过，覆盖旧根变化后读取原快照、旧日志缺失、首次围栏拒绝，
以及仅禁用插件的审查全过程。

### Worker 作者 SDK 和 CLI 共用 Wheel 工件准备

Harness Plugin Authoring 校验 Wheel 的文件名、目标平台及标签，并用原编译器一次
返回确定的文件名和字节。两个写入入口复用独占写入程序，避免生成工件后再次校验
文件名。Coding 保留平台标签、声明、依赖和体积限额的 Profile，现有 SDK 签名及
离线 CLI 参数继续沿用。

相对 `dbba69ed3`，Coding 归属的目录外作者 SDK 和 CLI 减 11 行，Harness 增
37 行，系统生产 Python 增 26 行。增量用于统一文件名和标签校验及工件交接。
15 组迁移前后对照一致，包括三处公开签名、Wheel 字节与清单、拒绝覆盖、无效
名称、标签及依赖。Ruff 与 mypy 通过。
3 项定向回归通过，覆盖 Linux 和 Windows 格式的离线作者工件，以及无效工件
拒绝后不会产生选用结果。Windows 工件校验在 Linux 上运行。

### 首条恢复输入的校验归入 Harness Session

嵌入式与托管会话读取原 Plan 后，复用 Harness Session 对 Plan 状态和祖先证据的
同一校验。首条输入准备以原生尝试类型约束后续准入和结清，原 V1 和未知子类型
保持拒绝。Coding 保留尝试类型、效果所有者选择、恢复错误与权限策略。

相对 `e7f9ac21b`，Coding 减 15 行，Harness 增 21 行，系统生产 Python 增
6 行。9 组 Plan 检查及 12 组首输入对照一致，包括有无插件和 Worker、
不受支持的尝试版本及成功接纳与结清顺序。Ruff 与 mypy 通过。
65 项现有本地及托管回归通过，覆盖首条消息只提交一次、准入撤回、效果所有者
不受支持、取消以及原 Writer 的交接。

### 当前 Linux Worker 原生验证

独立 Linux 宿主路线中，启用 V2 历史后的注册 Worker 恢复用例通过。
公开 Session 连接已安装 Worker 的大用例推进到独立进程的崩溃注入，子进程在原
90 秒时限内未完成。两次每隔 30 秒取得的栈都显示子进程仍在验证 Product 围栏、
收据或载荷。该运行与后续小批修改重叠，记录为 P1 的实测缺口。Windows 原生验收
仍需独立证据。

以 `e5c023330` 的生产树串行复跑
`test_explicit_worker_public_coding_session_reaches_installed_product`，1 项通过，
总耗时 990.513 秒。用例从公开入口启动已安装的 Worker，覆盖切换为 V2 历史后再次
查询、独立进程中止后重开与结清，以及模拟先前启动周期的结清。崩溃注入子进程保持
原 90 秒时限。复跑期间生产、测试和工作流 Git 树完全一致。JUnit 证据为
`p1-public-linux-fence-e5c023330.xml`。这一结果补齐上述 Linux 公开用例，Windows
原生验证和 P1 其余验收分别记录。

### 围栏日志的正常读取复用 Journal 重复键检测

原生 Worker 读取 Product 围栏时，完整日志现在由现有 JSONL 读取器一次读取并
校验重复键。损坏日志、重复键和未提交尾部继续走原拒绝与修复流程。目录身份的
前后校验、围栏复查、锁和资源释放顺序保持一致。

相对 `5622bd8f9`，Harness 增 15 行，Coding 归属行数持平。28 组读写对照的
结果、错误和文件字节一致。两代围栏的正常读取由两次打开减为一次。五轮交替的
750 次只读比较中，中位耗时从 1.036 秒降为 0.838 秒。围栏、POSIX 切换和 Worker
收据读取合计 181 项回归通过。公开 Session 的 Linux 原生路线以原 90 秒时限串行复跑。

本页保留A72合同/候选与后续接受的历史来源；当前静态计量对齐基于`4de7d9251`的A156–A158、A160、A162、A163、A165、A167、A168、A171、A173及A174及A176、A179、A180、A181、A182、A185及A187、A189、A190、A195、A196、A197、A199、A201、A202、A203、A204、A205、A206、A207、A208、A210、A211、A213、A214、A216、A217、A218源码及[逐文件清单](coding-responsibility-inventory.md)：434份Python源码、
107998行，距15K仍92998行。下面28组不是可删除预算或最终保留成本。
A156托管服务完整控制已归原AppHost；Coding保产品身份/政策与错误薄适配。
A155完整11类修复执行与runtime释放已归原ProductRuntime，A154退出waiter已归公开
Process，A150验证命令执行已归Session Bash；不得把这些已共享闭包重新列为待开发。
具体接受/验证边界见[执行记录](coding-responsibility-convergence-progress.md)。
后续实施顺序见[大块职责优先队列](coding-responsibility-priority.md)，A169完整authority原型系统+580拒绝，A170/A172整池已调查，A171按可迁移性完成完整LSP传输；余项继续重选完整工作件，不以零碎去重代替主线。
A178已按大块优先完成Worker不同接缝的13源整物原型；保公开兼容后Code−512/Core+944/
系统+432（统一格式+434），类型与源码静态通过但总成本不足以抵相称复用，保外部、未采用，
实际生产收益0。A179已完成完整Hosted Continuity准备/失败清理：Code−128/AppHost+224/
系统+96，两个实际attempt共用固定生命周期，Code保薄profile；不将803方法行当可删承诺。
A180完整前台客户端控制及Runner恢复已归AppHost：Code−116/AppHost+275/系统+159，
公开Code门面保argv、准入及两UI绑定；C11为26源9362行，非整CLI完成。
A181完整Supervisor启动/保留/停止/释放归Process，Code−116/Harness+268/系统+152；
C13为21源5263行，LSP initialize/诊断/文档/status政策仍Code，不是整C13完成。
A182两个完整Catalog→typed evidence投影已归原current_preview：Code−76/Harness+115/
系统+39；C10为12源5248行，open/产品编译/中间复核/最终DTO与clock仍在Code原点。
A185原Journal接管POSIX删除replay/start/remove借用/receipt/completion，Code−13/Harness+41/
系统+28，Code保准入/原offline及三薄绑定；A185时C08为31源6678行，A184形状拒绝仍有效。
A187完整Goal关闭/失败重试及18同实例资源字段归原Session Goal：Code−88/HarnessWork+138/
系统+50（uniform+42），Harness目录不增；C12为25源6929，repository领域命令仍Code。
A189完整bounded及repository工作区观察归原Workspace Git，Code−71/Harness+102/系统+31；
当前C12为25源6858，118原项实际过，不合并两种观察合同，不称系统净减。
A190六完整SDK预热程序/8原状态归原screen Application Host，Code−83/HarnessTUI+124/
系统+41（uniform39），当前C18为5源791。130不同项129过/1旧G11失败；无新测试或gate变更，
实际AI导入Task与pre-session startup非新增收益；原同步close/cancel不join保持。
A195四完整身份guard共用原Workspace.paths，Code−29/Harness+21/系统−8，34原节点实际过；
当前C06为26源4444/C08为31源6665，错误/支持范围与字段ABI保原合同。A193整驱动
全税292（uniform192）不采用，未改其829源；A194无可直接删私有程序候选不作领域下界。
A196六流中性字段按原Core空slots/schema-only dataclass单一声明，Code−46/Harness+12/
系统−34，原212实际过，当前C07为112源21086；Code保原slots/构造/FQN/peer类型及
原wire/旧pickle，ownannotations/ClassVar字段dict演进披露，不以25类固定注解观察硬推广。
A197四类字段契约再Code−39/Harness+7/系统−32，原1138实际通过；当前C07为112源21047。
A198仅源核C19四源440行，四完整操作已Core，保产品profile/内容/公开绑定；不计新增减量或永久下界。
A199完整接受/来源消费/只读结清事务归原Package Product，Code−340/Harness+480/系统+140，
原74节点实际过；当前C09为34源8925，Code保领域分类/准入及公开记录，非整组完成。
A200完整Resume外层四源原型raw Code+4/Core+277/系统+281（uniform Code−54/系统+223），
四源overlay静态通过但全部接口税不值，未采用/未runtime/生产收益0；原Code构造与Core寿命不重复计益。
A201完整private Journal操作scope按G10 Code政策/Journal机制边界接入，Code−148/Harness+284/系统+136，
原34项与另5本地old-first观察通过；当前C05为6源3417，未删canary支持/改gate或重复计leaf IO。
A202完整workspace集合load/register/select/unregister、发现/创建/恢复路由及fence/close/retry
归原AppHost canonical integration，Code−85/AppHost+170/系统+85（uniform+52）；
原Registry与child Catalog native机制直接复用，Code保六字段实例、产品准入、旧store/witness/
Windows构造、candidate-open政策和薄回复。C02为31源8172，非整组完成。
A203完整共享连接read/SQLite mutation/atomic write/Host endpoint list归原AppHost client preferences，
Code−107/AppHost+123/系统+16（uniform+14），A149原writer直接复用不重计；
Code保原dispatcher/profile及五公开reexports，C02为31源8065，非整组最终领域下界。
用户已明确允许为清晰职责及必要通用化付适度系统增量，不将“必须有第二机制退出”设硬门槛；
仍按真实复用、完整旧体退出和全部适配税选择，不把小幅增量自动作拒绝理由。
A204按用户明确新准则重新接受完整authority，并接五journal公开门面到实际Core程序；
Code−514/Harness+944/系统+430（uniform+432），不是把A178历史否决改写为旧已交付。
当前C07为112源20533，保领域/codec/实际class及八必要公开门面；整C07仍非最终领域下界。
A205完整ManagedMuxCommand run/close/probe/Runner未入场/native父资源退出归原AppHost；
Code−147/AppHost+439/系统+292（uniform+192），保准入/选择/输出/UI与原Code Runner桥；
原A193成本否决保历史，当前C11为26源9215，整CLI仍开放。
A206完整factory/release创建交付/失败/重试归原Package Product，两Worker lookup归一；
Code−63/Harness+114/系统+51（raw=uniform），保完整Selection领域政策、三名义dataclass及构造桥；
当前C10为12源5185，原142及另15局部节点对照通过；整C10仍开放。
A207保留公开SDK default的3整方法归原PM，Code−128/Harness+181/系统+53（raw=uniform）；
Code保12字段/名义Lifecycle与8原policy事实，原119与另16局部对照通过。当前C01为22源12488，
不称当前Base生产路线或208/198装配双程序已迁出，整C01仍开放。
A216完整deferred control生命周期已归原AppHost，同一对象四状态/16方法，保binding与
模型/identity政策，Code−82/AppHost+108/系统+26（uniform−84/+24），46不同节点过。
当前C02为31源7983，整个Resume binding/首输入/Source/planning及P1–P4仍开放。
A215完整捕获资源族五源候选Code−111/Core+276/系统+165，静态通过但接口分散税
不值，Root按两个价值视角不采用并保运行视角分歧；未安装/未runtime/生产收益0。
原169行池及Code字段不作可删量或最终下界，完整共享合同仍需有新接缝才能重开。
A214全部共享双root/preparation/legacy启动进度及outer失败消费已接原Construction单状态，
Code−86/Harness+139/系统+53（uniform−84/+55），C01为22源12134；225不同节点已过。
其余Product领域状态（含builtin）及adapter list仍Code，原cleanup引擎不重计，整C01/P1–P4开放。
A213两Product preparation的完整中性资源寿命、第二capture/lineage和晚recheck归原Package
Product，Code−33/Harness+94/系统+61，C01为22源12220。领域体和三root入口仍Code；
现有open/approval已经Core，薄政策入口不是厚效果阶段，A213时跨闭包root/prep仍开放，后由A214接管四字段；其它领域状态仍开放。
A211两完整managed Base/Capability选择、重放、lease与失败资源交接接原PM assembly；
Code保原准入/领域plan/错误事实与薄构造，Code−235/Harness+401/系统+166（uniform172）。
当前C01为22源12253，另6行是原Base排版差；原A51/A183暂缓历史不改，整C01/P2开放。
A210完整Windows备份保留读事务归原Package Product，Code−72/Harness+151/系统+79
（raw=uniform），C08为31源6593。原历史/归档/GC机制复用，不称去重；A184历史拒绝不回写，
此次按适度增长准则接受完整职责改善。原平台/数据/失败合同仍保，不关闭C08或P1–P4。
A208两实际Arch/LSP owner完整准入/绑定/capture校验归原Session工具绑定，六实例共用三程序，
Code−72/Harness+88/系统+16（raw=uniform），保名义字段/工具内容/原family；原stage/dispose
不重计。当前C13为21源5228、C14为13源3571，整组与P2仍开放。
完整P1–P4仍partial；A160直接复用原RecordSchema净减18，C07其余policy/platform绑定仍open；A159缓存泛化原型系统+85而无足够复用，未采用、不计收益。
A162完整暂存到prepared activation lease交接归原Continuity，Code−61/Core+90/系统+29，
单消费者职责迁移，不计去重；KD003 bytes与C04整体仍未完成。
A163恢复SDK公开28参数边界，Hosted内部模型政策走原私有程序；Code/系统+68、Core0，
是显式兼容成本，非精简。实际58过/1原skip、原SDK14全过，当前签名欠账关闭；
A162的187过/1基线签名失败保留为历史，不回写旧结果。
A164实查确认普通Worker准备/停止/重开主机制已共享；完整receipt读取族仍缺原
Package Product的完整接管API。A165两平台完整kill-switch事务同域去重，Code/系统
净−15、Core0，未将真实产品政策搬入泛型框架，C07整体仍open。
A166通用读取mixin原型Code−149/Core+283/系统+134，新增端口与泛型成本未换来足够复用，拒绝且隔离原型已正常清理。
A167在原authority消除capture/native/receipt比较重复，既有Core candidate新增payload事实提取供3处使用；
Code−43/Core+22/系统−21，159冻结读取观察及真实Product1过；未声称整读取族或C07完成。
A168完整Legacy Source重捕获及handle/stage结清归原Resources Source owner，installed/legacy两Wheel共用RECORD/ZIP核；
Code−181/Core+234/系统+53，138项通过。原namespace/安全预算为兼容artifact格式，Code仍保准入/closure政策与公开DTO；
不是把Coding选择政策换目录，亦不声称系统精简。另三seed泛化原型Code+24/Core+36/系统+60拒绝，收益0。
A169已试算整个两平台Worker authority及邻接Windows opt-in，Code−543/Core+1123/系统+580；
完整职责位置改善不足以抵14结构端口等接口成本，四源静态通过但拒绝接入，生产收益0，C07开放。
A170 inventory/snapshot及A172启动交接整池调查确认原IO/Task主机制已有Core，支持政策与未处置协调仍在，不按712/15720行整搬。
按实际可迁移性，A171完整LSP进程传输状态/生命周期归原Process，Code−274/Core+391/系统+117，126项通过，领域能力留Code。

A161已将旧lane的535份脏文件逐项对账：361份与主线同路径一致、117份为
主线已包含的同路径历史版本、48份与现行probe完全一致、9份为已更新probe。
该旧状态不是535项新增待开发；原件保留，不覆盖当前实现、不计新增减量。

- A146 普通启动和操作员查询共用 Provider 签发与选择，续期共用签发，Coding 减45行、系统增12行。见[A146](coding-responsibility-convergence-progress.md#a146共用worker-provider签发与选择)。
- A145 普通 Worker 待启动、实际 adapter 和操作员查询复用能力绑定或准入投影，Coding 减41行、系统减7行。见[A145](coding-responsibility-convergence-progress.md#a145共用普通worker能力绑定与准入投影)。
- A144 五类 Windows Worker 离线审阅共用静止锁与 GC 读锁，Coding 减15行、系统增4行。见[A144](coding-responsibility-convergence-progress.md#a144共用windows-worker离线审阅作用域)。
- A143 Windows Worker 历史身份与无副作用阶段校验归原 Worker History，Coding 减33行、系统增7行。见[A143](coding-responsibility-convergence-progress.md#a143共用windows-worker历史身份校验)。
- A142 四类 Windows 退休共用根删除意图写入和回读，Coding 减7行、系统增7行。见[A142](coding-responsibility-convergence-progress.md#a142共用windows根删除意图)。
- A141 四类 Windows 退休共用持久记录路径、读取与完成收据发布，Coding 减135行、系统减44行。见[A141](coding-responsibility-convergence-progress.md#a141共用windows退休记录与完成收据发布)。
- A140 四类 Windows 退休共用根枚举与冲突匹配，Coding 减50行、系统减42行。见[A140](coding-responsibility-convergence-progress.md#a140共用windows退休冲突扫描)。
- A139 四类 Windows 退休共用持久记录读取与 attempt 校验，Coding 减36行、系统减14行。见[A139](coding-responsibility-convergence-progress.md#a139共用windows退休记录读取)。

- A138 五条 Windows 退休及结算路径共用原 Product 根校验，Coding 净0行，系统增15行。见[A138](coding-responsibility-convergence-progress.md#a138统一windows退休根校验)。

- A137 三类 Windows Worker 日志共用绑定和追加，Coding 减19行，系统减12行。见[A137](coding-responsibility-convergence-progress.md#a137共用worker日志读取与追加)。

- A136 共用 Worker 授权重放与代次检查，Coding 减9行，Harness 增15行。见[A136](coding-responsibility-convergence-progress.md#a136共用worker授权重放与代次检查)。

- A135 两平台共用 Worker 回执与所有者校验，Coding 与系统源码各减10行。见[A135](coding-responsibility-convergence-progress.md#a135两平台共用worker回执复核)。

- A133 三个读取入口共用原 Plugin Management 的 GC 与 Desired 装配，Coding 减10行、Harness 增15行。见[A133](coding-responsibility-convergence-progress.md#a133共用gc与desired账本装配)。

- A132 统一25处 fenced runtime 布局映射，Coding 和系统源码各减少76行。见[A132](coding-responsibility-convergence-progress.md#a132共用fenced-runtime布局映射)。

- A131 合并 POSIX 与 Windows 的备份记录逻辑，Coding 和系统源码各减少16行。见[A131](key-designs/private-data-lifecycle-convergence.md#a131两平台备份记录共用)。

- A130：九个公开from_bytes转发直接复用原Decoder；Code−36/Core+2/系统−34，Data/Schema/IO原样，见[A130](key-designs/worker-history-responsibility-convergence.md#a130九个公开codec入口直接复用)。

- A128：Method提交Task与同一run的recording结清归原HarnessWork Session集成，Code保准备/Outcome/step与Session尾段；Code−79/Core+121/系统+42，本批已验收，完整Goal仍partial，见[A128](key-designs/method-plan-custody-convergence.md)。

- A127：普通/Resume托管Work共同观察、分发与结清归原AppHost集成；Code保两条策略边界，Code−93/AppHost+118/系统+25，完整Goal仍partial，见[A127](key-designs/hosted-work-custody-convergence.md)。

- A126：完整model Work配置寿命归原HarnessWork规划集成，Code保纯profile；Code−41/Core+71/系统+30，完整Goal仍partial，见[A126](key-designs/planning-work-configuration-custody-convergence.md)。

- A125：两平台expiry命名共享原Coding记录模块，四条真实调用链接通；Code/系统−24、Core0，完整Goal仍partial，见[A125](coding-convergence-system-cost-audit.md#a125两平台expiry命名同域去重)。

- A124：删除七个已退出主路且无消费者的私有薄壳，保留动态probe实际依赖；Code/系统−63、Core0，完整Goal仍partial，见[A124](key-designs/worker-history-responsibility-convergence.md#a124七个已退出主路的私有薄壳)。

- A123：完整无写入settings快照读取归原Config.store，复用原Resources消费器；Code−113/Core+158/系统+45，完整Goal仍partial，见[A123](key-designs/settings-snapshot-read-custody-convergence.md)。

- A122：完整Windows persisted-base读取/复读归原PackageProduct，Code−58/Core+107/系统+49；完整Goal仍partial，见[A122](key-designs/worker-history-responsibility-convergence.md#a122完整windows持久base读取与复读归原packageproduct)。

- A121：完整Windows live-stage重验证归原PackageProduct；Code−102/Core+111/系统+9，完整Goal仍partial，见[A121](key-designs/worker-history-responsibility-convergence.md#a121完整windows-live-stage验证归原packageproduct)。

- A120：完整Windows审批目录native创建与关闭归原Resources，Code−48/Core+59/系统+11；完整Goal仍partial，见[A120](key-designs/windows-approval-root-custody-convergence.md)。

- A119：协调A93/A107对应的两项旧C50库存限制，生产净0；不新增门禁或精简收益，见[A119](key-designs/worker-history-responsibility-convergence.md#a119协调两项c50旧消费者库存)。

- A118：POSIX完整收据持久事务归原ReceiptHistory，三个latest扫描合一；Code−45/Core+50/系统+5，完整Goal仍partial，见[A118](key-designs/worker-history-responsibility-convergence.md#a118收据持久事务与同义扫描收敛)。

- A94后续：H5原operator边界协调，生产净0；保留5项扩大Hosting基线欠账，完整P1–P4仍未完成，见[当前状态](coding-responsibility-convergence-progress.md)。

- Authority: descriptive audit under COD-RESP-GOAL-002；不替代已接受Target。
- Design status: current-gap review；A72历史候选在当时未接受，后续A73/A74/A75等接受见各片记录，不重新列为待开发。
- Implementation status: A155已合入；A156/A157/A158/A160/A161/A162/A163均已本地提交；A164实查无源码收益、A165/A167/A168/A171实际有界接受，A159/A166/A169拒绝；完整Goal active。
- Owner: Coding及各原组件owner；三独立视角复核，实施owner综合事实。
- A117：完整Goal/Work来源冷读与原owner关闭归原GoalStore集成；C12整体仍未关闭，见[A117](key-designs/goal-work-source-custody-convergence.md)。
- A116：完整规划waiter/cache寿命归原Session；C17整体仍未关闭，见[A116](key-designs/session-planning-slot-custody-convergence.md)。
- A115：完整Windows临时cutover目录custody归原Resources；C09仍未关闭，见[A115](key-designs/windows-cutover-temporary-custody-convergence.md)。
- A114：已接受Catalog/Session依赖对应的3项旧RCP2库存失败经精确可选清单协调关闭；生产0，不关闭其它差距，见[KD009 §27](key-designs/startup-session-assembly-convergence.md#27-a114协调三项既有catalog依赖清单)。
- A113：captured Product声明完整中性投影归原Session，Code保信任/owner政策；不关闭C01，见[A113](key-designs/product-selected-contribution-projection.md)。
- A111：Arch缓存普通path发布与Transcript index共享同一Journal字节程序，Code保codec/政策；不关闭C14，见[A111](key-designs/cache-publication-convergence.md)。
- A110：原构造后selection读失败窗口已有回退/同Transcript重试证据，未证明需新增custody；其它早期构造问题未泛关，见[KD009 §25](key-designs/startup-session-assembly-convergence.md#25-a110构造后交接窗口的有界核实不新增清理机制)。
- A109：完整V2预检读协调归原PackageProduct，Code保政策与薄入口；不关闭C07，见[A109](key-designs/worker-history-responsibility-convergence.md#a109完整-v2-预检复用原-packageproduct-history-协调)。
- A107：初始Worker封口全Rooted程序归原Publication，复用原五锁环；不关闭C07/完整Goal，见[KD004 A107](key-designs/worker-history-responsibility-convergence.md#a107初始-v1-封口复用原-historypublication)。
- A106：历史读取完整Task/read/drain归原Session；Code保领域reader及关闭政策，不关闭C17，见[A106](key-designs/resume-history-task-custody-convergence.md)。
- A105：A104观察到的Catalog消费者清单失配已协调（生产增删0/原模块3过）；其它历史Catalog/Session欠账不销账，见[KD009 §24](key-designs/startup-session-assembly-convergence.md#24-a105协调两项已接受-catalog-消费者库存)。
- A104：native fallback整FD/根身份程序归原Resources，Code保政策/纯投影；不关闭C01，旧Catalog清单欠账保持，见[A104](key-designs/native-fallback-metadata-custody-convergence.md)。
- A103：普通 Session 孤儿恢复完整物理程序已归原 Product，Code 保资格政策/薄入口；不关闭整个 C10，见[A103](key-designs/ordinary-orphan-recovery-convergence.md)。
- A93后续：完整Windows backend review/install/read及approval current归原PackageProduct，Code保公开值/产品政策；不关闭整个P1。原H5规范/Session operator事实失配已在[A94](../hosting/harness-worker-adapter-h5.md#a94-reconciliation-evidence)协调，见[A93](key-designs/windows-backend-release-custody-convergence.md)。
- A92后续：原Continuity激活lease算法已直接复用，Code行数不变/系统−28；不关闭整个C04/P3，也不实施KD003 bytes输入。当前事实见[A92](key-designs/activation-lease-lifecycle-convergence.md)。
- 后续：A73关闭下文候选的完整审批协调，A74关闭三类payload恢复协调（当时不含registered，A78后已接管所述闭包），A75关闭prepared-operation任务custody、A76关闭备份拓扑完整存储依赖、A77关闭完整Linux history proof/strict GC，A78关闭完整registered/crash恢复、cleanup evidence及POSIX C5 Store custody，A79关闭完整Product selected revision输入与installed member/Wheel bytes程序，A80关闭完整canonical Catalog协调/候选custody与Managed探针程序（history/navigation原位）；A81关闭完整delegated Goal Work/Session轮次关联、Task/取消/清理及固定history取得（Coding保领域选择/证据）；当前计量与未关闭职责见[执行状态](coding-responsibility-convergence-progress.md)，除当前28组表外，保留账与候选窗口中的历史数值沿用A72审计切点。
- A72历史实物：`2c322a821`，专用delivery worktree；Coding430文件117115行，系统1958源645173行。
- 方法：本地干净master `0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`。

## 覆盖及计量边界

A72原始快照对430份Code源码的SHA、物理行、顶层定义范围与显式imports作静态扫描，
按原28组重算，历史合计117115；全量清单仍是单一[逐文件表](coding-responsibility-inventory.md)。
完整原始frame/AST/接口筛查在树外`a72-full-remaining-audit`。本次静态全文件覆盖
不等于逐行语义接受；深核的普通构造、审批、payload和公开合同范围另列如下。
组量只是审计范围，不能作为可删预算或必要保留成本。该历史快照的生产源码与A71终帧相同。

波次按现行[Goal](coding-responsibility-convergence-goal.md#实施波次与第一项建议)：
P1 Worker、P2启动/Plugin/Session、P3托管/Continuity/执行适配、P4入口/存量。
最初proposal的旧P编号不覆盖已激活Goal；私有数据也继续在完整范围中。

## 全部28组的当前处置账

每行说明当前已复用事实和仍需完成的责任，**不是整组最终保留/迁移接受**。
数量按A187当前434源重计；A146/A72均为历史切点，前序减少不重复计入本次协调。
通用运行、IO、恢复归原组件；产品域实现不因换目录、插件或配置而退出归属计量。

| 组 | 文件/行 | 场景 | 已复用与Code实际保留面 | 剩余处置/退出义务 |
|---|---:|---|---|---|
| C01 启动、Plugin/资源装配 | 22/12,134 | P2 | 原Construction/Session、Catalog/Graph已实际接入；A163公开SDK薄转发与私有原模型政策分离；A173完整兼容cache/issuer/逐请求发布归Config，A207公开default完整CAS事务归原PM；Code剩领域capture/guard、跨阶段选择、审批、刷新与交接 | A168三seed聚合原型完整成本+60拒绝；继续拆领域选择与共用程序，不把bootstrap/回调池当删除预算 |
| C02 托管与受管接入 | 31/7,925 | P3/P4 | 原AppHost/AppService桥接及managed owners已复用；A179完整prefix/失败清理及两attempt生命周期归AppHost，Code保请求、资格与领域构造profile；A202完整workspace集合协调亦归原AppHost，Code保具体工厂/open与薄回复；A203共享连接配置亦归AppHost，Code保client请求政策；其余Catalog/身份与部分CLI协调仍混合 | 严格Catalog读取不能用摘要API代替；KD011保待审，整lmux迁移拒绝；不据A179关闭整组 |
| C03 Resume与SessionManager | 15/4,098 | P2/P3 | 原Transcript/Session lifecycle、live恢复已复用；Code保版本化输入/装配与授权政策 | A200完整outer/fence形状全税不采用，未改原源码；继续按new/resume/fork/reopen判领域与共享接缝，不重建提交器/重试器或摘guard |
| C04 Continuity | 2/2,809 | P3 | 原Continuity provider/runtime、A68 payload custody、A162暂存到lease及A174完整绑定shutdown/reservation/Task寿命已接入；Code保来源/限额/cwd和canonical restore端口 | KD003 bytes import未实施；非owned真实Path/FileCopy/引用合同仍在，不提前采用KD011 |
| C05 Canary及作者验证入口 | 6/3,417 | P1/P3/P4 | 原Worker attempt及托管owner已有接入；A201完整private Journal锁/存储scope归Journal，Code保G10状态/代际/历史/准入和真实SDK/CLI验证场景 | 存在真实运行消费者，不能按canary/smoke命名删除；剩余协调须随实际场景替代 |
| C06 其余根入口与策略 | 26/4,444 | P2/P4 | 混合产品配置、模型/工具选择及既有薄绑定；A195完整workspace身份协议共用原Paths | 逐具体声明/运行路径处置；不整体当领域保留或机械可删 |
| C07 插件Worker | 112/20,533 | P1 | 五流/Rooted/history/platform/native custody、普通准备/停止/reopen主机制已共享；A165撤销事务及A167读取重复程序归一，Code保产品准入/原读取时序 | A204完整authority及相邻Win opt-in协调已归Core，原A178成本否决保历史；Code保DTO/codec、构造/领域policy和公开门面，余下platform/policy仍需按完整场景核验，不据此关闭整组 |
| C08 插件私有数据 | 31/6,593 | P4 | 原备份/删除/恢复/过期及A71 lineage已共享，A185完整27行checkpoint归原Journal，A210完整Windows保留读事务归PackageProduct | 保key/路径/确认与真实记录；继续核残留协调，前序成本不重复记收益 |
| C09 兼容迁移与快照证据 | 34/8,925 | P4 | 原capture/epoch/receipt等机制已共享，A157首次删除重放三入口合一，A168原Source重捕获/handle/stage custody及双Wheel核归Resources，A199完整接受/来源消费/收据重放归Package Product；存量分类、准入与恢复政策仍在 | 逐受支持状态和恢复入口给退出证明；legacy命名与静态无调用都不足以删支持 |
| C10 包分发及Product管理 | 12/5,185 | P2/P4 | Package Product等已复用；A182两段Catalog证据投影归原current_preview，A155修复执行/释放归原ProductRuntime，Code保该入口准入/DTO/parent关闭，A206完整factory/release归原Product；其它兼容/fenced装配仍混合 | 保产品内容与信任/支持范围；核完整选择、恢复、factory release而非另建manager |
| C11 CLI | 26/9,215 | P4 | 大量命令调用原owner，A158四条review准备/重开合一，A180完整foreground控制/恢复归AppHost；语法、准入、确认、选择与呈现仍混合 | 同一业务接同一owner；A205完整lmux run/close/probe/native退出已接受，保输出/确认/CAS/期限屏障；语法与领域选择继续核 |
| C12 Goal/Work/证据适配 | 25/6,858 | P3/P4 | 原Work/Goal/Method、A117冷读/A150验证执行及A187同实例Goal寿命已共享；Code保仓库/测试/评审策略与scope适配 | 按剩余领域判据/入口核保留或退出成本，不重开已共享cold reader/Task闭包；真实calculator/repository路线保持 |
| C13 LSP | 21/5,228 | P2/P4 | 语义查询/位置/结果及协议；进程端口已用Workspace/Hosting，A154退出waiter、A171完整stream/Future/Task/close及A181 keyed client实例寿命归Process | LSP初始化/配置/诊断/语义/重试/优雅握手仍Code；不把已移完整transport重计，也不把整目录当保留下界 |
| C14 Arch | 13/3,571 | P2/P4 | Python AST/import分类/图查询及cache、读取适配 | 保编码分析；A159完整缓存泛化因系统+85/唯一消费者拒绝，缓存/IO范围仍open，不把领域算法换目录 |
| C15 AgentSession产品绑定 | 2/1,947 | P2 | 原AgentProductSession/Graph/publication/retirement及A176完整profile退休已实际复用 | 构造、选择见证/receipt及产品hooks仍混合；本片关闭协调退出不代表整类退出，BaseAssembly.close仍Code |
| C16 Native UI产品绑定 | 14/2,189 | P4 | 原HarnessTUI conversation/controller/surface为实际机制 | 保产品文案/主题/领域动作；以公共观察替代私有字段耦合，不复制UI状态权威 |
| C17 AgentSessionRuntime绑定 | 3/837 | P2/P3 | 原Session已承接A75 prepared、A106 history、A116 planning及A174完整根关闭/两drain；Code保Resume准入/Plan/fresh校验与关闭政策 | 按剩余领域与准入逐路径核实保留成本；不重开已共享Task机制，不据本片关闭整C17 |
| C18 交互命令与预热 | 5/791 | P4 | 原Command/Session/展示机制已共享；A190完整预热寿命归Screen Application Host | 保语法与业务动作及SDK政策；公共控制/观察端口代替跨owner私有访问 |
| C19 压缩Profile | 4/440 | P4 | 原compaction runtime已接入 | 保编码摘要内容/标签；不为纯绑定再建抽象 |
| C20 诊断Profile | 3/233 | P4 | 原Diagnostics owner及序列化已共享 | 保产品投影与来源，不建第二诊断存储 |
| C21 Prompt | 3/132 | P4 | 编码内容和声明输入 | 保真实内容，移动至其它包仍计Code归属 |
| C22 内置Plugin内容 | 6/124 | P4 | 原Harness加载，Code内容/声明 | 保真实内容和支持路径；不把数据化实现当削减 |
| C23 呈现适配 | 4/109 | P4 | 原HarnessTUI提供机制 | 保最终产品投影，按具体私有访问再核 |
| C24 Scenario适配 | 2/82 | P4 | 实际使用原Harness scenario | 保模型/编码准备绑定，不另建执行器 |
| C25 Method domain/兼容入口 | 3/72 | P3/P4 | 实际使用原Method runtime | 保domain profile及必要转发，不新建harnessmethod |
| C26 配置/路径兼容导出 | 2/52 | P4 | 原Config owner已复用 | 保产品路径选择与支持中的导出，退出需合同证据 |
| C27 版本检查 | 2/50 | P4 | 产品更新选择与原公共机制绑定 | 保必要产品选择，不为50行再建服务 |
| C28 资源命名空间 | 5/5 | P4 | 支持中的Python布局标记 | 保真实加载/导出路径，空壳不是第二引擎 |
| 合计 | **434/107,998** | 完整P1–P4 | 全部纳入 | **未完成Goal** |

## A72保留合同与语法筛查（历史成本，非当前下界）

以下保留的是原用户能力/产品决定和兼容合同，不是整段当前操作体。尚未建立全树
不可削减下界，也未证明15K必定可达，因此不请求放宽目标、不宣布冲突、不按目录
预算直接删实现。移至Plugin、配置或别的产品包的Code专属实现仍须计归属成本。

| 具体合同/语义 | A72时点可定位成本 | 必须保持 | 可继续退出的机制及原owner |
|---|---:|---|---|
| LSP位置与范围转换 | `lsp/positions.py`104行；五函数体合计73行 | 公开CodePoint/UTF-16转换、边界与错误 | 通用过程/IO/任务不在这五函数内；整个LSP目录5668不是不可变下界 |
| Python import语义 | `arch/providers/python.py`的Visitor180行、TYPE_CHECKING判断9、dynamic import提取14，共203行操作体 | import分类、证据及语言规则 | 文件遍历/读取/cache由原Workspace/Resources复核；不是整个876行都保或都迁 |
| 仓库任务验收 | `_goal_repository.py` limits29、check结果40、Action25，共94行当前体 | 任务范围、完整测试覆盖/环境未知判定、动作与证据许可 | Goal/Work事实、运行/计划与Session执行沿原owner，不能把1423行全部当领域必要成本 |
| 产品选择 | `composition_sets.py`236行；两个值类与两个选择函数当前131行 | composition sets、LSP/Arch选择、pin/信任/预算策略与内容 | 具体构造、Graph、审批机制归原owner；当前排版/方法数不是下界 |
| 真实兼容值外观 | A69三个DTO、A70 Material及A71 Generation：26自身字段，类范围当前91行，另有decorator/import | 已验证FQN、字段/own annotations、slots/frozen、构造及指定classmethod/旧pickle合同 | Code真实字段+Core机制mixin已可行；没有合同要求旧执行body留Code，不能外推全部622类 |
| SDK入口 | 原`tests/coding/test_sdk_surface.py`冻结六入口参数；原`harness.sdk_surface`检查导出解析与参数 | 原导出、参数、能力及失败恢复语义 | 可保显式薄转发；参数检查不是实现必须留Code的证据 |
| calculator/repository产品路线 | calculator模块603、Goal适配组7517，均为当前审计面 | 支持中的真实Goal任务仍能执行、验证/评审/恢复 | 现有Work/Method/Session引擎继续复用；不能因“calculator”命名把已支持路线改成仅示例 |

全树另做可复验的**语法候选筛查**：非下划线顶层class/function（包括私有模块），
public或`__init__`方法，候选dataclass全部自身AnnAssign（含ClassVar/private）。
按token中括号depth0的冒号结束header，class header含其decorator，函数/方法不含
其decorator；逐文件取行集合去重。622类、347候选dataclass、2008注解、649函数、
1217方法。类header1080、注解2134、函数header3197、方法header3196，合计9607
A72时点行。这是需要查合同的语法范围，不是公开API认证、不可删成本或15K下界。
其中方法可继承，私有模块内类未必公开，AnnAssign也并非全是dataclass字段。
完整token脚本与逐文件结果在树外，避免把不明约9.7K估数写成硬事实。

另一个独立交叉检查：LSP/Arch9296 + Goal适配7517 + Native UI2179 + C18–C28
2173 =21165行。这些组仍含可共享机制，不证明15K不可能；即使其余95950行全退出，
这21165也还需减少6165，且其它产品政策/兼容成本不会实际归零。严格K旧标签仅
25文件1326行，更不是完整保留清单或领域下界。后续每个保留成本须落实到语义/
API，不能把标签、语法或现状当成结论。

## P1–P4仍缺的整体验收

| 波次 | 已共享事实不能重复计收益 | 尚未证明完成的整体路径 | 下一步证据/退出条件 |
|---|---|---|---|
| P1 Worker | history/Rooted/Windows基座、Supervisor、Storage/repair journal、A61 attempt与A69/A70 native custody | 普通Session Worker从选用/批准到停止、重开及资源结清的整体验收；不重开已共享的payload恢复 | 按实际policy/type绑定接原owner；原preview/intent/重验/清理/reopen/retry全闭合，原操作体退出，不把不同事实合并日志 |
| P2启动/Plugin/Session | Construction、Catalog交接/refresh、Graph/Registration、owner publication/retirement、cleanup、A59 live resume均已在调用链 | 普通new/resume、initial/refresh、失败构造和关闭重试尚无统一完整职责验收 | 拆产品选择和中性操作；对照真实现有owner与完整替代源，删除厚Code回调，保未结清依赖和重试凭据 |
| P3托管/Continuity/执行 | 标准Session控制桥、foreground host、Goal物理后端、payload custody已有接入 | 严格Catalog/恢复准入、Continuity导入及Goal scope仍混合；A75 prepared及A106/A116已共享寿命不重开 | 严格读不能用摘要替换；不复制Goal/Method/Work执行引擎；KD003/KD011未因此实施 |
| P4入口/存量 | managed/create/probe/stop和包/私有数据机制已实际复用；许多UI/配置入口已薄化 | CLI/SDK/UI、历史设置/状态/备份及公共导出未全部给最终保留/退出结果 | 每个退出需支持与消费者证据；canary/legacy/calculator名称不构成退出；最终逻辑 Coding 归属与 ≤10,000 行另审 |

仅以源码已用Core、若干场景green或局部成本下降，不足以把任一整波次标完成。
本次不扩大门禁/平台、不重新运行无关套件，先前实际验证的原边界保持。

## A72历史窗口与候选（不作为当前待开发清单）

以下12560行窗口、API缺口与候选排序记录A72当时实物；A73审批、A74 payload恢复、
A75 prepared任务等后续已接受内容以执行记录为准，不重复开发或计收益。
当前组量见上表；本节历史行数不能作当前值或可删预算。A72重点为
[bootstrap](../../../../src/loushang/coding/composition/bootstrap.py)的普通构造与内部factory、
[AgentSession](../../../../src/loushang/coding/session/agent_session.py)构造/选择见证，
以及[capability composition](../../../../src/loushang/coding/composition/capability_plugins.py)
的definition批准、workspace绑定、activation证据和失败custodian。现成的
AgentProductConstructionBinding、ProductPluginCompositionPreparation、Graph/
Registration及Session lifecycle必须继续用，不能再包一个composer。

A72窗口实物（历史物理行）：

| Code路径 | A72行 |
|---|---:|
| [bootstrap.py](../../../../src/loushang/coding/composition/bootstrap.py) | 3531 |
| [session/agent_session.py](../../../../src/loushang/coding/session/agent_session.py) | 2101 |
| [_capability_plugin_composition.py](../../../../src/loushang/coding/composition/capability_plugins.py) | 1887 |
| [_product_capability_plugin_composition.py](../../../../src/loushang/coding/composition/product_capability_plugins.py) | 781 |
| [_base_product_composition.py](../../../../src/loushang/coding/composition/base_product.py) | 747 |
| [_base_plugin.py](../../../../src/loushang/coding/composition/base_plugin.py) | 1082 |
| [_base_plugin_owners.py](../../../../src/loushang/coding/composition/base_owners.py) | 522 |
| [_plugin_lifecycle.py](../../../../src/loushang/harness/session/plugin_lifecycle/_coding_lifecycle.py) | 1163 |
| [_resource_catalog_adapter.py](../../../../src/loushang/coding/resources/catalog.py) | 445 |
| [_plugin_owner_generations.py](../../../../src/loushang/harness/session/plugin_lifecycle/_coding_owner_generations.py) | 301 |
| **合计** | **12560** |

A72当时拟优先形成两条原owner的**完整审批程序**候选与全成本：

1. Definition：原PluginDeclarationHost首次resolve→仅pending时按原顺序调用
   同一Product issuer→原返回record类型和subject digest校验→第二次resolve。
   最多两次；Code保Resume parents、原journal/evaluator配置及denied notes映射。
   不给Definition新增exact-record检查，旧流程由第二次resolve自行查journal事实。
2. Activation：原ProductPluginCompositionAssembly/CapabilityComponentHost按原
   候选顺序subject→同一issuer→同journal exact record/subject→approved/AVAILABLE
   →decision IDs→bind_session_inputs。保原host recovery构造时点，不提前调用
   begin_admission、consume、创建Provider或改变Graph publication。

A72时这还不是已接受接口或已实现替代；后续A73已接受所述完整审批协调。
当时要求先证明现有配置/端口不能直接表达，再最小扩原
owner；Product审批权保留，错误/记录/时间/恢复行为固定，没有新状态、阶段表或
Code IO回借。具体Code/Core/薄外观成本由完整源实测，不预报1887行退出。

事实纠正：data-only Base当前不持有第二套Definition/Activation审批；Builtin
Base+Capability、Product Capability和legacy Capability已经共用上述Code helper。
不能假称将合并Base与Capability两套算法。Continuity确有相似resolve/issue/resolve，
但其issuer、校验与错误合同不同，不为制造去重强套。Host当前resolve及Assembly
bind_session_inputs各自保持“不自行签发/推断”的原合同；任何新增显式issuer方法
须在实物设计中说明权限与原方法边界，不能暗改已有方法。

备选完整闭包：Worker payload三类debt的preview/intent/Supervisor重验/物理清理/
reopen-read-retry，现成PayloadStorage、RepairJournal、值机制和RootedSupervisor
可直接承接；Code保公开DTO/错误/产品准入，Core不能回调Code扫描/删除/verify。
另一候选是AgentSessionRuntime prepared-operation的task/consume/abort/drain，原
SessionLifecycleRuntime已有候选状态却缺全部task/debt custody，仍须最小扩原
runtime，不能冒称已有整API。优先级随具体复用与全成本证据调整。

## A72独立复核的历史结论

职责/复用、运行/失败、数据/兼容三个原reviewer独立只读核源码与现行合同；未
运行pytest、未实施新接口。Root采用本次**差距与选题事实**，不把它当设计/代码
完成接受。静态全文件frame和token筛查支持覆盖/计量；深审支持上述具体候选，
不声称已经逐行认证430文件或找到全局最大/唯一方案。

上述A72复核当时生产仍为A71终帧，无新增精简；这不是当前源码状态。完整Goal及15K上限保持；没有可证数值冲突
就不申请放宽，也不保证尚未证明的可达性。KD011/A33原用户确认边界保持；KD003
bytes导入仍draft/not-started。继续无依赖的完整职责工作，不将待确认事项当作全
Goal阻塞或借分析停止执行。

A217两Hosted完整present/dismiss程序共用原AppHost，Code−58/AppHost+72/系统+14raw，
uniform−75/−3；32旧行为观察含于89过/1原skip，不重计。原map分配/lookup/clear、
reply与close政策仍留Code，C02当前31源7925；整组/P1–P4未完成。2063源账本661370
含31份GUI测试/support4524，生产2032源656846，非排全部GUI；完整验证限制见执行记录。

A218完整应用四操作绑定归原ProductTranscriptSession，Code−34/Harness+52/系统+18 raw=uniform。
Code原97行Writer/双factory产品配置保留，原native owners直接复用不重计。111旧新同序全过，
16观察已含其中，验证限制见执行记录；C03当前15源4098。Code107998/Harness367448/
AppHost20629；账本661388含GUI测试4524，生产2032源656864，15K差92998，全Goal未完成。

A219四源完整池实核：Windows payload/registry全形试算Code−228/Core+451/sys223 raw=uniform，
8Protocol/7T/wide profile税不值，Root采两value拒建议、保另一有限验证支持意见，整不采。
无候选运行/生产收益，全部源仍A218实物；不是将58行effectful恢复准入口称pure或永久
Code下界。按用户交付后暂停要求不再开新批，完整目标仍未达到。

发布验证修正两条反向类型依赖（+32）及完整legacy重捕获的kernel放置（+17），原运行
操作体与Coding行数不变；全部+49计Harness，无新增迁移收益。当前Code107998/
Harness367497/AppHost20629，2064源账本661437含GUI测试/support4524，生产2033源656913；
15K差仍92998，原P1–P4处置缺口不因发布退出。
