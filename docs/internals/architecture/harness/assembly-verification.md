# 11C1 · Session 装配解耦验证

- Authority: descriptive — local verification
- Design status: not-applicable
- Implementation status: local
- Owner: Harness Session

[已接受设计](assembly-design.md) · [三轮独立评审](assembly-review.md) · [当前职责](current-owner-map.md#session-assembly-shape)

## 依赖方向

2026-12-30，Linux，基线 `634e3f06c`，实现 `32093d635`。用[仓库分析器](../../../../scripts/arch/analyze_import_graph.py)分别读两棵源代码树。以下为 Harness 内部去重的有向模块对，排除纯类型和惰性导出，一级边按[11A 口径](overall-roadmap.md#baseline)统计。两次输出均未截断。

```sh
.venv/bin/python scripts/arch/analyze_import_graph.py src/loushang/harness \
  --package-prefix loushang.harness --granularity module --imports all --query edges --limit 200000
```

| 项目 | 11B | 11C1 |
| --- | ---: | ---: |
| product_composition_assembly.py 物理行 | 2,495 | 999 |
| 五个子模块内延迟导入装配入口的位置 | 22 | 0 |
| Harness 内运行时直接引用装配入口的模块 | 7 | 1 |
| 模块数 | 1,244 | 1,248 |
| 直接导入边 | 5,962 | 6,000 |
| 直接与延迟导入边合计 | 6,227 | 6,258 |
| 跨一级边 / 循环组 | 227 / 0 | 227 / 0 |
| 模块级多节点强连通分量 / 参与模块 | 18 / 93 | 19 / 84 |

直接导入无环。计入延迟导入后，只有 bootstrap_construction 在 Harness 内运行时调用装配入口。原 18 模块强连通分量拆开，装配入口、五个下层模块和三个 Worker 模块退出。其余九个模块分别留在下述两组。按每组中两两互达的不同模块计有序对，全包从 874 降到 604，新增 0 对。因此组数增加与循环范围缩小可以同时成立。

- 六模块涉及 _resume_continuation、agent_adapter、agent_product、agent_product_runtime、session_graph_lifecycle 和 session_runtime_inspection。
- 三模块涉及 bootstrap_construction、plugin_lifecycle._coding_admission 和 plugin_lifecycle._coding_lifecycle。
- Session 另有一组原有的连续性与已安装插件互引。以上均未通过调整延迟加载时点消除。若加入纯类型边，整个 Harness 仍为 25 组、127 个模块。五个组件和 _worker_provider 没有对入口的类型回引。静态图不说明动态调用频率。

## 行为与兼容

- 构造与装配共享同一选项定义。新解释器对照仅新增契约包或直接拆出的模块。禁写字节码下对导入做审计，未观察到写打开、创建目录、文件锁或启动进程。
- 从候选树用本机离线构建依赖生成 Wheel。校验压缩包并解包至独立目录，以该目录优先导入，核对来源。验证旧选项、贡献、Provider、基础编译和工作区类型或操作指向新定义的同一对象。错误选项先于访问无效插件被拒绝。Worker 控制器可独立导入，加载函数模块不会提前装入显式查询。实际 Coding 接线持有原 POSIX、Windows 回执类型，显式查询与回合工具使用原实现。
- [旧审批探针](../../../../tests/coding/probe_product_approval_closure_compatibility.py)改在实际 Provider 实现和已捕获的父记录策略注入测试替身。[声明探针](../../../../tests/coding/probe_selected_contribution_projection.py)仅在异常类型与旧模块别名完全相同的情况下使用历史限定名。两份冻结样本未修改。
- 首轮 202 项中 5 项失败。在 11B 独立复跑相同五项，三个历史样本和一项目录导入清单同样失败。当前版本新增一处选项声明迁移后的导入清单偏差。按现有公开 Catalog 转接、资源捕获、输入声明和准入逻辑的真实位置重定位原检查，保留精确集合约束。没有新增测试路由或修改工作流。
- 第二批 184 项通过，包含全部 56 项审批、31 项声明投影和上述两个目录测试。与首批按用例去重，共 297 项通过。覆盖实际工具、目录单次最终化与编译、旧工作区和 Transcript 重开、恢复计划、注册代次、失败移交、取消及清理。
- [能力选择探针](../../../../scripts/arch/programming_selection.py)按 [11B 同一方式](consumer-verification.md)分别在新解释器运行 none、arch、lsp、both，四例均通过。各组启动时记录 4 次资源目录组合，真实读取及再列举增加 0 次，未尝试导入禁用实现或发起 ProcessHost 启动。该数据不能用来计算所有索引、解析或目录扫描次数。
- 另选 7 个原架构用例。5 项首次通过，2 项报告控制器直接导入 Worker 类型。将回调类型留在已有 Agent 会话端后，这两项按原断言通过。加上四组能力选择，聚焦回归去重合计 308 项通过。
- 改动文件 Ruff、15 个生产模块的 mypy（--follow-imports=silent）、全项目包依赖图校验通过。迁移时为资源体及已发布装配对象分别保留原泛型上界。make check-ai 另计 951 项通过、7 项排除，原覆盖率检查通过。

## 适用范围与回退

未执行全量 PR 计划、远端 CI、非 Linux 平台、真实模型、真实语言服务器或真实平台 Worker 启动。离线测试只证明已有选择、审批、绑定、拒绝和清理路径。没有改动 11B 所记录的安装版 lmux 冷态命令发布行为。内部准备对象要求显式提供加载函数，原私有 bind_coding_ordinary 调用合入 Coding 接线点。外部产品命令、历史数据和工作区协议不变。

异常时停止新装配，先由原实例结算未完成的注册、审批和 Writer，再整体回退实现提交 `32093d635` 及其中的配套检查位置。重新验证 11B 路径、旧工作区和原回执，禁止重放已提交请求或用旧副本覆盖现有记录。无需数据回写。
