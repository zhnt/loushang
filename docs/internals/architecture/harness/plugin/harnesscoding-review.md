# HarnessCoding overall design review

[ARD-034](../../decisions/superseded/ARD-034-harnesscoding.md) was reviewed at
`e8dd54c5cde23026386bbd38f47af597dcaf6215` using local master
`e3eee9793c5eb572191bbf88a777b464b7eeb649` and the [profile](../../governance-profile.md).
Three isolated agents reported independently before synthesis. All passed.

| Reviewer | Evidence and disposition for detailed design |
| --- | --- |
| hc_owner · responsibility | Lines 16–41 and 45–65 separate owner lifetimes. Check cancellation after a committed edit still reports progress. |
| hc_edges · cohesion | ARD-023 and Coding scope agree. Preserve per-use checks and concrete generation identity in workspace and language server bindings. Collect local import evidence before switching, as current tests lack this package. |
| hc_compat · recovery | ARD-008 and ARD-033 remain in force. Replay historical eager receipts separately from process startup and check storage restoration and refusal of external switches. |

Recheck against tests/coding/lsp/test_plugin_bootstrap_vertical_slice.py
and tests/coding/test_workspace_storage_compatibility.py confirms these are
implementation checks under the reviewed migration constraints. No blocker
or semantic revision. Codex root acting as delegated cross-scope architecture
owner accepts the overall Target only for HarnessCoding, Coding, Harness
and Plugin. Detailed design and implementation remain open.
