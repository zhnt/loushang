# Workflow provider component design

- Authority: accepted detailed design under [ARD-024](../../decisions/accepted/ARD-024-workflow-provider-boundary.md)
- Owner: Coding composition and CLI with Harness Session and E2E
- Implementation status: [pilot implemented](phase2-goal.md#2e-and-2f-pilot). Basis 0a97fb87d and method e3eee9793c5eb572191bbf88a777b464b7eeb649.

## Invocation and input

Coding accepts a leading `--workflow-provider=echo` or
`--workflow-provider=upper` followed by `--prompt-steps PATH` with optional
`--mode json`. This restricted invocation grants one run of the corresponding
shipped, trusted example under Product policy. No resume, other selectors,
custom runtime or runner, persisted setting or third-party location is
accepted on this route. Preserve normal host validation and recovery.
Without the selector the built-in runner cannot acquire a plugin, even
if the file changes after probing. Leave legacy direct injection alone.

Coding binds a fresh invocation to both the normal runtime builder and
the workflow runner. At the pre-runtime probe Harness resolves the same
root and ordered files as today. Capture once into an immutable tuple of
parsed workflows. Require at least one plugin file, allow interleaved fake
and omitted-backend files, reject other backends and any parse failure
before package admission. Require matching root and request at startup
and dispatch. No second read or second consumption. No ambient state.
Built-in only invocations keep their existing grammar and all-fake bypass.

Harness E2E validates the raw plugin mapping before conversion. On the
opt-in route reject duplicate keys at every depth including YAML list
mapping continuations and conflicting backend fields. Use only the existing
simple YAML subset and JSON. Plugin keys are optional nonempty string name,
backend plugin and nonempty steps. Each step admits only a nonblank prompt,
optional finite positive numeric timeout_s up to 300 seconds (default 300),
optional literal false hold and optional expect mapping. Allow only
assistant_contains, assistant_contains_any, assistant_not_contains (string
or list of strings) and boolean no_traceback. Reject unsupported fields even
when empty. No generic action, command, filesystem, queue or event access.

## Components and dependencies

| Caller | Owner and interface | Invariant |
| --- | --- | --- |
| Coding CLI | Private Coding invocation implements a Harness CLI plan port for capture and per-file borrowing | One selection, one startup claim and one dispatch. CLI retains reports, ordering and exit codes. |
| Coding bootstrap | Opted-in workspace construction supplies a narrowly typed composition function over prepared Session inputs and Component Host | Apply once inside normal preparation custody before Session initialization. Default absent. No changes to tool profiles or Catalog admission. |
| Coding workflow composition | Product package policy and V2 preparation separate from Session input join | Use the existing tool-independent resolution, declaration, owner admission and planning interfaces directly. Leave the closed LSP/Arch Tool recipe intact. |
| Session | Existing component request, Component Host, Binder and committed graph | One graph. Keep the normal Host for existing requests. Bind the new request to its own Host and decision readers, using the same begin and prepare protocol. |
| Coding consumer | Session host consumer capture and a private prompt wrapper | Narrow structural contracts at the adapter edge. Preserve SDK bundle and evidence identity at the host edge. |
| Fixture packages | Separate complete packages, each with its own manifest, declaration and provider | Only approved SDK imports. No reverse edge into Product or Harness. |

Keep policy, input join, invocation state and consumer in responsibility
modules under Coding. Keep parsing in Harness E2E and matrix lifetime in
Harness CLI. No new public facade, SDK type, discovery mechanism, graph node
per adapter or import of Coding from Harness.

## Preparation and custody

1. From the Product distribution select one fixed package payload by name.
   Materialize in private invocation storage. Verify exact trusted contents
   including manifest, declaration and provider against Product pins before
   executing package code. Use inspection, publication and verified revision
   binding. Reject extra content, dependency or identity drift. Keep material
   and decision journals alive through retirement. Never read approval from
   scenario data. This is trusted in-process Python, with no isolation claim.
2. Derive scope and policy from ordinary Product composition. Fail closed on
   missing base, overlap, trust drift or rejected selection. Bind one exact
   V2 in-process required contribution with empty configuration, authority
   ceiling and requests. Issue and consume a distinct exact journal decision
   for declaration under this opt-in. Admit only the reserved builder result
   for the selected identity, with disposer, no dependencies and exactly
   factory. Validate owner snapshot, trust and contract before activation.
   Use separate current activation approval for that resolved binding and
   Host consumption, with fresh decision IDs and existing expiry rules.
   A failed attempt cannot reuse the invocation. No installation or changes
   to durable workspace approval. Temporary journals belong to this single
   selection, with no cross-run references.
3. Coding defines coding.workflow version 1, final, Session scoped, sealed,
   exclusive. Recompile the ordinary Product context plus exact trust and
   mandatory root with existing admissions and choices. Resolve the union of
   external roots through ProductCapabilityProviderResolver preserving prior
   bindings, prebound values, requests and requirements. Require exact
   agreement with prior providers. Add one request and pin the same v1
   factory requirement for host capture. No worker, Tool pack or new
   Harness inventory entry. Reject an inconsistent closure before publication.
4. Use Session graph preparation without model selection. Only ordinary
   Session files invoke the existing model preparer. Host owns pending
   typed values through handoff. Existing graph commit, rollback and
   disposal paths own registrations thereafter. Preserve ARD-024 retirement
   fencing and retry, including pending abort before handoff. No provider
   disposal by the invocation. Release temporary resources only after
   disposal, retaining failed retirement custody for retry.

## Borrow and release

After commit require current activations and capture the pinned host
requirement. Require the exact live factory facet at open and before each
prompt and recheck after await before exposing text. Never rebind a stale
generation. Fence the wrapper before closing, including on stale use.
Cleanup must still be callable after invalidation.

Coding validates a synchronous zero-argument callable returning a fresh
owned adapter per file. Its only operations are async run_prompt(str) to str
and synchronous close() to None. Check call shape and return types, reject
reuse and invalid values. Take close custody immediately on return. On
malformation invoke any valid close once, report a missing or broken close
as unresolved and stop. The trusted bundle disposer owns any internal
residue. Never call arbitrary optional adapter methods. Only the wrapper
reaches the existing WorkflowAdapter runner. Do not forward Session, service
objects or new logs. Existing CLI output remains operator-visible.

Use cooperative prompt cancellation, wait for settlement before close,
report timeout as a failed step. No background prompt or parallel file
use. Close once on every acquired path. For Session files settle any owned
held task (request abort if active) and always unsubscribe before reuse.
Run cleanup through caller cancellation and keep cancellation primary
until the CLI boundary. Close failures stop dispatch. Preserve the primary
exception or failed result alongside secondary cleanup errors even in JSON
mode. Release borrows before runtime disposal on all exits. Successful
cleanup maps caller interruption to 130, normal failures or unresolved
cleanup to 1, all passed to 0. Synchronous fixture operations must be
immediate. There is no safe hard kill or forced cleanup deadline for trusted
Python. Never proceed past unsettled work. Retirement retry stays with its
existing owner and ends after one successful release.

## Evidence and reversal

Use a manual, non-live replay and existing suites only. Exercise the same
file and workspace with echo and upper, observing actual imports, decisions,
graph identities, open, prompt, close and disposal counts. Check mixed
ordering, invalid input before import, post-capture drift, stale and
incompatible evidence, malformed values, cancellation, timeout, failed
unsubscribe and retirement retry before and after handoff. Recheck ordinary
budget, SDK isolation and built-in JSON and text. Quiesce, omit the selector,
and run old and new distributions on the same workspace. Old commands
must reject plugin and keep built-ins usable. No persistent migration,
diagnostic destination, sandbox change or PR gate.
