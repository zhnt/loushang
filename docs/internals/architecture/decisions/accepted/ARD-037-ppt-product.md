# ARD-037 — PPT as a consumer of optional programming capabilities

- Authority: normative cross-Product architecture
- Design status: accepted
- [Acceptance](../../ppt/review.md)
- Implementation status: local prototype, see [verification](../../ppt/verification.md)
- Owners: Loushang, PPT, Harness, AppHost and Coding

## Context and choice

An author wants an editable deck, including a way to revise a dense page,
or explicitly ask Coding to prepare an outline. The Phase 7 SVG fixture
proved low-level composition. A generated file with no content or layout
checks would leave the real Product decision untested. Adopt a small,
library-first Product under loushang.ppt. PPT owns outline policy, layout,
quality, repair and the bytes returned. No desktop UI, hosted PPT server,
new console entry or default model. A real operator can use the library
and a runnable local example. No changes to other Product defaults.

    Operator / composition owner
        ├── PPT document → layout → editable PPTX bytes → owner-selected sink
        ├── optional PPT programming → Harness workspace edit and process leases
        └── explicit PPT delegation → injected AppHost application client
                                         → new Coding Session → outline data

This adds a sibling Product in the system scope. It specializes
[ARD-036](../accepted/ARD-036-programming-selection.md) without displacing
its selection rules or Current diagrams. Delegation is a separate request,
never an automatic fallback. The normal document path imports neither
Coding nor AppHost, and may run without Harness. The programming path
imports no Coding, Arch or LSP. Only the host composition or integration
probe knows both Products. Use existing AppServer protocol values at the
delegation boundary. No platform package depends on PPT.

## Responsibilities and cost

Use the existing workspace facets, process owner and hosted turn protocol.
Adding a generic Harness editing package, registry, catalog or new hosted
protocol would duplicate existing owners. A single Product-owned optional
renderer dependency keeps presentation format machinery out of Coding
and the core installation. Avoid raw generated-code execution. Use a fixed
bounded layout program on user data, and send only explicit text to Coding.
The host grants independent scopes. Neither selection nor a file path
creates authority. All operations are offline unless the operator explicitly
supplies an independent hosted Coding route with its own provider policy.

[Component contracts and verification](../../ppt/design.md) define the
prototype. No new stored Session fields, imports at platform startup, PR
routes or mandatory dependencies. Revert the optional package, extra,
example and Product documentation together. Existing commands, grants,
pinned bindings and artifacts survive.
