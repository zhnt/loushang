# 11G · 产品与专业适配器本地验证

- Authority: descriptive — local verification
- Design status: not-applicable
- Implementation status: local
- Owner: Coding Hosted 与 AppHost Session commands

Linux，2026-12-31。基线为 11F `b6d1951dd`，实现 `3a89d774e`。见[设计](product-adapters-design.md)与[两轮三视角评审和接受](product-adapters-review.md)。使用独立工作树、受管测试入口、非 live 选择器和隔离目录。未修改门禁、工具选择、协议版本、恢复记录或应用权限。

## 用户入口

基线 wheel 的 Embedded 打开 /plugins 得到部分预览，包含 coding.base、标准提示和 Skill。lmux new -s dev 后 /new cwd Work 再输入 /plugins，显示 command unavailable。两边 /lsp 都能报告当前服务状态。对照安装使用相同本机依赖和独立 HOME，均不提供外部凭据。

候选 Embedded 保留部分预览和 /lsp。候选 lmux 首次启动在创建阶段返回 local_operation_failed，超时退出，核对未遗留专属进程。降低同时运行的检查数后原参数单独复跑通过。实际终端在首轮前显示 coding.base 版本 1、partial、Skill 未捕获、三项专业工具均未活动和 lspSessionEnabled 为真。/lsp 的 ready_count 与 failed_count 均为 0，分离后成功停止该隔离实例。

GUI 用本地组件夹具验证命令面板按当前目录发空参读请求，显示 coding.base，拒绝带参项且不显示提交确认。静态核对 ComposerCommands、SessionControls、SessionCommandView 和 Rust SessionOperation::Command 的原通路。原 SessionControls 15 项中 14 项首跑通过，工具页用例在并发负载下两次超过 5 秒。其他回归结束后，按原 5000 毫秒超时单独复跑通过，测试耗时 2.68 秒。未启动桌面窗口或在线模型。

## 事实来源和限制

默认 Managed 测试会话在准备前持有 coding.base 版本 1，按需项使覆盖为 partial。Skill 捕获为 unknown。脚本模型完成首轮后，唯一有效 Skill 为 standard，modelInvocable 为 false。工作区安装和启用均报告 unknown，须在本地核对。会话工具是否可见、活动与调用许可分别处理。目录不加载正文，标识和版本仅输出有界安全子集，省略项明示。

Hosted 新会话由 CodingHostedSessionCatalogV1 固定 coding-standard。该组合含 base 与 LSP，未选择 Arch。测试最初预期 arch=always 能激活 Arch，失败后以 11F 相同设置复验。两版均仅持有 coding.base 与 coding.lsp.default，LSP 在准备后公开两个工具，Arch 未出现。没有把 CLI 的组合推断移入 Hosted。可选择 coding-architecture 的入口单独验证。

## 验证矩阵

- 显式运行 tests/coding/probe_hosted_plugins.py，8 项通过。五组 Managed 项目设置覆盖均关闭、分别 always、共同 always 和 LSP on_demand。每组核对冷、热、重复读取、别名与同名换主、身份不一致、参数与提交拒绝、历史目录、重连和旧附件拒绝。always 的 LSP 状态由假变真，按需休眠时为真且工具未活动。另验边界、非法项、未知与空列表，及两种 CLI 组合。
- 专业适配器 58 项通过。Arch activation 与 cache、LSP plugin bootstrap、fake launcher、Harness launcher 和两个默认 LSP 引导用例覆盖单独和组合、工具白名单、缓存复用与变更、启动失败回滚、按需激活、撤销、边界拒绝、停止与重试。CLI 会话通过真实 inspect_import_graph 连读两次均为 2 节点，新增模块后为 3，摘要稳定，关闭后装配已释放。LSP 使用替身和 Harness 启动的本地测试服务进程，没有调用外部语言服务。
- 生命周期 66 项通过。test_plugin_lifecycle 的禁用保留、Arch 管理变更、共同租约、按需 LSP 和禁用或移除用例覆盖旧会话固定选择、新会话重建和释放。test_resource_catalog_shadow 覆盖禁用 Skill、成功发布下一代、预检拒绝和发布失败保留原代。test_catalog_joint_generation_rcp4 验证读者排空与回滚。test_catalog_mount_rcp4、test_owner_components、extensions/test_generation 单独验证退休失败时原所有者保留清理责任和重试。没有将回收失败视作发布回滚。
- 命令与兼容 60 项通过。probe_harness_consumers、probe_plugin_selection、test_hosted_session_commands、test_workspace_storage_compatibility、G11 和 RCP5 合同覆盖 11F 观察、审批和拒绝、重连、浏览器和工作区相容。另以独立副本在 11F 创建并写入会话，11G 重开同一路径核对并追加，11F 再次重开读回两条记录。三次均能读取原项目文件，禁用的专业实现未加载，未启动无关进程。

## 查询成本

对同一默认 Managed 夹具分别执行目录查询和一次 command_read。11F 的读请求被拒绝，11G 成功。每阶段先计首组，再计 20 组，另跟踪 3 组。单核机器同时运行交付检查，各轮争用不同，耗时为观察值。

| 版本 | 准备前首组 / 后 20 组中位数 ms | 准备后首组 / 后 20 组中位数 ms |
| --- | --- | --- |
| 11F | 10.95 / 1.75 | 6.63 / 4.15 |
| 11G | 6.31 / 5.54 | 10.56 / 10.42 |

两版每组各构造 4 次既有 CommandCatalog、2 次 frontmatter 解析，分别对应两个独立请求。没有增加插件解析、资源目录重建、索引构建、目录枚举或进程启动。11G 每次读取调用一次 ProductSessionSelection.manifests，只组合现有引用。两阶段文件描述符读前读后均为 36，活动工具分别保持 8 和 15。直接跟踪投影确认每次使用一次状态端口及每个保留名一次定义查询，未调用休眠描述、正文加载或模型准备。

11G 进程内分项各 100 次，单位为线程 CPU 微秒。表中列中位数和第 95 百分位。仅反映此样本，Skill 候选与服务数量增长仍会增加内存遍历量，输出上限不限制原端口遍历。

| 阶段 | 固定版本 | Skill 状态 | LSP 状态 | 完整投影 |
| --- | --- | --- | --- | --- |
| 准备前 | 14.37 / 26.06 | 无捕获 | 3.81 / 8.35 | 93.47 / 191.85 |
| 准备后 | 14.36 / 25.97 | 3.60 / 5.02 | 4.22 / 12.52 | 89.17 / 157.97 |

## 静态核对

Ruff、4 个源文件的仓库口径 mypy 和当前包依赖图检查通过。另做沿导入展开的 mypy，11F 与 11G 在 harnesswork/integrations/agent_session.py 的序列化回调和 coding/composition/runtime_admission.py 的计划类型推断上各有相同的两条诊断。保留原门禁与范围。
