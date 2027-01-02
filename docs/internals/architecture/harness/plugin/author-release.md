# Signed author release tools

- Authority: detailed 6D design under [ARD-033](../../decisions/accepted/ARD-033-plugin-team-adoption.md)
- Design status: accepted
- Implementation status: implemented on the 6D candidate, see [delivery](adoption-evidence.md#6d)
- Owners: Coding authoring integration, Plugin authoring, Harness distribution

## Public surface and dependency direction

Rebind the existing installed loushang-plugin command to a thin
loushang.coding.authoring dispatcher. This supersedes only the installed
entry binding in phase1-wheel-design and the related G9 inventory source
path. Preserve the entry identity, non-product tool disposition and exact
inventory checks. Keep python -m loushang.plugin, the Plugin SDK and
old subcommands independent of host features. Keep the original signer
module, /plugins verify and /plugins publish, their syntax, output,
unsigned compatibility and trust rules. No new runtime entry point or
Product startup. A reinstallation picks up the console binding.

The dispatcher only selects on the first verb. Forward all existing
arguments unchanged to the existing Plugin CLI. Augment installed top-level
help with new verbs, the single build workflow, private key handling and
local-only publication. Load release dependencies only for those verbs.
Use the current project compiler, validation, disposable check, signing
functions, user policy, Wheel facts and static repository writer. Keep
host imports out of Plugin and Coding imports out of Harness. Reuse the
existing inspection callback contract. Share the Coding inspection adapter
between UI and authoring without importing UI from authoring. No service
or state beyond one synchronous request.

New installed verbs support human output and --json on POSIX.

- keygen KEY_FILE creates the existing private Ed25519 file and prints
  only public key and key ID. sign KEY_FILE PUBLISHER WHEEL inspects a
  single existing valid document Wheel and exclusively creates its JWS.
  No claim of trust or Product use at this boundary.
- verify WHEEL requires valid document content and a signed proof against
  current author policy. No implicit unsigned fallback.
- publish NEW_DIR WHEEL... accepts one to 32 already signed canonical
  releases. Reuse the 6A complete snapshot contract with a caller option
  to require signed members before publishing the index. The output is
  only a new local directory. No HTTP write, repository credentials or
  automatic discovery. Separate verbs independently verify their inputs.
- release PROJECT NEW_DIR --key-file KEY_FILE --publisher NAME is the
  single-build route for Skill, Prompt and composite projects. Existing
  init, check --output-dir and build verbs stay available. This route
  accepts one project and produces a signed one-member static repository.
  Multi-member publication can use the published Wheels without rebuilding.

## One release and failure boundaries

1. In private temporary space call check_project exactly once, using
   check_disposable_product and retaining the checked output. Stop on any
   failed stage or cleanup. The compiler, static validator and isolated
   Product smoke retain their respective checks. The child receives no
   signing key from this command. Load the key only after verification.
2. Sign the verified plugin ID, version and digest from that report with
   the existing statement format. The temporary Wheel has the compiler's
   canonical name. Create only its detached proof. Never rebuild, enumerate
   an output folder or select another file. Do not reparse the project.
3. Publish only via the existing writer, inspect the destination copy
   under its existing bound, match the release identity to the report
   and require proof under current user policy before exposing index.json
   last. This independent check at publication rejects changed bytes and
   keys unauthorized by the current policy. Do not claim consumer
   admission. A separate consumer verifies with its own user policy.
   The private directory and local account are trusted against malicious
   simultaneous writes. No guarantee of durability across power loss.
4. Key operations reuse the existing exclusive mode-0600 writer and
   bounded private no-follow reader. Accept key file paths only, never
   inline keys, password options or tokens. Do not include private paths,
   raw arguments, exception text or secrets in new reports or parser
   errors. Instruct operators to store secrets outside the project,
   repository and publish directory. Generate no trust configuration.
5. On valid invocation return 0 on success and 1 for operational refusal.
   New machine reports are one JSON object with schemaVersion 1, command,
   status and public evidence or stable failed stage and safe hint.
   Syntax errors exit 2 with safe usage. Include exact ID, version and
   digest for each successful artifact operation and distinguish disposable
   use from signature checks. Publication failure can leave partial members,
   never overwrite or delete existing user files. After a late cleanup
   failure the index may already exist. Report uncertainty and require
   inspection and a new destination before retry. Never auto-retry.

## Proof and reversal

Use isolated Linux console dispatch and the independent module.
Compare legacy results and host imports. Prove one metadata read, one
build and identical digest through actual offline Product use, signed
copy, public verification and repository parsing. Check missing proof,
wrong key, revocation, tamper, partial output, overwrite, unsafe key,
argument redaction and status codes. Cover composite and single files.
Use temporary repositories only. Keep existing PR gates. Reverting the
console binding and corresponding inventory restores the former entry,
without migrations or changes to accepted releases or policy.
