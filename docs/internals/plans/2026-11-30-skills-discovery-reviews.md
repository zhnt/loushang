# Skills 改良方案三视角评审

## 状态与评审框架

- Authority: descriptive — independent design review evidence
- Design status: not-applicable
- Implementation status: not-applicable
- Owner: Harness Resources / Coding architecture 协调 agent
- 日期：2026-11-30。
- 对象：[Skills 发现与启动韧性改良方案](2026-11-30-skills-discovery-improvement.md)。
- 源码基线：本地 main `d5192a624292f736857cbd8b12d31d7eac01c612`。
- 方法：本地 archmethod master `0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`；未访问或更新其远端。

用户要求制定改良方案后开展三视角评审。三位独立 reviewer 使用新上下文、固定方案和相同源码访问权，初评不读取其他 reviewer 输出。协调 agent 负责综合修订与实际复核；评审只证明设计审查范围，不是实现测试、发布或额外 CI gate 批准。

| Reviewer / 实际任务 | 视角 | 状态 |
| --- | --- | --- |
| A / skills_arch_review | 架构归属、唯一 authority、输入与版本、兼容范围 | 初评及 SD-R2 独立复核完成，无剩余设计阻断 |
| B / skills_product_review | 配置、目录与命令、诊断、迁移和交付验收 | 初评及 SD-R2 独立复核完成，无剩余设计阻断 |
| C / skills_reliability_review | 有界成本、部分失败、授权/竞态、恢复与测试 | 初评及 SD-R2 独立复核完成，无剩余设计阻断 |

场景来自真实用户问题与本次明确目录/默认值选择，以及现有架构与源码。独立 AI reviewer 提出的问题不是额外 stakeholder 访谈或用户确认。范围为本地 Native Skill 与现有 Catalog 消费路径，不据此声明远端发现、普遍 symlink 或未执行平台已通过。

## 固定输入

| 修订 | SHA256 | 用途 |
| --- | --- | --- |
| SD-R1 | `09cc6a5ef205284beb49f844b41b3afa50f8c9970967bd5be103ba233af75898` | 三路独立初评 |
| SD-R2 | `a0e500a4a7419e55d7188504fac76b81be85fb58a5b98713036060a8543db028` | 综合修订后的三路独立复核输入 |

固定快照、参考源码的详细分析及原始 reviewer 报告保留于产品 Git 外。此记录只保留独立表达的结论与可核对的本项目合同。

## Findings 与综合复核

三路首评共提出九条意见；A-01/C-01 为同一 rank 问题，归并为八个修正项。六项涉及实施前设计契约，B-03 固定最终实现验收，C-03 是非阻断资源证据缺口。以下为实际 SD-R2 修改，三位原 reviewer 已分别复核其设计关闭。

| Finding / 初评判断 | 源码依据与影响 | SD-R2 修改 / Owner | 关闭所需验证 |
| --- | --- | --- | --- |
| A-01 / C-01，阻断 | strict-exclusive 当前只按 source_class 分层；root order 仅排序，无法自然实现项目近层优先 | §3.2 固定 Skill rank=(来源优先级,项目距离)，同层双根同 rank，merge/coverage 共用；Harness Catalog | T06 近远、同层冲突、双向 incomplete 屏障与其他资源不变 |
| A-02，阻断 | Source.complete 汇总 Catalog.complete，通用投影/status/Skill Consumer 均拒绝 False；仅加日志无法完成普通首启 | §5.2 保留 complete 原义，新增 owner-native selection_safe 严格谓词；Source/Catalog/receipt v3 与资源 exact-v5 拟议完整路由；Harness Resources/Coding | T13/T16 穿过真实 bootstrap 到普通 Model Input，旧 reader 与必需源不完整拒绝 |
| A-03，阻断 | 相同 SKILL.md inode 不代表旁侧 actions/scripts 相同，可能折叠不同动作绑定 | §3.2 只合并完整技能目录、正文/动作证据和授权语境均等价的别名；Harness Source/Catalog | T07 hardlink 正文配不同/缺失动作、跨 scope、disabled 别名 |
| B-01，阻断 | 当前稳定 SDK 没有独立公开 workspace_root；内部 cwd 与显式 Host 边界不同，配置也不按技能祖先自动合并 | §3.1 输入矩阵、拟议 typed 边界适配与单 SettingsManager；Coding bootstrap/Host | T03/T05 实际 CLI/SDK、Git/非 Git/越界/worktree、配置来源 |
| B-02，阻断 | 旧列表绝对 path/source_root 与五种状态有语义合同；report-json 还需接 structured launch guard | §6.1 保留旧语义，新增版本化 report 承载 observations/suppression；Coding CLI/SDK | T18 冻结旧 fixture、新 report 唯一 JSON、stderr 与 SDK 同源 |
| B-03，最终验收条件 | 发现/状态正确不足以证明被排除正文没有经旧装配流入模型 | T20 增加四根正向 marker 与 legacy/第七层/conflict/incomplete/disabled 负向，以及无效命令零模型调用；Coding tests | 离线 prepared-input/receipt 捕获，历史读取不等于新执行准入 |
| C-02，阻断 | 当前 helper 合并 OSError/contained-read 原因，可能把不可读当不存在，或把身份错误误降级 | §4.3 typed absent/present/failed，保真有限错误矩阵，deadline/cancel 独立分流；Harness Native Source | T11/T12 探测/枚举/打开/读取注入，检查覆盖/提交/清理/handle |
| C-03，非阻断 | 条目预算不限制 N 个空根与 coverage/alias/frontier 的输入规模成本 | §4.2 明确 P/R/E/B 成本、全次 E+1 probe、停止余下 I/O、O(R+E) 元数据；Harness Source | T10 计数 iterator/stat/read/probe；P0 记录实际成本，无未测延迟承诺 |

每项修订关闭的是设计表达或验证条件，不构成未来测试已通过。原始报告分别由实际独立 A/B/C agent 编写，协调 agent 已读取全部首评；没有把重复 rank finding 计成两个独立缺陷。

## SD-R2 独立复核与综合接受

Host 显式准入 Skill-only 根与边界 → 单一 Harness 六层策略 → 有界发现及 typed coverage → Catalog owner 用同一 rank 和屏障计算安全选择 → 新合同的通用投影/status/load 同源捕获 → Product 命令与真实 Model Input → 当前 receipt 验证。深度正常剪枝，数量/普通读取 incomplete 首启可降级，refresh 不发布退化 successor；取消/deadline/authority 失败保留其不同动作。

| Reviewer | 实际复核范围 | 结论 |
| --- | --- | --- |
| A | A-01/02/03，rank 与屏障、complete=False 的安全启动、完整动作绑定去重与版本链 | 三项设计关闭，组合推演无新阻断，可进入 P0 |
| B | B-01/02/03，实际根输入/设置 owner、旧机器输出与新 report 分流、Model Input 正负向验收 | 三项设计关闭，无新阻断，可进入 P0 |
| C | C-01/02/03，高低 rank 故障、typed 原因、全次 E+1 与余下根屏障、initial/refresh/receipt | 两项原阻断及资源证据缺口设计关闭，无新阻断，可进入 P0 |

三路实际复核的是同一 SD-R2 hash；复核后方案正文未再修改。协调 agent `/root` 已读取所有首评与复核报告，并检查综合链条没有重新引入被关闭的矛盾。详细参考源码、固定快照及原始报告继续保留在产品 Git 外，没有将参考源码或专有标识复制进产品。

接受角色：本任务执行协调 agent `/root`，在用户授权内承担 Harness Resources / Coding 与共同父级的设计协调责任；日期 2026-11-30。接受对象为上述 hash 的 SD-R2，接受结论为“改良方案及实施顺序在所审范围内无剩余设计阻断，可进入 P0”。不归因于用户，不接受未实现的运行行为，不将计划状态提升为已落地 Current/accepted Target。

P0 仍需固定完整 caller 清单、未占用的实际版本、错误类型与输入适配，并完成对应正式 ARD/边界接受；P1–P4 再实现和验证。本方案中的拟议 v3/v5 不能被视为已有 API。计数/故障注入、真实 Model Input 与平台证据仍属明确实施义务；它们不授权跳过 schema、admission、receipt、generation 或平台验证。

## 验证边界

本轮仅编写方案、评审与索引。方案中的 T01–T22 是未来验收要求，不是已执行测试。既有 `scripts/ci/check_docs.py --plan <本次三文件清单>` 的九项纯静态文档不变量和三文件仓库链接检查通过；`git diff --check` 通过。SD-R2 正文与固定复核输入的 SHA256 一致。

文档保留在专用 `docs/skills-discovery-plan` 分支及同名任务工作树，未改动其他工作树的分支/用户文件。未新增 required CI gate，未运行 pytest，未移动用户技能或改写运行代码；没有进行远端发布。
