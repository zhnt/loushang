# 11I · 可信进程内活动观察验证

本页记录 11I1 的验证范围。后续专用进程管道及跨进程验证见 [11I2 实现](../appserver/mux-observation-verification.md)。

- Authority: descriptive — local implementation evidence
- Design status: accepted in [ARD-042](../decisions/accepted/ARD-042-mux-observation.md) and [review](mux-observation-review.md)
- Implementation status: local — explicit application composition only
- Owner: AppService

## Current

11H 主线 7f7d25717 上实施。应用在已授权的接收方需要活动信号时，向 [ScopedAppServiceV1](../../../../src/loushang/appservice/client_scope.py) 提交原控制作用域和原始挂接。接收方只持有 [MuxObservationV1](../../../../src/loushang/appservice/observation/__init__.py)。例中 owner、scope 和 attachment 均由已有装配持有，授权从签发到 finally 结束。

```python
view = owner.grant_mux_observation(scope, attachment)
try:
    previous = view.read()
    # After other application work on the same event loop
    changed = view.read() != previous
finally:
    view.close()
```

一次读取只返回按原顺序排列的成员游标，不能推断运行或完成。读失败应停止使用过期视图。控制者切代后需重新明确授权。没有任何 UI 或协议入口自动授予这项能力。

## 证据

- b56ced9f7 修复一次托管清理误报。在未含观察代码的 7f7d25717 上，经受管运行器单独复现，关闭已移除挂接的托管 Mux 后直接停止应用报 CLEANUP_INCOMPLETE。原挂接已移除且停机拒绝 detach 才按已回收处理，保留原审批撤回及仍登记的清理责任。
- 8e0c48410 实现[组件设计](mux-observation-design.md)。显式运行 [10 项探针](../../../../tests/appservice/probe_mux_observation.py) 通过。慢端隔 64 次更新再读，快端逐次读取，控制端 8 格邮箱仍完整取得每个事件。禁止额外 Product 快照，始终只有一个挂接。另测控制邮箱溢出、托管直接移除、应用回收、managed 准入、独立 Mux、8 份授权上限、同值副本拒绝、审批在途关闭、失效与清理重试、旧 wire 严格拒绝。
- 取现有 test-appservice 路径并补充架构清单、文档测试与专项探针，共 2455 通过、17 跳过（含 10 项探针，1084.13 秒）。AppService 27 个文件 mypy、Ruff、包依赖图与文档检查通过。复测使用仓库受管运行器，保留 not live 与 --skip-host-runtime。专项探针仅显式选取，既有架构清单仍逐项等值核对。未改 CI 或门禁。

## 未覆盖

AppService 负责本地投影和撤权。应用装配负责选择接收方和批准每次交付。AppServer 与 AppHost 后续须独立设计接收者身份、版本协商、撤权后的排队帧与慢链路，再由 GUI、lmux 验收。未开放跨进程观察、审批委托或控制移交。撤回本步时停发并关闭句柄即可，无持久状态转换。
