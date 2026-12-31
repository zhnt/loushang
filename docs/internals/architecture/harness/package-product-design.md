# 11E1 · PackageProduct 整体架构与职责治理

- Authority: normative — refinement of [ARD-038 §3.2–3.3](../decisions/accepted/ARD-038-harness-overall-architecture.md) · [ARD-039](../decisions/accepted/ARD-039-harness-consumer-contracts.md) · [ARD-008](../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md)
- Design status: accepted · [评审与接受](package-product-review.md)
- Implementation status: local
- [11E2–5 本地验收与剩余限制](package-product-verification.md)
- Owner: Harness PackageProduct
- [11E2–5 详细设计](package-product-detail.md) · [接受记录](package-product-detail-review.md)

## 要解决的问题

[11A 路线图](overall-roadmap.md)要求隔离来源、平台执行与恢复。[11D](resource-binding-design.md)已把锁文件事务交还物化器。[现状与依赖证据](package-product-inventory.md)显示，调用方只想查看候选时，候选模块仍引用启动层的变更路由。读取旧来源要回到迁移事务，装配 Worker 又与平台历史互引。单纯分目录会保留这些路径。按操作边界提取可独立验证的行为，原调用点继续选择具体实例和策略。

PackageProduct 的必要职责是在产品已授权的工作区、安装和物理代次内，把一次包请求与同一组来源、选择、运行期租约和结果证据对应起来。用户可以查询、安装、更新、恢复已选版本或显式申请回收。查询只提供当时的事实。变更必须经过原准入、执行、提交和结算；证据不足时保留可重查状态，沿用原拒绝或恢复结果。

## 系统边界

- Coding 等产品决定启用、配置、身份、策略和交互。CLI、Session、Resource Catalog 与 AppHost 只获得各自已支持的操作。保持原命令、默认关闭项和 Hosted 恢复范围。没有新增产品、平台、进程、网络或持久格式。
- PackageProduct 绑定产品准入，协调候选、代次、会话租约、恢复证明与回收。保留 [PLC9A2](plugin/plugin-lifecycle-plc9a2-contract.md) 单一产品入口和 [PLC9B](plugin/plugin-lifecycle-plc9b-contract.md) 的受控物化关系。
- [Plugin Management](plugin/management-consolidation.md) 继续拥有 Desired、Operation、Instance 和包生命周期账本、保留与回收决策。`plugin_management.package_product` 是已有适配层，与本包分开。Resources 执行原来源读取、物化、Store 切换与物理操作。11D 的绑定记录只作证据。Worker 保留尝试、进程托管与原生释放证明，Journal 保留读写和锁机制。现有产品实现中内联的物理操作须逐处核对后再交还相应所有者。
- 保留 [当前责任图](current-owner-map.md) 和 [10E](plugin/management-10e.md)、[10F](plugin/management-10f.md)、[10G](plugin/management-10g.md) 的权责。此处只细化 Harness 内部协作，没有取代跨层图、平台契约或既有授权规则。

## 目标组件与依赖

下图表示目标代码依赖。产品装配使用原工厂，在当前调用范围提供精确实例。依赖下层返回值不构成反向导入。

```text
既有产品与宿主入口
       ↓
稳定导入点、原装配与身份锚点
       ├── application       查询、已选视图、启动与作用域
       ├── migration         旧工作区核对、显式接受、回执回放
       ├── execution         会话运行期、生命周期路由与关闭
       ├── worker            尝试接线、平台历史、恢复与退役
       ├── recovery / gc     接续决策、离线回收
       └── private_data      目标、备份、恢复、过期与删除
           按需使用 ↓
       sources / release_trust、各自消费端口和原版本值
           按需使用 ↓
       Plugin Management、Resources、Worker、Journal 的原操作
```

名称相对 `harness.package_product`。目录代表行为归属。只在一组行为有独立不变量和调用方时建包。平台差异留在相应职责内部。保留已有 release_trust。禁止根包聚合全部实现、平行生命周期管理器、全局服务定位和跨工作区结果缓存。

| 任务与目标子包 | 承接现有操作 | 最小协作与权限边界 |
| --- | --- | --- |
| 选择和启动 · application | _application_runtime、_plugin_bootstrap、_selected_plugin_revisions 中的查询、预览和会话移交 | 预览通过原已选清单读取和只读候选函数，显式变更才走生命周期。Session 持有已移交的原租约，未移交由构造方清理 |
| 判断来源 · sources 与 release_trust | _local_source_catalog、_coding_source_snapshot、_coding_wheel_sources 的受控读取及 product_worker_candidate 的候选事实 | 只判断当前来源、声明和依赖是否匹配。复用原 PolicyReader 及受限读取。候选事实不能启动 Worker、写 Desired 或批准迁移 |
| 旧工作区 · migration | _legacy_* 与 _coding_legacy_* 中的快照证据、评审、接受及设置消费 | 迁移引用来源事实。分开验证、记录选择和执行安装。保留专用旧绑定解码、账本和设置写入者，不重新发现可变来源代替已选证据 |
| 运行期 · execution | product_runtime、product_local_wheel_runtime、product_local_wheel_inventory 和候选安装路由 | 沿用 PackageProductRuntimeFactoryPort 和精确 PackageProductRuntimeBindingV1。仅需项目路由的调用者使用原 lifecycle.route 操作。平台选择、绑定及关闭保持同一工厂和持有者 |
| Worker · worker | _worker_product_authority、各平台准备、历史、恢复与退役，product_worker_wheel_admission 的显式准入接线 | 只协调产品策略和已签发证据。复用 ProductNativeClosureReadPort、ProductNativeLaunchReadPort 及 HistoryProofBindings。历史查询不持有启动权，原生执行留在 harness.worker |
| 接续 · recovery | product_rebind_*、product_pinned_adoption、product_staging_adoption 与 _recovery | 来源、租约、清理分别用原 Rebind 读取端口；按阶段交给原决策与接管操作。保留回滚观察的现有平台和资源种类限制，禁止从只读报告直接重试变更 |
| 回收 · gc | product_root_gc_runtime、product_gc_executor | 连接原 Reservation、Worker 历史、依赖修复及目标结算。由原 gate 复核并协调删除。不能从候选列表直接推导删除许可 |
| 私有数据 · private_data | _private_data_custody、安装根、平台快照、备份拓扑及各操作日志 | 目标限定在独立授权的 Installation。备份读取、恢复、过期、删除分别绑定原权限。共享拓扑仅给所需观察，整工作区切换备份与单安装备份保留不同证明 |

**方向约束。** 装配层可引用上述组件与具体绑定。application、migration 的变更调用借用 execution 的已有操作。只读预览走 sources。sources 不导入启动、迁移或写操作。execution 通过原 guard 调用 recovery 的预检与决策，后者消费读取端口或已签发的精确证据，不回查运行期工厂。gc 消费 Worker 历史和保留证明，不创建会话。worker 和 private_data 的通用校验不反向导入产品接线。不得为消环把强制类型判断改成鸭子类型。纯转换只用函数，独立行为集合优先复用 Protocol，名义类、凭据、异常、签发者及原样归还的租约保留精确身份。类型边按同一原则复核。

**根包预算。** 新增行为默认放入所属子包。根目录只保留薄入口、必要接线和逐项证明的兼容定义。先冻结 composition、layout、product_runtime 等已有导入面，逐符号记录调用方、旧模块、对象身份、还原方式和退出条件。对 _restore_identity、compatibility_record、动态类及旧 pickle 路径验证新旧版本同一进程内导入别名身份与跨进程双向读取。身份未证明时原地保留定义，只委托内部行为。禁止以通配再导出、批量改名或转移到 Coding 规避。每阶段报告根目录文件、行、实际迁出行为及保留原因，没有强制行数门槛。

## 三条关键协作路径

1. **来源与读取。** 在原根和授权范围取得原候选或已固定版本。继续由 ProductSelectedRevisionHandle 校验当前选择，失效或关闭则拒绝；允许读取时复用原文件字节。保持 PolicyReader 同一读者仅在策略字节完全一致时复用解析，每次仍重新读取并更新时间。切换工作区、根、代次、批准、来源或依赖后按原规则拒绝或重取。旧键、签名、证据、锁内重读及撤销校验不能被快照替代。禁止为预览启用未选择的 Worker、遍历无关根或重复建立索引。
2. **安装与恢复。** 沿用原分类和受理路径。旧状态首次接受保持回执锁先于 Desired 锁，设置消费沿用其独立事务。执行前核对当前准入和租约；绑定成功前后分别由原工厂和绑定负责清理。重绑定在同一受准入的 epoch guard 内联合读取 Source、lease、cleanup，变更另在原写保护内复核，未使用的执行许可按原路径撤销。已固定、已暂存、已发布、已提交的状态各走原恢复入口。回执丢失时按原操作标识、已提交事实和代次查证，禁止盲目重复写入或自动选择当前头。
3. **离线结算与回收。** 沿用 hold_offline_product_gc_guard 先独占静默、拒绝活动租约、核对根权限、持有 GC guard，正常退出再核对。各操作继续执行原有内层锁和失败清理。原预留、写者封存、目标与保留事实、依赖及 Worker 义务按各自路径复核。未知或不一致时拒绝相应效果，保留未结算记录。私有数据删除另走确认与防重放流程，卸载、GC 或目录存在均不能代替。以上时序只约束对应操作，不引入一把全局锁。

## 阶段与退出条件

下列各阶段独立立项。每版详细设计和语义修订先做三视角独立评审、记录接受，再实施。以下为拆分约束与验证样本，未授予新增运行路径或 PR 门禁。

| 阶段 | 先处理的依赖与决策 | 退出证据 |
| --- | --- | --- |
| 11E2 来源、旧身份与启动 | 将 verify_accepted_legacy_wheel 与必要只读字段放到来源比较处，错误工厂由调用者提供。候选只读与安装分开，将 route_project_package 的原意图构造与调用归到执行端，避免候选回引启动。保留原身份和拒绝时机 | 核对第一组五模块环和类型边，测试 test_package_legacy_local_wheel、test_package_legacy_lock_evidence、test_package_product_revision_recheck 与旧工作区双向重开，比较重复读取、信任失效、无授权根和禁用路径 |
| 11E3 平台装配与证据 | Windows 安装根的删除类型、备份的过期历史、持久基线的切换解码由原装配提供延迟操作。把 Worker 平台构造从通用 authority 中分离；在装配点提供 Linux 历史证明所需的原日志操作。原延迟平台选择与精确身份保留 | 复算其余四组环及新边。用 Windows 根谱系、备份过期恢复、persisted bases、崩溃租约修复及 Linux 历史检查点、丢失回执与释放用例验收。另核对 11D 两组 Resources 环，确需调整须由其责任域单独设计并验证原生行为 |
| 11E4 事务、恢复与 GC | 收窄对 product_local_wheel_runtime 的依赖，按上述执行、接续、回收与私有数据职责分解混合操作，保持原回执和锁顺序 | 使用 test_plc9a2_product_activation、test_plc9b_product_rebind_source、test_plc9b_transaction_pins、test_package_root_gc_runtime 及故障注入。覆盖旧租约、重复提交、撤销竞争、回执丢失、进行中删除与无法确认的历史，逐笔核对效果次数和恢复终态 |
| 11E5 综合验收 | 同条件对照 fb398d31f 和最终候选，逐项对账根包、静态图、实际调用、入口清单和兼容锚点 | 复算直接、函数内、类型及一级包边，检查无新循环或责任回引，逐组记录已解除和未解除原因。对照 CLI、Session、Hosted 与原生平台，比较冷读、同代复用、失效后读取的根、解析、索引、句柄和进程计数。披露缺失平台证据，不用替身结果代替原生通过 |

每个切片保持旧入口与实现可成组撤回。发现权限放宽、重复效果、丢失历史、新反向依赖或身份漂移时暂停该切换，原持有者先结算在途工作，按原协议查证不确定提交，再逆序撤回接线和实现。不得回写旧快照覆盖已变化的持久状态。复测旧版工作区、重放与拒绝。同步 Current、差距、精确导入和效果清单。11E1 仅形成设计与基线，不改变 11F 的独立入口验证或同 Mux 控制规则。
