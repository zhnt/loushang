# 11E2–5 · PackageProduct 本地验收

- Authority: descriptive — local verification
- Design status: not-applicable
- Implementation status: local
- Owner: Harness PackageProduct

2026-12-31，Linux。[11E1](package-product-design.md) 与[分阶段设计](package-product-detail.md)经[独立评审并接受](package-product-detail-review.md)后实施。基线 `447ed7e5d` 的产品代码与 `fb398d31f` 相同。现行入口见[责任图](current-owner-map.md#packageproduct-and-plugin-management-boundary)。本地阶段记录不表示已合入主线或已在其他平台验收。

## 职责和依赖

| 版本 | 根文件 / 行 | 全包文件 / 行 | 变化 |
| --- | ---: | ---: | --- |
| [11E1 基线](package-product-inventory.md) | 122 / 50,403 | 126 / 50,694 | 根目录承担来源读取、装配和恢复 |
| 11E2 `331e18fd8` | 122 / 49,591 | 136 / 50,917 | 批准来源与实时来源比较、设置投影、选定清单及字节读取、显式候选检查和项目意图路由分离 |
| 11E3 `fe3da0fff` | 122 / 49,368 | 143 / 51,129 | 私有历史、归档 IO、平台证明与 Worker 双端装配分离 |
| 11E4 `929ee094f` | 122 / 44,743 | 154 / 51,467 | 恢复分为三类读者、预检、决策，GC 分为离线锁、执行、投影、装配 |
| 11E5 `7d964e7b1` | 122 / 44,744 | 155 / 51,480 | 将旧设置范围、选择类型与内嵌插件固定 ID 放在 migration.selection，保留原名 |

根目录减少 5,659 行，保留兼容和运行期入口。按 Python 物理行统计，全包净增 786 行，包含显式重导出、身份还原、只读契约、快照分组和独立模块的导入。仍有大量特定平台的操作和旧状态机实现留在根目录。后续按行为和调用方迁移，先确认原路径的读者、序列化及回滚需求，再考虑删除入口。

使用[原命令与计数范围](package-product-inventory.md#范围与复算)，从同一份全仓结果按模块归组。2,220 个节点，11,784 条分类记录，未截断。一级包图按 Harness 内模块的首段归并并排除自环。直接、运行时、含类型依次是 221、227、229 条边，三者的边集均与基线相同且无环。PackageProduct 一级入度 3，出度 12。Harness 的模块级运行时边从 6,316 增至 6,410，运行时强连通分量从 15 组 71 个模块降至 10 组 46 个模块。计入类型后从 23 组 120 个模块降至 20 组 105 个模块。

| 包内范围 | 包内边 | 外部入 / 出 | 非平凡强连通分量 / 模块数 |
| --- | ---: | ---: | ---: |
| 直接 | 446 → 493 | 83 / 770 → 83 / 817 | 0 → 0 |
| 直接加函数内 | 480 → 527 | 136 / 787 → 136 / 834 | 5 / 25 → 0 / 0 |
| 再加类型检查 | 502 → 552 | 174 / 805 → 174 / 852 | 6 / 32 → 3 / 17 |

55 个外部调用模块，运行时出边指向 214 个外部模块。拆出独立组件后，共用依赖会在多个模块计边，尤其 sdk_surface 的出边从 47 增至 64。下表按组边界计运行时有向模块对，含组间引用。各组度数不可相加。

| 目录 | 文件 | 行 | 入 / 出 |
| --- | ---: | ---: | ---: |
| 根目录直属 | 122 | 44,744 | 134 / 762 |
| application | 2 | 140 | 1 / 6 |
| execution | 2 | 36 | 3 / 3 |
| gc | 5 | 1,761 | 6 / 44 |
| migration | 3 | 466 | 5 / 7 |
| private_data | 3 | 98 | 6 / 9 |
| recovery | 6 | 3,194 | 17 / 38 |
| release_trust | 4 | 291 | 32 / 4 |
| sources | 4 | 413 | 9 / 13 |
| worker | 4 | 337 | 5 / 30 |

### 五组循环的去向

1. 目录读取和迁移共用 sources.legacy。应用按需进入 sources.worker，安装与旧迁移借用 execution.project。启动层不再从变更入口取得候选事实。
2. Windows 安装根按需取得 private_data.deletion_records 的只读类型。与原交易共用 WindowsDeletionHistory 的解码、序列和关闭检查，安装根不再取得写事务。
3. 备份仍按需读取过期历史，恢复与过期改取 private_data.archive 的唯一 IO 实例。
4. 切换记录直接取 worker.windows_bases 的冻结值，装配仍延迟取得切换解码。
5. Linux 历史直接取 worker.posix_history 的两种日志。Coding 的产品会话接线调用 worker.preparation，原授权模块不再装配两平台。Coding 对 Harness 的私有导入清单减一项。

计入类型时，来源与旧工作区的证据和布局注解仍连通 9 个模块，Windows 尝试、历史、恢复清单与权限的精确类型连通 6 个模块，运行期绑定与本地 Wheel 会话所有者相互引用 2 个模块。保持原类型约束。本轮未改 Resources 两组内部循环。Windows 私有目录按需调用原生树，树依赖隔离操作，隔离再校验目录。另一组由闭包引用 Wheel、Wheel 调用树移交，树移交按需取得暂存及 Wheel 操作，暂存再依赖闭包、提交记录和事务固定。两组的目录权限、物理事务与销毁时机由 Resources 持有。

## 加载、读取与兼容

- 分别在两个干净解释器只导入 _coding_source_snapshot，统计 sys.modules 的 PackageProduct 子模块。原先 28 个，候选 4 个。候选仅涉及 _coding_source_snapshot、migration、migration.projection 与 migration.selection。单独提取类型别名时仍有 39 个，原因是引用内嵌 ID 时带入旧迁移记录。将固定值移至同一处后，不再加载 _legacy_runtime、_legacy_local_migration、_plugin_bootstrap 或运行期工厂。再导入旧入口，验证三个名称的对象身份一致。
- 基线与最终候选分别用新进程关闭 Arch、LSP，导入 Coding CLI 与 Hosted execution，创建会话、写一条消息、释放并重开。两轮各读取同一工作区文件两次。用调用跟踪记录解析、索引、发现和目录组装方法，以审计钩子记录 listdir、scandir 的调用者和归一化路径。仅将 verified_manifest 对应到移动前的实现模块，178 个调用计数组与 30 个目录扫描计数组逐项相同。
- 首次与重开阶段各见 1 次选定清单捕获、7 次 verified_manifest、8 次 PluginManifestParser.parse_file_set、8 次 decode_contribution_index 及 4 次 compose_resource_catalog。两个阶段的目录扫描分别为 165 和 443 次。后续两次工具读取均未追加目录组装，没有尝试导入禁用能力或经 ProcessHost 启动进程。这些数字覆盖探针选定的调用范围，仍有原有重复调用，无法据此推断整体加速。

- 对 21 个原模块中的顶层类、函数和 4 个动态 Worker 类型对照 305 条记录。模块名、限定名和类注解字段名一致。118 处具名绑定可经声明的原模块取回同一对象。两个函数的参数改为只读 Protocol，分别是 read_selected_worker_candidate 与 hold_offline_product_gc_guard。私有 _project_root_gc_status 改为消费本次历史及两个只读 tombstone 查询。内部 WorkerReceiptPreparation 已由唯一调用方改用新入口，旧的私有装配路径未保留。
- 独立进程双向反序列化共 7 组样本。含租约观察、配置来源、根回收执行器、冻结清单、已选修订句柄、动态 Windows Worker 回执所有者及 Windows 持久基线。核对同一进程内精确类型和值，双向样本序列化字节完全相同。另核对清理证据与实际回执所有者的关联。
- 三次受管运行复用同一工作区。11E1 首次切换，用 Coding CLI 安装并启用 v1 数据技能，候选更新至 v2，11E1 再开。各次检查 Desired 的实际选择，再激活会话并捕获已选清单，读取版本分别为 1、2、2。正常释放运行期与所有者。
- [手动 GC 探针](../../../../tests/harness/resources/packages/probe_product_gc_snapshot.py)覆盖零、单、多预留及开始前后。多预留仅在 guard 内遍历一次尝试记录，保持最新尝试和来自非活动预留的同结算冲突。另核对活动租约拒绝、正常退出复核和异常时的原锁释放顺序。

## 本地检查与限制

使用受管 pytest 入口及 `-m "not live" --skip-host-runtime`。各组存在交集，不相加。未扩展 PR 触发条件、测试路线或通过门槛。

- 来源与迁移、快照、固定版本、Worker 候选 144 通过，19 跳过，1 排除。
- Windows 根谱系、删除历史、持久基线、切换记录、启动与监督日志、Linux 历史证明和回执探针共 493 通过、62 项与历史固定样本不符。其中 Linux 证明 58 项，Windows 持久值 4 项。未修改期望输出。分别在基线和候选调用两组探针的 observe，前者沿用原 fingerprint，后者对排序 JSON 计算 SHA-256。291 个场景逐项相同，结果集合摘要 `2635efca5d2a55a91801286467768a01a1eca4e11b49cdffdb2935e802a4a256`。根谱系 86 项沿用原观测样本，故障注入指向只读类型。
- 事务激活、Rebind 证明、事务固定、PLC9B 故障、根 GC、已安装命令、Windows 备份过期和恢复、崩溃租约修复及检查点共 315 项通过。另有 73 项通过，含跨运行期接管的 43 个阶段和入口组合，覆盖已固定、部分暂存、已发布与接续中断，另查授权撤销、来源变化、旧选择重放和根交换拒绝。
- 9 个 GC 探针与 29 项架构检查共 38 项通过，含 11B 私有引用、PLC9C0、C5.0、清单解析位置与 Harness 一级边。提取旧设置常量后，原 PLC9 精确站点与旧工作区分类、Desired 证据共 22 项通过。再次验证来源快照、固定版本、配置、旧锁及策略重开共 18 项通过。
- 变更 Python 文件的 Ruff 检查通过。指定本工作树 src 作为类型搜索根，mypy 检查 PackageProduct、Windows 删除日志与 Coding 装配共 157 文件通过。仓库依赖图投影检查和轻量文档检查通过。
- 源码精确清单的路径调整触发现有 check-ai。基线与候选均为 949 通过、2 跳过、7 排除，整体覆盖率 89.64%，ai-runtime-core 为 6,850 / 7,670（89.31%），低于 90% 要求。保留原失败结果，未修改 AI 或覆盖率配置。

Windows 结果限于 Linux 上的受控平台端口、内存证据或文件样本。未运行原生 Windows、macOS、联网场景或完整交付计划。Hosted 覆盖入口导入及已有本地测试范围，未实测多客户端并发。保留两个基线问题用于后续独立排查。撤回时按[详细设计](package-product-detail.md)先结算在途操作，再逆序成组撤回，切勿回写过期快照。
