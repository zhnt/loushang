# 11J2a · lmux 首次使用验证

- Authority: descriptive — [交互设计](lmux-first-use.md)及[独立评审](lmux-first-use-review.md)
- Design status: not-applicable
- Implementation status: local verification · Linux
- Owner: Coding CLI、AppHost、HarnessTUI

2027-01-02，基线 0a3b5730d，设计接受 74d7ea8e6。使用仓库受管非联网测试入口，保留 not live 和 --skip-host-runtime。操作见[中文指南](../../../zh-CN/user-guide/lmux.md)和[英文指南](../../../en/user-guide/lmux.md)。

## 观察结果

- 本地离线构建 wheel，独立安装，使用[显式终端探针](../../../../tests/coding/probe_lmux_first_use.py)和原有固定产品子进程。80×24 的 Linux PTY 中新建 perf，首屏显示直接输入提示及只读恢复命令。键入带唯一标记的普通消息，收到对应的离线模型回复。服务端只有一个成员。退出后用安装的 lmux attach 重连，同一成员显示相同回复。断开后读取原快照，恰有一条用户输入和一条助手回复。另用安装的 lmux new -s dev --empty --json 验证原计划、手动提示和 /new cwd Work 后只有一个成员。两个用例独立通过，均停止隔离服务。
- [Shell 探针](../../../../tests/harnesstui/probe_lmux_first_use.py)覆盖连续回车、身份不符、丢失结果、退出、显式建会话和手动模式。含这些探针的 Hosted Mux、选择器、重连及终端帧回归 235 项通过。计划输出与依赖边界组合 8 项通过，覆盖裸命令、新建、显式 JSON 和预留失败时的原始标识。
- lmux 命令及创建恢复回归 79 项。起初使用含父目录段的解释器路径，受管进程启动拒绝。切换到工作区虚拟环境的规范绝对路径后 78 项通过，一个冷启动返回 busy。停止并行检查后按原参数独立复测该项通过。终端试验最初使用的目录祖先允许组写入，改用仓库 standalone_workspace 隔离夹具。并行运行时曾发生首屏超时，后续单独复验通过。未改变超时、目录准入或门禁。
- 6 个产品源文件的 mypy 及相关代码 Ruff 通过。没有调用联网模型、改动既有服务或证明跨产品工具执行等价。安装版合成模型旅程和手动路径是分开的证据。跨入口编程验收仍待开展。

## 复验

以仓库 Python 环境构建 wheel，使用隔离安装的解释器和原测试依赖运行 scripts/dev/run_pytest.py，显式选择上述 Coding 探针。固定产品入口要求安装版模块在当前解释器前缀下，不能用源码可编辑安装替代。两个 PTY 用例串行运行。Shell 探针可用原工作树虚拟环境和相同选择器运行。没有新增常规 CI 路由。
