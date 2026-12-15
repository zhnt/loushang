# CMD-GOAL-001 实施记录

[Goal](command-execution-goal.md) · [跟踪 #1046](https://github.com/zhnt/loushang/issues/1046)

## C0 基线与验收预算

2026-12-15，6d02fe87a，macOS x86_64，Python 3.11。Goal 列出的五组离线基线 89 通过。新 T1/T2 测试初次运行 3 失败、5 通过。Local 无输入读到父数据，Local 和 Authorized 对不读输入的子进程写 1 MiB 时均超过 0.2 秒期限，耗时 3.05 秒。短 Python 子进程单次 30–50 ms，含测试夹具。授权后端使用实际 ProcessHost 和测试启动适配，未覆盖托管协议和产品审批。

- L 用户 !/!! 经 Session Bash 钩子与单在途约束，模型经工具审批和工作区绑定。F/D 仅已准入的 Session 能力，当前没有任意用户 Shell 入口。三者的工具使用已有策略与可撤销代次，禁止客户端选后端。B 的 Local 可直接执行，Authorized 需冻结环境与工作目录。显式输入为管道，缺省改为 EOF。
- 原 Exec 总期限缺省无限，预览 2000 行或 50 KiB，滚动保留默认 100 KiB，完整捕获另计。ProcessHost 默认最多 4 个进程，每次写至多 1 MiB。保持现有启动权限与并发上限。
- 新执行记录每 Session 至多 4 条在途、32 条已结清，每条尾部至多 64 KiB、256 块，观察按版本合并。短命令零额外采样，同机同夹具 20 次中位耗时增量上限 10 ms。受控空载时输入回显和停止接纳各 250 ms 内，进程清理单独计时。首等拟 10 秒，显式期限优先。无可靠分布前保留旧接口默认期限，新增模型执行拟 30 分钟。不得用无输出作为单独终止依据。

## C1

本地无 stdin 使用空设备，两个执行后端并发监管输入、输出、结束、超时与取消。ProcessHost 强制终止先通知进程树，避免等待被写入者持有的 stdin 锁。macOS 离线 workspace、ExecService、base plugin owner 合计 226 通过，4 跳过。
