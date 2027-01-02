# 11C1 · 会话装配的依赖方向

- Authority: normative — Harness Session 内部组件与详细设计
- Design status: accepted
- [三视角评审和接受](assembly-review.md)
- Implementation status: implemented locally · [验证与限制](assembly-verification.md)
- Owner: Harness Session
- Scope: [ARD-038](../decisions/accepted/ARD-038-harness-overall-architecture.md) 和 [ARD-039](../decisions/accepted/ARD-039-harness-consumer-contracts.md) 内部细化，基线 `634e3f06c`

## 问题和决定

Coding 从一次 Catalog 交接构造会话。启动方需要按原顺序校验选项、核对已有选择、绑定同一批贡献及 Provider，失败时仍能找到原持有者。当前 [装配入口](../../../../src/loushang/harness/session/product_composition_assembly.py) 为校验键名在运行时导入 [构造模块](../../../../src/loushang/harness/session/bootstrap_construction.py)。五个下层模块有 22 处函数内导入整个入口，其中还包括经入口调回本模块。仅把导入推迟，组件仍然互相了解。给每个纯函数配一个可替换服务会额外引入生命周期和测试组合，并可能让产品替换准入算法。

采用单向装配。入口保留已有产品导入路径、Session 选择与 Worker 交接。由会话构造调用入口，入口使用专职组件，下层只引用事实所有者或接收原有策略和行为参数。沿用 _product_composition 私有子包，不增 Session 根文件、服务定位器、可变全局接线或新公开 API。内部文件名可按职责细化。下表和交互约束共同构成本版详细设计。

## 组件、输入与依赖

| 职责 | 归属及必要接口 | 约束 |
| --- | --- | --- |
| 构造输入 | 输入契约模块持有原 PreparedAgentSessionOptions 和 manager 的读取协议。bootstrap_construction 继续导出原名并创建 CatalogPreparedSessionPlugins。装配入口用只读 Protocol 消费交接的既有字段 | 使用同一 TypedDict 的 annotations 校验首个多余键，先于读取插件或工作区。不得复制选项或预读 header。类型依赖也不回引构造 |
| 贡献与准入 | contributions 持有贡献 owner、请求、选择种子、共同血缘校验、候选投影、编译、绑定权力及信任重绑。plan_seed 从该处取精确类型和校验 | 沿用原 owner 键、有效期、顺序与异常。无需注入可替换的准入算法 |
| Provider 与激活 | providers 使用上述编译结果，持有 Provider 请求、准备、绑定和激活校验。只接收既有显式策略、预绑定 Provider 和已选装配 | 只编译一次。绑定保留原 Gate、ComponentHost、回执及实际类型。无需重做发现 |
| 资源与 Store | data 持有资源声明、捕获协议、不可变替换和数据编译。由最小只读策略协议取得产品标识、标签与已校验组合。Store 基类和基础插件策略同属基础编译职责 | base_plugin 可消费 data，data 不导入 base_plugin。先捕获再读取能力清单，保留空扩展短路、原 replace 和失败次序 |
| Catalog 与工作区 | catalog 直接使用本模块准备和最终化操作，复用 plan_seed 与贡献组件。workspace 使用已选种子、基础编译、Provider 和数据操作。工作区审批协议与准备对象靠近工作区策略 | 保留原作用域、按需选择、准入前检查、清理及实际子类。类型和运行时均不回引入口 |

整体方向为 bootstrap_construction → product_composition_assembly → 工作区、基础插件、Catalog → 计划、资源、Provider → 贡献。图为允许方向的摘要，平级模块按实际输入单向引用。纯类型依赖优先 TYPE_CHECKING。保留已存在的延迟加载边界，尤其是 Worker 和可选专业能力。沿用原 Callable、Protocol 和具体数据类型。所有移出定义从原入口直接别名导出，不引入包装类、双份状态或动态反向导入。旧引用和新实现必须指向同一对象。旧导入可恢复，内部源码位置可以变化，不改变任何落盘格式、产品异常码或版本化身份。

## Worker 查询的回引补充 · 第三版

计入延迟导入，基线的 18 模块连通组还有经过 agent_product、_worker_operator_query 和 _worker_provider 的间接路径。只删除五个子模块的回引，入口仍能绕回构造。一并切断该路径。

- WorkerSessionInputPreparation 从已存在的 _product_composition.worker 取得同一 _WorkerSessionComposition。原私有 bind_coding_ordinary 只有 Coding 的 product_worker_session_composition 一个调用点。将该处的产品选择参数与普通准备对象的构造合并到这个产品接线点。原平台准备仍由同一 session_inputs.bind_pending 以原顺序和原 POSIX、Windows 回执类型各绑定一次。沿用相同 duration、错误、名称、标签、transcript、consumer 和绑定子类。保持 _OrdinaryWorkerPlatform 历史锚点和对外调用方法。
- OrdinaryWorkerSessionPreparation 显式接收两个零参数类型加载操作，分别用于 make_query_tool 和 bind_operator_query。将 session_worker_query 变为同名包，原 SessionWorkerQuery 仍在原路径，产品接线点从独立的 session_worker_query.preparation 取得两个加载函数。该子模块提供惰性加载，在原方法内、原参数读取之前才加载真实 WorkerSymbolQueryToolExecution 和 SelectedWorkerOperatorQuery。只新增不可持久化的内部接线参数，不改变 Session、凭据、命令及用户工作区契约。保留原入口的实际类型，禁止通过产品回查、动态模块名或缓存模拟依赖倒置。
- 第二版若从控制器直接加载操作员查询，会经 agent_product 形成新回路。第三版保证包入口和控制器均不导入 preparation 或操作员实现。AgentProductSession 在原唯一创建点把 capture_worker_symbol_consumer 作为操作传给控制器，绑定时才执行，沿用原 isinstance 和 facet 捕获。移除控制器对 agent_product 的运行时回读。
- 复核运行时入口不再进入任何强连通组，_worker_provider 不再回引装配。还原原工具名、绑定前拒绝、同对象、显式查询、无 Worker 的控制组与选中回执路径。对照原架构断言，不启动真实平台 Worker 或联网。

## 交互、验证与退出

1. 原构造方将 options、原管理器、原交接值和产品指定类型交给准入操作。只在原分支读取懒字段。拒绝后不发布，仍由原 startup guard 清理。
2. 资源编译、Catalog 准备和能力准备各自保留原路由。沿用已选包、摘要、工具次序、所有者集合、时间和审批签发者。保留Provider 候选及 owner 预检、贡献编译、Provider 准入、宿主解析、激活批准、Session 输入及工具绑定的原有次序。失败沿原路径撤回，不引入新的解析、目录遍历、索引或重试。
3. 对比含延迟边的模块图和类型引用，消除构造与装配间、五个模块与入口间的回引，不能转移成新的运行时环。核对 Coding 原导入和精确身份、构造异常、审批拒绝、恢复、撤销、重复绑定及禁用路径。原静态断言和局部探针如绑定定义位置，按实际归属重定位，保留检查对象、精确清单、失败条件和预期数据，不扩展门禁。
4. 如发生重复效果、身份丢失或无法清理，先沿原实例结算在途会话，再整体撤销代码与对应检查位置调整，复跑原样本。无数据迁移。11C2 启动优化、11C3 生命周期改造、入口能力发布和远端部署均不在此范围。
