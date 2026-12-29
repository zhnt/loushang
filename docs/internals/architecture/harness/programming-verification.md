# 7F — Verification of optional programming capabilities

- Authority: normative verification under [ARD-036](../decisions/accepted/ARD-036-programming-selection.md)
- Design status: accepted
- Implementation status: delivered in [#1135](https://github.com/zhnt/loushang/pull/1135), see [evidence](programming-verification-review.md)
- Owners: Harness and Coding

Verify the combined revision manually with the managed non-live wrapper.
Use one fresh interpreter per isolation node. No new gate or production
instrumentation. Verify static dependency direction separately from imports.

| Consumer | Selections and evidence |
| --- | --- |
| Harness-only | Block the programming namespace. Exercise the workspace graph without Coding. |
| Slides | Read back the edited program and verify SVG content, denial, cancellation, revalidation and stale lease. |
| Coding | None, Arch alone, LSP alone and both. Observe imports, tool exposure and unrelated reads. Trace Catalog composition and process launches. |
| Analysis client | Count reads, scans and parser calls for bounded queries and edited or refreshed inputs. Exclude unrelated siblings. |
| Semantic client | Check order, factory refusal, correlation and stale captures. Use existing fake-server integration for concurrent startup and disposal. |

For Coding, check effective settings and actual Session tools separately.
Omitted implementations must never load, including through indirect paths.
Ordinary reads and repeated tool listings on a held snapshot must add zero
Catalog builds. Instrument existing build entry points and verify observation
at startup. No server launch on unrelated work. Measure work counts instead
of a timing threshold. Retain admission, trust and per-use grant checks.

Reuse equivalent regressions with source provenance. Include pre-existing
workspace and CLI behavior, composition receipts, activation rollback and
retry cleanup. Report platform limitations and baseline failures separately.
A regression blocks claiming verification. Revert the affected binding and
adapter together before any rollout if compatibility cannot be restored.
