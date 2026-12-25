# Operation-scoped Desired reads for managed migration

- Authority: component design under [migration cost](migration-cost.md)
- Design status: accepted
- Implementation status: implemented
- Owner: Harness Plugin management

Use the original managed assembly helper for legacy enablement. Under
the existing interactive Linux session projection predicate only, enter
desired_recovery_reads for lifecycle.desired.path around the synchronous
migrate_legacy_enablement call. Otherwise use the ordinary call. The
existing managed Protocol already supplies the ledger and migration port.
Do not extend a scope into resource publication, acquisition, another
provider, diagnostics, first tool or release. A migration refusal propagates
after scope cleanup. Do not share nested reads with an outer operation.

Keep all ledger locks and the existing read algorithm. Only the exact
ledger, thread, absolute path, load policy and GC gate identity qualify.
Require a stable regular single-link source and compare device, inode,
size and nanosecond modification and change times under the lock. Missing
files, links, repair, replacement or uncertainty do not establish reuse.
Never cache absence. Strict reads and commits always consult their own
source. A write changes identity before the next read. On exit clear the
view and deactivate inherited contexts, including on exception.

Measure reads, commit loads and projection writes separately on fresh
base and eager LSP, require fewer loads and the same unique checkpoint
sequence. Exercise normal reopen, direct resume, first read, close, old
reader, changed source, repair, interrupted retries and GC and retirement
cost probes. Reverting the caller alone restores the prior behavior.
