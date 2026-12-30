# 11C2 · Session 启动解耦

- Authority: Session internal design under [ARD-038](../decisions/accepted/ARD-038-harness-overall-architecture.md) and [ARD-039](../decisions/accepted/ARD-039-harness-consumer-contracts.md)
- Design status: accepted
- Implementation status: planned
- Owner: Harness Session with Coding composition

## 边界和现状

继承 [11C1](assembly-design.md) 的装配输入、[工作区兼容](../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md)和已有审批、回执、撤销约束。依据 bdb9394f7，bootstrap_construction 的 4072 行同时处理直接构造、工作区准入、插件准备与移交。含延迟导入的回路为 PackageStartupProfile → _coding_admission → _coding_lifecycle → bootstrap_construction.prepare_managed_plugin_startup。SessionStartupCustody 还直接选择 Coding 的状态路径、私有数据和旧配置写入者。只移动最后一个 import 会留下产品策略倒置。

目标是让同一个原始会话通过同一条准入、准备、发布或失败清理路径，让产品显式选择策略。范围限于 Session 内部和现有 Coding 接线，保留外部构造、工具和命令协议。无新顶层组件、存储、缓存、后台服务或公开 SDK 选择项。沿用原部署和三方依赖方向，更新当前职责图中的启动解释，装配与运行期决定保持有效。

## 组件与输入

1. bootstrap_construction 保留直接构造、直接构造的异常回收、工作区执行绑定和 SessionStartupCustody。该对象继续编排 from_admission、能力与 Catalog 各分支、原会话交接及撤销。所有部分进度由原对象及原根托管基类持有。避免把可变状态复制给另一协调者。无运行时或类型路径从新子包回到该入口。
2. Session 私有子包 _startup 入口无副作用。tools 只负责原工具注册表和根工具准备。roots 拥有 PreparationRootCustody 的一次开始、临时根准备、挂接和按原顺序清理。workspace 持有 PackageStartupProfile、工作区准入与相应输入，负责组合、恢复前提、Worker 和委托权限校验、包来源及物化器选择。按需拆出共享输入和既有 Protocol（含布局解析）及 Catalog 启动参数。数据和类型只单向引用，保留具体回执和泛型上界。
3. _startup.managed 持有原 ManagedPluginStartup、一次会话 owner 锁及分配、原 prepare_managed_plugin_startup。复用原工作区输入、物化器、生命周期、时钟、诊断、临时租约分摊与 eager/deferred 分支。只依赖启动输入和既有下层操作。原主机 boot id 只生成一次。原 bind_coding_managed_plugin_startup 仍在绑定时惰性取得同一准备函数，改向 managed。原模块以同对象别名保留迁移的对外名称、锁及类型，不新增代理、复制定义或重复初始化。
4. Coding composition 通过现有 plugin_lifecycle.coding 出口选择已有 Coding 适配范围内的具名操作。使用新增的内部必填 Callable 或最小 Protocol，分别交给 PackageStartupProfile（交互准入）、CatalogCapabilityStartup（持久根和受管理的私有根）、LegacyCatalogPreparation（兼容绑定及协调）。仅内部接线点构造这些描述值。通用层只传入原会话及该操作所需的 session id、原 runtime、设置或 pending 标记，不取得任何具体 Coding 布局或写入者。适配操作无独立状态，在调用处延迟加载原实现。禁止向产品包反向导入、自由指定审批结果或替换通用准入算法。

允许方向为 Coding 接线 → 构造入口及 Coding 适配 → 启动准备和输入 → 已有能力与基础设施。交互适配可按需调用 _coding_admission，后者仍使用 _coding_lifecycle。启动子包不导入 Coding 适配、_coding_admission、_coding_lifecycle 或构造入口。仅在类型检查时所需的边保持惰性。保留当前顶层模块及旧导入、精确类身份和 __all__。

## 时序和不变量

- 先按原顺序校验恢复、工作区、工具、Worker 和来源。保留所有原 CLI、持久性、隐式组合等短路条件与 interactive_session_start 判断，仅此时执行产品操作。仍用 package_product_workspace 和 legacy_plugin_workspace 解析同一次布局，先查 coding_admission_pending，再按原短路判断 instance_runtime 与 fenced 标记。返回互斥的待处理、允许可选修订检查、普通三态。待处理沿用原记录，只清空此次请求与工具选择。可选集合仍由原组合的非必选提供者导出。
- 用户自带目录、工厂、无插件、禁用等路径维持各自短路。保持原设置持久性判断、能力选择、配置、工具复制条件、一次编译与回执复用。持久根只在原分支取得。临时私有目录与 legacy 相对路径优先级不变，受管理的私有目录仍按原布局和原 runtime 创建。旧目录编译后仍绑定兼容写入者，包括 pending 情况，只有写入者存在且非 pending 才协调。布局按原时点读取，跨准入和写入不缓存。
- 预备失败仍透传原错误、诊断、取消与清理次序。保留原 process lease、各分支 cleanup、一次发布、资源注册、失败移交和逆序撤回。禁止引入重试、重建选择和第二次发现。恢复、延迟插件、关闭继续使用原 session 身份和同一代资源。

## 验收和回退

对照 bdb9394f7 的含延迟导入图，目标回路消失且无新增运行时互达对。核查冷导入、并发身份、安装导入、命令兼容、各类准入、失败清理、取消、旧工作区恢复。使用受控样本按阶段比较冷启动、重开和同代读取的解析、索引、扫描与目录组合次数及扫描范围，另测四种专业能力选择。区分调用次数与重建，不承诺全平台或普遍提速。仅重定位原来指向源码或注入点的检查，保留相同对象、集合精度、失败条件及样本，不扩大门禁。

若有额外授权、重复效果、历史丢失或移交失败，停止新启动，由原会话结算已持有资源后整组撤回实现和配套检查定位，复验旧入口及历史记录。无需回写旧数据。11C3 运行期与恢复循环、11D 资源算法及 11F 的 lmux 命令发布另行处理。
