# Coding 逐文件职责与处置清单 R2

源码链接指向当前实现；表中原文件名、
历史行数、SHA 与审计处置仍属于各自注明的历史基线，不代表本轮重新生成的事实。
本轮内部组件化及其验证状态见 [Plugin Manager 迁移记录](../coding/reports/plugin-manager-component-migration.md)。

本轮 C09 最新审计与候选实现见 [C09 收敛记录](c09-legacy-convergence.md)。
C09 上轮由 PR #892/#893 合并交付时为34文件、7,624行；本组合候选因 C07 名义回执接线增加4行，当前7,628行，这4行计入 C07 适配成本，详见收敛记录。
C07 上轮通过 PR #894/#895 交付时为112文件、20,266行，Coding −267、Harness +309、生产系统 +42；历史验证与限制见 [C07 收敛记录](c07-worker-convergence.md)。
本轮原 Goal 基线仍为 `06f8a3f6`／20,266行；已交付 main `ca7091aa8` 的 C07 原文件为112个、12,675行。源码候选 `6f101e680` 当前112文件12,395行，加相邻适配4行，有效剩余12,399；C07归因退出7,867行、Harness增加10,815行、系统生产增加2,948行，多数目标仍差2,267行。相对该 main，全部未交付候选 Coding−280、Harness+341、系统+61；访问适配与读取作用域切片自身 Coding−38、Harness+100、系统+62，不能混称去重。前序直接 Receipt owner 候选在精确C52路径修正后既定本地检查全部通过；本候选真实消费者238 passed、9 skipped，冻结父候选完整选中本地检查已通过，最终交付仅删除两例新增反射测试，保留范围已核对为通过候选的子集；原生平台和远端交付仍待完成。全部112文件的当前行数、SHA、具体保留边界与待处理接缝见 [当前逐文件处置](c07-worker-current-dispositions.md)；成本、原失败及未执行的平台见 [大块迁移记录](c07-worker-bulk-migration.md)，这些候选尚未远端交付。


- A146 普通启动和操作员查询共用 Provider 签发与选择，续期共用签发，Coding 减45行、系统增12行。见[A146](coding-responsibility-convergence-progress.md#a146共用worker-provider签发与选择)。
- A145 普通 Worker 待启动、实际 adapter 和操作员查询复用能力绑定或准入投影，Coding 减41行、系统减7行。见[A145](coding-responsibility-convergence-progress.md#a145共用普通worker能力绑定与准入投影)。
- A144 五类 Windows Worker 离线审阅共用静止锁与 GC 读锁，Coding 减15行、系统增4行。见[A144](coding-responsibility-convergence-progress.md#a144共用windows-worker离线审阅作用域)。
- A143 Windows Worker 历史身份与无副作用阶段校验归原 Worker History，Coding 减33行、系统增7行。见[A143](coding-responsibility-convergence-progress.md#a143共用windows-worker历史身份校验)。
- A142 四类 Windows 退休共用根删除意图写入和回读，Coding 减7行、系统增7行。见[A142](coding-responsibility-convergence-progress.md#a142共用windows根删除意图)。
- A141 四类 Windows 退休共用持久记录路径、读取与完成收据发布，Coding 减135行、系统减44行。见[A141](coding-responsibility-convergence-progress.md#a141共用windows退休记录与完成收据发布)。
- A140 四类 Windows 退休共用根枚举与冲突匹配，Coding 减50行、系统减42行。见[A140](coding-responsibility-convergence-progress.md#a140共用windows退休冲突扫描)。
- A139 四类 Windows 退休共用持久记录读取与 attempt 校验，Coding 减36行、系统减14行。见[A139](coding-responsibility-convergence-progress.md#a139共用windows退休记录读取)。

- A138 五条 Windows 退休及结算路径共用原 Product 根校验，Coding 净0行，系统增15行。见[A138](coding-responsibility-convergence-progress.md#a138统一windows退休根校验)。

- A137 三类 Windows Worker 日志共用绑定和追加，Coding 减19行，系统减12行。见[A137](coding-responsibility-convergence-progress.md#a137共用worker日志读取与追加)。

- A136 共用 Worker 授权重放与代次检查，Coding 减9行，Harness 增15行。见[A136](coding-responsibility-convergence-progress.md#a136共用worker授权重放与代次检查)。

- A135 两平台共用 Worker 回执与所有者校验，Coding 与系统源码各减10行。见[A135](coding-responsibility-convergence-progress.md#a135两平台共用worker回执复核)。

- A133 三个读取入口共用原 Plugin Management 的 GC 与 Desired 装配，Coding 减10行、Harness 增15行。见[A133](coding-responsibility-convergence-progress.md#a133共用gc与desired账本装配)。

- A132 统一25处 fenced runtime 布局映射，Coding 和系统源码各减少76行。见[A132](coding-responsibility-convergence-progress.md#a132共用fenced-runtime布局映射)。

- A131 合并 POSIX 与 Windows 的备份记录逻辑，Coding 和系统源码各减少16行。见[A131](key-designs/private-data-lifecycle-convergence.md#a131两平台备份记录共用)。

- A130：九个公开from_bytes转发直接复用原Decoder；Code−36/Core+2/系统−34，Data/Schema/IO原样，见[A130](key-designs/worker-history-responsibility-convergence.md#a130九个公开codec入口直接复用)。

- A128：Method提交Task与同一run的recording结清归原HarnessWork Session集成，Code保准备/Outcome/step与Session尾段；Code−79/Core+121/系统+42，本批已验收，完整Goal仍partial，见[A128](key-designs/method-plan-custody-convergence.md)。

- A127：普通/Resume托管Work共同观察、分发与结清归原AppHost集成；Code保两条策略边界，Code−93/AppHost+118/系统+25，完整Goal仍partial，见[A127](key-designs/hosted-work-custody-convergence.md)。

- A126：完整model Work配置寿命归原HarnessWork规划集成，Code保纯profile；Code−41/Core+71/系统+30，完整Goal仍partial，见[A126](key-designs/planning-work-configuration-custody-convergence.md)。

- A125：两平台expiry命名共享原Coding记录模块，四条真实调用链接通；Code/系统−24、Core0，完整Goal仍partial，见[A125](coding-convergence-system-cost-audit.md#a125两平台expiry命名同域去重)。

- A124：删除七个已退出主路且无消费者的私有薄壳，保留动态probe实际依赖；Code/系统−63、Core0，完整Goal仍partial，见[A124](key-designs/worker-history-responsibility-convergence.md#a124七个已退出主路的私有薄壳)。

- A123：完整无写入settings快照读取归原Config.store，复用原Resources消费器；Code−113/Core+158/系统+45，完整Goal仍partial，见[A123](key-designs/settings-snapshot-read-custody-convergence.md)。

- A122：完整Windows persisted-base读取/复读归原PackageProduct，Code−58/Core+107/系统+49；完整Goal仍partial，见[A122](key-designs/worker-history-responsibility-convergence.md#a122完整windows持久base读取与复读归原packageproduct)。

- A121：完整Windows live-stage重验证归原PackageProduct；Code−102/Core+111/系统+9，完整Goal仍partial，见[A121](key-designs/worker-history-responsibility-convergence.md#a121完整windows-live-stage验证归原packageproduct)。

- A120：完整Windows审批目录native创建与关闭归原Resources，Code−48/Core+59/系统+11；完整Goal仍partial，见[A120](key-designs/windows-approval-root-custody-convergence.md)。

- A118：POSIX完整收据持久事务归原ReceiptHistory，三个latest扫描合一；Code−45/Core+50/系统+5，完整Goal仍partial，见[A118](key-designs/worker-history-responsibility-convergence.md#a118收据持久事务与同义扫描收敛)。

- Authority: descriptive inventory；处置建议为 proposed。
- Design status: proposed，与[整体重构方案](coding-reconstruction-proposal.md)一同提交用户评审。
- Implementation status: partial；当前源码计量已刷新，建议处置不自动成为实施接受。
- Owner: Coding / shared-layer architecture；静态分析 Codex。
- 原审计基线：`739f947d6099257af1aec56ae587426d8cd8ec7d`；427 个 Python 文件、145,842 个物理行，含空行/注释/文档字符串。

A117完整Goal/Work来源冷读归原GoalStore集成（Code−83/Core+140/系统+57）；见[A117](key-designs/goal-work-source-custody-convergence.md)。
A116完整规划waiter/cache寿命归原Session（Code−77/Core+98/系统+21）；见[A116](key-designs/session-planning-slot-custody-convergence.md)。
A115完整Windows临时cutover目录归原Resources（Code−71/Core+91/系统+20）；见[A115](key-designs/windows-cutover-temporary-custody-convergence.md)。
A113捕获Product声明证据投影归原Session（Code−129/Core+157/系统+28）；见[A113](key-designs/product-selected-contribution-projection.md)。
A111两缓存temp发布程序合一（Code−20/Harness净+17/系统−3）；见[A111](key-designs/cache-publication-convergence.md)。
A109完整V2预检协调归原PackageProduct（Code−121/Core+140/系统+19）；见[A109](key-designs/worker-history-responsibility-convergence.md#a109完整-v2-预检复用原-packageproduct-history-协调)。
A107初始V1五流封口归原Publication并复用锁环（Code−125/Core+164/系统+39）；见[KD004 A107](key-designs/worker-history-responsibility-convergence.md#a107初始-v1-封口复用原-historypublication)。
A106历史读取Task/read/drain归原Session（Coding−49/Core+84/系统+35）；见[A106](key-designs/resume-history-task-custody-convergence.md)。
A105协调两项已接受Catalog消费者库存，生产增删0/全源SHA同；见[KD009 §24](key-designs/startup-session-assembly-convergence.md#24-a105协调两项已接受-catalog-消费者库存)。
A104完整native fallback归原Resources（Coding−110/Core+178/系统+68）；见[A104](key-designs/native-fallback-metadata-custody-convergence.md)。
A103完整普通孤儿恢复归原 Product（Coding−77/Core+121/系统+44）；见[A103](key-designs/ordinary-orphan-recovery-convergence.md)。
A101精确Task观察去重（Coding−14/系统−32）；见[KD004 A101](key-designs/owned-task-join-convergence.md#a101同一原模块的task观察操作去重)。
A100 scoped-model失败交接复用同Session custody（Coding+7/Core+29，非精简）；见[KD009 §23](key-designs/startup-session-assembly-convergence.md#23-a100scoped-model失败交接复用原session清理责任)。
A98完成构造后交付失败责任接通，bootstrap+20/Core+150，非精简；见[KD009 §22](key-designs/startup-session-assembly-convergence.md#22-a98完成构造后的session交付失败责任)。
A97配置Continuity退出重复迁移支路，Coding/系统均−12；不新增共享接口，原30项回归通过。
当前434个Python文件均重新计量并核SHA；原审计列与候选处置保留供追溯。当前行数包括已接通但尚待最终切片验证的源码；各批接受范围以执行记录为准。
A93完整Windows backend custody接入，Code−176/接收+312/系统+136；见[A93](key-designs/windows-backend-release-custody-convergence.md)。
A92复用原Continuity激活lease机制，Coding430源SHA/行数不变、系统减28；见[A92](key-designs/activation-lease-lifecycle-convergence.md)。
A91完整partial capture退出并修复full/reserved关闭异常链，Code−109/接收+137/系统+28；见[A91](key-designs/windows-stage-capture-custody-convergence.md#a91完整partial-capture与原生关闭区域)。
A90两Code receipt捕获体退出，原publication直接执行，Code−91/接收+71/系统−20；见[KD009 §21](key-designs/startup-session-assembly-convergence.md#21-a90原publication直接捕获完整receipt)。
A89 Reserved完整capture复用A88，同批保真实DTO寿命；Code减65/接收减7/系统减72，当前接受范围见[交付](key-designs/windows-stage-capture-custody-convergence.md#a89完整reserved捕获复用与共同寿命)。
A88完整stage capture归原PackageProduct，Code减90/接收加131/系统加41；见[交付](key-designs/windows-stage-capture-custody-convergence.md)。
A82核实全系统增长口径并退出无消费者私有history壳；当前成本见[审计](coding-convergence-system-cost-audit.md)。
A81完整delegated Goal Work/Session轮次交接已接通；Code保纯政策及真实类型；见[本片交付](key-designs/delegated-goal-session-convergence.md)。
A80完整canonical Catalog custody已接通，Code保实际类/政策/薄入口；见[本片交付](key-designs/canonical-transcript-catalog-custody-convergence.md)。
A79完整Product selected revision输入与Wheel bytes已接通，政策/实际DTO留Code；见[本片交付](key-designs/product-selected-revision-custody-convergence.md)。
A78完整Linux registered/crash恢复与cleanup evidence已接通；见[本片交付](key-designs/linux-worker-recovery-convergence.md)。
A77完整Linux history proof已接通，实际DTO/政策留Code；见[本片交付](key-designs/linux-worker-history-proof-convergence.md)。
A76完整备份拓扑存储归原PackageProduct，政策/实际DTO留Code；见[本片交付](key-designs/backup-topology-custody-convergence.md)。
A75 prepared-operation任务寿命归原Lifecycle，Code保领域准入与薄入口；见[本片交付](key-designs/prepared-operation-task-custody-convergence.md)。
A74三类payload恢复原接受范围见[交付记录](key-designs/worker-payload-recovery-convergence.md)。
A73审批协调原接受范围见[交付记录](key-designs/product-approval-closure-convergence.md)。
A72的[全量剩余职责与保留账](coding-responsibility-remaining-audit.md)按28组连接当前复用、产品保留语义与退出义务；继承K/R/M建议不作为最终处置或不可削减下界。

每个文件均纳入静态清点。C01–C28 的唯一职责、已有组件、Product 保留项和复用优先顺序见整体方案；“拆分”表示需要分离文件内混合职责，不表示整文件可下沉或可删除。原审计列和下方434文件的当前列均保留各自历史审计切点；它们不是此刻整个 Coding 的实时快照。C07 的最新112文件计量与具体处置以上方独立当前清单为准，不把旧列或旧 K/M 建议当作已完成或不可迁移证据。

处置缩写：K=保留领域能力/Profile；R=已共享的适配，直接复用；M=混合职责需按所属组拆分、复用后删旧体；B=共享桥接归正确集成层；E=根据支持/存量证据决定退出；V=先核实真实产品依赖再决定验证入口归位；C=保留已接受兼容转发。所有 M/B/E/V 均为候选，不是已实施状态。SHA 前12位用于定位证据，完整指纹与原始导入/AST 清单保留在产品树外。

在 `0971d2541` 按原 Git 基线 `739f947d` 对照路径，442 个不同记录覆盖
全部 427 个原始 Python 文件，另含 15 个后续登记文件。原表的行数、SHA 和
建议处置是历史字段。以下补注链接指向已经核对的现行所有者。整项处置仍需
复核缺少明确现行去向的 Worker、Package 与其他条目，并从生产入口验收。

| 文件（相对 Coding） | 组 | 原审计行 | 建议处置 | 建议 owner / 保留边界索引 | 原审计SHA | 当前行 | 当前SHA |
| --- | --- | ---: | --- | --- | --- | ---: | --- |
| [__init__.py](../../../../src/loushang/coding/__init__.py) | C06 | 196 | R/M | C06 其余根目录入口与策略 | d153befdc62a | 196 | d153befdc62a |
| [_apphost_canary_child.py](../../../../src/loushang/harness/_worker_probe_child.py) | C05 | 26 | V | C05 显式 canary 与作者验证入口 | b4d9235284d2 | 26 | b4d9235284d2 |
| [_apphost_canary_control.py](../../../../src/loushang/apphost/integrations/_explicit_canary_state.py) | C05 | 567 | V | C05 显式 canary 与作者验证入口 | a19ad5ec64ae | 419 | 797380586c2b |
| [_base_plugin.py](../../../../src/loushang/coding/composition/base_plugin.py) | C01 | 1,082 | M | A211完整managed选择/重放/lease/失败交接归原PM；保准入/领域plan/profile/薄构造 | 6a5ae1acb805 | 977 | 16b4cf4cb31f |
| [_base_plugin_owners.py](../../../../src/loushang/coding/composition/base_owners.py) | C01 | 554 | M | C01 启动、Plugin 与资源装配 | 73c87bc511e3 | 522 | 0efabd880955 |
| [_base_product_composition.py](../../../../src/loushang/coding/composition/base_product.py) | C01 | 747 | M | C01 启动、Plugin 与资源装配 | c9dc3724f32b | 618 | 21d4f06324e3 |
| [_capability_plugin_composition.py](../../../../src/loushang/coding/composition/capability_plugins.py) | C01 | 2,189 | M | A211完整managed选择/重放/lease/失败交接归原PM；保准入/领域plan/profile/薄构造 | bbff9d9b6834 | 1,661 | 8a54a7465f30 |
| [_capability_plugin_specs.py](../../../../src/loushang/coding/composition/capability_specs.py) | C01 | 103 | K | C01 启动、Plugin 与资源装配 | b2bceae8d220 | 103 | b2bceae8d220 |
| [_cleanup.py](../../../../src/loushang/harness/session/_cleanup.py) | C06 | 28 | R/M | C06 其余根目录入口与策略 | caf6c413edb5 | 6 | 15c1bd02b27e |
| [_external_data_product_composition.py](../../../../src/loushang/coding/composition/external_data.py) | C06 | 235 | R/M | C06 其余根目录入口与策略 | d8ff1ffebf39 | 235 | d8ff1ffebf39 |
| [_hosted_execution_work.py](../../../../src/loushang/apphost/integrations/session_control.py) | C02 | 133 | B | C02 托管与受管运行接入 | 0d4663c3d314 | 159 | bf96b8746e65 |
| [_hosted_goal_config.py](../../../../src/loushang/coding/hosted/_goal_config.py) | C02 | 58 | B | C02 托管与受管运行接入 | 349bf3d60a48 | 58 | 349bf3d60a48 |
| `_hosted_goal_work.py` | C02 | 183 | B | C02 托管与受管运行接入，现由 [AppHost](../../../../src/loushang/apphost/integrations/session_control.py) 承接 | a3e7095f4397 | 183 | a3e7095f4397 |
| [_hosted_method_config.py](../../../../src/loushang/coding/hosted/_method_config.py) | C02 | 100 | B | C02 托管与受管运行接入 | 4da687adf6e0 | 100 | 4da687adf6e0 |
| [_hosted_method_work.py](../../../../src/loushang/apphost/integrations/session_control.py) | C02 | 203 | B | C02 托管与受管运行接入 | 62e18f9b05e8 | 124 | fdf7fe211fef |
| [_hosted_repository_config.py](../../../../src/loushang/coding/hosted/_repository_config.py) | C02 | 114 | B | C02 托管与受管运行接入 | 72cc176f4c99 | 114 | 72cc176f4c99 |
| `_hosted_repository_work.py` | C02 | 218 | B | C02 托管与受管运行接入，现由 [HarnessWork](../../../../src/loushang/harnesswork/integrations/session_goal.py) 承接 | 7f15566e9445 | 218 | 7f15566e9445 |
| [_hosted_work_observation.py](../../../../src/loushang/apphost/integrations/_session_projection.py) | C02 | 53 | B | C02 托管与受管运行接入 | 1f704eb3af9e | 53 | 1f704eb3af9e |
| [_invocation_product_profile.py](../../../../src/loushang/coding/composition/invocation_profile.py) | C06 | 108 | K | C06 其余根目录入口与策略 | 9673507c092c | 108 | 9673507c092c |
| [_plugin_lifecycle.py](../../../../src/loushang/harness/session/plugin_lifecycle/_coding_lifecycle.py) | C01 | 2,176 | M | A207公开default完整事务归原PM；保profile/名义生命周期/原字段 | 051d5f64dab3 | 1,035 | 444ebb21a3e4 |
| [_plugin_owner_generations.py](../../../../src/loushang/harness/session/plugin_lifecycle/_coding_owner_generations.py) | C01 | 548 | M | C01 启动、Plugin 与资源装配 | e7fe9e4474dc | 301 | cca9ccac7744 |
| [_plugins/__init__.py](../../../../src/loushang/coding/_plugins/__init__.py) | C22 | 1 | K | C22 内置 Plugin 内容 | 32bed4a0499a | 1 | 32bed4a0499a |
| [_plugins/coding_arch_default/__init__.py](../../../../src/loushang/coding/_plugins/coding_arch_default/__init__.py) | C22 | 1 | K | C22 内置 Plugin 内容 | 0c496748db17 | 1 | 0c496748db17 |
| [_plugins/coding_arch_default/definition.py](../../../../src/loushang/coding/_plugins/coding_arch_default/definition.py) | C22 | 60 | K | C22 内置 Plugin 内容 | 3e95b07a5f4c | 60 | 3e95b07a5f4c |
| [_plugins/coding_base/__init__.py](../../../../src/loushang/coding/_plugins/coding_base/__init__.py) | C22 | 1 | K | C22 内置 Plugin 内容 | 39dbaf55f33f | 1 | 39dbaf55f33f |
| [_plugins/coding_lsp_default/__init__.py](../../../../src/loushang/coding/_plugins/coding_lsp_default/__init__.py) | C22 | 1 | K | C22 内置 Plugin 内容 | a1c04e3ef742 | 1 | a1c04e3ef742 |
| [_plugins/coding_lsp_default/definition.py](../../../../src/loushang/coding/_plugins/coding_lsp_default/definition.py) | C22 | 60 | K | C22 内置 Plugin 内容 | 40f1c97219d2 | 60 | 40f1c97219d2 |
| [_product_capability_plugin_composition.py](../../../../src/loushang/coding/composition/product_capability_plugins.py) | C01 | 781 | M | A213两preparation完整中性capture/lineage/失败close/recheck归原PackageProduct；保领域体/3root入口 | d6b4d65c94c5 | 700 | 036256ea579d |
| [_product_worker_canary.py](../../../../src/loushang/harness/worker/_product_attempt_lifecycle.py) | C05 | 1,323 | V | C05 显式 canary 与作者验证入口 | eab63edf23d0 | 854 | f47c7d90b1c9 |
| [_resource_catalog_adapter.py](../../../../src/loushang/coding/resources/catalog.py) | C01 | 1,094 | M | C01 启动、Plugin 与资源装配 | 2b8769dc3b26 | 445 | f18b7d57d369 |
| `_resource_catalog_shadow.py` | C01 | 52 | C | 旧 shadow 转发已退出（`99833bd8f`）。产品 Catalog 绑定见 [Coding](../../../../src/loushang/coding/resources/catalog.py)，整段准备与预览归 [Harness Catalog](../../../../src/loushang/harness/resource_catalog/bootstrap_projection.py)。 | e859f501846e | 52 | e859f501846e |
| [_resume_cleanup.py](../../../../src/loushang/coding/resume/_cleanup.py) | C03 | 54 | M | C03 Resume 与 SessionManager | 03dd4945aceb | 54 | 03dd4945aceb |
| [_tool_authority.py](../../../../src/loushang/coding/resources/tool_authority.py) | C01 | 42 | K | C01 启动、Plugin 与资源装配 | 47847151bc24 | 42 | 47847151bc24 |
| [_worker_tool_identity.py](../../../../src/loushang/coding/package/worker_tool_identity.py) | C06 | 5 | K | C06 其余根目录入口与策略 | c1b1add5e98b | 5 | c1b1add5e98b |
| [adapters/__init__.py](../../../../src/loushang/coding/adapters/__init__.py) | C12 | 3 | M | C12 Goal/Work/证据适配 | e9aba5aed4ae | 3 | e9aba5aed4ae |
| [adapters/_goal_calculator.py](../../../../src/loushang/coding/adapters/_goal_calculator.py) | C12 | 603 | M | C12 Goal/Work/证据适配 | e3f69a3c88e7 | 603 | e3f69a3c88e7 |
| [adapters/_goal_delegation.py](../../../../src/loushang/coding/adapters/_goal_delegation.py) | C12 | 520 | M | A81：原 Session/Work 集成；Code 政策/真实类型 | 3d3dfe7c8262 | 225 | a45d6029695f |
| `adapters/_goal_delegation_report.py` | C12 | 274 | M | 报告绑定已由 [HarnessWork 委派证据](../../../../src/loushang/harnesswork/integrations/delegation.py) 承接 | 1b5ce0b8df47 | 274 | 1b5ce0b8df47 |
| [adapters/_goal_driver.py](../../../../src/loushang/coding/adapters/_goal_driver.py) | C12 | 278 | M | C12 Goal/Work/证据适配 | 4a17c03e9382 | 278 | 4a17c03e9382 |
| [adapters/_goal_execution_context.py](../../../../src/loushang/coding/adapters/_goal_execution_context.py) | C12 | 179 | M | A81：原 Session history bridge；Code 纯选择/codec/证据 | 08589251e563 | 137 | 53775e67498c |
| [adapters/_goal_planning.py](../../../../src/loushang/coding/adapters/_goal_planning.py) | C12 | 259 | M | C12 Goal/Work/证据适配 | 76673cb27a92 | 259 | 76673cb27a92 |
| `adapters/_goal_planning_history.py` | C12 | 44 | M | 冷读规划 Transcript 已由 [HarnessWork Planning](../../../../src/loushang/harnesswork/integrations/planning.py) 承接 | 822452a59e18 | 44 | 822452a59e18 |
| [adapters/_goal_planning_limits.py](../../../../src/loushang/coding/adapters/_goal_planning_limits.py) | C12 | 99 | M | C12 Goal/Work/证据适配 | 6361118f9e51 | 99 | 6361118f9e51 |
| [adapters/_goal_planning_response.py](../../../../src/loushang/harnesswork/integrations/planning.py) | C12 | 45 | M | C12 Goal/Work/证据适配 | 7cdacc26a57b | 45 | 7cdacc26a57b |
| [adapters/_goal_planning_shared.py](../../../../src/loushang/coding/adapters/_goal_planning_shared.py) | C12 | 162 | M | C12 Goal/Work/证据适配 | ef707defac27 | 162 | ef707defac27 |
| `adapters/_goal_planning_work.py`（已退役） | C12 | 237 | M | 旧 planning Work 门面已退出（`6e1a6c3cf`）。[HarnessWork Planning](../../../../src/loushang/harnesswork/integrations/planning.py) 持有 Work 的准备和报告发布。 | 35d41406b91d | 196 | 028fb43095cb |
| [adapters/_goal_proposal.py](../../../../src/loushang/coding/adapters/_goal_proposal.py) | C12 | 220 | M | C12 Goal/Work/证据适配 | e48b5eaef6cc | 220 | e48b5eaef6cc |
| [adapters/_goal_repository.py](../../../../src/loushang/coding/adapters/_goal_repository.py) | C12 | 1,423 | M | C12 Goal/Work/证据适配 | 945099f58eab | 1,423 | 945099f58eab |
| [adapters/_goal_repository_driver.py](../../../../src/loushang/harnesswork/integrations/_repository_verifier.py) | C12 | 155 | M | C12 Goal/Work/证据适配，原私有驱动入口已退出 | e4e6774a9f1e | 155 | e4e6774a9f1e |
| `adapters/_goal_repository_hosted_task.py` | C12 | 191 | M | Hosted 和本地共用 [Coding Repository Task](../../../../src/loushang/coding/adapters/_goal_repository_task.py) 的任务政策（`591eed317`）。 | 643a69c015b0 | 191 | 643a69c015b0 |
| `adapters/_goal_repository_review.py` | C12 | 162 | M | 原审核约束已并入 [Coding Repository Task](../../../../src/loushang/coding/adapters/_goal_repository_task.py)，Hosted 和本地取同一政策（`591eed317`）。 | fe9c7a2a1ff5 | 162 | fe9c7a2a1ff5 |
| [adapters/_goal_repository_task.py](../../../../src/loushang/coding/adapters/_goal_repository_task.py) | C12 | 115 | M | C12 Goal/Work/证据适配 | d129c11e56ba | 97 | 259ee96c32e8 |
| [adapters/_goal_store.py](../../../../src/loushang/harnesswork/integrations/goal_store.py) | C12 | 138 | M | F06 / G03：HarnessWork 集成；原路径/锁身份保留 | accbdcd03f3f | 35 | cbf3ea092858 |
| [adapters/_goal_work_sources.py](../../../../src/loushang/coding/adapters/_goal_work_sources.py) | C12 | 195 | M | C12 Goal/Work/证据适配 | 14d63c19232f | 112 | 66c91f653536 |
| [adapters/_verification_work.py](../../../../src/loushang/coding/adapters/_verification_work.py) | C12 | 478 | M | Bash完整执行/结构化异常回收归Session；Code保报告、证据与判定 | 8355b66c521d | 439 | 2a9e7ba58d5a |
| [adapters/_work_evidence.py](../../../../src/loushang/coding/adapters/_work_evidence.py) | C12 | 192 | M | C12 Goal/Work/证据适配 | d0579ea163ef | 192 | d0579ea163ef |
| [adapters/goal.py](../../../../src/loushang/coding/adapters/goal.py) | C12 | 878 | M | A187：原Session Goal资源寿命；Code保政策/SDK薄绑定 | 3f8e359671ac | 795 | 8ecc09187092 |
| [adapters/harnesswork.py](../../../../src/loushang/coding/adapters/harnesswork.py) | C12 | 105 | M | C12 Goal/Work/证据适配 | c43b30887df2 | 105 | c43b30887df2 |
| [adapters/interactive_goal.py](../../../../src/loushang/coding/adapters/interactive_goal.py) | C12 | 672 | M | C12 Goal/Work/证据适配 | 6865ef185846 | 645 | 42ca2578936c |
| [agent_invocation.py](../../../../src/loushang/coding/adapters/agent_invocation.py) | C06 | 281 | R/M | C06 其余根目录入口与策略 | 45486aa4b4c8 | 281 | 45486aa4b4c8 |
| [apphost_canary.py](../../../../src/loushang/apphost/integrations/_coding_explicit_canary.py) | C05 | 1,012 | V | C05 显式 canary 与作者验证入口 | 002123d7d46b | 1,012 | 002123d7d46b |
| [apphost_composition.py](../../../../src/loushang/apphost/integrations/_coding_explicit_composition.py) | C02 | 583 | B | C02 托管与受管运行接入 | 2531999d9cf0 | 566 | 4d1083d814c4 |
| [apphost_product.py](../../../../src/loushang/apphost/integrations/_coding_explicit_product.py) | C02 | 484 | B | C02 托管与受管运行接入 | 712657197d86 | 484 | 712657197d86 |
| [appservice_adapter.py](../../../../src/loushang/apphost/integrations/session_control.py) | C02 | 470 | B | C02 托管与受管运行接入 | dbd6fc69114a | 230 | 98d7ba4573c1 |
| [arch/__init__.py](../../../../src/loushang/coding/arch/__init__.py) | C14 | 79 | K/M | C14 Arch Capability | d13ca5375d94 | 79 | d13ca5375d94 |
| [arch/__main__.py](../../../../src/loushang/coding/arch/__main__.py) | C14 | 8 | K/M | C14 Arch Capability | bad84da03694 | 8 | bad84da03694 |
| [arch/_plugin_tool_owner.py](../../../../src/loushang/coding/arch/_plugin_tool_owner.py) | C14 | 287 | K/M | A208完整reserved准入/绑定/capture共用原Session；保Arch工具内容/typed facade | 35ebdbcbe510 | 113 | 86a670c20380 |
| [arch/_provider_api.py](../../../../src/loushang/coding/arch/_provider_api.py) | C14 | 614 | K/M | C14 Arch Capability | 894181936fa4 | 599 | be32b58bb2f6 |
| `arch/cache.py`（已退役） | C14 | 454 | K/M | 原 cache 门面退出（`f6be2a479`）。[Harness Import Graph](../../../../src/loushang/harness/tools/workspace/import_graph/cache.py) 持有缓存。 | e0fa8e9c4abc | 434 | a6469e39b041 |
| `arch/cli.py`（已退役） | C14 | 193 | K/M | 原 CLI 门面退出（`f6be2a479`）。Coding 模块入口复用 [Harness Import Graph CLI](../../../../src/loushang/harness/cli/import_graph.py)。 | a2b034e7e325 | 193 | a2b034e7e325 |
| [arch/import_graph.py](../../../../src/loushang/harness/tools/workspace/import_graph/analysis.py) | C14 | 672 | K/M | C14 Arch Capability | d48e06875474 | 672 | d48e06875474 |
| [arch/model.py](../../../../src/loushang/harness/tools/workspace/import_graph/model.py) | C14 | 148 | K/M | C14 Arch Capability | 06b684585ff3 | 148 | 06b684585ff3 |
| [arch/providers/__init__.py](../../../../src/loushang/harness/tools/workspace/import_graph/providers/__init__.py) | C14 | 13 | K/M | C14 Arch Capability | eba65e0ae1cd | 13 | eba65e0ae1cd |
| [arch/providers/base.py](../../../../src/loushang/harness/tools/workspace/import_graph/providers/base.py) | C14 | 31 | K/M | C14 Arch Capability | 6e8becb3b60b | 31 | 6e8becb3b60b |
| [arch/providers/python.py](../../../../src/loushang/harness/tools/workspace/import_graph/providers/python.py) | C14 | 876 | K/M | C14 Arch Capability | d9bcabaa1b18 | 876 | d9bcabaa1b18 |
| [arch/tool.py](../../../../src/loushang/coding/arch/tool.py) | C14 | 367 | K/M | C14 Arch Capability | 0bf68940fd9a | 367 | 0bf68940fd9a |
| [arch/tool_pack.py](../../../../src/loushang/coding/arch/tool_pack.py) | C14 | 38 | K/M | C14 Arch Capability | 502440220923 | 38 | 502440220923 |
| [bootstrap.py](../../../../src/loushang/coding/composition/bootstrap.py) | C01 | 3,531 | M | A214三路线全部root/preparation进度及outer消费归原Construction，保领域配置/工厂/选择 | ec4749c8f2f0 | 3,540 | a44dad412907 |
| [capabilities.py](../../../../src/loushang/coding/composition/capabilities.py) | C01 | 85 | K | C01 启动、Plugin 与资源装配 | 6153c385d06f | 85 | 6153c385d06f |
| [cli/__init__.py](../../../../src/loushang/coding/cli/__init__.py) | C11 | 23 | M | C11 CLI | 45c2b744f50c | 23 | 45c2b744f50c |
| [cli/__main__.py](../../../../src/loushang/coding/cli/__main__.py) | C11 | 91 | M | C11 CLI | b2450df4ae4a | 91 | b2450df4ae4a |
| [cli/apphost.py](../../../../src/loushang/coding/cli/apphost.py) | C11 | 162 | M | C11 CLI | 63d7b82c3af7 | 162 | 63d7b82c3af7 |
| [cli/application.py](../../../../src/loushang/coding/cli/application.py) | C11 | 1,697 | M | C11 CLI | d1e825842391 | 1,697 | d1e825842391 |
| [cli/args.py](../../../../src/loushang/coding/cli/args.py) | C11 | 310 | M | C11 CLI | 9eab2abc4a86 | 310 | 9eab2abc4a86 |
| `cli/composition_choice.py` | C11 | 23 | M | 组合选择复用 [Harness Session Package Startup Profile](../../../../src/loushang/harness/session/bootstrap_construction.py) | 65b964f0c258 | 23 | 65b964f0c258 |
| [cli/hosted.py](../../../../src/loushang/coding/cli/hosted.py) | C11 | 290 | M | C11 CLI | a12baab90a66 | 288 | 1e52959ea9b6 |
| [cli/hosted_client.py](../../../../src/loushang/coding/cli/hosted_client.py) | C11 | 377 | M | C11 CLI | ffa77827a460 | 261 | 4635675c3223 |
| [cli/lmux.py](../../../../src/loushang/coding/cli/lmux.py) | C11 | 116 | M | C11 CLI | cfdba2301a17 | 137 | 9249a2f70008 |
| [cli/lmux_command.py](../../../../src/loushang/coding/cli/lmux_command.py) | C11 | 811 | M | A205完整run/close/probe/native寿命归原AppHost；保准入/选择/输出/UI/原Runner桥 | 90fe9fa9ddde | 682 | 5bb7b64698d5 |
| `cli/lmux_stop_all.py` | C11 | 125 | M | 旧转发已退出。停止批次、结清和报告归 [AppHost Managed Mux](../../../../src/loushang/apphost/integrations/_managed_mux_command.py)（`79ff026ef`）。 | 6a8803894cd7 | 34 | 35c0b12cb94d |
| [cli/lsp.py](../../../../src/loushang/coding/cli/application.py) | C11 | 195 | M | C11 CLI | 33f4858fe709 | 195 | 33f4858fe709 |
| [cli/multiagent.py](../../../../src/loushang/coding/cli/application.py) | C11 | 295 | M | C11 CLI | 234f559b7d09 | 295 | 234f559b7d09 |
| [cli/multiagent_scripted.py](../../../../src/loushang/harness/cli/_multiagent_scripted.py) | C11 | 148 | M | C11 CLI | 7b8d699abde1 | 148 | 7b8d699abde1 |
| [cli/mux.py](../../../../src/loushang/coding/cli/mux.py) | C11 | 258 | M | C11 CLI | e3e2a04252c2 | 277 | 35b741d76572 |
| [cli/package_cutover.py](../../../../src/loushang/coding/cli/package_cutover.py) | C11 | 976 | M | A158四条review准备/重开去重；保原CLI语法、准入及排除路线 | 5f42a0f9e1ad | 917 | 66c448193246 |
| [cli/package_gc.py](../../../../src/loushang/coding/cli/package_gc.py) | C11 | 391 | M | C11 CLI | 3eb85096303e | 391 | 3eb85096303e |
| [cli/package_repair.py](../../../../src/loushang/coding/cli/package_repair.py) | C11 | 72 | M | C11 CLI | 0b70bee5c48d | 72 | 0b70bee5c48d |
| [cli/package_worker_native.py](../../../../src/loushang/coding/cli/package_worker_native.py) | C11 | 1,098 | M | C11 CLI | 1799d915325a | 936 | 363ff019b49c |
| [cli/package_worker_windows_candidate.py](../../../../src/loushang/coding/cli/package_worker_windows_candidate.py) | C11 | 874 | M | C11 CLI | 0a0fa4aa42dc | 732 | 51d4a564265e |
| [cli/plugin_private_data.py](../../../../src/loushang/coding/cli/plugin_private_data.py) | C11 | 586 | M | C11 CLI | a0894741f81c | 583 | e9d97da046c4 |
| [cli/profile.py](../../../../src/loushang/coding/cli/profile.py) | C11 | 248 | M | C11 CLI | f05b8d2e1e2e | 248 | f05b8d2e1e2e |
| [cli/screen_startup.py](../../../../src/loushang/coding/cli/screen_startup.py) | C11 | 221 | M | C11 CLI | 4cc56d5f3535 | 221 | 4cc56d5f3535 |
| [cli/startup_route.py](../../../../src/loushang/coding/cli/startup_route.py) | C11 | 98 | M | C11 CLI | 5e25af44d94c | 98 | 5e25af44d94c |
| [cli/workspace.py](../../../../src/loushang/coding/cli/application.py) | C11 | 223 | M | C11 CLI | 556e0e0687b0 | 223 | 556e0e0687b0 |
| [compaction/__init__.py](../../../../src/loushang/coding/compaction/__init__.py) | C19 | 7 | R/K | C19 压缩 profile/适配 | 43cc3ac4596a | 7 | 43cc3ac4596a |
| [compaction/adapter.py](../../../../src/loushang/coding/compaction/profiles.py) | C19 | 139 | R/K | C19 压缩 profile/适配 | 1833247b5ad2 | 139 | 1833247b5ad2 |
| `compaction/evaluation.py` | C19 | 28 | R/K | 旧求值适配已退出（`59e2d69fb`）。Coding 的回归输入使用 [Harness Summary Evaluator](../../../../src/loushang/harness/context/summary_evaluation.py)。 | 58bf56e8ae92 | 28 | 58bf56e8ae92 |
| [compaction/profiles.py](../../../../src/loushang/coding/compaction/profiles.py) | C19 | 266 | K | C19 压缩 profile/适配 | 5325b9284b25 | 266 | 5325b9284b25 |
| [composition_provenance.py](../../../../src/loushang/coding/composition/provenance.py) | C01 | 214 | M | C01 启动、Plugin 与资源装配 | 30a8b59d8d49 | 214 | 30a8b59d8d49 |
| [composition_sets.py](../../../../src/loushang/coding/composition/sets.py) | C01 | 236 | M | C01 启动、Plugin 与资源装配 | e77cb0ebf1e1 | 236 | e77cb0ebf1e1 |
| [continuity.py](../../../../src/loushang/harness/session/_coding_continuity_lifetime.py) | C04 | 1,555 | M | A174完整composition/reservation/Task/identity-delete寿命归原Continuity；Code保领域provider/DTO及profile | cb0943f7d549 | 1,212 | 8116020c9b74 |
| [continuity_bootstrap.py](../../../../src/loushang/coding/composition/continuity.py) | C04 | 1,622 | M | C04 Continuity | acbe4067566c | 1,597 | 42e150efd7e9 |
| [control/__init__.py](../../../../src/loushang/coding/control/__init__.py) | C26 | 39 | R/K | C26 配置兼容导出与路径 | 6bbbc65acf54 | 39 | 6bbbc65acf54 |
| [control/settings_store.py](../../../../src/loushang/coding/control/settings_store.py) | C26 | 13 | K | C26 配置兼容导出与路径 | ff84662c1150 | 13 | ff84662c1150 |
| [diagnostics/__init__.py](../../../../src/loushang/coding/diagnostics/__init__.py) | C20 | 5 | R/K | C20 诊断 profile/呈现 | dbec8c0a2694 | 5 | dbec8c0a2694 |
| [diagnostics/debug_status.py](../../../../src/loushang/coding/diagnostics/debug_status.py) | C20 | 82 | R/K | C20 诊断 profile/呈现 | fad18deb8fe6 | 82 | fad18deb8fe6 |
| [diagnostics/profile.py](../../../../src/loushang/coding/diagnostics/profile.py) | C20 | 146 | R/K | C20 诊断 profile/呈现 | 67f11d759370 | 146 | 67f11d759370 |
| [domain/__init__.py](../../../../src/loushang/coding/domain/__init__.py) | C25 | 23 | R/K | C25 Method Domain 与兼容入口 | a8392e2f5beb | 23 | a8392e2f5beb |
| [domain/app.py](../../../../src/loushang/coding/domain/app.py) | C25 | 45 | R/K | C25 Method Domain 与兼容入口 | 2c0beb794397 | 45 | 2c0beb794397 |
| `domain/work.py` | C25 | 4 | C | 旧导入已退出，产品 Work 绑定见 [Coding Work Profile](../../../../src/loushang/coding/adapters/harnesswork.py) | 8bd57b6f20b2 | 4 | 8bd57b6f20b2 |
| [embedded_resume.py](../../../../src/loushang/harness/session/agent_product_runtime.py) | C03 | 390 | M | C03 Resume 与 SessionManager | cc89c231ae8e | 390 | cc89c231ae8e |
| [extension_author.py](../../../../src/loushang/coding/authoring/extension.py) | C05 | 366 | V | C05 显式 canary 与作者验证入口 | cee4f5980761 | 366 | cee4f5980761 |
| [hosted_application.py](../../../../src/loushang/coding/hosted/application.py) | C02 | 932 | B | C02 托管与受管运行接入 | 391f0fc90f4b | 762 | d79e15a8de58 |
| [hosted_bootstrap.py](../../../../src/loushang/coding/hosted/bootstrap.py) | C02 | 316 | B | C02 托管与受管运行接入 | 20d1a3e2578e | 313 | 3d00de7b8a94 |
| [hosted_catalog.py](../../../../src/loushang/coding/hosted/catalog.py) | C02 | 1,221 | B | C02 托管与受管运行接入 | 1a07a14c6e43 | 969 | 81bf0b2d9236 |
| [hosted_continuity.py](../../../../src/loushang/coding/hosted/continuity.py) | C02 | 308 | B | C02 托管与受管运行接入 | b714d619b52d | 171 | 835827c3ad58 |
| [hosted_execution.py](../../../../src/loushang/coding/hosted/execution.py) | C02 | 265 | B | C02 托管与受管运行接入 | 434428f1690d | 354 | bcb7cd4b1239 |
| [hosted_goal.py](../../../../src/loushang/coding/hosted/goal.py) | C02 | 216 | B | C02 托管与受管运行接入 | 19f9feb3b57a | 216 | 19f9feb3b57a |
| [hosted_goal_application.py](../../../../src/loushang/coding/hosted/goal_application.py) | C02 | 70 | B | C02 托管与受管运行接入 | 9523349199f1 | 70 | 9523349199f1 |
| [hosted_local.py](../../../../src/loushang/coding/hosted/local.py) | C02 | 402 | B | C02 托管与受管运行接入 | b4c35194f8f2 | 214 | a4a8a05a4379 |
| [hosted_method.py](../../../../src/loushang/coding/hosted/method.py) | C02 | 138 | B | C02 托管与受管运行接入 | 3413931a783f | 138 | 3413931a783f |
| [hosted_method_application.py](../../../../src/loushang/coding/hosted/method_application.py) | C02 | 52 | B | C02 托管与受管运行接入 | df02bc67924c | 52 | df02bc67924c |
| [hosted_resume.py](../../../../src/loushang/coding/hosted/resume.py) | C02 | 709 | B | A217共用完整审批展示/撤回；保原map接入与reply/close政策 | 4d862cfad9ec | 711 | ce257b6e2b45 |
| [hosted_session.py](../../../../src/loushang/coding/hosted/session.py) | C02 | 598 | B | A217共用完整审批展示/撤回；保原map接入与reply/close政策 | 24f236328066 | 702 | 436bccc12c7a |
| [interaction/__init__.py](../../../../src/loushang/coding/interaction/__init__.py) | C18 | 1 | K/M | C18 交互命令与预热 | b9cd83b1e2d9 | 1 | b9cd83b1e2d9 |
| [interaction/goal.py](../../../../src/loushang/coding/interaction/goal.py) | C18 | 287 | K/M | F07：公共观察/控制；保留命令语义 | c780d0713b77 | 287 | c780d0713b77 |
| [interaction/resume_history.py](../../../../tests/coding/test_ui_resume_history.py) | C18 | 335 | K/M | 旧 Screen 转发已退出。现行交互用 [HarnessTUI 会话入口](../../../../src/loushang/harnesstui/conversation/agent_application.py)（`22008ece7`）。 | e454b90d7f61 | 335 | e454b90d7f61 |
| [interaction/sdk_warmup.py](../../../../src/loushang/harnesstui/conversation/agent_application.py) | C18 | 184 | K/M | C18 交互命令与预热 | d2b83176982e | 101 | aaad677cc3c5 |
| [interaction/settings_profile.py](../../../../src/loushang/coding/interaction/settings_profile.py) | C18 | 67 | K | C18 交互命令与预热 | 2ec5e1e25f9b | 67 | 2ec5e1e25f9b |
| [lsp/__init__.py](../../../../src/loushang/coding/lsp/__init__.py) | C13 | 119 | K/M | C13 LSP Capability | e3447984912e | 119 | e3447984912e |
| [lsp/_deferred_generation.py](../../../../src/loushang/coding/lsp/_deferred_generation.py) | C13 | 331 | K/M | C13 LSP Capability | 1eb9c229a6c2 | 331 | 1eb9c229a6c2 |
| `lsp/_plugin_opt_in.py` | C13 | 315 | K/M | 独立 LSP 装配已退出。现行 [Coding Session](../../../../src/loushang/coding/session/agent_session.py) 提供产品声明，由 [Harness Session](../../../../src/loushang/harness/session/bootstrap_construction.py) 装配（`08df69946`）。 | 9c48ade1a4bb | 315 | 9c48ade1a4bb |
| [lsp/_plugin_tool_owner.py](../../../../src/loushang/coding/lsp/_plugin_tool_owner.py) | C13 | 292 | K/M | A208完整reserved准入/绑定/capture共用原Session；保LSP工具内容/typed facade | cf2683d4d40d | 118 | 51ceab9e7509 |
| [lsp/_provider_api.py](../../../../src/loushang/coding/lsp/_provider_api.py) | C13 | 528 | K/M | C13 LSP Capability | 3c4dd6977507 | 502 | 80ec8935588f |
| [lsp/binding.py](../../../../src/loushang/harness/workspace/process/_lsp_binding.py) | C13 | 157 | K/M | C13 LSP Capability | b55f56930d77 | 157 | b55f56930d77 |
| [lsp/catalog.py](../../../../src/loushang/harness/workspace/process/_lsp_catalog.py) | C13 | 30 | K/M | C13 LSP Capability | 512fe3eee1e4 | 30 | 512fe3eee1e4 |
| [lsp/client.py](../../../../src/loushang/harness/workspace/process/_lsp_client.py) | C13 | 525 | K/M | A171完整stream/Future/Task/close归原Process组件，Code保LSP协议政策 | b15726b74e15 | 236 | 6d9cbc583e0b |
| [lsp/commands.py](../../../../src/loushang/harness/session/command_controller.py) | C13 | 161 | K/M | C13 LSP Capability | 065ec24aa53a | 161 | 065ec24aa53a |
| [lsp/definition_codec.py](../../../../src/loushang/harness/workspace/process/language_server_config.py) | C13 | 181 | K/M | C13 LSP Capability | 3d0bd53bb359 | 181 | 3d0bd53bb359 |
| [lsp/diagnostics.py](../../../../src/loushang/harness/workspace/process/_lsp_diagnostics.py) | C13 | 456 | K/M | C13 LSP Capability | 4fd63dad6f82 | 456 | 4fd63dad6f82 |
| [lsp/discovery.py](../../../../src/loushang/coding/lsp/discovery.py) | C13 | 491 | K/M | C13 LSP Capability | dc810b99f370 | 491 | dc810b99f370 |
| [lsp/documents.py](../../../../src/loushang/harness/workspace/process/_lsp_documents.py) | C13 | 157 | K/M | C13 LSP Capability | d677ac9e513e | 157 | d677ac9e513e |
| [lsp/model.py](../../../../src/loushang/harness/workspace/process/_lsp_model.py) | C13 | 313 | K/M | C13 LSP Capability | 7cbf95131318 | 313 | 7cbf95131318 |
| [lsp/ports.py](../../../../src/loushang/harness/workspace/process/_lsp_ports.py) | C13 | 32 | K/M | C13 LSP Capability | 74e987386c9d | 60 | 6f4674d4cfb7 |
| [lsp/positions.py](../../../../src/loushang/harness/workspace/process/_lsp_positions.py) | C13 | 104 | K/M | C13 LSP Capability | d5be36765f3c | 104 | d5be36765f3c |
| [lsp/runtime.py](../../../../src/loushang/harness/workspace/process/_lsp_runtime.py) | C13 | 165 | K/M | C13 LSP Capability | 8c28dd4d5a25 | 165 | 8c28dd4d5a25 |
| [lsp/selector.py](../../../../src/loushang/harness/workspace/process/_lsp_selector.py) | C13 | 217 | K/M | C13 LSP Capability | a2c5726dce90 | 217 | a2c5726dce90 |
| [lsp/status.py](../../../../src/loushang/harness/workspace/process/_lsp_status.py) | C13 | 62 | K/M | C13 LSP Capability | 7dddf17a5409 | 62 | 7dddf17a5409 |
| [lsp/supervisor.py](../../../../src/loushang/harness/workspace/process/_lsp_supervisor.py) | C13 | 441 | K/M | C13 LSP Capability | 24675a3ef20a | 325 | cb80bda9db90 |
| [lsp/tools.py](../../../../src/loushang/coding/lsp/tools.py) | C13 | 752 | K/M | C13 LSP Capability | 01c821d48cfa | 728 | 62414981154f |
| `managed_bootstrap.py`（已退役） | C02 | 149 | B | 旧转口退出（`3cab4dac0`）。[Coding Hosted](../../../../src/loushang/coding/hosted/bootstrap.py) 提供产品装配，由 [AppHost Continuity](../../../../src/loushang/apphost/integrations/_continuity_preparation.py) 准备托管请求。 | caf5eed49a10 | 150 | 64e4246db0a0 |
| [managed_catalog.py](../../../../src/loushang/coding/hosted/managed/catalog.py) | C02 | 301 | B | C02 托管与受管运行接入 | f59741d1cc8f | 228 | e392695cb5f3 |
| [managed_local.py](../../../../src/loushang/coding/hosted/managed/local.py) | C02 | 172 | B | C02 托管与受管运行接入 | 92b01ff32c7a | 182 | efdc0c98e6c7 |
| [managed_process.py](../../../../src/loushang/coding/hosted/managed/process.py) | C02 | 164 | B | C02 托管与受管运行接入 | 5d34ff8a9094 | 196 | 91aa6c3e2851 |
| [model_reasoning.py](../../../../src/loushang/harness/session/model_selection.py) | C06 | 68 | R/M | C06 其余根目录入口与策略 | c6b15f1173ea | 68 | c6b15f1173ea |
| [model_reasoning_tui.py](../../../../src/loushang/harnesstui/selection/binding.py) | C06 | 59 | R/M | C06 其余根目录入口与策略 | afb1a65f8e2d | 59 | afb1a65f8e2d |
| [model_selection.py](../../../../src/loushang/coding/interaction/model_selection.py) | C06 | 67 | R/M | C06 其余根目录入口与策略 | b60f807a5d06 | 67 | b60f807a5d06 |
| [model_selection_tui.py](../../../../src/loushang/harnesstui/selection/binding.py) | C06 | 90 | R/M | C06 其余根目录入口与策略 | ce44a3b0da1c | 90 | ce44a3b0da1c |
| [multiagent.py](../../../../src/loushang/coding/session/multiagent.py) | C06 | 504 | R/M | C06 其余根目录入口与策略 | a0763bed7060 | 504 | a0763bed7060 |
| [package_arch_private_cache.py](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/windows_snapshot_io.py) | C08 | 55 | M | C08 插件私有数据生命周期 | 9561cb995b7a | 20 | 0b03cd6d9e3a |
| [package_builtin_wheel.py](../../../../src/loushang/coding/package/builtin_wheel.py) | C10 | 676 | M | C10 包分发与 Product 管理 | 622f4c2d40a0 | 389 | 29f8ee890599 |
| [package_cutover_backup.py](../../../../src/loushang/harness/package_product/_coding_cutover_backup.py) | C09 | 147 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | d723f57d2696 | 73 | 5b22c9fd740b |
| [package_epoch_layout.py](../../../../src/loushang/harness/package_product/_coding_package_layout.py) | C09 | 301 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 7f63c4dc5354 | 301 | 80a7bc4edb73 |
| [package_external_data_wheel.py](../../../../src/loushang/harness/package_product/_coding_wheel_sources.py) | C10 | 462 | M | C10 包分发与 Product 管理 | ab860fc3d3c3 | 229 | 1df2fa2e71df |
| [package_external_dependency_wheel.py](../../../../src/loushang/harness/package_product/_coding_wheel_sources.py) | C10 | 581 | M | C10 包分发与 Product 管理 | 99b008eb9a09 | 308 | 0a262d4e15f5 |
| [package_external_worker_wheel.py](../../../../src/loushang/harness/package_product/_coding_wheel_sources.py) | C10 | 868 | M | C10 包分发与 Product 管理 | 1a621db19167 | 436 | eaf10b3c6f98 |
| [package_installation_private_data.py](../../../../src/loushang/harness/package_product/_coding_private_installation.py) | C08 | 674 | M | C08 插件私有数据生命周期 | f741b1286b3d | 328 | aaa4b44f76a3 |
| [package_legacy_binding_catalog.py](../../../../src/loushang/harness/package_product/_coding_wheel_sources.py) | C09 | 744 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 9ced8152a9dc | 391 | 90f0f002d54d |
| [package_legacy_builtin_acceptance.py](../../../../src/loushang/harness/package_product/_coding_legacy_builtin_acceptance.py) | C09 | 317 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | b8bbad381113 | 179 | 670e0503c7a9 |
| [package_legacy_builtin_adoption.py](../../../../src/loushang/harness/package_product/_coding_legacy_source_consumption.py) | C09 | 215 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 41bc0cee7ebc | 131 | ea03757601a1 |
| [package_legacy_builtin_review.py](../../../../src/loushang/harness/package_product/_coding_legacy_builtin_review.py) | C09 | 434 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 979f76f01b5e | 436 | 1dc190bcf1cd |
| [package_legacy_classification.py](../../../../src/loushang/harness/package_product/_coding_legacy_classification.py) | C09 | 203 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | efa857728df5 | 203 | efa857728df5 |
| [package_legacy_configured_source.py](../../../../src/loushang/harness/package_product/_coding_legacy_configured_source.py) | C09 | 93 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | d21c5f7d69c7 | 93 | d21c5f7d69c7 |
| [package_legacy_data_trust.py](../../../../src/loushang/harness/package_product/_coding_wheel_sources.py) | C09 | 40 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | eb60c67cd4e4 | 40 | eb60c67cd4e4 |
| [package_legacy_desired_evidence.py](../../../../src/loushang/harness/package_product/_coding_legacy_desired_evidence.py) | C09 | 108 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | f6e6e2f22d75 | 105 | 2c0e7a5e9a64 |
| [package_legacy_disabled_acceptance.py](../../../../src/loushang/harness/package_product/_coding_legacy_disabled_acceptance.py) | C09 | 374 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | cf9a32592c64 | 164 | 375495baf849 |
| [package_legacy_disabled_review.py](../../../../src/loushang/harness/package_product/_coding_legacy_disabled_review.py) | C09 | 184 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | c22756eedbd3 | 184 | c22756eedbd3 |
| [package_legacy_installation_inventory.py](../../../../src/loushang/harness/package_product/_coding_legacy_installation_inventory.py) | C09 | 514 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 95e2d383262d | 455 | e13d86044367 |
| [package_legacy_instance_evidence.py](../../../../src/loushang/harness/package_product/_coding_legacy_instance_evidence.py) | C09 | 94 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 6f8ef6768e31 | 59 | 6a1c025b9b69 |
| [package_legacy_local_acceptance.py](../../../../src/loushang/harness/package_product/_coding_legacy_local_acceptance.py) | C09 | 553 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | c9e2dd4611ce | 427 | fd300c65b72d |
| [package_legacy_local_adoption.py](../../../../src/loushang/harness/package_product/_coding_legacy_source_consumption.py) | C09 | 391 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 4520a048b922 | 338 | 93b843085b93 |
| `package_legacy_local_adoption_read.py` | C09 | 287 | E | 旧读门面退出（`545e1d908`）。[Harness Package Product](../../../../src/loushang/harness/package_product/_coding_legacy_source_consumption.py) 接管同一已批准来源的消费与重放。 | d610506d1d8d | 176 | 868951385b9f |
| `package_legacy_local_binding_owner.py` | C09 | 120 | E | 旧绑定门面退出（`545e1d908`）。已批准来源经 [原 Package 接纳路径](../../../../src/loushang/harness/package_product/_coding_legacy_source_consumption.py) 复用验证和发布。 | 31bf7110fa83 | 120 | 31bf7110fa83 |
| [package_legacy_local_installation.py](../../../../src/loushang/harness/package_product/_coding_legacy_source_consumption.py) | C09 | 464 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 18df309776e4 | 289 | 95747f5a623c |
| [package_legacy_local_wheel.py](../../../../src/loushang/harness/package_product/_coding_wheel_sources.py) | C09 | 273 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | e77caeeccbc1 | 95 | 526e3854b036 |
| [package_legacy_lock_evidence.py](../../../../src/loushang/harness/package_product/_coding_legacy_lock_evidence.py) | C09 | 186 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 78bfb61a21c1 | 183 | eb3f3a2ed5e5 |
| [package_legacy_operation_evidence.py](../../../../src/loushang/harness/package_product/_coding_legacy_operation_evidence.py) | C09 | 271 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 4e5551fa7c06 | 149 | 0642973de715 |
| `package_legacy_reacquisition.py` | C09 | 90 | E | 重复的来源再捕获视图退出（`b1e245c28`）。[Package Wheel 来源](../../../../src/loushang/harness/package_product/_coding_wheel_sources.py) 提供原有捕获机制。 | e7c83f8bf878 | 90 | e7c83f8bf878 |
| [package_legacy_removed_acceptance.py](../../../../src/loushang/harness/package_product/_coding_legacy_removed_acceptance.py) | C09 | 239 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 0b5a3f8f3390 | 153 | b4731a67c951 |
| [package_legacy_removed_adoption.py](../../../../src/loushang/harness/package_product/_coding_legacy_source_consumption.py) | C09 | 157 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 15d2f1b31525 | 127 | 8eb8cb2adcfe |
| [package_legacy_removed_review.py](../../../../src/loushang/harness/package_product/_coding_legacy_removed_review.py) | C09 | 800 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 4a989c4b6081 | 788 | 1bd5ab770d13 |
| [package_legacy_review.py](../../../../src/loushang/harness/package_product/_coding_legacy_review.py) | C09 | 460 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 14371b2b2cb2 | 409 | 546c8b961bc0 |
| [package_legacy_skill_cutover_admission.py](../../../../src/loushang/harness/package_product/_coding_legacy_source_evidence.py) | C09 | 594 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | bc855a8e6bb0 | 451 | cd6139b26bb7 |
| [package_legacy_snapshot_member.py](../../../../src/loushang/harness/package_product/_coding_legacy_snapshot_member.py) | C09 | 198 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | d86ab52e1964 | 133 | 0eda2b5af788 |
| [package_legacy_source_consumption.py](../../../../src/loushang/harness/package_product/_coding_legacy_source_consumption.py) | C09 | 400 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 362fb2103c5f | 172 | dc511c7c1b86 |
| [package_legacy_source_evidence.py](../../../../src/loushang/harness/package_product/_coding_legacy_source_evidence.py) | C09 | 142 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 3fc875a324a0 | 140 | 200468832d50 |
| [package_legacy_windows_receipt.py](../../../../src/loushang/harness/resources/packages/plugin_lifecycle/_windows_product_receipt.py) | C09 | 289 | E | 原私有 Receipt IO；保产品错误／限额与具名 late rename 端口，C07相关适配+4 | ebb5b40e0b99 | 71 | ae07a3d2378e |
| [package_pre_b_snapshot.py](../../../../src/loushang/harness/package_product/_coding_legacy_snapshot_member.py) | C09 | 448 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | bf7cef184eb2 | 380 | ca99c2e4e267 |
| [package_private_data_backup.py](../../../../src/loushang/harness/package_product/_coding_posix_private_archive.py) | C08 | 645 | M | C08 插件私有数据生命周期 | 233a09f3c323 | 275 | 5a136214a5d7 |
| [package_private_data_backup_expiry.py](../../../../src/loushang/harness/package_product/_coding_posix_private_expiry.py) | C08 | 439 | M | C08 插件私有数据生命周期 | 91576e5df2d4 | 275 | baca476c0061 |
| package_private_data_backup_expiry_journal.py | C08 | 365 | M | 记录与具名 Journal 由 [Plugin Management](../../../../src/loushang/harness/plugin_management/_arch_private_data_records.py) 提供，操作由 [Package Product](../../../../src/loushang/harness/package_product/_coding_posix_private_expiry.py) 执行。 | 6a30e4025bcd | 190 | de96a7fc13d5 |
| [package_private_data_backup_expiry_records.py](../../../../src/loushang/harness/package_product/_coding_private_retention.py) | C08 | 298 | M | C08 插件私有数据生命周期 | 4f3587739ef2 | 274 | a801a08a3bf1 |
| [package_private_data_backup_records.py](../../../../src/loushang/harness/package_product/_coding_private_backup_records.py) | C08 | 115 | M | C08 插件私有数据生命周期 | d5b20131323e | 223 | 439eeef6636c |
| [package_private_data_backup_sdk.py](../../../../src/loushang/harness/package_product/_coding_posix_private_sdk.py) | C08 | 338 | M | C08 插件私有数据生命周期 | 54d135a1e6f1 | 326 | ad1bec9668f9 |
| [package_private_data_deletion_journal.py](../../../../src/loushang/harness/package_product/_coding_posix_private_deletion_journal.py) | C08 | 403 | M | C08 插件私有数据生命周期 | ab35480c5292 | 132 | 5ebeb8d87ff9 |
| [package_private_data_deletion_owner.py](../../../../src/loushang/harness/package_product/_coding_posix_private_deletion.py) | C08 | 335 | M | C08 插件私有数据生命周期 | 128575d2bb6a | 167 | 27153a9126a6 |
| [package_private_data_deletion_preview.py](../../../../src/loushang/harness/package_product/_coding_private_snapshot.py) | C08 | 360 | M | C08 插件私有数据生命周期 | 7ba10c207e55 | 158 | dda1cdf96e64 |
| [package_private_data_read_owner.py](../../../../src/loushang/harness/package_product/_coding_posix_private_read.py) | C08 | 420 | M | C08 插件私有数据生命周期 | 305ec56336c6 | 278 | 02e9151f6a13 |
| [package_private_data_restore.py](../../../../src/loushang/harness/package_product/_coding_posix_private_restore.py) | C08 | 536 | M | C08 插件私有数据生命周期 | d77777f3e7f2 | 366 | 12787d1d244b |
| package_private_data_restore_confirmation.py | C08 | 326 | M | 具名确认及 Journal 在 [Plugin Management](../../../../src/loushang/harness/plugin_management/_arch_private_data_records.py)，恢复事务由 [Package Product](../../../../src/loushang/harness/package_product/_coding_posix_private_restore.py) 执行。 | 84f44f1155d4 | 249 | fc7c6cc8285e |
| package_private_data_restore_journal.py | C08 | 364 | M | 具名持久事件绑定在 [Plugin Management](../../../../src/loushang/harness/plugin_management/_arch_private_data_records.py)，复用 [既有恢复 Journal](../../../../src/loushang/harness/plugin_management/private_data_restore_journal.py)。 | 9d6aea123669 | 192 | 75c1d9a0b286 |
| package_private_data_restore_records.py | C08 | 93 | M | 实际存量计划和结果类型由 [Plugin Management](../../../../src/loushang/harness/plugin_management/_arch_private_data_records.py) 提供，保留原产品记录形状。 | 23f5fb8d03a7 | 81 | c4e3b3002ffd |
| package_private_data_windows_archive_snapshot.py | C08 | 254 | M | 转发退出（`52ab1f95d`）。具名快照在 [Plugin Management](../../../../src/loushang/harness/plugin_management/_arch_private_data_records.py)，由 [Package Product](../../../../src/loushang/harness/package_product/_coding_windows_private_archive.py) 持有原生读取。 | 4c1ca1208e7b | 123 | bec6862c333f |
| [package_private_data_windows_backup.py](../../../../src/loushang/harness/package_product/_coding_windows_private_archive.py) | C08 | 906 | M | A210完整GC/目录/历史证据读取归原PackageProduct；保DTO/构造/命名/hash薄绑定 | 6e8471c49953 | 231 | ff188c9b6840 |
| [package_private_data_windows_backup_client.py](../../../../src/loushang/harness/package_product/_coding_windows_private_sdk.py) | C08 | 344 | M | C08 插件私有数据生命周期 | 602a215d2e2d | 344 | 602a215d2e2d |
| [package_private_data_windows_backup_expiry_journal.py](../../../../src/loushang/harness/package_product/_coding_windows_private_expiry_journal.py) | C08 | 427 | M | C08 插件私有数据生命周期 | 2f103b9d42fa | 314 | c81ff731f872 |
| [package_private_data_windows_backup_expiry_owner.py](../../../../src/loushang/harness/package_product/_coding_windows_private_expiry.py) | C08 | 446 | M | C08 插件私有数据生命周期 | da3e5ffd2289 | 81 | 1bfcfe7f6a80 |
| [package_private_data_windows_backup_expiry_preview.py](../../../../src/loushang/harness/package_product/_coding_windows_private_expiry_preview.py) | C08 | 178 | M | C08 插件私有数据生命周期 | 6c62ff896dab | 164 | 47ac46b1ce06 |
| `package_private_data_windows_backup_expiry_recovery.py`（已删除） | C08 | 164 | M | 旧转发退出（`52ab1f95d`）。现行 [Windows 过期事务](../../../../src/loushang/harness/package_product/_coding_windows_private_expiry_journal.py) 持有原恢复权威复核。 | 7692f6b5e893 | 140 | 00b06e0a9851 |
| [package_private_data_windows_confirmation.py](../../../../src/loushang/harness/package_product/_coding_windows_private_confirmation.py) | C08 | 233 | M | C08 插件私有数据生命周期 | 9b8a4c5cd029 | 216 | a622a29f0ae8 |
| [package_private_data_windows_deletion_journal.py](../../../../src/loushang/harness/package_product/_coding_windows_private_deletion_journal.py) | C08 | 652 | M | C08 插件私有数据生命周期 | d05609ed7651 | 337 | b38c2eaf3803 |
| [package_private_data_windows_deletion_owner.py](../../../../src/loushang/harness/package_product/_coding_windows_private_deletion.py) | C08 | 418 | M | C08 插件私有数据生命周期 | effd9ee759e0 | 156 | 8a90257f6c98 |
| [package_private_data_windows_preview.py](../../../../src/loushang/harness/package_product/_coding_windows_private_target.py) | C08 | 353 | M | C08 插件私有数据生命周期 | d9b75263091f | 171 | bfc6bb4cae47 |
| [package_private_data_windows_restore_journal.py](../../../../src/loushang/harness/package_product/_coding_windows_private_restore_journal.py) | C08 | 835 | M | C08 插件私有数据生命周期 | 4e8b33f4c7f3 | 353 | 8630a14cd662 |
| [package_private_data_windows_restore_owner.py](../../../../src/loushang/harness/package_product/_coding_windows_private_restore.py) | C08 | 356 | M | C08 插件私有数据生命周期 | 82a4b6a69415 | 79 | 036ae65f6ea7 |
| [package_private_data_windows_restore_preview.py](../../../../src/loushang/harness/package_product/_coding_windows_private_restore_preview.py) | C08 | 180 | M | C08 插件私有数据生命周期 | e4845513e143 | 143 | 6b6f42f0070b |
| [package_product_backup_types.py](../../../../src/loushang/harness/package_product/_coding_backup_topology.py) | C08 | 259 | M | C08 插件私有数据生命周期 | 6ddc9d882c1c | 207 | d2dd305ee9f8 |
| [package_product_cli.py](../../../../src/loushang/coding/cli/application.py) | C10 | 467 | M | C10 包分发与 Product 管理 | 99e20c686e5f | 467 | 99e20c686e5f |
| [package_product_management_cli.py](../../../../src/loushang/harness/cli/_coding_plugin_management.py) | C10 | 548 | M | C10 包分发与 Product 管理 | fa812374945e | 539 | ce7c00c33ddb |
| [package_product_preview.py](../../../../src/loushang/coding/package/product_preview.py) | C10 | 668 | M | C10 包分发与 Product 管理 | 9a98648bd20d | 585 | 51852051216e |
| [package_product_repair.py](../../../../src/loushang/harness/package_product/_coding_product_state.py) | C10 | 321 | M | 11类修复执行/释放归原ProductRuntime；Code保DTO、准入、创建及parent关闭 | 2c060b56dfaf | 228 | ace479ee6a09 |
| [package_product_repair_rpc.py](../../../../src/loushang/harness/host/rpc/commands/package_repair.py) | C10 | 49 | M | C10 包分发与 Product 管理 | 74413ce3f304 | 49 | 74413ce3f304 |
| `package_product_repair_ui.py` | C10 | 86 | M | 旧 TUI 修复门面退出（`f69fa0c8c`）。[Coding UI](../../../../src/loushang/coding/ui/product_binding.py) 提供产品接线，实际修复由 [Harness Package Runtime](../../../../src/loushang/harness/package_product/_application_runtime.py) 执行。 | f38309028385 | 86 | f38309028385 |
| [package_product_revisions.py](../../../../src/loushang/harness/package_product/_selected_plugin_revisions.py) | C10 | 442 | M | C10 包分发与 Product 管理 | 30e7ae99295b | 219 | 9818e5b9c3e5 |
| [package_product_runtime.py](../../../../src/loushang/coding/package/product_runtime.py) | C10 | 1,996 | M | A206完整factory/release归原Product；保Selection政策/名义dataclass/构造桥 | 952f0b207e63 | 1,650 | 9988a1355258 |
| package_product_worker_activation_base_v2.py | C07 | 235 | M | V2 激活基线及重放归 [Harness Worker](../../../../src/loushang/harness/worker/history/_activation_base.py)，原名字仅用于兼容导入和持久身份。 | b3f853b2bbd9 | 32 | 0a6180fdfc03 |
| package_product_worker_activation_history.py | C07 | 220 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [activation_state_journal](../../../../src/loushang/harness/worker/activation_state_journal.py), [_activation](../../../../src/loushang/harness/worker/history/_activation.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | 3e6790b5e95c | 50 | 0f504cab7331 |
| package_product_worker_activation_state.py | C07 | 114 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_linux_worker_recovery](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | 2313329e19ac | 98 | d352df11360d |
| package_product_worker_activation_state_journal.py | C07 | 550 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_segmented_history](../../../../src/loushang/harness/worker/_segmented_history.py), [activation_state_journal](../../../../src/loushang/harness/worker/activation_state_journal.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | d2edfb41f5bf | 88 | 4fd7c3dc7f21 |
| [package_product_worker_capability.py](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | C07 | 151 | M | C07 插件 Worker 执行/持久化/恢复 | 63fcc8603aff | 78 | 0260b1dd7ac3 |
| [package_product_worker_cleanup_evidence.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | C07 | 252 | M | C07 插件 Worker 执行/持久化/恢复 | 4c30a41c6675 | 44 | 9077da2b9c51 |
| [package_product_worker_crash_c5_settlement.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | C07 | 327 | M | C07 插件 Worker 执行/持久化/恢复 | 0abac69de136 | 98 | 5249ecdee04b |
| [package_product_worker_discovery.py](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | C07 | 251 | M | C07 插件 Worker 执行/持久化/恢复 | b982245e45b4 | 61 | a31dc0f802bb |
| `package_product_worker_gc_references.py`（已删除） | C07 | 55 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_retention](../../../../src/loushang/harness/worker/history/_retention.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | e325fde0e88f | 25 | 170ccf476f49 |
| [package_product_worker_history_checkpoint.py](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | C07 | 1,013 | M | C07 插件 Worker 执行/持久化/恢复 | b74b219a6c0e | 239 | d495045836cf |
| package_product_worker_history_checkpoint_anchor.py | C07 | 186 | M | checkpoint 锚点读写归 [Harness Worker](../../../../src/loushang/harness/worker/history/_anchor.py)，原名字仅用于兼容导入和持久身份。 | c161d36598bf | 66 | 8513a52c3049 |
| `package_product_worker_history_commit_v2.py`（已删除） | C07 | 176 | M | 旧转发已退出（`100072657`）。[Package Product](../../../../src/loushang/harness/package_product/_linux_worker_history.py) 持有 提交 调用，[Worker Publication](../../../../src/loushang/harness/worker/history/_publication.py) 持有原发布事务。 | 4437860551cc | 105 | 124d62bf26c0 |
| package_product_worker_history_cutover_v2.py | C07 | 780 | M | 流切换与产品索引归 [Harness Worker](../../../../src/loushang/harness/worker/history/_cutover.py)，原名字仅用于兼容导入和持久身份。 | 7fabfa560238 | 99 | fba1726c1864 |
| package_product_worker_history_deletion_v2.py | C07 | 164 | M | V2 删除账本归 [Harness Worker](../../../../src/loushang/harness/worker/history/_deletion.py)，原名字仅用于兼容导入和持久身份。 | c4a527322d27 | 34 | 83d65b02793d |
| [package_product_worker_history_preflight_v2.py](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | C07 | 214 | M | C07 插件 Worker 执行/持久化/恢复 | 9ceb5836b967 | 78 | 23beb3e925bd |
| package_product_worker_history_prepared_v2.py | C07 | 416 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_prepared](../../../../src/loushang/harness/worker/history/_prepared.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | 38519e369104 | 98 | 873900b4e287 |
| package_product_worker_history_read_v2.py | C07 | 296 | M | 保留历史及提交前读取验证归 [Harness Worker](../../../../src/loushang/harness/worker/history/_read_v2.py)，原名字仅用于兼容导入和持久身份。 | cc87f77047d6 | 87 | f87cbe399dc9 |
| [package_product_worker_history_retention.py](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | C07 | 845 | M | 原 History owner 持完整状态名识别；保名义 review、产品 backup 证明与历史接线 | 930a0306588a | 306 | a7d941c1b6c0 |
| `package_product_worker_history_retire_v2.py`（已删除） | C07 | 159 | M | 旧转发已退出（`100072657`）。[Package Product](../../../../src/loushang/harness/package_product/_linux_worker_history.py) 持有 退役 调用，[Worker Publication](../../../../src/loushang/harness/worker/history/_publication.py) 持有原发布事务。 | af7b38838bfd | 82 | b687d18baf2c |
| package_product_worker_history_retirement_preview.py | C07 | 176 | M | 退役预览及原错误合同归 [Harness Worker](../../../../src/loushang/harness/worker/history/_preview.py)，原名字仅用于兼容导入和持久身份。 | 2d346624c4ac | 59 | ee3d689324b3 |
| `package_product_worker_history_rotate_v2.py`（已删除） | C07 | 217 | M | 旧转发已退出（`100072657`）。[Package Product](../../../../src/loushang/harness/package_product/_linux_worker_history.py) 持有 封口与切换 调用，[Worker Publication](../../../../src/loushang/harness/worker/history/_publication.py) 持有原发布事务。 | 72d7cf50fa53 | 51 | ff00f6a65fff |
| `package_product_worker_history_segments.py` | C07 | 730 | M | 分段读写及发布失败后的原回滚归 [Harness Worker](../../../../src/loushang/harness/worker/_segmented_history.py)，原名字仅用于兼容导入和持久身份。 | 9d01806c9a77 | 18 | 8b7d1f65b1b2 |
| `package_product_worker_history_stage_v2.py`（已删除） | C07 | 489 | M | 旧转发已退出（`795bc4402`）。[Package Product](../../../../src/loushang/harness/package_product/_linux_worker_history.py) 持有 预备 调用，[Worker Publication](../../../../src/loushang/harness/worker/history/_publication.py) 持有原发布事务。 | 8740267838bb | 158 | 51d15f0683a9 |
| [package_product_worker_history_stream_snapshot.py](../../../../src/loushang/harness/package_product/_posix_worker_snapshots.py) | C07 | 434 | M | C07 插件 Worker 执行/持久化/恢复 | 669d2f96ca85 | 120 | b48985a3c72f |
| `package_product_worker_history_v2_names.py` | C07 | 49 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_v2_names](../../../../src/loushang/harness/worker/history/_v2_names.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | 5d504179e35a | 4 | 07827bde40ad |
| [package_product_worker_installed_native.py](../../../../src/loushang/harness/package_product/_coding_worker_installed_native.py) | C07 | 472 | M | C07 插件 Worker 执行/持久化/恢复；A204中性facts基类无新存储，实际领域DTO与policy保Code | aff4fbe827bd | 154 | 2c973ddc952f |
| [package_product_worker_native_approval.py](../../../../src/loushang/harness/package_product/_coding_worker_native_approval.py) | C07 | 473 | M | 原 Rooted IO／PackageProduct GC 完整作用域；保候选信任政策、名义 approval 与 codec | 1236a4a09d28 | 155 | 0a69fee0c6c0 |
| `package_product_worker_native_install.py`（已删除） | C07 | 440 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [product_local_wheel_runtime](../../../../src/loushang/harness/package_product/product_local_wheel_runtime.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | f8df22d51d92 | 74 | 6c1d9e1548fc |
| [package_product_worker_native_release.py](../../../../src/loushang/harness/package_product/_coding_worker_native_release.py) | C07 | 201 | M | C07 插件 Worker 执行/持久化/恢复 | 6de1cf22207c | 77 | 4952bf70b4b7 |
| package_product_worker_no_effect_archive_v2.py | C07 | 262 | M | 无效果归档绑定与读取归 [Harness Worker](../../../../src/loushang/harness/worker/history/_preparation.py)，原名字仅用于兼容导入和持久身份。 | b3710a5bd2ef | 74 | c8b82cab8cd8 |
| `package_product_worker_no_effect_closure.py`（已删除） | C07 | 49 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_no_effect](../../../../src/loushang/harness/worker/history/_no_effect.py), [journal](../../../../src/loushang/harness/worker/journal.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | b7b1f104aa6c | 31 | bd9fbeede423 |
| [package_product_worker_operator_query.py](../../../../src/loushang/coding/package/product_worker_session_composition.py) | C07 | 513 | M | C07 插件 Worker 执行/持久化/恢复 | f36fa09c6341 | 342 | f136e4552a6e |
| package_product_worker_opt_in.py | C07 | 910 | M | 授权决定、编解码和历史折叠归 [Harness Worker](../../../../src/loushang/harness/worker/history/_opt_in.py)，原名字仅用于兼容导入和持久身份。 | 5851cc8774a0 | 182 | 599ae795546c |
| package_product_worker_opt_in_base_v2.py | C07 | 247 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_opt_in](../../../../src/loushang/harness/worker/history/_opt_in.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | dbfc16fd08d8 | 49 | 5c95fcd66653 |
| package_product_worker_opt_in_owner.py | C07 | 223 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_worker_product_authority](../../../../src/loushang/harness/package_product/_worker_product_authority.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | 3869f1eeacad | 72 | 13ebaa70cdf1 |
| [package_product_worker_ordinary_bootstrap.py](../../../../src/loushang/coding/package/product_worker_session_composition.py) | C07 | 312 | M | C07 插件 Worker 执行/持久化/恢复 | 7d97151fe500 | 265 | d33796ff12d6 |
| [package_product_worker_ordinary_error.py](../../../../src/loushang/coding/package/product_worker_ordinary_error.py) | C07 | 12 | M | C07 插件 Worker 执行/持久化/恢复 | 69d14f793272 | 12 | 69d14f793272 |
| package_product_worker_payload.py | C07 | 2,360 | M | 完整载荷／规划／绑定及三种修复入口直接归原POSIX custody；保原名义DTO、值约束和固定产品Profile。现行源码接缝 [_linux_worker_recovery](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py), [contracts](../../../../src/loushang/harness/worker/contracts.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | 331b1fd4706a | 319 | fb90e24bf8ee |
| [package_product_worker_pending_host.py](../../../../src/loushang/harness/session/_worker_provider.py) | C07 | 473 | M | 复用PreparedWorkerProvider既有Profile并直调其共享原生交接方法；保名义Host、产品准入和平台输入接线 | 08074e856b21 | 179 | dc055730c136 |
| [package_product_worker_policy.py](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | C07 | 335 | M | A160复用原RecordSchema字段遍历；保实际DTO及产品policy/准入，非整簇退出；A204中性facts基类无新存储，实际领域DTO与policy保Code | 1b9092a94b4f | 194 | 9176ca39e56f |
| [package_product_worker_posix_gc_history.py](../../../../src/loushang/harness/package_product/_linux_worker_history.py) | C07 | 343 | M | C07 插件 Worker 执行/持久化/恢复 | 3e4710cfe431 | 60 | 565127c20648 |
| [package_product_worker_provider.py](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | C07 | 288 | M | C07 插件 Worker 执行/持久化/恢复 | 33ebd66f42c1 | 165 | f9d3c9cddc51 |
| [package_product_worker_provider_host.py](../../../../src/loushang/harness/session/_worker_provider.py) | C07 | 290 | M | C07 插件 Worker 执行/持久化/恢复 | 97fc7aa0e78a | 90 | 6db4d6bd3539 |
| [package_product_worker_query_consumer.py](../../../../src/loushang/coding/package/product_worker_query_consumer.py) | C07 | 159 | M | C07 插件 Worker 执行/持久化/恢复 | 3edc3bdf34d7 | 159 | 3edc3bdf34d7 |
| [package_product_worker_receipt.py](../../../../src/loushang/harness/worker/history/_receipts.py) | C07 | 1,287 | M | A204完整POSIX/共同authority归原Package Product；保实际类/codec/constructor/policy及公开门面 | 28b31f8d21d9 | 473 | 2ad71922a129 |
| package_product_worker_receipt_base_v2.py | C07 | 234 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_receipts](../../../../src/loushang/harness/worker/history/_receipts.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | 6e0d43651711 | 44 | e68d7ab4c84d |
| [package_product_worker_registered_c5_settlement.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | C07 | 368 | M | C07 插件 Worker 执行/持久化/恢复 | 4e651980106b | 102 | 2bdcfed63608 |
| [package_product_worker_registered_payload_repair.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | C07 | 490 | M | registered恢复已直接复用RepairJournal；三旧转发退出，保DTO及绑定 | 154d62d8b4ea | 170 | 9d9e6114c026 |
| [package_product_worker_registered_recovery.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | C07 | 297 | M | C07 插件 Worker 执行/持久化/恢复 | a4f687231e21 | 147 | 296da73dc3f2 |
| package_product_worker_resume.py | C07 | 281 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [resume_effects](../../../../src/loushang/harness/resume_effects.py), [product_activation](../../../../src/loushang/harness/worker/product_activation.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | 806f3072e7b6 | 151 | 13986bd8017b |
| [package_product_worker_session_composition.py](../../../../src/loushang/coding/package/product_worker_session_composition.py) | C07 | 635 | M | C07 插件 Worker 执行/持久化/恢复 | 7314a0c57377 | 208 | 2c0265ecdc94 |
| [package_product_worker_start_gate.py](../../../../src/loushang/harness/package_product/_posix_worker_journals.py) | C07 | 159 | M | C07 插件 Worker 执行/持久化/恢复 | 5c2e41e87360 | 58 | 6ea08fe1db2d |
| package_product_worker_start_gate_base_v2.py | C07 | 251 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_start_gate](../../../../src/loushang/harness/worker/history/_start_gate.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | be85b7c1c7ea | 53 | 5656674b82e9 |
| package_product_worker_start_gate_journal.py | C07 | 794 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_rooted_io](../../../../src/loushang/harness/journal/_rooted_io.py), [gated_start](../../../../src/loushang/harness/worker/gated_start.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | 2219e0c868a2 | 216 | b20b03b69790 |
| [package_product_worker_start_gate_recovery.py](../../../../src/loushang/harness/package_product/_linux_worker_recovery.py) | C07 | 382 | M | C07 插件 Worker 执行/持久化/恢复 | 9628c983845b | 195 | c5830d8644b4 |
| package_product_worker_supervisor_base_v2.py | C07 | 453 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_supervisor](../../../../src/loushang/harness/worker/history/_supervisor.py), [journal](../../../../src/loushang/harness/worker/journal.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | 232bde5ae814 | 57 | 7fb2a3389dc3 |
| package_product_worker_supervisor_journal.py | C07 | 544 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_rooted_supervisor](../../../../src/loushang/harness/worker/history/_rooted_supervisor.py), [_supervisor](../../../../src/loushang/harness/worker/history/_supervisor.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | e0af5c5ed404 | 42 | deb852d410b3 |
| [package_product_worker_turn_tool.py](../../../../src/loushang/harness/session/agent_product.py) | C07 | 73 | M | C07 插件 Worker 执行/持久化/恢复 | b09e6a501447 | 73 | b09e6a501447 |
| [package_product_worker_windows_activation_state_journal.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_activation_state_journal.py) | C07 | 452 | M | C07 插件 Worker 执行/持久化/恢复 | 536f9e7cc4ac | 54 | f662adda01c5 |
| [package_product_worker_windows_backend_release.py](../../../../src/loushang/harness/package_product/_coding_worker_windows_backend_release.py) | C07 | 205 | M | C07 插件 Worker 执行/持久化/恢复 | a5f20c684029 | 129 | a16c906ca4ed |
| `package_product_worker_windows_base_files.py` | C07 | 25 | M | 历史文件名转发已退出，旧路径指向 [Harness 名称定义](../../../../src/loushang/harness/worker/history/_windows_base_names.py) | f3ca6e786327 | 22 | 3c3f23a900fc |
| [package_product_worker_windows_c5_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_c5_base.py) | C07 | 304 | M | C07 插件 Worker 执行/持久化/恢复 | 04ec1ac725a7 | 80 | 912da0052caf |
| [package_product_worker_windows_checkpoint.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_checkpoint.py) | C07 | 489 | M | C07 插件 Worker 执行/持久化/恢复 | a1a050765f52 | 212 | 126124650844 |
| [package_product_worker_windows_cleanup_evidence.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_recovery_inventory.py) | C07 | 398 | M | 完整正常／Resume登记／崩溃绑定及只读证据关联归原Harness恢复owner；保原名义review、身份与禁止离线清理政策 | 3989304c1e98 | 96 | 01b6bf1cdc30 |
| `package_product_worker_windows_crash_c5_settlement.py`（已删除） | C07 | 180 | M | 原崩溃 C5 结清在 Windows Recovery，旧转发已退出（`0dda448ae`）。 [现行所有者](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py) | c96cfa786752 | 28 | 79ff4f646931 |
| [package_product_worker_windows_crash_cleanup_review.py](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py) | C07 | 309 | M | C07 插件 Worker 执行/持久化/恢复 | a07396c100de | 84 | f2ac01e142f4 |
| [package_product_worker_windows_crash_lease_repair.py](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py) | C07 | 199 | M | C07 插件 Worker 执行/持久化/恢复 | b9282c6937f1 | 60 | a5034a833a62 |
| [package_product_worker_windows_crash_native_settlement.py](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py) | C07 | 203 | M | C07 插件 Worker 执行/持久化/恢复 | 07da1d22d4a2 | 46 | 5643bebe7742 |
| [package_product_worker_windows_crash_recovery.py](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py) | C07 | 154 | M | C07 插件 Worker 执行/持久化/恢复 | ae069003f4ed | 90 | 3eda28b735e3 |
| `package_product_worker_windows_crash_stage_retirement.py`（已删除） | C07 | 341 | M | 崩溃 stage 归同一退役族，旧转发已退出（`27233badb`）。 [现行所有者](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 9a6546d95c6e | 90 | 7bb3c87d3dfe |
| package_product_worker_windows_crash_stage_review.py | C07 | 342 | M | 崩溃 stage 的具名审阅和固定绑定归 Package Product，底层读取复用 Windows Recovery。 [现行所有者](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 0592cc515ea6 | 103 | 86d1b413387f |
| `package_product_worker_windows_crash_supervisor_settlement.py`（已删除） | C07 | 154 | M | 原 Supervisor 结清在同一 Windows Recovery，旧转发已退出（`0dda448ae`）。 [现行所有者](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py) | 66083409026f | 38 | 2ee3eb6288e4 |
| [package_product_worker_windows_desired_references.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_desired_references.py) | C07 | 230 | M | C07 插件 Worker 执行/持久化/恢复 | 09cc03483015 | 56 | 64c75941af85 |
| [package_product_worker_windows_gc_history.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | C07 | 244 | M | C07 插件 Worker 执行/持久化/恢复 | e4cdf9943c9f | 89 | 6e0802091e6c |
| `package_product_worker_windows_history_bases.py`（已删除） | C07 | 184 | M | 由原 Windows History 读写 bases，旧转发已退出（`0dda448ae`）。 [现行所有者](../../../../src/loushang/harness/package_product/_windows_worker_history.py) | 0b731f21adac | 79 | dd2fa178f970 |
| `package_product_worker_windows_history_cutover_preflight.py`（已删除） | C07 | 76 | M | 由原持久历史检查候选；该检查不授予写入或退役权限。旧转发已退出（`0dda448ae`）。 [现行所有者](../../../../src/loushang/harness/package_product/_windows_worker_history.py) | d7f6a7932d26 | 48 | 372d8643ac7c |
| [package_product_worker_windows_history_cutover_record.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_history_cutover_record.py) | C07 | 164 | M | C07 插件 Worker 执行/持久化/恢复 | ccdf6e6ab3cb | 80 | e1fee43cc2d1 |
| [package_product_worker_windows_history_join.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_history_join.py) | C07 | 294 | M | C07 插件 Worker 执行/持久化/恢复 | 99612061bff3 | 70 | e7a119c36b2f |
| [package_product_worker_windows_history_preparation.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_history_preparation.py) | C07 | 269 | M | C07 插件 Worker 执行/持久化/恢复 | 1afe77bb78d4 | 111 | 95c9fc74988b |
| [package_product_worker_windows_history_sources.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_history_sources.py) | C07 | 565 | M | 保留四个名义记录与容量/Profile；六个入口直接绑定Harness Package Product 历史读取组件，产品准入和整段读取协调由其负责 | 4ccfc44f06eb | 165 | 8c13ee9f6639 |
| [package_product_worker_windows_installed_backend.py](../../../../src/loushang/harness/package_product/_coding_worker_windows_installed_backend.py) | C07 | 234 | M | C07 插件 Worker 执行/持久化/恢复 | 67b085036c23 | 148 | 312bf2c8568c |
| [package_product_worker_windows_launch_intent.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_launch_intent.py) | C07 | 373 | M | C07 插件 Worker 执行/持久化/恢复 | ea475b8de037 | 211 | 08a443b95208 |
| [package_product_worker_windows_launch_intent_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_launch_intent_base.py) | C07 | 255 | M | C07 插件 Worker 执行/持久化/恢复 | 2166e0bc9615 | 102 | f1fa642dfe60 |
| [package_product_worker_windows_native_approval_journal.py](../../../../src/loushang/harness/package_product/_coding_worker_windows_native_approval_journal.py) | C07 | 416 | M | C07 插件 Worker 执行/持久化/恢复 | 27a49ab7c159 | 92 | 135784a890db |
| [package_product_worker_windows_native_approval_owner.py](../../../../src/loushang/harness/package_product/_coding_worker_windows_native_approval_owner.py) | C07 | 108 | M | C07 插件 Worker 执行/持久化/恢复 | 42c5dcf29373 | 81 | 732502d8599a |
| [package_product_worker_windows_opt_in_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_opt_in_base.py) | C07 | 224 | M | C07 插件 Worker 执行/持久化/恢复 | aaff2073182f | 87 | 72b301aecc48 |
| package_product_worker_windows_opt_in_journal.py | C07 | 427 | M | Windows Worker History 保存具名 opt-in 记录和原编码，实际准入和撤销由 Package Product 执行。 [现行所有者](../../../../src/loushang/harness/worker/history/_windows_record_journals.py) | 45de61d79cf7 | 66 | b0f71b0e9c07 |
| package_product_worker_windows_opt_in_owner.py | C07 | 240 | M | Package Product 持有 current、allow、revoke 操作和原授权闭包。 [现行所有者](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | 8a433b9a6e12 | 66 | f331e54dd22f |
| package_product_worker_windows_orphan_review.py | C07 | 218 | M | 具名孤儿审阅及证据由 Package Product 提供，原生捕获在 Windows Recovery。 [现行所有者](../../../../src/loushang/harness/package_product/_coding_windows_worker_recovery_inventory.py) | f208ccc2257a | 112 | ba35062ac78f |
| [package_product_worker_windows_package_references.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_package_references.py) | C07 | 333 | M | C07 插件 Worker 执行/持久化/恢复 | 4e592d2bb6a4 | 129 | 1921171cf241 |
| `package_product_worker_windows_partial_stage_retirement.py`（已删除） | C07 | 470 | M | partial stage 归同一退役族，保留原产品准入和错误。旧转发已退出（`27233badb`）。 [现行所有者](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | f3aa4d490897 | 86 | 3c9c3b4b73bc |
| [package_product_worker_windows_partial_stage_review.py](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py) | C07 | 403 | M | C07 插件 Worker 执行/持久化/恢复 | 8d715c51e57b | 146 | 20b47e8f118d |
| [package_product_worker_windows_payload.py](../../../../src/loushang/harness/package_product/_worker_payload_records.py) | C07 | 726 | M | C07 插件 Worker 执行/持久化/恢复 | 3b269028908c | 170 | d1d0071cd2ed |
| [package_product_worker_windows_payload_inventory.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_payload_inventory.py) | C07 | 150 | M | C07 插件 Worker 执行/持久化/恢复 | 9464816cc608 | 86 | 7de98ea1fd47 |
| [package_product_worker_windows_pending_host.py](../../../../src/loushang/harness/session/_worker_provider.py) | C07 | 593 | M | 复用PreparedWorkerProvider既有Profile并直调其共享原生交接方法；保名义Host、产品准入和平台输入接线；Windows C5检查仍由原Journal持有 | 543a2c4a6116 | 207 | 0d373ede6f84 |
| [package_product_worker_windows_persisted_bases.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_persisted_bases.py) | C07 | 315 | M | C07 插件 Worker 执行/持久化/恢复 | 28438d7a4fed | 195 | d0c09ff5dc8b |
| [package_product_worker_windows_provisioning.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | C07 | 344 | M | 原 Harness ProvisioningAccess 持有准入/绑定/intent/CAS/恢复；保名义类、Product Profile及直接载荷 owner 接线 | 98ffbd480b88 | 116 | 4f692e01aa98 |
| [package_product_worker_windows_provisioning_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_provisioning_base.py) | C07 | 410 | M | C07 插件 Worker 执行/持久化/恢复 | 0e8ef6cd61ab | 93 | fe3513dd7f00 |
| `package_product_worker_windows_provisioning_journal.py` | C07 | 759 | M | Package Product 的具名 Provisioning State Store 继续绑定原 Windows 记录。 [现行所有者](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | 6b1601a8cca0 | 37 | b22b5ad9d2e6 |
| [package_product_worker_windows_receipt.py](../../../../src/loushang/harness/package_product/_worker_product_authority.py) | C07 | 594 | M | A204完整Windows authority归原Core；保构造/领域policy与名义公开门面，直接Hosting依赖退出 | 085992880854 | 141 | 2abb4e20f2fe |
| [package_product_worker_windows_receipt_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_receipt_base.py) | C07 | 229 | M | C07 插件 Worker 执行/持久化/恢复 | 4c254c982190 | 82 | 556d65fbfe38 |
| package_product_worker_windows_receipt_journal.py | C07 | 358 | M | Windows Worker History 保存具名 receipt 与编码，复用同一原生持久记录所有者。 [现行所有者](../../../../src/loushang/harness/worker/history/_windows_record_journals.py) | 1e3b227fb315 | 47 | cfff3f4b67f7 |
| [package_product_worker_windows_recovery_inventory.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | C07 | 948 | M | 库存／引用／GC观察／离线快照八入口归原Journal family；保原名义事实、Code产品Profile及循环依赖下的退休绑定 | b27d4837686b | 263 | b70e0a158be7 |
| [package_product_worker_windows_reserved_review.py](../../../../src/loushang/harness/package_product/_windows_worker_retirement.py) | C07 | 498 | M | C07 插件 Worker 执行/持久化/恢复 | da4173eeec8e | 211 | 93ff24b3df72 |
| `package_product_worker_windows_reserved_settlement.py`（已删除） | C07 | 148 | M | 原保留未启动结清程序仍由 Windows Recovery 持有，旧独立转发已退出（`f2428d78a`）。 [现行所有者](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py) | 2b51f84d3792 | 73 | 3593d00fb79e |
| [package_product_worker_windows_stage_retirement.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | C07 | 819 | M | 原完整退休 owner 接管公开准入；保名义 receipt/schema、产品标识与固定接线 | 3ff0e86ef425 | 143 | 8615c1842c7a |
| package_product_worker_windows_stage_review.py | C07 | 562 | M | C07 插件 Worker 执行/持久化/恢复。现行源码接缝 [_windows_worker_recovery](../../../../src/loushang/harness/package_product/_windows_worker_recovery.py), [_worker_windows_attempt](../../../../src/loushang/harness/package_product/_worker_windows_attempt.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | 6ea1c3b1a359 | 183 | 8884bea8ee19 |
| [package_product_worker_windows_supervisor_base.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_supervisor_base.py) | C07 | 282 | M | C07 插件 Worker 执行/持久化/恢复 | 7b61d5a66355 | 84 | 720019d37f19 |
| [package_product_worker_windows_supervisor_journal.py](../../../../src/loushang/harness/package_product/_coding_windows_worker_supervisor_journal.py) | C07 | 403 | M | C07 插件 Worker 执行/持久化/恢复 | 009fdc92f3b4 | 50 | d97db7b700f4 |
| `package_product_worker_windows_unlaunched_stage_retirement.py`（已删除） | C07 | 438 | M | 未启动 stage 归同一退役族，保留原 revision 2 门槛。旧转发已退出（`27233badb`）。 [现行所有者](../../../../src/loushang/harness/package_product/_coding_windows_worker_retirement.py) | f21cd9031d90 | 93 | 64745d6acd3b |
| [package_source_snapshot.py](../../../../src/loushang/harness/package_product/_coding_source_snapshot.py) | C09 | 433 | E | C09明确保留/共享边界见c09-legacy-convergence.md逐文件结论 | 3966088d6f93 | 123 | 7d156ccb09a0 |
| [platform/__init__.py](../../../../src/loushang/coding/platform/__init__.py) | C27 | 5 | K | C27 版本检查 Product 绑定 | 6af5d273482a | 5 | 6af5d273482a |
| [platform/version_check.py](../../../../src/loushang/coding/platform/version_check.py) | C27 | 45 | K | C27 版本检查 Product 绑定 | 564c53288c45 | 45 | 564c53288c45 |
| [plugin_author_smoke.py](../../../../src/loushang/coding/authoring/plugin_smoke.py) | C05 | 740 | V | C05 显式 canary 与作者验证入口 | 1f7948784509 | 740 | 1f7948784509 |
| [plugin_dependency_grants.py](../../../../src/loushang/coding/composition/dependency_grants.py) | C01 | 98 | K | C01 启动、Plugin 与资源装配 | 2a98643f66b4 | 106 | 08d6d2e724ea |
| [plugin_enablement_compatibility.py](../../../../src/loushang/harness/package_product/_coding_plugin_enablement.py) | C01 | 317 | K/R | A173完整兼容cache/issuer/逐请求发布authority归Config；Code保领域capture/guard及薄profile | c4be279ad128 | 159 | d5e87bc8d497 |
| [plugin_local_discovery.py](../../../../src/loushang/coding/cli/application.py) | C01 | 669 | M | C01 启动、Plugin 与资源装配 | 6d30b2520bb1 | 559 | 6edcff87f3de |
| [plugin_management_cli.py](../../../../src/loushang/harness/cli/_coding_plugin_management.py) | C06 | 282 | R/M | C06 其余根目录入口与策略 | b59458d089c7 | 282 | b59458d089c7 |
| [plugin_management_command_rpc.py](../../../../src/loushang/harness/plugin_management/desired_command.py) | C06 | 92 | R/M | C06 其余根目录入口与策略 | a07e5767300a | 92 | a07e5767300a |
| [plugin_management_command_sdk.py](../../../../src/loushang/harness/cli/_coding_plugin_management.py) | C06 | 226 | R/M | C06 其余根目录入口与策略 | fbcec2b38b99 | 218 | f9cfa07ef953 |
| [plugin_management_explanation.py](../../../../src/loushang/coding/plugin_manager/explanation.py) | C06 | 125 | R/M | C06 其余根目录入口与策略 | e9f5874f1930 | 125 | e9f5874f1930 |
| [plugin_management_preview.py](../../../../src/loushang/coding/plugin_manager/preview.py) | C06 | 239 | R/M | C06 其余根目录入口与策略 | f84e343151a7 | 239 | f84e343151a7 |
| [plugin_management_read_sdk.py](../../../../src/loushang/coding/plugin_manager/read_sdk.py) | C06 | 283 | R/M | C06 其余根目录入口与策略 | 6cb1deeb3501 | 275 | 74464232eec0 |
| [plugin_management_rpc_scope.py](../../../../src/loushang/coding/plugin_manager/read_sdk.py) | C06 | 132 | R/M | C06 其余根目录入口与策略 | 2e73c9317ce5 | 132 | 2e73c9317ce5 |
| [plugin_management_ui.py](../../../../src/loushang/harness/cli/_coding_plugin_management.py) | C06 | 292 | R/M | C06 其余根目录入口与策略 | d884a1817b7a | 292 | d884a1817b7a |
| [plugin_operation_guidance.py](../../../../src/loushang/coding/plugin_manager/operation_guidance.py) | C06 | 67 | R/M | C06 其余根目录入口与策略 | b4705c93566c | 67 | b4705c93566c |
| [plugin_support_status.py](../../../../src/loushang/coding/plugin_manager/support_status.py) | C06 | 330 | R/M | C06 其余根目录入口与策略 | 21ef1ee7edbc | 330 | 21ef1ee7edbc |
| [presentation/__init__.py](../../../../src/loushang/coding/presentation/__init__.py) | C23 | 1 | R/K | C23 呈现适配 | 8f7042fea533 | 1 | 8f7042fea533 |
| [presentation/tui/__init__.py](../../../../src/loushang/coding/presentation/tui/__init__.py) | C23 | 1 | R/K | C23 呈现适配 | ad87c614282d | 1 | ad87c614282d |
| [presentation/tui/history.py](../../../../src/loushang/harnesstui/conversation/agent_binding.py) | C23 | 27 | R/K | C23 呈现适配 | 1eaa343f586a | 27 | 1eaa343f586a |
| [presentation/tui/plain.py](../../../../src/loushang/coding/presentation/tui/plain.py) | C23 | 80 | R/K | C23 呈现适配 | ba35bb32c111 | 80 | ba35bb32c111 |
| [product_plan.py](../../../../src/loushang/coding/composition/plan.py) | C01 | 46 | K | C01 启动、Plugin 与资源装配 | a6cb7367aa7e | 46 | a6cb7367aa7e |
| [prompt/__init__.py](../../../../src/loushang/coding/prompt/__init__.py) | C21 | 19 | R/K | C21 Prompt 内容/默认绑定 | a1205432aef0 | 19 | a1205432aef0 |
| [prompt/assembler.py](../../../../src/loushang/coding/prompt/assembler.py) | C21 | 65 | R/K | C21 Prompt 内容/默认绑定 | 659058cc4ba2 | 65 | 659058cc4ba2 |
| [prompt/defaults.py](../../../../src/loushang/coding/prompt/defaults.py) | C21 | 48 | K | C21 Prompt 内容/默认绑定 | c4ea960b96dd | 48 | c4ea960b96dd |
| [prompt_command.py](../../../../src/loushang/coding/cli/application.py) | C06 | 144 | R/M | C06 其余根目录入口与策略 | eca032531306 | 144 | eca032531306 |
| [resource_runtime.py](../../../../src/loushang/coding/resources/runtime.py) | C01 | 128 | M | C01 启动、Plugin 与资源装配 | c98093bf4b71 | 128 | c98093bf4b71 |
| [resources/__init__.py](../../../../src/loushang/coding/resources/__init__.py) | C28 | 1 | K | C28 资源命名空间 | aaee7bc72cf4 | 1 | aaee7bc72cf4 |
| [resources/extensions/__init__.py](../../../../src/loushang/coding/resources/extensions/__init__.py) | C28 | 1 | K | C28 资源命名空间 | 1a2fce02df38 | 1 | 1a2fce02df38 |
| [resources/prompts/__init__.py](../../../../src/loushang/coding/resources/prompts/__init__.py) | C28 | 1 | K | C28 资源命名空间 | 179b8f3f0a5e | 1 | 179b8f3f0a5e |
| [resources/skills/__init__.py](../../../../src/loushang/coding/resources/skills/__init__.py) | C28 | 1 | K | C28 资源命名空间 | fc261aa85e1d | 1 | fc261aa85e1d |
| [resources/themes/__init__.py](../../../../src/loushang/coding/resources/themes/__init__.py) | C28 | 1 | K | C28 资源命名空间 | d83b68bdb208 | 1 | d83b68bdb208 |
| [resume_activation_attempt.py](../../../../src/loushang/harness/transcript/_coding_resume_attempt.py) | C03 | 281 | M | C03 Resume 与 SessionManager | 298864569f9f | 281 | 298864569f9f |
| [resume_activation_attempt_v2.py](../../../../src/loushang/harness/transcript/_coding_resume_attempt_v2.py) | C03 | 223 | M | C03 Resume 与 SessionManager | 7f2a0c108719 | 223 | 7f2a0c108719 |
| [resume_activation_plan.py](../../../../src/loushang/coding/resume/activation_plan.py) | C03 | 400 | M | C03 Resume 与 SessionManager | ccb37b7eb0a6 | 400 | ccb37b7eb0a6 |
| [resume_activation_projection_v2.py](../../../../src/loushang/harness/transcript/_coding_resume_projection.py) | C03 | 228 | M | C03 Resume 与 SessionManager | 8a9580a4a562 | 228 | 8a9580a4a562 |
| [resume_binding.py](../../../../src/loushang/harness/transcript/_coding_resume_binding.py) | C03 | 389 | M | C03 Resume 与 SessionManager | 4c2340cc6961 | 389 | 4c2340cc6961 |
| [resume_binding_v2.py](../../../../src/loushang/harness/transcript/_coding_resume_binding_v2.py) | C03 | 194 | M | C03 Resume 与 SessionManager | 32ea968c1956 | 194 | 32ea968c1956 |
| [resume_composition_comparison.py](../../../../src/loushang/coding/resume/composition_comparison.py) | C03 | 82 | M | C03 Resume 与 SessionManager | 1ab3dbfc17be | 82 | 1ab3dbfc17be |
| [resume_continuation.py](../../../../src/loushang/coding/resume/continuation.py) | C03 | 486 | M | C03 Resume 与 SessionManager | 7a3b78d3332f | 486 | 41234ee285eb |
| [resume_history.py](../../../../src/loushang/harness/session/_coding_resume_history.py) | C03 | 233 | M | C03 Resume 与 SessionManager | 6de289f3c167 | 233 | 6de289f3c167 |
| [resume_input_lookup.py](../../../../src/loushang/harness/transcript/_coding_resume_input_lookup.py) | C03 | 52 | M | C03 Resume 与 SessionManager | 50b5ecb065fa | 52 | 50b5ecb065fa |
| [resume_model_outcome.py](../../../../src/loushang/harness/session/_coding_resume_model_outcome.py) | C03 | 134 | M | C03 Resume 与 SessionManager | 75ba0b4973c8 | 134 | 75ba0b4973c8 |
| [resume_permission_confirmation.py](../../../../tests/coding/resume_permission_support.py) | C03 | 203 | M | 具名兼容证明保留在测试支持。原确认机制见 [Harness Resume Continuation](../../../../src/loushang/harness/session/_resume_continuation.py)。 | 52bd39c82949 | 203 | 52bd39c82949 |
| [runtime/__init__.py](../../../../src/loushang/coding/runtime/__init__.py) | C17 | 7 | M | C17 AgentSessionRuntime Product 绑定 | 0e0b928bb2e0 | 7 | 0e0b928bb2e0 |
| [runtime/agent_session_runtime.py](../../../../src/loushang/coding/runtime/agent_session_runtime.py) | C17 | 917 | M | A174完整根关闭与两drain归原Session Runtime；Code保Resume领域准入及薄profile | bb545ecdb45d | 713 | 1e329f9eeff2 |
| [runtime/resume_planning.py](../../../../src/loushang/coding/resume/activation_plan.py) | C17 | 194 | M | C17 AgentSessionRuntime Product 绑定 | b656eb2d13e8 | 117 | 5e2e59cdfa33 |
| [runtime_capability_admission.py](../../../../src/loushang/coding/composition/runtime_admission.py) | C01 | 350 | M | C01 启动、Plugin 与资源装配 | 858c6823b287 | 350 | 858c6823b287 |
| [sandbox.py](../../../../src/loushang/coding/control/sandbox.py) | C06 | 292 | R/M | C06 其余根目录入口与策略 | 924f1e5005ba | 292 | 924f1e5005ba |
| [sdk_surface.py](../../../../src/loushang/coding/sdk_surface.py) | C06 | 61 | R/M | C06 其余根目录入口与策略 | 2754110e8568 | 61 | 2754110e8568 |
| [session/__init__.py](../../../../src/loushang/coding/session/__init__.py) | C15 | 26 | M | C15 AgentSession Product 绑定 | eea355c9a1d2 | 26 | eea355c9a1d2 |
| [session/agent_session.py](../../../../src/loushang/coding/session/agent_session.py) | C15 | 2,372 | M | A176完整profile退休归原AgentProductSession；Code保领域准入/六字段映射/两个纯状态hook | 8d708cb4b055 | 1,921 | e4ad935840a5 |
| [session_manager.py](../../../../src/loushang/coding/session/manager.py) | C03 | 1,403 | M | A218完整应用四操作绑定归原Transcript；保Code双factory配置/Resume政策 | 60b22db73913 | 749 | 78931c3350e7 |
| [tool_pack.py](../../../../src/loushang/coding/resources/tool_pack.py) | C01 | 266 | K | C01 启动、Plugin 与资源装配 | 14a6cfdd5298 | 266 | 14a6cfdd5298 |
| [ui/__init__.py](../../../../src/loushang/coding/ui/__init__.py) | C16 | 1 | R/K | C16 Native UI Product 绑定 | 60db0b21525c | 1 | 60db0b21525c |
| [ui/_plugin_completion.py](../../../../src/loushang/harnesstui/completion/host.py) | C16 | 44 | R/K | C16 Native UI Product 绑定 | bdde3276549f | 44 | bdde3276549f |
| [ui/cli.py](../../../../src/loushang/coding/ui/cli.py) | C16 | 13 | R/K | C16 Native UI Product 绑定 | 3b0ebfe7f593 | 23 | 5ee1872e6b85 |
| [ui/completion.py](../../../../src/loushang/coding/ui/completion.py) | C16 | 52 | R/K | C16 Native UI Product 绑定 | 32987da385ea | 52 | 32987da385ea |
| [ui/hotkeys.py](../../../../src/loushang/harnesstui/conversation/info.py) | C16 | 117 | R/K | C16 Native UI Product 绑定 | 938b45277daf | 117 | 938b45277daf |
| [ui/mode.py](../../../../src/loushang/coding/ui/mode.py) | C16 | 355 | R/K | C16 Native UI Product 绑定 | a6c709498815 | 355 | a6c709498815 |
| [ui/plain_app.py](../../../../src/loushang/coding/ui/plain_app.py) | C16 | 95 | R/K | C16 Native UI Product 绑定 | ba99da04884f | 95 | ba99da04884f |
| [ui/plugin_theme.py](../../../../src/loushang/coding/ui/plugin_theme.py) | C16 | 106 | R/K | C16 Native UI Product 绑定 | e4acba510909 | 106 | e4acba510909 |
| [ui/product_binding.py](../../../../src/loushang/coding/ui/product_binding.py) | C16 | 700 | R/K | C16 Native UI Product 绑定 | 46cac539d769 | 700 | 46cac539d769 |
| [ui/screen_app.py](../../../../src/loushang/coding/ui/screen_app.py) | C16 | 307 | R/K | C16 Native UI Product 绑定 | f81009680761 | 307 | f81009680761 |
| [ui/screen_input.py](../../../../src/loushang/coding/ui/screen_input.py) | C16 | 143 | R/K | C16 Native UI Product 绑定 | 4c172793d87a | 143 | 4c172793d87a |
| [ui/screen_surfaces.py](../../../../src/loushang/coding/ui/screen_surfaces.py) | C16 | 171 | R/K | C16 Native UI Product 绑定 | 00fa345e5484 | 171 | 00fa345e5484 |
| [ui/settings_page.py](../../../../src/loushang/harnesstui/settings/workflow.py) | C16 | 51 | R/K | C16 Native UI Product 绑定 | 1e5bf8a887f5 | 51 | 1e5bf8a887f5 |
| [ui/startup.py](../../../../src/loushang/harnesstui/conversation/agent_application.py) | C16 | 24 | R/K | C16 Native UI Product 绑定 | 91c19c05f30a | 24 | 91c19c05f30a |
| `workflow/__init__.py` | C24 | 5 | R/K | 旧包已退出，入口由 [Harness Scenario](../../../../src/loushang/harness/e2etesting/__init__.py) 提供 | 125af56daff8 | 5 | 125af56daff8 |
| `workflow/command.py` | C24 | 77 | R/K | 原适配已退出，由 [Harness Scenario CLI](../../../../src/loushang/harness/cli/e2etesting.py) 执行 | 8e61d7632580 | 77 | 8e61d7632580 |
| [workspace_operations.py](../../../../src/loushang/coding/workspace/operations.py) | C06 | 118 | R/M | C06 其余根目录入口与策略 | 496522f74bb7 | 118 | 496522f74bb7 |
| [worktree.py](../../../../src/loushang/coding/workspace/worktree.py) | C06 | 158 | R/M | C06 其余根目录入口与策略 | 52d96c306803 | 158 | 52d96c306803 |
| `_worker_history_access.py` | C07 | — | M | Worker原存储访问绑定；共享机制已部分归位。现行源码接缝 [_worker_history_access](../../../../src/loushang/harness/package_product/_worker_history_access.py)。原 Product 保留边界见 [C07 专项表](c07-worker-current-dispositions.md#逐文件清单)。 | — | 54 | fd4112bace44 |
| [_worker_preparation_inputs.py](../../../../src/loushang/coding/package/product_worker_session_composition.py) | C07 | — | M | Worker准备的Coding准入与配置；剩余须按场景复核 | — | 348 | 290a23d3566b |
| [managed_service.py](../../../../src/loushang/coding/hosted/managed/service.py) | C02 | — | B | A156完整准入/控制/清理归原AppHost；保身份、时限、延迟factory及公开错误薄适配 | — | 75 | f2c519480049 |

| `app_tunnel.py` | C02 | — | M | [AppHost 本地应用](../../../../src/loushang/apphost/local_application.py) 选用托管连接，[AppServer](../../../../src/loushang/appserver/app_tunnel_record.py) 持有受保护连接记录的读写。 | — | 64 | ecfdc75a5acc |
| [workspace_catalog.py](../../../../src/loushang/coding/hosted/workspace_catalog.py) | C02 | — | M | A202完整集合协调归原AppHost；保实际类、旧store/Windows构造、open政策和薄回复 | — | 196 | 2ac5257fa7ce |
| `client_settings.py`（旧入口已移除，现由[共享组件](../../../../src/loushang/apphost/client_preferences.py)负责） | C02 | — | M | A203完整共享连接流程归原AppHost；保请求分派/平台/临时工作区政策和五公开reexports | — | 66 | 55b7f88d0fd5 |
| `cli/mux_service.py` | C11 | — | M | 原分派已退出，现由 [AppHost Mux 服务入口](../../../../src/loushang/apphost/integrations/_foreground_launch.py) 执行 | — | 171 | 7f8f0df7a90b |

| `hosted_execution_goal.py`（已删除） | C02 | — | M | [Coding 执行绑定](../../../../src/loushang/coding/hosted/execution.py)直接接入[原 AppHost Goal 执行](../../../../src/loushang/apphost/integrations/session_control.py)。产品仍提供 Goal 构造错误类型。未计入 C07 迁移收益 | — | 119 | 93552456d292 |
| `hosted_goal_commands.py` | C02 | — | M | Coding 的命令转口退出（`ae379ac7c`）。[AppHost Hosted Goal](../../../../src/loushang/apphost/integrations/_goal_commands.py) 负责命令创建、执行、停止与结清。 | — | 191 | c482844de736 |
| `hosted_goal_recovery.py` | C02 | — | M | 上游 PR #900 新增的产品接入，现由 [AppHost 会话控制](../../../../src/loushang/apphost/integrations/session_control.py) 承接。未计入 C07 迁移收益 | — | 119 | e5efc27b273d |
| `hosted_goal_review.py` | C02 | — | M | 上游 PR #900 新增的产品接入，现由 [AppHost Goal 命令](../../../../src/loushang/apphost/integrations/_goal_commands.py) 承接。未计入 C07 迁移收益 | — | 59 | d439a2e09933 |
| `hosted_models.py`（已退役） | C02 | — | M | 旧模型服务转口退出（`4ecbdbca2`）。[Hosted Bootstrap](../../../../src/loushang/coding/hosted/bootstrap.py) 直接使用原 [Coding 服务工厂](../../../../src/loushang/coding/composition/bootstrap.py)，模型预览由 [Harness Session](../../../../src/loushang/harness/session/model_resolution.py) 执行。 | — | 53 | b1e9ec024858 |
| [hosted_session_goal.py](../../../../src/loushang/coding/hosted/session.py) | C02 | — | M | 上游 PR #900 新增的托管 Goal/模型/用户选择产品接入；未计入 C07 迁移收益 | — | 261 | e07db9c02940 |
| [hosted_user_choice.py](../../../../src/loushang/apphost/integrations/user_choice.py) | C02 | — | M | 上游 PR #900 新增的托管 Goal/模型/用户选择产品接入；未计入 C07 迁移收益 | — | 255 | 097763d27d2e |
| `workspace_inspection.py`（旧入口已移除，现由[共享组件](../../../../src/loushang/harness/workspace/inspection.py)负责） | C06 | — | M | 上游 PR #900 新增的工作区检查与预览产品策略；未计入 C07 迁移收益 | — | 196 | 72ccd23a1e93 |

### Plugin 作者配方的放置

在 `8c5a30e83`，四个独立作者配方共 349 物理行，包含 Coding 专用
模板、平台标签、预算与公开数据类型。通用制品编译、来源校验和独占写入
使用 [现有 Harness Plugin Authoring](../../../../src/loushang/harness/plugin_authoring)。
[公开 Plugin SDK](../../../../src/loushang/plugin/__init__.py) 和
[Plugin CLI](../../../../src/loushang/plugin/__main__.py) 都从同一组
配方取得产品配置。Coding 的内置
[Arch 声明](../../../../src/loushang/coding/_plugins/coding_arch_default/definition.py)
和 [LSP 声明](../../../../src/loushang/coding/_plugins/coding_lsp_default/definition.py)
使用该 SDK。直接移动全部配方并保留现有的两套导入位置会增加
Plugin 对 Coding 的反向依赖。仅搬目录的归属减量为零，保留原位置并
继续按产品职责计量。公开名称与工具命令已纳入现有验收。

## 当前分组计量与剩余处置

2026-11-18：逐文件当前行／SHA和下表对应已交付 main `ca7091aa8` 加C5恢复资格／Provider Profile 复用候选，共442文件、100,315物理行；后续 Receipt 运行时注解修复不改任何 Coding 源文件；原审计列、历史批次数字与建议处置保留。旧C07汇总20,533行含本轮基线前已交付的267行差异，本轮收益仍从20,266行计算，不重复计入。同期主线其它 Coding 变化不计为 C07 成本或收益；邻组适配4行则完整计入。计量和继承的M／K等建议不代表整组最终验收；后续候选见 [迁移优先级评估](coding-responsibility-priority.md)。

A215完整捕获资源族五源形状−111/+276/系统+165未采用，全部2063生产源保持A214
实物SHA/行数；候选成本不进入下列当前列，公共字段与该族不据此成为最终领域下界。

2026-11-15以`4de7d9251`主线及A156–A158、A160、A162、A163、A165、A167、A168、A171、A173、A174、A176、A179、A180、A181、A182、A185及A187当前实现重核全部当前列；原新增4个主线文件的历史归属说明保留。
上一轮整体Goal基线Coding 107998行，原≤15K目标差92998行（不作为本轮C09验收阈值）；A218完整应用四操作归原Transcript，Code−34/Harness+52/系统+18 raw=uniform，111不同节点过；A217两Hosted完整审批展示去重，Code−58/AppHost+72/系统+14（uniform−75/−3），89过/1原skip；A216完整deferred control生命周期归原AppHost，Code−82/AppHost+108/系统+26（uniform−84/+24），46不同节点过；A214全部共享root/preparation进度及outer消费归原Construction，Code−86/Harness+139/系统+53（uniform−84/+55），225不同节点过；A213两Product preparation中性资源寿命/capture/lineage/recheck接原PackageProduct，Code−33/Harness+94/系统+61（raw=uniform），领域253行不整搬；A211两完整managed程序接原PM（验证边界见执行记录），Code−235/Harness+401/系统+166，uniform系统+172（6行格式差）；A210完整Windows保留读事务归原PackageProduct，Code−72/Harness+151/系统+79（raw=uniform），原Archive/Restore/Expiry不重计；A208两Tool owner校验/绑定/capture完整共用，Code−72/Harness+88/系统+16（raw=uniform），原stage/dispose不重计；A207公开SDK default三整程序归原PM，Code−128/Harness+181/系统+53（raw=uniform），原119与另16局部对照通过；A206完整factory/release归原Product，Code−63/Harness+114/系统+51（raw=uniform），两lookup归一；原142及另15本地对照通过；A205完整受管命令寿命归原AppHost，Code−147/AppHost+439/系统+292（uniform+192），原managed owner不重计；A204完整Worker authority归原Package Product，Code−514/Harness+944/系统+430（uniform+432），原native/History不重计；A203完整连接配置流程归原AppHost并继续复用Config writer，Code−107/AppHost+123/系统+16（uniform+14），无新运行对象/协议/门禁；A202完整工作区集合协调归原AppHost，Code−85/AppHost+170/系统+85（uniform+52），原Registry与child Transcript IO直接复用，不重计；A201完整private Journal持锁/读写/等待scope归原Journal，Code−148/Harness+284/系统+136，原34及另5局部对照通过，当前C05为6源3417；A199接受/来源消费完整事务归原Package Product，Code−340/Harness+480/系统+140，原74节点实际过，当前C09为34源8925；A197四类完整中性字段契约复用原Core，Code−39/Harness+7/系统−32，原1138实际过，当前C07为112源21047；A196六流中性字段共用原Core空slots/schema基类，Code−46/Harness+12/系统−34，原212实际过，C07为112源21086；A195四完整工作区身份guard共用原Workspace.paths，退出三份重复，Code−29/Harness+21/系统−8，原34实际过，C06为26源4444/C08为31源6665；A190完整屏幕SDK预热寿命归原HarnessTUI，Code−83/HarnessTUI+124/系统+41（uniform39），130不同项129过/1既有G11失败未改，C18为5源791；A189两条完整Workspace观察归原Git家族，Code−71/Harness+102/系统+31，原118实际通过，C12为25源6858；A187完整Goal寿命归原HarnessWork Session Goal，Code−88/HarnessWork+138/系统+50（统一格式+42），Harness目录不增；A185完整27行POSIX删除checkpoint归原Journal，Code−13/Harness+41/系统+28（含Code doc+1），不重计已共享physical remove；A182完整Catalog证据投影归原current_preview，Code−76/Harness+115/系统+39，不含open/编译或既有IO；A181完整按key的Process client实例寿命归原Process，Code−116/Harness+268/系统+152，非净精简；A180完整前台客户端启动/交接/关闭及Runner恢复归AppHost，Code−116/AppHost+275/生产系统+159，非系统净精简；A179完整Hosted prefix及失败清理归AppHost，Code−128/AppHost+224/生产系统+96，非系统净精简；A176完整Session profile退休归原owner，Code−95/Core+164/生产系统+69；A174根关闭及Continuity绑定寿命归原owner，Code−153（含1行导入布局）/Core+301/生产系统+148，非净精简；A173完整兼容发布authority归Config，Code−158/Core+246/系统+88，属于职责迁移非净精简；A171完整进程JSON-RPC传输归Process，Code−274/Core+391/系统+117；A169完整authority原型+580拒绝，A170/A172只读调查收益0；A168完整原Source重捕获custody归Resources并共享两Wheel核，Code−181/Core+234/系统+53，非系统精简；A167读取族真实重复归一，Code−43/Core+22/系统−21；A166通用mixin原型拒绝、收益0；A165整段kill-switch事务去重，Code/系统−15、Core0；A163恢复公开SDK边界，Code/系统+68、Core0，不计精简；A162完整暂存到lease交接Code−61/Core+90/系统+29，非去重；A160原记录遍历直接复用，Code/系统−18，Core0；A159缓存原型拒绝、收益0。当前列更新不代表候选处置已接受。A155完整修复执行与runtime释放归原ProductRuntime，
Code−93/Core+119/系统+26；当前两源及验证边界见执行记录。
C01/C02仍需区分已共享机制与产品装配，C07四类Windows退休流程须保各自证明和恢复顺序。
后续以完整程序及全部适配成本决定接管，源码减少不作为领域职责已退出的替代证据。


A210按434份实物重核全部当前列和分组；修正此前分组合计滞后多计1116行，
该修正不计生产精简，生产实际减量仅72行。
当前按原C01–C28分组共434文件；每组物理行不是可删除预算。
上表K/R/M等为继承的逐文件建议，不把已减行、薄外观或整组名称当作最终领域化证明。
P1–P4均保持partial；已接管机制直接复用，其余保留/迁移/删除须逐完整场景核验。

| 组 | 当前文件 | 当前物理行 |
| --- | ---: | ---: |
| C01 | 22 | 12,145 |
| C02 | 38 | 9,175 |
| C03 | 15 | 4,098 |
| C04 | 2 | 2,809 |
| C05 | 6 | 3,417 |
| C06 | 27 | 4,640 |
| C07 | 112 | 12,652 |
| C08 | 31 | 6,593 |
| C09 | 34 | 7,628 |
| C10 | 12 | 5,185 |
| C11 | 26 | 9,215 |
| C12 | 25 | 6,896 |
| C13 | 21 | 5,228 |
| C14 | 13 | 3,571 |
| C15 | 2 | 1,947 |
| C16 | 14 | 2,189 |
| C17 | 3 | 837 |
| C18 | 5 | 791 |
| C19 | 4 | 440 |
| C20 | 3 | 233 |
| C21 | 3 | 132 |
| C22 | 6 | 124 |
| C23 | 4 | 109 |
| C24 | 2 | 82 |
| C25 | 3 | 72 |
| C26 | 2 | 52 |
| C27 | 2 | 50 |
| C28 | 5 | 5 |
| 合计 | 442 | 100,315 |

A217计量口径：2063源账本661370含31份GUI测试/support4524行，生产2032源656846；
Code108032/Harness367396/AppHost20629，系统本批raw+14，不作净减。

A218当时：Code107998/Harness367448/AppHost20629；2063源账本661388含GUI测试/support4524，
生产2032源656864。Code−34/系统+18 raw=uniform，原97行Writer已共享获取机制不重计。

A219四源2460行池实核及Windows完整358span两源试型−228/+451/sys223不采用；8roles/7T/
wide profile税不值，非功能否决/永久领域下界。原POSIX/receipt已Core不重计。全部2063
源SHA/行当时仍A218，Code107998/Harness367448/AppHost20629/生产656864，收益0。

发布验证修正两条反向TYPE依赖，3私有结构role共10成员成本+32；完整legacy重捕获移出
无发布能力kernel并复用原打包器，私文件与全部import成本+17，Code行数与操作体不变。
合计+49计入Harness，不计迁移收益。上一轮交付时Code107998/Harness367497/AppHost20629，
2064源账本661437含GUI测试/support4524，生产2033源656913；验证、私注解及FQN变化见执行记录。

## 原始 427 文件与现行生产路径对账

以原审计 Git 树 `739f947d` 的 Coding 生产 Python 路径为全集，在主线
`f0c466cea` 核对表中各行的当前文件链接和职责说明链接。427 个原始文件
全部有登记，15 个后续登记单列。95 个原始路径仍在 Coding 目录下；
其余原始路径的现行链接包含重组后的 Coding 配置或接收组件。

按每个原始文件的有效生产源码链接计数，172 项只链接 Coding，4 项同时链接
Coding 与其他组件，251 项只链接其他组件。该计量包括各行明确关联的
接收模块。一个接收模块可以承接多个原始文件，数字按原始文件去重。

| 原职责组 | 只链接 Coding | 同时链接两侧 | 只链接其他组件 |
| --- | ---: | ---: | ---: |
| C01 | 18 | 1 | 3 |
| C02 | 18 | 1 | 8 |
| C03 | 5 | 0 | 10 |
| C04 | 1 | 0 | 1 |
| C05 | 2 | 0 | 4 |
| C06 | 18 | 0 | 8 |
| C07 | 5 | 0 | 105 |
| C08 | 0 | 0 | 31 |
| C09 | 0 | 0 | 34 |
| C10 | 4 | 1 | 7 |
| C11 | 22 | 0 | 3 |
| C12 | 19 | 0 | 6 |
| C13 | 6 | 1 | 14 |
| C14 | 6 | 0 | 7 |
| C15 | 2 | 0 | 0 |
| C16 | 10 | 0 | 4 |
| C17 | 3 | 0 | 0 |
| C18 | 3 | 0 | 2 |
| C19 | 3 | 0 | 1 |
| C20 | 3 | 0 | 0 |
| C21 | 3 | 0 | 0 |
| C22 | 6 | 0 | 0 |
| C23 | 3 | 0 | 1 |
| C24 | 0 | 0 | 2 |
| C25 | 3 | 0 | 0 |
| C26 | 2 | 0 | 0 |
| C27 | 2 | 0 | 0 |
| C28 | 5 | 0 | 0 |
| 合计 | 172 | 4 | 251 |

这份对账验证了历史清单的路径覆盖。现行调用方、职责与恢复行为仍按各项
[生产路径复核](coding-responsibility-remaining-audit.md)和 P1–P4 验收记录核验。

## 现行主线逐文件计量

以下为 Git 提交 `cb60bd641` 的 174 个 Coding 目录内生产 Python 文件，
共 11,215 物理行。计量包含空行、注释与文档字符串。目录外 640 行按
[生产调用链归属账](coding-responsibility-remaining-audit.md#目录外归属按生产路径对账)另计。
仓库路径与历史表相同只证明存在源码引用。表中的未匹配项也可能是迁移后形成的
新模块、组合入口或兼容路径。历史条目的最终处置仍须按原调用链与存量合同核对。

| 现行文件 | 物理行 | Git blob | 历史表有同路径链接 |
| --- | ---: | --- | --- |
| [__init__.py](../../../../src/loushang/coding/__init__.py) | 104 | `33900ad37c6b` | 有 |
| [_compat/__init__.py](../../../../src/loushang/coding/_compat/__init__.py) | 1 | `961e681f973a` | 无 |
| [_compat/root_names.py](../../../../src/loushang/coding/_compat/root_names.py) | 106 | `0a8ab073ec51` | 无 |
| [_component_imports.py](../../../../src/loushang/coding/_component_imports.py) | 40 | `b4cc1fac7d7e` | 无 |
| [_plugins/__init__.py](../../../../src/loushang/coding/_plugins/__init__.py) | 1 | `515c5e22720e` | 有 |
| [_plugins/coding_arch_default/__init__.py](../../../../src/loushang/coding/_plugins/coding_arch_default/__init__.py) | 1 | `71e58d837e5a` | 有 |
| [_plugins/coding_arch_default/definition.py](../../../../src/loushang/coding/_plugins/coding_arch_default/definition.py) | 35 | `4cba016d0e9e` | 有 |
| [_plugins/coding_base/__init__.py](../../../../src/loushang/coding/_plugins/coding_base/__init__.py) | 1 | `924d71dbafe1` | 有 |
| [_plugins/coding_lsp_default/__init__.py](../../../../src/loushang/coding/_plugins/coding_lsp_default/__init__.py) | 1 | `fcfba06eea66` | 有 |
| [_plugins/coding_lsp_default/definition.py](../../../../src/loushang/coding/_plugins/coding_lsp_default/definition.py) | 35 | `d4962f4d9ef7` | 有 |
| [adapters/__init__.py](../../../../src/loushang/coding/adapters/__init__.py) | 3 | `65817c5e5c32` | 有 |
| [adapters/_goal_calculator.py](../../../../src/loushang/coding/adapters/_goal_calculator.py) | 88 | `46f6a9a9d449` | 有 |
| [adapters/_goal_delegation.py](../../../../src/loushang/coding/adapters/_goal_delegation.py) | 76 | `42a490c9f42b` | 有 |
| [adapters/_goal_driver.py](../../../../src/loushang/coding/adapters/_goal_driver.py) | 8 | `f2194c62c3a5` | 有 |
| [adapters/_goal_execution_context.py](../../../../src/loushang/coding/adapters/_goal_execution_context.py) | 55 | `1f943501b416` | 有 |
| [adapters/_goal_planning.py](../../../../src/loushang/coding/adapters/_goal_planning.py) | 33 | `65fb5bf73602` | 有 |
| [adapters/_goal_planning_limits.py](../../../../src/loushang/coding/adapters/_goal_planning_limits.py) | 26 | `eb7ca3808f34` | 有 |
| [adapters/_goal_planning_shared.py](../../../../src/loushang/coding/adapters/_goal_planning_shared.py) | 54 | `abb87756b697` | 有 |
| [adapters/_goal_proposal.py](../../../../src/loushang/coding/adapters/_goal_proposal.py) | 118 | `e1777c25e1a2` | 有 |
| [adapters/_goal_repository.py](../../../../src/loushang/coding/adapters/_goal_repository.py) | 231 | `113f18e82957` | 有 |
| [adapters/_goal_repository_task.py](../../../../src/loushang/coding/adapters/_goal_repository_task.py) | 50 | `637d37788ae9` | 有 |
| [adapters/_goal_work_sources.py](../../../../src/loushang/coding/adapters/_goal_work_sources.py) | 34 | `102f0abfbb32` | 有 |
| [adapters/_verification_work.py](../../../../src/loushang/coding/adapters/_verification_work.py) | 57 | `55a88e4ee112` | 有 |
| [adapters/_work_evidence.py](../../../../src/loushang/coding/adapters/_work_evidence.py) | 45 | `903f172bae2d` | 有 |
| [adapters/agent_invocation.py](../../../../src/loushang/coding/adapters/agent_invocation.py) | 61 | `6812a78d8b31` | 有 |
| [adapters/goal.py](../../../../src/loushang/coding/adapters/goal.py) | 207 | `3c1b478442c3` | 有 |
| [adapters/harnesswork.py](../../../../src/loushang/coding/adapters/harnesswork.py) | 46 | `6078b4bfc8af` | 有 |
| [adapters/interactive_goal.py](../../../../src/loushang/coding/adapters/interactive_goal.py) | 103 | `75a0be9567d1` | 有 |
| [arch/__init__.py](../../../../src/loushang/coding/arch/__init__.py) | 79 | `c11d92f20451` | 有 |
| [arch/__main__.py](../../../../src/loushang/coding/arch/__main__.py) | 8 | `961d44417340` | 有 |
| [arch/_plugin_tool_owner.py](../../../../src/loushang/coding/arch/_plugin_tool_owner.py) | 57 | `43e24aa8a1ee` | 有 |
| [arch/_provider_api.py](../../../../src/loushang/coding/arch/_provider_api.py) | 200 | `a5a9e0368600` | 有 |
| [arch/tool.py](../../../../src/loushang/coding/arch/tool.py) | 61 | `f77573f5ba0b` | 有 |
| [arch/tool_pack.py](../../../../src/loushang/coding/arch/tool_pack.py) | 38 | `184d850126b3` | 有 |
| [authoring/__init__.py](../../../../src/loushang/coding/authoring/__init__.py) | 1 | `dbc0073769c4` | 无 |
| [authoring/extension.py](../../../../src/loushang/coding/authoring/extension.py) | 109 | `6d9525b67929` | 有 |
| [authoring/plugin_smoke.py](../../../../src/loushang/coding/authoring/plugin_smoke.py) | 126 | `3f485ae171d7` | 有 |
| [cli/__init__.py](../../../../src/loushang/coding/cli/__init__.py) | 30 | `ae556698d051` | 有 |
| [cli/__main__.py](../../../../src/loushang/coding/cli/__main__.py) | 66 | `855ff6d25768` | 有 |
| [cli/apphost.py](../../../../src/loushang/coding/cli/apphost.py) | 56 | `4ca3f6755f43` | 有 |
| [cli/application.py](../../../../src/loushang/coding/cli/application.py) | 390 | `d6c99fee84cd` | 有 |
| [cli/args.py](../../../../src/loushang/coding/cli/args.py) | 76 | `a28e5c0b1b66` | 有 |
| [cli/hosted.py](../../../../src/loushang/coding/cli/hosted.py) | 53 | `57d38d80a3a4` | 有 |
| [cli/hosted_client.py](../../../../src/loushang/coding/cli/hosted_client.py) | 40 | `82b3ba5c3051` | 有 |
| [cli/lmux.py](../../../../src/loushang/coding/cli/lmux.py) | 25 | `af490a994140` | 有 |
| [cli/lmux_command.py](../../../../src/loushang/coding/cli/lmux_command.py) | 34 | `3a43f643fcaa` | 有 |
| [cli/mux.py](../../../../src/loushang/coding/cli/mux.py) | 66 | `f3fa267742b2` | 有 |
| [cli/package_cutover.py](../../../../src/loushang/coding/cli/package_cutover.py) | 21 | `b669a9529652` | 有 |
| [cli/package_gc.py](../../../../src/loushang/coding/cli/package_gc.py) | 22 | `0ac5255027ec` | 有 |
| [cli/package_repair.py](../../../../src/loushang/coding/cli/package_repair.py) | 23 | `86024b427311` | 有 |
| [cli/package_worker_native.py](../../../../src/loushang/coding/cli/package_worker_native.py) | 32 | `20ece5043a26` | 有 |
| [cli/package_worker_windows_candidate.py](../../../../src/loushang/coding/cli/package_worker_windows_candidate.py) | 23 | `8b31769a7ee2` | 有 |
| [cli/plugin_private_data.py](../../../../src/loushang/coding/cli/plugin_private_data.py) | 25 | `43ae020a84c4` | 有 |
| [cli/profile.py](../../../../src/loushang/coding/cli/profile.py) | 102 | `e1ed2c6fe4d2` | 有 |
| [cli/screen_startup.py](../../../../src/loushang/coding/cli/screen_startup.py) | 39 | `fa7896e6b8ac` | 有 |
| [cli/startup_route.py](../../../../src/loushang/coding/cli/startup_route.py) | 32 | `89940901ca6f` | 有 |
| [compaction/__init__.py](../../../../src/loushang/coding/compaction/__init__.py) | 1 | `b888b1e28d65` | 有 |
| [compaction/profiles.py](../../../../src/loushang/coding/compaction/profiles.py) | 46 | `09363a547c7c` | 有 |
| [composition/__init__.py](../../../../src/loushang/coding/composition/__init__.py) | 1 | `f5a1a880e16a` | 无 |
| [composition/base_owners.py](../../../../src/loushang/coding/composition/base_owners.py) | 81 | `cab7d0afa0e3` | 有 |
| [composition/base_plugin.py](../../../../src/loushang/coding/composition/base_plugin.py) | 241 | `428c19d18345` | 有 |
| [composition/base_product.py](../../../../src/loushang/coding/composition/base_product.py) | 140 | `510e64303c2d` | 有 |
| [composition/bootstrap.py](../../../../src/loushang/coding/composition/bootstrap.py) | 535 | `bd56326b2f64` | 有 |
| [composition/capabilities.py](../../../../src/loushang/coding/composition/capabilities.py) | 18 | `7964aa587236` | 有 |
| [composition/capability_plugins.py](../../../../src/loushang/coding/composition/capability_plugins.py) | 323 | `b16b77481284` | 有 |
| [composition/capability_specs.py](../../../../src/loushang/coding/composition/capability_specs.py) | 98 | `697b764c3122` | 有 |
| [composition/continuity.py](../../../../src/loushang/coding/composition/continuity.py) | 95 | `cda1b76fe3fc` | 有 |
| [composition/dependency_grants.py](../../../../src/loushang/coding/composition/dependency_grants.py) | 74 | `252233acae77` | 有 |
| [composition/external_data.py](../../../../src/loushang/coding/composition/external_data.py) | 48 | `681259f9b712` | 有 |
| [composition/invocation_profile.py](../../../../src/loushang/coding/composition/invocation_profile.py) | 88 | `d50287919269` | 有 |
| [composition/plan.py](../../../../src/loushang/coding/composition/plan.py) | 47 | `29df52f29cc2` | 有 |
| [composition/product_capability_plugins.py](../../../../src/loushang/coding/composition/product_capability_plugins.py) | 75 | `1f8b6a9808e3` | 有 |
| [composition/provenance.py](../../../../src/loushang/coding/composition/provenance.py) | 32 | `22e132b666c8` | 有 |
| [composition/runtime_admission.py](../../../../src/loushang/coding/composition/runtime_admission.py) | 50 | `636a6c41b3ca` | 有 |
| [composition/sets.py](../../../../src/loushang/coding/composition/sets.py) | 140 | `aaaa8b7df320` | 有 |
| [control/__init__.py](../../../../src/loushang/coding/control/__init__.py) | 39 | `d40b494844c5` | 有 |
| [control/sandbox.py](../../../../src/loushang/coding/control/sandbox.py) | 51 | `451697513e7d` | 有 |
| [control/settings_store.py](../../../../src/loushang/coding/control/settings_store.py) | 26 | `68b0191d9615` | 有 |
| [diagnostics/__init__.py](../../../../src/loushang/coding/diagnostics/__init__.py) | 5 | `72b798809913` | 有 |
| [diagnostics/debug_status.py](../../../../src/loushang/coding/diagnostics/debug_status.py) | 22 | `7763d17cbc04` | 有 |
| [diagnostics/profile.py](../../../../src/loushang/coding/diagnostics/profile.py) | 75 | `dca1053d50bf` | 有 |
| [domain/__init__.py](../../../../src/loushang/coding/domain/__init__.py) | 23 | `3f18bd9f1aa9` | 有 |
| [domain/app.py](../../../../src/loushang/coding/domain/app.py) | 45 | `b784cab53d60` | 有 |
| [hosted/__init__.py](../../../../src/loushang/coding/hosted/__init__.py) | 1 | `b0a299201baa` | 无 |
| [hosted/_goal_config.py](../../../../src/loushang/coding/hosted/_goal_config.py) | 47 | `0561e48be61d` | 有 |
| [hosted/_method_config.py](../../../../src/loushang/coding/hosted/_method_config.py) | 19 | `209035204fa4` | 有 |
| [hosted/_repository_config.py](../../../../src/loushang/coding/hosted/_repository_config.py) | 60 | `e1ba675df9f0` | 有 |
| [hosted/application.py](../../../../src/loushang/coding/hosted/application.py) | 213 | `f6c7bf13bc9c` | 有 |
| [hosted/bootstrap.py](../../../../src/loushang/coding/hosted/bootstrap.py) | 105 | `8742a9d287a9` | 有 |
| [hosted/catalog.py](../../../../src/loushang/coding/hosted/catalog.py) | 103 | `c971dcf6ddd1` | 有 |
| [hosted/continuity.py](../../../../src/loushang/coding/hosted/continuity.py) | 57 | `9d2927457878` | 有 |
| [hosted/execution.py](../../../../src/loushang/coding/hosted/execution.py) | 82 | `8c08afd108d8` | 有 |
| [hosted/foreground.py](../../../../src/loushang/coding/hosted/foreground.py) | 29 | `985e2c18d6be` | 无 |
| [hosted/goal.py](../../../../src/loushang/coding/hosted/goal.py) | 49 | `3b58e93b6460` | 有 |
| [hosted/goal_application.py](../../../../src/loushang/coding/hosted/goal_application.py) | 53 | `e20299cf3e6d` | 有 |
| [hosted/local.py](../../../../src/loushang/coding/hosted/local.py) | 65 | `9e2a9a8c57d7` | 有 |
| [hosted/macos_service.py](../../../../src/loushang/coding/hosted/macos_service.py) | 21 | `4e5b15ee1c32` | 无 |
| [hosted/managed/__init__.py](../../../../src/loushang/coding/hosted/managed/__init__.py) | 7 | `8e885db1b4f3` | 无 |
| [hosted/managed/catalog.py](../../../../src/loushang/coding/hosted/managed/catalog.py) | 42 | `12bbece65503` | 有 |
| [hosted/managed/local.py](../../../../src/loushang/coding/hosted/managed/local.py) | 57 | `0c30fd08caa2` | 有 |
| [hosted/managed/process.py](../../../../src/loushang/coding/hosted/managed/process.py) | 56 | `4b33028d3ae3` | 有 |
| [hosted/managed/service.py](../../../../src/loushang/coding/hosted/managed/service.py) | 15 | `8d44022e489d` | 有 |
| [hosted/method.py](../../../../src/loushang/coding/hosted/method.py) | 47 | `0f4c1e9f3fe0` | 有 |
| [hosted/method_application.py](../../../../src/loushang/coding/hosted/method_application.py) | 30 | `645dffaab589` | 有 |
| [hosted/resume.py](../../../../src/loushang/coding/hosted/resume.py) | 70 | `4569b3001196` | 有 |
| [hosted/session.py](../../../../src/loushang/coding/hosted/session.py) | 125 | `6b56582106a8` | 有 |
| [hosted/workspace_catalog.py](../../../../src/loushang/coding/hosted/workspace_catalog.py) | 50 | `0064e49e0c2e` | 有 |
| [hosted_workspace.py](../../../../src/loushang/coding/hosted_workspace.py) | 9 | `998a99f36c10` | 无 |
| [interaction/__init__.py](../../../../src/loushang/coding/interaction/__init__.py) | 1 | `f1b7af20cc07` | 有 |
| [interaction/goal.py](../../../../src/loushang/coding/interaction/goal.py) | 101 | `57078c7f262d` | 有 |
| [interaction/model_selection.py](../../../../src/loushang/coding/interaction/model_selection.py) | 31 | `c05cbda3a6e9` | 有 |
| [interaction/settings_profile.py](../../../../src/loushang/coding/interaction/settings_profile.py) | 67 | `7d79df756b17` | 有 |
| [lsp/__init__.py](../../../../src/loushang/coding/lsp/__init__.py) | 128 | `da32cf138de6` | 有 |
| [lsp/_deferred_generation.py](../../../../src/loushang/coding/lsp/_deferred_generation.py) | 43 | `2d6c0873ed7d` | 有 |
| [lsp/_plugin_tool_owner.py](../../../../src/loushang/coding/lsp/_plugin_tool_owner.py) | 61 | `e2ea0141e59c` | 有 |
| [lsp/_provider_api.py](../../../../src/loushang/coding/lsp/_provider_api.py) | 178 | `7d620935bcce` | 有 |
| [lsp/discovery.py](../../../../src/loushang/coding/lsp/discovery.py) | 98 | `fb7221ae1d21` | 有 |
| [lsp/tools.py](../../../../src/loushang/coding/lsp/tools.py) | 44 | `9322663bbb91` | 有 |
| [package/__init__.py](../../../../src/loushang/coding/package/__init__.py) | 34 | `b2ec4879e26c` | 无 |
| [package/builtin_wheel.py](../../../../src/loushang/coding/package/builtin_wheel.py) | 95 | `ebdbe451150e` | 有 |
| [package/product_preview.py](../../../../src/loushang/coding/package/product_preview.py) | 109 | `6ccf4f4f8356` | 有 |
| [package/product_runtime.py](../../../../src/loushang/coding/package/product_runtime.py) | 147 | `079c441535e9` | 有 |
| [package/product_worker_ordinary_error.py](../../../../src/loushang/coding/package/product_worker_ordinary_error.py) | 12 | `dc44f3a352ef` | 有 |
| [package/product_worker_query_consumer.py](../../../../src/loushang/coding/package/product_worker_query_consumer.py) | 63 | `609d6d0702db` | 有 |
| [package/product_worker_session_composition.py](../../../../src/loushang/coding/package/product_worker_session_composition.py) | 92 | `68bef97077e3` | 有 |
| [package/worker_tool_identity.py](../../../../src/loushang/coding/package/worker_tool_identity.py) | 5 | `c899e6907424` | 有 |
| [platform/__init__.py](../../../../src/loushang/coding/platform/__init__.py) | 5 | `5067f225f963` | 有 |
| [platform/version_check.py](../../../../src/loushang/coding/platform/version_check.py) | 45 | `55a5443f16ae` | 有 |
| [plugin_manager/__init__.py](../../../../src/loushang/coding/plugin_manager/__init__.py) | 1 | `b03d3fa17f0c` | 无 |
| [plugin_manager/explanation.py](../../../../src/loushang/coding/plugin_manager/explanation.py) | 47 | `95f98c913945` | 有 |
| [plugin_manager/operation_guidance.py](../../../../src/loushang/coding/plugin_manager/operation_guidance.py) | 33 | `08755c982e23` | 有 |
| [plugin_manager/preview.py](../../../../src/loushang/coding/plugin_manager/preview.py) | 73 | `4804daf5b83d` | 有 |
| [plugin_manager/read_sdk.py](../../../../src/loushang/coding/plugin_manager/read_sdk.py) | 101 | `ee00f8989ef9` | 有 |
| [plugin_manager/support_status.py](../../../../src/loushang/coding/plugin_manager/support_status.py) | 28 | `3474d04da0bd` | 有 |
| [presentation/__init__.py](../../../../src/loushang/coding/presentation/__init__.py) | 1 | `965884684e16` | 有 |
| [presentation/tui/__init__.py](../../../../src/loushang/coding/presentation/tui/__init__.py) | 1 | `b8a7f20cd16c` | 有 |
| [presentation/tui/plain.py](../../../../src/loushang/coding/presentation/tui/plain.py) | 49 | `f2d4264d59c2` | 有 |
| [prompt/__init__.py](../../../../src/loushang/coding/prompt/__init__.py) | 19 | `cedead4f9337` | 有 |
| [prompt/assembler.py](../../../../src/loushang/coding/prompt/assembler.py) | 54 | `fc8b8832a1a4` | 有 |
| [prompt/defaults.py](../../../../src/loushang/coding/prompt/defaults.py) | 48 | `a1e8a9478958` | 有 |
| [resources/__init__.py](../../../../src/loushang/coding/resources/__init__.py) | 1 | `c9776de2b286` | 有 |
| [resources/catalog.py](../../../../src/loushang/coding/resources/catalog.py) | 127 | `d5dc7e8d41d9` | 有 |
| [resources/extensions/__init__.py](../../../../src/loushang/coding/resources/extensions/__init__.py) | 1 | `af20478e02bd` | 有 |
| [resources/prompts/__init__.py](../../../../src/loushang/coding/resources/prompts/__init__.py) | 1 | `71e2cecccf1d` | 有 |
| [resources/runtime.py](../../../../src/loushang/coding/resources/runtime.py) | 66 | `434552f612dd` | 有 |
| [resources/skills/__init__.py](../../../../src/loushang/coding/resources/skills/__init__.py) | 1 | `ba49c7e18935` | 有 |
| [resources/themes/__init__.py](../../../../src/loushang/coding/resources/themes/__init__.py) | 1 | `424c3190aec5` | 有 |
| [resources/tool_authority.py](../../../../src/loushang/coding/resources/tool_authority.py) | 26 | `babaa1cb8d39` | 有 |
| [resources/tool_pack.py](../../../../src/loushang/coding/resources/tool_pack.py) | 146 | `8c6bf9234372` | 有 |
| [resume/__init__.py](../../../../src/loushang/coding/resume/__init__.py) | 1 | `7cb76086a991` | 无 |
| [resume/_cleanup.py](../../../../src/loushang/coding/resume/_cleanup.py) | 9 | `4d329e94354b` | 有 |
| [resume/activation_plan.py](../../../../src/loushang/coding/resume/activation_plan.py) | 128 | `3b909e8d0e98` | 有 |
| [resume/composition_comparison.py](../../../../src/loushang/coding/resume/composition_comparison.py) | 41 | `9488808166ac` | 有 |
| [resume/continuation.py](../../../../src/loushang/coding/resume/continuation.py) | 75 | `e3af1613d897` | 有 |
| [runtime/__init__.py](../../../../src/loushang/coding/runtime/__init__.py) | 7 | `0271ef1d298a` | 有 |
| [runtime/agent_session_runtime.py](../../../../src/loushang/coding/runtime/agent_session_runtime.py) | 117 | `222e059089a2` | 有 |
| [sdk_surface.py](../../../../src/loushang/coding/sdk_surface.py) | 61 | `628026cac2b3` | 有 |
| [session/__init__.py](../../../../src/loushang/coding/session/__init__.py) | 47 | `2d65fb3ef3ad` | 有 |
| [session/agent_session.py](../../../../src/loushang/coding/session/agent_session.py) | 186 | `0f13f0809290` | 有 |
| [session/manager.py](../../../../src/loushang/coding/session/manager.py) | 80 | `6da26fad9002` | 有 |
| [session/multiagent.py](../../../../src/loushang/coding/session/multiagent.py) | 249 | `91bd68736339` | 有 |
| [ui/__init__.py](../../../../src/loushang/coding/ui/__init__.py) | 1 | `1d97f5e2821b` | 有 |
| [ui/cli.py](../../../../src/loushang/coding/ui/cli.py) | 19 | `4974fea14fcb` | 有 |
| [ui/completion.py](../../../../src/loushang/coding/ui/completion.py) | 29 | `8b1ba8f45d53` | 有 |
| [ui/mode.py](../../../../src/loushang/coding/ui/mode.py) | 141 | `58781a00c5f9` | 有 |
| [ui/plain_app.py](../../../../src/loushang/coding/ui/plain_app.py) | 17 | `79bfb871e9bc` | 有 |
| [ui/plugin_theme.py](../../../../src/loushang/coding/ui/plugin_theme.py) | 56 | `0b675e2c002d` | 有 |
| [ui/product_binding.py](../../../../src/loushang/coding/ui/product_binding.py) | 126 | `5b015104768b` | 有 |
| [ui/screen_app.py](../../../../src/loushang/coding/ui/screen_app.py) | 122 | `8905390505d7` | 有 |
| [ui/screen_input.py](../../../../src/loushang/coding/ui/screen_input.py) | 72 | `38c780a92efd` | 有 |
| [ui/screen_surfaces.py](../../../../src/loushang/coding/ui/screen_surfaces.py) | 99 | `0fb9855a92d1` | 有 |
| [workspace/__init__.py](../../../../src/loushang/coding/workspace/__init__.py) | 1 | `4108db2f6a75` | 无 |
| [workspace/operations.py](../../../../src/loushang/coding/workspace/operations.py) | 25 | `a036b4b92dc0` | 有 |
| [workspace/worktree.py](../../../../src/loushang/coding/workspace/worktree.py) | 37 | `f23b8cd2eb6f` | 有 |

### 现行新增路径与原职责的交接

上述 174 个文件中，160 个在历史表中已有同路径源码链接。其余 14 个文件的当前
职责与下游所有者如下。这份对账覆盖现行新增路径，历史条目中已删除或迁出目录的
原实现仍按各场景的验收记录核对。

| 现行路径 | Coding 保留的职责 | 执行所有者 |
| --- | --- | --- |
| `_compat/__init__.py`、`authoring/__init__.py`、`composition/__init__.py`、`hosted/__init__.py`、`plugin_manager/__init__.py`、`resume/__init__.py`、`workspace/__init__.py` | 命名空间说明，每个文件一行 | 各组件原入口 |
| `_compat/root_names.py`、`_component_imports.py` | 原导入身份、持久记录别名及公开 SDK 名称 | [Harness SDK 导入组件](../../../../src/loushang/harness/sdk_surface.py)装载原实现并恢复兼容身份 |
| `hosted/foreground.py`、`hosted/managed/__init__.py` | 前台启动命令、Coding 应用工厂和延迟加载 | [AppHost 前台与受管启动](../../../../src/loushang/apphost/integrations/_coding_launch.py)负责运行及交接 |
| `hosted/macos_service.py` | macOS 原 Job 标签、旧目录声明和产品错误 | [AppHost 本地应用](../../../../src/loushang/apphost/local_application.py)处理原服务停用检查与旧目录定位 |
| `hosted_workspace.py` | 既有 Coding 工作区类型和序列化身份 | [Harness 工作区](../../../../src/loushang/harness/workspace/hosted.py)持有记录字段和验证 |
| `package/__init__.py` | 延迟选用 Coding 安装入口和 Worker 会话准备 | [Harness Package Product](../../../../src/loushang/harness/package_product/_plugin_bootstrap.py)与[Harness Session](../../../../src/loushang/harness/session/bootstrap_construction.py)分别持有打开与装配 |

### 当前大块执行链的保留边界

下表按 `e9513cf99` 重新核对调用方与接收方。物理行数是目录内生产 Python，
用于定位。下表各项已有执行所有者，所列目录体量不计作可退出代码。

| Coding 组件 | 物理行 | 生产入口与执行所有者 | Coding 保留边界 |
| --- | ---: | --- | --- |
| composition | 2,086 | `create_agent_session` 和 `create_agent_session_runtime` 通过 [Harness Session 构造](../../../../src/loushang/harness/session/bootstrap_construction.py)接管工作区启动、所有者发布与未交接资源清理 | 标准/最小/架构装配选项、首方 Plugin 信任、配置、原 SDK 参数和错误 |
| hosted | 1,403 | 公开前台应用经 [AppHost 应用装配](../../../../src/loushang/apphost/integrations/_foreground_application.py)，独立本地与受管进程共用 [AppHost 本地启动](../../../../src/loushang/apphost/local_application.py) | 应用 Profile、能公开交付的会话类型、Goal/Method 输入、旧启动标识和签名 |
| adapters | 1,295 | 交互 Goal 与 Repository Goal 将历史、验证和生命周期交给 [HarnessWork Session Goal](../../../../src/loushang/harnesswork/integrations/session_goal.py) | 验收词表、模型提示词、Method 及工具准入、验证与任务绑定 |
| cli | 1,155 | `run_cli` 把预解析、运行时构造、命令分派和关闭交给 [Harness CLI](../../../../src/loushang/harness/cli/application.py) | 子命令和模式选择、产品会话工厂、默认帮助与 TUI/遗留命令入口 |
| package | 557 | `_FRESH_BOOTSTRAP` 复用 [Package Product](../../../../src/loushang/harness/package_product/_coding_product_state.py)，普通与恢复会话进入 [Session Worker 装配](../../../../src/loushang/harness/session/_worker_provider.py) | 内建 Wheel 清单、工作区设置输入、会话绑定名义类型和查询工具声明 |
| plugin_manager | 283 | CLI、SDK 与 RPC 经 [Harness CLI 的工作区绑定](../../../../src/loushang/harness/cli/plugin_management.py)复用读取与修复，围栏内资源预览交给 [Resource Catalog](../../../../src/loushang/harness/resource_catalog/bootstrap_projection.py) | 预览默认装配、产品错误、操作帮助与公开类型 |
