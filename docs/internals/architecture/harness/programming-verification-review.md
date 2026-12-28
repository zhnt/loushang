# 7F independent review

[Verification matrix](programming-verification.md) at
`7a78f660abd6623518596bb363a7217d721d463f` received three isolated reviews
under the [profile](../governance-profile.md) and local master
`e3eee9793c5eb572191bbf88a777b464b7eeb649` before synthesis.

- f7_owner passed. Monitor both adapters, unselected work and both-enabled Sessions.
- f7_edges passed. Use separate processes for the individual and combined slide flows.
- f7_compat passed. Distinguish historical-mode replay, actual cross-version
  recovery and activation rollback from release rollback.

Rechecked the existing selection, slide and receipt fixtures. These are
verification obligations, with no new runtime contract. Codex root accepts
the matrix on behalf of Harness and Coding. No blockers or semantic revisions.

## Local verification

Base source is `8a1e2bb28`. The inventory worktree `56f8bae5c` has identical
Product code. The combined fixture branch includes selection `81511899f`,
slides `43a4e6909`, Arch `479b9b586`, LSP `cadccd37f` and explicit metadata
annotations. The following Linux probes are manual. Run each node separately
through scripts/dev/run_pytest.py with the worktree src first on PYTHONPATH,
the private runtime directory and the normal non-live selectors.

| Probe under scripts/arch | Observation |
| --- | --- |
| programming_selection.py | none, arch, lsp and both passed in fresh interpreters. No excluded implementation imports or ProcessHost starts. All four recorded four Catalog composition calls during startup and zero extra on repeated listing and a real read. These counts include distinct policy projections and validation. They do not measure four scans. |
| slide_consumer.py | none, edit, check and combined passed with the programming namespace blocked. Generated and verified one SVG. No installed PPT Product or independent authority for edit alone is implied. |
| arch_consumer.py | Summary plus detailed cycles read two selected files and parsed both in one scan. Two warm hits, no additional parse. Changing one file added one parse, explicit refresh added two. No sibling reads. False-valued injected denial propagated without constructing a local analyzer. |
| semantic_consumer.py | Both tools preserved ordering, signal and correlation. A stale held tool was refused. Failing the second factory published nothing. Controlled semantic port only. |

For release replay use a new mode-0700 directory named programming-replay.*
as PROGRAMMING_REPLAY. Run programming_replay.py nodes seed, upgrade, rollback
with the same directory, respectively from old, candidate and old worktrees.
The probe checks which source tree is actually imported.

## Static scope

The subsystem analyzer measured 221 distinct internal Harness edges and no
cycles. Only coding to tools and coding to workspace are new. No edge points
back into coding. The expected dependency list records these exact edges.
No required check, trigger, route or critical assertion changed.
The private-import ratchet drops the obsolete local Arch base entry.

Two supplementary checks expose pre-existing issues. The 7A comparison
found the same eight private import violations in authoring, UI and workflow,
with no additions. The pre-adapter 7B graph already lacked the expected
plugin_authoring to worker edge. The current worker wheel compatibility
module imports Plugin artifacts. Retain the critical assertion for separate
owner review. No unrelated Product or Worker behavior was changed.

## Replay and regressions

All three replay stages passed on Linux with Arch enabled and LSP disabled.
The inventory revision seeded the workspace. The candidate reopened the
original Session and created another. The inventory revision then reopened
both and created a fresh Session. Each resume retained the original bytes
as a prefix and hit the private graph cache. The separate selected-revision
and private-cache resume regression passed on the candidate.

The 7E non-live Arch CLI, tool, provider and LSP opt-in, bootstrap, provider
and fake launcher selection passed 84 tests. Candidate architecture
documentation passed 10 checks. Ruff and mypy passed for the 27 changed
source files. Counts from overlapping selections are reported separately.
This local evidence excludes live providers, other operating systems and
a full remote PR run.

The broader non-live selection at 7B passed 324 tests in 1702.99 seconds,
covering Arch, LSP, bootstrap, composition choices and workspace compatibility.

## Delivery

[Plugin integration](https://github.com/zhnt/loushang/pull/1134) and
[main](https://github.com/zhnt/loushang/pull/1135) passed the existing
quality gate, each with 36 successes and seven skips. Source b76697a01
includes the corrected catalog references. The two supplementary baseline
failures above are tracked separately in [8A](plugin/consumer-boundary-review.md).
