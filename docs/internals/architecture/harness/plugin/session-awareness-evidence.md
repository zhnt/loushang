# Plugin selection and local browser delivery

- Authority: delivery and review evidence for Coding, Harness and HarnessTUI
- Design status: not-applicable
- Implementation status: implemented
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

Each reviewer independently checked [ARD-029](../../decisions/accepted/ARD-029-plugin-session-awareness.md)
and its [component design](session-awareness-design.md) on both revisions.

| Revision | Responsibilities (scale_resp) | Cohesion and dependencies (scale_edges) | Compatibility and recovery (scale_compat) |
| --- | --- | --- | --- |
| 999485158 | Architecture and 4D passed. Blocked 4C on incomplete coverage of deferred generations. | Architecture and 4D passed. The CLI could not distinguish partial from complete pins. | Architecture and 4D passed. Identical evidence could give contradictory answers for missing IDs. |
| 654414368 | Both passed. Exclude deferred gaps from negative inference. | Both passed. Use held references only and guard the actual command handoff. | Both passed. Recheck the view and draft at selection. |

Codex accepted the revised design as delegated maintainer for the affected
scopes on 2026-12-26. All blockers closed before implementation. A local
Linux data Wheel experiment confirmed a selected package can still be
present when the instance dimension is unknown and a disabled installation
can still report a workspace package version.

## Local verification

The opt-in checks in `tests/coding/probe_plugin_selection.py` exercise
same-label changes to content, dependency and source, hidden source details,
legacy and deferred coverage, missing installations, duplicate and mismatched
identities, a replaced workspace, command conflicts, attachments, empty
and filtered screens and narrow rendering. The management client and
Session observer each receive one request per list, info or manage action.
Only info filters the management request to the requested ID.

The Linux data Wheel probe in `tests/coding/probe_session_reload.py` uses
the local saved conversation writer, a plain terminal and a simulated
Screen runner. After a workspace update from 1 to 2, the Session still
holds 1. A pre-existing draft survives selection and a closed view cannot
deliver a command. Submitting the proposed reload reopens the same
conversation and branch, selects 2 and loads the updated Skill.
The browser lives with other Coding interactions. Only its Screen binding
lives in the fixed set of Coding UI adapters. The existing Plugin center
probe in `scripts/arch/plugin_center.py` covers local command and write
boundaries. These probes run explicitly outside automatic test discovery.
