# ARD-036 — Independent selection of programming capabilities

[First Product application](ARD-037-ppt-product.md)

- Authority: normative — cross-scope Target only
- Design status: accepted
- [Review and acceptance](../../harness/plugin/programming-selection-review.md)
- Implementation status: delivered in [#1135](https://github.com/zhnt/loushang/pull/1135), see [verification](../../harness/programming-verification-review.md)
- Owners: Harness, Coding and Plugin

## Decision

Replace [ARD-035](../superseded/ARD-035-harness-coding.md) in full on acceptance.
Retire its use diagram. Reuse across Products needs a one-way dependency,
but there is no separate distribution or runtime to justify a new top-level
package. Keeping all adapters in Coding forces other Products to import a
Product or duplicate orchestration. Choose an optional Harness subpackage.

    Product composition
    ├── Harness Session                         (works alone)
    └── optional programming choices            (zero or more)
        ├── edit
        ├── check
        ├── Arch
        └── LSP

    Each selected path -> existing authorization and binding
                       -> optional area adapter -> Harness public ports

These are logical choices, not new IDs, services or mandatory Plugins.
A Product may omit all imports of `loushang.harness.coding`. The namespace
has no group switch, registry, initializer effects or lifetime. Each path
works without the other three. Use minimal Protocols for cooperation.
Never silently enable a sibling. Refuse an unmet requirement locally.
Embedded declarations use Plugin public contracts. Explicit whole-task
delegation goes via AppHost to a separate Coding Product Session.

No dependency from generic Harness into harness.coding,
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

## Selection for a new Session

Products choose through their own policy. Preserve Coding composition sets,
defaults and mount semantics. An inert request grants no authority. Apply
existing selection and admission rules before activation.

| Effective choice | Allowed work |
| --- | --- |
| Omitted or disabled | No loading of that implementation, provider construction, registration, scan, index build or process. No tool exposure. |
| Selected on demand | Only permitted preparation, such as existing metadata, bindings or deferred slots. Defer demand-driven work to its existing trigger. |
| Selected always | Prepare approved bindings under existing policy. Tool visibility alone never starts a language server. |

Existing inert policy facts, shared Catalog reads and mandatory trust checks
remain available. Count only work attributable to each area, including
transitive imports. Disabled or refused paths cannot grant access through
another area. Preserve unrelated selections and existing fail-closed rules.
Selection changes affect new Sessions. Existing bindings remain pinned
subject to current authority and explicit supported Session operations.

## Composition and migration

First prove a Harness-only Product runs with the entire namespace unavailable.
Then use a local non-Coding slide fixture editing and checking generated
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
In fresh interpreters check none, each area alone, edit plus check, and
all with Arch disabled. Assert absent imports and zero attributed work
for excluded paths, including on unrelated tool use. Exercise on-demand
first use, refusal, repeated calls and cancellation. Require no repeat
parsing on valid unchanged snapshots, retaining explicit refresh and
corrupt-cache recovery. Reuse Arch activation/cache and LSP bootstrap tests. Keep all
Current diagrams and PR gates unchanged.
