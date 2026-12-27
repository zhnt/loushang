# Protocol and artifact consolidation

Architecture and component contract PA1 · Plugin with Harness selection.
The scope index and review record govern acceptance and implementation status.
Baseline 3b04b716d. Refines [component ownership](component-model.md)
and [offline parsing](phase1-offline-package-design.md) for internal checks.
Existing SDK, authoring, Worker, distribution, trust and recovery contracts
and their diagrams survive. No persisted schema, authority or process changes.

## Obligations and flow

An author needs repeatable static feedback. A host must establish its own
evidence before using any contribution. Both need identical answers to the
same identity question, even for unselected items within a supplied group.
One source group supplies one complete set. A successful match proves only
agreement between typed inputs. It cannot prove origin, capability or safety.

    explicit directory -> packages -> protocol <- Harness source group
                              |          ^
                            files        |
    data inspection -> wheels -> packages (logical files)
                         |--------------> protocol
                         +--------------> files

Arrows show use. SDK stays independent. Files knows only bounded physical
capture, containment, identity and stream contracts. No new root service.
Use concrete existing types where equality or fingerprints matter. Values
and pure functions suffice for matching. Keep BinaryIO for borrowed input
and put any replaceable behavior behind the narrow interface of its caller.

* A. Protocol owns strict JSON failure normalization and exact correspondence
  of plugin plus contribution, cardinality, version family, kind, owner,
  reservation and source fingerprints, source kind and execution topology
  including Worker configuration. Return keyed correspondence and differences
  for one supplied batch. Preserve boolean document callers. Packages owns
  directory diagnostics, path bases and per-Skill action presence. Wheels
  retains layout and format refusal. Harness selection rechecks supplied
  batches independently and owns group, evidence and admission errors.
  Preserve historical initial absence only where supported by host resolution.
* B. Packages takes one bounded manifest capture through decode, prerequisite
  engine check, index construction and indexed capability check. Within one
  explicit validation group by document path and retain one success or
  failure per group. Match once in expected linear work, replay diagnostics
  in reservation order then group order. Discard on return or exception.
  Recheck identities where required. A detected change fails that operation.
* C. Wheels owns one bounded data inspection. Capture and digest once, open
  one archive and consume each accepted member once for small inputs. Carry
  only budgeted facts or requested bytes through generic checks to format
  validation. Preserve preflight, permissions, metadata, RECORD, rejection
  identity and error precedence. Close owned resources on every exit and
  leave borrowed streams with callers under existing position rules.
* D. Separate protocol primitives, sources, reservations, declaration values,
  codecs and matching by change reason. Preserve old imports and class
  identity. Wheels owns layout decisions. Producers share protocol version
  relations. Verify acyclic dependencies including compatibility surfaces.

A cache shared by operations would confuse path reuse with identity and
extend retention. A shared admission service would couple protocol to
product policy. Neither is needed. Independent conformance, host acquisition,
install, update, restore, rollback, trust verification and session selection
retain their own evidence and lifetimes. A failed static check produces
only existing boundary diagnostics and cannot mutate workspace state.

## Verification and evolution

Stage details govern local algorithms and compatibility cases. Compare
directory validation, Wheel readers and Harness selection against common
mutations and existing valid bytes. Measure successful and failed shared
documents for 1, 4 and 8 entries and real Skill, Prompt and composite member
access. Check old workspaces, Worker and retained session journeys, denial
and rollback, graph degrees, cycles and module sizes. Keep checks local to
existing routes. Revert each dependent stage in reverse order if needed,
update Current and reopen the affected gap. No data conversion is required.
