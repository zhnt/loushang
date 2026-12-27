# Plugin artifact processing and authoring tools

[Static Wheel reuse](protocol-c.md) refines the internal data inspection pass only.

- Accepted on 2026-12-25 after [three independent reviews](phase1-progress.md#artifact-and-authoring-component-acceptance).
- Authority: component refinement under [ARD-023](../../decisions/accepted/ARD-023-plugin-sdk-independence.md)
- Implemented locally in `eab3a566e` with [verification and rollback evidence](phase1-progress.md#artifact-and-authoring-implementation-verification).
- This document supersedes the ownership tables and dependency diagrams in 1D.1 and 1D.2.
- Baseline: f32ee14ff. Applies option C directly to [1D.1](phase1-offline-package-design.md)
  and [1D.2](phase1-wheel-design.md). The existing constraints on V2, PLC8,
  diagnostics, custody and execution remain in force.

## Tasks and component choices

An author supplies SDK intents and gets a deterministic file set. An author
or host may also start with an existing directory or Wheel. That path needs
format checks independent of author intent, command assembly or execution.
Only Harness grants admission, owns installed state and binds a live provider.
Offline availability applies to all Plugin packages.

Keeping the offline root mixes these tasks. Splitting only files and packages
would leave the compiler dependency in shared package processing. Retire
the branch-local offline namespace directly. Group changes to the format,
file safety and byte inspection under artifacts. Group changes to developer
workflows, CLI and product recipes under authoring. Retain sdk for declaration
intent and the builder port, protocol for versioned codecs, runtime for the
nominal provider ABI. No additional service or schema.

| Task | Former offline module | Owner under loushang.plugin |
| --- | --- | --- |
| Bounded reads and descriptor lifetime | capture, input_capture, streams | artifacts.files, same module names |
| Resolve and recheck directory or in-memory file set | manifest | artifacts.packages.manifest |
| Represent generated files | package data classes | artifacts.packages.spec |
| Inspect or materialize a directory | validation, writer | artifacts.packages, same module names |
| Archive, inspect, validate, build resource and Worker Wheels | wheels.* except author reports and scaffolds | artifacts.wheels, same module names |
| Create editable source and suggest build and smoke commands | wheels.resources scaffold functions and class | authoring.scaffold |
| Format diagnostics, profile and install command | wheels.validation report functions | authoring.wheel_report |
| Convert typed intent to canonical files | package functions and resource factory Protocol | authoring.compiler |
| Apply Coding defaults, labels, tags, limits and scaffolds | coding.* | authoring.coding, same module names |
| Explicit execution check | conformance | authoring.conformance |
| Assemble commands and reusable CLI callbacks | cli.* | authoring.cli, same module names |

## Allowed dependencies and interfaces

    __main__ -> authoring.cli.commands -> authoring.cli.wheel_commands
    authoring.cli.commands -> authoring.coding, authoring.conformance, artifacts
    authoring.cli.wheel_commands -> authoring.scaffold, artifacts.files, artifacts.wheels
    authoring.coding -> authoring.scaffold, authoring.wheel_report
    authoring.scaffold -> artifacts.wheels.resources, protocol.locators
    authoring.wheel_report -> artifacts.wheels.validation, artifacts.wheels.inspection
    authoring.coding -> authoring.compiler, sdk, protocol, artifacts
    authoring.compiler -> sdk, protocol, artifacts.packages.spec
    authoring.conformance -> artifacts.packages, protocol
    artifacts.wheels -> artifacts.files, artifacts.packages.manifest, protocol
    artifacts.packages -> artifacts.files, protocol
    artifacts.files -> standard library

Artifacts may import only the standard library, protocol and artifacts leaves.
No dependency on sdk, runtime, authoring, Harness or Coding, even for types,
local imports or facade indirection. Keep intermediate initializers empty
of wiring. No upward calls from static readers. CLI exports its existing
four adapters without loading commands. Reusable Wheel construction keeps
the existing compile_artifacts callable accepting four strings and returning
path/bytes pairs. Coding supplies this strategy only during creation.
Keep Worker construction over existing protocol values and concrete byte
checks. No product launch or permission follows from building an artifact.

### Separate static facts from author workflows

- artifacts.wheels.validation checks the absolute input path against the
  filename and byte budgets, captures one visible revision, computes SHA-256,
  checks archive evidence and validates the Markdown profile. Return immutable
  success facts (plugin id, version, digest, resource kind, contribution id)
  or a refusal (code and optional captured identity with id, version, digest).
  Filename or capture rejection lacks identity. Later failures retain it.
  Keep the input error prefix, archive error codes, rejection order and exact
  exception scopes. No CLI or product report callbacks during inspection.
  authoring.wheel_report preserves validate_author_data_wheel's public call
  shape. It expands the path once, maps results to unchanged report fields
  and diagnostics, and calls profile_name then install_command only on
  success. Preserve the not_checked markers and callback errors.
- authoring.scaffold owns create_author_resource_source, AuthoredResourceScaffold
  and author_resource_build_entry. Use named public helpers in
  artifacts.wheels.resources for the existing ordered id/name/version checks
  and filename derivation without exposing regex internals. Keep rendering,
  canonical relative path, exclusive directory creation and suggested command
  tuples in authoring. Preserve the Harness authoring aliases for both
  workflows. The host resource_item compatibility surface may import the
  lightweight scaffold module. That module never imports CLI or compiler.
  Neither workflow is imported by artifacts.

### Values and compatibility

The spec module owns the same frozen slotted PluginPackageArtifact(path,
content) and PluginPackageSpec(plugin_id, version, artifacts), including
read and KeyError semantics. These are in-memory outputs. Keep the writer's
nominal check. The compiler returns these exact classes, with no duplicate
IR or conversion wrapper. Root lazy exports, TYPE_CHECKING and _package
bind types directly to spec and functions to compiler. Keep all prior V2
facade and Harness aliases and the exact PLC8 allowlist. Update the ten
Harness import sites, including the explicit authoring CLI bridge.
Host archive inspection and manifest parsing depend on artifact leaves.
Host declaration evaluation retains its SDK dependency. No whole-Harness
import isolation claim.

## Interaction and failures

1. Author calls package. Compile reservations, required features, documents
   and actions once using existing codecs. Reject invalid or duplicate
   inputs before writing. The writer checks paths and collisions, exclusively
   creates the new tree and validates it. Preserve diagnostic order, invalid
   trees and partial writes on failure. Descriptor scopes still close on exit.
2. Static validation and Wheel inspection never execute plugin code. Keep
   directory and visible author input policies distinct. Preserve host
   acquisition, supported tags, nominal budgets, receipt revalidation,
   extraction and quarantine cleanup. The shared reader returns inert facts.
3. Only explicit conformance approval permits running author module top
   level and checking the symbol. Never call that symbol here. Activation,
   cancellation and disposal stay on the reviewed Component Host and Binder
   paths. No new approval, registration, lease or cleanup owner.
4. Migrate all internal paths atomically including fault injection, local
   imports, dynamic exports and current source inventories. No offline shim:
   those paths first appeared in the unpublished Phase 1 work. External users
   of branch-only paths may need to migrate. Revert the entire move with
   aliases, inventories and manual checks on mismatch. No workspace rewrite.

## Acceptance

Compare baseline snapshots, CLI and output bytes. Verify aliases in either
import order and resolve annotations. In fresh interpreters block sdk,
authoring, runtime and host imports for every artifacts leaf. Check static
edges and package graph including local and type-only imports. Replay SDK,
Worker, host Wheel verification, declaration, conformance, failure and
workspace/installed selection fixtures. Preserve existing architecture checks
by relocating source paths only. Keep extra probes manual, outside PR gates.
