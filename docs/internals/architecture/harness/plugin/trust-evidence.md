# Trust review and delivery evidence

- Authority: 6B implementation record
- Design status: not-applicable
- Implementation status: implemented on the Plugin lane
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

Three independent reviews of [all three design levels](trust-design.md)
at 49fd4aa0cf326199b8b9048d14d6046401bdf80f were collected separately.

- trust_owner passed all levels and traced capture and acceptance order
  to _local_source_catalog and management service. Cover a failed migration.
- trust_edges passed architecture and blocked components and detail on
  Theme sharing local data class and enable omitting the revision.
- trust_compat passed all levels. Check accepted replay versus new operations
  and recovery via signed releases after failed migration.

Codex confirmed both gaps against Product shape checks and
PluginManagementCommandV1. Revision 26724192afd780b8870e9b80f3d09489f3b81738
covers shared policy, migration and resolving enable under management guards.
All three independently reassessed architecture, components and detail.
trust_owner confirmed lifetimes, trust_edges closed both findings,
trust_compat confirmed old records and idempotency. No remaining blockers.
Accepted by Codex as delegated Plugin, Coding and Harness maintainer
on 2026-12-26 before implementation.

## Current and verification

[Signer](../../../../../src/loushang/coding/authoring/plugin_sign.py),
[offline policy](../../../../../src/loushang/harness/package_product/release_trust/__init__.py)
and [Product records](../../../../../src/loushang/harness/package_product/_coding_wheel_sources.py)
implement the accepted profile. The [guide](plugin-authoring-guide.md)
and [support matrix](plugin-support-matrix.md) supersede the 6A identity
boundary. Signed snapshots are v2. Old remote lists remain observable.
All-import graphs of discovery and release_trust have no cycles.

On Linux the [independent journey](../../../../../tests/coding/probe_signed_journey.py)
used separate author and consumer homes. Skill, Prompt and two composite
versions each ran one check with export, then signing and static publication
over the same bytes. Local pinned installs and loopback HTTPS installs
reached actual persisted logical and prepared input. One injected failure
after Desired commit settled once on recovery. The original, updated
and rolled back Sessions retained expected bodies. Revocation blocked
remote download and rollback.

[Policy checks](../../../../../tests/coding/probe_trust.py) include key
rotation, wrong publisher, tampering, time bounds, re-enable, failed first
migration, signed recovery and acceptance replay. [Team cases](../../../../../tests/coding/probe_team.py)
cover transfer faults and legacy index refusal before artifact GET.
Independent external testing also reported two historical 5C releases,
four- and six-command composites and separate cryptography verification
of all four signatures. One policy capture served the four-row query.

Only local policy changes propagate. Existing pins can outlive revocation.
No production repository deployment or main branch delivery is implied.

The reader retains only the last successfully parsed policy data for
an identical byte string. Each fresh authority check reopens the file,
checks custody, refreshes time and evaluates proof again. A separate
three-plugin test observed four controlled reads and one parse, no reads
at first tool use or close. Atomic identical replacement reused the index.
Permission changes, expiry and revocation took effect immediately. A
5C Theme remained selected on absent policy or explicit unsignedLocal,
and an unlisted strict policy withheld it from new Sessions only.
