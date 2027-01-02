# ARD-032 — Plugin distribution, recovery and trust

- Authority: cross-scope Target for 5D through 6B
- Design status: accepted
- Implementation status: implemented
- Owners: Plugin artifacts and authoring, Harness CLI and Package Product, Coding

A team needs to choose bytes before installation and return to an approved
revision after a failed rollout. ARD-031 ends at verified author export.
ARD-030 inspects a single file. ARD-027 accepts a mutable path. Extend these
routes without replacing any existing grammar, projection or Session contract.
The component diagram in the SDK independence decision remains effective.

    Author project -> Plugin build -> inert archive -> explicit release
    Local directory or remote catalog -> explicit query -> candidate comparison
    User selection -> exact capture -> policy -> Package Product -> Desired
    Retained revision -> fresh eligibility and policy -> same lifecycle
    Desired -> existing Session selection -> resource resolution -> evidence of use

Arrows show flow. Dependencies run from Coding composition into Harness
consumer ports and Plugin profiles. Plugin never imports either host.
Harness CLI owns requests and presentation. Coding supplies profile and
Product adapters. No source lookup during startup, restore, tool use or
shutdown. No daemon, global database, inferred update, or alternate Desired
writer. A listing is an observation. A digest binds bytes. Neither authenticates
an author. Product admission, selection and actual use require separate evidence.
Keep per-request indexes and reuse verified results until input or authority
changes. Avoid durable candidate caches and a second lifecycle journal.

5D adds local discovery and pinned submission for Skill and Prompt.
5E will project retained exact revisions from Product custody, GC, operation
and lease facts. Recheck availability, compatibility, policy and concurrent
cleanup under existing owner guards at submission. Use existing repair or
safe retry after interruption. Preserve old Session pins and report unavailable
evidence. Never recreate missing authority from version labels.
5F will extend Plugin authoring, artifact validation and Coding resource
admission as one versioned aggregate, preserving legacy reads and outputs.
Validate every contribution and group conflict before visibility, retain
item diagnostics and one package revision. Never silently drop a required item.
6A will add explicit team publication and bounded remote metadata and download
adapters to the local flow. Keep credentials outside workspace metadata, bind
origin, limit time and bytes, verify captured content and refuse incomplete
transfers. A server claim alone proves no publisher identity.
6B will bind a standard library-backed signed release to publisher, identity,
version and artifact digest. Product enforces current trust on every applicable
admission including direct writes, update and rollback. Keep durable provenance
for retained revisions. Distinguish revocation, expiry, rotation and missing
proof. Explicit local legacy compatibility cannot retry failed trust as unsigned.
Policy evaluation for existing state must work offline. Preserve ARD-008
compatibility and existing Session history.

Each later stage requires separate reviewed detail before implementation,
including migration, recovery, cost and fault tests. No expansion of Worker,
platform, network startup or PR gates. Rolling back additive discovery leaves
ordinary installs intact. Later format changes require compatible readers or
recoverable migration before rollout. See [5D design](../../harness/plugin/distribution-design.md).

[ARD-033](ARD-033-plugin-team-adoption.md) extends these routes with project intent, release tooling and center observations. Existing contracts remain effective.
