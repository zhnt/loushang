# 1E–1G Integration and reversal

- Design status: accepted ([review record](phase1-progress.md#1e1g-review-and-acceptance))
- Implementation status: implemented locally

This component design applies [runtime ownership](phase1-runtime-design.md)
and [declaration ownership](phase1-declaration-design.md) at the real Product
boundary. The external tasks are to activate approved providers, consume the
selected graph and reopen unchanged workspaces under either distribution.
All 1G rows of [the accepted architecture](future-architecture-v3.md#1g-exit-evidence-and-rollback)
apply. This is a local verification plan. No new CI check or Product service.

## 1E Construction and failure boundaries

    Coding selection -> Harness declaration/evaluation -> sealed IR
    Session -> Component Host (prepared activation) -> provider_runtime
    Session -> graph Binder -> runtime.provider -> runtime.bundle
    Binder -> host RegistrationScope -> runtime.registration

The 1B aliases already connect these components. Retain the existing binding
and factory/disposer contracts, with no additional adapter object or second
registration owner. The Binder constructs the initial shared context from
owner generation, scoped collector and facet slices. Component Host replaces
binding_inputs from the selected binding_spec before invoking the factory.
DependencyBinding.require enforces the declared facet view. Resolve
two declared dependencies separately. Skip missing optional ones. Reject
missing required facets before invoking the factory. Binding inputs grant
no new API. A stale runtime capture or committed scope cannot authorize a
fresh operation. Previously handed out Python values remain ordinary objects.

Walk approval, deferred import, sync and awaited construction, validation,
publication, activation commit, cancellation before and after publication,
abort and teardown in the order specified in the runtime design. Check
wrong-type and wrong-facet outcomes separately, original bundle identity,
staged and pending release counts, committed import locks, polluted realm,
and retryable versus terminal registration failures. No graph publication
on failed construction. Binder cancellation during old graph retirement
joins cleanup and records the committed generation. Separately, Session
activation commit failure aborts uncommitted preparations in reverse order,
retains pending cleanup and may tear down the newly published graph via
catalog rollback or graph disposal. Verify these paths separately with the
original cleanup owners.

## 1F Production and compatibility fixtures

Coding source -> existing materializer and reservation -> document or
approved Definition -> independently approved factory -> Session -> release.
Keep coding.base inert. Keep both checked-in LSP and Arch Definition files
byte-identical. This supersedes the proposed spelling change in 1C. Their
private V2 spelling is now an alias of the same public implementation.
Changing source bytes changes the distributed artifact and a Definition
using only the new spelling cannot run on the old SDK. Test the public
spelling separately on new SDK inputs, including reservation rejection.
Preserve both exact-source grants and compare the three sealed declaration
results, selected versions and use/disposal through existing Product paths.

Separately pin the baseline guide Definition and provider source, and use a
distinct freshly authored pair with async behavior. Both use only exact
named imports from the PLC8 runtime facade in provider code, empty distribution
grants and independent host authorization. Observe consumption, original
value, one release and denied broader imports through the real Component Host.
Keep fixture construction and observations outside Product.

## 1G Local proof and rollback

- A manual SDK probe in scripts/arch resolves absolute, relative, alias and
  dynamic imports including the finite root export map. Reject unknown
  dynamic targets. Check transitive module loads under Harness denial in
  fresh processes including CLI, all leaves and compatibility entries. Resolve
  public hints recursively including aliases and dataclass fields. Inject
  violations and stdlib controls separately. Compare the 1A snapshot,
  accounting only for internal defining module names and removed dependencies.
- Use separate interpreters with baseline and candidate src. Exchange actual
  artifacts both ways. Exercise malformed inputs, CLI, Worker framing and the
  accepted ownership and lifecycle cases. Use private disk-backed test
  directories for an old → new → old reopen of the same settings, lock,
  selections and persisted transcript. Compare history and usable tools.
  Verify installed selection and interrupted install behavior separately.
- Record fixture names, source versions, results and any unavailable cases
  in the progress evidence. Stop rollout on mismatch. Revert offline and
  host wiring, then authoring and runtime with aliases in reverse dependency
  order, or restore the baseline distribution as a unit. Reuse existing
  artifacts, settings and history. No state repair, reset or broader grants.
