# Plugin Management 10B review and verification

## Decision on 2026-12-29

Accepted by Codex acting as the delegated Harness Plugin management maintainer
after collecting the three independent read-only reviews below. All three
examined the [architecture, components and detailed design](management-boundaries.md)
in separate contexts at 3cfdc6a47aceab356ae57fae68b91d8fc55df5c6 against
4d1e71c55. Each checked local clean method master
e3eee9793c5eb572191bbf88a777b464b7eeb649. No blockers or semantic revisions.
The decision covers internal dependency direction only. The earlier PLC2,
assembly, admission and paging decisions continue to apply.

- Responsibility and lifecycle, b10_owner, accepted. Traced command delegation,
  source sealing and lazy import ownership through application, service,
  instance_runtime and test_instance_runtime. Retain the original object
  on same-path rebinding and preserve per-import progress.
- Cohesion and dependencies, b10_edges, accepted. Independently found 224
  eager pairs and 232 distinct pairs overall. Verified the four back edges,
  nominal gate distinction and exact ledger identities. Rechecked service
  recovery with before_load and its separate preflight. Leave it unchanged.
- Compatibility and recovery, b10_compat, accepted. Traced nested read
  refusal, two-key retries and checkpoint loss against ARD-008, ARD-025
  and the journal growth path. Keep hashing outside locks for continuous
  imports and recheck the bound source under lock. Verify old v3 reuse.

Rechecked the manual observers in scripts/arch/plugin_scalability.py and
tests/coding/probe_session_lifecycle_cost.py. Keep _InstanceImport and the
effective _empty_replay call in instance_runtime, the projection lock binding
and session_index observation. Run those observers after implementation.

## Delivery

At acceptance the two module cycles remain in the baseline. Implementation
and local validation are pending.
