# 11H5 · 跨入口验收与性能实测

2027-01-01，Linux，Python 3.11，Node 24。以 [11H4](hosted-goal-lifecycle-verification.md) 的 `37af54941` 为产品基线。[验收设计](entry-acceptance-design.md) 和[装配内复用](entry-manifest-reuse-design.md) 分别完成[三视角评审](entry-acceptance-review.md)。范围为离线本地验证。

## 入口边界

| 入口 | 观测点与结论 |
| --- | --- |
| Embedded | [当前会话](../../../../tests/coding/test_current_session_goal.py)复用原配置、历史和传输，改变传输后拒绝。[同一业务结果](../../../../tests/coding/test_goal_entry_equivalence.py)对照有效及无效输入。进程内组件证据，不提供进程退出后托管保证。 |
| lmux | 本地构建 wheel，在隔离环境确认模块来自安装目录。以 [固定入口](../../../../tests/coding/_lmux_product_entry.py) 注入离线 Product，真实 PTY 创建并执行 gated 输入。退出客户端，换目录使用安装的 lmux attach，看到 running，释放后回到 idle。再次连接看到完整回复，producer_started、final_emitted、producer_settled 各一次。独立提交 /rename，退出重连后用原编号 /command-result 查到 ok、Recovered、persisted。服务实例与创建操作不变，新目录为空，最后只停止隔离服务。普通输入的单次生产来自固定模型证据，编号只证明 rename。没有 lmux 交互式 Goal 命令。 |
| GUI | [应用层](../../../../gui/src/App.tsx) 要求成员与相应能力。[Goal 组件](../../../../gui/src/InteractiveGoal.tsx) 仅 ready 允许创建。核对 [Web](../../../../gui/src/client/webLiveClient.ts)、[Native](../../../../gui/src/client/nativeLiveClient.ts) 及 [Rust](../../../../gui/app-client/src/app_client/attachment.rs) 的状态请求。组件回放覆盖失联回执、能力缺失、历史、工具回读和重连。无桌面显示，未做原生窗口验收。 |
| Managed | [执行寿命](../../../../tests/coding/probe_hosted_execution_lifetime.py)和[首次 Goal](../../../../tests/coding/probe_hosted_goal_first_use.py)使用真实本地产品装配和脚本模型。命令结束可仍 active。冷历史、评审与预算分别沿用 11H4 证据。 |

## 同一绑定与失效

[显式探针](../../../../tests/coding/probe_entry_cost.py) 每组按顺序读取目录、tools、plugins 和交互目标状态。比较返回值与模型调用次数。首次执行包括等待标题收尾。下表按各行合计，零表示覆盖的 Python 入口没有调用。

| 阶段 | 模型准备 / 图绑定 | 文件集解析 / 贡献索引 | 命令目录 | listdir / scandir | Popen |
| --- | ---: | ---: | ---: | ---: | ---: |
| 原始打开成员 | 0 / 0 | 8 / 8 | 0 | 66 / 90 | 6 |
| D1 打开成员（同一构建目录状态） | 0 / 0 | 1 / 1 | 0 | 66 / 90 | 6 |
| D2 打开成员（隔离构建） | 0 / 0 | 1 / 1 | 0 | 72 / 90 | 6 |
| 准备前 2 组 | 0 / 0 | 0 / 0 | 12 | 0 / 0 | 0 |
| 首次显式执行 | 1 / 1 | 0 / 0 | 0 | 0 / 0 | 0 |
| 热态 10 组 | 0 / 0 | 0 / 0 | 60 | 0 / 0 | 0 |
| 换控制代、拒绝旧地址 | 0 / 0 | 0 / 0 | 0 | 0 / 0 | 0 |
| 新地址 10 组 | 0 / 0 | 0 / 0 | 60 | 0 / 0 | 0 |

原始 8 次包括首次捕获和 7 次证据复核。现在仍复核 7 次。命令目录保留每组 6 次构造，用于各请求的当前命令判定。打开阶段观察到 4 次 Git 与 2 次 bwrap 启动请求。目录清单解析与 posix_spawn 系列在上述采样内未命中。Python 包装覆盖当前进程内调用及工作线程，不能推算原生调用、子进程内部、其他平台或真实模型消耗。贡献索引按构造后校验计，副本不重复解码，日志索引另有负责人。

同长度清单改写后旧描述符被拒，新解析取得新版本和不同指纹。十次复用描述符投影视图无解析。文件集重捕获、损坏输入、嵌套失败、跨线程和退出作用域另做对照。无共享授权和自动刷新。

用内置 coding_base 的五个文件按原逻辑路径组成相同的内存文件集，原解析器连续 8 次与单个作用域内取值 8 次结果相等。交替顺序各运行 40 组，process_time_ns 中位数分别为 9.26 和 4.82 毫秒。只衡量解析与复制。两次 Managed 采样中，打开从 4.54 秒到 5.32 秒，热读 10 组从 79 到 91 毫秒。整机共享负载，单样本不支持启动或读延时改善的结论。

## 装配和恢复的对照

- 上述 CPU 取样为 D1。最终 D2 再按相同方法测 40 组，原解析器和作用域复用的 CPU 中位数为 8.80 和 4.49 毫秒。D2 同步调用结束后释放全部根引用，最多保留 8 个根，每根限 1 MiB 原文件。热读不进入该作用域。用 [组合选择探针](../../../../tests/coding/probe_product_selection.py) 的 coding-architecture 正常恢复分支，临时跟踪 prepare_fenced_catalog 和 parse_file_set。D1 新建、恢复各有 6 个不同根但各解析 10 次。D2 新建和恢复各解析 6 次，其中 base 和 Arch 各 3 次。重捕获和独立根之间没有共享证据。
- 在源码树构建 wheel 会留下 src 目录的 egg-info。该次 SOURCES.txt 有 2,387 行。arch 正常恢复用例超过原 10 秒，线程采样集中在 _resolve_record_path。把这次构建生成的元数据移出源码后，原组合选择和 D1 成本用例全部通过（12 项）。D2 改用 git archive 隔离构建，打开成员 4.40 秒，热读 10 组 72.90 毫秒，重连后 79.33 毫秒。不同运行中的 listdir 计入 Python 导入，无法全部归因于插件。未调整分发来源检查。
- 两次安装入口均使用本地虚拟环境提供依赖。首轮尝试在工作区下的私有运行目录返回 lmux_unavailable，无服务记录。改用短路径独立临时目录后通过。未核实前一目录拒绝的具体原因。没有改动部署检查。

## 回归与例外

Python 回归使用仓库受管入口，保留非 live 与跳过主机运行时选择器。各批用例重叠，分别记录。

- 基线的兼容与 Embedded、旧端回归 146 项通过，1 项为上述恢复超时。补跑 pre-B 存储 22 项通过。旧设置、v4 锁、禁用选择、历史前缀、单一存储和切换拒绝均通过。
- D1 聚焦、外部数据、选中修订及统一插件架构 108 项通过。另有 [历史探针](../../../../tests/coding/probe_product_selected_revision_values.py) 的 wheel-arch 和 wheel-lsp 两项与冻结样本不同。分别在 11H4 和本工作树独立构建，Arch 字节 SHA-256 同为 `da03f48773ac8ffa17eee65879f8783136b1c3ca3b48b0419790d49a8576b299`，LSP 同为 `45cea1bb56cb1b0d6adc3f1c12f7f38eea9b92455479eb5e0a9232e2dea4748d`。与旧样本差异均限于 definition.py 和对应 RECORD。保留原固定样本。
- 最终实现 `7c122c31c`，D2 聚焦 54 项通过。包括 6 项显式探针、Arch 新建与恢复计次、旧工作区、交互 Goal 断连与冷读、专用预算、外部双插件组合及坏更新拒绝、安装分发与路径新鲜性。隔离 wheel 的 lmux 真实终端旅程再次通过并正常停止。四个产品文件 mypy、变更文件 Ruff、依赖图、文档检查通过。
- GUI 初始本地依赖缺失，按锁定版本补齐 @noble/hashes 2.0.1，仅用于本工作树。六个 Vitest 文件单 worker 回放，默认 5 秒下 106 项通过，展开 Run 活动超时。独立复跑仍超时，邻近的工作区切换也出现一次超时。仅本地用 15 秒诊断复跑这两项和 ChangeSet 快览，3 项均通过。默认时限问题保留，未修改配置或门禁。Goal 状态、评审及断连回执回放在原时限通过。

## 复现与回退

在工作树通过 scripts/dev/run_pytest.py 显式选择 tests/coding/probe_entry_cost.py，保留 `-m "not live" --skip-host-runtime -s`。用文件中的正对照确认观测点有效。图准备按 RuntimeCapabilityGraphBinder.bind，清单按 _resolve_directory 与 parse_file_set，索引按 PluginContributionIndex.__post_init__，进程按 Popen 初始化和可用的 posix_spawn 系列计。计数器只在该夹具内生效。回退按 D2、D1 顺序撤回调用内复用，保留会话、旧工作区和所有原授权复核。
