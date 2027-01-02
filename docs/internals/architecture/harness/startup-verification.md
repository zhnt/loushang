# 11C2 · Session 启动解耦验证

- Authority: descriptive — local verification
- Design status: not-applicable
- Implementation status: local
- Owner: Harness Session

[已接受设计](startup-design.md) · [独立评审](startup-review.md) · [当前职责](current-owner-map.md#session-assembly-shape)

## 启动边界

2026-12-30，Linux。用 [11C1 同一分析命令和口径](assembly-verification.md#依赖方向)对照 bdb9394f7 与实现 fa2f04360。两次均取得完整模块边，剔除惰性导出并对有向模块对去重。

| Harness 指标 | 11C1 | 11C2 |
| --- | ---: | ---: |
| bootstrap_construction.py 物理行 | 4072 | 2794 |
| 模块数 | 1248 | 1256 |
| 直接导入边 | 6000 | 6049 |
| 直接及延迟导入边 | 6258 | 6309 |
| 跨一级边 / 一级循环组 | 227 / 0 | 227 / 0 |
| 运行时多模块循环组 / 涉及模块 | 19 / 84 | 18 / 81 |
| 运行时不同模块间的互达有序对 | 604 | 598 |
| 含类型引用的循环组 / 涉及模块 | 25 / 127 | 25 / 124 |

直接导入无环。计入延迟边，移除 13 条、增加 64 条，三模块启动环退出，无新增互达对。只有 bootstrap_construction 在 Harness 内运行时导入 product_composition_assembly。workspace 在收到非空请求时才从贡献声明处取得同一请求类。运行期恢复与已安装插件连续性两组原有循环保留。

从 _startup 各模块遍历传递依赖，即使计入类型边也到不了 bootstrap_construction。含类型引用的互达有序对从 1568 降到 1400，其中 52 对涉及新位置 publication。它为 agent_product 和 tool_owner_binding 提供原准备类型，同时保留 Worker、装配及回执的原泛型约束。这些类型边没有产生运行时循环。

对比构造文件和新子包的顶层定义，134 个原定义均能对应，新增一个交互准入结果类型。130 个原定义的语法树相同。差异集中在 PackageStartupProfile、CatalogCapabilityStartup、LegacyCatalogPreparation 与 SessionStartupCustody。Coding 适配器负责读取布局、准备私有根和绑定兼容写入者。

## 行为与兼容

- 在隔离目录中离线构建 Wheel，校验归档、解包后优先从解包目录导入。核对 30 个原名称与新位置的对象身份，检查 Coding 接线、主机标识与原锁。8 线程对同一管理器经新旧导入交替调用 64 次，仅得到一个 owner id。未提前加载交互恢复与私有安装实现。
- 8 项本地分支探针使用真实 PackageStartupProfile.select，替换存储观察及组合读取。覆盖 pending、可选修订、无实例、已有围栏、显式选择、非交互、临时会话和指定物化器。核对布局解析与恢复尝试次数、原始工具参数未变、pending 只抑制本次工具，以及兼容写入者仍绑定但不协调。
- 迁移原目录拦截及声明检查到具体定义。原 PLC9 清单遗漏了 11C1 的 PreparedAgentSessionOptions 类型导入。用相同 AST 扫描器独立核对 bdb9394f7，实际为 143 行、162 次。11C2 将两个泛型上界集中到 inputs，另有一处类型导入。当前[精确清单](plugin/plugin-lifecycle-plc9-inventory.md#plc9b0-exact-entrypoint-and-owner-inventory)共 144 行、163 次。原受准入限制的工作区方法仍是同一个后端构造点。未新增构造、发布或写入权限。

## 发现、解析和索引

以 [能力选择样本](../../../../scripts/arch/programming_selection.py)为起点，在工作树外使用本地探针。关闭两种可选能力，用隔离持久目录创建会话，写入一条用户历史，关闭后由新 runtime 按原文件重开。两次均列工具、实际读 sample.txt、再列举及读取，核对字节与会话文件，禁止进程启动。分别统计创建、重开和各自重复读取，关闭不计入。用 Python 调用观察记录解析、发现、清单、索引及 Catalog 相关函数，审计 listdir 与 scandir。附加网络、模型和语言服务均未使用。

| 代表性调用 | 创建 | 重开 | 每组重复读取 |
| --- | ---: | ---: | ---: |
| PackageRecursiveClosureOwner._parse_requirements | 3 | 0 | 0 |
| PackagePosixEpochSnapshotOwner._verify_and_index | 1 | 0 | 0 |
| decode_contribution_index | 8 | 8 | 0 |
| discover_skill_roots | 1 | 1 | 0 |
| _discover_external_package_resources | 1 | 1 | 0 |
| compose_resource_catalog | 4 | 4 | 0 |

首次审计时，探针目录与进行中的检查共享输出位置，该目录在候选版多列举两次。把探针放在单独的稳定目录，记录列举调用方，串行复测两棵工作树。178 条按阶段、模块和函数归组的计数及 31 条按阶段、操作、调用方和归一化位置分组的扫描记录全部一致。路径按测试根、工作树和动态标识归一，文件描述符按调用方聚合，不能反推每个描述符对应的物理目录。

另将原能力选择探针的 none、arch、lsp、both 分别在全新解释器执行。各组启动组合 4 次，读文件再列工具增加 0 次，禁用实现导入尝试与进程启动均为 0。索引解码、已有快照验证与新建索引是不同操作。该样本不能证明所有部署下均无重复计算，也不用于判断耗时改善。

## 本地检查

仓库内聚焦非联网用例去重后 342 项通过，包含下列分批复测。工作树外的分支及计数探针另计。

- 启动、会话运行期、插件生命周期、托管输出、SDK 和构造移交首轮 313 项中 290 通过，23 项分别复验。三个跨目录查询用例的父目录在本机默认权限下允许组写入，分叉场景的工程继承了测试目录上层的 AGENTS.md。四项均在 11C1 复现，显式创建私有父目录、隔离样本工程后按原断言通过。测试运行目录及产品的路径校验保持不变。
- 两个跨进程租约用例等待子进程握手超时，在其他检查结束后以原 20 秒限制独立运行通过。17 个移交探针使用了 63c97422e 已删除的 Coding 别名，改从原 Session 清理模块读同一个错误的托管对象后全部通过。保留原异常、原生租约、重试、重复错误与取消断言。

- 18 个架构检查及包能力清单检查通过。首次运行中旧清单路径断言失败，更新实际归属后复跑通过。另 6 个用例覆盖旧准入修复、异常后作用域复原、延迟 LSP 回滚和 Hosted 入口拒绝。
- 变更文件 Ruff、14 个生产模块 mypy（--follow-imports=silent）、全项目包依赖图与轻量文档校验通过。make check-ai 另计 951 通过、7 排除，原覆盖率检查通过。未调整工作流、路由和检查范围。

## 范围和回退

未执行完整 PR 计划、远端 CI、其他平台、真实模型、真实语言服务器或平台 Worker 启动。内部启动描述值要求显式传入产品操作，旧工作区、对外命令和历史格式未变。lmux 冷态命令发布仍由后续目标核对。

若有回归，停止新启动，沿原实例结算在途注册、审批、租约及写入，再整体撤回实现及清单定位，复验原入口、原记录与禁用路径。无需数据迁移，禁止用旧副本覆盖已提交事实。
