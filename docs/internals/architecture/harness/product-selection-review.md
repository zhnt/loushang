# 11G+ architecture and component review

Delegated technical acceptance by Codex for Coding, AppServer, AppService,
AppHost, Harness, HarnessTUI and GUI, before implementation. Method revision
e3eee9793c5eb572191bbf88a777b464b7eeb649. Baseline 37a6be233.
Three independent contexts reviewed both documents at each fixed revision.

| Reviewer and viewpoint | f5de94a34781af9d049cc4fabd83a45d2323b6fe | e357cfbc87431e7ac5cbc9ec329f01fcb2744a4a |
| --- | --- | --- |
| plus_responsibility, ownership and lifetime | Blocked. Comparison accepts changed at final validation in _resume_continuation.py. First matching GUI continuity can be ambiguous. | Cleared. Coding rejects changed before activation or writer acquisition. Require unique receipt and publication. |
| plus_protocol, cohesion and dependencies | Blocked. The foreground binding accepts custom catalogs and factories which may ignore a choice. | Cleared. Product opts in only for verified pairs before operation allocation. Keep AppService structural. |
| plus_recovery, compatibility and recovery | No blocker. Check old planners and operation replay across instances on both catalog routes. | Cleared. Explicit rollback limits and byte-preserving conflict tests. |

I accept [ARD-040](../decisions/accepted/ARD-040-product-composition-selection.md)
and [component design](product-selection-design.md) at the second revision.
Only status and navigation change at adoption. Implementation and runtime
verification remain separate. This grants no new management or release authority.
