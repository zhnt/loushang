# ARD-021: Bounded Skill Discovery And Safe Selection

## Status

- Authority: normative — Coding and Harness Resource boundary
- Design status: accepted
- Implementation status: implemented and locally verified; native Linux/Windows validation remains platform-owned
- Owner: Loushang architecture; Harness Resource owner and Coding composition adapter
- Accepted: 2026-11-30 by the implementation agent within the user's authorized task
- Tracking: [#956](https://github.com/zhnt/loushang/issues/956)

## Decision

Harness owns Skill discovery policy with a default maximum depth of six, with
root depth zero. Coding supplies explicit settings and Host boundaries without
copying the default. Project Skill roots are `.agents/skills` and
`.loushang/skills`; user roots are `~/.agents/skills` and
`$LOUSHANG_HOME/skills`. Explicit configured user resource roots retain their
Skill subdirectories. Project `skills/` is no longer a default discovery root,
as explicitly requested by the user. A warning supplies a recoverable migration
route; no files, settings, Plugin storage or history are moved automatically.

Ancestor discovery stops at the nearest Git root or explicit Host boundary,
whichever is reached first. Non-Git discovery without a boundary uses cwd.
Only the current Session settings owner supplies configuration; ancestor Skill
roots do not import ancestor settings or other resource kinds.

Depth is a declared search boundary, rather than a fatal budget failure. Native
Skills use bounded breadth-first traversal, shared entry and byte budgets,
shared ignore-work limits, bounded diagnostic detail and immutable inherited
ignore scopes. A discovered `SKILL.md` ends traversal into that directory.
Other Native resources retain their separate budget and discovery semantics.

An incomplete optional Native Skill root has no candidates, bodies, action
captures or load handles. Its precedence rank suppresses equal and lower rank
Skills conservatively. Higher complete ranks and ordinary Session operation
remain usable on first startup. Refresh must be complete before publication;
failure retains the previous generation. Cancellation, deadlines, identity or
link changes, authorization failures, unknown I/O failures and required-source
failures remain fail closed.

## Version And Authority Boundary

New discovery runs publish Catalog selection record v3 through Resources Graph
v5. Owner-native evidence binds source snapshots, root coverage, policy and the
selected Catalog fingerprint. `complete=False` retains its discovery meaning;
it is never rewritten to pass a legacy reader. The same owner evidence gates
bootstrap, projection, statuses and body consumers. Recursive owner freezing
includes the evidence. Existing source/body/receipt records retain their v2
format and exact digest, length, generation and ownership checks.

Legacy Native requests without an explicit Skill policy retain the strict v2
route. Legacy v2/v3/v4 Graph readers reject selection v3, including custom
captures. New readers also work with complete legacy snapshots. Thus the new
partial-safe selection rule cannot silently alter an old reader's contract.

Old TSV/JSON listings retain absolute paths, fields and five statuses, omitting
new suppressed records. `report-json` and the SDK report expose coverage,
observations, suppression and diagnostic summaries without loading bodies.
An unavailable explicit Skill command is consumed with a typed reason before
any model request.

## Alternatives And Consequences

Increasing only the old depth budget retains startup failure and unbounded
enumeration hazards. Treating every incomplete root as empty could promote an
unintended lower-rank Skill. Marking an incomplete Catalog complete would change
legacy guarantees. Scanning ancestor resource directories would import unrelated
extensions and settings. These alternatives were rejected.

The two Native budgets bound their respective resource kinds independently;
combined work can reach both limits. Conservative rank barriers can suppress
Skills in complete lower roots. Reports expose why. No platform execution
claim follows from path-only tests; native platform verification is recorded
separately.

## Review And Evidence

The frozen [SD-R2 plan](../../../plans/2026-11-30-skills-discovery-improvement.md)
and [three-perspective design review](../../../plans/2026-11-30-skills-discovery-reviews.md)
define the accepted requirements and verification matrix. Implementation review
and test results are recorded in the
[execution record](../../../plans/2026-11-30-skills-discovery-execution.md).
The locally adopted architecture method revision is
`0f9bd3ff51afabeaaf76cc38dff1ceb279b7d37e`.
