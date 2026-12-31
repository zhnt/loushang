# 11E2–5 · PackageProduct 分阶段详细设计

- Authority: normative — [11E1](package-product-design.md) 组件细化，受 [ARD-038 §3.2](../decisions/accepted/ARD-038-harness-overall-architecture.md)、[ARD-008](../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md) 约束
- Design status: accepted · [评审与接受](package-product-detail-review.md)
- Implementation status: local
- [11E2–5 本地验收与剩余限制](package-product-verification.md)
- Owner: Harness PackageProduct，协同 Plugin Management 私有数据和 Coding Worker 装配

## 共同边界

基线 447ed7e5d，代码同 fb398d31f。按[五组循环及导入证据](package-product-inventory.md)分三批实现，以同一版设计核对三个切片的接线和 11E5 验收。沿用 [11E1 方向图](package-product-design.md)和 [10F](plugin/management-10f.md) 的原状态机。目录名相对 harness.package_product。新包初始化无行为。只有调用方需要的操作跨边界，不引入容器、通用服务、全局缓存、注册回调、动态导入绕行或二次初始化。原政策、异常和授权上限不变。

每个迁移单位只有一份实现。原公开名和旧值路径从原位置显式绑定同一对象。采用现有 sdk_surface 身份还原机制保留可导入的类、异常、函数和方法的原模块，已还原至 Coding 的继续指向原 Coding 路径。具体值的运行时 isinstance、精确类型、字段及序列化方法不改。跨包的私有调用按实际消费者更新。原合约中按位置计数的源码清单仅按实测增减精确站点并复核权限，保留原扫描、断言及平台范围。不要放宽断言或引入新门禁。

## 11E2 · 来源、迁移与应用

1. sources 归集旧来源匹配的 _AcceptedSource、_AcceptedReview、资源种类及绑定头只读契约，保留原 _LegacyLocalWheelFields。由 catalog 与迁移直接使用同一 verify_accepted_legacy_wheel，原迁移位置保留引用。仍比较批准、实时来源、绑定、版本、依赖、制品与声明字段，错误由原调用者提供。旧锁文件读取沿用 11D 的键和解码，不从来源比较层访问设置或加载迁移。旧清单类型复用同一契约。
2. migration 承接 _LegacySourceProjection、_ConfiguredSource、原设置快照校验及其固定规则。保留 Product 对投影的配置与历史字段，原全局、项目锁、稳定读取、原生根生命周期和拒绝条件完整移交。_legacy_local_migration 仍持首次接受、消费事务、回执与 Desired 的顺序，_coding_source_snapshot 仍提供产品选择。原来源目录中的发布写入留在既有写者，禁止带入只读包。
3. 将冻结清单 PackageProductSelectedPluginManifestV1 与其原验证放入 sources 的证据模块，保留 product_local_wheel_runtime 同名锚点。依赖证据的读者直接依赖此值，避免仅因声明类型导入整套运行期。application 持 ProductSelectedRevisionHandle 的固定字节视图，沿用原选择重检、关闭与 acquire 语义，不复制文件集或改变原解析时机。继续从 _selected_plugin_revisions 暴露该类型。
4. sources 的 Worker 候选读取与校验只接收原策略、清单证据及必需的 assert_current、capture_selected_manifest_for_plugin 操作，必要时以只读 Protocol 表达。保留限额、读取前后代次检查、唯一绑定、trust、贡献和 owner 校验。_application_runtime 在 worker_candidates 明确开启后才触达候选读取。原 product_worker_candidate 保留安装与变更接线及原校验入口。execution 的项目路由复用原意图、operation_id、project scope 和 entrypoint，由候选与启动共同调用，避免经 _plugin_bootstrap 回查应用。候选事实没有启动和写入权。

退出时核对来源与启动五模块环消失，旧状态事务、来源失效与固定字节重检保持一致。不能使用可变目录补齐缺失证据。

## 11E3 · 平台装配与历史读取

- Windows 安装根。将 Plugin Management 原 WindowsPrivateDeletionTransaction 中只读扫描、解码、序列验证及生命周期提炼为共享删除历史读行为，复用原事件 reader。保留交易的写入与确认检查、原生目录与 fd 的持有位置。private_data 绑定只需 state_root、state_fd、events 和关闭能力的记录读取类型。共用原 owner、前缀、事件类型、大小限制、receipt 身份与错误。安装根的延迟 deletion_type 只取得该读者，不提供确认、写入或删除操作。沿用先装配读取类型再开目录、离开作用域关闭及原拒绝。不得以常量或空事件替代历史。
- Windows 备份。private_data 内唯一 archive IO 接线向备份、恢复和过期提供同一原实例，备份仍按需调用 expiry journal 的 read_history，后两种日志不回查备份所有者。保留原目标捕获、原生 IO、manifest 编解码与平台限制。
- Windows Worker 持久基线。worker 内独立放六类基线及 checkpoint 组成的原冻结值，原路径重导出；cutover record 引用该值，原 persisted 装配按需选择 cutover 解码，历史读写者和切换权限不变。
- Linux 日志。worker 的 POSIX 历史模块持有原 start gate 与 supervisor 日志类型、错误和编解码绑定，_linux_worker_history 直接向它取原两个日志操作。_posix_worker_journals 保留 payload、启动与恢复的接线并提供原日志类型，同一份五流快照、checkpoint 和 opt-in 验证仍由原作用域使用。
- Worker 装配。将 WorkerReceiptPreparation 和 Windows 绑定构造移到 worker.preparation，Coding 的 product_worker_session_composition 在原位置通过该入口调用同样的 bind。退役对 _worker_product_authority 的这处私有装配引用。原权限模块保留权限类型、校验与指纹，不能反查 POSIX 日志装配、Windows 启动意图、恢复清单和退役接线。保持原函数内导入、两套构造次序、唯一 transcript discovery、动态类的原 Coding module 与 qualname、精确 receipt_owner_type、回收 evidence 和准备结果。不新开进程，不把启动权限给历史消费者。对外发布的动态类不随装配助手迁移。

核对其余四组运行时环，复核 PLC9C0、C5、11B 私有引用及原生契约。独立核对 Resources 的目录隔离与 Wheel 移交两组循环的所有者和调用；本切片不改动其原生事务，跨所有者变化按 11E1 另案设计。

## 11E4 · 事务、恢复与回收

- recovery 归集 product_rebind 的 source、lease、cleanup 三种独立观察、preflight 值与 decision 所有者。内部直接引用同组模块。原 product_rebind_* 路径仅维持具名导入与身份，原运行期和本包调用者优先指向归属模块。只读路径不回引装配工厂或 decision。保持 ProductRuntimeBinding 的 active 和 dispose 检查，读取端口由原生命周期 execute_guarded_query 在同一 guard 内调用。每次预检仅对当前阶段需要的证据求值，不跨锁缓存。
- 普通、acquired、resolving、verified、pinned 各走原 source、lease 与相应 cleanup 或阶段证据读取，staging 用 inspect_checkpoint，published set 用 inspect_published_checkpoint。保留原 interrupted 分支及未开始、已固定、已暂存、已提交各自接续入口。decision 只消费当前证明，原 epoch 变更保护、一次许可、授权撤销、冲突、操作键和提交后复核不变。_recovery 的显式回滚观察不获得自动写权限。
- gc 下区分根回收执行、状态投影与产品装配。原 product_gc_executor 与 product_root_gc_runtime 保留原名义入口。executor 保留写权限与原 gate，状态查询保持原锁内观察次序，投影只消费当次记录和必要的只读查询。每次快照复用 results.records 的结果；多预留时按 reservation_id 在本次快照内一次归组并保留原顺序，零或单预留不新建索引。保持候选为空、陈旧、未决和重复尝试的原判定与异常，不改变 Store、journal 或重试行为。
- 将 hold_offline_product_gc_guard 收到 gc 的离线作用域，原 runtime 保留同一入口。继续在原会话实例上先取 exclusive_runtime_quiescence，拒绝活动租约，检查根权限，再取得原 GC guard，正常退出再次核对。read/write 模式、异常时的原释放、内层保留决策和 Worker 义务不变。私有数据与 Windows 恢复仅借用原作用域，不能从 GC 取得独立删除权。安装、运行期租约和绑定的创建与关闭仍留在原持有者，绑定前后清理沿用原路径。

## 11E5 · 验收与撤回

逐批运行导入分析，最终对照 11E1 同口径全仓图，核对新反向依赖、类型边、原入口冷导入、根包变化及兼容锚点。检查旧版与候选双向读值、动态类与异常身份、既有工作区和命令、固定版本失效、信任变化、重复读取与授权拒绝。复核 11E1 指定的接管与故障用例、平台历史探针、回执缺失、活动租约及预留拒绝。用非联网本地测试、静态检测与原文档检查，区分模拟、基线和原生结果，记录不能在本机验证的平台和剩余风险。对照真实调用与计数，禁止以静态推演声称性能收益。

若出现权限、锁、历史、兼容或效果差异，停止切换。原持有者先结算在途操作，查证提交和未结算义务，再按 E4、E3、E2 逆序成组撤回行为与调用方。回到原代码后重读同一工作区，不覆盖现存数据。所有步骤只沿用既有门禁。
