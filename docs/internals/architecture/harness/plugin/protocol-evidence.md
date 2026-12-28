# Plugin protocol and artifact review and delivery

Method e3eee9793c5eb572191bbf88a777b464b7eeb649, clean local master.
Codex integration author and delegated Plugin and affected Harness contract
owner. Independent isolated reviews collected separately before disposition.
This ledger tracks Current against each accepted stage.

## PA1

Accepted by Codex in that role on 2026-12-27 for the [architecture and
components](protocol-artifacts.md), 5d0342e008842106abdb0779945a8138f4aa9df9.
All three passed. owner traced selection.py evidence before filtering and
manifest.py initial absence. edges checked wheels/resources.py and restricted
the logical packages arrow to manifest as in the existing graph. compat
checked v2 and Worker tests, borrowed inspection streams and Product local
revalidation. Rechecked these against selection, manifest, contribution_types
and inspection. Keep v2 implicit topology and change diagnostics in A,
stream ownership in C and check compatibility exports for cycles in D.
No diagram retired. Plugin owner gaps at 3b04b716d are divergent matching
and locator semantics (A), repeated directory work (B), repeated ZIP reads
(C) and declaration and layout placement (D). Stage reviews and tests pending.

## A

[Agreement and explicit input](protocol-a.md) c24394fcf43a2d4014db5cdadf1226b0029eb05a
accepted 2026-12-27 by Codex as delegated Plugin and affected Harness owner.
All three passed. owner checked coordinator revision access and per-Skill
host checks, edges verified contribution_types and both capture branches,
compat traced V2 constraints and conformance deletion between validation
and fresh parse. Rechecked conformance.py and manifest.py. Require manifest
on that independent parse, test shadow Definitions and disappearance.
No semantic revision. Implementation and verification pending.

### A implementation

The matching and path gap is closed locally. [Typed comparisons](../../../../../src/loushang/plugin/protocol/declarations.py)
serve directory, document and Harness paths. [SDK cases](../../../../../tests/harness/plugin_authoring/test_public_sdk.py)
and [Worker cases](../../../../../tests/harness/resources/plugins/test_worker_declarations_v3.py)
cover foreign duplicates, missing entries, topology, nested roots, action
ownership, manifest replacement and numeric errors. On Linux the initial
authoring and resource Plugin suites passed 370 tests. The two files after
case additions passed 48 tests. Isolation passed 67 modules with negative
controls. The four Skill, Prompt and composite samples passed with unchanged
identity. Both composite documents round-tripped byte for byte. Removing an
item, adding a foreign same-name item or changing owner failed in both
directory and aggregate checks. Manifest decode and preflight still ran
twice. Failed shared document reads remained 1/4/8. B owns these gaps.

## B

[Directory reuse](protocol-b.md) 53214e00e606d7ae7a9ca07dfa7a74885d13fc89
accepted 2026-12-27 by Codex as delegated Plugin owner. All three independent
reviews passed. owner traced manifest entry checks before capture and indexed
capability checks. edges verified the sole internal capture caller and the
failure boundary. compat checked A mutation tests and fresh retries.
Rechecked manifest and validation paths. Inject read failure after entry
resolution and keep resource failures item-local. Verification pending.

### B implementation

[Manifest handoff](../../../../../src/loushang/plugin/artifacts/packages/manifest.py)
and [validation](../../../../../src/loushang/plugin/artifacts/packages/validation.py)
close the within-call reuse gap. Linux authoring and Plugin resource tests
passed 379 cases, including read refusal, malformed input and repair in
[test_public_sdk](../../../../../tests/harness/plugin_authoring/test_public_sdk.py).
Ruff and package mypy passed. Tracing the same two singles and 4/8-item
releases as A, each successful or malformed-document call had one manifest
capture, one decode and one prerequisite check (previously one, two and two),
one index construction and one indexed check. One shared document capture
and decode even on failure replaced 1/4/8 attempts. Errors remained 1/4/8.
One successful comparison per document performed 1/4/8 envelope checks
versus the original 1/16/64 local-ID comparisons. These count different
operations and measure growth, not wall time. No unrelated captures observed.

## C

[Static Wheel reuse](protocol-c.md) dc0004d72a320af40b1bcd77e2075a7e44a3b64e
accepted 2026-12-27 by Codex as delegated Plugin owner with Harness
verification boundary retained. All three independent reviews passed.
owner traced borrowed and owned handles, edges verified preflight permissions
and metadata budgets, compat checked dependency, profile and rejection order.
Rechecked inspection, validation and Harness plugin_lifecycle/wheel.py.
Verify threshold fallback and combined faults in addition to real counts.
Implementation pending.

### C implementation

[Inspection](../../../../../src/loushang/plugin/artifacts/wheels/inspection.py)
and [profile](../../../../../src/loushang/plugin/artifacts/wheels/validation.py)
close the small Wheel gap. Linux SDK and PLC9B Wheel checks passed 69 cases
including exactly 1 MiB and one byte over with custom budgets. On the same
Prompt, Skill and two composite samples, each physical capture stayed at
one, whole digest and ZipFile construction fell from two to one each.
Per-name traces verified exactly one open per member, totals 6/6/9/13
from 12/12/18/26. A borrowed stream remained open with only the three
metadata entries in content metadata. Against B, malformed archive, executable
composite, extra file, expansion limit, dependency, directory and invalid
RECORD kept identical codes and captured digests. Invalid RECORD still won
over a directory profile fault. The larger custom-budget path still rereads
the profile. Host extraction and admission remain separate.

## D

[Internal organization](protocol-d.md) 7eae0c1da78b7e2f804bb64da310106422324005
accepted 2026-12-27 by Codex as delegated Plugin and Harness integration
owner. All three independent reviews passed. owner traced the four layout
callers and named imports outside the export list. edges and compat traced
bytes_digest back to the codec. Rechecked document and codec source and
the Harness bridge. Share the bounded canonical encoding primitive below
both to avoid a reverse edge. Retain named helpers and document the
internal method migration. Verification pending.

### D implementation

[Current map and module counts](current-owner-map.md) records the new leaves,
legacy re-exports, internal method migration and dependency graph. All four
stage implementation gaps are closed locally. The comparison baseline is
3b04b716d. Linux CPython 3.11 only. No native Windows or macOS execution,
external publication or remote repository journey in these results.

* The SDK snapshot matched exactly, including CLI options, exports, package
  artifacts and invalid inputs. All 75 module isolation probes passed with
  negative controls. Checked old, new and Harness class and helper identities,
  canonical digests on four releases and oversize refusal on both digest and
  byte encoding. Linux Worker fixtures with zero and one dependency produced
  identical Wheels before and after. No executable was launched for that check.
* Ten [SDK replay](../../../../../scripts/arch/plugin_sdk_replay.py) and
  [workspace](../../../../../scripts/arch/plugin_sdk_workspace.py) cases
  passed, including old installation, upgrade, restoration and sealed builtins.
  [Single recovery](../../../../../tests/coding/probe_recovery.py),
  [composites](../../../../../tests/coding/probe_composite.py) and
  [trust](../../../../../tests/coding/probe_trust.py) passed including
  retained Sessions, rollback, revocation, migration failure and replay.
  Isolated subprocesses imported this candidate with local environment
  libraries. No test artifact was published.
* The combined architecture, authoring, Plugin resource and journey run
  passed 482 of 488. Three instrumentation cases now patch matching at
  its definition and the inventoried source union points to sources.
  All four passed on recheck. The other two supplemental unified architecture
  assertions failed identically on the untouched baseline. Coding workflow
  policy constructs a resolver and the offline smoke helper parses a bundle
  argument. Their owners need to reconcile those inventories separately.
  This change leaves both assertions intact. No PR gate change.

### Main integration follow-up

Both supplemental assertions above passed on the integration candidate
based on dae29e6f3. Coding's opt-in workflow now delegates both resolution
attempts to the same PluginDeclarationHost. Coding still issues the one
explicit invocation-scoped decision. The accepted token stays inside the
host as required by the [declaration contract](plugin-declaration-foundation-plc1b-contract.md).
The exact sink inventory includes the single JSON decode of the composite
argument in smoke_data_plugin_use. No check selector changed.

On Linux the two assertions and Coding workflow command and scenario
suites passed 13 cases total. The [offline replay](../../../../../scripts/arch/plugin_workflow_replay.py)
passed all 26 cases with the 6526701ad source baseline, including refusal,
disposal and reversal. These results close the two earlier findings.
