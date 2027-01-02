# ARD-025 — Reuse of verified Plugin admission work

- Authority: normative target decision
- Design status: accepted
- Implementation status: implemented for [pre-fence recovery](../../harness/plugin/lifecycle-upgrade.md#g3-and-g4)
- Owner: Harness Plugin management and Session, Coding Product
- Basis: [G0 evidence](../../harness/plugin/lifecycle-upgrade.md), [ARD-008](../accepted/ARD-008-workspace-upgrade-compatibility.md)

## Decision and constraints

Can an existing Coding workspace recover verified tools on its first
interactive open or direct resume without repeatedly projecting the same
history? Preserve authoritative journals and current permissions first,
then first-use compatibility, then minimize historical work.

Keep one preparation path for pre-fence admission. Treat existing SQLite
indexes as disposable projections. Distinguish three operations.

1. Session routes an eligible request once. Healthy requests perform no
   preparation. A missing, partial or stale observation can request one
   coordinated recovery. Recheck after taking the existing nonblocking
   maintenance lock so a completed concurrent repair is reused. Busy or
   unverifiable shared authority cannot grant tools. Keep the existing
   safe fallback. Do not retry startup effects after publication.
2. Journal owners validate their own sources. Build all supported Desired
   selection, alias and origin rows in one checkpoint. During one synchronous
   repair share an unchanged validated Desired read across the management,
   selection and instance consumers. Never share writes, mutable decisions,
   approvals, handles or cached results across requests. Revalidate under
   the owner's lock, discard on source change and keep strict reads distinct.
   Preserve partial instance progress and existing append and repair rules.
3. Session acquisition still verifies the actual selected IDs, activation,
   revocations, leases and GC protection under the original locks. Historical
   intent cannot grant permission. A late change must refuse unsafe use.
   Coding owns notices and user policy. An observation or a repair report
   never authorizes a provider. The Product fence always excludes legacy
   recovery, including during entry to maintenance.

The improvement applies to unchanged, healthy and recoverable inputs.
One stable cold recovery including origin lookup should need one Desired
history replay and one Desired checkpoint commit, with zero of each on
healthy later opens. One stale control must not rebuild a current instance
index. Do not move history work to the first tool call or close. Keep
the healthy observation cheap. A control seal alone cannot prove freshness.
A newer source can trigger deeper observation. Definitive identity checks
always stay with locked readers.

## Alternatives and limits

A process cache cannot cover other processes and could outlive authority.
A new persistent store would require writer exclusion and migration. Neither
is justified for repeated work within one recovery. Retain the existing
single maintenance lock, original journal locks and existing formats.
A narrow consumer Protocol is appropriate at a distinct owner boundary.
Keep identity checks on concrete source handles and ledger evidence.

No new automatic migration, cross-workspace scan or unrelated Session
maintenance. A truly cold legacy journal without independent proof still
requires validation of its authoritative prefix. When the missing proof
is shared by all candidate plugins, none can be admitted independently.
Per-plugin isolation requires independent evidence of all shared
revocation and package constraints. Do not synthesize that evidence from
history or weaken refusal. Keep the broader cold-read and isolation
criteria of issues 1051 and 1049 open until separately demonstrated.

## Verification and reversal

Check cold, warm, partial, old selection-only, stale controls, competing
repairs, changed or corrupt journals, accepted revocations, held leases,
interruption and rollback. Observe tools on new and resumed Sessions,
owner work through close and same-workspace compatibility. Retain explicit
maintenance and paging. Revert code without deleting journals or user data.
No SDK, store format, post-fence protocol, GC authority or PR gate change.
