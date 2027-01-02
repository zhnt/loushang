# 11I5 · 服务端活动观察的本地验证

- Authority: descriptive — implementation evidence
- Design status: accepted under [11I5](service-observation-design.md) · [评审](service-observation-detail-review.md)
- Implementation status: local · Linux 显式协商
- Owner: AppService、AppServer 与 AppHost

2027-01-02。11I4 基线 829829a95，设计接受 ad7dd3717，代码 120c8c96f。仅 Linux 本地 managed Mux 装配提供工厂，控制客户需主动选择 activity 才协商。普通 app、stop、隧道和旧直连不参与。GUI 和 lmux 的实际按钮、命令与双向互通待 11I6。

## 行为与回退

[应用装配](../../../../src/loushang/apphost/local.py)将应用所有者的绑定能力注入[本机入口](../../../../src/loushang/appserver/local.py)。[作用域](../../../../src/loushang/appservice/client_scope.py)只允许正确应用的原始控制连接选择挂接。[授权](../../../../src/loushang/appservice/observation/_lease.py)与[独立准入](../../../../src/loushang/appserver/observation/service.py)分离。客户端只读活动不会打开工作区或消费控制端邮箱。服务端确认撤销后仍须丢弃本地迟到结果。退出可主动停止各份分享并在下次启动不选新模式。

[离线探针](../../../../tests/appserver/probe_service_activity.py) 14 项通过。覆盖普通 scope 无签发入口、错误 scope 或 PID、独立子进程不读取控制记录、控制端单独撤权、重复兑换、换代、租期、未完成确认的断线、管理与观察回执丢失、限速等待时撤权、混合授权上限、七席满载停机与清理欠账。真实子进程使用父进程管道传递一次介绍和挑战，未模拟桌面点击。11I1 与 11I2 仍保留独立探针。Ruff、仓库参数 --follow-imports=silent 下的 169 个源文件和依赖图生成校验通过。额外跟随所有导入的 mypy 在未改的 harnesswork/integrations/agent_session.py:97 报已有类型不兼容，见[前序基线](../coding/local-client-pairing-verification.md)。

## 本机成本

原生 Linux 同机实测，五次连接启动中位数。初版显式模式 43.858 ms，原控制模式 2.433 ms。只在显式模式的服务端启用 TCP_NODELAY 后，同轮 2.785 ms 与 2.744 ms。开启 Python 内存追踪时分别发 40 次 list_muxes，空闲中位数 3.497 ms，八份观察同时各拉取一次时 3.537 ms。八对连接新增约 167396 字节 Python 追踪内存，未计内核缓冲区。不同机器负载下波动明显，结果只作本机样本，不设 PR 阈值。未拉取时无游标投影，八份拉取只投影八次，原挂接仍为一份。

按包运行 scripts/arch/analyze_import_graph.py 的 module、all、edges，按内部有向模块对去重。表中度数为各自顶层包内部、跨所列边界的不同相邻模块数。行数包含注释和空行。

| 范围 | 行数变化 | 入度变化 | 出度变化 |
| --- | --- | --- | --- |
| appserver.observation | 309 → 763 | 0 → 2 | 2 → 2 |
| appserver.local | 561 → 530 | 0 → 0 | 12 → 11 |
| appserver._local_peer | 244 → 244 | 1 → 1 | 9 → 8 |
| appservice.observation | 48 → 190 | 1 → 1 | 0 → 0 |
| appservice.client_scope | 769 → 795 | 3 → 3 | 11 → 12 |
| apphost.local | 428 → 429 | 1 → 1 | 2 → 2 |

AppServer、AppService 和 AppHost 包内去重边分别从 161、77、332 变为 185、79、332。包含类型和延迟依赖时参与环的模块集合各自不变。原生 I/O 仍在 local.py，纯校验、端口与属性移至 _local_ports。同步现有源码精确清单，未增加或削弱门禁。

## 补充回归

同一 11I5 工作树执行现有 Hosting、AppHost、AppService 相关测试路径和显式活动探针，保留非 live 与跳过宿主运行时选择器。首轮 3265 项通过、77 项跳过，一项 test_prepare_waiter_cancel_does_not_stop_and_business_failure_stays_nonzero 出现启动超时。停止其他回归负载后在原工作树按原参数单独复跑该项，1.37 秒通过。未改超时或检查范围。
