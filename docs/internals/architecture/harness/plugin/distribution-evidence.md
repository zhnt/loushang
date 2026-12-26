# Distribution review and delivery

- Authority: review evidence for Plugin, Harness and Coding
- Design status: not-applicable
- Implementation status: pending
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
