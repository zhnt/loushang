# Retained revision review and delivery

- Authority: acceptance and delivery evidence for 5E
- Design status: not-applicable
- Implementation status: implemented
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

Three isolated reviews of [architecture, components and detail](recovery-design.md)
at a8290ddde944e06b660e3c1c80529007375a65d8 passed all three levels.

- recovery_owner confirmed Product ownership and update lifetime against
  product_local_wheel_runtime and package_lifecycle. Verify held Sessions.
- recovery_edges traced the one-call binding, shared guard identity and
  predecessor check in package_product. Count reads and test GC interference.
- recovery_compat checked ARD-008, inventory and GC binding history, interrupted
  handoff and stale update cases. Document the 32-choice window and rechecks.

Codex rechecked anchor_update, existing commit guards and read-only Store
access. No blockers or semantic revisions. Accepted on 2026-12-26 as delegated
Harness Package Product, CLI and Coding maintainer before implementation.
No earlier command or diagram is superseded.

## Repeated releases

Independent workspace testing exposed a second lock digest for the same
1.0 Wheel after a 1.0 to 1.1 to 1.0 journey. Revision
9b0a59c17332150049c20420c54c26fec3f9ca0c replaces the grouping rule and
verification clause only. All three reviewers passed architecture, components
and detail independently. recovery_owner confirmed request-local grouping
and unchanged Session lifetime. recovery_edges checked exact lock and
predecessor checks against package_product. recovery_compat confirmed
latest-only binding selection and distinct same-version archives against
package_gc_binding and committed_sets. No blockers. Codex rechecked the
binding ID input and accepted as delegated maintainer on 2026-12-26 before
the grouping fix.

## Current and verification

[Product observation](../../../../../src/loushang/harness/package_product/_recovery.py)
and the [terminal route](../../../../../src/loushang/harness/cli/_plugin_recovery.py)
reuse the installed POSIX application. The [support matrix](plugin-support-matrix.md)
and [operator instructions](plugin-authoring-guide.md) describe the 32-row
limit and fresh eligibility check.

The three manual [recovery cases](../../../../../tests/coding/probe_recovery.py)
passed on Linux. Real Skill and Prompt archives traversed 1 to 2 to 1 to 2
after deleting original files. Each listing exposed only the other release.
Held and fresh Session preflight content, stale tokens, custom handler and
legacy refusal passed. One observation read the binding history once. Injected
reservation, committed-set tombstone, withdrawn policy and failed physical
read prevented rollback. These injections do not exercise a concurrent
physical deletion. Six existing interrupted handoff and stale update cases
passed separately from the new observations. Independent workspace testing
also reported a resumed 5D desired commit, held 1.1 content after returning
to 1.0, and refusal of a token supplied for another plugin.

Remaining scope belongs to the 5F aggregate and 6B trust owners. Current
policy rejection is not evidence of signature or revocation handling.
