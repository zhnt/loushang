# Skills Discovery Implementation Record

- Date: 2026-11-30
- Tracking: [#956](https://github.com/zhnt/loushang/issues/956)
- Branch: `feat/skills-discovery-956`
- Base: `d5192a624292f736857cbd8b12d31d7eac01c612`
- Accepted boundary: [ARD-021](../architecture/decisions/accepted/ARD-021-bounded-skill-discovery.md)
- Frozen design: [SD-R2](2026-11-30-skills-discovery-improvement.md), SHA-256
  `a0e500a4a7419e55d7188504fac76b81be85fb58a5b98713036060a8543db028`

## Implementation

P1–P4 are implemented and locally verified in the dedicated worktree. P0
established the v5 Graph / selection v3
boundary while preserving Source and load receipt v2. No persisted user state
is rewritten. No CI gate or remote publication is added.

The implementation includes the four native Skill roots, Harness-owned default
depth six, ancestor/Host boundaries, typed settings and SDK overrides, bounded
BFS and diagnostics, conservative incomplete-root selection, atomic refresh,
and the versioned CLI/SDK report. Project `skills/` requires migration; the
standard discovery path no longer imports it automatically. Existing explicit
legacy ResourceLoader APIs retain their prior contract.

Implementation reviews identified contract isolation, Host-boundary wiring,
typed settings, per-chunk byte accounting, incomplete optional-root handling,
observed-path identity checks, ignore memory/CPU bounds, bounded diagnostics,
and selector/authorization alias consistency. Source changes and targeted
regressions closed every reported blocker after independent reinspection.

## Independent Implementation Review

| Perspective | Reviewer | Closure |
| --- | --- | --- |
| Architecture and authority | `skills_arch_review` | AI-01–AI-06 closed |
| Product, configuration and acceptance | `skills_product_review` | BI-01–BI-05 and BF-01 closed |
| Reliability and traversal safety | `skills_reliability_review` | CI-01–CI-06 closed |

Reviewers inspected the actual implementation and regressions independently;
they did not run tests. The implementation agent executed the checks below.
Closure applies to the identified findings and reviewed scope, rather than
claiming execution on every supported platform.

## Verification

- Baseline before runtime edits: 58 passed.
- Core Catalog, source, Skill reader and Session regression: 95 passed.
- Extended boundary/config/fault/model-input regressions: 21 passed.
- Final focused discovery, real Session, CLI and migration regressions:
  **72 passed** (`final-focused.log`).
- Final full Harness: **5,293 passed, 775 skipped, 3 deselected**
  (`unit-harness-final.log`). The subsequent authorization-alias tightening
  passed the dedicated 26-case discovery suite and the final 72-case slice.
- Full Hosting: **258 passed, 199 skipped, 4 deselected** (`unit-hosting.log`).
- Mypy over affected Harness and Coding source paths: **318 files passed**.
- Changed-file Ruff, documentation validation, architecture dependency check
  and whitespace validation passed.
- The broad changed-scope run completed documentation and architecture checks,
  then stopped in Coding: **253 failed, 3,736 passed, 351 skipped,
  79 deselected, 41 errors** (`check-changed.log`). Two old project-root fixtures
  were migrated and their three resulting cases passed. Many remaining errors
  involve Linux-only managed storage, rooted I/O, journals or LMUX on macOS.
  Three representative failures were rerun against the unmodified base archive
  and reproduced (`baseline-platform.log`). This is evidence for those three
  failures, not proof that every remaining Coding failure is pre-existing.
- The complete Coding suite is therefore **not green** on this machine.
- Native execution environment: macOS; Windows/Linux execution remains for
  their owning platform checks. No live/network model tests were run.

## Evidence And Delivery

Raw execution and independent review artifacts remain outside the product
repository in `/private/tmp/loushang-skills-review-20261130/`. The base source
archive is `/private/tmp/loushang-skills-baseline-956/`.

| Artifact | SHA-256 |
| --- | --- |
| `final-source-manifest.json` (changed Python source/test/example bytes) | `5e7c219392db25617a40bf996a468786ad2c4f24227c828988dc6a306acace35` |
| `A-closeout.md` | `be18dae0a46f9c84da24d06b0281b30216cf6e26e65993a4dffaeec071551636` |
| `B-closeout.md` | `48157930f39524525b12c4d4504164b7ce7b56f0b477b0d7d2d9011ca01f8a54` |
| `C-closeout.md` | `e34fa2372aae64d1232b989a990d8670fb7d8a3c01d458df81779fe56ea46418` |

The final source manifest includes test-only Ruff formatting after the final
focused run; runtime source bytes are unchanged. The frozen SD-R2 digest above
is unchanged. The adopted local architecture-method revision is
`0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`.

Implementation was committed locally on `feat/skills-discovery-956`, in
`.worktrees/skills-discovery-956`. On 2026-12-01 the user authorized push, merge
and main synchronization. Integrating `origin/main` at `c19752eaf` required one
conflict resolution: retain Skill discovery reconfiguration while forwarding
the updated Catalog refresh adapter arguments. The integration focused suite
passed **72 tests** (`integration-focused.log`), Ruff passed, and Mypy passed
for the two affected bootstrap source files. The original source manifest
above records the pre-integration implementation, not the conflict resolution.
Remote PR/check/merge status is recorded in the delivery conversation and Git
history. No CLI installation or new CI gate is included. Native platform
verification limitations above remain applicable.

Supplementary integration checks passed: HarnessTUI **1,078**, Coding UI
**614**, and TUI render contracts **319**, together with their Ruff/Mypy checks.
The first remote run also found one Linux-only package-composition test still
writing to project `skills/`; its fixture and the two native Skill locations
in the fenced external-data integration were migrated to `.agents/skills/`.
The owning Linux CI rerun supplies execution evidence for this platform-only
case; the local macOS invocation skips it.

The subsequent Coding shards exposed old native Skill fixtures in Linux Resume
continuation/publication tests and the malformed-entry discovery test. These
fixtures, the first-input Skill-change fixture, and the native macOS Resume
fixture now use `.agents/skills/`. Local verification passed **3 tests** and
skipped **61 Linux-only cases**; the owning remote shards verify those cases.

Local Plugin discovery also treated the normal `skill_discovery_coverage`
record as an error solely because a diagnostic existed. Its report projection
now excludes only `complete_within_policy` coverage records from that partial
classification, while retaining the record itself. Catalog incompleteness,
incomplete/not-scanned coverage and other diagnostics still report partial.
The real CLI normal, malformed and budget-exhaustion paths passed **3 tests**;
Ruff and the affected report source's Mypy check passed. No body-loading or
selection authority was changed by this report correction.
