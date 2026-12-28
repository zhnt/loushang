# 1D.2 Wheel inspection and offline commands

The [6D author release design](author-release.md) supersedes the installed CLI binding only. The offline module remains available.

[Internal organization](protocol-d.md) replaces declaration and layout placement only.

- Design status: accepted ([review record](phase1-progress.md#1d2-review-and-acceptance))

> **Partially superseded on 2026-12-25.** The [current component design](phase1-artifacts-authoring-design.md#allowed-dependencies-and-interfaces) replaces the module ownership and import graph below.
> Static Wheel checks belong to `artifacts.wheels`. Reports, scaffolds and CLI commands belong to `authoring`.
> The original behavior and compatibility constraints remain in force.

Under ARD-023 and the [Phase 1 goal](phase1-goal.md), complete the offline
surface for authors and retain the existing Product verifier for installers.
The input is author text, files or bounded bytes, the output a scaffold,
deterministic Wheel, inert inspection or existing CLI diagnostic. No install,
activation, launch, new schema, extra command or additional trust follows.

## Responsibility and interfaces

Original extraction graph (historical)

    __main__ -> offline.cli.commands
    offline.cli.commands -> offline.cli.wheel_commands, offline.coding.*
    offline.cli.commands -> offline.conformance, offline.validation
    offline.cli -> offline.cli.wheel_commands
    offline.cli.wheel_commands -> offline.input_capture, offline.wheels.archive, offline.wheels.resources
    offline.coding.* -> offline.wheels.*, offline.package, sdk, protocol
    offline.wheels.validation -> offline.input_capture, wheels.resources, wheels.inspection
    offline.wheels.resources -> wheels.archive, offline.manifest, protocol
    offline.wheels.worker -> wheels.archive, protocol
    Harness -> concrete public functions and values in those leaves

- [CLI package refinement](phase1-progress.md#offline-cli-package-review).
  Keep command assembly above Coding profiles and Wheel handling. The
  offline.cli package exports DataWheelAuthorCli, DataWheelCommand,
  register_worker_wheel_command and run_worker_wheel_command from
  wheel_commands without loading commands. The installed entry point
  stays loushang.plugin.__main__:main. The branch-local offline.commands
  module moves without a forwarding module in the parent package.
- Preserve argparse spelling, output, error mapping and exit status in
  commands. Keep the generic CLI callback Protocols and existing signatures.
  Coding data, scaffold, validation and local_worker adapters group only the
  product defaults, profiles and message translations. Root retains exports,
  required compatibility aliases and module startup. No implementation may
  import through the root or use another package's private names.
- Input capture owns file visibility and revision checks. Share descriptor
  cleanup context managers in offline.streams with host file consumption.
  Caller owns borrowed input. Descriptor owner closes on all exits including
  cancellation. Preserve original close failure chaining and message order.
- Merge common deterministic name, ZIP and RECORD production in wheels.archive.
  Keep Markdown/profile, scaffold and data declaration file checks together in
  wheels.resources, using the same reservation and manifest parsers as 1D.1.
  Pure ResourceItemPayload suffices. Only Harness resolves published locators,
  inspects legacy Product sources and issues ResourceItemDeclarationPayload.
  Separate wheels.validation composes inspection and profile checks without
  a write capability. Preserve exclusive creation and existing partial-write
  behavior. No overwrite or implicit repair on retry.
- Share style parsing in protocol.theme_document and structural executable
  checks in protocol.native_executable_format, including the existing operation
  error base and subtype by identity through host reexports. Worker Wheel
  preparation uses those checks and protocol declarations only. Platform
  policy, launch, worker state and access checks stay with Harness.
- Byte inspection and host verification need identical ZIP validation but
  different custody. Keep a single wheels.inspection leaf with frozen V1
  limits and positive checks, inspection error and InspectedWheelSourceV1.
  Harness retains nominal PackageInspectionBudgetV1 (extends limits, owns
  record schema and serialization), existing isinstance guard, version,
  defaults, host import paths, and verified types. Reexport moved author
  helpers where consumed. Use functions and existing typed binary stream,
  clock callable and immutable values. There is no new service lifetime.

## Verification sequence and failure ownership

1. Offline checks limits, artifact size and filename without host tag filtering,
   opens a byte stream and derives inert evidence. Host separately checks
   acquired candidate, nominal budget and supported tags, parses filename
   with those tags before opening its own verifier stream. Both start the
   original wall clock before parsing.
2. Shared inspect_archive_stream borrows that stream, size, parsed identity,
   bounds, start and clock. In order preflight paths, collisions, entry types
   and limits, locate metadata, verify expansion and hashes, check WHEEL and
   METADATA claims then RECORD. Return entries, content and claims for this
   invocation. Preserve reject codes, stage and exception translation. No
   extraction, receipt, close, cache or authority in this function.
3. Offline closes its buffer and returns digest and claims. Host never
   consumes an author assertion as verified evidence. Revalidate receipt
   bytes, extract under existing limits and clock, derive tree evidence and
   issue the existing candidate under the original host ownership rules.
   Keep exception handlers, quarantine cleanup, cleanup failure reporting and
   lease release in Harness. No host state on offline refusal. No declaration
   execution, registration, activation or release path added here.

## Acceptance evidence

Compare 1A artifact bytes, help/options, JSON, diagnostics and exit status.
Exercise old and new readers in both directions, malformed RECORD and inputs,
budget/tag refusal, candidate identity, interrupted cleanup, worker format
errors and unchanged CLI behavior. Run existing suites and fresh-process
Harness denial. Follow moved sources in existing inventories with identical
assertions. Roll back the source move together with host aliases and source
locations. No installed state rewrite or PR gate change.
