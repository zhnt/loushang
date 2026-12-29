# 10F — Private data custody and recovery

Accepted component and detailed design, edition 1, under
[management consolidation](management-consolidation.md).
Owner — Harness Plugin management. Baseline 958ea3c82.
[Acceptance and delivery](management-consolidation-evidence.md#10f)

## Placement and dependency direction

Refine the [management map](management-consolidation.md) within one
private_data component. An Installation can be disabled or have its Package
reclaimed while private data still exists. Only the Product's explicitly
bound domain owner may select a target and authorize an effect. Neither GC
nor a ledger replay may acquire this authority. Keep the existing wire
models, narrow Protocols and per-operation storage. Use the original
resource owners for rooted tree IO and platform operations.

| Module | Decision and inputs |
| --- | --- |
| records, journal | Shared wire validators and rooted history storage respectively. No operation dispatch. |
| deletion | Plans, receipts, event sequence, owner, optional receipt lookup and confirmation ports. Bind to a single Product owner and target. |
| confirmation, deletion_journal | Separate confirmation custody and deletion checkpoints over the existing journal, deletion types and state evidence. |
| restore_journal | Start, completion and separate confirmation evidence over records and storage. |
| expiry | Expiry records, history rules and journal transitions using deletion and restore evidence. |
| archive | Manifest codec, archive retention, verification, enumeration, exact receipt matching and target evidence. Use existing records, deletion, rooted IO and expiry proofs as needed. |
| restore_posix | Restore plan contract, preview, confirmation, recovery and publication over archive evidence, desired snapshot, restore journal and expiry rules. |
| expiry_posix | Confirmed expiry executor, tombstone recovery, subset validation and removal. Consume restore evidence, archive types and history, never the reverse. |
| root_windows, backup_windows | Installation lineage and archive IO using the original handles, records, deletion evidence and archive contracts. |
| deletion_windows, restore_windows, expiry_windows | Native transactions in dependency order. Keep the exact receipt binding, generation, publication, history scan and custody checks in their existing transaction. |
| arch_records | Historical Arch wire types and journal bindings over the above owners. No Product runtime import or activation. |

External management dependencies stay limited to model and state. Keep
these modules as peers within private_data. Splitting the old backup module
separates three independently invoked operations. Keep verified archive
helpers together, including the shared read of a deleted archive. Keep
the existing restore-based expiry preview with the restore owner and
the irreversible expiry action above it. Share type variables, codecs,
callbacks and protocol definitions without creating a replacement DTO,
provider registry, global scan, cache or journal. Keep the original Product
API and previously lazy Windows and Arch code on demand.

## Execution and refusal

- Keep Product admission, offline custody, root lineage, locks and handle
  lifetimes unchanged. Use the supplied IO and codec for retention. Reject
  changed identity, out-of-root entries and mismatched bytes. Preview
  neither confirms nor starts a mutation.
- Deletion checks the plan fingerprint. A stale plan needs an exact prior
  receipt from the existing optional lookup. Even replay requires confirmation
  authority. Bind the result to installation, owner, target, fingerprint and
  confirmation. Preserve the existing started checkpoint, interrupted removal
  recovery and completion checks. No cross-target retry.
- Restore rechecks deletion and archive evidence, plan, inventory and target
  before publication as applicable. Preserve the prior start requirement on
  existing POSIX data, terminal verification, stage handling and separate
  confirmation history. Preserve Windows publication and generation proof.
- Keep expiry confirmation, start, rename and completion transitions.
  Retain separate pre-effect and recovery checks, rejection of reappearing
  archives, colliding tombstones or changed remaining trees, and the original
  terminal receipt. Never substitute another platform after refusal.

## Compatibility and verification

Keep all fourteen legacy module paths via static exports. The backup
forwarder exposes all three owners with the same global names. Apply the
existing identity helper in each implementation, retaining the pre-existing
Coding names and callback overrides in arch_records first. Do not eagerly
bind Windows via the package initializer. Retarget instrumented globals
to the exact owner including both sides of any split. Keep source inventory
checks on the same classes and calls. Compare original names, signatures,
annotations, mock traces, import activation and graph direction. Exercise
existing backup, deletion, restore, interrupted expiry, stale-plan, journal,
CLI and platform evidence with temporary workspaces and unmodified manual
fixtures. Native-only claims depend on their original runners. Roll back
the owners, forwarders, observer paths and documentation together. No
persistent change, new gate or live effect.
