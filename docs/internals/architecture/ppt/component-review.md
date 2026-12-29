# Phase 9A design review

[Governance](../governance-profile.md) · [PPT-001](decisions/accepted/PPT-001-component-boundaries.md) · [Existing contract](design.md)

Method e3eee9793c5eb572191bbf88a777b464b7eeb649, clean local master.
Baseline ce518d2a9. Each round covered the architecture, component model
and detailed readback change in the same immutable proposal. Three separate
reviewers reported independently before disposition.

## 3bbc61221baac3893839612dbb649033a5e73d6a

- ppt9_owner traced publication and resource ownership to the caller.
- ppt9_edges confirmed the four packages and existing Protocol boundaries.
- ppt9_recovery checked dependency loading, cancellation and rollback.

All three accepted the boundaries and blocked the detail on two spaces
versus three around the folio slash. Confirmed three ASCII spaces in
native._folio and in the existing five-slide example. Corrected the
contract and added full-text, spacing and error precedence scenarios.
No implementation against this proposal.

## a15ea166df29bd1d7a604afb1510b3ab774ac64f

- ppt9b_owner passed the plan, readback and publication lifetimes.
- ppt9b_edges passed import direction, concrete lease identity and
  unchanged CodingClient and launcher contracts.
- ppt9b_compat passed the corrected folio, failure, resume and rollback rules.

Rechecked the writer loop and its coupled expectations, frozen Page values,
optional dependency ordering and the exact example output. Carry the
reviewers' advice into manual verification using presentation relationships
for slide order, exact text and injected faults including reader failure.
No blockers remain. Codex root accepts PPT-001 for the PPT scope under
delegated project responsibility. The decision is local to PPT. ARD-037
and 8B–8E remain in force. Later directions have no acceptance here.

## Local gap at acceptance

PPT owns the pending change from writer-built expectations in
[native](../../../../src/loushang/ppt/presentation/native.py) to independent
verification against the plan. Close after the scenarios in PPT-001.

The [9A verification record](component-verification.md) tracks closure and
remaining limits separately from this acceptance.
