# Plugin SDK component model

[Protocol and artifact refinement](protocol-artifacts.md) retains the existing external boundaries.

- Authority: normative index of effective contracts under [ARD-023](../../decisions/accepted/ARD-023-plugin-sdk-independence.md)
- Design status: accepted ([review and acceptance](../../plugin-consolidation.md#g2-component-index-acceptance))
- Implementation status: see the [Current owner map](current-owner-map.md)
- Owner: Plugin SDK and its Harness boundary

Use this model for the independent SDK. The [Plugin catalog](README.md)
also covers Product management, installation and Worker policy. Those scopes
keep their own decisions. Follow each link to the defining section. A phase
number in a linked filename identifies its provenance.

## Responsibilities and contracts

| Task | Owner and boundary | Authoritative sections | Acceptance |
| --- | --- | --- | --- |
| Import V2 or PLC8 symbols | The facade exposes existing identities and CLI startup. It holds no approval or binding authority. | [Entry points](phase1-runtime-design.md#external-tasks-and-ownership), [compatibility](phase1-artifacts-authoring-design.md#values-and-compatibility) | [Runtime](phase1-progress.md#1b-design-acceptance), [refinement](phase1-progress.md#artifact-and-authoring-component-acceptance) |
| Interpret versioned data | Protocol owns inert syntax, values, codecs and feature rules. Harness verifies actual provenance. | [Declarations, actions and JSON](phase1-declaration-design.md#tasks-and-boundaries), [manifest and engine](phase1-offline-package-design.md#imports-and-interaction), [Theme and executable structure](phase1-wheel-design.md#responsibility-and-interfaces) | [Declaration](phase1-progress.md#1c-review-and-acceptance), [package](phase1-progress.md#1d1-review-and-acceptance), [Wheel](phase1-progress.md#1d2-review-and-acceptance) |
| Describe intent | SDK authors provider, dependency and resource values. The evaluator accepts only its own builder's result. | [Port and helpers](phase1-declaration-design.md#imports-and-api), [rejection](phase1-declaration-design.md#interaction-and-rejection) | [Declaration](phase1-progress.md#1c-review-and-acceptance) |
| Supply or consume live facets | Runtime owns the nominal provider ABI and scoped views. Product supplies separate Definition and Activation approval issuers. Component Host verifies and consumes activation approval and owns pending values until handoff. Binder owns registration commits, graph publication and graph cleanup. | [Call contracts](phase1-runtime-design.md#packages-and-call-contracts), [host interaction](phase1-integration-design.md#1e-construction-and-failure-boundaries) | [Runtime](phase1-progress.md#1b-design-acceptance), [integration](phase1-progress.md#1e1g-review-and-acceptance) |
| Read, check or materialize bytes | Artifacts owns bounded file access, immutable file sets, directory processing and inert Wheel inspection. Host installation retains custody. | [Placement](phase1-artifacts-authoring-design.md#tasks-and-component-choices), [static facts](phase1-artifacts-authoring-design.md#separate-static-facts-from-author-workflows) | [Refinement](phase1-progress.md#artifact-and-authoring-component-acceptance) |
| Compile, scaffold or run developer checks | Authoring owns compilation, Coding recipes, CLI, reports and explicitly approved conformance. | [Interfaces](phase1-artifacts-authoring-design.md#allowed-dependencies-and-interfaces), [failure rules](phase1-artifacts-authoring-design.md#interaction-and-failures) | [Refinement](phase1-progress.md#artifact-and-authoring-component-acceptance) |

## Reading the earlier designs

- The [SDK contract](phase1-declaration-design.md#imports-and-api) governs
  declaration calls. The [production fixtures](phase1-integration-design.md#1f-production-and-compatibility-fixtures)
  govern the two existing built-in callers. The earlier proposal to change
  their source and temporary imports during extraction are historical.
- The [artifact and authoring graph](phase1-artifacts-authoring-design.md#allowed-dependencies-and-interfaces)
  replaces the offline package placements, scaffold ownership and report
  callbacks in the earlier designs. Retain [directory diagnostics, exclusive writes and execution consent](phase1-offline-package-design.md#imports-and-interaction)
  and [Wheel budgets, custody and failure ordering](phase1-wheel-design.md#verification-sequence-and-failure-ownership).
  The older import diagrams cannot authorize an edge.
- Use [integration and reversal](phase1-integration-design.md#1g-local-proof-and-rollback)
  for unchanged workspace requirements. The [delivery log](phase1-progress.md)
  preserves observations at specific revisions. Changes to this index follow
  the [project review policy](../../governance-profile.md#design-review-and-evolution).
