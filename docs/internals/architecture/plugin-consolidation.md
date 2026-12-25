# Architecture Governance Adoption & Plugin Architecture Consolidation

- Authority: descriptive delivery and review evidence
- Design status: not-applicable
- Implementation status: partial
- Owner: Loushang architecture and Plugin
- Baselines: main d908ba786, lane/plugin 2d1367282, Phase 1 657cc5b66

## Delivery scope

| Step | Outcome and completion evidence |
| --- | --- |
| G1 | Adopt [design review and evolution](governance-profile.md#design-review-and-evolution) and verify agent and catalog routing. |
| G2 | Route [Plugin](harness/plugin/README.md) by responsibility, retain surviving clauses, distinguish historical records and link observed dependencies. |
| G3 | Independently review all Plugin boundaries against code, resolve material findings and record residual differences. |
| G4 | Verify SDK, V2, PLC8 and workspace reversal on the delivery branch. Integrate by PR into lane/plugin and synchronize the lane per the [integration guide](../../../INTEGRATION.md). |

## G1 adoption

On 2026-12-25 three independent reviewers compared 0d5d77386
(tree e6f11f8bf3406dbda0265463d9e6ecf969583356) with 657cc5b66. All passed.

| Reviewer | Evidence and disposition |
| --- | --- |
| g1owner | The profile preserves delegated acceptance and common-parent ownership. Agent and catalog links introduce no additional authority. |
| g1edges | The instructions route to one policy for separate contexts, immutable revisions, dependency and protocol checks and semantic re-review. |
| g1compat | The new policy preserves prior acceptance and distinguishes code reversal from design replacement. All four new links and anchors resolved. |

Codex, acting as delegated Loushang architecture maintainer, accepts this
revision. The profile's previous conditional reviewer instruction is replaced
for new designs and semantic revisions. The remaining approval boundaries
survive. No blockers or gate changes. The nine lightweight documentation
checks passed. Other scope indexes remain subject to incremental reconciliation
by their owners when contracts next change. This record does not certify them.
