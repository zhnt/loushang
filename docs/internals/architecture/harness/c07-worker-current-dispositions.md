# C07 当前逐文件职责与处置

- Authority: descriptive audit / current source-bound disposition
- Design status: partial — 既有迁移按各批接受；本清单不接受整个 C07
- Implementation status: partial — 多数退出、完整链及交付尚未完成
- Owner: Coding / Harness Worker / Package Product
- 源码切点：`6f101e680ed8fcc5b5ef82240d9278a03b9cd835`；生产源码冻结于该切点；本次仅更新清单和验证说明。
- 原 Goal 基线：`06f8a3f6f7646176a489343d08dbc02b4d41fa10`，112文件、20,266物理行。

本表覆盖原112文件，当前共12,395行；相邻 C09 名义适配4行另计，有效剩余12,399，退出7,867，多数目标仍差2,267行。物理行含注释和空行，不能将字段、压行或旧 Harness 内核重新计为机制迁移。已交付 main `ca7091aa8` 的原文件仍为12,675行；本表包含尚未交付候选，不混称远端已有收益。成本与各批验证见 [大块迁移记录](c07-worker-bulk-migration.md)。

逐文件旧复核中95份源码哈希未变，沿用其有界复核及未完成项；17份已变化的源码按后续批次重新核对当前声明、操作体和绑定。本表给出每个文件当前保留边界与下一处置，既不把旧 K/M 分类当作不可削减下界，也不把“全部已列出”当作完成验收。共享组件列是源码直接接缝定位，完整事务 owner 以迁移记录和实际调用为准，不声称导入关系已证明完整运行链。

前序直接 Receipt owner 候选在C52精确清单修正后完成全部既定本地检查，原失败证据保留。本切点的真实历史消费者238 passed、9 skipped，四源类型检查、260组作用域对照（252组故障）、两条原私有 bound 入口 pickle 与112模块/349公开入口反射通过。访问适配阶段的8条私有类/实例及670条原公开引用路径证据按其源码切点保留，不能当作运行时事务证明；本组合冻结父候选的全部选中本地检查已通过；交付分支仅移除两例新增反射测试，保留输入属于已验证子集，详见迁移记录。原生 Windows LPAC/Job/崩溃路线未在本地证明。此前历史/恢复/退休各批的故障、wire、类型与平台证据按其原范围保留，本清单不扩充验证覆盖。

## 逐文件清单

Coding 内部组件化后，本表链接已定位到 `coding/package/` 的新实现位置；
表内旧文件标识、行数和 SHA 仍属于上文声明的历史源码切点，不作为新版本指纹。
完整的新旧路径映射、兼容说明及本轮验证范围见
[Package 组件迁移记录](../coding/reports/package-component-migration.md)。

文件名均属于 `loushang.coding`；共享组件列省略 `loushang.harness` 前缀。SHA 为该源码切点的前12位。Code 留下固定名称/类型/错误码并不能单独证明整个实现应保留；“保留”只限本行明确的政策、名义和兼容边界。

| 文件 | 行 | SHA | 直接共享组件 | Coding 保留边界 | 下一处置／限制 |
| --- | ---: | --- | --- | --- | --- |
| `_worker_history_access.py`（已删除） | 11 | `0f45e3434d1d` | [package_product._worker_history_access](../../../../src/loushang/harness/package_product/_worker_history_access.py) | 两平台历史访问的旧私有名称；实际适配已归 Package Product，字段/slots/旧 pickle 已验证 | 共享适配接通时有 238 项真实消费者通过。旧私有查找已在 `e976666fb` 退出，原生平台待验证 |
| [_worker_preparation_inputs.py](../../../../src/loushang/coding/package/product_worker_session_composition.py) | 184 | `c85b74ad1539` | [session._worker_provider](../../../../src/loushang/harness/session/_worker_provider.py)、[worker.capability_query](../../../../src/loushang/harness/worker/capability_query.py)、[worker.contracts](../../../../src/loushang/harness/worker/contracts.py) | Coding 查询政策与十三处原组件 Profile 绑定；六个临时适配类已退出 | 六类已退出；保留查询政策/Profile，完整本地检查通过，原生平台待验证 |
| package_product_worker_activation_base_v2.py | 32 | `0a6180fdfc03` | [worker.activation_state_journal](../../../../src/loushang/harness/worker/activation_state_journal.py)、[worker.history._activation_base](../../../../src/loushang/harness/worker/history/_activation_base.py) | C5 V2 回放和语义 base 名义字段、历史 wire Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| package_product_worker_activation_history.py | 50 | `0f504cab7331` | [worker.activation_state_journal](../../../../src/loushang/harness/worker/activation_state_journal.py)、[worker.history._activation](../../../../src/loushang/harness/worker/history/_activation.py) | retained attempt 名义字段及公开历史入口 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_activation_state.py | 98 | `d352df11360d` | [package_product._linux_worker_recovery](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | 两平台 C5 store 名义入口、原历史族与错误绑定 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_activation_state_journal.py | 88 | `4fd7c3dc7f21` | [worker._segmented_history](../../../../src/loushang/harness/worker/_segmented_history.py)、[worker.activation_state_journal](../../../../src/loushang/harness/worker/activation_state_journal.py)、[worker.history._activation_store](../../../../src/loushang/harness/worker/history/_activation_store.py) | POSIX C5 Journal 的 Product 准入、固定路径、codec 与 reader Profile | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_capability.py](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | 78 | `0260b1dd7ac3` | [package_product._worker_product_authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py)、[worker.capability_query](../../../../src/loushang/harness/worker/capability_query.py)、[worker.contracts](../../../../src/loushang/harness/worker/contracts.py) | Coding 能力所有权、批准与错误域；通用关联实现已共享 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_cleanup_evidence.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | 44 | `9077da2b9c51` | [package_product._linux_worker_recovery](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | POSIX 清理证据的 Coding 身份与原 Product 构造入口 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_crash_c5_settlement.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | 98 | `5249ecdee04b` | [package_product._linux_worker_recovery](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)、[worker.product_activation](../../../../src/loushang/harness/worker/product_activation.py) | POSIX 崩溃结算的产品准入、证据名义外观和错误域 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_discovery.py](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | 61 | `a31dc0f802bb` | [transcript._attached_discovery](../../../../src/loushang/harness/transcript/_attached_discovery.py) | Coding SessionManager 与 Transcript 的实际适配及发现 Profile | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| `package_product_worker_gc_references.py` | 25 | `170ccf476f49` | [worker.history._retention](../../../../src/loushang/harness/worker/history/_retention.py) | 原 GC 引用入口和历史名字；不获得退休或删除权限 | 旧模块与根路径均已退役。生产 GC 引用直接使用 Harness，原模块只剩架构清单引用。 |
| [package_product_worker_history_checkpoint.py](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | 240 | `c4e3a7f2bee8` | [journal._rooted_io](../../../../src/loushang/harness/journal/_rooted_io.py)、[package_product._linux_worker_history](../../../../src/loushang/harness/package_product/_linux_worker_history.py)、[worker.history._checkpoint](../../../../src/loushang/harness/worker/history/_checkpoint.py) | POSIX checkpoint 名义字段、codec、限额与公开修复／发布入口 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_history_checkpoint_anchor.py | 66 | `8513a52c3049` | [journal._rooted_io](../../../../src/loushang/harness/journal/_rooted_io.py)、[worker.history._anchor](../../../../src/loushang/harness/worker/history/_anchor.py) | checkpoint anchor 名义值、字段与原 wire 错误身份 | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| `package_product_worker_history_commit_v2.py`（已删除） | 105 | `124d62bf26c0` | [journal._rooted_io](../../../../src/loushang/harness/journal/_rooted_io.py)、[package_product._linux_worker_history](../../../../src/loushang/harness/package_product/_linux_worker_history.py)、[worker.history._publication](../../../../src/loushang/harness/worker/history/_publication.py) | 通过现有 Harness 命令对象提交 V2 owner | 原转发模块及历史根导入已退出。命令直接复用；持久化记录继续由原编解码器读写。 |
| package_product_worker_history_cutover_v2.py | 99 | `fba1726c1864` | [worker.history._cutover](../../../../src/loushang/harness/worker/history/_cutover.py) | stream/index cutover 名义记录与格式 Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| package_product_worker_history_deletion_v2.py | 34 | `83d65b02793d` | [worker.history._deletion](../../../../src/loushang/harness/worker/history/_deletion.py) | V2 deletion ledger 名义兼容外观 | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| [package_product_worker_history_preflight_v2.py](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | 78 | `23beb3e925bd` | [package_product._linux_worker_history](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | cutover 命令的 Coding 产品准入、配额和错误配置 | 单独的 preflight 转发已退出；封存、准备、提交和退役通过同一个 Harness 命令对象。 |
| package_product_worker_history_prepared_v2.py | 98 | `873900b4e287` | [worker.history._prepared](../../../../src/loushang/harness/worker/history/_prepared.py) | prepared cutover 的原名义字段、slots 与格式 Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| package_product_worker_history_read_v2.py | 87 | `f87cbe399dc9` | [journal._rooted_io](../../../../src/loushang/harness/journal/_rooted_io.py)、[worker.history._read_v2](../../../../src/loushang/harness/worker/history/_read_v2.py) | 五流回放联合类型、retained history 名义值与原 reader 配置 | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| [package_product_worker_history_retention.py](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | 306 | `a7d941c1b6c0` | [package_product._linux_worker_history](../../../../src/loushang/harness/package_product/_linux_worker_history.py)、[worker.history._retention](../../../../src/loushang/harness/worker/history/_retention.py)、[worker.journal](../../../../src/loushang/harness/worker/journal.py) | 备份政策、attempt/retention 名义记录和二十五项惰性构造／限额绑定 | 117行是25项惰性绑定，不能算117行机制；仅在整链消除接线成本时重开 |
| `package_product_worker_history_retire_v2.py`（已删除） | 82 | `b687d18baf2c` | [journal._rooted_io](../../../../src/loushang/harness/journal/_rooted_io.py)、[package_product._linux_worker_history](../../../../src/loushang/harness/package_product/_linux_worker_history.py)、[worker.history._publication](../../../../src/loushang/harness/worker/history/_publication.py) | 通过现有 Harness 命令对象精确退役 V2 历史 | 原转发模块及历史根导入已退出。命令直接复用；持久化记录继续由原编解码器读写。 |
| package_product_worker_history_retirement_preview.py | 59 | `ee3d689324b3` | [worker.history._preview](../../../../src/loushang/harness/worker/history/_preview.py) | 退休 preview 名义值、错误域和原调用入口 | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| `package_product_worker_history_rotate_v2.py`（已删除） | 51 | `ff00f6a65fff` | [package_product._linux_worker_history](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | 通过现有 Harness 命令对象封存 V1 历史 | 原转发模块及历史根导入已退出。命令直接复用；持久化记录继续由原编解码器读写。 |
| `package_product_worker_history_segments.py` | 18 | `8b7d1f65b1b2` | [worker._segmented_history](../../../../src/loushang/harness/worker/_segmented_history.py) | 历史 segmented 类型及固定入口的兼容导出 | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| `package_product_worker_history_stage_v2.py` | 158 | `51d15f0683a9` | [journal._rooted_io](../../../../src/loushang/harness/journal/_rooted_io.py)、[package_product._linux_worker_history](../../../../src/loushang/harness/package_product/_linux_worker_history.py)、[worker.history._preparation](../../../../src/loushang/harness/worker/history/_preparation.py) | preparation intent 名义记录、配额及 stage/rollback 公开入口 | 旧模块与根路径均已退役。验证调用现直连原 Product History owner，准备记录仍由 prepared_v2 模块提供。 |
| [package_product_worker_history_stream_snapshot.py](../../../../src/loushang/harness/package_product/_posix_worker_snapshots.py) | 120 | `b48985a3c72f` | [worker.history._snapshot](../../../../src/loushang/harness/worker/history/_snapshot.py)、[worker.history._snapshot_io](../../../../src/loushang/harness/worker/history/_snapshot_io.py) | 五流 snapshot 名义值、真实 Code Journal/reader 与来源限额绑定 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| `package_product_worker_history_v2_names.py` | 4 | `07827bde40ad` | [worker.history._v2_names](../../../../src/loushang/harness/worker/history/_v2_names.py) | 存量 V2 固定名称的兼容导出 | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| [package_product_worker_installed_native.py](../../../../src/loushang/harness/package_product/_coding_worker_installed_native.py) | 154 | `2c973ddc952f` | [package_product._linux_worker_native_release](../../../../src/loushang/harness/package_product/_linux_worker_native_release.py) | POSIX 原生材料名义值、Code release reader 与原 custody Profile | 原公开名称/签名和真实故障口保留；不得以直接别名破坏旧冻结观察 |
| [package_product_worker_native_approval.py](../../../../src/loushang/harness/package_product/_coding_worker_native_approval.py) | 155 | `0a69fee0c6c0` | [package_product._linux_worker_native_release](../../../../src/loushang/harness/package_product/_linux_worker_native_release.py)、[worker.history._native_approval](../../../../src/loushang/harness/worker/history/_native_approval.py) | 批准／review／decision 名义值，真实 Product/信任准入、codec、配额与错误域 | 原批准/撤销与名义合同保留；固定 Journal/原生机制已共享，不重复迁移计益 |
| `package_product_worker_native_install.py`（已删除） | 74 | `6c1d9e1548fc` | [package_product.product_local_wheel_runtime](../../../../src/loushang/harness/package_product/product_local_wheel_runtime.py) | Linux 发布物的审阅、安装、修复及读回统一复用现有 Harness 发布 owner | 旧转发模块和历史根路径已退出；原发布收据和恢复状态格式继续沿用。 |
| [package_product_worker_native_release.py](../../../../src/loushang/harness/package_product/_coding_worker_native_release.py) | 77 | `4952bf70b4b7` | [worker._linux_native_release](../../../../src/loushang/harness/worker/_linux_native_release.py) | POSIX release 错误身份、catalog reader 及原材料 Profile | 原公开名称/签名和真实故障口保留；不得以直接别名破坏旧冻结观察 |
| package_product_worker_no_effect_archive_v2.py | 74 | `c8b82cab8cd8` | [journal._rooted_io](../../../../src/loushang/harness/journal/_rooted_io.py)、[worker.history._no_effect](../../../../src/loushang/harness/worker/history/_no_effect.py) | 无副作用 proof/archive 名义字段及历史格式 | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| `package_product_worker_no_effect_closure.py` | 31 | `bd9fbeede423` | [worker.history._no_effect](../../../../src/loushang/harness/worker/history/_no_effect.py)、[worker.journal](../../../../src/loushang/harness/worker/journal.py) | Coding 无副作用闭合入口与原 guard/名义事实绑定 | 旧模块与根路径均已退役。POSIX 历史和恢复从绑定的 Product ID 调用 Harness 判定，测试直连同一判定。 |
| [package_product_worker_operator_query.py](../../../../src/loushang/coding/package/product_worker_session_composition.py) | 295 | `c517029fdea4` | [session._worker_operator_query](../../../../src/loushang/harness/session/_worker_operator_query.py)、[session._worker_provider](../../../../src/loushang/harness/session/_worker_provider.py)、[worker.capability_query](../../../../src/loushang/harness/worker/capability_query.py) | query-only Agent/Session 设置、Coding symbol/facet/owner 政策和公开命令入口 | 查询执行已在 Session；继续区分 Code 领域绑定与通用关联，不重计已共享内核 |
| package_product_worker_opt_in.py | 182 | `599ae795546c` | [worker.history._opt_in](../../../../src/loushang/harness/worker/history/_opt_in.py)、[worker.history._opt_in_store](../../../../src/loushang/harness/worker/history/_opt_in_store.py) | POSIX opt-in 名义 decision/projection、codec、Journal 构造与产品准入 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_opt_in_base_v2.py | 49 | `5c95fcd66653` | [worker.history._opt_in](../../../../src/loushang/harness/worker/history/_opt_in.py) | opt-in V2 回放和语义 base 名义值／历史 Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| package_product_worker_opt_in_owner.py | 72 | `13ebaa70cdf1` | [package_product._worker_product_authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | Coding 选择／信任／批准政策，真实 opt-in owner 名义入口 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_ordinary_bootstrap.py](../../../../src/loushang/coding/package/product_worker_session_composition.py) | 265 | `d33796ff12d6` | [package_product._worker_product_authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py)、[resume_effects](../../../../src/loushang/harness/resume_effects.py) | 普通 Session 的 Coding 作用域／启动来源／Provider 选择、Session/Profile 组合政策 | 196行混合产品批准/领域选择与组合；先审完整装配接缝，不直接搬成阶段回调 |
| [package_product_worker_ordinary_error.py](../../../../src/loushang/coding/package/product_worker_ordinary_error.py) | 12 | `69d14f793272` | 实际 Product 历史访问端口 | 普通启动错误的原名义身份、code 字段和模块路径 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_payload.py | 319 | `fb90e24bf8ee` | [package_product._linux_worker_recovery](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)、[worker.contracts](../../../../src/loushang/harness/worker/contracts.py)、[worker.journal](../../../../src/loushang/harness/worker/journal.py) | POSIX lease/debt 名义值，原 custody/storage Profile 与监督器 Product 准入 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_pending_host.py](../../../../src/loushang/harness/session/_worker_provider.py) | 175 | `16a56fea6b37` | [resume_effects](../../../../src/loushang/harness/resume_effects.py)、[session._worker_provider](../../../../src/loushang/harness/session/_worker_provider.py)、[worker._ordinary_prepare](../../../../src/loushang/harness/worker/_ordinary_prepare.py) | POSIX Host 原字段/slots/签名、Coding 查询/恢复政策和实际错误 Profile | 已有共享执行/交接不重计；名义字段/签名保留，最新完整本地检查通过，原生平台待验证 |
| [package_product_worker_policy.py](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | 194 | `9176ca39e56f` | [package_product._worker_product_authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py)、[resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py)、[worker.product_activation](../../../../src/loushang/harness/worker/product_activation.py) | Coding 产品／Session scope、opt-in/native 名义事实及策略入口 | 产品能力/恢复/组合决策保留；发现独立通用证明时接回原 owner |
| [package_product_worker_posix_gc_history.py](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | 60 | `565127c20648` | [package_product._linux_worker_history](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | POSIX GC authority 的 Coding Product 准入与原历史 Profile | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_provider.py](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | 165 | `f9d3c9cddc51` | [package_product._worker_product_authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py)、[worker.product_activation](../../../../src/loushang/harness/worker/product_activation.py) | Coding query 定义／provider 选择、base policy 名义外观与批准入口 | 产品能力/恢复/组合决策保留；发现独立通用证明时接回原 owner |
| [package_product_worker_provider_host.py](../../../../src/loushang/harness/session/_worker_provider.py) | 90 | `6db4d6bd3539` | [session._worker_provider](../../../../src/loushang/harness/session/_worker_provider.py)、[worker.facet_proxy](../../../../src/loushang/harness/worker/facet_proxy.py) | prepared provider 的原名义字段、错误/指纹/release Profile | 已有共享执行/交接不重计；名义字段/签名保留，最新完整本地检查通过，原生平台待验证 |
| [package_product_worker_query_consumer.py](../../../../src/loushang/coding/package/product_worker_query_consumer.py) | 159 | `3edc3bdf34d7` | [worker.capability_query](../../../../src/loushang/harness/worker/capability_query.py)、[worker.facet_owner](../../../../src/loushang/harness/worker/facet_owner.py)、[worker.facet_proxy](../../../../src/loushang/harness/worker/facet_proxy.py) | Coding query capability、symbol 校验、facet/owner 政策和实际 consumer | 产品能力/恢复/组合决策保留；发现独立通用证明时接回原 owner |
| `package_product_worker_receipt.py`（已退出） | 473 | `2ad71922a129` | [journal._rooted_io](../../../../src/loushang/harness/journal/_rooted_io.py)、[package_product._worker_product_authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py)、[worker.history._receipt_store](../../../../src/loushang/harness/worker/history/_receipt_store.py) | receipt/selected payload 名义值、真实产品策略、Journal/Session/发现构造及兼容方法 | 原收据门面已退出；POSIX 收据读写及启动门由 Package Product 保管，Coding Session 装配提供实际 Transcript 类型 |
| package_product_worker_receipt_base_v2.py | 44 | `e68d7ab4c84d` | [worker.history._receipts](../../../../src/loushang/harness/worker/history/_receipts.py) | receipt V2 回放和语义 base 名义字段／历史 Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| [package_product_worker_registered_c5_settlement.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | 102 | `2bdcfed63608` | [package_product._linux_worker_recovery](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | 注册态 C5 结算的原产品准入、证据名义外观和错误域 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_registered_payload_repair.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | 170 | `9d9e6114c026` | [package_product._linux_worker_recovery](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)、[worker.history._retention](../../../../src/loushang/harness/worker/history/_retention.py)、[worker.journal](../../../../src/loushang/harness/worker/journal.py) | 注册态 repair intent 名义值、真实 Journal/codec/限额与公开修复入口 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_registered_recovery.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | 147 | `296da73dc3f2` | [package_product._linux_worker_recovery](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)、[worker.history._retention](../../../../src/loushang/harness/worker/history/_retention.py)、[worker.journal](../../../../src/loushang/harness/worker/journal.py) | 注册态 orphan 名义 review、原恢复 family 构造与产品批准边界 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_resume.py | 151 | `13986bd8017b` | [resume_effects](../../../../src/loushang/harness/resume_effects.py)、[worker.product_activation](../../../../src/loushang/harness/worker/product_activation.py) | Coding 激活 attempt/owner-set 约束、结算名义入口及恢复错误映射 | 产品能力/恢复/组合决策保留；发现独立通用证明时接回原 owner |
| [package_product_worker_session_composition.py](../../../../src/loushang/coding/package/product_worker_session_composition.py) | 208 | `2c0265ecdc94` | [session._worker_provider](../../../../src/loushang/harness/session/_worker_provider.py)、[worker.capability_query](../../../../src/loushang/harness/worker/capability_query.py)、[worker.product_activation](../../../../src/loushang/harness/worker/product_activation.py) | Coding consumer 要求、普通 Session/Worker 的产品组合与结果名义字段 | 产品能力/恢复/组合决策保留；发现独立通用证明时接回原 owner |
| [package_product_worker_start_gate.py](../../../../src/loushang/harness/package_product/_posix_worker_journals.py) | 58 | `6ea08fe1db2d` | [package_product._worker_product_authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py)、[worker.contracts](../../../../src/loushang/harness/worker/contracts.py)、[worker.product_activation](../../../../src/loushang/harness/worker/product_activation.py) | Harness Package Product 持有 start gate 的 Journal 与错误；选用收据提供原名义类型与真实准备对象 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_start_gate_base_v2.py | 53 | `5656674b82e9` | [worker.history._start_gate](../../../../src/loushang/harness/worker/history/_start_gate.py) | start gate V2 回放和语义 base 名义字段／历史 Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| package_product_worker_start_gate_journal.py | 216 | `b20b03b69790` | [journal._rooted_io](../../../../src/loushang/harness/journal/_rooted_io.py)、[worker.gated_start](../../../../src/loushang/harness/worker/gated_start.py)、[worker.history._start_gate](../../../../src/loushang/harness/worker/history/_start_gate.py) | gate 记录名义字段、候选信任准入、codec/限额和原 Journal 构造 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_start_gate_recovery.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | 195 | `c5830d8644b4` | [package_product._linux_worker_history](../../../../src/loushang/harness/package_product/_linux_worker_history.py)、[package_product._linux_worker_recovery](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)、[worker.history._start_gate](../../../../src/loushang/harness/worker/history/_start_gate.py) | gate/orphan 名义 review、产品批准及原恢复 family/Journal/错误配置 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_supervisor_base_v2.py | 57 | `7fb2a3389dc3` | [worker.history._supervisor](../../../../src/loushang/harness/worker/history/_supervisor.py)、[worker.journal](../../../../src/loushang/harness/worker/journal.py) | Supervisor key/replay/base 名义字段及原 V2 格式 | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| package_product_worker_supervisor_journal.py | 42 | `deb852d410b3` | [worker.history._rooted_supervisor](../../../../src/loushang/harness/worker/history/_rooted_supervisor.py)、[worker.history._supervisor](../../../../src/loushang/harness/worker/history/_supervisor.py) | Supervisor Journal 的 Coding Product 准入及原历史访问构造 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_turn_tool.py](../../../../src/loushang/harness/session/agent_product.py) | 73 | `b09e6a501447` | [tools.core](../../../../src/loushang/harness/tools/core.py)、[tools.execution](../../../../src/loushang/harness/tools/execution.py) | Coding query tool 的产品定义、Session 接线与实际 consumer | 产品能力/恢复/组合决策保留；发现独立通用证明时接回原 owner |
| [package_product_worker_windows_activation_state_journal.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_activation_state_journal.py) | 54 | `f662adda01c5` | [worker.activation_state_journal](../../../../src/loushang/harness/worker/activation_state_journal.py)、[worker.history._windows_product_journals](../../../../src/loushang/harness/worker/history/_windows_product_journals.py) | Windows C5 Journal 的原访问构造、路径/配额和错误 Profile | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_backend_release.py](../../../../src/loushang/harness/package_product/_coding_worker_windows_backend_release.py) | 129 | `a16c906ca4ed` | [package_product._windows_worker_backend_release](../../../../src/loushang/harness/package_product/_windows_worker_backend_release.py) | Windows backend candidate/review 名义值、真实产品准入与公开签名 | 原公开名称/签名和真实故障口保留；不得以直接别名破坏旧冻结观察 |
| `package_product_worker_windows_base_files.py` | 22 | `3c3f23a900fc` | [worker.history._windows_base_names](../../../../src/loushang/harness/worker/history/_windows_base_names.py) | Windows 六流 base 固定文件名的原兼容导出 | Coding 转发文件已退出，两个历史路径解析到同一 Harness 模块 |
| [package_product_worker_windows_c5_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_c5_base.py) | 80 | `912da0052caf` | [resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py)、[worker.activation_state_journal](../../../../src/loushang/harness/worker/activation_state_journal.py)、[worker.history._base_codec](../../../../src/loushang/harness/worker/history/_base_codec.py) | Windows C5 回放和语义 base 名义字段、六流关联 Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| [package_product_worker_windows_checkpoint.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_checkpoint.py) | 212 | `126124650844` | [package_product._windows_worker_history](../../../../src/loushang/harness/package_product/_windows_worker_history.py)、[resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py)、[worker.history._base_codec](../../../../src/loushang/harness/worker/history/_base_codec.py) | Windows checkpoint 名义字段、原 semantic family、配额及产品入口 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_windows_cleanup_evidence.py | 96 | `01b6bf1cdc30` | [package_product._windows_worker_recovery](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py) | Windows 清理证据兼容导出；当前选用收据只绑定一个正常/父恢复证据类型，身份、只读校验及结清仍由原 Package Product owner 执行 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| `package_product_worker_windows_crash_c5_settlement.py` | 28 | `79ff4f646931` | [package_product.product_local_wheel_runtime](../../../../src/loushang/harness/package_product/product_local_wheel_runtime.py) | Windows 崩溃 C5 结算的原产品入口与共享操作别名 | 旧模块与根路径已退役。故障注入与原生验证直接调用同一 Windows 恢复 owner 的 C5 结算。 |
| [package_product_worker_windows_crash_cleanup_review.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 84 | `f2ac01e142f4` | [worker.history._windows_recovery](../../../../src/loushang/harness/worker/history/_windows_recovery.py) | Windows crash cleanup 名义 review/错误和原只读事实配置 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_crash_lease_repair.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 60 | `a5034a833a62` | [package_product.product_local_wheel_runtime](../../../../src/loushang/harness/package_product/product_local_wheel_runtime.py)、[resources.packages.plugin_lifecycle.epoch_fence](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/epoch_fence.py) | Windows crash lease-repair 名义 review、原历史证据与修复批准入口 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_crash_native_settlement.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 46 | `5643bebe7742` | [package_product.product_local_wheel_runtime](../../../../src/loushang/harness/package_product/product_local_wheel_runtime.py) | Windows native settlement 名义字段及原 Product 操作配置 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_crash_recovery.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 90 | `3eda28b735e3` | [package_product._windows_worker_recovery](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py) | Windows crash recovery 的完整已有 owner 构造与真实产品批准入口 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| `package_product_worker_windows_crash_stage_retirement.py`（已删除） | 90 | `7bb3c87d3dfe` | [package_product._windows_worker_retirement](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py) | 原 Product 退休配置已与 complete 一并绑定至同一组 Harness 退休命令 | 旧模块与历史根路径已退出；审批、离线重试和收据继续由原组件处理。 |
| package_product_worker_windows_crash_stage_review.py | 103 | `86d1b413387f` | [package_product._windows_worker_recovery](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)、[worker.history._windows_recovery](../../../../src/loushang/harness/worker/history/_windows_recovery.py)、[worker.history._windows_stage_review_wire](../../../../src/loushang/harness/worker/history/_windows_stage_review_wire.py) | crash stage 名义 review 与原 guarded capture 组件配置 | 准入/名义/配额保留；检查剩余入口资源范围，读取不得获得修复/删除权限 |
| `package_product_worker_windows_crash_supervisor_settlement.py` | 38 | `2ee3eb6288e4` | [worker.history._windows_product_journals](../../../../src/loushang/harness/worker/history/_windows_product_journals.py)、[worker.journal](../../../../src/loushang/harness/worker/journal.py) | Windows Supervisor 结算的原产品入口与共享操作配置 | 旧模块与根路径已退役。测试直连 Windows 恢复 owner，继续断言 Package 与 Product GC 锁的顺序。 |
| [package_product_worker_windows_desired_references.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_desired_references.py) | 56 | `64c75941af85` | [package_product._windows_worker_references](../../../../src/loushang/harness/package_product/_windows_worker_references.py) | Desired 引用名义 review、原 source/manifest Profile 与公开入口 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_gc_history.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 89 | `6e0802091e6c` | [package_product._windows_worker_recovery](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)、[worker.history._windows_recovery](../../../../src/loushang/harness/worker/history/_windows_recovery.py)、[worker.history._windows_sources](../../../../src/loushang/harness/worker/history/_windows_sources.py) | Windows GC/备份产品政策、原 Journal family 与只读 authority 接线 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| `package_product_worker_windows_history_bases.py` | 79 | `dd2fa178f970` | [package_product._windows_worker_history](../../../../src/loushang/harness/package_product/_windows_worker_history.py) | Windows 六流 guarded base 输入、真实名义 family、配额和历史入口 | 旧模块与根路径已退役。六条历史流的发布和只读验证均直接进入原 Windows 历史 owner。 |
| `package_product_worker_windows_history_cutover_preflight.py` | 48 | `372d8643ac7c` | [package_product._windows_worker_history](../../../../src/loushang/harness/package_product/_windows_worker_history.py) | Windows cutover 候选的实际历史 family、配额和原公开入口 | 旧模块与根路径已退役。候选审查直接调用原持久历史 owner，沿用既有记录类型。 |
| [package_product_worker_windows_history_cutover_record.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_history_cutover_record.py) | 80 | `e1fee43cc2d1` | [resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py)、[worker.history._base_codec](../../../../src/loushang/harness/worker/history/_base_codec.py)、[worker.history._windows_persisted](../../../../src/loushang/harness/worker/history/_windows_persisted.py) | Windows cutover record 名义字段、原 wire/配额 Profile | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_history_join.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_history_join.py) | 70 | `e7a119c36b2f` | [worker.history._windows_history_join](../../../../src/loushang/harness/worker/history/_windows_history_join.py) | Windows 六流 join 名义字段与原语义 family Profile | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_history_preparation.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_history_preparation.py) | 111 | `95c9fc74988b` | [package_product._windows_worker_history](../../../../src/loushang/harness/package_product/_windows_worker_history.py)、[resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py)、[worker.history._base_codec](../../../../src/loushang/harness/worker/history/_base_codec.py) | Windows preparation 名义字段、原 Journal/IO family 与配额 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_history_sources.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_history_sources.py) | 165 | `8c13ee9f6639` | [package_product._windows_worker_history](../../../../src/loushang/harness/package_product/_windows_worker_history.py)、[package_product._windows_worker_references](../../../../src/loushang/harness/package_product/_windows_worker_references.py)、[worker.history._windows_sources](../../../../src/loushang/harness/worker/history/_windows_sources.py) | Windows 四类 source/settlement 名义值，原恢复 family 与动态容量 Profile | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_installed_backend.py](../../../../src/loushang/harness/package_product/_coding_worker_windows_installed_backend.py) | 148 | `312bf2c8568c` | [package_product._windows_worker_backend_release](../../../../src/loushang/harness/package_product/_windows_worker_backend_release.py) | Windows installed backend 名义值、Code reader 与原材料/批准 Profile | 原公开名称/签名和真实故障口保留；不得以直接别名破坏旧冻结观察 |
| [package_product_worker_windows_launch_intent.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_launch_intent.py) | 215 | `4d4671dd7a78` | [package_product._worker_windows_attempt](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)、[resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py)、[worker.contracts](../../../../src/loushang/harness/worker/contracts.py) | launch intent 名义值、OS/Product/名义类型准入和真实 ReceiptIO/配额/名称配置 | 写入、读取和盘点由 Harness Package Product 负责。旧写入转发已退出，历史导入路径仍解析为同一记录类型 |
| [package_product_worker_windows_launch_intent_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_launch_intent_base.py) | 102 | `f1fa642dfe60` | [resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py)、[worker.history._base_codec](../../../../src/loushang/harness/worker/history/_base_codec.py)、[worker.history._windows_launch_intent_base](../../../../src/loushang/harness/worker/history/_windows_launch_intent_base.py) | Windows intent 回放/base 名义字段及六流关联 Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| [package_product_worker_windows_native_approval_journal.py](../../../../src/loushang/harness/package_product/_coding_worker_windows_native_approval_journal.py) | 92 | `135784a890db` | [worker.history._windows_record_journals](../../../../src/loushang/harness/worker/history/_windows_record_journals.py) | Windows native-approval Journal 的原名义类、codec、限额与错误 Profile | 原批准/撤销与名义合同保留；固定 Journal/原生机制已共享，不重复迁移计益 |
| [package_product_worker_windows_native_approval_owner.py](../../../../src/loushang/harness/package_product/_coding_worker_windows_native_approval_owner.py) | 81 | `732502d8599a` | [package_product._windows_worker_backend_release](../../../../src/loushang/harness/package_product/_windows_worker_backend_release.py) | 实际 operator 批准/撤销、review_id 核对及 Coding Product 构造入口 | 原批准/撤销与名义合同保留；固定 Journal/原生机制已共享，不重复迁移计益 |
| [package_product_worker_windows_opt_in_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_opt_in_base.py) | 87 | `72b301aecc48` | [resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py)、[worker.history._base_codec](../../../../src/loushang/harness/worker/history/_base_codec.py)、[worker.history._windows_opt_in_base](../../../../src/loushang/harness/worker/history/_windows_opt_in_base.py) | Windows opt-in 回放/base 名义值、六流格式和关联 Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| package_product_worker_windows_opt_in_journal.py | 66 | `b0f71b0e9c07` | [worker.history._windows_record_journals](../../../../src/loushang/harness/worker/history/_windows_record_journals.py) | Windows opt-in Journal 原名义类、配额、格式与错误 Profile | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_windows_opt_in_owner.py | 66 | `f331e54dd22f` | [package_product._windows_worker_backend_release](../../../../src/loushang/harness/package_product/_windows_worker_backend_release.py)、[package_product._worker_product_authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | Windows Coding 选择／信任／批准政策及实际名义 owner | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_windows_orphan_review.py | 112 | `ba35062ac78f` | [package_product._windows_worker_recovery](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)、[package_product._worker_windows_attempt](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)、[worker.history._windows_recovery](../../../../src/loushang/harness/worker/history/_windows_recovery.py) | Windows orphan 名义 review、clean-exit 修复准入与原恢复 Profile | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_package_references.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_package_references.py) | 129 | `1921171cf241` | [package_product._windows_worker_history](../../../../src/loushang/harness/package_product/_windows_worker_history.py)、[package_product._windows_worker_references](../../../../src/loushang/harness/package_product/_windows_worker_references.py) | Windows Package 引用名义 review、真实备份政策与 source/GC 输入配置 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| `package_product_worker_windows_partial_stage_retirement.py`（已删除） | 86 | `3c9c3b4b73bc` | [package_product._windows_worker_retirement](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py) | 原 Product 退休配置已与 complete 一并绑定至同一组 Harness 退休命令 | 旧模块与历史根路径已退出；审批、离线重试和收据继续由原组件处理。 |
| [package_product_worker_windows_partial_stage_review.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 146 | `20b47e8f118d` | [package_product._windows_worker_recovery](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)、[package_product._worker_windows_attempt](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)、[worker.history._windows_stage_review_wire](../../../../src/loushang/harness/worker/history/_windows_stage_review_wire.py) | partial stage 名义 review、真实产品准入和受控 capture Profile | 准入/名义/配额保留；检查剩余入口资源范围，读取不得获得修复/删除权限 |
| package_product_worker_windows_payload.py | 170 | `d1d0071cd2ed` | [package_product._worker_windows_attempt](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)、[worker.contracts](../../../../src/loushang/harness/worker/contracts.py)、[worker.journal](../../../../src/loushang/harness/worker/journal.py) | Windows lease/pending 兼容导出；实时 payload/intent 由原 Package Product 准备，载荷大小和存量尝试限额从同一恢复清单读取 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_payload_inventory.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_payload_inventory.py) | 86 | `7de98ea1fd47` | [package_product._worker_windows_attempt](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)、[worker.payload._windows_stage_io](../../../../src/loushang/harness/worker/payload/_windows_stage_io.py) | Windows payload inventory 名义值、产品/固定根准入、名称和容量 Profile | 准入/名义/配额保留；检查剩余入口资源范围，读取不得获得修复/删除权限 |
| [package_product_worker_windows_pending_host.py](../../../../src/loushang/harness/session/_worker_provider.py) | 203 | `6adcf461559d` | [resume_effects](../../../../src/loushang/harness/resume_effects.py)、[session._worker_provider](../../../../src/loushang/harness/session/_worker_provider.py)、[worker._ordinary_prepare](../../../../src/loushang/harness/worker/_ordinary_prepare.py) | Windows Host 原字段/slots/签名、C5 就绪／查询／恢复政策及错误 Profile | 已有共享执行/交接不重计；名义字段/签名保留，最新完整本地检查通过，原生平台待验证 |
| [package_product_worker_windows_persisted_bases.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_persisted_bases.py) | 195 | `d0c09ff5dc8b` | [package_product._windows_worker_history](../../../../src/loushang/harness/package_product/_windows_worker_history.py)、[package_product._worker_windows_attempt](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)、[worker.history._windows_persisted](../../../../src/loushang/harness/worker/history/_windows_persisted.py) | Windows persisted bases 名义值、原六流/codec/配额及公开读取入口 | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| package_product_worker_windows_provisioning.py | 116 | `4f692e01aa98` | [package_product._worker_windows_attempt](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)、[worker._native_profile_bridge](../../../../src/loushang/harness/worker/_native_profile_bridge.py)、[worker.contracts](../../../../src/loushang/harness/worker/contracts.py) | Windows store 名义外观、Coding session-scope/Journal/payload Profile 及公开入口 | 准入/名义/配额保留；检查剩余入口资源范围，读取不得获得修复/删除权限 |
| [package_product_worker_windows_provisioning_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_provisioning_base.py) | 93 | `fe3513dd7f00` | [resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py)、[worker.history._base_codec](../../../../src/loushang/harness/worker/history/_base_codec.py)、[worker.history._windows_provisioning_base](../../../../src/loushang/harness/worker/history/_windows_provisioning_base.py) | Windows provisioning retained/base 名义字段与六流 Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| `package_product_worker_windows_provisioning_journal.py` | 37 | `b22b5ad9d2e6` | [worker._windows_provisioning_journal](../../../../src/loushang/harness/worker/_windows_provisioning_journal.py) | 原 Windows provisioning Journal/record/inspect 类型和操作兼容导出 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| `package_product_worker_windows_receipt.py`（已退出） | 141 | `2abb4e20f2fe` | [package_product._windows_worker_backend_release](../../../../src/loushang/harness/package_product/_windows_worker_backend_release.py)、[package_product._worker_product_authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | Windows 收据的产品选用、opt-in 与批准 | 原收据门面已退出；Windows 收据及清理证据使用同一 Package Product 绑定 |
| [package_product_worker_windows_receipt_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_receipt_base.py) | 82 | `556d65fbfe38` | [resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py)、[worker.history._base_codec](../../../../src/loushang/harness/worker/history/_base_codec.py)、[worker.history._windows_receipt_base](../../../../src/loushang/harness/worker/history/_windows_receipt_base.py) | Windows receipt 回放/base 名义值与六流 Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| package_product_worker_windows_receipt_journal.py | 47 | `cfff3f4b67f7` | [worker.history._windows_record_journals](../../../../src/loushang/harness/worker/history/_windows_record_journals.py) | Windows receipt Journal 原名义类、codec、限额与错误 Profile | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| [package_product_worker_windows_recovery_inventory.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 263 | `b70e0a158be7` | [package_product._windows_worker_recovery](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)、[worker.activation_state_journal](../../../../src/loushang/harness/worker/activation_state_journal.py)、[worker.history._windows_recovery](../../../../src/loushang/harness/worker/history/_windows_recovery.py) | Windows snapshot/reference/GC 名义值、备份政策、只读历史 family 与退休证明接线 | 实际关联已共享；四种退休证明的惰性接线再评，未知 Job 观察保持 None |
| [package_product_worker_windows_reserved_review.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 211 | `93ff24b3df72` | [package_product._windows_worker_recovery](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)、[package_product._worker_windows_attempt](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)、[worker.history._windows_stage_review_wire](../../../../src/loushang/harness/worker/history/_windows_stage_review_wire.py) | reserved/unlaunched 名义 review、原版本/准入/错误和 capture Profile | 准入/名义/配额保留；检查剩余入口资源范围，读取不得获得修复/删除权限 |
| `package_product_worker_windows_reserved_settlement.py`（已删除） | 73 | `3593d00fb79e` | [package_product._windows_worker_recovery](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)、[worker.history._windows_stage_review_wire](../../../../src/loushang/harness/worker/history/_windows_stage_review_wire.py) | Windows 无副作用 reservation 结算直接复用 Harness 恢复命令 | 旧转发模块和历史根路径已退出；原发布收据和恢复状态格式继续沿用。 |
| [package_product_worker_windows_stage_retirement.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 143 | `8615c1842c7a` | [package_product._windows_worker_retirement](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py)、[package_product._worker_windows_attempt](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)、[resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py) | complete 退休及 receipt 名义字段、wire/容量/错误和实际组件配置 | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| package_product_worker_windows_stage_review.py | 183 | `8884bea8ee19` | [package_product._windows_worker_recovery](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py)、[package_product._worker_windows_attempt](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)、[worker.history._windows_stage_review_wire](../../../../src/loushang/harness/worker/history/_windows_stage_review_wire.py) | complete stage 名义 review、真实产品准入和受控 capture Profile | 准入/名义/配额保留；检查剩余入口资源范围，读取不得获得修复/删除权限 |
| [package_product_worker_windows_supervisor_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_supervisor_base.py) | 84 | `720019d37f19` | [resources.packages.plugin_lifecycle._record_schema](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_record_schema.py)、[worker.history._base_codec](../../../../src/loushang/harness/worker/history/_base_codec.py)、[worker.history._windows_supervisor_base](../../../../src/loushang/harness/worker/history/_windows_supervisor_base.py) | Windows Supervisor 回放/base 名义字段及原六流 Profile | 名义/wire/字段兼容保留；通用值方法已共享，字段/压行不计机制迁移 |
| [package_product_worker_windows_supervisor_journal.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_supervisor_journal.py) | 50 | `d97db7b700f4` | [worker.history._windows_product_journals](../../../../src/loushang/harness/worker/history/_windows_product_journals.py) | Windows Supervisor Journal 原名义类、历史访问构造和错误 Profile | 保留本行具体边界；实际机制按组件复核，不据静态零引用删除公开/历史入口 |
| `package_product_worker_windows_unlaunched_stage_retirement.py`（已删除） | 93 | `64745d6acd3b` | [package_product._windows_worker_retirement](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py) | 原 Product 退休配置已与 complete 一并绑定至同一组 Harness 退休命令 | 旧模块与历史根路径已退出；审批、离线重试和收据继续由原组件处理。 |

## 接下来按完整职责评估

1. 普通启动与 operator query 的领域选择、Provider 关联及装配：先找能直接复用的已有装配 owner，不把196行启动函数整体视为中性机制。Coding 的 query-only 与作用域/批准政策必须明确留边缘。
2. 历史访问与 Journal 接线：两种历史访问已归原 Package Product，Coding 私有别名已退出；继续合并必要构造接线，不重计已共享内核。
3. 剩余只读入口和惰性配置：Windows intent 的 guard 已归原 owner；path、历史保留的25项惰性绑定等继续核对真实故障口、限额与构造时点；拒绝以提取薄转发替代完整机制主线。

这些是待评估的责任接缝，不是可迁移行数预算。2,267行目标缺口尚未解决；如后续证明兼容边界阻碍规模要求，须另给具体证据与替代方案，不能用本清单擅自降低验收标准。C01 启动/插件装配保持 C07 后的优先项，LSP 领域职责后置，不在本清单中切换 Goal。

## 本轮 main 基线与剩余执行体（2026-12-02）

以本轮固定的 main `5d88cb405` 为基线，按上表 112 个旧模块逐一定位，至 `ae30ac59c`，108 个 Coding 实体文件从 7,482 行降到 7,473 行。9 行净减量全部来自 `product_worker_resume.py`。另四个旧模块已由 [模块别名表](../../../../src/loushang/coding/_compat/root_names.py) 将历史根路径和组件路径指向同一 Harness 模块，分别是 history segments、V2 names、Windows base files 和 Windows provisioning journal。别名表自身的行仍计入 Coding。上表原源码切点、相邻适配成本和原生平台验收各自沿用原口径。

对这 108 个实体的函数体做 AST 初筛，去掉首条文档字符串后，选取有多个顶层语句，或单条顶层 if、try、for、while、with、async with 的函数。38 个文件命中 57 个函数，函数完整定义合计 629 物理行（含签名和文档）。单表达式可以调用真实执行体，以下按实际调用确定职责。

| 旧链入口 | 当前执行位置 | 产品仍持有的部分 |
| --- | --- | --- |
| [操作员 Worker 查询](../../../../src/loushang/coding/package/product_worker_session_composition.py) | [Session 单次查询](../../../../src/loushang/harness/session/_worker_operator_query.py) 在同一调用中签发收据、启动、查询、核对 witness，并在退出路径释放 Session、Supervisor、gate、profile、host 和 Product runtime | POSIX 准入、symbol 契约、错误码、时限和选用的 facet |
| [历史保留审阅](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | 入口将已绑定的 history owners 交给 PackageProduct 的历史审阅；45 行的 `_history_proof_bindings` 组装实际 journal、snapshot、checkpoint、native custody 和结果类型 | 固定产品身份、错误类型、审阅记录及原入口 |
| [已登记 orphan 恢复](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) 和 [Windows 崩溃恢复](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | POSIX 复用 RecoveryBindings；Windows 将同一 attempt 转交 WindowsProductWorkerCrashRecovery，沿现有 cleanup、lease、native 和 stage owners 恢复 | 34 行和 25 行的绑定函数保留产品类型、域与入口诊断 |

本轮在 Linux 运行原有 canary、Supervisor 分段、V2 历史读取与退休、普通 Worker CLI 和 P4 turn 定向回归，49 passed、29 skipped。实际执行了跨进程修复空 pre-marker stage。28 个 Windows AMD64 canary 用例和 1 个需要 host runtime 的原生操作员查询被跳过，原生证据仍待单列取得。上述链路已接管的代码不重复计入本轮迁移；后续优先核对普通与恢复 Session 的生产装配。

## 当前生产入口与剩余源码规模（2026-12-05）

计量切点为 `785f7c270`。职责、失败路径与存量契约复核沿用本地方法
`0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`。此次重算 Git 跟踪的
Python 物理行。函数体列为语句源位置的并集，去掉函数首条文档字符串。导入与
函数体的合计按并集计算，两列的重叠另计。行数用于比较下一批工作的规模。

| 组件 | 文件 | 物理行 | 函数体语句跨度 | 导入跨度 | 两者重叠 | 两者以外 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Package | 168 | 12,611 | 973 | 3,421 | 72 | 8,289 |
| Composition | 20 | 4,542 | 1,438 | 941 | 18 | 2,181 |
| Hosted | 48 | 4,283 | 1,083 | 1,035 | 52 | 2,217 |
| CLI | 27 | 2,714 | 909 | 782 | 65 | 1,088 |
| Adapters | 25 | 1,967 | 494 | 448 | 18 | 1,043 |
| Session | 5 | 1,829 | 626 | 411 | 8 | 800 |
| Plugin Manager | 16 | 1,609 | 287 | 397 | 7 | 932 |
| Coding 目录合计 | 439 | 39,071 | 7,880 | 9,539 | 296 | 21,948 |

Package 的 Windows Worker 文件有 42 个、2,784 物理行、159 行函数体跨度。
其余 Worker 文件有 52 个、3,600 物理行、286 行函数体跨度，包括历史访问、
装配输入和工具身份三个私有模块。两族合计 445 行函数体跨度和 180 个顶层类。
下一批应按生产链路连同剩余声明和兼容入口一起估价。

| 生产链路 | 当前持有执行状态及失败恢复的组件 | Coding 仍提供的输入 |
| --- | --- | --- |
| [普通或恢复 Session 选择 Worker](../../../../src/loushang/coding/package/product_worker_session_composition.py) | [Harness Session 装配](../../../../src/loushang/harness/session/product_composition_assembly.py) 关联 Product、Transcript 和 Provider。异步准备交接到现有 Worker Host，退出时由同一组所有者释放 | Product 准入、候选平台、时限、类型和 Profile |
| [操作员单次 Worker 查询](../../../../src/loushang/coding/package/product_worker_session_composition.py) | [Harness Session 查询](../../../../src/loushang/harness/session/_worker_operator_query.py) 持有收据、启动、查询和失败结清作用域 | symbol 规则、facet、错误和时限 |
| [POSIX 已登记 orphan](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) 与 [Windows 崩溃恢复](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | [Harness POSIX 恢复](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) 与 [Harness Windows 恢复](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py) 读回相同 attempt 并结清原资源 | 产品记录、账本选择、错误码以及公开入口 |

历史切点验证过两个私有 Coding 名称的 pickle 查找。`e976666fb` 已退出这两处私有
别名及其模块路由。生产历史读写和后续验证直接使用
[Harness Package Product](../../../../src/loushang/harness/package_product/_worker_history_access.py)
的原访问类型。

把所有导入和函数体跨度都从目录计量中扣除的假设仍留下 21,948 行。加上目录外
545 行，结果为 22,493 行，距 15,000 尚差 7,493 行。这个试算只限定纯函数体与
导入调整能改变的规模，两者以外仍有可复用的声明，也有必须保留的产品和兼容代码。
Package 的总大小本身小于当前全局差额 24,616 行，因此后续收敛同时需要核对
Composition、Hosted、CLI 和公开声明。当前目标、完整 P1–P4 验收和原生平台
证据仍按原口径保留。

## 普通 Worker 的当前链路与查询契约

在 `0c41477e5` 复核普通和恢复 Session 的 Worker 路径。公开会话入口把选用的
插件交给 Harness Session。Session 借用 Package Product 的收据签发能力，读取
原 Transcript 启动记录并复核选用的清单，在图准备阶段才启动原生 Worker。
Worker Provider 保管尝试释放，恢复时通过原 C5 owner 复核同一冻结父义务。
操作员查询在 Harness Session 的单次调用作用域内执行并释放。
[Session 装配](../../../../src/loushang/harness/session/product_composition_assembly.py)
[原生准备](../../../../src/loushang/harness/worker/_ordinary_prepare.py)
[Provider 保管](../../../../src/loushang/harness/session/_worker_provider.py)

原来由 Coding 同时提供 symbol 文法并执行类型和全串匹配。现在由现有
Worker 查询契约执行检查。Coding 持有原文法与公开函数，Session 查询、操作员
查询和回合工具使用同一合约。26 组输入的返回值、返回对象、异常类型及文案
与父提交一致，公开函数签名一致。前后相同的 16 项 Linux 用例均通过，
覆盖 Package 事务、回合工具、未落盘 Session 拒绝、原效果所有者匹配与
恢复重放。Ruff 和两文件定向 mypy 通过。此次采用非宿主回归，独立原生
Linux 证据仍记在 `e5c023330`，Windows 原生尚未验证。
[Worker 查询契约](../../../../src/loushang/harness/worker/facet_owner.py)

按上一节同一计量方式复算 94 个文件。函数体包含领域转换、共享调用和
兼容转发，其总数是审查范围。其余行包括类和字段、Profile、公开函数签名、
文档与布局。

| Package Worker 范围 | 文件 | 物理行 | 函数体 | 导入 | 重叠 | 两者以外 | 顶层类 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `product_worker_windows_*` | 42 | 2,517 | 118 | 720 | 22 | 1,701 | 70 |
| 其他 Worker 与三个相邻私有模块 | 52 | 3,473 | 270 | 979 | 37 | 2,261 | 110 |
| 合计 | 94 | 5,990 | 388 | 1,699 | 59 | 3,962 | 180 |

本批 Coding 净减 2 行，Harness 净增 6 行，系统生产 Python 净增 4 行，
无新增兼容入口。Coding 归属 38,083 行，其中目录内 37,562 行、目录外
521 行。较固定基线少 21,384 行，较本地 `main` 少 1,308 行，
距目标还差 23,083 行。P1 原生与整体验收保持开放。

## 当前主线的 P1 原生验收

以 `f58b83e96` 为源码切点。普通 CLI 与 SDK 由 Harness Session 的
`construct_ordinary_agent_session` 核对 Writer，取得或借用 Package 工厂，
并在交付前保管该工厂。Hosted 由 AppHost `HostedCandidateConstruction`
持有外层候选交付与清理，使用同一 Session 构造器。
Coding 保留 Worker 的明确选用、产品 Profile、错误与精确收据类型。
[Session 构造与工厂保管](../../../../src/loushang/harness/session/bootstrap_services.py)
[Hosted 候选交付](../../../../src/loushang/apphost/integrations/_canonical_transcript_catalog.py)

| 生产阶段 | 执行所有者 | 现有验收路线及证据范围 |
| --- | --- | --- |
| 已安装 Wheel 选用、启动和查询 | Harness Package Product 复核当前收据，Harness Session 准备并发布 Provider | Linux 的公开直接会话和 Hosted 首次会话实跑；Windows 对应 `direct` 和 `recovery_direct`。 |
| 停用、更新、停止和释放 | Package Product 保持选中版本的围栏；Session 与 Worker 接管释放和结清 | Linux 的独立停用与更新用例；Windows 的 `recovery_hosted`、`lifecycle` 和 `windows-worker-gc-normal`。 |
| 崩溃、重开与历史回放 | Package Product 处理原尝试的重开、回执及结清；Worker History 读回原记录 | Linux 验证同次和前次启动的崩溃恢复，以及两种 V2 历史状态；Windows 的 `recovery_direct`、`recovery_hosted` 和 `windows-worker-gc-crash`。 |

Linux 的 [JUnit 报告](https://github.com/zhnt/loushang/actions/runs/49001439660/artifacts/16628960314)
在 `28330357c` 上记录 49 项通过、0 项跳过，包含上表 Linux 路线。
至 `f58b83e96`，Session 构造与 Package 启动绑定已更新，故该报告仍记在原源码切点。
Windows 的 [定向报告](https://github.com/zhnt/loushang/actions/runs/49032598755/artifacts/16641099541)
记录 39 项通过与 10 项跳过。直接选用、Hosted 首次会话、停用围栏和两条公开
崩溃重开均在跳过项中。完整原生路线仍待验证。
现有 Quality 手动运行仍应用暂停表，现有 Windows 原生命令、分组与报告验证见
[Session 用例选择器](../../../../scripts/ci/windows_worker_session_cases.py)
和 [Windows 工作流](../../../../.github/workflows/windows-shell-compatibility.yml)。

### Linux 公开会话候选复验

候选 `682f613cd` 使用现有 Linux Worker 原生用例，停用围栏、更新围栏和
Hosted 首次会话各通过一项。公开会话已通过切换后的符号查询，随后在独立崩溃
子进程触发原 90 秒时限。该子进程输出 `session-created`，尚未输出
`runtime-prepared`。这一项未证明崩溃后的结清。原用例和时限均沿用既有路线。
主线 `3558b9d6b` 的同用例对照通过，包含同次和前次启动的崩溃结清。
候选与主线使用相同的用例及崩溃探针源码。候选 `e3406088c` 单项复测
按原时限通过，涵盖切换后的符号查询、同次及前次启动的崩溃结清、历史与
Package GC 校验。保留 `682f613cd` 的首次超时记录。该复测是 Linux
公开会话证据，Windows 原生与实际注册后重启证据仍待单独验收。

## Linux Worker 历史发布、保留和回收

Package GC CLI 的 Linux 路径、保留审查、检查点发布与回滚、V2 封存与切换，
共用 Harness Package 生效时的同一组历史绑定。Harness 恢复组件用同一绑定
复核实际 Worker 的 C5 清理证据。保留历史的旧 Coding SDK 模块继续导出原
名义记录与操作。备份引用以现有围栏内的备份拓扑为准。

[Linux Worker 历史绑定](../../../../src/loushang/harness/package_product/_linux_worker_history.py)
[Linux Worker 清理证据](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)

## Windows Worker 历史来源、回收证明和持久基底

Windows Package GC CLI、阶段退役和恢复读取共用 Harness Package 的历史
清单与退役证明。检查点和持久基底从同一个来源读取组件取得证据，并用
原备份拓扑复核引用。正常启动和 C5 恢复继续使用原 Coding 收据和清理证据类型。
旧记录和 SDK 调用通过原模块路径可用。

[Windows 退役与历史绑定](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py)
[Windows 历史检查点](../../../../src/loushang/harness/package_product/_coding_windows_worker_checkpoint.py)
