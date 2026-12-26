# Plugin visibility and diagnostics delivery

- Authority: review and delivery evidence for Coding, Harness and Plugin
- Design status: not-applicable
- Implementation status: planned
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

Three independent reviewers examined [ARD-030](../../decisions/accepted/ARD-030-plugin-diagnostics.md)
and the [component design](diagnostics-design.md) at bad8bd96ae986de3322504d2e9d440209463790b.
All passed both documents without blockers.

| Reviewer | Scope and evidence | Disposition |
| --- | --- | --- |
| diag_owner | Responsibilities across held manifests, management projection and author validation | Check matching resource labels and preserve older pins. |
| diag_edges | Cohesion and imports at Session selection and artifact validation | Separate optional observer and narrow CLI-owned candidate contract. |
| diag_compat | Compatibility and recovery across scope checks, capture and old providers | Preserve info on missing evidence and distinguish read refusal from uncertain writes. File no-follow checks apply to the final component where supported. |

Codex accepted both designs on 2026-12-26 as delegated maintainer for
the affected scopes before implementation. Existing ADR and package
boundaries remain effective.
