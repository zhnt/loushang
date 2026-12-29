# 10E — Package obligations and GC evidence

Accepted component and detailed design, edition 1, under
[management consolidation](management-consolidation.md).
Owner — Harness Plugin management. Baseline b56f03c10.
[Acceptance and delivery](management-consolidation-evidence.md#10e)

## Responsibilities and direction

Refine physical placement under [PLC2](plugin-lifecycle-plc2-contract.md),
[GC projection](plugin-lifecycle-plc9d1-contract.md) and
[reservation](plugin-lifecycle-plc9d2-contract.md). PLC9D3 and later
deletion, repair and platform requirements continue unchanged. Use the
existing [instance owner](management-10d.md). No Store action moves here.

- packages.records holds pins, releases, cleanup tasks, attempts, repair
  decisions, startup barriers and events. packages.lifecycle owns the
  lifecycle ledger, cleanup coordination, retention snapshots, candidate
  projection and locked recheck. Consume existing desired, runtime and
  retirement ports, model, journal and fencing contracts. Never import gc.
- gc.projection consumes the existing snapshot Protocol, Package values
  and records only, with the same strict import inventory. Show debt and
  blockers without issuing a reservation or performing cleanup.
- gc.binding owns durable precommit claims and crosswalks. gc.claim_audit
  reads existing owner evidence through its two ports. gc.target resolves
  one exact root. Keep the original failure and debt semantics.
- gc.reservation owns the shared gate and durable start. Preserve exact
  nominal lifecycle, peer identities, epoch and candidate checks.
  gc.results records the external owner's observed attempts.
- gc.dependencies owns conservative dependency reference planning.
  gc.dependency_journal records start and result, gc.dependency_review
  records terminal review, gc.dependency_repair records a distinct repair
  attempt. Keep review → journal → dependencies and repair → review.
- Package Product remains an adapter above GC. Keep its existing entry in
  this slice. The common [fence](management-10c.md) stays independent of
  Package and Store. No global dependency scan, eager platform import,
  new Protocol, second gate or background deletion.

## Ordering, refusal and compatibility

Commit the cleanup task before releasing the family outside the Package
lock. Keep exact retries after interruption and terminal failure debt.
Keep the original per-path lock state, read-only exclusion, current owner
graph and preflight-before-repair ordering. Only the exact journal may use
the Session view. Neither that view nor an earlier candidate can authorize
deletion. Recheck live references under the existing fence at reservation
and before irreversible start, preserving the original epoch prerequisites.
Cancellation after start stays forbidden. Keep reservation and result
identities, conservative claim blockers and repair history across restarts.

Keep static compatibility exports for the twelve former modules including
private helpers used by replay tooling. Retain the same qualified names,
codec objects, callbacks and errors using the existing identity helper.
For the read-only projection apply it at the existing eager compatibility
boundary to keep its implementation's import budget intact. All other
implementations restore identity in their canonical modules. Retain the
actual reservation global for lock and index fault injection. Move
observers in the Coding wheel test, Session probe and unprepared-session
script with it. Retarget owner paths in PLC9, Continuity, Package and
unified tests and inventory. Check the same prohibited transport import
through either spelling as one owner. Keep counts, platforms and scopes.

Verify package and GC, claim and dependency evidence, exact and subclass
gates, refusal, checkpoint and workspace swap, projection restrictions,
old imports and reopen. Check both graphs, source inventories, manual
snapshot fixtures and type and documentation checks. Roll back together
with the original test paths and import bindings. No state migration,
gate change or authorization to run destructive operations.
