# Composite document releases

[Stage A](protocol-a.md) refines matching and explicit validation. Other clauses survive.

- Authority: Phase 5F architecture, components and detail under [ARD-032](../../decisions/accepted/ARD-032-plugin-distribution.md)
- Design status: accepted revision 2
- Implementation status: implemented on the Plugin lane, see [evidence](composite-evidence.md)
- Owners: Plugin artifacts and authoring, Harness Product, Session, CLI and Coding

## Architecture and limits

Authors need to distribute related commands as a single release. The SDK
compiler already sorts many contributions and emits one declaration document.
The single-body Wheel profile, Product gate and selected declaration capture
currently discard or refuse multiplicity. Extend those contracts together.
Keep ARD-023 dependencies and ARD-031 v1 behavior. No new root SDK API,
runtime execution authority, PR check or persistent installation format.
Old software may refuse the new shape. Retain a known single release and
switch back before downgrading the host. Recovery remains at package level.

    Project v2 -> SDK package compiler -> one deterministic Wheel
    Captured files -> artifact group check -> static facts and reporting
    Product verified tree -> same group check -> descriptor admission
    Exact selected revision -> all declared pairs -> existing Session plan
    Disposable host -> one install and enable -> offline proof of each item

The Plugin layers consume no host types. Coding composes the product.
Harness owns selection, aggregate Product refusal and prepared input proof.
No source lookup at startup. One installation, selection revision, policy
decision, lease lifetime, update and rollback for the group. No per-resource
toggle. Existing conflicts between enabled packages remain Session catalog
decisions, with ambiguity refusing composition. Existing native precedence
and command availability remain separately observable. Never infer use from
selection. In-package malformed items refuse the whole group before visibility.

## File and artifact contracts

Extend init with --template bundle creating two Skills and two Prompts
using the supplied resource name as a prefix and the existing scaffold
renderer per item. Validate all names and metadata before exclusive creation.
No replacement. On partial I/O failure use a new destination. In the existing
loushang-plugin.json allow strict schemaVersion 2 with exactly pluginId,
version and resources in addition to the schema. Each of 2 to 8 entries
contains exactly kind (skill or prompt) and resourceName. Reuse v1 identity,
name and version rules. Bound composite names to 64 ASCII kebab-case
characters. Derive contribution ID as name-kind. Unique IDs across the
package and unique (kind, name) pairs. Skill and Prompt names can coincide
because their invocations differ. Reuse bounded v1 no-link reads of declared
Markdown only. Metadata remains 16 KiB. The final tree, file count and archive
budgets remain 1 MiB, 16 entries and 2 MiB respectively.

Check dispatches on one metadata capture. V2 compiles once with existing
resource factories and package(), packs one file map, inspects once and
uses existing temporary custody, failure ordering and exclusive export.
Require exact agreement on identity, version, digest and all item tuples.
Reuse v1 paths and byte output unchanged. V2 reports carry ordered item
identities and stage evidence. Identify failing item or source index where
known, otherwise a group failure. Unproven items remain unchecked. No
trusted commands or paths from unvalidated input.

Plugin artifacts owns a shared aggregate reader alongside the singular
helper. Match the complete manifest index to one canonical resources
document by ID. Check every existing inert reservation rule including
owner, kind, schema version and locator. Only document-only Skill and
Prompt contributions with canonical paths and one UTF-8 Markdown body
each. Reject duplicate, extra, omitted, unsafe, executable or unconsumed
members. No dependencies, actions, Worker, Theme, legacy or mixed authority.
Preserve singular paths and profiles. Index once per file set. Expose
immutable tuples in static validation and terminal projections. Keep old
single reports intact. Inspect and browse show every declaration, aggregate
diffs and limited collision hints without additional management queries.

## Product and use

For nonlegacy local data groups, check the same file set after verified
transfer and before Desired commit. Product additionally parses all bodies
with existing descriptor parsers, refusing diagnostics, empty content and
name drift. Keep singular acceptance intact. Revalidate each selected
reservation against the Product source trust class and owner gate. Only
the local data class admits plural Skill and Prompt. In selected revision
capture and session/_product_composition/data, flatten all verified pairs
into the existing selection plan with one instance and source trust fact
per Plugin. Keep all pairs or fail the whole composition. Reuse captured
document indexes within each verification. No per-item full plan rebuild.

Extend the existing isolated Coding smoke bridge with an explicit bundle
request carrying the expected ordered resource identities. Keep the narrow
author check callable and fixed module. Verify the returned digest, complete
ordered identity coverage, stage consistency and exit. Missing, duplicated,
partial or mismatched success refuses export. Install and enable once in one
disposable POSIX workspace. Open one archive for all expected bodies.
Use one fresh offline Session for the entire group, retaining the v1
single-invocation proof for single releases. Check all required external
identities in that Session. For each sequential invocation require exactly
one appended prepared input and a fresh snapshot ID. Rebuild that snapshot
and match the expected body in the latest user message only, on both
logical and prepared surfaces. Reject the raw command in either message.
Do not let a matching historical message count. Count one session construction
and one selection per group, alongside individual proof counts.
Stop at first failure and retain exact verified prefix with no release.
Bound process lifetime and clean scratch as in 5C. No real model traffic.

## Checks and evolution

Opt-in Linux checks cover a four-resource release, single build and parse
counts, independent installed interpreter under isolated mode, item failures,
unsupported shapes, withheld export, single-resource compatibility, name
collisions, one consumer Session using all commands, held and fresh content
after upgrade and exact rollback. Inspect, discovery, management and recovery
operate on one Wheel. Preserve earlier commands, histories and old project
readers for v1. Authenticated publishing remains for later phases.
