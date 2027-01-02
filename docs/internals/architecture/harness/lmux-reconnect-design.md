# 11H3 · lmux 重连与结果核对 D2

- Authority: normative — local component design
- Design status: accepted · [独立评审](lmux-reconnect-review.md)
- Implementation status: [verified locally](lmux-reconnect-verification.md)
- Owner: HarnessTUI Mux。协作方为 AppService、AppServer 和 Coding。
- 基线 `58ec5a71f42c42f0fe27af4eddc087483efd0541`。[整体规划](hosted-execution-overview-r2.md) · [执行方](hosted-execution-lifetime-verification.md) · [ARD-006](../decisions/accepted/ARD-006-hosted-resume-readiness-and-admission.md) · [命令](../hosted-session-commands.md)。不改变 G16 单控制方及 V1 合同。

## 实测与目标

本机安装版用固定离线模型把终态挡在首段输出之后。第一个终端退出，另一个目录的全新 lmux 进程连接同一 Mux，看到正在运行。放行后界面同时显示 idle 和旧的 running 提示。第三次连接看得到完整的最终回复。原因是启动时从任意窗口写入全局常驻提示。另在源码发现刷新把原窗口的提交方式覆盖到新快照，按提交编号查找命令时没有先显示在途状态，且读取等待过程中可能在视图切换后多读一次。

本轮让用户能分别回答“此窗口仍在工作吗”和“指定提交的结果是什么”。同一服务内的重连沿用原身份与权限。应用状态、命令结果、工具效果与 Goal 验收仍各有来源。

## 组件与决定

1. **状态投影**。[reducer](../../../../src/loushang/harnesstui/mux/reducer.py) 从原子附件构造每个窗口。只在该快照的运行回合未结束时保留缺少早期输出的提示。新的开始、完成、中断或新快照重算。屏幕按当前窗口和状态派生提示，保持原运行提示文字兼容，审批、错误、缺口和具体操作反馈优先。闲置、其他标签和后续回合不能继承提示。无新查询或全局状态。
2. **重新授权**。事件缺口、旧附件、成员不符走原 snapshot_required 和显式 /refresh。替换附件只保留同 Mux、成员和完整会话身份的本地编辑与导航，新游标、运行、交互和提交模式以新快照为准。编辑器缓存也按同一身份匹配。Shell 与直接 controller 两条路径均拒绝相同身份和文本的未决提交降级重发。换实例不重试旧凭据。没有执行能力时按原规则拒绝。保留普通 LEGACY 的 start_turn、现有草稿清理和不主动重发原则。
3. **查询依据**。普通 LEGACY 没有稳定提交标识，仅展示会话运行状态和有界历史，不把最近一条消息认作指定结果。对原本就用 EXECUTION 提交的输入，在窗口呈现原有随机 submission ID，只有支持命令查找时提示 /command-result ID。复用 Session 命令已有凭据，不改变命令参数。该回执独立于重试表，入队后保留至本窗口下一次 start 或换附件，确认后也可抄录。进程退出不写本地状态；查不到时明确无法确认。已有无参数导航回查保留，缺少编号及导航凭据时提示需要编号，不猜测最近一次。
4. **读取与交付**。[命令界面](../../../../src/loushang/harnesstui/mux/_session_commands.py) 通过原 SessionCommandClientV1 执行 FIND，在途先显示已知状态，再沿原等待通过 GET 和 command_result 核对。每个执行记录校验当前服务实例、完整会话身份、submission，已知 execution 在 FIND 与 GET 都固定原编号。无身份字段的结果正文绑定同一 control、实例与已校验 execution，返回后再检查视图与实例。切窗、换代、关闭、缺口或其他目标失效后不继续轮询或交付旧结果。只有匹配的终态能清除对应等待记录。只读核对不提交、重试、触发模型准备或重建索引。手输旧格式裸 ID 的查询只在当前实例与会话内有效，不能证明与另一实例间的关联。无记录不代表没有执行，查找失败不自动回落。保留既有命令明确未命中后用户显式重试的合同。
5. **导航交付**。只读保证覆盖自动重连投影及 FIND、GET 和结果读取。普通结果展示不打开成员。按[原导航规则](../hosted-session-commands.md#pr-1136-recovery-rules)，原命令以及用户显式 /command-result 编号或无参恢复上次 tree 都可在读取之后交付既有导航。仅此交付允许按原授权 open_member 打开已创建副本并重挂，不能再创建副本。沿用来源身份、视图、分页校验、编辑器空白与版本保护。无参数仅使用同一实例、同一完整来源的导航凭据。
6. **事件所有权**。沿用 [controller](../../../../src/loushang/harnesstui/mux/controller.py) 的 read_events 单一路径。执行快照会[消费已覆盖的旧队列事件](../../../../src/loushang/appservice/execution_service.py)，不能并行借它猜测请求。无需第二订阅、自动扫描历史、存储、协议或额外管理权限。跨实例输入提交证明与崩溃续跑不在本轮承诺内。

## 验证与回退

- 重建 Linux wheel，在私有目录用现有固定模型夹具、真实 PTY 和已安装入口验证退出、异目录重连、运行到完成以及已完成后再连。记录实例、成员、扮演模型的生产者次数与最终正文。夹具父进程替换请求构造函数后，子进程启动材料的惰性导入递归回到替身。只为固定测试装配在替换前绑定原构造函数，不向产品增加注入点。使用实际服务根的私有观察目录和已准入的 cwd。
- 显式离线 probe 核对多窗口、完整身份、游标缺口、旧控制代、切换提交方式、编号缺失、查到在途与终态、实例和回执不匹配、换窗后迟到。验证普通查询零打开、零提交，显式导航按原标识打开既有副本。复跑既有 Hosted Mux、命令、AppService 与架构检查。暂不改变旧工作区格式、默认收集和门禁。
- 回退客户端和夹具即可。服务继续持有在途任务，新旧端均沿既有协议重新连接。自动恢复显示不写入、不继承审批、不重放请求。
