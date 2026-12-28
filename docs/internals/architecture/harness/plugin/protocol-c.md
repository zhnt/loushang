# C · Bounded static Wheel evidence

Detail under [PA1](protocol-artifacts.md). Refines [artifact implementation](phase1-artifacts-authoring-design.md)
and [diagnostics](diagnostics-design.md) only for internal reuse.
[Review and delivery](protocol-evidence.md). Existing diagrams and contracts
survive.

## Owners and lifetime

Static data validation already owns a single visible capture, filename match,
digest and refusal identity. Retain those steps. Call an internal inspection
path for generic byte verification that returns verified distribution,
version, dependency claims, entries and selected contents without computing
an additional artifact digest. Keep inspect_package_wheel_bytes as the
independent digest-producing public adapter. Do not take a caller-supplied
digest as verification. Both use the same byte validation, limits, filename
parsing and exception mapping. Keep the borrowed inspect_archive_stream
signature, result and position behavior for host verification. Independent
acquisition, stream identity recheck, extraction, trust and recovery survive.

Use a private opt-in collector only for static validation of small files.
Enable when preflight total declared expansion fits 1 MiB and existing
limits. Keep the previous profile read fallback for larger allowed inputs
under custom budgets. No new rejection threshold. No collection for normal
generic bytes or host streams. Bind to one inspection call, discard on
failure or profile return. No callback into authoring. Preserve one owned
BytesIO and ZipFile scope on the small path, close member streams even
on failure. Return no open handles or bytes in public facts.

## Checks in order

Keep raw ZIP preflight, required metadata selection, central and local header
agreement, type and permission handling, clock, CRC, per-entry and aggregate
budgets and digest algorithms. Collect regular member bytes during the
existing chunk and digest pass only after size checks. Share metadata bytes
by reference. Keep per-metadata and combined metadata limits scoped to the
three metadata members. Verify metadata then RECORD before using any
collected view. Preserve exception codes and reject identity even on
malformed archive or limit. Never accept a subset. A directory entry makes
the exact data layout impossible, refuse at profile stage after generic
checks without materializing it. Keep dependency and identity errors before
profile parsing. For groups over six members reject executable bits from
preflight entries. Preserve singular permission rules and existing body,
kind and group checks. No change to supported formats.

## Evidence

Trace physical capture, whole-body digest, archive and each member open on
real Skill, Prompt and both composite versions. Compare bytes and report
identity, malformed, RECORD, budget, permission, extra entry and dependency
refusals. Exercise generic and borrowed paths and verify no content retention
or transfer of custody. Rollback restores a second profile read with no
storage or receipt change.
