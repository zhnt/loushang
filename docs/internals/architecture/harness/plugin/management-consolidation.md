# Plugin Management consolidation, 10C–10G

[10G application and composition](management-10g.md)

[10F private data custody and recovery](management-10f.md)

[10E package obligations and GC](management-10e.md)

[10D instance lifecycle](management-10d.md)

[10C model, state and fencing](management-10c.md)

Accepted overall architecture, edition 1. Owner — Harness Plugin management.
Baseline 86e9f8be7. Scope — internal composition of loushang.harness.plugin_management.
[Review, stage status and gaps](management-consolidation-evidence.md)

## Decision and scope

Operators change a desired installation, inspect its progress, resume a
Session and eventually retire a revision. Those actions have different
authorities and lifetimes. A shared identifier does not confer ownership
of its journal, running families, Store root or private data. Separate
components at those decisions and share the same validated records.

The [10B design](management-boundaries.md) removed module cycles. Its
[evidence](management-boundaries-evidence.md) counts 39,186 of 39,524
lines in the root. Three root modules consume _instance and its leaves
import seven root modules. Moving only four command and record modules
leaves dependencies on snapshots, retirement, page rows and instance records.
Scattering duplicate DTOs or converting imports to local imports leaves
those dependencies in place. Move the complete lower dependency set first,
then move consumers in related groups. No process, runtime service, shared
cache, cross-Product layer or new command is needed.

This design replaces the 10B allowance for bidirectional directory traffic
and physical placement of shared types. It refines the placement of the
private page rows in [paging](instance-page-design.md) and binding code in
[assembly](management-ledger-assembly.md). Retain their behavioral rules,
[admission](admission-scaling.md), [PLC2](plugin-lifecycle-plc2-contract.md),
[management](plugin-lifecycle-plc9a1-contract.md), [Package handoff](plugin-lifecycle-plc9a2-contract.md),
[GC](plugin-lifecycle-plc9d1-contract.md) and subsequent PLC9 contracts,
[workspace upgrades](../../decisions/accepted/ARD-008-workspace-upgrade-compatibility.md)
and [Product access](consumer-boundary.md). No activation or authority change.
The placement below supersedes flat paths in implementation descriptions
as each stage lands. Existing decisions, host sequences and public spellings survive.

## Responsibilities and allowed direction

These are internal components. Read each row as permitting imports into
the listed earlier components only, restricted to actual needs. External
Journal, Foundation, resource and owner ports retain their established
boundaries. No new reverse import into Product implementations.

| Component | Decision or data owned | Internal dependencies |
| --- | --- | --- |
| model | Installation and revision values, V1 commands, V2 updates, version dispatch. No IO or issuer. | none |
| fencing | Reference guard dispatch and writer epoch evidence. No Store operations. | model |
| state | Desired journal, intent and retirement set ledgers, explicit handoff records, replay and owner snapshots. Each ledger remains its own authority. | model, fencing |
| _instance | Instance records, selection and family guards, replay, index projection, lease lifecycle and security acceptance. | model, fencing, state |
| packages | Package records, cleanup and release obligations, reference and GC candidate recheck. | model, fencing, state, _instance |
| gc | Claim, binding, dependency, reservation and attempt evidence. Store deletion remains external. | model, fencing, state, packages |
| private_data | Backup, deletion, restore, expiry and platform proofs for private data. | model, state |
| application boundary | Commands and read contracts, snapshots, query projection and explicitly configured inputs. No construction of write owners. | model, state, _instance, packages |
| command execution | Durable service orchestration and migration. Unique desired mutation and outcome routing. | application boundary, model, fencing, state, gc |
| adapters and composition | Package Product handoff, Continuity, preview, explanations, binding and startup policy. Consume the preceding components. | earlier rows as needed |

The last three rows describe roles. 10G assigns concrete packages and
separates adapters that supply a port from the code that binds it. In
particular Package Product consumes GC bindings above Package lifecycle,
and GC can import Package lifecycle without a reverse import. Preserve the
existing read-only entry and independent migration and Continuity owners.
Root imports may point into components. No component imports any root module
or convenience export, even for annotations. Enforce acyclic direction among
actual modules and among directories with the root collapsed into one node,
including typing and deferred edges. Check both graphs after each slice.

## Call paths and invariants

- A Product owns activation, startup lease, layout and admission. Assembly
  wires the existing objects once. Query-only access cannot create a lock,
  recover, mutate or repair data. Command admission, currentness, durable
  operation and retry keys stay on the existing path. Only the service
  coordinates desired mutation and handoff. Preserve separate fenced
  before-load admission and all lock nesting.
- Under the operation lock the instance ledger consults the sealed security
  source and current selection. Keep the guard and projection ports small.
  Retain nominal checks where exact implementation or shared owner identity
  establishes safe reuse. Reuse one import's captured sources and controls
  only at its own verified stamp and sealed cursor. Lost seals, concurrent
  writers and changes invalidate reuse. No extra index opens, history walks,
  source scans or persistent caches. Preserve 10A's separate preflight scope.
- Closing a family and retiring a package are distinct transitions.
  Reservation and epoch fences remain shared. Neither an indexed Session
  view nor GC evidence authorizes deletion. Preserve read-only rejection,
  repeated eligibility checks, denial and interrupted-operation recovery.
  Private data has its own confirmation, containment, evidence and platform
  refusals. No fallback to a less restrictive implementation on failure.

## Compatibility and staging

Reuse existing consumer Protocols for behavior. Add a smaller one only
when a real caller needs an independent behavior. For records use one
implementation and explicit static compatibility imports. Keep existing
package exports, supported module paths, nominal identities, constructor
and method signatures, error codes and paths, and old serialized global
names. Preserve journal codecs, byte order, state locations and schemas.
No runtime registry, import hook or alternate implementation. Keep private
imports in use or migrate their internal callers together. Where existing
tests instrument a module global, point them at the actual owner and prove
the observation still fires. Preserve every source assertion's subject,
inventory, platform and conditions when relocating its path. Do not change
CI routes or turn manual checks into gates.

1. **10C** — model, fencing and state, plus instance value and page leaves.
   Remove both directions between root and subpackages by eliminating the
   upward direction. Keep owner operations in their existing lifetimes.
2. **10D** — consolidate remaining instance operations. Separate replay and
   indexed projection from lease decisions without a second event interpreter.
3. **10E** — package obligations and GC evidence. Keep Product admission
   above the reservation and lifecycle owners.
4. **10F** — private data flows and platform implementations. Keep restoration
   evidence and rejection semantics bound to the original operation.
5. **10G** — application, service, adapters and assembly. Reconcile public
   bindings, ownership map, all graphs and end-to-end evidence.

Each stage requires accepted component and detailed design before code,
a distinct reversible delivery, measured scope and remaining gaps. Review
every semantic change independently in three contexts. Verify import order,
public identities, signatures and existing path checks, existing workspace
reopen and retry, failure injection, targeted non-live suites and manual
cost observers. Compare with baseline and run the applicable delivery plan
before a PR. Keep platform-only evidence explicit. Roll back in reverse
order by restoring each stage's owners, forwarders, tests and links together.
No state conversion, journal rewrite or user reset. Record any remaining
gaps under Harness Plugin management before closing each stage.
