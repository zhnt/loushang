# ARD-040 Product Composition Selection

- Authority: normative cross-scope decision for 11G+
- Design status: accepted
- Implementation status: local — [verification](../../harness/product-selection-verification.md)
- Owners: Coding, AppServer/AppService, AppHost, Harness, HarnessTUI and GUI

## Decision

A user may request **one existing Product set at creation**. Only the Product
interprets its ID. There is no new plugin administration, model, path, tool,
policy, execution or concurrent-controller authority. The declaration limits
eligible contributions. Settings, admission, lazy activation, trust, execution
profile and approval continue to govern their respective effects. A set cannot
enable a disabled provider. No inference from a title, ambient project or last
Session. No new registry, cache, persistent preference or discovery request.

This separately decides the new wire delta reserved by
[ARD-038](../accepted/ARD-038-harness-overall-architecture.md). Only the
explicit Hosted creation rule replaces the fixed-standard clause of
[Plugin P3](../../harness/plugin/plugin-improvements-p0-p4-design.md).
[11G](../../harness/product-adapters-design.md) remains authoritative for
observation. Existing Embedded CLI explicit choice and Arch-key inference,
SDK defaults, recovery approval and all Session formats survive.

    Embedded CLI → Coding declaration → existing startup and receipt
    lmux / GUI → mux/member/open → AppService → opted-in foreground resolver
                 → AppHost create intent → Coding catalog → same startup
    resume ID → verified history → Product candidate → existing comparison
                 → existing policy, activation and writer checks

An optional exact stable string compositionSet exists only inside the V1
open Session object for create. Omission preserves old bytes and Hosted
coding-standard including workspaces with Arch settings. Reject null, blank,
malformed, unknown, unsupported and resume overrides. No permissive coercion,
automatic downgrade or retry. Existing strict old peers reject the extension.
Use distinct explicit GUI bridge actions so even an old bridge cannot discard a
choice. Existing new, resume and direct default clients do not negotiate.
No change to replies, workspace records, identity keys or management protocols.

Coding resolves coding-minimal, coding-standard and coding-architecture from
its canonical plans. Reuse the recorded set ID and fingerprint, never trust
stored contributions as executable configuration. For detached Hosted planning
use the registered historical ID when known and preserve comparison against its
original fingerprint. Unrecognized IDs use standard for comparison only. Coding refuses
a changed comparison (unknown ID or changed fingerprint) before the first
Hosted activation intent. Viewing remains available. Missing provenance has
no ID to restore. Retain the old standard legacy_unknown path, existing
recovery/admission checks and original header, never synthesize a match.
Unavailable histories still fail closed. This narrows only Hosted continuation
on positive evidence of drift, independent of tool approval. Embedded recovery
policy stays unchanged. On rollback omit the field. Older Hosted planners can
continue changed sets as standard. Treat nonstandard sessions as view-only
operationally until re-upgrade, older software does not enforce this.

## Alternatives and verification

Fixed standard everywhere loses explicit user intent. Workspace inference alone
changes old Hosted defaults. A second selection RPC or persisted per-workspace
policy adds races and authority. A plugin list duplicates Product policy.
Use the bounded ID instead. Verify parity, refusals, rollback and work counts
as in the [component design](../../harness/product-selection-design.md).
