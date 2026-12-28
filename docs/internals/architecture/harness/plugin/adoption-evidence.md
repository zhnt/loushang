# Team adoption reviews and delivery

Local method e3eee9793c5eb572191bbf88a777b464b7eeb649 on clean master,
matching the project profile. Codex is integration author and delegated
Plugin, Harness and Coding owner. Three isolated reviewers returned findings
separately before disposition. Baseline 7e4a5b501, after main PR #1129.

## Architecture and components

[ARD-033](../../decisions/accepted/ARD-033-plugin-team-adoption.md)
accepted by that role on 2026-12-27. All three passed candidate
638fcf58687110027fbda0dc5ba675b1a1387a48. No changes to meaning.

- team_owner verified Package and Desired lifetimes and identified first
  signed capture as a durable boundary even when admission later fails.
- team_edges verified SDK isolation, existing CLI bindings and identified
  missing predecessor checks and structured results in PinnedChange.
- team_compat verified old workspace and recovery constraints including
  partial changes, stale views and Session comparisons.

Rechecked _coding_wheel_sources, package_lifecycle, _plugin_center,
plugin_management, the author entry point and project support matrix.
Carry predecessor checks and partial outcomes into 6C, offline import and
G9 evidence into 6D and scope, read-only behavior and missing evidence into
6E. The acceptance covers Target, with implementation and verification
pending at each stage. No previous rule or gate is retired.

## 6C

Detailed design and components accepted by the same delegated owner on
2026-12-27 before implementation. Same method revision and isolation.
All three passed f77c09aaadd6102fdc60801cef1017ead1e9762f unchanged.

- env_owner verified capture order, vacancy and update anchor lifetimes.
- env_edges verified the caller port, non-data refusal, Desired comparison
  and separate staging for unsigned local releases.
- env_compat checked ARD-008, signed history, retry, old workspace and
  confirmed prefix reporting.

Rechecked team staging, ReleaseBindings, package_lifecycle,
_plugin_recovery and Desired submission. Use serial staging for multiple
members, reject leftover unsigned sidecars and retained source collisions,
carry exact predecessor into the anchor and verify the resulting state.
No design blockers or semantic amendments. Evidence below tracks delivery.

### Environment evidence

[Opt-in Linux journeys](../../../../../tests/coding/probe_project.py)
passed both local document kinds and both the signed team set and
invalid-file cases. Separate author and consumer homes shared only the
file pair and public trust input. The controlled HTTPS fixture observed
one index and two Wheel GETs for a two-package sync, one catalog parse
and two binding indexes for the empty and first captured catalog even
through enablement and rechecks. After interruption the next sync fetched
only the remaining Wheel. A matching plan needed no source. Each local
plan decoded the file pair once. Revalidation still reads project bytes
and Product state, updates policy time and verifies trust.

Observed stale confirmation after configuration, index and Desired drift,
refusal before installation for a corrupt second Wheel, revoked keys,
malformed and incomplete pairs, downgrade refusal, disable before update,
held and fresh Session contents, and a lost update acknowledgement after
Desired commit followed by normal Session recovery. No live repository
or provider. No cross-package atomicity, automated rollback, trust grants,
unfenced writes or Windows enablement. Author and center work remains.

## 6D

The delegated authoring, Coding and Harness owner accepted detailed
design and components a96399aad6d1d5188d8cccd6d1f82a103d7b41d9 on
2026-12-27 before implementation. Same method revision and three isolated
passes. No semantic revisions or blockers.

- author_owner checked check_project custody, signing order and consumer independence.
- author_edges checked SDK isolation, G9 and the publication dependency.
- author_compat checked older entrypoints, refusal and cleanup behavior.

All three identified the need to preserve the detached proof after
temporary cleanup. Rechecked catalog.publish and read_proof. For new
signed author publication exclusively copy that verified proof beside
the Wheel before committing the index. Test standalone verification and
republication after release exits. Keep legacy snapshot output unchanged.

### Author evidence

On Linux built and installed a local package with the new console script
into an isolated interpreter. Both exact G9 inventories passed, including
the non-product classification. [The three opt-in author
journeys](../../../../../tests/coding/probe_author_release.py) passed.
The installed script released a Skill, verified the published copy after
scratch cleanup and published again alongside a separately checked Prompt.
The composite check observed one metadata read, one build, one signing
operation and identical digests for signing, publication and the v2 index.
The existing disposable check compared the observed Product digest and
resource use before signing.

Checked old validation output, protected file mode, key and signature
no-replace, refused publication without proof, redaction, wrong and revoked
keys, changed input, syntax and operational statuses. A failed source
check did not invoke signing. Local publication only. No credential
deployment or external host. Reinstall to use the new command binding.
The team management view remains a separate step.

## 6E

The delegated Harness CLI and Coding interaction owner accepted the
design and components on 2026-12-27 before implementation. Three independent
passes on a325601541466283f01c4289f21603259f301131 under the same local
method and profile. No design blockers or revisions.

- center_owner checked scope lifetime and verified the control path for
  a selected-member read and stable Session pins.
- center_edges checked caller-owned read scope, one set of indexes and
  typed comparison without a second CLI projection.
- center_compat checked unfenced workspaces, unavailable sections and
  refusal under revoked trust including held and fresh Sessions.

Rechecked dispatch_center, Session diagnostic groups, FencedProduct and
the data catalog. Use only the first catalog observation to locate a
selected member. Verify at most one inert read in detail, none in overview,
and preserve the existing draft authority and unavailability behavior.

### Center evidence

[The opt-in Linux handoff](../../../../../tests/coding/probe_team_center.py)
used the installed author program, separate author and consumer homes and
a local TLS repository. Four individual release commands built a Skill,
a Prompt and two revisions of a mixed group. The same Wheels passed
verification and were published together. Initial plan and sync used
two index reads and three member reads. The update used two index reads
and only the new group. No more repository reads occurred during views,
rollback or Session use.

Actual commands were checked against new model input records and rebuilt
logical input and prepared payload, including every resource before and
after upgrade and after rollback. Held Sessions still used their original
commands. The first test expected Skill before Prompt in the display.
Both kinds were present. Corrected the probe to assert the four exact
commands and count independently of ordering. The entire journey then
passed. Overview performed zero Wheel inspections, detail performed one,
and revoked trust stopped inspection. The offline probe observed one
pin observation and index, one Desired binding, one release binding
index, one policy observation, one read per alias registry and one file
pair read. Invalid inputs left other evidence visible. Workspace change
discarded the result. Empty legacy view created no state. Draft-only
actions and existing browser, selection and diagnostics probes passed.

All three designs now have candidate implementations. Delivery remains
scoped to lane/plugin. No remote deployment, Windows parity, automatic
activation, historical use inference or permission changes. Prior stages'
remaining work statements describe their own delivery point.
