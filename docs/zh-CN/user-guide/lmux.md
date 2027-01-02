# Linux lmux 预览

[English](../../en/user-guide/lmux.md) | 中文

`lmux` 目前是 Linux 本地受管 profile 的预览入口（M0–M4 已于 2026-09-22
在限定范围内完成验收，见 [lmux M0 合同 §97](../../internals/architecture/apphost/lmux-contract-m0.md)）。
可用 `lmux --help` 确认安装版本提供的命令；旧安装可能尚无本文中的入口。
当前自动后台仅支持 Linux，不提供跨机器连接、systemd/linger 原生服务控制
或通过 GUI 直接打开任意命名 Mux。已授权的显式移交见下文。性能回归门禁仅按已接受的 25% 稳定性 / 30% 回归判据核验，不构成
性能提升声明；完整 Harnesstui 能力对齐和更广泛的部署场景仍属后续范围。

重连时界面只呈现有界的近期历史尾窗，不会一次加载全部历史；未显示的早期
内容并未删除，持久化 Session 历史仍按原存储策略保留。

## 创建与重连

在要执行工作的目录运行：

```bash
lmux new -s dev
```

命令启动或复用工作区服务，打开名为 `dev` 的空 Mux。**直接输入 `hi` 并回车**，终端会在已注册的工作区按标准组合创建首个会话并发送消息。指定 `--workspace` 时使用该目录。裸 `lmux` 新建 `main` 时也支持直接输入。仅打开界面或查看帮助不会调用模型。

也可以先输入 `/new cwd 工作会话` 指定标题，或用 `/resume` 选择已有会话。输入 `/help` 查看操作。希望手动创建首个会话时使用 `lmux new -s dev --empty`。重连空 Mux 时请先用 `/new cwd` 或 `/resume`，终端不会用重连目录自动建会话。

首次创建时请等待标签页出现。若结果不明，用 `/refresh` 或重新连接核实会话和历史，避免重复发送。首条消息不会自动重放。

新建时可用 `/new-with cwd coding-architecture 工作会话` 选择组合。
作用域也可用 `user_home`。原有 `/new` 仍使用标准组合，标题语法不变。
GUI 可在新会话草稿的“产品组合”中选择，发送首条消息时生效。

| 组合 | 请求的能力 |
| --- | --- |
| `coding-minimal` | 精简，适合问答。不请求编程工具包、代码导航和依赖分析 |
| `coding-standard` | 标准，适合日常编程。请求编程工具包和按需代码导航（LSP） |
| `coding-architecture` | 架构，在标准组合上增加模块依赖分析（Arch） |

选择不会安装、启用或立即启动插件。实际工具仍受工作区设置、策略和审批限制。
已创建的会话不能改选。历史组合已失效或定义有变化时可查看历史，请新建会话继续。
旧服务不支持显式选择，请升级后重试。回退旧版时请只查看非标准组合的历史，
旧版本可能按标准组合继续。Embedded 命令行保留 `--composition-set` 和原有设置推断。

输入 `/detach` 只离开客户端，不停止服务。重新 SSH 登录同一台机器后，
在任意目录运行：

```bash
lmux attach -t dev
```

Mux 名是当前机器和用户命名空间内的全局名字，不需要 `server:mux` 前缀。
同工作区的多个 Mux 共用服务，一个 Mux 可有多个 Session Tab。已有控制器
时不会抢占；断连权限释放前可能返回 busy。`attach` 不隐式重启离线服务，
需要重启时显式运行 `lmux start -t dev`；只有确认前代已干净停止，才允许
启动新实例。异常退出或清理证据不足时会拒绝，`start` 不绕过这些检查。

后台服务不依赖原 SSH 终端，已接纳任务按服务寿命继续执行；这不意味着
机器重启、进程崩溃或主机策略清理用户进程后仍能保住执行中的任务。
允许的服务重启恢复持久 Mux/Session 状态，不自动重放丢失回执的请求。

重连后先选回原会话。若接入时任务还在运行，快照可能缺少早期的流式输出。
回合结束后，运行提示会消失。若看到 `snapshot_required`，终端已失步，回车不会发送新消息。
需要核对原提交时，先按 F1 记下可用的提交编号，再按 Esc 返回输入框。
按 **F5** 获取最新状态，同一窗口和会话会保留草稿。输入框为空时也可输入 `/refresh`。
刷新不会自动重发。先检查历史和实际执行结果，确认问题未送达后再发送。

若提交时显示了 `/command-result <提交编号>`，请在离开前记下编号。
重连同一服务实例和会话后输入这条命令，可查看执行状态和可用的命令结果。
采用稳定提交编号的对话也可在当前窗口按 F1 查看编号，刷新或退出后不保留。
普通对话可能没有编号，此时只能核对会话历史和实际效果。查不到结果也可能已经执行，
请先核实再决定是否重试。无参数的 `/command-result` 仅回查本终端记住的上次历史导航。
显式恢复导航可能打开已创建的副本。

裸 `lmux` 在无 Mux 名称登记时于 cwd 创建默认 `main`，无目标
`lmux attach` 此时报告 not_found。整个命名空间恰有一条 Mux 登记，且
该条属于 Coding、已提交、未请求停止或干净停止时，两条命令直接尝试
认证连接；多个候选使用有界只读探测，按服务认证、逐个读取精确 Mux ID，
不 attach 或申请控制权。仅一项确认存在、无未知候选且集合未变化时自动
选择，否则显示冻结快照的选择器：`n` 下一页、`r` 首页、`f` 显式刷新并
重新探测；翻页不追加探测。探测连接先关闭，最终连接再次认证并核对实例
和 Mux ID。登记状态不保证在线，最终连接失败
不会自动重启或改选；pending 名称登记也不会被当作空列表。
进入终端的命令要求 stdin/stdout 都是 TTY，不支持把 prompt 管道送给 `lmux`。

### 恢复中断的创建

新建 Mux 在预留名称前显示只读查询命令，包含本次的 `serviceId` 和 `operationId`。需要原始 JSON 计划时使用 `lmux new -s dev --json` 或 `lmux --json`。默认模式发生可报告的创建错误时也会输出 `planned_creation`。计划不代表创建成功。请按原标识查询，可用 `lmux ls` 核对登记的 `creationOperationId`，不能仅凭同名 Mux 判断。

```bash
lmux create-status --server SERVICE_ID --operation OPERATION_ID
lmux create --server SERVICE_ID --operation OPERATION_ID --continue --yes
```

请替换为原始精确 ID；这里不接受服务别名。`create-status` 和不带
`--continue` 的 `create` 只读取持久事实，不连接、不启动、不签发许可，也不重发创建。
`unknown`（退出码 1）不等于原请求未生效；`created` 只是历史回执，不证明 Mux
仍打开或服务在线。

显式 `--continue` 确认原名称、工作区和操作，可启动或复用同一服务，最多发送一次
同 ID 的幂等创建 RPC，不换新操作、不删除预留、不自动进入终端。非 TTY 继续须
加 `--yes`。已有回执时无需 RPC；否则继续成功后可用 `lmux attach -t NAME` 重连。
原有干净停止和恢复检查仍生效：前代许可缺少充分持久创建历史时拒绝继续，不猜测
可以重放；已关闭释放的操作不能重新占用复用名称。再次 `new -s NAME` 仍是冲突，
不是恢复动作。

## 查看工具进展和处理提问

工具开始处理、返回结果、出错或被替代时，终端会显示简短提示。每轮最多显示 16 条，超过时提示省略。提示在重连后不会补发。看到工具返回结果后，仍要根据实际文件和检查结果确认任务是否完成。

- **工具审批**。按 `F2` 或输入 `/question` 查看当前请求。用 `PageDown` 读完详情，按 `Esc` 返回后输入 `/approve`。也可用 `/deny` 拒绝。多个请求按到达顺序展示，每项单独决定。如果编辑命令时请求已经变化，请清空旧命令，核对新请求。
- **模型提问**。等当前回合结束，再输入 `/choice`，或按 `Ctrl+B` 后按 `q`。查看问题和选项后按 `Esc`，在输入框里用普通消息回答，例如“我选 b，先保留旧接口”。查看选项不会发送消息或批准工具。
- **中断**。使用 `/interrupt` 或 `Ctrl+C`，等待当前会话报告结果。若提示失步，先用 `F5` 或 `/refresh` 同步并核对历史，避免重复执行。

## 在当前会话处理 Goal

在已连接的 Coding lmux 中先选中会话。空窗口可输入 `/new cwd`。输入以下命令，每次看完详情按 Esc 返回。

```text
/goal status
/goal create 阅读 pyproject.toml 并总结项目入口
/goal step
/goal status
```

- 创建和运行是两步。冷会话显示 `not_ready` 时可试一次显式创建。若已有目标，先核对目标号。用 `/goal run` 连续运行，或按当前状态使用 `/goal pause`、`/goal resume`、`/goal cancel`。服务决定操作是否可用。
- 状态按需刷新。收到运行回执只表示服务已响应。记下命令号，断线后重新连接同一会话，用 `/goal status <命令号>` 核对。只保留最后一条命令，无法核对时不要盲目重发。创建没有命令号，先查看当前目标。`/goal recovery` 只读服务可提供的历史，不能恢复运行。
- 提示可复审后用 `/goal review`。读完整页，按 Esc，输入 `/goal accept <确认码>` 或 `/goal reject <确认码> <理由>`。切换窗口、重新连接或再次操作后请重新查看。文件清单截断时不能接受。
- 旧服务或产品策略可能不提供 Goal。命令不会转发给模型。以上操作针对交互式 Goal。

## 与桌面端配对

在 Linux 同一可信本机账户下，打开 GUI 主窗口的**设置 → Host → 配对会话活动**。
配对面板打开后可以继续操作原工作区。两端都已启动时，任选一个方向。

| 控制端 | 操作步骤 |
| --- | --- |
| lmux | 在 GUI 选择“观察另一客户端”，在已挂接的终端输入 `/activity share 配对码`。 |
| GUI | 在已挂接的终端输入 `/activity watch`，或另开终端执行 `lmux observe`。将显示的配对码填入 GUI 面板，选择“分享当前工作区”。 |

请在两分钟内从可信的目标窗口直接复制完整配对码。配对码用于定位临时端点，
不能当作密码使用，也不要通过会话正文发送。每端同时只参加一次配对。
在 lmux 输入 `/activity` 查看状态或等待中的配对码。输入 `/activity stop`、
在独立观察终端按 Ctrl+C，或在 GUI 中停止或关闭面板，均可结束配对。
控制端刷新、成员变化、工作区切换或断连也可能结束配对。再次分享需重新生成配对码。

观察端只显示会话序号和观察到的活动变化，不能据此判断任务成功或失败。
正文、工作区名称、输入和审批留在原控制端。当前支持常规本地桌面工作区，
不支持浏览器、隧道或特殊直连启动方式。

### 使用服务端活动观察

在启动控制端时显式选择 `lmux new -s dev --service-activity` 或
`lmux attach -t dev --service-activity`。分享桌面活动则需在启动 GUI 前为该进程设置
`LOUSHANG_SERVICE_ACTIVITY=1`。原控制连接不能中途启用此项，仍可使用上面的直连或接收观察。

1. 接收方在 GUI 选择“观察服务端活动”，或使用 `/activity service watch`、独立终端的 `lmux observe --service-activity`。
2. 分享方在两分钟内向 GUI 面板输入完整的 `S1-` 配对码，或执行 `/activity service share 配对码`。
3. 双方核对本机对端 PID 和只读范围。收到提示后，先由接收方确认，再由分享方确认。终端使用 `/activity confirm`。确认窗口共 55 秒。

只能看到服务端记录的会话数量和变化。每次最多 30 分钟。每端最多八份服务操作，至多一份接收。
用 `/activity` 查看编号，`/activity stop 2` 停止第二份，`/activity stop` 全停。
GUI 可逐份停止。断线时无法确认对端何时停止，请等服务回收过期授权后再配对。

### 在同一台 Linux 主机移交控制

移交会让另一进程获得当前 Mux 的会话内容、输入和新审批权限。只想看活动时请使用上面的只读观察。双方必须有权独立连接同一应用实例。普通观察、旧版连接和隧道均不能用于接管。

1. 发起端按上节启用服务模式。选择已有会话的 Mux，在终端执行 `/activity handoff`，或在桌面和独立前台 Web 的主机配对面板选择“移交控制”。Web 使用 `loushang-web --service-activity`，从私有终端取得一次性登录码。每次启动只供一个页面使用。
2. 接收端另开终端，用 `lmux status` 查到精确的 64 位服务 ID，执行 `lmux receive --server 服务ID`，根据提示输入两分钟内有效的 `T1-` 移交码。也可在已启用服务模式的桌面或前台 Web 面板输入移交码并选择“接收控制”。请直接从可信窗口复制，避免写入聊天、脚本、命令行参数或日志。
3. 双方核对 Mux 名和对方的本机进程号。先由接收端明确确认，终端输入 `yes`。再由发起端确认，终端执行 `/activity confirm`。两次确认共用 55 秒。最终确认前可停止操作。
4. 切换后原控制和观察均失效。未决定的审批将被拒绝。正在结算或结果未知的批准会阻止本次切换。已接收的工作不会重新提交。接收端使用新快照，不自动创建会话。终端接收要求已有可用的会话作用域。

如果结果未知，先核对接收端和服务的当前状态。不要重发输入或审批。封闭后的故障可能暂时没有控制者。清理完成后可从新的受权连接显式重新挂接。桌面与前台 Web 为防误接管会保留最多 16 个目标的保护记录，满额时拒绝新的移交。重新启动客户端并主动选择工作区或明确接收新的移交可重新进入。

## 提前启动服务

```bash
lmux server start --name build --workspace /absolute/path/to/project
lmux status
lmux status --server build
lmux logs --server build --limit 20
```

将示例路径替换为已有工作区。`server start` 不创建 Mux 或 Session，可在
非 TTY 中调用；`--name` 可省略。成功结果包含精确 `serviceId` 和 `instanceId`。
同别名、同工作区重复启动会复用；别名绑定其他工作区，或同服务使用第二个
别名时会报冲突，不自动改绑。服务别名和 Mux 名是两个独立名称空间。

显式限时诊断使用 `lmux server start --trace-for 60`，范围为 1–3600 秒。
期限从命令准备时计算，不从服务就绪时重新计算；仅本次新启实例能够应用，
复用服务不会替换或续期原 trace。内容限于有界耗时聚合和固定问题码，不含
提示词、回复、工具正文或凭据。

JSON 将服务 `service_ready` 与 `trace.status` 分开：`applied` 仅证明历史
配置成功，不保证持续写入；`expired` 表示该配置已到期；
`not_applied_reused_instance` 表示本次请求未配置被复用的实例；
`not_confirmed` 表示启动预算内未确认匹配事实；`observation_failed` 使用
独立安全 `errorCode` 报告观察失败，同时保留已认证的服务和实例结果。
`deadlineMs` 使用本机单调时钟，不是 Unix 时间。显式请求 trace 时，只有
`applied` 返回退出码 0，其余 trace 结果返回 1，即使服务已经就绪。
trace 失败不会停止已就绪服务。

`lmux ls` 列出 Mux 名称登记；`lmux status` 也能列出没有 Mux 的服务。
状态标注 `recorded_only` / `not_probed`，不是在线检测。日志读取只提供有界
生命周期尾部，不是完整历史，也不包含对话正文。诊断命令不会启动服务。

## 三种结束方式

| 操作 | 影响 |
| --- | --- |
| 界面 `/detach` | 只离开客户端，服务与会话继续存在 |
| `lmux close -t dev` | 确认后关闭该 Mux 及其活跃成员，保留 Session 历史 |
| `lmux stop --server build` | 确认后停止该服务，影响它承载的全部 Mux |

`lmux stop --all` 会先冻结本命名空间的目标并确认，不是停止机器上所有
Loushang 进程。非交互 close/stop 必须显式加 `--yes`；它不代表强杀或绕过
清理。无目标 stop 不会按 cwd 猜测。未完成关闭返回的 operation ID 和后续
命令应原样保留，不自行换 ID 重试。历史 close 对账命令仍要求精确 service ID。

## 默认目录与升级注意

- 管理状态及有界生命周期日志：默认 `~/.loushang/lmux/machines/<machine>/`，
  服务文件按精确 service ID 隔离；`lmux status --server build` 可查看实际路径。
- 认证连接与运行控制：平台 runtime 下的私有 `lmux` 命名空间。
  `LOUSHANG_RUNTIME_DIR` 可显式覆盖，不要把这里当作可随手清理的缓存。
- 持久准入见证：`$LOUSHANG_HOME/state/managed-deployments/` 中保留原部署
  身份与初始化记录（默认在 `~/.loushang/state/` 下），同样不是可清理缓存。
- 实例临时根：默认位于服务目录的 `tmp/<instance-id>`；显式
  `LOUSHANG_TMPDIR` 优先。当前这不等于所有工具输出都已受强制磁盘配额管理。
- Session：沿用原 Session 存储策略，默认 `$LOUSHANG_HOME/data/sessions`；
  `cwd` 和 `user_home` 是发现范围，不是迁移会话到 lmux 目录。

`LOUSHANG_HOME` 默认 `~/.loushang`。重连时须使用相同用户、机器及目录覆盖；
切换这些设置会选择不同命名空间，不能用于绕过旧实例的停止或清理。

当前开发版受管 Registry 格式为 **14**。旧预览格式会明确拒绝，当前没有
自动迁移命令。不要删除 registry、锁、runtime 或改版本号来“修复”此错误。
保留原状态，使用匹配旧格式的版本处理旧服务，并等待明确的升级方案。
这不影响旧 `loushang-mux` 显式参数入口；旧入口不会自动登记或接管为受管服务。

开发与验收状态见 [lmux 合同记录](../../internals/architecture/apphost/lmux-contract-m0.md)。

## 管理默认本地 AppHost

Linux 开发环境、便携版和 DEB/RPM 安装版共用同一套受管 AppHost。
请以工作空间所属用户执行以下命令。开发环境可在命令前加 `uv run`。

```sh
loushang-mux service start
loushang-mux service status --json
loushang-mux service logs
loushang-mux service restart --instance INSTANCE_ID
loushang-mux service stop
```

启动命令会复用已运行的实例。状态查询不会启动服务。GUI、Web 和 Hosted TUI
可连接该实例，关闭前端后 AppHost 继续运行。Linux 的日志命令显示受管服务的
生命周期事件。旧安装包自带 unit 的自动重启和 journal 日志随该 unit 退役。

升级旧 DEB/RPM 前，请让每个运行旧默认 AppHost 的用户在旧包仍安装时执行
`systemctl --user disable --now loushang-host.service`，确认服务已经停机。
升级后执行 `systemctl --user daemon-reload`，再保留原 `LOUSHANG_HOME`
使用以上命令。保留所有已有的持久数据目录。安装包在发现安装目录中的程序
仍在运行时会拦截替换和卸载。

如需自行用 systemd 托管独立的前台 `serve`，可参考
[外部 unit 示例](../../en/user-guide/systemd-host-unit.md)，客户端通过显式连接目录接入。
