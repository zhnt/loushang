# 11I2 · 私有管道观察实现及验证

- Authority: descriptive — local implementation and evidence
- Design status: accepted under [ARD-043](../decisions/accepted/ARD-043-local-mux-observation.md) · [三视角记录](mux-observation-review.md)
- Implementation status: local, explicit composition only
- Owner: AppServer and AppService

## 当前接入

以 11I1 的 e948ff5e1 为基础，设计接受于 57ef1d4ce，双端实现于 6cee49423。接入代码须由可信宿主保存已批准的具体进程、专用管道和原控制挂接。以下是宿主已核实接收进程且明确同意后的绑定方式。授权前置条件见[设计](mux-observation-design.md)。

```python
from functools import partial
from loushang.appserver.observation.server import ObservationApprovalV1, ObservationServerV1

issue = partial(owner.grant_mux_observation, scope, attachment)
approval = ObservationApprovalV1(pipe, issue)
peer = ObservationServerV1(pipe, approval)
try:
    await peer.serve()
finally:
    await peer.close()
```

认领前用 approval.revoke() 撤销。认领失败由宿主关闭未接管管道。认领成功后宿主保存 peer，撤权调用 peer.revoke()，随后等待关闭并回收子进程。授权只认同一管道对象，管道与接收进程的独占关系由宿主保证。没有监听器、端点发现或共享本机记录。不同进程自行启动的客户端仍需后续配对方案。

[客户端](../../../../src/loushang/appserver/observation/client.py) 每次异步 read 返回成员游标元组，结束时应等待 close。原 AppService [同步接口](../../../../src/loushang/appservice/observation/__init__.py) 重导出同一 Protocol，始终在服务进程内使用。[服务端](../../../../src/loushang/appserver/observation/server.py) 在原挂接每次读通过后同步写入，之后才等待 drain。限流等待期间没有预取值。撤权不追回已写入的响应，最多一份未确认。活动变化不能表明任务完成或可重试。

## 本地验证

2027-01-02，Linux、仓库虚拟环境与受管测试运行器，保留 not live 和 --skip-host-runtime。常规测试目录与显式探针分开运行，以免同目录文件选择影响收集。以下仅计最终复测。

| 范围 | 结果 |
| --- | --- |
| tests/appserver 与 tests/appservice 常规回归 | 1220 通过、12 跳过 |
| 两期探针、G11/G14/G16、精确清单、架构文档和 Hosted Mux 界面交互 | 97 通过，含 11I2 的 27 项探针 |
| AppServer 和 AppService | mypy 78 个文件、Ruff、当前包依赖图通过 |

[显式探针](../../../../tests/appserver/probe_mux_observation.py) 通过专用 stdin/stdout 启动[本地子进程](../../../../tests/appserver/_observation_child.py)。子进程只读到游标变化，原控制端仍独占事件和审批。撤权后子进程正常退出，宿主读尽管道。子进程可能已经发出一份后续请求，未被再次分派。可控传输另证错端与重复授权、旧版本、半帧、回执、游标边界、同一挂接快慢端隔离、限流期间刷新、写阻塞撤权及关闭取消与重试。只同步原等值清单中的源文件，未改检查路径或门禁。

## 边界与后续

未验证其他操作系统或已安装客户端，未启用 GUI、lmux 或控制移交。后续入口设计须由宿主明确接收身份、同意与回收路径，界面只显示获准活动，拒绝和断开时停止展示实时状态。停用本能力无需更改现有工作区。
