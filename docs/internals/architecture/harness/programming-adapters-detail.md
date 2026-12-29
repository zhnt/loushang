# 7D and 7E — Independent Arch and LSP consumers

- Authority: normative detail under [ARD-036](../decisions/accepted/ARD-036-programming-selection.md)
- Design status: accepted
- Implementation status: delivered in [#1135](https://github.com/zhnt/loushang/pull/1135), see [verification](programming-verification-review.md)
- Owners: Harness programming adapters and Coding

## Shared boundary

The [inventory](programming-inventory.md) identifies local query handling
behind a private import and a Product-owned pair of semantic tool factories.
Both are useful to an offline analysis client. Introduce an inert
harness.coding package with separate arch and lsp subpackages. Use only
public dependencies into Harness, with no import back from core or between
the two. Keep registrations, catalog IDs, grants, discovery and storage
in the Product. Retain current CLI, exports, versioned records and commands.

## 7D — Local analysis

Move the local synchronous inspection implementation from
tools.workspace.import_graph.inspection to harness.coding.arch. The existing
Coding runtime remains a compatible subclass with its own error wording.
A local client supplies an authorized workspace and owns the analyzer for
its lifetime. Never select local filesystem access as fallback for a denied
or unavailable managed facet. Session tools keep their injected workspace
port, graph and cancellation behavior. Share existing validation, scope
resolution, analyzer and bounded projection. A local summary and cycle check
on one snapshot can use one analysis and two projections. Validate all query
kinds and bounds first, recheck cancellation before returning, retain no
second graph or index. Count paths, scans, parses and reuse on a local
fixture with an unrelated sibling. Check escape, refresh, edit and refusal.
Retire only the private base and its exact private-import debt entry.

## 7E — Semantic tools

Move ordered outline and symbol factory composition into harness.coding.lsp.
A caller supplies its workspace label and an existing InspectSymbolRuntime
port at binding. Use the existing workspace factories and typed results.
Derive names and factory order together for both a second local consumer
and the Coding owner. Preserve public individual factories, exact name checks
and deferred descriptions. Creating a pack performs no queries, process
startup or discovery. The Product still owns exact registration and grants.

Recheck generation access on calls through the held consumer view. Never
cache a borrowed runtime across a change of generation. Keep actual server
selection, diagnostics and cleanup with the existing provider. Keep Session
access separate from tool access. Test a non-Coding caller with a controlled
port, exact order, forwarded cancellation and correlation, stale refusal,
and no Arch imports. Use Coding tests for real deferred activation, concurrent
demand, rollback, revocation, parent retention and cleanup retry.

## Switch and recovery

Validate each area in its own fresh process, then both together. Preserve
old workspace reads, dormant and historical eager receipts. If either switch
fails, revert its adapter and Product binding together. No data migration,
new SDK privilege, implicit network, required test route or CLI change.
