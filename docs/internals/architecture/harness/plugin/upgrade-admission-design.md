# Pre-fence admission on open and direct restore

- Authority: component design under [ARD-025](../../decisions/accepted/ARD-025-plugin-upgrade-admission.md)
- Design status: proposed revision 3, initial acceptance retained in the [record](lifecycle-upgrade.md)
- Implementation status: pending
- Owner: Harness Session and Plugin management with Coding

## Responsibilities and direction

| Existing owner | Input and output | Invariant |
| --- | --- | --- |
| Session bootstrap selection | Existing eligible persistent CLI request and resolved Coding layout → pending flag and effective catalog | Retain requested transcript composition, empty runtime selection on unresolved shared proof. Preserve independent continuation, explicit selections, workers and preview. |
| Session plugin_lifecycle._coding_admission | Coding layout → automatic pending flag or explicit preparation report | One nonblocking maintenance owner. No plugin grants. |
| Session plugin_lifecycle._admission | Read-only layout Protocol of seven journal paths → observations, or existing lifecycle → projection preparation | Instance first, retain dependency-only distinction, paging and all existing guards. |
| Journal lookup | Locked source paths and seal → checkpoint observation | File hints guide observation depth only. |
| Plugin management ledger | Locked Desired evidence → immutable records and existing projection | No Session dependency, no new persistent format, no mutable state shared between requests. |

The path Protocol exposes instance runtime, Desired state, management
operations, enablement migration, retirement intents and sets, and GC
reservations. Keep the concrete Coding layout at construction and fence
checks. Do not proxy concrete ledgers or move behavior into Plugin root.
The existing management, instance and activation ports are unchanged.
Code stays within existing owner modules or private siblings.

## Order and failure containment

1. Preserve the original selector predicates and interactive scope.
   Direct CLI restore uses ordinary transcript restore. The separate
   continuation participant still supplies resume admission. Skip legacy
   work when fenced. On a healthy observation arm the same journal guards
   and do no preparation.
2. Keep the standalone cheap seal observation. For automatic interactive
   routing additionally check control primary metadata under the shared
   journal lock. On Linux a primary ctime at or after the seal ctime
   (including ties and replacement with restored mtime), or uncertain
   metadata, requires exact read-only checkpoint observation instead of
   the seal shortcut. One exception matters for ordinary workspaces.
   An absent enablement migration journal is normal before the first
   migration. For that path alone, on FileNotFoundError while inspecting
   its primary under lock, retain the original seal-only observation.
   Still require a valid sealed database, arm the path, and rely on
   assert_runtime_compatible in assembly to check exact identities under
   lock before publication. A deleted prior migration journal must still
   trigger locked refusal, never automatic reconstruction of missing
   compatibility evidence on that observation. Other errors, invalid
   seals, explicit status and present primary handling stay unchanged.
   Session selects this exception via a narrow lookup option. Journal
   lookup knows no Product path. No change to location, stamp bytes or schema.
   Clock reversal and races after observation can still reach the original
   locked refusal. Never infer authority from ordering. A current instance
   still costs one read-only observation with older healthy controls
   including the usual no-migration workspace. Measure that automatic
   path separately. Exercise deletion alone, alongside other projection
   loss and between maintenance recheck and construction. Assert that the
   sealed migration checkpoint survives each refusal unchanged.
3. On pending, enter a separate noninteractive admission scope and take
   the existing exclusive nonblocking maintenance lock. Refuse a Product
   fence inside the lock before constructing any writer. Reobserve for
   automatic recovery under that lock, using exact checkpoint observations.
   If the earlier owner completed, skip construction. Otherwise, even
   when a missing instance index or another control stopped initial
   observation early, check migration separately in this exact report.
   Busy, unavailable or unsettled migration proof stops automatic repair.
   For a sealed current or stale migration checkpoint arm a conditional
   prepared-path guard in the inner scope before construction. In journal
   lookup under the actual migration lock, if this primary is absent,
   require the existing guarded open and exact current binding. This
   refuses deleted evidence or a lost seal before rebuilding, including
   deletion after recheck. A verified empty binding remains usable.
   A present primary retains normal repair. Do not infer prior evidence
   when the entire projection is cold. Expire the conditional guard with
   the scope, including copied contexts. Session chooses the path, lookup
   supplies only a path-based condition. No persistent flag or new lock.
   Explicit maintenance still performs requested work including pages. Preserve
   startup registration and its epoch exclusion. Always release only the
   acquired startup lease in finally.
4. Enclose lifecycle construction through preparation in one synchronous
   Desired read scope. Management replay may run during construction.
   Preserve migration, Desired, instance, management reconciliation,
   security and GC guard order and final revision checks. After release,
   reobserve in the outer interactive scope. A busy lock, failed repair
   or incomplete recheck uses the existing pending notice and withheld
   catalog. No post-publication retry, no foreground quarantine or legacy
   import on changed guarded input. Actual acquisition still checks current
   identities, authorization, revocation and leases.

## Desired reuse and projection

Use a private lexical context in Plugin management, installed for one
absolute Desired path. A ContextVar avoids passing history through assembly
or Session. Bind the first matching exact ledger, gate and load policy in
the executing thread. Never acquire new locks or retain a lock between
consumers. Only ordinary locked read sites (transitions, capture, snapshot
and non-strict selection replay) may reuse the result. Strict, read-only,
epoch and mutation paths retain their own loads. No generic replay cache.

Under the existing Desired lock compare regular single-link file device,
inode, size, nanosecond mtime and ctime before and after validation and on
every reuse. On absence, uncertainty, identity drift, repair or exception
discard reuse. Do not publish a read spanning a change. Bind the index
sources before projection as today. Share only validated frozen transitions
and read-only installation states, never operation maps or command results.
End the scope and clear its contents even for inherited contexts and
exceptions. Nested scopes have separate lifetime.

Any Desired rebuild writes selection, alias owners and conflicts, latest
installation origins and both revision markers in the same existing
transaction. Preparation requires both markers. Existing indexed partial
views may answer their supported reads. On first need for a missing view
upgrade a current old checkpoint once. Keep incremental writer maintenance
and strict policies. No all-history read just to warm the scope.

## Acceptance and rollback

Measure actual replay calls, committed checkpoint writes and instance pages
through first tool and close. For unchanged complete cold authority require
one Desired replay and one Desired checkpoint. For present, complete warm
authority require zero, including a second open after repair. A lone stale
management primary must not stage instance pages. Verify old marker subsets,
source replacement, source change during reuse, inherited scope shutdown,
contention, intervening repair and fence, budgeted interruption, both
revocation authorities and late changes. Exercise new and direct restored
CLI requests, current tool visibility, local execution, cleanup and a prior
reader against the same workspace. Retain security, retirement and GC
regressions. Manual probes remain outside PR routes. Revert by restoring
the previous code. No journal edits, migration or cache deletion required.
A cold missing proof can still require a full authoritative read. No claim
of bounded cold history, cross-platform timing or independent grants when
shared evidence is unavailable.
