# Plugin Management dependency boundaries (10B)

[10D instance lifecycle](management-10d.md)

[10C model, state and fencing](management-10c.md)

[10C–10G placement and surviving behavior](management-consolidation.md#decision-and-scope)

Accepted architecture, components and detailed design, edition 1.
[Decision and delivery](management-boundaries-evidence.md)

Harness Plugin management owns this internal refinement of
[PLC2](plugin-lifecycle-plc2-contract.md), [assembly](management-ledger-assembly.md),
[admission](admission-scaling.md) and [instance paging](instance-page-design.md).
Existing Product bindings, lifecycle decisions and public contracts remain effective.

## Scope and direction

At 4d1e71c55, all 60 modules sit in plugin_management's root.
The module import graph has no eager cycle. Including local and typing imports
exposes two cycles. A command adapter depends on a service for a type while
that service references an application projection Protocol. Instance guards
and index projection reach back into their ledger. The neutral GC fence imports
a concrete reservation journal whose Package lifecycle depends on the writers.
Moving imports inside functions preserves these dependencies.

Keep application, service, assembly, the journal and the ledger at their
existing entry points. No second ledger, Product-specific binding, registry,
journal, scheduler or general management facade. Dependency direction follows
actual modules, including annotations and local imports.

- Application and service consume the same V1 or V2 command union from
  journal_codecs alongside its version-spanning event union. Preserve the
  service and application import names. Service can still type its retirement
  projection against the existing application Protocol.
- Reservation journal implements a private nominal specialization in gc_fence.
  Writers only use the existing public gate Protocol and fence functions.
- Instance ledger composes guards and projection. Both consume private,
  caller-defined structural Protocols and shared instance values.
  Put shared replay state, identity indexing and failures under a private
  _instance package with an inert initializer. Keep the existing page rows
  and source records as dependencies. No internal module imports the ledger
  facade, guards, projection or Product. Root modules include both callers
  and lower-level records, so collapsing them into one node obscures this order.
  Avoid moving unrelated public types just to change directory counts.

## Decisions and lifetimes

The fence still yields an empty immutable set for no gate. Foreign gates
receive only guard() even if they expose similarly named private methods.
Use nominal dispatch for reservation writers including subclasses, always
passing require_write=True. For Session references delegate the private
selection to the reservation owner. Only the exact journal selects the
existing indexed Session guard, subclasses fall back to the full write
guard. Retain the same context managers, read-only rejection, epoch checks,
lock scope and exception propagation. No deletion authority flows from a view.

The ledger owns canonical security source validation at construction and
rebinding, and access to the sealed source including the optional batch
check and accepted-revocation fallback. Guards consume only the path and
security decision, enforcing the same selection, family, revocation and
operation conflict rules at the same call sites. Keep lazy collaborators
per ledger. Do not snapshot replaceable sources or bound decisions.

The ledger supplies operation and instance paths, opens the configured
Session index and performs the durable unlocked event append under existing
locks. It alone can attest exact desired, intent and set ledger types and
identity of the intent ledger used by the set ledger. The projection's
private port also requests source loading, dependency refresh, control
reconstruction and staging. Projection owns page orchestration, post-append
index advancement and batch allocation. Keep the projection's journal lock
binding and the ledger's existing entry points. No raw ledger field access
from either collaborator. Read-only setup returns no index before source
path access. Preserve existing-only opens and the v3 schema bytes.

Use one implementation for the two-key operation lookup, row updates,
serialized keys and retry conflicts. Keep one runtime exception class with
its public import and module identity, codes and paths. Keep replay controls
and cached source evidence in their original scopes. No new enumeration,
index preparation, filesystem probe or eager source read. Under the operation
lock, verify growth and release the instance lock before loading sources,
then recheck the stamp on reacquisition. Reuse only within one eligible
import at the same stamp and sealed offset and revision. Clear controls
before mutation, restore only after a successful positive checkpoint.
Standalone pages and foreign sources keep their existing validation.
A busy cache after durable commit still defers repair to the next reader.

## Verification and rollback

Compare all module edges, cyclic components and eager cycles. Check types
and exports, management tests, lifecycle architecture contracts and existing
manual Session probes for index reuse, interference, interrupted imports
and recovery. Exercise missing, foreign, exact and subclass gates including
refusal. Keep existing checks and selectors. Reverting the implementation
restores the old call graph without data migration or index invalidation.
