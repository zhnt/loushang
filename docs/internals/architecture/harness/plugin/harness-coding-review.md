# Optional Harness programming adapters review

[ARD-035](../../decisions/superseded/ARD-035-harness-coding.md) candidate
`8d2347ea65a1c0dfd61170390bff129840f65168` received three isolated reviews
before synthesis under the [profile](../../governance-profile.md) and local
master `e3eee9793c5eb572191bbf88a777b464b7eeb649`.

| Reviewer | Result and retained detailed design checks |
| --- | --- |
| inside_owner · lifecycle | Pass. Coding bootstrap retains Product policy. Preserve parent resources during cleanup retry. Test historical eager bindings separately from server launch. |
| inside_edges · dependencies | Pass. Arch manifest and provider API separate the two contributions and exact facet versions. Preserve concrete generation identity. Verify import isolation independently of tool activation. |
| inside_compat · recovery | Pass. Replay old workspaces, switch refusals and legacy LSP receipts. Distinguish unchanged valid cache hits from explicit refresh and corrupt cache recovery. |

Rechecked against Coding Arch provider requirements, Arch cache tests,
LSP bootstrap and workspace compatibility evidence. These checks apply
existing contracts. No blockers or design changes. Codex root as delegated
cross-scope architecture owner accepts the overall Target for Harness, Coding
and Plugin, replacing [ARD-034](../../decisions/superseded/ARD-034-harnesscoding.md).
Detailed design, runtime verification and implementation remain open.
