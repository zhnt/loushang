# 11C3 · Session 运行期与恢复验证

- Authority: descriptive — local verification
- Design status: not-applicable
- Implementation status: local
- Owner: Harness Session

[已接受设计](lifecycle-design.md) · [三视角独立评审](lifecycle-review.md) · [当前职责](current-owner-map.md#session-assembly-shape)

## 依赖方向

2026-12-30，Linux。用 [11C1 的仓库分析命令](assembly-verification.md#依赖方向)对照 0f83d190e 和 699bb4b58。两次输出均完整。模块之间按有向对去重，不计惰性导出声明。运行时包括函数内延迟导入。

| Harness 指标 | 11C2 | 11C3 |
| --- | ---: | ---: |
| 模块数 | 1256 | 1259 |
| 直接导入边 / 直接循环组 | 6049 / 0 | 6052 / 0 |
| 运行时边 / 跨一级边 / 一级循环组 | 6309 / 227 / 0 | 6310 / 227 / 0 |
| 运行时多模块循环组 / 涉及模块 | 18 / 81 | 16 / 73 |
| 运行时不同模块间互达有序对 | 598 | 566 |
| 加入类型边后循环组 / 涉及模块 / 互达有序对 | 25 / 124 / 1400 | 24 / 122 / 1398 |

移除六条运行时边，新增七条。四条回引分别来自运行适配、图生命周期、注册检查、Coding 连续性。另两条是随布局迁移的审批文件名和私有目录依赖。原六模块和双模块循环均消失，Session 未参与其余运行时循环。运行时及另计类型两种口径均无新增互达对。原会话、具体恢复子类与发布输入仍有类型引用。_startup 在两种口径下均无法到达 bootstrap_construction。静态图不覆盖所有动态加载。

## 身份与行为

- 用 AST 比较十个迁移定义，包含三个只读 Protocol、两个准入函数、冻结输入、布局和泛型、退役错误及注册身份函数，定义均未变化。新注册投影在归一化接收者名称后与原会话方法体一致。
- 工作树外三个本地探针通过。检查旧路径同对象、布局继承与槽顺序、检查对象创建前后的两种读取、相同身份覆盖和原序、disposed 过滤、代际冲突、历史五项逐项失配、首输入非法状态和缺失祖先拒绝。
- 每个入口使用新解释器观察 sys.modules。agent_product_runtime 未加载 Session 恢复编排，单独导入 _resume.admission 未加载原会话或运行适配。图生命周期和检查组件均未加载原会话。单独导入布局未加载安装绑定。Coding 连续性生命周期原来连带加载安装绑定，当前只需共享布局。

## 持久会话与重复工作

- 在同一隔离工作区用三个独立进程运行 Coding CLI 的 runtime builder。11C2 创建会话并写入第一条用户消息，11C3 按原路径切入，核对上下文并追加第二条，11C2 再次打开原文件。三个阶段分别看到空、第一条、两条按序消息，均通过原 read 工具读到工程文件，关闭时释放运行期。两种可选编程能力均禁用，监视模块加载并拦截进程启动，均未触发。
- 复用 [11C2 的计数样本](startup-verification.md)，同一脚本、独立进程、私有持久目录。新建、关闭、重开，分别两次列工具与读取。按阶段、模块和函数统计的 178 组调用及按阶段、入口、调用方和归一化路径统计的 31 组目录扫描与基线逐项一致。创建时 _parse_requirements 三次、_verify_and_index 一次，重开与后续读取两者均为零。compose_resource_catalog 在创建、重开各四次，同代重复读取增加零次。这是该样本的操作计数，无法外推全部部署或耗时。

## 本地检查与限制

仓库内非联网用例去重后 245 项通过，工作树外探针另计七项。使用托管 pytest 入口与独立运行目录。

- Session 的 test_agent_product_contract、test_resource_refresh，Harness 的 test_resume_effects、test_resume_writer_capabilities 及 Coding 的 test_resume_continuation、test_runtime_resume_first_input、test_runtime_resume_continuation、test_resume_session_shutdown、test_continuity_bootstrap、test_resume_runtime_preparation、test_resume_runtime_publication 共 232 项通过。覆盖提交结果未知时只有一条输入、准入失效、取消、清理重试、退役失败、旧工作区目录权限及绑定重试。会话契约出现 36 条 allowed_tool_names=None 拒绝全部工具的 RuntimeWarning，保留原选择语义。
- 架构检查初跑六项中五项通过。RCP5.4 在原 bootstrap_construction 查找 11C2 已迁走的 construct_session，触发 IndexError。核对基线后，c2efb77bb 仅将启动段定位到 _startup/workspace，原移交位置及全部顺序断言保留。完整 test_resource_catalog_rcp5_contract 八项通过，合计十三项。
- 变更 Python 文件 Ruff、十个实现模块 mypy（--follow-imports=silent）、全项目包依赖图及轻量文档检查通过。无新增工作流、检查条件或测试路由。验证限本地聚焦场景，未执行完整 PR 计划、其他平台、真实服务或远端 CI。回退按[设计](lifecycle-design.md#验收与回退)进行。
