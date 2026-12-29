# 10A preflight review and delivery

[Architecture, component and detailed contract](preflight-reuse.md)
under PLC1B. Baseline 4d1e71c55, local method master clean at
e3eee9793c5eb572191bbf88a777b464b7eeb649.

## Acceptance

Three isolated reviewers examined 70b3f23a2a6c2049ca1a9aa8c63db5d90f82fd60
independently. Collected all findings before synthesis on 2026-12-29.

- a10_ownership passed the call-local lifetime. Keep temporary indexes
  off the active token and re-enter admission after an issuer decision.
- a10_dependency passed dependency direction and the existing lookup
  Protocol. Check shared local IDs across packages and document-only
  selection. Do not generalize construction counts to public value checks.
- a10_compatibility passed failure and recovery contracts. Check exception
  identity, authority ceiling, invalidated current selection, a late failure
  on the second package with zero callbacks and fresh retry.

Rechecked reservation ordering, proposal validation, private helper callers,
the resolver catch boundary, binding path resolution and the host approval
retry. Rechecked separate evaluator and coordinator use-time checks. No
blockers or semantic revisions. Codex as delegated Harness Plugin maintainer
accepts this internal refinement. No other diagram or authority changes.
The gap at acceptance is repeated grouping, projection and per-executable
package verification within a single proposal.

## Local implementation

The [resolver](../../../../../src/loushang/harness/resources/plugins/selection.py)
admits all packages before grouping their ordered reservations. It computes
one closure and one configuration projection per selected source, preserving
unselected siblings in the same package. The private single-subject entry
still checks the package and binding on every call. All executable packages
pass the final revision and binding checks before the first lookup.

The following are counts per preflight on Linux with a directory-backed
revision. Counts exclude publication, independent evaluation and subsequent
calls. The first three rows use the selection fixtures. The last two use
the distinct-source sample in the [manual probe](../../../../../tests/harness/resources/plugins/probe_plugin_preflight.py).
The baseline is 4d1e71c55. The same construction was measured in both trees.

| One package | Tree captures before → after | Configuration projections before → after | Decision queries before → after |
| --- | ---: | ---: | ---: |
| Document | 1 → 1 | 1 → 1 | 0 → 0 |
| Two contributions, one executable source | 2 → 2 | 2 → 1 | 1 → 1 |
| Two executable sources | 3 → 2 | 4 → 2 | 2 → 2 |
| Eight executable sources | 9 → 2 | 16 → 8 | 8 → 8 |
| 32 executable sources | 33 → 2 | 64 → 32 | 32 → 32 |

Counted revision tree capture, configuration projection and lookup calls
inside resolver preflight. Ten observed lookup digests in the small cases
matched in order across versions. All 40 pending subject digests in the
larger samples matched as sorted sets. Only the temporary source identity
was normalized for those comparisons. The manual probe separately checks
unmodified subjects against the independently checked single-source entry.

### Checks

Run the manual sample with checkout src and root on PYTHONPATH using
the repository's managed runner and its local test storage conventions.

```sh
.venv/bin/python scripts/dev/run_pytest.py -c pyproject.toml --skip-host-runtime -m 'not live and not tui_render_contract' -q tests/harness/resources/plugins/probe_plugin_preflight.py
```

All 16 cases passed. Two initial fixture issues were corrected. The
document-only selection must exclude unrelated configuration, and the
Product witness mock must explicitly declare its currentness method.
On replacement or closure of the last package handle, the original
revision error code and path survived. No approval lookup or active token
preceded successful revalidation. Restoring the path allowed a fresh
attempt. Two packages sharing local IDs and source fingerprints produced
two decisions. An invalidated Product-selected handle refused on its
second currentness check without recapturing bytes. Missing configuration,
authority ceiling, missing required and unknown references retained their
specific diagnostics.

- Selection, resources/plugins and plugin_authoring suites passed 381 cases,
  including four instrumented selection cases counted once.
- Execution approval journal and resume, component hosts and Coding P3
  composition passed 114 cases with two skips. Unified Plugin architecture
  passed 55. The selected AI suite passed 951 with seven deselections and
  90.53% coverage. Ruff, selection mypy and generated package facts passed.
- No Worker smoke file, live tests, non-Linux verification or full pre-PR
  run here. The probe remains manual. No CI rules or selectors changed.

### Limits

The repeated construction and per-source scan gap is closed locally.
No end-to-end startup speed claim follows. Independent proposal and group
checks still verify ownership and fingerprints and may traverse collections
again. A Product-selected snapshot checks currentness without a directory
walk. The final barrier moves the moment at which concurrent changes are
observed. It does not provide an atomic snapshot. Execution and subsequent
preflights retain their own validation.
