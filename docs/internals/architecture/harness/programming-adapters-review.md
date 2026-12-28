# Arch and LSP adapter review

Three isolated agents assessed both sections of [the detail](programming-adapters-detail.md)
at `5ab515f5825e569e3b194c009a5ed6926e595ccd` independently before synthesis.
Method master `e3eee9793c5eb572191bbf88a777b464b7eeb649` matches the [profile](../governance-profile.md).

| Reviewer | 7D | 7E |
| --- | --- | --- |
| de_owner | Pass. Test false-valued injected ports. | Pass. Verify stale definitions refuse use. |
| de_edges | Pass. Preserve analyzer ownership and distinct managed views. | Pass. Keep the two-method Protocol and check generation at use. |
| de_recovery | Pass. Check refresh, corruption, CLI and denied access. | Pass. Verify factory failure before publication and preserve cleanup retry. |

Reviewed local tool and managed inspection implementations, reserved tool
owner capture and LSP vertical tests. Use explicit None checks, retain scoped
views and preserve the existing registration transaction. No semantic change
or blocker. Codex root accepts both details for Harness and Coding.

## Local implementation

The 7D local inspector in harness.coding.arch reuses the workspace analyzer
and projects a summary and detailed cycles from one scan. The existing
Coding subclass keeps its public constructor. An explicitly injected
false-valued runtime no longer causes fallback. Private import debt decreased
by one. Session bindings continue to use their workspace views.

The 7E semantic pack in harness.coding.lsp pairs both identities and factories.
Coding checks the exact capture at registration, then resolves its borrowed
port per query. No server, diagnostics store or authority moved to the pack.
The combined 84-test run covered Coding LSP vertical, opt-in, provider and
fake-launcher tests plus Arch tool, provider and CLI tests.
