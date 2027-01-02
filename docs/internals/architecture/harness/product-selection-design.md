# 11G+ Product Composition Selection components

- Authority: normative detail of ARD-040
- Design status: accepted
- Implementation status: local — [verification](product-selection-verification.md)
- Owner: Coding integration with Harness, AppHost, AppService, AppServer, HarnessTUI and GUI

## Boundaries and lifetime

| Component and callers | Contract and invariant |
| --- | --- |
| Embedded Coding CLI and SDK | Retain sets.py, explicit precedence, existing settings inference, startup evidence and recovery semantics. The Hosted default is deliberately stable. |
| HarnessTUI mux shell | A distinct local /new-with SCOPE SET [TITLE...] shares /new construction, command help and open. Preserve arbitrary /new titles and /resume. Never send malformed local commands as prompts. |
| GUI draft | Per-target optional ID in SessionCreation, chosen before first creation. A compact localized selector presents default and Coding IDs as user input only. Hold choice across navigation, freeze in flight, unknown and bound states. Existing definitive refusal can be retried explicitly. No Session change on model switch. Require an unambiguous matching Product/continuity in the Rust receipt and a single matching draft publication in React. Ambiguity stays unconfirmed, never submit to a first match. |
| GUI transports | Explicit workspace create-composed-chat and direct web create-composed and native live_create_composed_session carry required compositionSet to the shared Rust control create and attachment. Default calls stay unchanged. Preserve preexisting scope, source, temporary workspace, resume and controller ownership. Reject invalid explicit input, no default retry even on unknown bridge. |
| AppServer model and strict codec | SessionOpenSpecV1 adds keyword-only optional composition_set. Encode only non-None. Decode exact old or extended key set using existing stable-ID validation. Reject membership with session_id. No new route. |
| AppService and AppHost | An optional narrow resolver Protocol admits explicit creation only for supporting Product and ordinary foreground Session. Only the trusted Coding application binding opts in when both the actual catalog (exact Coding native, managed or workspace owner) and actual real Coding Session factory support the selection. A directly constructed resolver defaults off. Reject unsupported/custom injections, scoped Goal/Method and mismatched Product before operation ID or catalog calls. Enforce at resolver entry too. Preserve existing profile, scope checks and one-shot consumption. Carry requested_composition_set as a keyword-only optional stable ID through SessionCreateRequestV1 and existing intent. No changes to identity hash or envelope. |
| Canonical catalog and Coding adapter | Generic catalog passes optional ID to Product metadata hook. Default hook refuses explicit input. Coding validates exact set before materialization, stamps the existing composition header for managed and ordinary stores. Under catalog lock on same operation, check pinned evidence against resolved request (including default) before returning existing record. Mismatch refuses without rewrite. Preserve legacy omitted request with missing evidence under prior guards. No additional history enumeration. |
| Detached resume | Feed the same bounded history snapshot used by DetachedResumePlanning to the Coding choice function on background and foreground paths. Coding owns registered plan lookup. Keep original history, drift comparison, plan promotion, stale checks, policy and first-input recovery. After foreground plan validation and promotion, the Coding deferred Session refuses changed via recovery-required before first-input intent or writer activation. Unknown ID uses standard only for comparison. No identity retains the old legacy_unknown standard candidate, without asserting a match or relaxing any admission. No extra read to select. No input from a client during resume, fork or import. |

## Operational checks

Each create uses existing cleanup on failure. Scope and operation identity still
belong to the host, continuity is not a retry token. Validate exact fields in
existing inventories. Exercise default and explicit opens, unsupported and
invalid values, no calls on unsupported injected owners, cross-instance
operation conflict on find and create with byte preservation, close/reopen,
Hosted drift refusal before input writes, ambiguous GUI results and old data. Verify
actual header, receipt and active tools separately. Use fresh processes for
unselected provider import guards and measure index construction, parse,
directory scan and child launches on matched default and explicit paths and
repeated observation. No extra selection work beyond bounded plan lookup and
evidence comparison. Cover installed lmux and GUI draft, Rust bridge and
AppServer handoff, document actual platform limits. Keep probes opt-in,
existing checks and gate scope unchanged.
