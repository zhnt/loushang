# 11C · Harness Session 整体验收

- Authority: descriptive — local verification
- Design status: not-applicable
- Implementation status: local
- Owner: Harness Session with Coding and HarnessTUI

2026-12-30，Linux。范围为 [11A 路线图](overall-roadmap.md) 的 11C 与 [ARD-038 §3.1](../decisions/accepted/ARD-038-harness-overall-architecture.md)。以 11B `634e3f06c` 为起点，按同一提交链核对至实现 `f2df764da`，可手动复跑的消费方探针见 `95740b68a`。原阶段记录反映各自时点，以下单列最终候选的复核。

| 责任 | 接受与阶段证据 | 最终实现 |
| --- | --- | --- |
| 装配 | [11C1 评审](assembly-review.md) · [验证](assembly-verification.md) | 输入验证与产品声明归入共同契约，五个装配步骤不回查入口，Worker 查询按需接线 |
| 启动 | [11C2 评审](startup-review.md) · [验证](startup-verification.md) | 产品选择策略，SessionStartupCustody 保持原准入、候选、移交与回滚顺序 |
| 运行与恢复 | [11C3 评审](lifecycle-review.md) · [验证](lifecycle-verification.md) | 初次发布与刷新共用退役异常。清单只读同一代次。准入和连续性布局不依赖高层编排 |
| 消费方 | [收口设计](session-consolidation-design.md) · [评审](session-consolidation-review.md) | Coding 提供两种标准包规格。HarnessTUI 通过 resume_view 取得已验证的历史投影 |

## 累计依赖变化

复用 [11C1 的分析命令](assembly-verification.md#依赖方向)，两端输出均完整。按模块有向边去重，剔除惰性导出声明。运行时包括直接与函数内延迟导入。

| 指标 | 11B | 11C |
| --- | ---: | ---: |
| Harness 模块 | 1244 | 1260 |
| 直接导入边 / 直接循环组 | 5962 / 0 | 6054 / 0 |
| 运行时边 / 跨一级边 / 一级循环组 | 6227 / 227 / 0 | 6312 / 227 / 0 |
| Session 参与的运行时循环组 / 涉及模块 | 2 / 20 | 0 / 0 |
| Harness 内运行时引用 product_composition_assembly 的模块 | 7 | 1 |
| Harness 运行时循环组 / 涉及模块 / 不同模块互达有序对 | 18 / 93 / 874 | 16 / 73 / 566 |
| 计入类型边后的循环组 / 涉及模块 / 互达有序对 | 25 / 127 / 1568 | 24 / 122 / 1398 |

无新增运行时互达对。仅 bootstrap_construction 对装配入口保留运行时导入。_startup 即使计入类型边也无法到达 bootstrap_construction。计入类型边后新增 102 个互达有序对，均涉及 _product_composition.inputs 或 _startup.publication，保留原泛型、回执与会话身份约束。静态图不证明所有动态加载行为。

## 11B 延后事项复核

按[原扫描口径](consumer-inventory.md)复测，外部私有导入从 75 条降至 72 条。Coding 33 → 32，HarnessTUI 3 → 1，AppHost 36、HarnessWork 3、PPT 0 不变。无新增私有记录。原 Coding 精确清单只去掉 base_owners 对两个私有基类的一条记录。

- 查询与写入分离。HarnessTUI 不再导入 Session、Transcript 的私有恢复编排模块。操作只使用原接续结果，校验和投影仍在同一 Writer 作用域。AppHost 打开 Writer、Coding 的具体接续子类、已发布输入及激活计划仍携带原写入权或精确类型，未为减少计数公开这些实现。新解释器单独导入 resume_view 未加载 Session 恢复编排、原会话、Coding 或其专用历史读取器。
- 原关闭权。Worker 在移交前通过原 facet 退役与 release_once 结算，成功才标记释放。图接收后沿原处置回调检查同一 facet 与退役状态。已发布组合区分运行证据和管理租约，后者等待图与 owner 退役。保留原发布、释放、延迟代次和 Worker 绑定的具体继承与证明。平台回执和原生进程实测不在本次结论内。
- 代次。标准工具和命令的产品子类、slots 与原构造参数保留。使用两个独立家族对象。专业工具的代次仍按原具体子类识别。声明不写入准入结果，旧基类名指向原模板。工具失效先于回滚，命令仍须实际注册表。

## 整体复核

- 通过同一仓库虚拟环境，以候选工作树 src 和专用磁盘运行目录执行托管非联网用例。阶段历史结果不重复累加。实际界面恢复走 test_ui_resume_history，包含只读尾部、完成、拒绝、撤权、取消、目标错配、重绑失败和结果未知。原生 Worker 交接使用内存传输和受控的平台端口，未启动真实远端服务。
- [消费方探针](../../../../tests/coding/probe_session_consumers.py)可用 scripts/dev/run_pytest.py 手动指定文件。用真实 Session 的两种绑定互换代次，验证拒绝跨家族回收及读取回执，另以可控的失败 scope 核对先失效再处置、原错误码与同对象重试。视图探针使用原 Transcript 投影方法，以受控的证明和记录入口核对短路、同步作用域和调用次数。未添加自动路由。
- 从候选树离线构建 Wheel 并解包，独立进程从解包目录加载。核对 11C1 移动的定义、原 Worker 凭据与两种查询操作，11C2 的 30 个名称及并发下同一 owner，11C3 历史类型、标准包别名与 HarnessTUI 查询函数的实际身份。检查 Wheel 内容与导入，不代表在所有平台安装验证。
- 11B → 11C → 11B 三个独立进程使用同一私有工作区与原 Session 文件。分别创建并追加一条用户消息、重开核对后追加第二条、再次重开验证顺序。三次均执行实际 read 并结算原运行期。禁用 Arch 和 LSP，未触发禁用实现导入或进程启动。该样本验证逻辑历史可读，未断言整个存储逐字节不变。

## 重复工作与检查范围

[四种能力组合](../../../../scripts/arch/programming_selection.py)逐个在新解释器运行。none、arch、lsp、both 均按预期列出工具，未尝试加载禁用实现或启动进程。每项启动时 compose_resource_catalog 四次，实际读取文件并再次列工具增加零次。该计数不等同于索引构建次数。

另用 [11C2 计数方法](startup-verification.md)针对禁用样本观察新建、重开及每阶段两次读取。按阶段、模块和函数的 178 组调用计数以及按阶段、调用方、系统入口与归一化路径的 31 组扫描记录逐项一致。_parse_requirements 和 _verify_and_index 在创建时分别三次和一次，重开与重复读取时均为零。首轮计数一致，因其他检查并行负载不同，另在其他任务结束后逐个独立复跑。11B 和 11C 分别为 45.50 秒与 45.07 秒，各一次，含跟踪开销，无法据此推断提速。两轮四份计数均一致。

仓库内明确运行的聚焦检查共 103 项通过，含联合回归 91 项、消费方探针 8 项和四种选择 4 项。联合回归覆盖私有导入清单、逆序回滚、单次处置、原生租约失败移交与重试、标准包注册和失败撤销、专业包兼容及 UI 恢复。工作树外另有九项细粒度探针与跨版本、计数对照，不计入此总数。整体差异中的 60 个 Python 文件 Ruff、39 个生产模块 mypy（--follow-imports=silent）、全项目包依赖图和轻量文档检查通过。计划选中的 make check-ai 另计 951 项通过、7 项排除，覆盖率 90.53%，分项阈值通过。

结论限于本地 11C，不包含全量 PR 计划、远端 CI、跨平台实机、真实模型和 lmux 路径。未扩大门禁。回退遵循[原持有者先结算、按依赖逆序撤回](session-consolidation-design.md#统一验收与回退)，同步恢复消费方、导入清单与 Current 记录。
