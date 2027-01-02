# ARD-034 — Optional programming capabilities across Products

- Authority: historical only
- Design status: superseded
- Replaced in full by [ARD-035](../superseded/ARD-035-harness-coding.md)
- [Independent review and acceptance](../../harness/plugin/harnesscoding-review.md)
- Implementation status: unimplemented
- Owners: HarnessCoding, Harness, Coding and Plugin

## Decision

A second Product should be able to edit and check a generated slide program
without importing Coding, inheriting its commands or launching a language
server. Use an optional sibling like [HarnessTUI](../../harnesstui/README.md).
Putting programming policy in Harness would couple its neutral core to one
domain. Keeping it in Coding would require each consumer to reproduce the
same adapters or import a Product.

    Product composition -> loushang.harnesscoding -> Harness public ports
                                                 -> Plugin public contracts
    Product composition -> Harness Session
    Explicit whole-task delegation -> AppHost -> Coding Product

Arrows show use. No reverse imports, Product imports inside HarnessCoding,
or dependency between the two sibling adapters. Delegation is a separate
Product request with its own Session and authority, outside this migration.

## Boundaries

- Product chooses capabilities, defaults, prompts, UI and allowed sources.
  Coding keeps its IDs, embedded manifests, exact-source grants, private
  storage mapping and compatibility entry points. Other Products need their
  own explicit bindings and grants. No inheritance of Coding authority.
- HarnessCoding owns reusable programming adapters. Start with a bounded
  edit/check flow for generated source. Group reusable Arch query and LSP
  semantic adapters separately as callers need them. Keep the root a facade.
  Compose caller-sized Protocols for workspace edits, check execution or
  queries, using existing types first. Return results or typed refusals.
  No generic registry, arbitrary shell grant or private Harness imports.
- Harness owns authorization, workspace operations, process supervision,
  Session lifetime, shared import analysis and LSP services. Plugin owns
  declaration and artifact contracts. Embedded and external describe delivery,
  independent of execution permissions. Both retain existing admission rules.
  No external executable admission or changes to the coding.base package.

## Lifecycle and migration

Product selects explicitly. Harness checks authority at use, binds only
selected providers and owns cleanup on cancellation, failure and close.
Refuse missing or revoked authority without fallback. Report any completed
edit if checking fails. Retry against revalidated inputs. Reuse one Catalog
per snapshot and existing analysis caches. No startup scans, implicit network
or new index. Start LSP only on first semantic demand.

Keep [current ownership](../../architecture-overview.md) and
[distribution limits](../../harness/plugin/plugin-support-matrix.md).
This adds a Target alongside ARD-033. No prior diagrams or decisions retire.
First prove a local non-Coding slide fixture can edit and validate without
Coding imports. Then switch Coding adapters individually after detailed
review. Keep old bindings available for pinned Sessions, preserve manifests,
digests, state paths and CLI. Refuse incompatible restoration. Roll back
new Sessions to prior bindings without rewriting stored selections.

Before each switch verify dependency edges, equivalent tool output and CLI,
legacy resume and rollback, denial, cancellation and cleanup. Count Catalog
builds and file accesses for repeated queries, unchanged files must not be
reparsed. Prove disabled paths have zero capability scans or processes.
Reuse Arch activation/cache and LSP bootstrap tests. No PR gate changes.
