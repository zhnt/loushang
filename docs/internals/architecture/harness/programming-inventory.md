# 7A programming capability inventory

Descriptive Current at `f1d9ea3ea`. [ARD-036](../decisions/accepted/ARD-036-programming-selection.md)
owns the migration boundary. Paths below are relative to src/loushang.

| Flow | Existing owner | Boundary to preserve |
| --- | --- | --- |
| Selection | coding/composition/sets.py and bootstrap.py | Product owns inert presets, sources and policy. A request never grants access. |
| Edits | harness/tools/workspace/edit.py and harness/capabilities/workspace_tool_consumer.py | EditOperations and the workspace lease mediate updates. Preserve exact target checks. |
| Execution and checks | harness/capabilities/workspace_process_consumer.py and harness/workspace/process | Per-use process authority, execution scope and supervision stay in Harness. An allowed check conveys no general shell authority. |
| Arch | harness/capabilities/import_graph_provider.py and harness/tools/workspace/import_graph | Provider, workspace analysis views and versioned cache already exist. coding/arch/tool.py adds the Coding workspace label and compatibility surface. |
| LSP | harness/capabilities/language_server_provider.py, harness/workspace/process and harness/tools/workspace/language_server.py | Keep semantic queries, process supervision and document state shared. Coding selects discovery policy and exposes tools. |
| Embedded delivery | coding/_plugins, coding/package/builtin_wheel.py and coding/composition/dependency_grants.py | Keep package identity, exact source grants and manifests. Preserve coding.base separately. |
| Session | harness/session/bootstrap_construction.py, tool_owner_binding.py and coding/session/agent_session.py | Preserve concrete owner generations, dormant slots, cleanup retry and historical receipts. |

## Import evidence

From the worktree with its src first on PYTHONPATH, use the project Python
in a fresh interpreter. Import the rows in order and count sys.modules keys
equal to or prefixed with each package name and a dot. Counts are cumulative.

| Imported loushang module | coding.arch | coding.lsp | harness.tools.workspace.import_graph |
| --- | ---: | ---: | ---: |
| harness | 0 | 0 | 0 |
| harness.session | 0 | 0 | 0 |
| coding.composition.sets | 0 | 0 | 0 |
| coding.composition.bootstrap | 5 | 6 | 8 |
| coding.cli.application | 5 | 6 | 8 |

Importing bootstrap alone reproduced 5/6/8. Both Harness provider modules
also loaded. This measures imports only. No scan, process or cache-build
count can be inferred.

## Migration checkpoints

- 7B must cover direct imports in bootstrap, capability_specs, resources/tool_authority,
  session/agent_session, cli/application and hosted/execution. Workspace policy
  currently enumerates configuration types and tool packs across both areas.
  Explicit Plugin definitions intentionally import their own implementations.
  The existing Arch activation tests import Arch at collection.
- 7C can exercise edit and scoped execution independently of Coding. Keep
  check results separate from committed edits, including on cancellation.
- 7D and 7E must demonstrate a shared consumer task before adding adapters.
  Reuse existing analysis and semantic views. Keep declarations, UI labels
  and compatibility imports with Coding.
- 7F needs fresh interpreters, access counts, cache reuse, revocation, legacy
  resume and rollback. The preset coding-architecture includes optional LSP.
  Verify Arch alone with LSP disabled, preserving the preset.
