# Phase 3A — Incremental validation of legacy admission history

[Management dependency refinement](management-boundaries.md)

- Authority: normative Harness Plugin architecture refinement under [ARD-025](../../decisions/accepted/ARD-025-plugin-upgrade-admission.md)
- Design status: accepted
- Implementation status: implemented
- Owner: Harness Plugin management
- Evidence: [scaling baseline](scalability.md)

## Contract

How much historical evidence must be processed to admit an ordinary
session or restore current tools? Current signed-in user policy, verified
selection, activation, revocation, lease and package guards remain the
only grant route. The ordinary healthy path keeps its point reads. Missing
projection evidence is private recovery work. No first tool or close
may finish deferred historical work. Preserve interactive refusal after
a late change, explicit bounded maintenance, and the Product fence.

An unchanged journal with a trusted complete checkpoint needs no import.
If the prior prefix is proven but appended by an unknown writer, retain
the existing prefix verification before suffix use. With no independent
proof, a single unseen event could revoke the selected plugin or reuse an
identity. Retain one complete validation of the necessary journal. Never
infer safety from only the latest record, a transcript or an index stamp.
Do not introduce a parallel source of truth, global cache or new format.

## Components and scope

Refine existing instance import only. The index projection owner controls
the validity and lifetime of an in-progress import across page locks.
The runtime ledger checks event ordering, identity and membership and
validates activation and retirement evidence. Journal handles still bind
source identities, cursor and commit. Session, Coding, public protocols
and the root Plugin package need no new dependencies. A private read-only
Protocol can describe the evidence consumed by source validation. Preserve
concrete identity checks where the projection relies on exact writer behavior.

On continuous import, after a page is successfully validated and committed,
reuse that validation solely for untouched controls under the same exact
source capture and sealed cursor. Validate every new or changed obligation,
including referenced prior families, before committing the next page.
Do not repeatedly traverse historical direct hosts in page cleanup. A failed
commit may not leak a mutated in-memory view to a retry. Reconstruct on
uncertain continuity. No reader may admit from a partial checkpoint.

A stable uninterrupted cold import should check source evidence in proportion
to the events and their referenced members, plus one final control projection,
instead of pages multiplied by all retained controls. Account separately
for keyed lookups, page I/O, lock release and final projection. Standalone
pages, interrupted imports, source changes, repeated writer races, damaged
or noncanonical inputs can require full validation again. There is no bounded
cold latency guarantee without a trusted prefix. A second complete store
would add compatibility and recovery obligations without eliminating the
need to exclude uncoordinated old writers.

## Verification and reversal

Compare the baseline counts, warm startup, first tool and close. Exercise
mutation across pages, competing imports, commit failure, authoritative
rejection, old writer growth, retirement and revocation, interrupted resumption
and old-code rollback. Keep the same page locks and commit granularity.
This refines the cost of preparation within ARD-025. No authority or
lifecycle decision is replaced. Reverting code requires no state conversion.
