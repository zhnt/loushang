# A82：系统源码增长与接收层复杂度复核

- Authority: COD-RESP-GOAL-002 的计量与当前差距记录，不是整套架构的质量验收。
- Design status: 三独立视角只读复核；本次不选择新的大规模迁移接口。
- Implementation status: A81增长账已逐文件核实；仅退出一处无消费者的私有兼容壳。
- Owner: Coding及共享层；Root综合职责、运行、数据三个独立视角。
- 切点：A81 `5b6e702d5b514b0ad90e6e929ea2ea1ac16ba220`。

## 12,986是系统净增长，不是Harness单独增长

采用原Goal冻结的1,845份生产源码清单，而非当时Git HEAD：该起点包含原未提交
实物。清单SHA为 `61d7c2a6f5ffb077bab403788ce7683ce0771f481641ff975ab505defe13ad77`。
对照A81全部1,967份当前生产源码逐路径/字节/物理行重算，结果如下。

| 生产区域 | 原Goal起点 | A81切点 | 净变化 |
| --- | ---: | ---: | ---: |
| Coding | 137,755 | 114,179 | −23,576 |
| Harness | 328,319 | 359,514 | +31,195 |
| AppHost | 16,654 | 18,424 | +1,770 |
| HarnessWork | 7,336 | 7,862 | +526 |
| GUI三生产根 | 8,008 | 10,974 | +2,966 |
| AppServer | 7,177 | 7,269 | +92 |
| AppService | 6,521 | 6,534 | +13 |
| 其他生产区域 | 123,024 | 123,024 | 0 |
| **系统合计** | **634,794** | **647,780** | **+12,986** |

Coding以外合计+36,562，抵消Coding的−23,576后才是+12,986。
口径为原四生产根及其已约定语言扩展；测试、文档、示例和声明资产另列。
这不是整个仓库所有文本文件的行数。

## 同期主线增长与重构成本分开

原主线 `8ad6b6098f1c24c8cfb6f4d9d290e99bc74d618d` 到当前主线
`2aa2f7deb8de9de5e79603f03627b3df115d0cf4` 的两个提交树，在同一生产口径下
净增3,583行：Code+512、GUI+2,966、AppServer+92、AppService+13，其余净零。

12,986−3,583=9,403，是扣除原上游提交树增量后的记账残差，包含本轮重构和
合并适配/交互。重叠的上游Code方法曾接入共享owner，不能把此残差再宣称为精确
独占归因，更不能用上游HEAD替代原未提交Goal基线。此前各同步阶段的实物增量
包含当时归并变化，与两个原提交树的纯差额也不应混用。

因此，主线同步只解释部分增长。扣除后仍有明显净增，不能用同步解释全部成本，
也不能把Coding目录减行等同于系统复杂度下降。

## Harness增长集中在哪里

| Harness区域 | 相对原Goal净变化 |
| --- | ---: |
| Worker | +17,502 |
| Package Product | +5,832 |
| Session | +3,760 |
| Transcript | +1,300 |
| 其他 | +2,801 |
| 合计 | +31,195 |

84个新增Harness模块共有28,725行，既有模块净增2,470行。新增模块中117个
Protocol声明占1,083物理行；它们不是全部可删成本，也不足以解释所有增长。
静态直接导入复核中，26个新增模块仅有Coding直接导入者，18个仅一个直接导入者。
该证据不包含所有动态导入、reexport和间接消费，不能直接推断owner错误；但也不能
据“移到Harness”就宣称跨产品复用或重复算法已消除。

对非小型完整函数体的精确AST筛查未发现这些新增模块之间的直接同体组。它只能
排除明显原样复制，不能证明语义去重、高内聚或接口成本合理。

## 已定位的复杂度欠账与必要合同

| 实物 | 已核实的问题或必要边界 | 后续处置 |
| --- | --- | --- |
| A56普通Worker/Windows准备 | 没有第二份生命周期权威；Graph失败释放的一次性guard有实际竞争场景。仍有effectful Product端口；Windows cleanup当前是Core→Code薄绑定→Core往返，物理IO已归Core（A87纠正） | 闭合真实操作程序，不能把所有callback标成纯值或再次加wrapper |
| A65 builtin bootstrap | 240行程序无新增Task/锁/缓存，真实install与enable共用历史证明；本片+64 | 认可职责归位，保留完整成本，不当系统净去重 |
| A78 Linux恢复 | Registry/RepairJournal/C5仍各自单一；1402行接收体和bindings/Code实际类构造增加阅读路径 | 核重复receipt精确查找、bindings反复装配和Core→Code薄构造→Core的必要性 |
| A80 canonical Catalog | Factory交付前pending与Catalog交付后custody保护不同资源阶段，不能简单合并。23个抽象政策方法、额外mixin、Code薄转发确有接口成本 | 先合并只有一个消费者的legacy-open转发，再核常量getter及构造绑定；不删失败资源保留 |
| A81 Goal history | 实际builder已经直接使用Core source；Code还留下没有消费者的私有 `_HistorySource` | 本片删除此壳及unused import，不改实际builder/DTO/codec |

A56/A65/A78/A80/A81五片自身系统净增合计2,558行，只是全量增长的一部分。
既有评审和测试证明了指定职责/行为合同，不自动证明系统整体更简单。

兼容视角还确认，新增A78反射probe把方法实现的module/qualname及是否存在于类
自身`__dict__`一起冻结，超过了已证明的公开合同。它不能反过来成为永久保留薄
覆盖层的理由：两处仅super转发的私有覆盖共38行定义没有外部消费者，原C5静态
属性检查也支持继承。后续应保留原raw和完整wire/failure/authority观察，明确区分
有效公开API/签名与偶然实现位置，再退出多余覆盖；不能顺势放宽真实公开DTO字段、
FQN、own annotations或持久合同。A80晚取私有类alias也不能直接等同于必要的
构造失败窗口；保持raw custody与实际constructor故障时点后，应减少这类接缝。

## 本片实物改动与验证

Code `_goal_execution_context.py` 从147降为137行：仅删除无生产或测试消费者的
私有 `_HistorySource` 及未用import。它不在公开导出/持久schema，原API fixture
和DTO pickle观察也不包含它；模块没有依赖它的动态分派或注册。
原七个其余顶层定义（两个DTO、五个函数）AST完全相同。
Code及Core两个真实context入口仍调用原共享builder，由其直接构造原Core source。

此前把“旧私有FQN曾存在”当成保留理由，缺少真实合同依据；本片纠正这一过度
兼容。公开API、三个公开DTO、实际读图/图片处理与Task/清理程序保持。
不把移除10行包装称为已经解决系统增长，更不通过紧凑格式或删必要cleanup换行数。

原67固定探针加原公开兼容模块共77项通过（5.76s），期望/断言/输入未改。
单源mypy、Ruff/format和其余定义AST核对通过；三独立视角无本次窄删除阻断。
完整四产品路线、平台与原AI覆盖率基线问题仍按各既有记录，不扩称全套检查通过。

本片Code−10、系统−10、接收侧0。当前Coding430文件114169行，系统1967源647770行；
其余1966原source SHA及13原包资源保持。相对原Goal累计Code−23586、系统+12976；
剔除同上游树增量后残差9393。原完整P1–P4/领域化/≤15K目标仍未完成。

原基线、逐路径/组件账、上游提交树账、结构分析、三独立审查、删除前源/AST证明
及实际终态在产品树外 `a82-system-cost-audit` 保存。

## 接下来的实施选择

优先削减当前共享层已定位的间接层、重复装配和效果回借，再选择新的职责迁移。
每批分别证明旧操作体退出、实际复用、接口/兼容全成本及状态/资源权威没有复制。
新增共享模块须有具体职责和成本依据；不以“Coding减少”单项接受架构收益。
必要、适度系统增长的原准则保持，不能把本审计擅自改成新PR门禁或无条件净减指标。


## A83后续：退出cleanup authority两私有转发

实际移除 `_complete_repair_verified` 与 `_verify_tree_review` 两原样super覆盖，
Code源153→113，接收侧无新增，整模块在仅移除两定义后的AST与原源完全一致。
公开入口/签名/DTO/authority身份不变，私有实现metadata随继承改变；Core正常、
UnderGuard/Registered分派及C5静态绑定均核实保持。原143固定观察通过（23.09s），
未改反射probe或任何期望。三个独立视角窄接受；不把40行解释为9k成本债已解决。
当前Coding114129/系统647730，完整Goal保持partial。


## A84后续：legacy-open转交层退出

原AppHost Catalog唯一调用的私有global helper并回原方法，739→721。保五个
boundcallable入口捕获顺序，随后操作体AST原样；整模块在逆变换后与旧源AST相同。
原构造在try外、restore/readback/候选失败和dispose覆盖合同不改。原66固定观察
通过（27.36s），测试/期望不改，单源静态检查及三实际视角窄接受。系统/接收侧
各−18、Code0，没有新增组件/接口；当前系统647712、Code114129，完整Goal继续。


## A85后续：实际factory/type绑定代三虚拟getter

原factory对象及两实际类在Code构造时绑定，Core直接引用，退出三getter及三
抽象hook，无新owner/profile。资源取得/异常catch/legacy借用关闭责任均不改；
不再支持构造后晚替私alias，并非削弱公开合同。两个完整故障场景改对实际类
__init__注入，原36个assert/raises及所有输入/期望保持；候选故障分支不动。
首64过/2挂点失效失败与一次错误测试路径的collection失败保留；最终66固定加
三个原消费者模块共111过（42.36s）。三独立实际视角接受，Code−12/Core−8/系统
−20；其他1965源与13资源同。当前Code114117/系统647692，完整Goal继续。


## A86后续：同一retained receipt读取程序复用

两个实际入口调用原ReceiptHistory新增精确查找，校验仍在各自构造history前，
完整读取/退出guard后首匹配的原顺序不变。原155回归通过（19.82s），测试/期望
不改；三源mypy/Ruff/format及三实际视角窄接受。正常格式全部计账后Code−7、
接收侧+2、系统−5；无新module/manager/state，当前Code114110/系统647687。
新共享能力由两个真实消费者使用，但不因此宣称整体复杂度或完整Goal已经完成。


## A87纠正：effectful薄绑定不等于Code厚IO程序

三独立视角重新沿当前cleanup调用到物理叶子，确认A82概括‘仍留Code厚IO’过宽，
属于审计判断纠正，不是新迁移成果。orphan/inventory/native/receipt/activation及
原生Job观察的实际程序均已归原Core/Hosting；保留的Code准入/绑定/证明政策有
多层接线成本，但不能据此重复实现采集器。两次独立native重读不能合并。真实
未共享stage capture是另一个完整场景；尚无采用或减量证明。详见
[当前路径](key-designs/windows-worker-cleanup-current-path.md)。本片生产源码零变化。

## A88后续：完整stage capture职责归位及接收成本

Code原完整capture物理操作退出，现有PackageProduct直接使用已有StageInspection、
actual Product与原native API；底层Worker源码不改。没有回借Code IO、constructor
factory callback、root-owner框架或新的模块/manager。保留真实partial/retirement
消费者需要的薄helper和_identity import，不能为减行数删掉真实合同。
最终Code−90/接收+131/系统+41，已计临时值类型、窄intent Protocol、所有import/
注释/格式。属于完整职责迁移及类型边界成本，不计去重或系统精简；全系统647728
相对Goal634794基线仍净增12934。三视角有界接受及实际157项通过见
[A88](key-designs/windows-stage-capture-custody-convergence.md)。整体15K与P1–P4未完成。

## A89后续：两条完整capture真正合一

Reserved旧完整操作直接复用A88原capture，Code447→376（−71），原complete薄适配
344→350（+6），接收609→602（−7），系统净−72，含全部ExitStack/import/error与
budget叶/格式。A88+A89从原complete434+reserved447+Core478=1359到350+376+602=
1328，两片合计Code−155/接收+124/系统−31；原生产重复退出，不是又加一份共享层。
Code113955/系统647656，相对Goal基线系统仍+12862；不能把这31行说成累计增长
已解决。R1 generator因实际StopIteration合同风险不采用，R2复用标准ExitStack
保持同步、真实DTO寿命及原错误域。完整成本/故障来源见
[A89](key-designs/windows-stage-capture-custody-convergence.md#a89完整reserved捕获复用与共同寿命)。

本片接收体重建为正常格式前618行（结构+9）→正常格式602（格式−16）；Code两源
−65没有本轮格式变化。故系统物理−72分为结构−56/格式−16，不把全部物理行差
冒称逻辑去重。另加404行显式测试及9102字节原观察fixture，测试/文档成本另列。

## A90后续：原publication直接完整捕获receipt

Code AgentSession2101→2010（−91），原publication168→239（+71），系统−20。
两个完整Code捕获程序退出，原state/fanout仍唯一；四Code getter仅纯数据投影。
R2直接复用已有三键identity，删除R1新增canonical wrapper；原四键Ledger不改。
接收体格式前241→239，故结构净−18/格式−2。当前Code113864/系统647636，仍较
Goal系统基线+12842；不把本片当整个系统简化完成。显式测试705行与14781字节
lossless原fixture另列，不扩PR gate。全合同/失败与输入修正见
[KD009 §21](key-designs/startup-session-assembly-convergence.md#21-a90原publication直接捕获完整receipt)。

## A91后续：partial物理职责归位及A89异常链纠正

Code三源合计−109，现有PackageProduct接收+137，全系统净+28；结构+47、格式−19。
这批完成partial捕获程序退出并恢复full/reserved原生关闭异常链，没有消除另一份
partial重复算法，不计系统精简。当前Code113755、系统647664，较Goal基线分别
−24000/+12870；整体增长问题仍在。复用既有StageInspection、Product root与whole-child
close，无新manager/模块；纯公开DTO构造保留原资源时点，scope不泄漏到Code。
四源、原R1/R2失败、pre-A89正确旧行为及完整有限验证见
[A91](key-designs/windows-stage-capture-custody-convergence.md#a91完整partial-capture与原生关闭区域)。
新增显式测试1071行、两压缩fixture34219字节与文档另列，不包含在生产源码增减。

## A92后续：原激活lease机制合一

这批没有Coding源码增删。Continuity原Callback机制149→168（+19），Generation所在
模块883→836（−47），系统净−28且没有格式减量；不是另迁一份Code领域算法。
两阶段必要lease实例保持，consume/abort/Event/共享Task算法只留一份。R1 Event
失败范围变化及R2新selfcycle均未交付，实际反例分别4失败/1失败保留，R3旧41项
全部通过。当前Code113755/系统647636，较Goal基线−24000/+12842，累计系统增长
仍未解决。新增482行显式probe、4627字节原41观察gzip及文档另列，不扩默认发现
或PR gate。完整源码、旧期望来源和验证限制见[A92](key-designs/activation-lease-lifecycle-convergence.md)。

## A93后续：完整Windows backend custody归位

Code release205→129（−76）、installed234→148（−86）、approval owner108→94（−14），
合计−176；现有PackageProduct组件增加312行私有完整程序，系统净+136。14个纯绑定、
3空slots方法提供者、窄类型端口、兼容转发/实际公开值、import及排版全部计入。
不是去重收益或又建一套Wheel/native/receipt引擎。原完整草拟源与常规Ruff逐阶段重建，
最终四源逐字同接受R2：结构+66/排版+70=物理+136；这是该构建过程的计量，不是
逻辑最小行数证明。Code三处产品准入谓词归一个Code helper，领域政策没有换目录。
当前Code113579/系统647772，相对Goal起点−24176/+12978，整体增长仍未解决。
新增932行显式探针、40390字节lossless原fixture、1处原native测试hook转接及文档
另列；原assert AST同，不扩gate。完整旧值/失败来源及H5旧失败见
[A93](key-designs/windows-backend-release-custody-convergence.md)。

## A94后续：H5既有显式operator边界协调

生产源码/资源零变化；1968源及13资源SHA与A93同。Coding113579/系统647772，
累计−24176/+12978；本批不计精简收益。成本仅为现有H5测试的精确一文件/一符号
减域及Current/History/交付文档协调，不增加gate或运行机制。三视角有界接受、
最终受影响25过、文档9过；扩大Hosting结果及仍开放5项基线问题见
[H5 A94证据](../hosting/harness-worker-adapter-h5.md#a94-reconciliation-evidence)。
原A93失败记录保历史，不回写旧结果；完整Goal仍未达标。

## A97后续：退出配置Continuity的重复迁移支路

Code/系统均−12：删除重复body/header15行，合并短路条件排版增加3行；接收组件与
兼容适配均0，不新增API/manager/gate。1609→1597的原文件逆变换后整AST同，
原30项配置bootstrap回归通过。当前Coding113567/系统647760，较Goal起点−24188/
+12966；仍有系统累计增长及完整15K差距，详见[当前执行记录](coding-responsibility-convergence-progress.md)。
A95缓存和A96普通Session候选不采用，生产收益0，避免重复此前不经济的适配方案。

## A98后续：未交付Session的原owner清理责任

已复现交付前注册失败持有实际Product租约且无可达完整清理owner；本片修复恢复
缺口，不计精简收益。Coding bootstrap+20（含薄getter/失败绑定）、原Session cleanup
+121、原TranscriptStore+29，兼容绑定已含Code不得重计，系统+170。测试两显式probe
527行另计、不进默认PR route；54原/18新本地检查合计72过，另原SDK14过。当前Coding113587/
系统647930，较Goal起点−24168/+13136；15K尚98587。完整边界、失败和证据限制见
[KD009 §22](key-designs/startup-session-assembly-convergence.md#22-a98完成构造后的session交付失败责任)。


## A99：Windows cleanup证明基类候选不采用

已制作六方法的完整树外原型：Coding−176、原PackageProduct接收模块+234、系统
+58。原IO/锁/日志/资源owner均已共享，本候选不退出第二实现；新增两个Protocol、
泛型继承及三个实现接点只服务一个实际子类，收益不足，三视角评审后不采用。
原型漏导入cast另为静态阻断，不构成生产缺陷；原型未进入Product、未执行pytest，
不宣称运行或Windows验证。实际生产增删均0，全部1968源及13资源SHA保持A98；
Coding113587/系统647930不变，精简收益0。详见[当前处置](coding-responsibility-convergence-progress.md)。


## A100：原Session清理责任覆盖scoped-model失败

Coding bootstrap+7（含同候选身份薄guard）、原Core construction+25/cleanup+4，
系统+36；旧机制复用，无新manager/Task/registry/协议，属于故障顺序修复而非
精简。测试probe357行另计，无新PR gate。当前Coding113594/系统647966，较Goal
起点−24161/+13172，15K尚98594；全部增量与未关闭构造路径见
[KD009 §23](key-designs/startup-session-assembly-convergence.md#23-a100scoped-model失败交接复用原session清理责任)。


## A101：既有Task观察操作直接去重

R3删28份私有同体，以原Foundation两函数+22别名/6staticmethod替代。Foundation+9、
Coding−14、AI−6、AppHost−11、AppService−4、Hosting−4、Harness−2，系统−32。
完整imports/接收成本已含，不新增Task/状态/owner。九个原stdlib/固定依赖源恢复，
不为数行收益改变合同。当前Coding113580/系统647934，较Goal−24175/+13140；15K
尚98580。测试127行/冻结数据478行另计，无新PR gate；542相关检查过/1skip、70架构
过/2原失败复现、AI935过但原新coverage均未达门槛，未覆盖行数相同。详见
[KD004 A101](key-designs/owned-task-join-convergence.md#a101同一原模块的task观察操作去重)。


## A102：已有Catalog消费者清单协调

生产源码及兼容适配增删均0，全部1968源及13资源SHA保持；Coding113580/
系统647934，相对Goal−24175/+13140，15K尚98580。仅两既有架构测试+29行及
Current说明协调，精简收益0。例外精确限定A80已接受的同实例Catalog/公共值
导入，不要求其必须存在，所有旧required成员/断言/路由保留；属于范围缩减而非
新增PR条件，详见[A102](key-designs/canonical-transcript-catalog-custody-convergence.md#a102-reconcile-the-existing-consumer-inventories)。


## A103：完整普通孤儿恢复资格程序归原 Product

Coding1820→1743（−77），原 Harness Product runtime2277→2398（+121），全系统净
+44。无重复算法消除；增长是原 owner 接收整条 FD/GC/根证据/repair 及类型与兼容
适配的实付成本。两 Code 薄入口和全部格式成本均计入。当前 Coding430源113503、
系统1968源647978，相对 Goal−24252/+13184；距15K98503。其余1966源/13资源同 SHA。
这是职责归位而非全系统精简，详见[A103](key-designs/ordinary-orphan-recovery-convergence.md)。
显式本地 probe/冻结 JSONL、文档另计，不扩默认 PR gate；Windows 原生仍未验证。


## A104：完整 metadata fallback 文件系统程序

Code669→559（−110），原Resources filesystem503→681（+178），系统净+68。全部
2-property Protocol/TypeVar、参数、纯16键投影、imports与格式均计入；是完整资源
操作归位，不是算法去重。当前430源113393/系统1968源648046，较Goal−24362/+13252，
距15K98393。其余1966源及13资源 SHA 同；原测试改2挂点但不改断言/覆盖，新显式
probe202+JSONL243行（777286 bytes）另计，不扩默认gate。完整验证与限制见
[A104](key-designs/native-fallback-metadata-custody-convergence.md)。旧Catalog清单失败仍在。


## A105：已有 Catalog 消费者库存协调

生产源码、接收/兼容适配均0变更；全部1968源/13资源 SHA 同A104。当前Coding113393/
系统648046，相对Goal−24362/+13252、距15K98393，精简收益0。仅原清单测试净增24
行，保3节点/8断言/7必需成员；属于已授权门禁scope reduction而非新失败条件。
逆AST、76反事实及原完整模块3过终态见[KD009 §24](key-designs/startup-session-assembly-convergence.md#24-a105协调两项已接受-catalog-消费者库存)。


## A106：原 Session 接管完整历史读取任务程序

Coding829→780（−49）、原Session454→538（+84），系统净+35；包括全部初始化、
Protocol/TypeVar、参数/薄入口与格式。没有重复算法消除，不重计原settled_io/
TranscriptIO，reader仍为Code领域适配。当前430源113344/系统1968源648081，
相对Goal−24411/+13287，距15K98344；其余1966源/13资源SHA同。显式probe205+
JSONL21行（4632 bytes）另计，不进默认PR gate。完整验证及限制见
[A106](key-designs/resume-history-task-custody-convergence.md)。


## A107：初始Worker五流封口与原锁循环合用

Coding214→89（−125）、原Publication180→344（+164），系统净+39。全部绑定/参数/
import/类型/格式计入；普通五锁环合一，其余完整封口是职责迁移，不是系统净精简。
当前430源113219/系统1968源648120，相对Goal−24536/+13326，距15K98219；其余1966源
和13资源SHA同。C54范围缩减净增14测试行，显式probe243+JSONL274行（1,564,224B）
另计。字节池273case/26去重字节值可无损重建旧预期，不进默认PR gate。详见
[KD004 A107](key-designs/worker-history-responsibility-convergence.md#a107初始-v1-封口复用原-historypublication)。


## A109：完整V2预检协调归原PackageProduct

Coding214→93（−121）、原Product history873→1013（+140），系统净+19。
一TypeVar、四局部cast、既有backup只读视图、签名/import/兼容转发全计；未新增
Protocol或manager。原leaf机制均已共享，本片只计完整跨owner读协调退出Code，
不宣称重复算法消除。两原测试挂点迁移净−1行，无新fixture、默认检查或gate。
当前430源113098/系统1968源648139，相对Goal−24657/+13345，距15K98098；其余1966源
及13资源SHA同。A108拒绝的六值类原型不计收益，生产增删0。详见[A109](key-designs/worker-history-responsibility-convergence.md#a109完整-v2-预检复用原-packageproduct-history-协调)。


## A110：构造后交接窗口审计，生产增删0

1968源及13资源SHA同A109，Coding113098/系统648139，累计−24657/+13345；距15K98098。
原实现两模式的失败回退与同Transcript重试已核实，未证实需新增清理机制，不计
生产精简收益。仅树外显式探针/观察和文档变更，无新默认gate；见[KD009 §25](key-designs/startup-session-assembly-convergence.md#25-a110构造后交接窗口的有界核实不新增清理机制)。


## A111：两个实际缓存发布程序去重

Code454→434（−20）、Transcript983→962（−21）、原Journal新私有实现38行；Harness
净+17、全系统净−3，非净删41。目录同步保原caller，无新manager。当前430源113078/
系统1969源648136，较Goal−24677/+13342，距15K98078；其余1966源/13资源SHA同。
显式probe244+JSONL35=279测试行（fixture14132B）另计，不进入默认PR gate；文档另计。
完整原观察来源、首失败/修正与三视角接受见[A111](key-designs/cache-publication-convergence.md)。


## A113：captured Product声明完整证据投影归原Session

Code747→618（−129）、原Session assembly1667→1824（+157），系统净+28；全部类型/
导入/3错误标量/纯工厂/薄外观计入。仅原_digest删除是现成算法复用；其它是一次
中性值投影职责迁移，非双算法去重/IO迁移，不是系统净精简。当前430源112949/
系统1969源648164，较Goal−24806/+13370，距15K97949；其余1967源/13资源SHA同。
显式probe318+JSONL32=350测试行（fixture54290B）单列，文档另计；无新默认gate。
A112同A51池复核只作不采用处置，生产/测试增删0、不重复计旧试装收益。见[A113](key-designs/product-selected-contribution-projection.md)。


## A114：既有Catalog清单协调，生产精简0

1969生产源及13资源字节同A113，Coding112949/系统648164（含GUI Rust/TS）。
仅协调已接受职责后的3项过时清单，原7过3失败→同模块10过；10节点/77断言不变，
精确可选例外只缩减旧gate，不增加覆盖/触发/必需消费者。测试净+10行，文档另计，
不计入生产收益；完整Goal保持partial，见[KD009 §27](key-designs/startup-session-assembly-convergence.md#27-a114协调三项既有catalog依赖清单)。


## A115：完整Windows临时root归原owner

Code−71/Core+91/系统+20；Coding112878/系统648184（含GUI Rust/TS），较Goal−24877/
+13390，距15K97878。3处原已共用1程序，不报3算法去重；仅短写直接复用原write_all，
其余为完整平台custody迁移。其余1967源/13资源SHA同；测试/文档另计。
原5消费者过，新5+165边界过，22native skip；117受控旧观察新/旧均过，非物理
Windows/资源普查，见[A115](key-designs/windows-cutover-temporary-custody-convergence.md)。完整Goal仍partial。


## A116：完整规划waiter/cache归Session，系统+21

Code−77/Core+98/系统+21；Coding112801/系统648205（含GUI），较Goal−24954/+13411，
距15K97801；其余1967源/13资源同。原两消费者已共用一个算法，不计两算法去重，
不把原Resource native任务机制或A106重算收益。固定源码221过/1原skip；测试/夹具
及文档成本另计，完整边界及原型拒绝史比较见[A116](key-designs/session-planning-slot-custody-convergence.md)。完整Goal仍partial。


## A117：完整Goal/Work冷读归原GoalStore集成

Code−83/Core+140/系统+57，Coding112718/系统648262（含GUI），较Goal−25037/+13468，
距15K97718；其余1967源/13资源同。原facts及Journal/Work/Transcript叶已共用，
不计新去重。五惰性数据/codec/实际构造绑定和typing全部计入，确为系统增量。
原9真实消费者与39旧观察保持，联合240全过；测试/文档另计，见[A117](key-designs/goal-work-source-custody-convergence.md)。
完整Goal仍partial，不把这次source读取等同Goal验收或完整执行路线闭环。

A117补跑check-ai为935过/2skip/7deselect，因同A101覆盖率89.87%/89.62%门槛失败；79份AI源SHA及覆盖计数不变，未加gate/降阈值，不称全门禁通过。

## A118：收据持久事务与同义扫描

Coding两源−45（−38/−7），原Worker history三源+50（+38/+20/−8），系统+5。
Coding430源112673行，系统1969源648267行（含GUI Rust/TS），较Goal−25082/+13473，
距15K97673。完整事务归位是迁移，三selector退出是重复消除，非系统净精简；
方法签名、绑定、typing/import及全部薄兼容都计入。其它1964源与13资源SHA不变。
C54只为确切可选selector成员缩小原限制，不新增required/check/assert/路线；
测试、旧观察与验证限制见[A118](key-designs/worker-history-responsibility-convergence.md#a118收据持久事务与同义扫描收敛)。

## A119：两项旧C50库存协调

生产净0，仍1969源648267行、Coding430源112673行；不重复计A93/A107/A118收益。
仅两个原consumer等式的左侧减精确可选path，guard核该path全部Worker-prefix的
resolved imports属于已审module/member上界；原RHS、扫描、74断言及9测试函数保持。
不存在新增required/check/route或旧pass变新fail；验证与限制见[A119](key-designs/worker-history-responsibility-convergence.md#a119协调两项c50旧消费者库存)。

## A120：Windows审批目录完整native custody

Code781→733（−48），既有Resources Windows IO828→887（+59），系统+11。
Coding430源112625行，系统1969源648278行（含GUI），较Goal−25130/+13484，距15K97625。
接口、导入、薄入口及docstring全部计入；原Resume及composition消费者本来共用同一程序，不报三算法去重。
其它1967生产源及13资源不变；测试/文档另计，验证限制见[A120](key-designs/windows-approval-root-custody-convergence.md)。

## A121：完整Windows live-stage重验证

Code600→498（−102），原PackageProduct Windows attempt739→850（+111），系统+9。
Coding430源112523行，系统1969源648287行（含GUI），较Goal−25232/+13493，距15K97523。
完整程序归位，不把原marker/root/stream leaf的既有共享或三个私alias退出报新算法去重。
另外1967生产源与13资源SHA不变；测试、gzip数据及文档另计，见[A121](key-designs/worker-history-responsibility-convergence.md#a121完整windows-live-stage验证归原packageproduct)。

## A122：Windows持久base完整读取与复读

Code315→257（−58），原PackageProduct Windows driver850→957（+107），系统+49。
Coding430源112465行，系统1969源648336行（含GUI），较Goal−25290/+13542，距15K97465。
纯codec/limits/lazycutover绑定、签名/导入全部计账；原ReceiptIO和names早已共享，不重计。
另外1967生产源及13资源SHA不变；测试/gzip与文档另计，见[A122](key-designs/worker-history-responsibility-convergence.md#a122完整windows持久base读取与复读归原packageproduct)。

## A123：完整无写入settings快照读取

Code359→246（−113），原Config.store52→210（+158），系统+45。
Coding430源112352行，系统1969源648381行（含GUI），较Goal−25403/+13587，距15K97352。
预算getter、label、类型/lazy导入、native adapter及strict hooks全部计入；使用既有
consume_file替换原EOF循环，无新manager/端口，普通load/save保持。非系统净去重。
另外1967生产源与13资源SHA不变；测试/压缩观察和文档另计，见[A123](key-designs/settings-snapshot-read-custody-convergence.md)。

## A124：退出七个未消费的旧转发

Code三个源89→75（−14）、379→364（−15）、882→848（−34），合计−63，Core0。
系统648318、Coding430源112289；较Goal−25466/+13524，距15K97289。无新生产/测试
源码或数据夹具；九个有动态消费者的薄壳保持，未以token单次出现判死码。
另外1966生产源与13资源SHA不变；三源剩余nonimport AST同。A123+A124合计Code−176/
系统−18；本批是真实删除旧绑定成本，未重复计算原已共享执行程序。见[A124](key-designs/worker-history-responsibility-convergence.md#a124七个已退出主路的私有薄壳)。

## A125：两平台expiry命名同域去重

两份原_tombstone_name整AST相同，共享既有backup_expiry_records，Plan/Confirmation/
SHA/canonical原在此；公开DTO、receipt与schema不变，领域命名仍计Coding归属。
六源−21/−22/+19/0/0/0=Code/系统−24，Core0，无新生产模块/测试/夹具。430 Code源
112265，1969系统源648294，较Goal−25490/+13500，距15K97265；其它1963源/13资源同。

初A四源漏Windows backup.snapshot真实lazy消费者，会ImportError，未装即拒；B将
两个snapshot与原Windows事务lazy引用直取records，POSIX expiry也同源。原导入owner
依赖退出，但Ruff重排两snapshot块内import，未保证原逐条导入序；Records原本仅
types/schema初始化，无IO。两backup模块冷入口原/新分别501/504模块逐项同，首次
snapshot初始化路线确变，不能把冷入口同等同调用期同。另一deletion域名称不同未合并。

原47与补14共59独立节点（重叠2），实际59同集合全通过；覆盖原过期/重试恢复及
snapshot状态；Windows观察使用POSIX效果和受控native端口，不构成原生Windows证明。Ruff/format/mypy6、依赖图和docs9通过，
AI未选中，无新gate/平台/断言。三视角设计/实际、A拒绝及六源SHA保在树外
`coding-convergence-continue/a125-expiry-name-dedup`。本批为真实同域算法去重，不替代
完整P1–P4；既有单项JSON错误文本失败和其它旧差距未随此批关闭。

## A126：完整model Work配置寿命归原集成

Code237→196（−41），原HarnessWork.planning68→139（+71），系统+30；纯profile、
继承导入、六个类型声明和必要排版全部计入，旧布局未全量格式化。真实四caller接入，
同一对象/原delegate与Session配置owner，没有第二套Task/overlay账本或Code IO回调。
430 Code源112224，1969系统源648324，较Goal−25531/+13530，距15K97224。
其它1967源/13资源同；测试272行/gzip1432B与文档另列。本片是完整职责归位而非
重复算法净删除；A125+A126合计Code−65/系统+6。验证、AI旧失败及边界见[A126](key-designs/planning-work-configuration-custody-convergence.md)。

## A127：托管Work共同观察/分发/结清

两个Code源214→159（−55）、751→713（−38），原AppHost集成433→551（+118），
系统+25；类型、同实例绑定、策略边界、导入及原题目/权限内容保留成本全部计入。
430 Code源112131，1969系统源648349，较Goal−25624/+13555，距15K97131。
其它1966源/13资源同；测试、gzip和文档另计。共享outcome/retirement并归位通用
Agent/Session↔AppService桥接，不将完整Code.activate报删或以Core目录减记专属政策。
冷模块closure普通Work927→940（+13）、集成345→346（+1），Resume986不变；
新增AppHost→Agent为TYPE_CHECKING边且已写入生成图。完整验证、初失败及门禁
精确减集证明见[A127](key-designs/hosted-work-custody-convergence.md)；本批AI未选中，旧覆盖率失败不因此关闭。

## A128：Method提交与同一run结清归原HarnessWork

Code203→124（−79），原HarnessWork Session928→1049（+121），系统+42。
保原构造13状态字段/Method准备/AppService控制与Outcome/step及Session尾段，完整
Task创建与shield/cancel、recording查证和同operation结清退出Code；单consumer职责
归位，不称算法去重或系统净缩减。纯结果factory/类型/适配成本已全部计入。
当前430 Code源112052、1969系统源648391，较Goal−25703/+13597，距15K97052。
其它1967源/13资源同；新增手动探针412行与gzip2683B、文档另计，无自动PR路由。
旧130与30观察+origin组合实际161过/2skip；手动31过、架构191过，三冷closure
逐项同，mypy3/Ruff/图通过。AI935过但旧coverage门槛失败，精确同A126的79源SHA/
逐行coverage，未改阈值。审计合计过期334行已按全量实测修复，不计精简收益。
验证、成本与三独立接受限界见[A128](key-designs/method-plan-custody-convergence.md)。完整Goal仍active/partial。

## A129与A130：拒绝高成本迁移，直接复用公开Codec入口

A129树外完整退休原型Code−877/Core+1815/系统+938未采用：53绑定/38转发及
native_revision==2漏校验，生产0。A130仅九个同义转发退出、原StageWire具名公开
classmethod与私别名，Code−36/Core+2/系统−34；无新生产模块/测试/夹具/门禁。
430 Code源112016、1969系统源648357，较Goal−25739/+13563，距15K97016。
其它1959源码/13资源逐SHA同；文档另计。原Decoder/物理IO不重复记收益。
验证及有界反射合同见[A130](key-designs/worker-history-responsibility-convergence.md#a130九个公开codec入口直接复用)，完整Goal仍active/partial。


## A131 两平台备份记录共用

Coding −16，Harness 0，系统 −16。备份记录是 Coding 产品数据合同，在原记录模块去重。
当前430份 Coding 源码112000行，1969份系统源码648341行。
较 Goal 起点分别为 −25755 和 +13547，距15K尚有97000行。
恢复绑定提取草稿的预估净增26行未计入。见[A131](key-designs/private-data-lifecycle-convergence.md#a131两平台备份记录共用)。


## A132 共用 fenced runtime 布局映射

原25处打开参数组装合为 Coding 布局的一个映射。Coding 新增43行、删除119行，
净减76行。Harness 和其他组件净变化0行。当前430份 Coding 源码111924行，
1969份系统源码648265行。较 Goal 起点分别为 −25831 和 +13471，距15K尚有96924行。
见[A132](coding-responsibility-convergence-progress.md#a132共用fenced-runtime布局映射)。


## A133 共用 GC 与 Desired 账本装配

Coding 新增18行、删除28行。Harness 新增26行、删除11行。系统净增5行。
具名绑定让两账本的关系由原装配组件表达，同时保留现有单写者扫描覆盖。
当前430份 Coding 源码111914行，1969份系统源码648270行。见[A133](coding-responsibility-convergence-progress.md#a133共用gc与desired账本装配)。


## A135 两平台共用 Worker 回执复核

Coding 两文件分别净增35行和净减45行，合计新增124行、删除134行。Harness 净0，
系统净减10行。当前430份 Coding 源码111904行，1969份系统源码648260行。
该复核含 Coding 领域授权政策，源码仍计入 Coding。见[A135](coding-responsibility-convergence-progress.md#a135两平台共用worker回执复核)。


## A136 共用 Worker 授权重放与代次检查

Coding 新增75行、删除84行。Harness 新增89行、删除74行，系统净增6行。
候选授权仍归 Coding，两种账本共用输入、重放与代次判断。当前430份 Coding 源码
111895行，1969份系统源码648266行。见[A136](coding-responsibility-convergence-progress.md#a136共用worker授权重放与代次检查)。


## A137 共用 Worker 日志读取与追加

Coding 新增4行、删除23行。Harness 新增76行、删除69行，系统净减12行。
生产源码当前430份 Coding 111876行、1969份系统648254行。受控探针新增9行，单独计量。
见[A137](coding-responsibility-convergence-progress.md#a137共用worker日志读取与追加)。


## A138 共用 Windows 退休根校验

Coding 新增42行、删除42行，原 Package Product 新增15行，全系统净增15行。
五份 Coding 直接 ACL/身份检查退出，由一个既有 stage-review 策略绑定接入原 Product。
测试挂点净增4行，另计。当前430份 Coding 源码111876行、1969份系统源码648269行。
见[A138](coding-responsibility-convergence-progress.md#a138统一windows退休根校验)。


## A139 共用 Windows 退休记录读取

Coding 新增104行、删除140行。原 Package Product 新增25行、删除3行。
系统净减14行。四条退休路径复用原收据 IO，解码及 attempt 绑定由同一 owner 执行。
测试挂点净增1行，另计。当前430份 Coding 源码111840行、1969份系统源码648255行。
见[A139](coding-responsibility-convergence-progress.md#a139共用windows退休记录读取)。


## A140 共用 Windows 退休冲突扫描

Coding 新增29行、删除79行。原 Package Product 新增8行。系统净减42行。
Package Product 共用借用根目录与枚举，Coding 共用同一套冲突规则。无测试或门禁文件改动。
当前430份 Coding 源码111790行、Harness 361928行、1969份系统源码648213行。
相对 Goal 起点分别净减25965行、净增33609行和净增13419行。见[A140](coding-responsibility-convergence-progress.md#a140共用windows退休冲突扫描)。


## A141 共用 Windows 退休记录与完成收据发布

Coding 新增120行、删除255行，含四个持久记录配置和原私有调用绑定。
原 Package Product 新增91行。系统净减44行。无测试或门禁文件改动。
当前430份 Coding 源码111655行、Harness 362019行、1969份系统源码648169行。
相对 Goal 起点分别净减26100行、净增33700行和净增13375行。见[A141](coding-responsibility-convergence-progress.md#a141共用windows退休记录与完成收据发布)。


## A142 共用 Windows 根删除意图

Coding 新增23行、删除30行。原 Package Product 新增14行。系统净增7行。
净增来自保留各入口的路径、读写和错误绑定，原三份缺失判定、写入和回读程序由同一
记录组件执行。两处既有测试挂点更新，测试净0行。当前430份 Coding 源码111648行、
Harness 362033行、1969份系统源码648176行。相对 Goal 起点分别净减26107行、
净增33714行和净增13382行。见[A142](coding-responsibility-convergence-progress.md#a142共用windows根删除意图)。


## A143 共用 Windows Worker 历史身份校验

Coding 新增40行、删除73行。原 Worker History 新增43行、删除3行。系统净增7行。
20处重复判断改用三个共享校验。依赖检查仅放行指定路径与函数，测试代码净增66行，
单独计量。当前430份 Coding 源码111615行、Harness 362073行、1969份系统源码648183行。
相对 Goal 起点分别净减26140行、净增33754行和净增13389行。见[A143](coding-responsibility-convergence-progress.md#a143共用windows-worker历史身份校验)。


## A144 共用 Windows Worker 离线审阅作用域

Coding 新增119行、删除134行。原 Package Product 新增19行。系统净增4行。
五个入口共用静止锁和 GC 读锁，预留和已结算未启动共用证据读取及候选验证。
当前430份 Coding 源码111600行、Harness 362092行、1969份系统源码648187行。
相对 Goal 起点分别净减26155行、净增33773行和净增13393行。见[A144](coding-responsibility-convergence-progress.md#a144共用windows-worker离线审阅作用域)。


## A145 共用普通 Worker 能力绑定与准入投影

Coding 新增49行、删除90行。原 Worker Capability 查询新增41行、删除7行。系统净减7行。
三个绑定构造及三个准入构造分别共用一份投影。两平台的 Resume 配对归原 Coding 绑定。
当前430份 Coding 源码111559行、Harness 362126行、1969份系统源码648180行。
相对 Goal 起点分别净减26196行、净增33807行和净增13386行。见[A145](coding-responsibility-convergence-progress.md#a145共用普通worker能力绑定与准入投影)。


## A146 共用 Worker Provider 签发与选择

Coding 新增18行、删除63行。原 Capability 与 Session 层新增63行、删除6行。
系统净增12行。两条 Provider 选择流程共用 Session 装配，续期复用同一签发程序。
当前430份 Coding 源码111514行、Harness 362183行、1969份系统源码648192行。
相对 Goal 起点分别净减26241行、净增33864行和净增13398行。见[A146](coding-responsibility-convergence-progress.md#a146共用worker-provider签发与选择)。

## 当前主线总成本

在 `508bee95c` 复算四个生产根。范围沿用
[执行记录](coding-responsibility-convergence-progress.md)中的固定规则。
`src/loushang` 计入 py、c、css、html、js，`gui/src` 计入 css、ts、tsx，
`gui/src-tauri/src` 计入 rs，`gui/contracts/generated` 计入 rs 与 ts。
使用 Git 提交树的物理行，包括没有末尾换行的最后一行。
同一计数规则在 A81 `5b6e702d5` 复现 1,967 个文件、647,780 行。

| 生产区域 | 固定 Git 基线 `5d88cb405` | 主线 `508bee95c` | 变化 |
| --- | ---: | ---: | ---: |
| `src/loushang` | 659,638 | 664,517 | +4,879 |
| `gui/src` | 11,348 | 11,553 | +205 |
| `gui/src-tauri/src` | 3,062 | 3,305 | +243 |
| `gui/contracts/generated` | 1,160 | 1,160 | 0 |
| 四根合计 | 675,208 | 680,535 | **+5,327** |

主线四根源码共 2,000 个文件，较原始实物基线的 634,794 行增加 45,741 行。
原始实物基线包含未提交源码，改用当时 Git 主线会得到 634,820 行，差 26 行。
固定 Git 基线后的 5,327 行是两提交树的总差，包含同期其他产品改动。
其中 Coding 目录减 46,692 行，Harness 增 37,692 行，AppHost 增 6,911 行，
HarnessWork 增 5,328 行，HarnessTUI 增 1,987 行。Coding 当前归属 12,213 行，
其中目录外 673 行已包含在四根各自的源码中。归属扣账不改变系统物理总量。

[#1007](https://github.com/zhnt/loushang/pull/1007) 将启动、Worker 准备和
Package 操作接入既有 Harness 所有者。相对合并前主线 `b8c47cd35`，
Coding 减 21 行，Harness 减 26 行，四生产根净减 47 行。
[正式 GitHub 检查](https://github.com/zhnt/loushang/actions/runs/49032598755)
已通过。Windows 定向测试 39 项通过、10 项跳过，三平台 Resume 共 8 项通过。
完整 Windows 原生 Worker 验收仍待完成。
