# Distribution review and delivery

- Authority: review evidence for Plugin, Harness and Coding
- Design status: not-applicable
- Implementation status: implemented
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

Three isolated reviewers independently passed both [ARD-032](../../decisions/accepted/ARD-032-plugin-distribution.md)
and [5D components and detail](distribution-design.md) at
7c5e2c4247a26e53a75ef3f8b404d7839d38349b.

| Reviewer and scope | Evidence and disposition |
| --- | --- |
| distribution_owner, lifetime | Checked product_binding and package_lifecycle.change_terminal. Keep scratch through return and operation recovery with Product. ARD-027 path redaction remains on old routes and errors. |
| distribution_edges, dependencies | Checked _plugin_center ports and package_product revision mapping. Preserve custom binding isolation, conditional digest evidence and one management read. |
| distribution_recovery, compatibility | Checked ARD-008, fenced owner, registry replacement and late scope failure. Verify legacy refusal, damaged registry isolation and operation evidence after cleanup failure. |

Codex rechecked these boundaries against the terminal route, management
projection and source capture. No blockers or semantic changes. Accepted
as delegated Plugin, Harness and Coding maintainer on 2026-12-26 before
implementation. Later stage details remain open for separate review.

## Replay correction

After initial implementation, inspection of _existing_capture exposed a
missed original_source equality requirement. A random temporary path would
prevent replay. Revision 83ea60db6a839b33613ec3ff4851f629579e6ea1 replaces
only the submission section and its verification in the same design.
All other sections and ARD-032 remain effective. Three separate rechecks
passed both documents before this correction was implemented.

- distribution_owner confirmed Product owns one captured body and its publication.
- distribution_edges traced the optional pin through existing POSIX capture.
- distribution_recovery verified same-path retry and refusal on path or digest conflict.

Codex checked the read, lookup and journal ordering and accepted revision 2
as delegated Plugin, Harness and Coding maintainer on 2026-12-26. The
scratch cleanup check is retired with temporary submission custody.

## Current and remaining work

[Terminal discovery](../../../../../src/loushang/harness/cli/_discovery/)
uses the local Coding inspection binding and one management observation.
[Product capture](../../../../../src/loushang/harness/package_product/_local_source_catalog.py)
checks selected bytes ahead of durable source publication. No predecessor
contract is displaced. ARD-027 direct paths, ARD-030 inspection and ARD-031
export remain available. The [guide](plugin-authoring-guide.md) and
[matrix](plugin-support-matrix.md) cover POSIX local use. Mounted directories
use ordinary local file APIs and may block while offline. No native network
or publisher trust claim. Product recovery, aggregate authoring, remote
publication and trust remain with the respective 5E through 6B owners.

Independent workspace verification reported 5C baseline 6168020c6 with
Chinese Skill and Prompt documents and persisted conversation history,
then 5D revision 2 implementation. Three names for two directories required
two directory scans and one open per Wheel across three files. Conflicting
same-version content was visible. Incorrect digest refused and retained
1.0. Prepared input still used 1.0 in held Sessions and 1.1 in new Sessions.
The saved conversation resumed offline without registry access or traversal.
This supplemental observation is separate from the repository probes.

## Local verification

On Linux the managed offline run passed 24 cases across
[distribution](../../../../../tests/coding/probe_distribution.py),
[terminal management](../../../../../scripts/arch/plugin_center.py),
[diagnostics](../../../../../tests/coding/probe_plugin_diagnostics.py)
and [selection](../../../../../tests/coding/probe_plugin_selection.py).
The disposable author subprocess used the installed 5C interpreter environment.
The consumer and capture ran against this worktree. Both document kinds used
real checked exports, explicit install, enable and update, and old and fresh
Session preflight. Additional probes exercised replacement before and after
capture, stable replay identity, one management read, offline removal,
corrupt state preservation and custom handler isolation. Nine changed
source modules passed focused mypy. No remote publisher, Windows or
untrusted mount guarantees follow from this run.
