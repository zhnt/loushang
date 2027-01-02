# 10G — Application, operation history and composition

Accepted component and detailed design, edition 1, under
[management consolidation](management-consolidation.md).
Owner — Harness Plugin management. Baseline 0d9d11d4e.
[Acceptance and delivery](management-consolidation-evidence.md#10g)

## Decision and components

Retain Product control of startup, permissions, Session rules and UI. Reduce
the remaining root to the package initializer and explicit import
compatibility. This refines [ledger assembly](management-ledger-assembly.md),
[admission](admission-scaling.md), [management](plugin-lifecycle-plc9a1-contract.md)
and the [10C–10G map](management-consolidation.md) without moving any
Product decision. The unit of reuse is a validated capture or a bound owner
with a defined lifetime. No common manager, extra session entry, singleton
or secondary durable state.

| Package | Responsibility and allowed dependencies within management |
| --- | --- |
| boundary | application holds the public DTOs, validation, ports, correlation adapter and pair of ports. projection joins captures. configured_sources, desired_command and read_binding provide the existing explicit inputs and read-only bindings. Use model, state, _instance and packages. |
| execution | service owns command admission, durable mutation, checkpoint advancement and retirement handoff. history owns operation replay, decoding and frozen settlement inspection. migration owns enablement journal, coordinator and compatibility projection. capture owns the existing private enablement input reuse. Consume boundary, model, state, fencing and gc. |
| adapters | package_product owns Package command and selected evidence adaptation. continuity_adapter and continuity_mutation retain distinct runtime and deletion evidence roles. Keep their existing model, state, _instance, packages, fencing and gc edges. |
| queries | current_preview and discovery_options bind inert discovery and current composition. explanation, operation_explanation, package_operation_explanation, operation_guidance and support_evidence retain response and redaction policy. Consume boundary, adapters, model and state only as needed. |
| composition | binding wires legacy ledgers and ports. lifecycle owns legacy scope, defaults and direct-host retirement. preparation owns managed revision checks, migration and runtime preparation. Consume boundary, execution and the existing lower ledgers and values. Nothing below imports composition. |

Keep the two earlier independent Continuity and Package Product paths.
Do not couple preview to the command service or bind discovery during
import. A component cannot import the root, even through a legacy module
or a type-only import. Leave external callers on their previous spellings
where compatible. Retarget observers of actual implementation globals.

## Interfaces, algorithms and lifetime

1. Preserve both public application constructor signatures, runtime
   structural validation on the command adapter, correlation ids and
   closed read-only commands. Internally type the projector's operations
   source as a private one-method Protocol for operations(). It needs
   neither the service's submit and single-operation methods nor the
   additional gate property required by claim audit. Do not adapt or
   copy the object. Keep capture order, one call per supplied source,
   absent-source semantics, sorting, convergence and skew calculations.
2. Extract the existing replay state, operation error, empty replay,
   single replay interpreter, operation decoder, corruption constructors
   and settled-capture proof into history. Keep ledger ports, path locks,
   operation state, terminal validation, command key selection, append,
   retry and recovery in service. Preserve the same V1 and V2 values,
   journal revision and idempotency maps. No second read or interpretation.
   Only service calls desired commit/commit_update and opens retirement
   intent and set. Preserve the post-append failure window, checkpoints,
   pending transitions and exact handoff replay. Migration submits through
   the same application command port. Retain the compatibility input's
   stamp, fence and invalidation checks. No extra index build or parsing.
3. Inside the original Product startup scope, bind GC gate and desired
   together, then intents, sets, security and instances before service.
   Use the same gate and ledgers throughout. Install the instance append
   hook only on the writable path. Check migration runtime compatibility
   before any requested service recovery. Build the coordinator only for
   a lifecycle, then bind Package to the same owners. Return lifecycle
   bindings or finish application ports within the existing scope.
   Read-only assembly retains strict tail rejection, no lock creation,
   no recovery and original lease flags. Preserve the separate empty read
   path and the Product's fenced before-load admission.
4. Keep legacy lifecycle ownership and direct-host settlement policy in
   lifecycle. Keep managed spec, revision verifier, materializer references,
   resolution functions and ordered disposal together in preparation.
   Preserve default enablement, lazy Product imports and decline/error
   routing. No new open, fallback scan, implicit activation or teardown.

## Migration and acceptance

Use static forwarding for the remaining eighteen modules. For split owners
preserve original export lists at the compatibility boundary, qualified
names, delayed annotations, constructors and callbacks. Do not duplicate
classes, mutable globals or startup effects. Preserve PLC9 and unified
source inventories on the corresponding individual owners. For an original
source check spanning the whole application, inspect both parts with the
same prohibited imports, constructions and required definitions. Keep
materializer and mutation site counts exact. No new gate or route.

Verify both graph levels including deferred edges, root contents and size,
surface identities in both import orders, current and old workspace opens,
queries and commands, refusal and interrupted recovery, startup ordering,
receipt and cleanup, Session cost and migration reuse. Run the existing
applicable change plan against main before the combined PR. Document
outstanding platform limits, decisions and results in the shared evidence.
Rollback restores the eighteen original modules, references, probes and
docs as a unit before reversing earlier stages. No downgrade conversion.
