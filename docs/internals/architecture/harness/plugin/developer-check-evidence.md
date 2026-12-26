# Plugin developer verification delivery

- Authority: review and delivery evidence for Plugin, Coding and Harness
- Design status: not-applicable
- Implementation status: implemented
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

Three independent reviewers checked [ARD-031](../../decisions/accepted/ARD-031-plugin-developer-verification.md)
and [the component design](developer-check-design.md) at both revisions.

| Reviewer | 02034e40c | 22e002eb4 |
| --- | --- | --- |
| dev_owner, responsibilities | Blocked both. Support matrix and smoke implementation assign admission, selection, usage and evidence to different owners. Missing release decision on cleanup failure. | Passed both. Existing Product and Harness owners retained. Recipe owns scratch and export. |
| dev_edges, cohesion and dependencies | Passed both. Use complete Wheel facts, validate child status and digest in the adapter. | Passed both. Process boundary preserves ARD-023. |
| dev_compat, compatibility and recovery | Passed ARD. Blocked detail on absent evidence, cleanup and error precedence. Check metadata limits before creating files. | Passed both. Verification failure leaves Product steps unchecked. Keep proven prefixes, preserve first failure and refuse export on cleanup failure. |

Codex accepted both designs as delegated maintainer for these scopes on
2026-12-26 after all blockers were closed and before implementation.

## Implementation verification

The local Linux probe in `tests/coding/probe_developer_check.py` created
independent Skill and Prompt projects, edited Markdown, ran the installed
offline Product verifier and checked the exported digest, one inspection,
scratch removal, unchanged source and untouched caller home. A separate
command-line trial verified temporary-only Prompt use and the exported
Skill digest independently. The installed Product smoke entry is unchanged.

Fault probes checked source links, invalid metadata, one compilation,
exclusive output, mismatched artifact and child digests, invalid JSON,
contradictory exit, timeout, setup failure, selection and use refusal, and
cleanup failure with and without a prior error. These probes run manually.
The manual isolation inventory now names both new commands and all ten
old commands. The isolation script verified all 66 modules and negative
controls. This evidence applies to local POSIX smoke only. It does not
establish live execution or admission in any destination workspace.
