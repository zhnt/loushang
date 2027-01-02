# A · Declaration agreement and explicit input

[10A](preflight-reuse.md) refines resolver construction only. Declaration agreement and all other sections survive.

[Internal organization](protocol-d.md) replaces declaration and layout placement only.

[Directory reuse](protocol-b.md) refines only within-call handoff and document reuse.

Detail under [PA1](protocol-artifacts.md). See [ledger](protocol-evidence.md)
for status. Refines [offline validation](phase1-offline-package-design.md),
[declarations](phase1-declaration-design.md) and [aggregate checks](composite-design.md).
No other clauses or diagrams displaced.

## Typed correspondence

In protocol.declarations expose a pure single-envelope predicate and a
batch comparison. Take typed declarations and (plugin ID, reservation)
pairs. Build an immutable result with full pair-keyed declarations, exact
identity status (both lengths, uniqueness and key sets), and mismatched
keys for common entries. Preserve same-local-ID counts for directory error
mapping. No IO or product imports. Use contribution_types index schema to
require the IR. Document construction already enforces document/IR agreement.
V2 carries neither model nor configuration and the reservation fingerprint
binds the implicit topology. V3 requires exact model and Worker value.
Compare both IDs, kind, owner, both fingerprints and source kind. Document
matches_reservations additionally requires document sources. A general batch
also serves in-process groups.

Harness selection after evidence uses group identity errors before envelope
errors in reservation order, then existing selection. Worker candidate keeps
count, local Worker, executable and format errors. Authoring Resource,
Consumer Pack, Capability and Continuity single checks use the predicate
without losing owner or policy checks. Wheels and Product keep independent
document checks via the boolean API. Reject a same-name foreign extra even
when overwritten by a later local item. A composite data Wheel requires
stable manifestVersion and engine under the existing parser in addition to
Product's nonlegacy trust rule. Legacy syntax survives directory and single
readers where previously supported. Real riskpack 1.0 and 1.1 carry both.

## Directory boundary

Keep engine diagnostics before resolution. When given a capture, compare
its path, regular non-link identity, size, mtime and ctime against current
metadata at parser handoff using files facts on both capture implementations.
Report plugin_package_changed on observed replacement, disappearance or
edit. No second body read. This is a snapshot check, no ongoing lock.
Retain initial host absence, independent mount revalidation and explicit
missing input errors. Strict JSON rejects exponent overflow as nonfinite
field value and wraps interpreter numeric ValueError as invalid JSON after
specific syntax and constant handlers. Preserve valid encoding and limits.

Revision root (directory containing plugin.json or logical manifest prefix)
anchors document, in-process Definition, Worker and Resource locators,
including approved conformance execution. Keep packageRoot validation,
legacy discovery and output metadata. Never search both. A subdirectory-only
locator may now fail where static validation disagreed with revision access.
Conformance still requires explicit approval and independent resolution.

Use document-local comparison, preserve reservation order, existing missing
or ambiguous local ID diagnostic, then envelope and resource checks, then
exact-set diagnostics in first successful document order. B owns failure
reuse and manifest decode deduplication. Compare managedSkillActions true
on each reservation with actions.json beside that Skill. Reject non-Skill
claims, missing declared and present undeclared actions with item diagnostics.
Keep existing feature, script and document errors and final unused feature
check. No inferred action permission. Preserve previously diagnosed errors
in relative order.

Exercise missing, extra, foreign, topology, version and config differences,
root-only, subdirectory-only and conflicting paths, captured changes, numeric
failures, action swaps, legacy and stable data, approved conformance and
Harness refusals. Rollback uses PA1 and retains all existing bytes.
