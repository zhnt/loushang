# Plugin Management consolidation review and delivery

## Overall architecture

The [architecture](management-consolidation.md) was reviewed at
bcc3d898f4f716d4aab42749a6cd23068da02018 against 86e9f8be7.
Local method master e3eee9793c5eb572191bbf88a777b464b7eeb649 was clean.
Codex, as delegated Harness Plugin management maintainer, collected
all three separate reviews before accepting edition 1 on 2026-12-29.
No blockers or semantic revisions.

- pm_overall_owner verified Product startup ownership and separate
  retirement, GC and private-data obligations against assembly, Package
  Product runtime, service and their refusal tests. Keep both the read-only
  command refusal and strict load policy.
- pm_overall_edges checked all 246 module pairs, including annotations.
  The proposed directory order is feasible. Keep Package Product above GC
  and confine projector reads to operations() in 10G without changing its
  public constructor.
- pm_overall_recovery checked PLC2 retries, staged updates, package cleanup
  and upgrade tests. Verify legacy type metadata and cross-version replay
  throughout. Rechecked assembly.py lines 157–223 and corrected the
  [current description](management-ledger-assembly.md#当前实现) to reflect
  instance binding before service construction and package binding after
  recovery. The host order is unchanged.

## Stage ledger

Harness Plugin management owns the remaining directory cycle, root-level
implementations and compatibility evidence. Baseline has 64 modules, 246
distinct internal pairs, no module cycles and one root/_instance cycle.
Implementation requires separate accepted detailed designs. Integrate each
stage into lane/plugin, then verify and submit the combined change to main.

| Stage | Remaining scope | Status |
| --- | --- | --- |
| 10C | Model, state, fencing and instance inputs | Accepted, implementation pending |
| 10D | Instance lifecycle, replay and indexing | Pending |
| 10E | Package obligations and GC | Pending |
| 10F | Private data and platform proofs | Pending |
| 10G | Read/write boundary, adapters, assembly, final acceptance | Pending |

## 10C

[Component and detailed design](management-10c.md) reviewed independently at
03f9228ffb810d0f65fd9a353012393fdead27c5. Each reviewer verified the same
clean local method revision as the overall review. All reports collected
before synthesis. Codex accepted edition 1 for Harness Plugin management
on 2026-12-29. No blockers or semantic changes.

- pm_c_owner traced desired recovery context cleanup, intent sharing and
  writable-only recovery through ledger, service and assembly. Preserve
  existing conditional admission and retry order.
- pm_c_edges simulated 257 pairs including forwarders, with no cycles.
  Rechecked the read-only source view and exact ledger binding. Verify
  delayed annotations in legacy module namespaces and source assertions.
- pm_c_recovery checked mixed V1/V2 repair, post-commit failure and denial.
  Preserve global lookup of the four codec callbacks, exercise both import
  orders, actual patch sites and cross-version reopen.
