# 11E1 · PackageProduct 现状与依赖证据

- Authority: descriptive — [11E1 设计](package-product-design.md)的基线
- Design status: not-applicable
- Implementation status: not-applicable
- Owner: Harness PackageProduct

## 范围与复算

2026-12-31，11D 合并提交 `fb398d31f9613be091409b0d7535f27f59c6a465`。从仓库根运行以下命令，结果写到仓库外。一次生成全仓图，再按模块过滤，保留其他包到本包的边。

```sh
python scripts/arch/analyze_import_graph.py src/loushang --package-prefix loushang \
  --granularity module --imports all --query edges --limit 200000 > /tmp/package-product-edges.json
```

图含 2,191 个模块和 11,689 条分类结果，无截断。取 `loushang.harness.package_product` 及其子模块，`__init__.py` 对应所在包。运行时口径为 eager 与 deferred 的有向模块对去重，不含 lazy_export 与 typing。取强连通分量，忽略单点。图只能说明静态可达，不能证明已加载或已授权。按每个 .py 文件的物理行数计空行与注释。根目录 122 文件、50,403 行，唯一子包 release_trust 有 4 文件、291 行。全包 **126 文件、50,694 行**。

| 导入范围 | 包内边 | 外部入边 | 外部出边 | 包内非平凡强连通分量 |
| --- | ---: | ---: | ---: | ---: |
| 直接 | 446 | 83 | 770 | 0 |
| 直接与函数内 | 480 | 136 | 787 | 5 组，25 个模块 |
| 再加类型检查 | 502 | 174 | 805 | 6 组，32 个模块 |

在 55 个外部调用模块中，按来源统计入边，Harness CLI 62、Session 47、Coding 22、Resource Catalog 4、AppHost 1。后者为 _canonical_transcript_catalog 到 product_runtime。session_control 对 _HostedResumeWorkspace 是类型引用。出边指向 213 个外部模块，主要是 Resources 310、Worker 216、Plugin Management 148、sdk_surface 47。没有运行时回引 Coding 产品包。计入类型边后，第一组扩至 10 模块，另出现 product_runtime 与 product_local_wheel_runtime 一组。

## 文件归属与工作负荷

按下表互斥的文件名规则分组。省略 .py，花括号表示枚举。入度和出度取全仓跨越该组边界的有向模块对数，含同一包内其他组，不能相加当作包级度数。此表按主责归档混合文件，迁移按具体操作拆分。

| 当前主责 | 模块匹配 | 文件 | 行 | 入 / 出 |
| --- | --- | ---: | ---: | ---: |
| 入口 | `__init__`、`composition`、`layout` | 3 | 73 | 11 / 7 |
| 应用 | `_application_runtime`、`_plugin_bootstrap`、`_selected_plugin_revisions`、`_coding_{package_layout,product_state,plugin_enablement}` | 6 | 5,050 | 84 / 85 |
| 来源 | `_local_source_catalog`、`_coding_{source_snapshot,wheel_sources}` | 3 | 2,348 | 12 / 42 |
| 发布信任 | `release_trust 全部` | 4 | 291 | 32 / 4 |
| 旧状态 | `_legacy_*`、`_coding_legacy_*` | 27 | 9,495 | 30 / 112 |
| 候选 | `product_worker_candidate`、`product_worker_wheel_admission` | 2 | 965 | 8 / 27 |
| 执行 | `product_runtime`、`product_local_wheel_{runtime,inventory}` | 3 | 4,582 | 82 / 79 |
| Worker | `名含 worker，扣除上列候选` | 41 | 17,316 | 16 / 354 |
| 接续 | `_recovery`、`product_rebind_*`、`product_{pinned,staging}_adoption` | 8 | 4,101 | 8 / 57 |
| 回收 | `product_gc_executor`、`product_root_gc_runtime` | 2 | 1,632 | 2 / 30 |
| 私有数据与备份 | `名含 private_ 或 backup` | 27 | 4,841 | 18 / 157 |

单模块中，product_local_wheel_runtime 有 56 入、70 出，承载平台会话、安装和离线守卫。_coding_package_layout 有 45 入、4 出，承担部署路径身份。_legacy_local_migration 有 8 入、30 出，共 3,027 行。_worker_product_authority 有 12 入、43 出，共 2,742 行。前两者的入度都高，布局身份应优先保留，持有运行期权限的调用面应优先收窄。

76 个 _coding_* 文件共 7,195 行。按字面检索调用 `_restore_identity(` 的文件共 47 个，其中 42 个有该前缀，另有 _application_runtime、_backup_topology、product_local_wheel_runtime、_linux_worker_history 和 _linux_worker_recovery。该检索仅供定位。_coding_legacy_records 还使用 compatibility_record，_worker_product_authority 会设置动态类的 __module__ 和 __qualname__。后续逐符号核对名义类型、旧导入、异常和序列化身份。

## 五组运行时循环

下表列出组内边数及用于验证方向的候选调整。短名相对 package_product。每条箭头表示现有导入，保留延迟选择和校验时点。

| 组 | 模块 / 边 | 可复查的导入 |
| --- | ---: | --- |
| 来源与启动 | 5 / 8 | _local_source_catalog → _legacy_local_migration 取 verify_accepted_legacy_wheel。product_worker_candidate → _plugin_bootstrap 取 route_project_package，经 _application_runtime 的候选读取闭环 |
| Windows 安装根 | 4 / 6 | _coding_private_installation → _coding_windows_private_deletion_journal 取删除事务类型，经确认、目标和根身份闭环 |
| Windows 备份 | 3 / 4 | _coding_windows_private_archive → _coding_windows_private_expiry_journal 读历史，涉及 restore_journal |
| Windows 历史 | 2 / 2 | _coding_windows_worker_persisted_bases → _coding_windows_worker_history_cutover_record 取解码器 |
| Worker 跨平台 | 11 / 29 | _worker_product_authority → _coding_windows_worker_{launch_intent,recovery_inventory,retirement} 及 _posix_worker_journals；_linux_worker_history → _posix_worker_journals。其余节点为 _linux_worker_recovery、_windows_worker_{history,recovery,retirement}、_worker_windows_attempt |

在同一张图上依次扣除表中列出的 2、3、5 条边，五组依次剩 4、1、0 组。其中仅去掉 Worker 的四条装配回引仍有 Linux 三模块环。此推演未加入替代接线，不能作为实施结果。实际迁移必须把新组件、原导入锚点、函数内导入及类型边一起复算。另见 [11D](resource-binding-verification.md) 的两组 Resources 内部循环，独立计量。
