# Phase 3C — Lifecycle cost during legacy enablement

- Authority: Harness Plugin refinement under [ARD-025](../../decisions/accepted/ARD-025-plugin-upgrade-admission.md)
- Design status: accepted
- Implementation status: implemented
- Evidence: [manual operation counts](scalability.md)

## Decision and boundary

First-party installation and enablement must remain separately durable
commands. Both revalidate the authoritative state at commit. The intervening
locked readers of the same ledger can share a validated, immutable view of
one source version inside one synchronous managed migration. Reuse the
Desired owner's existing recovery facility. Assembly owns the operation
boundary. No Session state, cross-plugin cache, new index or authority.
Keep ordinary selection, explicit management and maintenance, exact
verification, Product and portable behavior unchanged outside this scope.

Count work by actual source generations and operations. For P migrated
plugins with H preceding Desired events, full commit validation and the
first ordinary read of each stable generation still cost O(P(H + P)) in
aggregate in the worst case, plus existing management and activation costs.
A changed or untrusted source can still force every read to replay. Retain
at most one additional O(H + P) read view per synchronous migration.
There is no baseline migration work on a current receipt. Keep projections
keyed by their original journals and invalidate them on the original rules.

Retirement and deletion must independently check live references. Preserve
their existing bounded batches, resumption, reservation fences and exact
writer checks. Verify page budgets, held leases, retries, revocations,
large unrelated history and GC races locally. No evidence here justifies
sharing admission state with deletion. No store, SDK or PR route change.
