# ARD-033 — Team environments, release tools and the Plugin center

- Authority: cross-scope Target for 6C–6E
- Design status: accepted
- Implementation status: 6C–6E implemented on Plugin lane candidates, see [verification and limits](../../harness/plugin/adoption-evidence.md)
- Owners: Plugin authoring, Coding authoring and UI, Harness CLI, management and Package Product

## Decision and user journeys

The 5D–6B workflows distribute one selected release. Teams still copy
individual digests, repeat onboarding steps and correlate policy, installed
state and Session reports by hand. A maintainer needs to share a precise
set of data releases in version control. A colleague needs to inspect the
effects, choose whether to apply them and recover after interruption.
An author needs a stable command surface over existing build, verification
and snapshot publication. An operator needs to explain why an intended
command is missing. Inputs are these requested tasks and the existing
guide and probes. There is no external user study.

Extend [distribution](../accepted/ARD-032-plugin-distribution.md),
[verification](../accepted/ARD-031-plugin-developer-verification.md) and
[management](../accepted/ARD-027-plugin-management-center.md). Preserve
[Session separation](../accepted/ARD-029-plugin-session-awareness.md),
[diagnostic evidence](../accepted/ARD-030-plugin-diagnostics.md), ARD-008
and the Plugin SDK dependency diagram. No old grammar, output, owner,
wire contract or diagram is retired. Limit project actions to explicit
local terminal use on existing fenced POSIX Coding workspaces. Target
document-only Skill, Prompt and mixed Wheels. No new executable, Theme,
GUI, RPC, agent or hosted authority.

    Maintainer or author -> Coding author CLI -> Plugin project compiler and validation
                                            -> existing signer / verification / snapshot writer
    Operator -> local Coding terminal -> Harness CLI project commands and center
                                      -> management snapshot and Session observations
                                      -> bounded local or HTTPS release selection
                                      -> existing Package Product and Desired commands

## Component boundaries

| Task and lifetime | Owner, contract and reason |
| --- | --- |
| Author release, one process | A thin Coding authoring dispatcher lets the installed CLI expose host-dependent commands. Delegate existing verbs to Plugin authoring. Reuse the existing key tool, trust decisions and static snapshot writer. Plugin SDK and offline module entry keep their present imports and installation contract. |
| Share and inspect intent, one explicit project request | A responsibility-specific package beside local distribution in Harness CLI owns the bounded declaration/lock document pair, consistency checks, typed observations, diff and orchestration. Those are terminal workflows joining multiple sources, absent from the single-release codec. Pure matching has no host handles. Keep parsing, source access and formatting separate. |
| Choose bytes | Existing discovery and team adapters own aliases, catalog, transport, artifact limits and staging. Inject only needed inspection, current workspace guard, read and change operations through narrow caller contracts. Product owns all trust decisions for capture and use. |
| Apply selected changes | Keep the existing fenced Package and management owners as sole writers of installations, operation records and Desired. Coding supplies Product adapters. Pass selection preconditions to existing owners where needed. Preserve separate Package and enablement decisions. No second transaction store. |
| Explain differences, one explicit view | Extend the existing local management center through a read-only presentation of project, distribution, management and Session evidence, with usable existing commands. Keep observation distinct from eligibility, pinned selection and actual invocation. |

Prefer immutable facts, functions and small Protocols for varying behavior.
Reuse one index per effective snapshot. Do not create a service per command,
a public runtime facade or a second registry. Harness never imports Coding.
Host dependencies stay outside the independent Plugin CLI and SDK.

## Invariants, failure and recovery

- 6C uses a portable, versioned project declaration and matching lock.
  Bind exact plugin ID, version, artifact digest, publisher expectation,
  named source and requested enablement. No tokens, private paths, keys,
  endpoint URLs or approvals in project files. An alias conveys no trust.
  Only an explicit operator action may contact named sources. Refuse
  unavailable, ambiguous, incompatible or incomplete inputs. Project
  status is offline. Existing commands ignore project files unless invoked
  for this feature. No startup, restore, first-use or close scans.
- Show the complete diff before a separately confirmed sync. Bind
  confirmation to the workspace, observed owner state, project inputs
  and selected releases. Recheck for drift at submission. Preserve
  operator and Product authority at each actual mutation. Never auto-remove
  unmanaged installations, enable unrelated entries, silently downgrade
  or substitute unsigned releases after a trust refusal. Preserve compatible
  unsigned local use under existing policy. Signed team submission remains
  mandatory for remote releases.
- Resolve once per source snapshot, visit only named inputs and acquire
  selected bytes on demand. Stage verified content privately within bounds,
  clean up and revalidate under Product custody. Cross-trust checks, current
  policy evaluation and new reads after mutations remain necessary.
  Fail closed before the first write on known plan errors. Apply in known
  order with per-operation results, stop at the first failed or uncertain
  transition, report committed progress and reuse repair or fresh planning.
  No group transaction across independent packages. One composite remains
  one revision. Repeating an already satisfied plan requires no writes.
- 6D builds once and carries the same Wheel through validation, signing,
  verification and publication. Do not put private keys into a project
  contract, argument value, output or log. Keep author keys outside
  Product and signed content subject to independent consumer policy.
  Publication creates a complete local snapshot for separate deployment.
- 6E is additive and local. Requests for remote information are explicit.
  Unknown, refused and partial observations stay visible. A held Session
  keeps its selection. Guide operators to the established enable, doctor,
  rollback, fresh Session or repair paths. No view may submit a command
  as a side effect.

## Evolution and evidence

Decline automatic workspace activation and a shared mutable package database.
Either would duplicate authority and couple ordinary startup to remote
availability. Files are portable inputs, never a replacement for user policy
or lifecycle state. Removing the new entry points leaves the existing
installations manageable. Older hosts ignore new project files. Use existing
rollback and compatible signed hosts for actual changes. Preserve prior
migration limitations.

Keep the accepted design and current implementation separate. Each stage
requires reviewed detail before code. Verify as independent author and
consumer with one build per release, exact artifacts, stale input rejection,
old workspace and command compatibility, conflict, refusal, interrupted
resume, held and fresh Sessions, actual use and rollback. Count index
builds, parsing, reads and source scope. Use existing non-live suites
and isolated manual probes without extending PR gates. The support matrix
and stage evidence record actual platform coverage, gaps and rollback.
