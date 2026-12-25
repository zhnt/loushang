# Architecture Governance Adoption & Plugin Architecture Consolidation

- Authority: descriptive delivery and review evidence
- Design status: not-applicable
- Implementation status: implemented and verified locally on Linux. Integration tracked by the delivery PR.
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

## G2 component index acceptance

All three reviewers independently checked 318b4851c against bfd472a0f and
then reviewed the complete revision b85a7d99a against the same baseline.

| Reviewer | First review | Recheck |
| --- | --- | --- |
| g1owner | Blocked the assignment of approval to Component Host and Binder. Retained clauses and replacement links passed. | Closed. Product supplies the issuers. The host consumes the activation approval and hands off pending values. Binder commits registrations and publishes the graph. |
| g1edges | Verified internal imports, ownership routing and retired diagrams. | Confirmed the revised interaction against graph binding and host code. Session retains activation commit and rollback. |
| g1compat | Verified prior diagnostic, consent, custody and compatibility clauses and link targets. | Confirmed distinct approval decisions can share an implementing object. No changed behavior. |

All three passed the revision. On 2026-12-25 Codex accepts the
[component index](harness/plugin/component-model.md) for Plugin under
delegated authority. The original accepted sections retain their contracts.
The index replaces phase order as the entry point for SDK design. Prior
delivery and review links remain stable.

## G3 implementation review

The same reviewers checked implementation independently from the index.
The source tree f44e3214e2b24a0d1906a1f0ce353c09d7472595 is identical at
657cc5b66, 318b4851c and b85a7d99a. All reaffirmed the following findings
against the corrected index.

- g1owner traced root exports, SDK intents, the Harness builder's tuple
  identity check, host approval consumption and graph handoff. Static
  inspection cannot grant execution. Conformance requires explicit approval.
- g1edges verified the [owner map](harness/plugin/current-owner-map.md)
  and acyclic imports at module, package and first-level granularity.
  Protocol modules change by format. Worker structural checks carry no
  platform policy or launch authority. No new subpackage is justified by
  line count alone. ProviderMetadata and LeaseView keep read surfaces
  narrow while nominal requirements, bundles and builder retain identity.
- g1compat verified V2 aliases, the PLC8 allowlist, versioned declarations,
  binding input replacement, pending cleanup, exclusive writes and refusal
  reports. The workspace replay checks state across separate interpreters.

No source correction was required. The documentation defect was closed in
G2. Dynamic evidence follows separately.

## G4 delivery checks

The managed non-live runs on Linux used the reviewed source above, the
project Python environment and an isolated runtime namespace for each run.
Only documentation changed during verification.

| Selection | Result |
| --- | --- |
| Authoring, bounded files, manifest and Wheel verification, PLC8, selected architecture inventories, SDK purity, architecture documentation, Worker recipes and manual SDK replay | 280 passed |
| Component Host, graph binding and architecture documentation | 46 passed, including the same ten documentation checks |
| [Workspace and sealed builtin replay](../../../scripts/arch/plugin_sdk_workspace.py) against 5d249b08a | 2 passed |

All 62 isolated module probes and negative controls passed. The SDK snapshot
matched the post-refinement baseline byte for byte. The generated package
facts check passed. No workflow or PR gate was added or expanded.
These results cover focused Linux checks. Native Windows execution and the
entire Product suite are outside this rerun.

For a distribution regression restore the previous distribution as one unit
and retain installed data, settings, locks and transcripts. The same-state
old → new → old replay verified this route. For a code rollback reconcile
observed facts and remaining gaps. The accepted design remains in force
until separately replaced. See [Phase 1 evidence](harness/plugin/phase1-progress.md)
for the individual probes. Remote integration and its exact merge commit
are recorded by the PR targeting lane/plugin.
