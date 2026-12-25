# Plugin SDK current owner map

- Authority: descriptive source projection
- Design status: not-applicable
- Implementation status: local Linux evidence at 657cc5b66
- Owner: Plugin SDK

## Observed internal imports

The [source root](../../../../../src/loushang/plugin/) contains 62 Python
modules. Package counts below collapse descendants into the first level.
Incoming and outgoing counts are distinct neighbors within Plugin. They
exclude host callers. The full 11-node package graph and this projection
both admit a topological ordering. Static imports include local and type-only
statements. The [isolation probe](../../../../../scripts/arch/plugin_sdk_isolation.py)
checks fresh imports and public annotations separately.

| Location | Python lines | In | Out | Imports inside Plugin |
| --- | ---: | ---: | ---: | --- |
| [Facade and aliases](../../../../../src/loushang/plugin/__init__.py) | 302 | 0 | 5 | artifacts, authoring, protocol, runtime, sdk |
| [Protocol](../../../../../src/loushang/plugin/protocol/) | 3144 | 4 | 0 | none |
| [Runtime](../../../../../src/loushang/plugin/runtime/) | 332 | 2 | 0 | none |
| [SDK](../../../../../src/loushang/plugin/sdk/) | 444 | 2 | 2 | protocol, runtime |
| [Artifacts](../../../../../src/loushang/plugin/artifacts/) | 3386 | 2 | 1 | protocol |
| [Authoring](../../../../../src/loushang/plugin/authoring/) | 1355 | 1 | 3 | artifacts, protocol, sdk |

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
