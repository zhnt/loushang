# 11J1 · 跨产品架构复审记录

- Authority: descriptive — [跨产品复审](cross-product-assessment.md)的证据与接受范围
- Design status: not-applicable
- Implementation status: documentation only
- Owner: Harness architecture

## 版本和过程

2027-01-02。基线为 main `fe9354d08d8ed37938835e37448c57131c911db2`。方法本地 master 干净，版本 `e3eee9793c5eb572191bbf88a777b464b7eeb649`，与[治理画像](../governance-profile.md#design-review-and-evolution)采用版本相同。

三位非作者 Agent 分别在独立上下文检查同一 Git tree。首版 `afc49ff5464fb574ed22c00dac32406d0bfebd45` 因统计口径不一致未接受。修订后全部重新独立评审。接受版 `c3ad5752b54ffd0c3ede683a70ad1a127b8ba5ff` 对应提交 `177a4f1e23d250ac8587cbae002aca7af9596e5c`。本记录和阅读入口另补。

| 视角与评审者 | 首版发现与处置 | 第二版结论 |
| --- | --- | --- |
| 职责 · j1_owner | 对照 ARD-038、039、046–048 及 AppHost 装配、AppServer 意向端口、AppService 原槽发布。11I6 正文仍写未发布，已限定为合入前的本地验证。索引随接受更新 | 接受。装配、控制和执行寿命各有归属，移交和工具实测证据分列 |
| 内聚与依赖 · j1_edges | 阻塞。筛选只匹配带点前缀，漏掉根包到 sdk_surface 的延迟导出。补入包全名后全分类模块边 7,328 → 7,329，一级边 229 → 230。运行时统计不受影响 | 接受。独立复算与修订一致。模拟删除包修复到插件命令的边，CLI 仍为相同的 19 个互达模块，不能据此宣布解环 |
| 兼容与恢复 · j1_compat | 对照控制移交、原操作核对和旧工作区。将正常续用、已发布存储标记损坏、既有 lmux 预览登记库格式不符分别列入 11J4 取证 | 接受。保留原清理责任、旧代封闭和不明结果禁止重放的约束，未扩大验证结论 |

## 技术接受

Harness 架构维护角色由本次主 Agent 承担，接受第二版为 [11A 路线](overall-roadmap.md)的当前复审证据，关闭首版阻塞。采用[现有职责地图](current-owner-map.md)与原决定，不替换设计或历史验收。11J2–11J6 是独立候选。产品实现、跨平台发布、真实模型验证和任何门禁变动均不在本次范围内。

已核对联合候选和两次合并的 Git 文件树相同，基线包依赖图校验及第二版变更计划中的 9 项文档检查通过。源码图无法证明运行时无重复执行。下一步优先用等价工作区和可重复输入建立工具效果对照。
