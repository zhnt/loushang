# Plugin SDK current owner map

- Authority: descriptive source projection
- Design status: not-applicable
- Implementation status: local Linux evidence for [stage D](protocol-evidence.md#d)
- Owner: Plugin SDK

## Observed internal imports

The [source root](../../../../../src/loushang/plugin/) contains 75 Python
modules. Package counts below collapse descendants into the first level.
Incoming and outgoing counts are distinct neighbors within Plugin. They
exclude host callers. The module graph and this projection
both admit a topological ordering. Static imports include local and type-only
statements. The [isolation probe](../../../../../scripts/arch/plugin_sdk_isolation.py)
checks fresh imports and public annotations separately.

| Location | Python lines | In | Out | Imports inside Plugin |
| --- | ---: | ---: | ---: | --- |
| [Facade and aliases](../../../../../src/loushang/plugin/__init__.py) | 302 | 0 | 5 | artifacts, authoring, protocol, runtime, sdk |
| [Protocol](../../../../../src/loushang/plugin/protocol/) | 3426 | 4 | 0 | none |
| [Runtime](../../../../../src/loushang/plugin/runtime/) | 332 | 2 | 0 | none |
| [SDK](../../../../../src/loushang/plugin/sdk/) | 444 | 2 | 2 | protocol, runtime |
| [Artifacts](../../../../../src/loushang/plugin/artifacts/) | 3693 | 2 | 1 | protocol |
| [Authoring](../../../../../src/loushang/plugin/authoring/) | 1995 | 1 | 3 | artifacts, protocol, sdk |

## Tracing behavior

- [DeclarationPort](../../../../../src/loushang/plugin/sdk/declaration.py)
  separates the nominal builder from the author view. Runtime requirements
  and bundles retain one class identity across the host boundary.
- [Compiler](../../../../../src/loushang/plugin/authoring/compiler.py) and
  [writer](../../../../../src/loushang/plugin/artifacts/packages/writer.py)
  both use the [file set](../../../../../src/loushang/plugin/artifacts/packages/spec.py).
  The writer has no compiler import.
- [Wheel checks](../../../../../src/loushang/plugin/artifacts/wheels/validation.py)
  produce facts or refusal. The [report](../../../../../src/loushang/plugin/authoring/wheel_report.py)
  builds command suggestions only for valid input. Consult the
  [replay](../../../../../scripts/arch/plugin_sdk_replay.py) and
  [workspace checks](../../../../../scripts/arch/plugin_sdk_workspace.py)
  for observable compatibility and reversal.

See [verification and limitations](phase1-progress.md#local-implementation-acceptance),
[latest layout evidence](phase1-progress.md#artifact-and-authoring-implementation-verification)
and [consolidation follow-up](../../plugin-consolidation.md).

## Protocol and artifact module counts

[Stage D](protocol-d.md) moves the four internal layout calls to
`artifacts.wheels.resources.require_data_wheel_body(payload, root, members, reject=...)`.
Internal extensions using the former payload method must pass the same
payload as the first argument. Public SDK imports and commands are unchanged.

All static imports including typing and local imports, deduplicated by
source and target within these two packages. In and Out exclude other
Plugin and Harness modules. Physical lines include whitespace and comments.
Compared with 3b04b716d, 27 modules and 39 edges became 35 and 71.
The new edges include explicit compatibility exports. The full Plugin
graph has 75 modules and 178 edges with no cycles. No root module was
added. The largest declaration implementation is reservations. The longer
inspection module retains the ordered ZIP, metadata and RECORD checks
under a single stream lifetime.

| Module | Lines | In | Out |
| --- | ---: | ---: | ---: |
| artifacts | 1 | 0 | 0 |
| artifacts.files | 1 | 0 | 0 |
| artifacts.files.capture | 471 | 2 | 0 |
| artifacts.files.input_capture | 97 | 1 | 1 |
| artifacts.files.streams | 24 | 1 | 0 |
| artifacts.packages | 1 | 0 | 0 |
| artifacts.packages.manifest | 559 | 2 | 6 |
| artifacts.packages.spec | 28 | 1 | 0 |
| artifacts.packages.validation | 637 | 1 | 7 |
| artifacts.packages.writer | 68 | 0 | 3 |
| artifacts.wheels | 1 | 0 | 0 |
| artifacts.wheels.archive | 134 | 2 | 0 |
| artifacts.wheels.inspection | 938 | 1 | 0 |
| artifacts.wheels.resources | 346 | 1 | 4 |
| artifacts.wheels.validation | 178 | 0 | 4 |
| artifacts.wheels.worker | 209 | 0 | 5 |
| protocol | 1 | 0 | 0 |
| protocol.contribution_types | 214 | 8 | 0 |
| protocol.declaration | 1 | 0 | 0 |
| protocol.declaration.codec | 41 | 1 | 3 |
| protocol.declaration.documents | 169 | 2 | 6 |
| protocol.declaration.envelopes | 237 | 3 | 3 |
| protocol.declaration.matching | 74 | 2 | 3 |
| protocol.declaration.reservations | 384 | 3 | 3 |
| protocol.declaration.sources | 297 | 4 | 3 |
| protocol.declaration.values | 213 | 7 | 1 |
| protocol.declarations | 147 | 6 | 10 |
| protocol.engine | 279 | 4 | 2 |
| protocol.locators | 71 | 6 | 0 |
| protocol.manifest | 199 | 1 | 2 |
| protocol.native_executable_format | 95 | 1 | 0 |
| protocol.resource_item | 229 | 3 | 2 |
| protocol.skill_actions | 415 | 1 | 2 |
| protocol.strict_json | 232 | 7 | 0 |
| protocol.theme_document | 128 | 0 | 1 |
