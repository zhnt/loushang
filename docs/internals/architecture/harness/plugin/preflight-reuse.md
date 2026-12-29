# 10A — Reuse within one Plugin preflight

- Authority — accepted Harness Plugin architecture, component and implementation detail
- Baseline — 4d1e71c55
- Owner — Harness resources.plugins selection
- Implementation — local Linux verification, see [acceptance and evidence](preflight-reuse-evidence.md)
- Parent — [PLC1B](plugin-declaration-foundation-plc1b-contract.md) and [declaration agreement](protocol-a.md)

## Scope and decision

The [host](../../../../../src/loushang/harness/plugin_authoring/host.py)
asks the [resolver](../../../../../src/loushang/harness/resources/plugins/selection.py)
to evaluate one plan against exact published packages. Each selected source
needs its entire reservation closure even when the Product selects one member.
A revision belongs to a package. An execution decision belongs to a subject.
Repeating a directory scan per subject does not protect a new handoff during
pure proposal assembly. A shared cache across calls would outlive the caller's
authority. Keep the present owners and use only call-local derived facts.

    Product plan + bindings + published packages
      -> resolver admission and source grouping
      -> source proposals and independent value validation
      -> executable package recheck -> existing decision lookup port
      -> unchanged outcomes, group claims and coordinator settlement

This refines internal resolver work only. All prior public surfaces, diagrams,
type identities, canonical domains, selection rules, worker and data paths,
approval and recovery obligations survive. No change to the SDK, session
index, locks, persistence, activation or Product. No index service, new
public port or alternate subject ingress. The current decision lookup
Protocol remains the sole behavioral dependency for decisions.

## Components and sequence

1. Preserve package, binding and trust set checks, lookup shape check and
   per-package revision, binding and trust admission in their original order.
   In selection.py group the existing ordered index once per package by
   (plugin ID, source descriptor fingerprint). Compute keys once per item
   for grouping, track selected keys, required omissions and unknown refs.
   Reject required omissions before unknown refs, after package checks.
   Keep only selected closures for proposals. Use original reservations in
   contribution ID order, guaranteed by PluginContributionIndex. Include
   unselected siblings, never unrelated sources. Never merge keys across
   packages. Emit in sorted source key order.
2. Index the frozen effective entries by ref once and require exact coverage
   of those closures before building subjects. Reuse the admitted trust map
   and index instance refs once for construction. Project entries, requested
   authorities and configuration fingerprint once per source for construction.
   The proposal and executable subject use the same values. Keep independent
   record validation, including recomputed fingerprints and ownership checks.
   Keep all authority ceiling and version checks, and data-only disposition.
   No new serialized fields. Keep the standalone private subject helper's
   signature and full validation for direct callers. Share only private,
   pure construction with the resolver. Never take a caller-provided
   verified flag, cache hit or alternate externally supplied projection.
3. Preserve the entry scan for each package. After building and validating
   the complete inert proposal and before **any** decision callback, recheck
   each distinct package with a selected in-process declaration once in
   sorted plugin order, using the original handle, dependency lock and binding.
   Recheck even for a single executable source. Document-only packages retain
   the entry check. No proposal or subject escapes before successful rechecks.
   Do not move any callback between validation and this barrier. A detected
   change or closed handle propagates as before, without lookup, reservation,
   activation or retry. Even when a sibling package fails, no decisions run.
   A malformed proposal may fail before this final IO check. For concurrent
   faults the first observed failure wins. A transient change restored between
   samples is not guaranteed detectable. This is no lock or atomic filesystem
   snapshot. No verification is reused across approvals, attempts or execution.
   Preserve evaluator verification and document reads at use time.
4. Keep one lookup per distinct subject digest, original diagnostic priority,
   expiry, claim/abort and finalization. Let temporary indexes die with
   construction. Never attach them to the plan, package, token or resolver.
   Failed attempts, including ones followed by Product approval or repair,
   start over. Preserve caller custody of handles.

## Verification and reversal

Use manual non-live probes outside the PR routes. Compare the same fixtures
before and after, including exact subject digests, order, document-only,
same-source peers, distinct sources, duplicate local IDs across packages,
subset closure, extra/missing configuration, denied and pending. Count tree
captures inside a single preflight separately from resolution and evaluation.
With two executable sources in a package expect two captures instead of
three. Source construction should scale with selected groups and indexed
input, excluding independent validators, sorting and hashing. Inject a
revision change before the last barrier, check no lookup or active token,
fresh retry and standalone validation. Exercise original selection,
coordinator, evaluation, architecture and compatibility checks. No timing
claim or new PR gate. Revert selection changes and manual evidence together.
No data conversion or rollback action on workspaces.
