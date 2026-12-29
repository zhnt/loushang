# 10C — Management records and owner inputs

Accepted component and detailed design, edition 1, under
[management consolidation](management-consolidation.md).
Owner — Harness Plugin management. Baseline 86e9f8be7.
[Acceptance and delivery](management-consolidation-evidence.md#10c)

## Physical owners and dependencies

The [10B guard and projection contracts](management-boundaries.md) survive.
The following replaces the flat placement of their inputs. An arrow means
a Python import, including typing and local imports. Initializers of new
subpackages are inert. Each operation still has one authority.

| Canonical owner under plugin_management | Responsibility and direction |
| --- | --- |
| model.records | Installation and revision values, strict fields and errors. No imports from management siblings. |
| model.operations → records | V1 command, operation events, outcomes and terminal codes. |
| model.updates → operations, records | Staging, migration fence and V2 command and outcomes. |
| model.journal_codecs → operations, updates, records | Existing desired transition, command and event unions, exact version dispatch and rejection. |
| fencing.gate → model, fencing.epoch → gate | Ordinary reference guards and the nominal reservation specialization, independent epoch framing. Neither imports Package or Store. |
| state.ledger → model, fencing | Desired snapshots, mutation, replay and recovery-read scope. |
| state.retirement → model, state.retirement_sets → retirement, model | Intent derivation and aggregation remain separate journals with the same owner ports, retry IDs and outcome budgets. |
| _instance.records → model, state.retirement | Instance wire invariants, family and event values. |
| _instance.page → records, state.retirement | Keep mutable rows and the source subset view together per [paging](instance-page-design.md). |

Existing _instance.identity and _instance.replay use those leaves directly.
Keep the ledger owners together with snapshot construction and capture
decoding. Extracting duplicate snapshot types would split identity checks
and wire validation. No new Protocol for a value or an object that must pass
an exact concrete identity check. The resulting directory order from callers
to providers is root, _instance, state, fencing, model. No new behavior in
the root. Route management-internal imports directly to their owners.
Leave unrelated external consumers at their existing spellings.

## Migration and compatibility

Move the eleven implementations once. Old modules explicitly re-export
the same public definitions and in-use internal names. Preserve declared
__all__ lists and the package surface. Include journal_codecs' command
alias even though absent from its list, session guard, exact ledger types
and private script imports. Use existing sdk_surface identity restoration
at the canonical definition site for original type, function and exception
metadata, preserving pre-existing identities. No runtime import finder,
wildcard facade, alias registry, new persistence or second cache. Classes
and exceptions resolved through either path must be identical. Loading
an old qualified name resolves one canonical implementation. Source file
introspection moves to the owner. Module globals for tests are patched at
their actual read site, including records, ledger and retirement_sets in
the manual Session probe. Keep public consumers and old object imports valid.

The service still checks admission before mutation and recovery. Keep the
shared intent object, exact set binding, existing lock and checkpoint rules,
operation and idempotency key pairing, security source and read-only
refusal. Loading an existing workspace must not require migration, a
preparatory scan or new index construction. No call sequence change.
Source assertions in PLC9, PLC9A1 and unified Plugin tests follow the new
owners with the same counts and predicates. Update inventory paths together.

## Acceptance evidence

Compare all imports with 10B, collapsing forwarding names to canonical
owners and checking directory and module cycles independently. Check old
exports, qualified names, signature and class identity in fresh processes,
source inventory and doc links, Ruff, mypy, management and PLC2/PLC9
tests. Exercise staged recovery, Session cursor and interruption probes,
the small-page open counts and old/new/old workspace reuse. Retain the
manual routes. Revert this stage as one unit before consumers migrate,
or revert later stages first. No journal or workspace repair.
