# Project Plugin environment v1

- Authority: detailed design for 6C under [ARD-033](../../decisions/accepted/ARD-033-plugin-team-adoption.md)
- Design status: accepted
- Implementation status: implemented on the 6C candidate, see [delivery](adoption-evidence.md#6c)
- Owners: Harness CLI distribution, Package Product, Coding UI

## Operator and files

The reserved local terminal accepts `/plugins project` followed by
`export local|remote NAME WHEEL...`, `status`, `plan` or `sync SHA256`.
Keep /plugins status, help for other clients and all existing action grammar.
Use the existing local-only bindings, attachment and command conflict checks,
worker thread and workspace/Session guards. No model, settings, startup, GUI
or RPC entry. No installation from an arbitrary project-provided URL or path.

Export a release set from one to eight explicit canonical Wheel files
under an operator-chosen source alias. It does not infer a source from
installed paths. Inspect once per specified input, enforce the existing
Skill/Prompt profile, reject duplicate plugin IDs and command identities
within the set, and validate proof with current user policy. Remote sets
require signed releases. For local only, encode explicitly unsigned input
as null publisher under existing policy. A present invalid proof fails.
No automatic fallback. Create a pair under .loushang in the invocation
workspace, ready to review and commit. Refuse overwrite. To update,
generate in a clean author workspace and replace both tracked files together.
Use bounded regular files, no link traversal below the resolved workspace,
directory descriptor and exclusive creation. Publish the lock last.
On interruption an incomplete pair is unusable. Report it and allow
operator recovery by restoring both files. Never remove existing content.

- plugins.toml has schemaVersion integer 1 and plugins array of tables.
  Exact fields per entry are id, source (local or remote), name (5D
  registry alias or 6A private endpoint alias) and enabled (boolean, true
  on export). Operators can edit alias and enablement without rebuilding.
- plugins.lock is strict JSON with schemaVersion integer 1 and releases
  array. Exact fields are id, version, sha256, publisher and resources.
  Resources are ordered triples of kind, contribution ID and name as
  in the 6A catalog. Use the existing catalog identity and resource rules,
  one or more documents per package. Require exact unique ID correspondence,
  canonical names, digest and publisher shape, and no cross-release
  command duplicates. Both files are bounded to 64 KiB each. Reject
  unknown fields, types, duplicates, mismatched IDs, invalid numbers,
  invalid strings, mixed signed expectations for the same entry or unsigned
  remote entries. No private paths, URLs, tokens or key material.
- Neither file means no configured environment. Status, plan and sync
  perform no creation then. One missing file is an error. No implicit
  recovery from a partial pair. Existing workspaces and old hosts ignore it.

## Boundaries and one request

Use a project subpackage within harness.cli._discovery. The document
codec, pure comparison, release resolution and terminal orchestration have
separate change reasons. Pass immutable observations, a scope guard, the
existing inspection callback and a small caller-owned Product port for
read, Package and Desired. Coding supplies the binding, with the original
fenced routes and TUI command client. No imports of Coding from Harness.
Status and plan do not open a writing application or run repair.

1. Bind the current workspace identity, scope and existing POSIX epoch.
   Observe one read-only Desired snapshot and data catalog under that epoch,
   use the Product binding identity plus ReleaseBindings and one policy
   observation. Build one installation lookup for this snapshot. Separate
   desired selection and publisher evidence from actual use. Match exact
   plugin, version, digest, source identity and current binding trust for
   installed targets. Unsupported or ambiguous current owners, an untrusted
   target or known incompatible history cannot be called aligned. Report
   current refusal separately from eligibility to update to a different
   trusted version. A signed capture may already bar unsigned use even
   without a committed Desired change.
2. Offline status reports missing, changed, matching, enablement difference
   or refusal. No source enumeration, network or changes. Plan adds exact
   steps in stable plugin ID order. Install missing or removed, update only
   if numerically newer, reject same-version replacements, unknown ordering
   and downgrades with rollback guidance. Enable or disable separately as
   needed. Leave other installations alone. Preflight conflicts within the
   requested set. External resource conflicts, admission and actual commands
   remain subject to current Product and Session checks.
3. Resolve only pending package changes. Derive canonical filename from
   locked ID and numeric version. Read only the selected local members
   and adjacent proofs through named directories. Fetch one bounded index
   per referenced remote endpoint per operation. Require exact v2 claims,
   proof and policy on the index. Plan does not fetch remote Wheels.
   An unavailable/incomplete release blocks planning. Bind a deterministic
   confirmation digest to both raw documents, workspace identity and scope,
   Desired revision and current target identities, proposed steps and
   evidence for each selected input (including local root and proof,
   or 6A endpoint and index pin). Never expose a token credential.
   Tokens are stale-choice guards, not secrets or grants. Display ID,
   version, digest, requested source and publisher, actions, state impact
   and risks before presenting the exact sync command.
4. On explicit sync first require a well-formed token. Rebuild observations
   for this new request, reject changed confirmation before Package writes.
   Download each needed remote member once. Verify each exact file,
   metadata, proof and policy before the first Product change. Use bounded
   memory for at most eight existing 2 MiB inputs, stable private staging,
   no alias re-resolution at submission. Reuse 6A staging for HTTPS.
   Give local selections their own stable private staging keyed by origin
   and bytes so unsigned compatibility remains local. Keep existing source
   history collision checks. Close and clean staging on every exit. An
   interrupted capture can be retried from the identical source. A different
   retained source identity may require existing recovery or a new release.
   Recheck scope and file-pair identity at submission. Apply captured bytes
   only, never a second mutable source choice.
5. Keep package and desired writes via existing Product owners. Guard each
   submission against observed predecessor and current trust. Use Product
   expected digest and the existing update anchor (revision and exact
   predecessor), install vacancy enforcement and desired revision compare
   on enable/disable. Reuse existing lifecycle routing and actor, no new
   persistent transaction. Treat each successful transition as its own
   invalidation. Refresh state, confirm exact revision, trust and expected
   enablement, and stop on concurrent drift or an unverifiable result.
   No additional full projection per unchanged entry. Preserve structured
   success/refusal/uncertainty and operation identity when issued, never
   infer success by parsing localized text. Scope changes discard stale
   reports. No guarantee against a compromised local account.
6. Install starts disabled. Updates preserve current enablement. If the
   project requests disabling an enabled release, disable before replacing
   it. Any failure, interruption or cleanup uncertainty stops further
   effects. Distinguish the confirmed prefix, current attempt and outstanding
   rows. Capture can change trust history before installation. Direct the
   operator to existing explanation, repair and a fresh plan. Do not replay
   or grant approval from project data. Already accepted operations use
   existing recovery, unaccepted writes require fresh approval. A completed
   sync planned anew has no actions and no source reads. Never mutate a
   running Session, remove unrelated packages or silently switch aliases.

## Verification and reversal

Exercise public terminal dispatch in independent fenced workspaces on Linux.
Use real single and mixed releases, signed loopback HTTPS and named folders,
missing or malformed files, duplicate and extra commands, stale lock, alias,
proof, inventory or source, inaccessible endpoint, revoked publisher, retry
after partial progress, satisfied offline status, cleanup and Session pins.
Record actual use and counts for source reads, document parses, snapshots
and indexes. Exercise legacy status and unavailable scope. Keep the current
PR definition. Disable this command family to revert the integration.
Project files can stay present. Installed revisions, signed history, repair
and rollback remain governed by the ordinary Product and trust rules.
