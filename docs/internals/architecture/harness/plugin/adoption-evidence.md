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
