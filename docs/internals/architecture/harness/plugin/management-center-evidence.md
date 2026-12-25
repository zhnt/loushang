# Local Plugin management review and delivery

- Authority: delivery evidence for Coding, HarnessTUI and Harness
- Design status: not-applicable
- Implementation status: pending
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

## Independent reviews

Each reviewer assessed both [ARD-027](../../decisions/accepted/ARD-027-plugin-management-center.md)
and its [component design](management-center-design.md) at each revision.

| Revision | Responsibility and coupling | Failure and lifecycle | Compatibility and verification |
| --- | --- | --- | --- |
| 8f45e0ab3 | Decision passed. Detail blocked on literal-space matching and queued input bypass. | Both passed. Keep A2 identity through observation and cleanup. | Both passed. Protect inactive history and injected authority. |
| 274439371 | Both passed. Product supplies the name, shared controller guards all routes. | Both passed. Check controls before normalization and sanitize late failures. | Both passed. Assert no Session calls on refusal and keep longer names distinct. |

Codex accepted both revised documents on 2026-12-25 under delegated
Coding, HarnessTUI and Harness authority. No blockers remain. Scope delta
pending implementation covers the local input guard, detail queries and
fenced terminal mutation adapter. Existing Product and CLI contracts stand.
