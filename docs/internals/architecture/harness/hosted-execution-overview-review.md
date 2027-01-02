# 11H1 · 整体设计首轮独立评审

- 2027-01-01，基线 `5c762ea856f6401323a602a323f83bd4402bacdc`，方法 `e3eee9793c5eb572191bbf88a777b464b7eeb649`。
- 三个独立上下文分别审阅[草案 R1](hosted-execution-overview.md)，Git blob `6b28968c279a1b358b17be789f3ce796a0f4f437`。作者在收到独立意见后静态复核，未运行产品测试。
- 结论为可供讨论，尚未技术接受。以下是评审意见和处置记录。原稿保留供用户先阅。正式采用前须纠正职责图，语义修订后重新三审。

## h1_owner · 职责与寿命

**定版前必须纠正**。第 42 行将进程和回收并入 Session，容易与 [ARD-022 的唯一职责](../decisions/accepted/ARD-022-command-execution-lifetime.md)冲突。核对 [SessionCommands](../../../../src/loushang/harness/session/command_execution.py) 和 [Workspace Exec](../../../../src/loushang/harness/workspace/exec/service.py) 后采纳该发现。现行 Session 管命令归属、取消范围和结果交付，Workspace Exec 管进程运行事实、输出、超时和回收。撤销执行能力须封停、排空和结算，单纯断开观察另论。建议明确跨域决定归 Loushang architecture，Harness 牵头，AppServer 参与。

## h1_deps · 内聚与依赖

无阻塞。采纳两项澄清，待下一版体现。运行调用图不代表源码导入方向。AppServer 定义客户端合同，AppService 通过注入端口访问产品。[专用 Goal](../../../../src/loushang/appservice/goal.py) 查询与执行必须使用同一实例，完整 query/wait 限进程内。交互 Goal 各操作独立检查能力。[重连快照](../../../../src/loushang/appservice/execution_service.py) 先订阅再捕获，分别按内容游标与执行版本续读，缺口重取。新绑定不沿用旧水位。

## h1_recovery · 兼容与恢复

无阻塞。采纳以下限定，列为后续验证项。

- [lmux 普通输入](../../../../src/loushang/harnesstui/mux/conversation_binding.py) 只有选择 EXECUTION 且持有稳定提交标识时才可按 submission 查重。LEGACY 可走 start_turn。新绑定投影空或未查到原记录，均不能推断之前没有执行。见[注册表用例](../../../../tests/appservice/test_execution_registry.py)。
- [交互目标用例](../../../../tests/coding/test_hosted_interactive_goal.py) 已覆盖恢复命令发布失败而目标仍 active，以及取消后目标暂停。单独显示目标与命令状态，不能重发来猜测结果。
- 沿用 [ARD-008](../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md) 和[工作区兼容验证](../../../../tests/coding/test_workspace_storage_compatibility.py)，保护设置、插件选择和历史。尚无本轮安装或升级验证结论。
