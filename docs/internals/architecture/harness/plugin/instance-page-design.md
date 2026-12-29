# Validating a continuous instance import

[10D instance lifecycle](management-10d.md)

[10C model, state and fencing](management-10c.md)

[10C–10G placement and surviving behavior](management-consolidation.md#decision-and-scope)

[Management dependency refinement](management-boundaries.md)

- Authority: component design under [admission scaling](admission-scaling.md)
- Design status: accepted
- Implementation status: implemented
- Owner: Harness Plugin management

## One import, two lifetimes

The projection owns continuity. Only the existing exact ledger types and
shared retirement ledger allow an import batch across locks. Reuse only
under the same captured sources and stamp, sealed nonzero page offset and
revision. A competitor with a different cursor, a lost seal, a changed
binding or a new import reconstructs the prefix as today and validates
all its loaded controls on the first page. Old growth still requires
prefix verification. Standalone pages retain full checking. For the
legacy loop within a single lock, the prior checkpoint must have completed
with positive offset in that same loop before applying the optimization.
The existing dependency-refresh route still validates every distinct
recorded admission, including closed families.

Before mutating a reused control object, remove its reference and position
from the batch. Reattach only after checkpoint and seal succeed with a
positive offset. The Journal owner clears the offset on handled storage
failure. Propagated exceptions cannot restore the reference. Keep original
lock ordering, partial publication rules and retry behavior. No mutable
view survives through another import or reaches a caller.

## Validation and cleanup

The ledger keeps the complete in-memory control state for event application
and final projection. A private sibling in plugin_management owns page
bookkeeping. Keep the private mutable instance and family rows next to the
read-only mapping Protocol shared by full replay and the page subset,
preserving internal imports. It has no dependency on Session or the ledger.
Only source validation needs that narrow view. No second event interpreter,
new durable marker, or extra consumer-facing API.

For each successfully applied event in a continued page, collect references
to the actual mutable rows. Validate their final state using the existing
source validator before every checkpoint. On the first or reconstructed
page pass the full replay. A compatibility fallback that restarts decoding
at zero always receives full validation.

| Event | Source obligations in the page |
| --- | --- |
| Activation | New instance and direct host family |
| Drain, revoke or complete | Changed instance, including its intent, set and completion proof as applicable |
| Acquisition | Acquired family and its referenced parent if any |
| Release | Released family, including prior-page rows |

The event interpreter always checks member identity, active state, open
edges, duplicates and release ordering against full state and staged rows.
Family membership changes only alter holder sets on the instance. They
cannot change its immutable activation, intent or completion evidence.
All referenced rows are keyed by exact ref or family ID. The source validator
does not consume family release state as authorization. Deduplicate within
a page, retain acquired-and-released members until validated and fail on
unknown transitions. Track family references on every page including the
first. On partial success discard only these non-direct families, clean
their holder edges and clear page-local collections. At page entry earlier
non-direct members can only reappear via parent or release restoration.
A direct host is retained even after release. On completion preserve the
existing final predecessor and active projection across all controls.

## Cost, checks and rollback

Extra memory is bounded by touched rows per page. Each page visits those
rows and members, with binary search per historical selection and indexed
lookups for dependencies. The final control and predecessor pass and initial
source capture remain linear in their respective inventories. Record size
can exceed the byte target. Interrupted imports can reconstruct controls
on each resume. No hard limit on time under a slow filesystem or repeated
writers. Check stable page counts and selection calls, non-direct cleanup,
one-page and multi-page faults, both commit failure points and replay
equivalence. Keep manual verification separate from PR routes. No schema,
authority or compatibility change. Revert by restoring the earlier code.
