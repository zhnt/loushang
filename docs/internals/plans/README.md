# Internal Plans

[Internals](../) | [Public docs](../../)

This directory contains implementation plans for documentation and development work.

- Current internal plans live directly in this directory.
- Historical plans moved from the former `docs/superpowers/plans/` live in [archive](./archive/).

## Current Plans

- [Loushang 分层指令与执行上下文规划](./2026-12-11-instructions-and-context.md) 提议先交付会话角色、单轮指令和动态资料，再扩展工作空间与用户偏好。

- [Skills 发现与启动韧性改良方案](./2026-11-30-skills-discovery-improvement.md)
  提出项目/用户共享与专属技能根、Harness 默认六层及局部发现失败处理；
  [三视角评审](./2026-11-30-skills-discovery-reviews.md)记录独立审查及修订。
  [实施记录](./2026-11-30-skills-discovery-execution.md)记录已完成的实现、复审及本机验证限制。
- [Optional Harness Goal Component Design](./2026-10-17-goal-component-design.md) proposes complete Goal behavior as a built-in, optional Session owner component; managed Plugin delivery is deferred until independent delivery is needed. [Three-view review](./2026-10-17-goal-component-reviews.md) records the new independent architecture, runtime and delivery assessment. The [Plugin proposal](./2026-10-16-goal-plugin-design.md), its [review evidence](./2026-10-16-goal-plugin-reviews.md), the [Coding-owned R3 proposal](./2026-10-15-goal-command-plan.md) and its [reviews](./2026-10-15-goal-command-reviews.md) remain historical inputs; implementation remains future work.
- [Third-party Worker Admission Delivery](./2026-10-13-third-party-worker-admission-goal2.md)
  tracks Goal 2's explicit native author/operator flow, real Session lifecycle
  evidence and remaining delivery gates.
- [Resume Compatibility And Background Activation Design](./2026-10-12-resume-compatibility-and-activation-design.md)
  proposes ordinary resume under the current environment, background pure
  planning, reuse of existing prepare owners, and shared Embedded/LMUX
  continuation semantics. Independent GPT-6 Astra review evidence is recorded
  in [Resume Compatibility And Activation Review](./2026-10-12-resume-compatibility-and-activation-review.md).
- [Model Input Persistence And Capacity Recovery Tracking Draft](./2026-08-15-model-input-persistence-capacity-recovery.md)
  is the local umbrella-issue draft for the PR #451 persistence, failure,
  selection, and bounded-recovery follow-up.
- [Loushang AI Quality Hardening Charter](./2026-06-20-loushang-ai-quality-hardening-charter.md) is the accepted branch entrypoint.
- [Loushang AI Quality Hardening Execution Plan](./2026-06-20-loushang-ai-quality-hardening-execution-plan.md) is the detailed Plan-ID sequence and gate checklist governed by the charter.
- [Loushang AI Core Freeze Goal](./2026-06-24-loushang-ai-core-freeze-goal.md) is the accepted execution document for the `ai/core-freeze-v1` branch.
