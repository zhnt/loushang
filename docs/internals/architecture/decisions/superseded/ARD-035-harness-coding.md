# ARD-035 — Optional programming adapters inside Harness

- Authority: historical only
- Design status: superseded
- Replaced in full by [ARD-036](../accepted/ARD-036-programming-selection.md)
- [Review and acceptance](../../harness/plugin/harness-coding-review.md)
- Implementation status: unimplemented
- Owners: Harness, Coding and Plugin

## Decision

Replace [ARD-034](../superseded/ARD-034-harnesscoding.md) in full on acceptance,
including its sibling diagram. Reuse across Products needs a one-way dependency,
but there is no separate distribution or runtime to justify a new top-level
package. Keeping all adapters in Coding forces other Products to import a
Product or duplicate orchestration. Choose an optional Harness subpackage.

    Product composition -> Harness Session and admission
    Product-bound adapter -> loushang.harness.coding.<area> -> Harness public ports
    Embedded Plugin declaration -> Plugin public contracts
    Explicit task delegation -> AppHost -> separate Coding Product Session

These are use edges. No dependency from generic Harness into harness.coding,
including root re-exports or implicit registration. No Product, HarnessTUI
or private Harness imports inside the subpackage. Delegation remains separate
with its own authority. No Product inherits Coding grants.

## What is a Plugin?

| Identity | Owner and purpose |
| --- | --- |
| loushang.harness.coding.arch | Optional Python package for reusable bounded analysis queries against a caller-supplied authorized analysis port. No manifest, registration, provider identity or lifecycle of its own. |
| coding.arch.default | Existing embedded Plugin distributed with Coding. Its manifest and entry point stay with the Product. It contributes a Provider and Tool Pack. |
| coding.arch | Capability ID. Harness binds the selected Provider to the Session and exposes only requested facets. |
| inspect_import_graph | Coding tool. Its Product adapter translates tool input and presents results. |
| loushang.coding.arch | Product binding and existing CLI/import compatibility surface. |

Apply the same split to LSP semantic queries and coding.lsp.default.
Products own selection, prompts, allowed sources, exact grants and private
storage mapping. Plugin owns declarations and artifact contracts. Embedded
and external describe distribution only. Keep existing admission limits,
coding.base and the [support matrix](../../harness/plugin/plugin-support-matrix.md).

## Composition and migration

Start with a local non-Coding slide fixture editing and checking generated
source without importing Coding or activating Arch or LSP. Use small caller
Protocols for authorized edits, checks or queries and existing concrete
identity records. Add a subpackage only for demonstrated shared behavior,
never just to forward a call. No new registry, index or shell authority.

Harness retains workspace, analysis, cache, process and Session ownership.
It checks authority at use and cleans up on cancellation, failure or close.
Refuse missing or revoked authority without fallback. Report committed edits
even on check failure or cancellation. Revalidate before retry. Reuse the
Catalog per snapshot and existing parse caches. No startup scans or implicit
network. Start servers on first semantic demand, preserving old eager bindings.

After detailed review switch adapters individually. Keep existing manifests,
digests, paths, commands and old bindings for pinned Sessions. Reject
incompatible restoration. Roll back new Sessions to prior bindings without
rewriting stored selections. Verify imports, equivalent results, legacy
resume, refusal, cleanup and rollback before switching. Count builds, parses,
file accesses and processes for repeated, changed and disabled inputs.
Require no repeated parsing on unchanged snapshots and zero disabled scans
or launches. Reuse Arch activation/cache and LSP bootstrap tests. Keep all
Current diagrams and PR gates unchanged.
