# Plugin Management 10B review and verification

## Decision on 2026-12-29

Accepted by Codex acting as the delegated Harness Plugin management maintainer
after collecting the three independent read-only reviews below. All three
examined the [architecture, components and detailed design](management-boundaries.md)
in separate contexts at 3cfdc6a47aceab356ae57fae68b91d8fc55df5c6 against
4d1e71c55. Each checked local clean method master
e3eee9793c5eb572191bbf88a777b464b7eeb649. No blockers or semantic revisions.
The decision covers internal dependency direction only. The earlier PLC2,
assembly, admission and paging decisions continue to apply.

- Responsibility and lifecycle, b10_owner, accepted. Traced command delegation,
  source sealing and lazy import ownership through application, service,
  instance_runtime and test_instance_runtime. Retain the original object
  on same-path rebinding and preserve per-import progress.
- Cohesion and dependencies, b10_edges, accepted. Independently found 224
  eager pairs and 232 distinct pairs overall. Verified the four back edges,
  nominal gate distinction and exact ledger identities. Rechecked service
  recovery with before_load and its separate preflight. Leave it unchanged.
- Compatibility and recovery, b10_compat, accepted. Traced nested read
  refusal, two-key retries and checkpoint loss against ARD-008, ARD-025
  and the journal growth path. Keep hashing outside locks for continuous
  imports and recheck the bound source under lock. Verify old v3 reuse.

Rechecked the manual observers in scripts/arch/plugin_scalability.py and
tests/coding/probe_session_lifecycle_cost.py. Keep _InstanceImport and the
effective _empty_replay call in instance_runtime, the projection lock binding
and session_index observation. Run those observers after implementation.

## Delivery

Implemented locally. The guard and index ports no longer import the ledger
or inspect its stored collaborators. GC reference dispatch uses a private
nominal base without a registration table. The concrete journal selects the
exact-type fast path. Command consumers share the original union members.
No data, schema, public command, lock or CI selection changes.

### Source checks

Run scripts/arch/analyze_import_graph.py on src/loushang/harness/plugin_management
with package prefix loushang.harness.plugin_management, module granularity,
all imports, query edges and limit 2000. Count distinct source and target
pairs for the graph and all physical Python lines for size.

| Measure | 4d1e71c55 | 10B |
| --- | ---: | ---: |
| Python modules | 60 | 64 |
| Root lines | 39,425 | 39,186 |
| Total lines | 39,425 | 39,524 |
| instance_runtime.py lines | 3,190 | 2,976 |
| Eager pairs | 224 | 241 |
| All distinct pairs | 232 | 246 |
| Cyclic components, eager only | 0 | 0 |
| Cyclic components, all imports | 2 | 0 |

The old eight-module component contained gc_fence, gc_writer_epoch,
instance_guards, instance_index_projection, instance_runtime, ledger,
package_gc_reservation and package_lifecycle. The other contained application
and service. Extraction adds explicit edges and Protocol declarations.
Three root callers import _instance. It uses seven other root modules for
records, rows, codecs and source types. Grouping those callers and providers
together still shows traffic in both directions at directory level. This
slice resolves module cycles only. Root size remains a follow-up concern.

Ruff, mypy for all 64 modules and generated package dependencies passed.
Compared the declared exports and public class method signatures of the
package, application, service, instance_runtime, gc_fence and reservation
journal with the baseline. The 757-line sample matched.

### Local non-live verification

Used the managed pytest wrapper, skipped host runtime, live and TUI render
cases. For manual scripts outside tests, load tests.conftest explicitly to
register the same selectors.

- 183 management and focused architecture cases passed, including PLC2,
  the Continuity contract and the PLC9 management split. The remaining
  45 unified Plugin architecture cases also passed.
- 103 selected cases in tests/coding/probe_session_lifecycle_cost.py passed,
  including interleaved imports, lost seals, changed sources, GC, old writers
  and stable source reuse. The tiny-page observer required two opens for
  page one and one each for the next two pages.
- 49 cases in scripts/arch/plugin_scalability.py and plugin_admission_replay.py
  passed. With 4 and 32 sessions and then 32 with four changes, the forced
  first import visited 11, 67 and 83 pages. Each second run recorded zero
  pages, selection lookups and cleanup walks. No wall-clock claim follows.
- The [manual boundary probe](../../../../../tests/harness/plugin_management/probe_management_boundaries.py)
  covers shared public identities, missing and foreign gates, exact and
  derived journals, nested refusal, same-path sealing and import eligibility.
  The final GC and boundary run passed 42 cases including overlapping
  package and Session cases. It remains opt-in.
- A temporary local round trip alternated baseline, candidate, baseline,
  candidate in fresh Python processes on one ephemeral Coding workspace.
  Bootstrap coding.base once, acquire and release a distinct Session per
  process, inspect the existing index before each reopen cycle and count
  _stage_page calls. Revisions were 3, 5, 7 and 9 with 1, 0, 0 and 0 page
  stages. This tests the local v3 fixture, without customer workspace data.

Documentation checks passed. Full pre-PR Harness, platform and host runtime
validation remain outside this local run.
