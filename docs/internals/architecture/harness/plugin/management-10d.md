# 10D — Instance leases, replay and security

Accepted component and detailed design, edition 1, under
[management consolidation](management-consolidation.md).
Owner — Harness Plugin management. Baseline 2cf5db42f.
[Acceptance and delivery](management-consolidation-evidence.md#10d)

## Responsibilities and calls

Finish the instance slice begun in [10B](management-boundaries.md) using
[10C](management-10c.md) inputs. The following replaces root placement
and ownership of pure event interpretation within instance_runtime.
Preserve the [page contract](instance-page-design.md) and its costs.

- _instance.runtime owns the original ledger and its source Protocols.
  It alone decides lease acquisition, derivation, release, retirement,
  revocation and completion under the existing locks and controls the
  local root lifetime, source sealing, append and capture decoding. Keep
  the admission and cleanup evidence distinct from complete snapshots.
- _instance.guards and _instance.projection own the two existing consumer
  Protocols. Preserve lazy per-ledger creation. Guards check selections,
  membership, conflicts and security through their narrow host. Projection
  owns one explicit import, page locking and post-commit index updates.
  The ledger opens the configured v3 view, attests all three concrete
  source types and intent identity and stages pages. Do not change the
  ordering of durable writes, callbacks or control mutation.
- _instance.history owns the single event interpreter, family subject
  comparisons, full replay and source validation, including historical
  selection lookup and matching. It consumes replay values, page rows,
  identity keys and errors and has no ledger dependency. Keep the empty
  replay factory shared with the ledger. No new materialization or
  conversion. Validate only touched rows on verified continued pages.
- _instance.snapshots constructs immutable single and inventory views,
  retaining validation, original ordering and identity. Consume existing
  rows and replay controls without a second traversal. The ledger uses
  both history and snapshots. Neither calls into the ledger.
- _instance.security retains the separate security journal, indexed
  admission barrier, canonical location and recovery checks against a
  nominal runtime ledger. Recovery reapplies accepted revocations and
  checks the original subjects and results. Keep the public source port
  and path derivation in runtime so the dependency is one-way.

## Continuity, migration and verification

Preserve root imports for instance_runtime, instance_index_projection,
instance_guards and security_acceptance via static compatibility exports.
Keep original identities, exception and snapshot globals, capture API,
private imported aliases, source policy, field validation and journal
bytes. Route internal implementation imports directly. Move the original
lock and security index patch targets in the Session probe and the index
observer in the unprepared-session script. Observe the real historical
selector and shared empty replay factory in the scalability script.
Relocate exact owner paths in the PLC9 inventory, Continuity and unified
source assertions. Preserve the original predicates and cardinality.

Verify both import orders and legacy annotations, type and directory
graphs, instance and Continuity tests, nested use and release, lost seals,
security replay, refusal, interruption, handoff and old workspace reopen.
Compare page counts against 10B including zero repeat pages and stable
open counts. Keep the original operation-lock, source and instance lock
order and the out-of-lock growth verification. No second interpreter,
persistent index, background task, implicit activation or new PR condition.
Rollback restores these four owners, their tests and probe bindings as
a unit before rolling back 10C. No user data changes.
