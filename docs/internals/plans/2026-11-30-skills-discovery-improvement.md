# Skills 发现与启动韧性改良方案

## 状态与范围

- Authority: descriptive — proposed design and delivery plan
- Design status: proposed
- Implementation status: not-started
- Owner: Harness Resources / Coding composition
- 方案修订：SD-R2，2026-11-30；综合三路 SD-R1 初评后的固定复核版本。
- 交付目标：四类显式技能目录、Harness 默认六层、局部扫描问题可诊断且不阻断普通会话；本轮只交付方案和评审。
- 源码基线：本地 main `d5192a624292f736857cbd8b12d31d7eac01c612`。
- 方法：本地 archmethod master `0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`，采用 change tailoring、architecture review、verification and validation；不更新方法仓库。
- [三视角评审](2026-11-30-skills-discovery-reviews.md)记录固定输入、发现、修订与综合结论。

本方案是待实施建议，不把尚未实现的行为写成 Current。用户已明确选择停止默认发现项目根目录 `skills/`；这项有意的不兼容仅针对该自动发现入口。不得据此清理文件、改写旧 Session、移除用户全局技能，或放宽 Package/Extension 授权。

## 1. 驱动、Current 与约束

真实使用中，将一组参考仓库放进技能发现目录后，扫描进入普通应用源码，超过深度上限，整个 Session 初始化失败。此前单个技能发现成功；深目录失败与模型、Git 仓库有无无关。

| 已确认的 Current | 依据 | 改良方向 |
| --- | --- | --- |
| Coding profile 使用 legacy 项目资源模式；项目技能来自根目录 `skills/` | [Coding profile](../../../src/loushang/coding/resources/runtime.py)、[输入准备](../../../src/loushang/harness/resources/_catalog_input_preparation.py) | 技能根独立于其他资源根；不整体切换 profile 模式 |
| 普通 Session 启动重新配置用户根，包括平台 home 与显式全局 resource_roots | [用户根配置](../../../src/loushang/harness/resources/packages/roots.py)、[布局](../../../src/loushang/harness/resources/layout.py) | 保留专属用户根，增加用户共享技能根 |
| Native 预算默认 entries=4096、depth=8、metadata=8 MiB；depth 从 skills 根的 1 开始 | [Native Source](../../../src/loushang/harness/resources/_catalog_native_source.py) | 技能默认深度独立为 6、根为 0；不误改其他资源预算 |
| 越界抛 resource_source_discovery_budget_exceeded，不能发布正常 Catalog | 同上及 [Catalog generation](../../../src/loushang/harness/resource_catalog/generation.py) | 区分声明的扫描边界与意外不完整，不捕获异常后退回旧 loader |
| 找到 SKILL.md 后停止向下搜索，跳过隐藏目录/node_modules，支持常用 ignore 规则 | [Native Source](../../../src/loushang/harness/resources/_catalog_native_source.py)、[ignore](../../../src/loushang/harness/resources/_skill_ignore.py) | 保留有用规则；约束目录枚举本身的成本 |
| Catalog 为唯一有效选择与正文加载 authority；Consumer 固定 generation | [RCP5 合同](../architecture/harness/plugin/resource-catalog-rcp5-contract.md) | 改发现输入及 owner-native 状态，不建立另一套 SkillLoader |

继承 [平台布局边界](../architecture/harness/platform-resource-layout-boundary.md)、[升级兼容约束](../architecture/decisions/accepted/ARD-008-workspace-upgrade-compatibility.md)。新增共享根只授权技能发现，不能把 `~/.agents/` 作为普通全类型 resource_root。发现不等于启用或执行；正文与 managed action 继续经过原 admission、receipt 与 execution owner。

## 2. 需求与验收标准

| ID | 要求与可观察结果 | 优先级 / 原因 |
| --- | --- | --- |
| SD-01 | 自动发现项目 `.agents/skills/`、`.loushang/skills/`；用户 `~/.agents/skills/`、`$LOUSHANG_HOME/skills/`；默认不扫描项目 `skills/` | 高，直接用户决策 |
| SD-02 | Harness 定义六层默认；Coding 未配置时继承；第六层技能可发现，第七层不搜索 | 高，避免重复默认和层数歧义 |
| SD-03 | 存在超过深度边界的目录不导致 Session unavailable；有效普通 prompt 能运行 | 高，真实故障 |
| SD-04 | 遍历、读取和诊断有界；数量/字节截断明确标记；取消不被吞掉 | 高，参考集合与异常目录 |
| SD-05 | 部分发现不伪装完整，不产生未知同名候选下的静默替代；保留 Catalog 的唯一 authority | 高，正确性与授权 |
| SD-06 | CLI/TUI/SDK 同源解释根、策略、覆盖状态和处理方法；JSON 保持可消费 | 高，可独立排查 |
| SD-07 | 用户数据、已安装 Package、Session 历史和非 Skill 资源行为保留；旧项目入口变化有迁移诊断 | 高，限定兼容例外 |
| SD-08 | 新根和扫描策略参与 fingerprint；refresh 原子替换；旧 handle 不跨 generation | 高，恢复和更新 |

数量截断与未知冲突的实现难度高；路径分派和纯深度边界难度中等。上述优先级由本次用户场景与既有约束提出，不代表未参与评审的产品角色已确认。

## 3. 目录、作用域与冲突

### 3.1 四类根

| 根 | scope | 能力范围 | 说明 |
| --- | --- | --- | --- |
| `<project>/.agents/skills/` | project | skill-only | 多工具共享 |
| `<project>/.loushang/skills/` | project | skill-only | loushang 专属 |
| `<user-home>/.agents/skills/` | user | skill-only | 与 LOUSHANG_HOME 无关，来自 Host 用户 home |
| `<platform-home>/skills/` | user | 原有技能入口 | platform-home 为 LOUSHANG_HOME，否则 ~/.loushang |

技能根解析使用 typed `SkillRootDiscoveryInput(cwd, explicit_boundary, boundary_origin, user_home, platform_home)`；名称为拟新增内部契约。普通 CLI/SDK 的 cwd 不是显式边界；只有调用者明确提供的 loader workspace_root、hosted Host 边界或新增的 SDK 技能边界选项才标 explicit。不得把 session_manager.get_cwd() 内部派生值伪装为显式边界，也不改变原会话 workspace、存储或工具写权限。

| 输入场景 | 预期项目技能根集合 |
| --- | --- |
| 普通 CLI/稳定 SDK 仅给 cwd，位于 Git 仓库内 | 从 cwd 向上到最近 Git 根，逐层收集两类根；嵌套仓库止于内层 |
| 无 Git、未显式给边界 | 只收 cwd 下两类根 |
| 显式边界 B 包含 cwd，且存在包含 cwd 的 Git 根 G | 搜索止于 B 与 G 中更接近 cwd 的目录；两者只作为扫描边界，不扩张 Host 已授权路径 |
| 显式 B 包含 cwd，无 Git | 收集 cwd 到 B 的各层两类根 |
| cwd 不在显式 B 内、B 无效或 scope 无法证明 | 构造前返回 typed 配置/边界错误，不静默裁剪或扩大 |
| Git worktree 的 .git 为文件 | 以当前 worktree 为 Git 根，不沿 gitdir 去主 checkout 搜技能 |

Git 探测在显式边界内进行，只读取 Git 根元数据，不执行 hooks、不要求网络；不存在显式边界时按最近 Git 根解析。Host 对每个 root 单独准入只读 Skill 能力；解析到祖先不自动扩大工作区的可写范围。不依赖祖先 AGENTS.md 是否存在；不收集 Git 根以外的项目技能。

当前 [稳定 SDK](../../../src/loushang/coding/composition/bootstrap.py)只有 cwd、settings_manager、project_settings_path、resource_loader_options 等入口，没有独立公开 workspace_root 参数。P1 将 CLI 的有效 cwd、SDK loader 的显式 workspace_root 和 hosted 的真实 Host 边界映射至上述输入；需要新增的显式技能边界参数必须经稳定 SDK/host adapter 传递并单测，不假定现有 API 已有该字段。普通 CLI 与仅传 cwd 的 SDK 必须得到相同根集合。

配置继续只由当前 Session 的单个 SettingsManager 解析；其默认项目设置仍为有效 cwd 的 `.loushang/settings.json`，显式 project_settings_path/settings_manager 保持优先。不因祖先技能发现而合并祖先多个 settings 文件。相同 SettingsManager 的 list、preview、Session 和 refresh 使用相同深度设置。

不新增项目 `.codex/skills/`、用户 `~/.codex/skills/` 或 `~/skills/` 的默认发现。`--skill` 等已有显式路径能力保留，其意义是用户明确指定，不构成项目 `skills/` 的自动兼容。显式 `resource_roots` 保持其原有语义；新增共享根不能借该全类型接口接入。

### 3.2 同名与物理重复

- 延续 `temporary > project > user > package > built_in` 来源层级，新增 Skill 专用语义 rank；这是对当前仅按 source_class 分层的 strict-exclusive 的明确 target delta，不能靠 source_root_order 排序实现。
- Skill rank 为 `(source_priority, project_distance)`，数值越小优先。project_distance 是根所属项目目录到 cwd 的祖先距离，cwd 为 0；非 project 候选该项为 0。同 rank 多个 enabled 不同候选仍拒绝冲突；较低 rank shadowed。其他资源种类、Package/Embedded 内既有策略不变。
- temporary 显式路径沿用 temporary 层级，相互同 rank；同一项目层的两个默认根同 rank；两类默认 user 根与显式 user resource_roots 同为 user rank。显式 package 来源仍是 external_package，不因配置位置变成 project。source_root_order 只做稳定排序，不是新的授权或覆盖优先级。
- 同一个 Catalog owner 的 rank 函数同时供 strict-exclusive、coverage 屏障和诊断使用；rank 所依赖的 scope、distance 与根映射写入输入/候选事实和新版 merge policy fingerprint，不能由 Consumer 再排序。
- 同一项目层级的共享与专属根不因发现先后静默覆盖。同名不同文件保留候选并按同 rank 冲突拒绝，仅该技能不可用；诊断展示两个来源和改名路径。用户层的两类根同理。
- 去重要求同一完整技能目录的稳定身份、resource identity、正文 digest/length、捕获的 managed-action binding、相对资源解析语境及授权范围均等价；SKILL.md 文件 inode 相同本身不够。两个独立目录 hardlink 同一正文、却带不同或缺失 actions.json/scripts，必须保留为不同候选并走同 rank 冲突。
- 同一完整技能经等价别名发现时保留全部 provenance 与 selector 别名，有效 rank 取其已授权来源中最高者；disabled 匹配覆盖所有别名，不能换路径绕过。同 rank 比较在完整身份去重之后；跨 scope 仅同正文不合并。无法证明等价就不去重，也不按正文内容相同合并。
- 不合并正文，不让 CLI/模型按路径排序自行选 winner，不改变安装包之间既有选择。

## 4. Harness 策略与遍历

### 4.1 单一默认和覆盖

Harness Resources 新增中立 typed `SkillDiscoveryPolicy`，拥有 `max_depth=6` 默认和校验。Coding 不定义另一个 6；只将已配置值传入。建议设置键为 `skills.discovery.max_depth`，优先级为显式 SDK override > 项目设置 > 全局设置 > Harness 默认；没有配置时传 None。该键为新提案，不宣称当前 CLI 已支持。

深度按目录计：技能搜索根为 0，`root/a/b/c/d/e/f/SKILL.md` 属第 6 层，可以发现；再多一层不发现。显式单技能目录作为自己的搜索根，其 SKILL.md 在第 0 层。配置接受整数 0..32，拒绝 bool、负数、非整数或过大值；0 表示只检查搜索根自身。配置解析错误应报告具体键并在执行前拒绝，不回退成默认值。

NativeResourceDiscoveryBudget 的现有通用 depth 不应直接改成 6，因为该字段还约束其他资源。技能遍历使用新策略；通用预算保留数量/字节/取消控制。输入准备、初次 Catalog、预览及 refresh 必须使用同一实际策略，写入输入 receipt 与 Source/Catalog fingerprint。

### 4.2 扫描步骤

1. Host 解析 root 的范围、scope、只读授权与稳定身份；不存在的默认根记 empty，不创建目录。
2. 每根广度优先遍历；目录内排序稳定；在处理子目录前检查剩余预算。找到 SKILL.md 即停止向下递归该技能目录，继续沿用 Loushang 的技能包边界。
3. 保留隐藏目录/node_modules 剪枝与现有 ignore 子集；只声明实际支持的规则，不宣称完整 Git ignore 语义。深度判断在打开下一层目录之前完成。
4. 深度=6 的目录仍读取自身 SKILL.md；其子目录不扫描。将该范围视为 `complete_within_policy`，记录边界剪枝计数，不能据此声称整个磁盘树已搜索。
5. 文件发现及 frontmatter 验证成功后，仍由现有 Native Source 建 candidate、descriptor、digest 与捕获正文；Consumer 列表保持 body-free。

首版 Skill 的聚合预算为所有技能根合计 4096 个条目、8 MiB 捕获字节，不按四根或祖先层数重置；不在本次无测量依据地对齐其他工具的数字。非 Skill 资源继续使用原 native 通用预算与行为，独立于 Skill 计数；这意味着隔离后 Native 总成本可能是两份有界预算之和，不能宣称总成本与原来完全相等。Package/Embedded 的预算不变。

目录枚举必须本身有界：不能继续使用 `sorted(os.scandir(...))` 无上限物化巨大目录。允许在上限内收集并排序；全次 Skill 扫描最多额外读取一个条目来证明超限，该 probe 计入工作统计；随后停止所有余下 Skill 根的 I/O，放弃本目录不完整枚举的结果，不依赖 OS 返回顺序选择有效技能。已完成的更高 rank 根仍保留。ignore 文件、候选文档及 managed action 捕获的读取都计入 Skill 字节预算；单文件按 remaining+1 有界读取，未提交 bytes 与 proof byte 也计入观测。

预算不掩盖输入规模：R 为已配置/推导根及别名数量，P 为其路径解析工作，E 为有界枚举条目，B 为有界捕获字节。文件系统工作至少 O(P+R+E+B)，排序 CPU 上界 O(E log E)，内存 O(R+E+B)；不声称与任意 N 个空根无关的固定成本。每根 coverage 常数大小；frontier/alias 条目总数不得超过 O(R+E)，诊断明细另有固定上限及 suppressed count。预算用尽后未扫描根从已有输入 rank 生成紧凑 coverage/最保守 rank 摘要，不逐根继续 stat。P0 计数型测试固定迭代器、stat/read/proof probe 和摘要成本，无需无依据地新增一个产品 root 数字上限。

### 4.3 符号链接与竞态

本次不复制 Codex 跟随目录符号链接的行为；保留当前 contained-read、no-follow 与身份检查。超出深度和明确忽略的子树不进入，也不读取其目标。扫描到边界内的链接或目录身份变化时，不把安全异常当作普通截断。

取消立即向上传播并销毁 staged generation；root 身份改变、路径逃逸、正文 digest/receipt 不一致及 admission 失败保持 fail-closed。refresh 失败保留原已发布 generation；初次启动遇此类 authority 错误仍可拒绝，不能承诺任何错误都允许继续。

错误降级必须先保留 typed reason：当前 `_is_contained_directory/_is_regular_file` 将 OSError 变 False，`_stable_read` 又会合并 contained capture 原因，不能直接包一层 catch 就恢复。新探测返回 absent/present/failed；只有首次、尚未观察到身份的确切 ENOENT 算 absent。已观察 root/文件消失或替换算身份失效。底层 no-follow/identity 原因一直传到 Native owner；无法分类的原因保持 fail-closed，不从文本猜安全级别。

| typed 结果 | 首次构造 | refresh | preview |
| --- | --- | --- | --- |
| 默认根确实不存在 | empty，完成 | 按正常新输入发现 | empty |
| 普通枚举/读取 EACCES 等已确认 OS 可读性问题，非 Host admission 拒绝 | 可选 Skill 根 incomplete + 屏障 | 不发布，保留旧代 | 报 incomplete，不激活 |
| Skill 条目/字节预算耗尽 | incomplete，剩余 Skill 根标 not_scanned | 不发布，保留旧代 | 同覆盖报告 |
| 全次请求 deadline 到期 | 终止本次构造并清理，不当局部 Skill 截断 | 终止并保留旧代 | 返回 deadline 原因 |
| cancellation | 原样传播取消并清理 | 原样传播，旧代不变 | 原样传播 |
| link/escape、root/directory/file identity changed、admission/receipt mismatch | 拒绝整次 generation | 拒绝 successor，旧代不变 | 报拒绝原因，无有效候选 |
| 内部合同错误或未知 I/O 原因 | 拒绝，不伪装 empty/incomplete | 拒绝并保留旧代 | 有限错误，不转成正常结果 |

source 同大类的 `resource_source_discovery_budget_exceeded` 不足以决定动作；deadline、entries、bytes 必须保留有限 reason。普通读取失败的降级只适用于可选 Native Skill；未改变其他资源的原错误语义。

## 5. 不完整发现、Catalog 与故障边界

### 5.1 三种覆盖状态

| 覆盖状态 | 场景 | 可发布与使用 |
| --- | --- | --- |
| complete_within_policy | 策略范围内完成；包括按 max_depth/ignore 剪枝 | 正常进入同一 Catalog；按原规则选择 |
| incomplete | 条目/字节预算耗尽，或普通目录读取失败，无法完成本根策略范围 | 记录已观察候选和未扫描根/前沿；不能当完整候选集合激活 |
| rejected_authority | 身份、包含、权限授权或正文证据失效 | 不提交本次 generation；保留原错误与清理义务 |

初次启动的可选 Native Skill 根为 incomplete 时，保留已观察元数据供诊断；该不完整根不产生有效 Skill 或 load handle。已完整根中的技能仍可用，普通会话仍能启动。Package/Embedded/Extension 必需来源的契约不能据此降级。

为防止“高优先级根没扫完，低优先级同名技能意外上位”，本次 generation 必须携带不完整根的 scope/rank 屏障：取所有 incomplete/not_scanned Skill 根中的最高优先级 rank 为 b；仅 rank 严格优于 b 的完整根候选有资格进入有效选择，等于或低于 b 的 Skill 一律 suppressed。使用 §3.2 同一 rank 函数，不把 project source_class 当成整个同一 rank。该屏障只作用于 Skill，普通工具和 prompt 不受影响。观察候选仍可在新版 discovery report 中看到拒用原因；没有补扫或独立完整发现证据就不能发放路径直载的替代 handle。

这是刻意保守的首版选择。深度边界属于已声明范围，因此不会触发此屏障；只有意外不完整才触发。增加深度/修正 ignore 或拆分集合后，新 generation 完成扫描即可消除屏障。

refresh 发现意外 incomplete 时，不发布退化 successor，保留原 generation 并报告 refresh 未生效。现有 active turn、已捕获正文和 Session pin 不被后台替换；用户明确重新加载成功后才使用新状态。

### 5.2 单一状态与版本演进

拟新增 root/kind 级 `SkillDiscoveryCoverage`：root 引用、scope/rank、policy fingerprint、status、observed counters、停止原因、相对 frontier、被抑制诊断数。已观察但未获选择资格的记录为 body-free discovery observations，没有 opaque load handle；它们与真正 Catalog candidate 分开。覆盖、屏障及有效选择与同一个 Source/Catalog generation 一起发布，不只写日志。

**必须分开 discovery completeness 与 safe selection：** 现有 Source.complete 汇总到 Catalog.complete，通用 projection/status/Skill Consumer 都拒绝 False。新合同仍保留 complete 的原义：若某个声明策略范围内的根 incomplete，则 Source/Catalog.complete=False，不能为通过旧校验改成 True。新增 typed `selection_safe` 和 root/kind coverage；selection_safe 由 Resource owner 在屏障生效后计算，不是 Product 可填写的 bypass bool。

新投影 owner 的准入谓词为：必需 Package/Embedded/Extension/非 Skill 来源均完整且授权有效；所有不完整项只属于可选 Native Skill；每个根都有匹配 policy/identity 的 coverage；所有候选有且仅有 source-validated binding；同一个 Skill rank 屏障已排除 incomplete 根及其等/低 rank 的候选；其余选择符合原 merge/activation；body digest/length 与 load receipt 规则未变。满足时允许新合同的安全 ResourceBundle、Skill status 和 Skill load 投影，尽管 discovery complete 为 False；否则拒绝。首次 preflight、正式 generation、状态与正文 Consumer 共用该 owner-native predicate。refresh 还要求 complete=True，禁止发布退化 successor。

版本路由拟为 Source/Catalog record v3、输入 receipt/fingerprint v3、`harness.resources` exact-v5，新增 coverage/read projection，原 load facet 的精确校验保持。版本号是本方案拟议合同，P0 须核对实际 caller set 后一次固定，不能复用已占用合同或修改 exact-v4。旧 Source/Catalog v2 + exact-v4 保持完整性原路与历史 reader；新 v3/v5 路由由同步升级的 bootstrap projection、正式 owner、Graph consumer requirements、Skill status/consumer、SDK 与 Product adapter 接入。只改 Graph maximum 不够；所有当前硬编码 complete 检查必须替换为新合同的严格谓词。旧 reader 收到新 partial 明确拒绝，禁止回退旧 loader。

| Source/Catalog / Consumer | 允许行为 |
| --- | --- |
| 旧完整记录 + 旧 reader | 原语义读取与历史解释 |
| 新完整记录 + 新 reader | 四根与六层策略下正常选择/加载 |
| 新 optional-Skill partial + 新 reader，selection_safe 可重验 | 普通首启、仅安全有效技能；refresh 不替换旧代 |
| 新 partial + 旧 reader，或新 reader 缺少必需 coverage | 明确不兼容，不激活 |
| 新记录含必需来源不完整或 authority 错误 | 不得由 selection_safe 豁免，拒绝 |

已存在的历史正文和路径保持可读，不因升级重写；恢复后的新执行重新依据当前 authority 构造资源，不复活旧路径 handle。新策略下成功的 Model Input 继续使用原正文 receipt 校验，不建第二 writer。

缺少有效技能时，显式 `/skill:name` 应在 preflight 给出未发现/冲突/扫描不完整的原因，不把原始命令静默当普通 prompt 发给模型。此行为是对当前 unresolved 路径的明确改良，需新增回归断言。

## 6. 用户操作与升级

### 6.1 可诊断输出

一次启动摘要说明使用了哪些技能根、有效深度和来源；存在覆盖问题时显示警告及可操作的相对路径。新版详细报告至少区分 effective、shadowed/conflict、incomplete-suppressed，以及因深度不搜索的前沿。未扫描子树只报告边界路径，不捏造其中的技能数量。

`loushang --list-skills` 的现有 TSV 四列与 JSON 数组不仅保持形状，也保留 `path/source_root` 绝对路径语义、既有字段类型、flags 与五种既有 status 域；不把 incomplete observations 或新 suppressed 状态硬塞进去。旧格式只投影仍符合旧候选/状态保证的记录，不能把 suppressed 候选标为 effective；省略项由 stderr 摘要明确说明，不能据该格式声称全量发现。兼容例外仅为用户决定的旧项目根退出，不包括额外改动输出字段。

拟增加显式 `--list-skills-format report-json` 返回版本化 `{skills, discovery, diagnostics}`；它包括新版状态与未准入 observations，保留 stable root 标签和相对 frontier。新 SDK report 与它同源；旧 SDK 五态查询沿旧投影语义。变更必须覆盖参数 Literal/choices、AgentCliArgs、launch structured_operation_output guard、host operation formatter 及其 stdout/stderr 路径，确保 stdout 是唯一完整 JSON 文档、无启动 banner。选项为提案，未宣称当前已支持。

TUI 启动警告不替代可用输入框；`/skill:*` preflight 和 SDK 返回同一稳定 code。GUI/RPC 采用已有诊断通道，不为本方案新增另一套状态源。新增摘要/警告默认用 root 标签和相对路径；旧机器格式的绝对路径保持，新增显式详细本地查询可展示完整路径。

### 6.2 旧目录退出默认发现

用户明确选择不兼容自动发现 `项目/skills/`，无需再请求相同决定。第一版不扫描旧目录内部，最多检查旧目录自身是否存在，提示“此目录不再自动发现；将准备使用的技能移至 .agents/skills 或 .loushang/skills”。普通业务 `skills/` 目录只触发提示，不读取正文、不误报已安装技能。

迁移示例仅展示单技能、目标不存在时的移动：

```sh
mkdir -p .agents/skills
# 先确认 .agents/skills/review 不存在，再移动这个已选用的技能。
mv skills/review .agents/skills/
loushang --list-skills
```

不自动改名、复制或删除整个参考仓库集合。不要求 Git 初始化，不删除 settings/Package 数据，不 reset workspace。用户全局技能和历史读取保持；旧 Session 的原始 Skill 路径/正文证据仍作为历史，新的执行只依据当前准入。旧 generation 的公开 handle 不能因新路径复用而有效。

## 7. 实施切片与验收矩阵

| 切片 | Owner / 变更 | 进入与退出条件 |
| --- | --- | --- |
| P0 合同与基线 | Harness Resources + Coding；确认 root-only skill 输入、coverage/schema 版本、settings、冲突与兼容例外 | 专用 tracking issue/worktree；固定最小离线故障；更新相关 ARD/边界后再改 runtime |
| P1 根与策略 | Harness 实现四根解析、scope 边界、单一默认；Coding 只接配置 | T01–T07；无其他资源根行为漂移 |
| P2 有界发现 | Harness Native Skill 遍历；深度根零、BFS、剪枝、真正有界枚举、取消 | T08–T12；深树不抛启动异常；预算不被移走 |
| P3 Catalog 故障隔离 | coverage、selection 屏障、新 reader/provider、首次启动与 refresh 分流 | T13–T17；捕获与 receipt 校验不弱化；旧 reader 明确拒绝未知合同 |
| P4 Product 与交付 | CLI/TUI/SDK 诊断、显式 invocation 错误、迁移文档、示例与矩阵 | T18–T22；离线普通 prompt 与真实 Skill Model Input 通过 |

P1/P2 可单独评审但不得发布仅改数字或缺失 coverage 的中间版本。P3 是允许数量截断后继续启动的前置；不能先 catch-all 再补合同。Package/Embedded 扫描、完整 Git ignore、跨根任意 symlink、自动安装和运行脚本、普遍热更新均不在本轮范围。

| 验证 | 必须成立的观察 | 对应要求 |
| --- | --- | --- |
| T01 | 四根分别可发现；缺失根不创建；项目 skills 默认无候选 | SD-01/07 |
| T02 | LOUSHANG_HOME 只替换专属 home；共享 home 与 cwd 不漂移 | SD-01 |
| T03 | 经真实 CLI/稳定 SDK 验证 §3.1 输入矩阵：仅 cwd 的 Git/非 Git、显式 B 与 G 两种包含关系、越界拒绝、嵌套仓库/worktree、中文空格；根集合与配置 owner 都匹配 | SD-01 |
| T04 | `.agents/extensions`、prompts、Plugin 不因共享技能根被引入；原 resource_roots 行为保留 | SD-01/07 |
| T05 | 单个 Session SettingsManager 的无配置/全局/项目/显式路径/SDK 覆盖顺序；祖先技能不隐式合并 settings；None 继承，0..32 与非法值 | SD-02 |
| T06 | 同层双根同名冲突；近层胜远层、project 胜 user；近完整/远 incomplete 可用，近 incomplete/远完整受屏障；Package/其他资源选择不变 | SD-05 |
| T07 | 完整技能等价别名只列一次且 disabled 覆盖全部；hardlink 正文但不同/缺失 actions、跨 scope 只有相同正文不合并；无授权路径不能借去重获取正文 | SD-05 |
| T08 | 根自身、六层、七层，含 SKILL.md 和不含 SKILL.md 深树；只有前两类可发现且 Session 可用 | SD-02/03 |
| T09 | 发现技能后停止深入其 references/scripts；隐藏目录/node_modules/ignore 剪枝；顺序确定 | SD-04 |
| T10 | 用计数 iterator/stat/read spy 验证多根/空根/大目录/文档/诊断风暴：迭代总量最多 E+1、bytes/proof 计账，耗尽不继续 I/O，coverage/frontier/alias 成本符合 O(R+E) | SD-04 |
| T11 | 在探测/枚举/打开/读取各点注入确切缺失、EACCES、消失、链接/escape/身份变化；仅普通读取 incomplete，安全与未知原因拒绝，均不发放错误 handle | SD-05/08 |
| T12 | 取消原样传播；全局 deadline 不降为 Skill 截断；资源与 staged generation 清理，未发布半成品，refresh 原代保持 | SD-04/08 |
| T13 | 初次可选根 incomplete 可启动；观察候选只有诊断、没有 handle；更低 rank 不意外上位 | SD-03/05 |
| T14 | 部分根完成与另一根失败、aggregate 耗尽未扫描根均有 coverage；更高完整 rank 可用 | SD-04/05 |
| T15 | refresh incomplete/authority error 保留旧 Catalog；成功 refresh 单次原子替换；旧 handle 拒绝跨代 | SD-08 |
| T16 | 冻结旧 Source/Catalog/receipt/Graph/status/load reader 与新合同矩阵；新 partial.complete=False 通过真实 bootstrap 到普通 Model Input，旧 reader 拒绝；必需源 partial 仍拒绝 | SD-05/07 |
| T17 | policy、root alias/scope、coverage 改变导致 fingerprint 改变；preview 与 Session 输入一致 | SD-08 |
| T18 | 固定旧 TSV/JSON fixture 验证绝对路径、字段/五态/flags 语义；partial observations 只在新 report/SDK；report-json 经真实 launch guard 无 banner且 stdout 为唯一完整 JSON | SD-06 |
| T19 | TUI 深树启动保留输入；离线 scripted model 普通 prompt 正常；拒绝的 /skill 不发给模型 | SD-03/06 |
| T20 | 四根逐一参数化验证实际正文 marker/receipt/generation 进入 prepared Model Input；旧入口、第七层、冲突、incomplete/disabled marker 均不进入新请求，显式无效 skill 的模型调用为零；覆盖共用 CLI/TUI 与稳定 SDK prompt/preflight，保留 forged/foreign receipt 负例 | SD-01/05 |
| T21 | 旧项目只提示不迁移；settings/Package/history 字节不改；现有 example 迁移不新增脚本单测 | SD-07 |
| T22 | POSIX/macOS/Windows 平台路径解析；可执行行为只宣称实际跑过的平台；GUI/RPC 同源投影 | SD-06/07 |

验证复用现有 Harness Resources/Catalog、Coding bootstrap/session/CLI 与 HarnessTUI 测试。实现时先跑最小离线基线，再新增相关回归；依 change-aware 检查扩大范围。本地 pytest 首次即在托管 sandbox 外执行，保留 not-live 等选择器。本轮文档不运行 pytest，也不新增 required CI gate、workflow、trigger 或 runner。

## 8. 备选、接受边界与剩余风险

| 备选 | 结果 / 不选原因 |
| --- | --- |
| 只把通用 8 改成 6 | 层数与抛错语义不变，还可能改变其他资源；不能解决故障 |
| 不限制递归或把数量上限大幅提高 | 不能建立成本上界，普通源码仍消耗扫描；没有测量依据 |
| 完全照搬其他工具的目录遍历和宽松局部结果 | 与现有 Loushang 技能根停止、contained read、strict selection 及 generation 合同不一致 |
| 在四根上保留单一 Catalog，技能边界可配置，意外不完整显式隔离 | 本方案推荐；新增 coverage/兼容工作，但故障可解释且不改变授权 authority |

方案通过评审只说明设计可以进入实现；实现未开始、测试未执行、平台行为未验收。新 schema 的拟议 v3/v5 及实际 owner-native 字段需在 P0 对完整 caller set 固定，不能当作已有 API。数量/字节预算首版保守保留且与非 Skill 分离；宽树超过预算时可能暂时禁用等/低 rank 技能，后续只有真实 workload 与测量能支持优化。初次 partial 与 refresh 保留旧代的差别是明确取舍，用户可从 report 判断新目录是否生效。

执行 agent 在本任务授权内记录设计评审结论，不制造用户接受、实现验收或发布授权。路径退出的用户决策与其他升级兼容义务分开记录；出现新范围、跨进程/远端 root 或普遍 symlink 支持时重评。
