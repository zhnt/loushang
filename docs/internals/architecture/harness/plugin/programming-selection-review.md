# Programming capability selection review

[ARD-036](../../decisions/accepted/ARD-036-programming-selection.md) at
`3fc22a307869cd72d93ffd710ee5dafb7feac71a` was reviewed independently in
three isolated contexts before synthesis under the [profile](../../governance-profile.md)
and local master `e3eee9793c5eb572191bbf88a777b464b7eeb649`.

| Reviewer | Result and disposition |
| --- | --- |
| sel_owner · responsibility | Pass. Preserve selection and Session ownership. Check disabled paths in fresh interpreters. |
| sel_edges · cohesion | Pass. Keep the existing architecture preset. Use an independent fixture or explicitly disable LSP when testing Arch alone. Identify inert records separately from implementation imports in detailed design. |
| sel_compat · recovery | Pass. Replay old workspace and binding refusals. Check historical eager receipts separately from server startup, shared runtime survival on request cancellation, cleanup retry and coexisting Sessions after rollback. |

Rechecked Coding composition sets, bootstrap, Arch activation and LSP bootstrap
tests. Eager imports in coding/composition/bootstrap.py remain a Current gap.
Existing tests demonstrate activation behavior but cannot prove import isolation.
The migration checks cover this gap. No blockers or semantic changes.
Codex root as delegated cross-scope architecture owner accepts the overall
Target for Harness, Coding and Plugin, replacing ARD-035 in full. Detailed
design and implementation remain open.
