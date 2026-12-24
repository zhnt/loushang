# ARD-023 — Plugin SDK independence

- Authority: normative target decision
- Design status: accepted
- Implementation status: implemented locally, [evidence](../../harness/plugin/phase1-progress.md)
- Owner: Loushang architecture, Plugin SDK and Harness, with Coding integration

## Decision and scope

Accept [V3 Phase 1, sections 1A–1G](../../harness/plugin/future-architecture-v3.md#phase-1-sdk-independence)
at `75ee868ea3178353e117472539411c48930fd2d9`. The author must be able to
describe, package and validate a plugin without loading Harness. Only the
host can establish trusted provenance, approve execution, bind live
dependencies and publish or retire registrations. Coding owns Product
policy and composition. [V2](../../harness/plugin/architecture.md) remains
the Current baseline and governs every unchanged contract.

The original facade imported host implementation even for offline use.
Duplicating the parser would allow host and author tools to disagree.
Share one deterministic implementation of each value and codec, then let
the host consume it. Keep the declaration and activation paths separate.
Prefer small consumer-defined Protocols for behavioral dependencies and
versioned data contracts for serialized values. Preserve the concrete
[PLC8](../../harness/plugin/plugin-lifecycle-plc8-contract.md) identities
and host-issued builder checks wherever identity carries compatibility
or authority. A structural match cannot confer permission.

The cost is coordinated extraction across SDK and host aliases. Require
the [delivery evidence](../../harness/plugin/phase1-goal.md) before claiming
completion. Revert paired extractions together on incompatibility. No
workspace conversion is required. Other V3 phases, expanded permissions,
new wire formats, activation and PR gate changes are outside this decision.

## Review and acceptance record

On 2026-12-24 the user explicitly accepted the reviewed Phase 1 architecture.
Codex recorded that decision for the common parent scope after the
[independent review](../../harness/plugin/phase1-sdk-independence-review.md)
closed all six design findings. Detailed designs and implementation results
remain separately reviewable.
