# Developer project verification components

- Authority: component design for ARD-031, under the [authoring boundary](phase1-artifacts-authoring-design.md)
- Design status: accepted
- Implementation status: implemented
- Owners: Plugin authoring, Coding and Harness smoke

## Project and build

In authoring.cli, add init DIR --template skill|prompt and check DIR.
Keep argument parsing and presentation in the CLI. The new init reuses
create_coding_data_scaffold with optional --plugin-id, --resource-name
and --version. Before creating anything, validate the same identity,
profile name and filename budgets and metadata read limit as check.
Preserve exclusive directory creation. Store a new
loushang-plugin.json exclusively in that new directory. Report any
partial creation, leave authored files intact and require a fresh
destination on retry. Never execute metadata. No changes to legacy layouts.
An existing source can opt in by supplying the same metadata explicitly.
No implicit discovery or conversion.

The recipe in authoring.coding owns exactly five fields, integer
schemaVersion 1 and string kind, pluginId, resourceName and version.
Reject duplicate, unknown, missing or ill-typed fields. Reuse strict JSON,
existing ID, kebab-case name and numeric version rules, the profile and its
source_body_path. Accept only Skill and Prompt. Use bounded regular file
capture with visible revision checks for the metadata (16 KiB) and one
Markdown document (1 MiB), reject linked project and resource directories
and linked files. The explicit local project and output directories are
under author control. No defense against a malicious local process replacing
parent paths during the check. Never search unrelated files. Report missing
metadata, identity problems, unreadable source and invalid document with
specific recovery guidance. Source success means identity and document
capture, not Product acceptance of frontmatter or semantics.

Use the profile's existing publish once in a private temporary directory,
with the same default contribution ID as standalone build. Use
inspect_coding_data_wheel once to validate the saved Wheel. Compare all
identity fields, resource label, contribution, kind, version and archive
SHA-256 to the build result. No recompile or extra validation CLI. Retain
immutable built bytes for optional --output-dir. After verified smoke and
temporary cleanup, publish those bytes through the existing exclusive Wheel
writer. A collision fails without replacing an artifact. A failed write
may leave partial output as with standalone build. Never report a failed
export as a usable artifact. Default check persists nothing. No cache or
index. Linear capture, build, bounded archive inspection and hashing plus
one ordinary disposable smoke. Its own capture, Product verification and
fresh Session costs remain necessary at that trust boundary.

## Disposable observation

The CLI injects a Protocol into the recipe. Its adapter accepts only the
private Wheel path and complete validated DataWheelFacts. The adapter owns
process lifetime, exit/JSON/digest checks and returns only normalized
observations. The recipe owns outer scratch, accumulated stages and export. Run the current interpreter
in isolated mode (-I -B) with the fixed installed Coding author smoke
module, explicit argument vector, no shell or stdin, private working
directory and separate home for Product state. No PYTHONPATH or project
module lookup. The installed interpreter and its packages are trusted.
Normal supported Product runtime storage rules still apply. POSIX is the
current smoke boundary. Refuse unsupported hosts without claiming admission.
Use a finite timeout, reap the child and remove private scratch on normal
completion, refusal, timeout or interruption. Keep child temp files under
outer scratch. Suppress raw stderr, details and arbitrary child output.

Verify the existing smoke JSON before crediting Product steps. Require
disposable workspace, offline transport, matching artifact digest, success
exit and status plus three passed stages for success. On failure credit
only consistent passed prefixes with matching digest, failure exit, known
failed stage and remaining steps not_checked. Handle setup failure,
unavailable child, invalid or inconsistent responses and digest drift as
failed verification with no unsupported Product claims. Never install in
the destination workspace. Product use proves the offline prepared input
only. No claim about live model behavior. No change to existing smoke JSON.

## Failure order

The recipe emits schemaVersion 1 with status, fixed stage states, optional
identity, digest and output path, failedStage, errorCode, hint and
cleanupFailed. Stage keys in order are source, build, validation,
verification (trusted disposable report), productAdmission, productSelection,
productUse and export. No usable observation (including pre-capture failure,
setup failure, timeout, unavailable child or inconsistent report) fails
verification with Product steps not_checked. A valid Product failure passes
verification of the evidence and reports the exact failed Product step.
Preserve all proven prefixes. Cleanup runs on every scratch exit. On
cleanup error, set cleanupFailed and always prohibit export, report nonzero
and advise checking temporary storage. Keep any earlier failedStage and
errorCode as primary. Otherwise record cleanup as failedStage, keeping
all proven statuses. Interrupted checks unwind scratch before propagating
interruption. Exercise cleanup failure with and without an earlier failure.

## Feedback, tests and reversal

Check emits a human report by default and --json emits one versioned report.
Include outcome, project identity when known, digest when built, source,
build, validation, Product admission, selection and use, optional export,
failed stage, stable diagnostic and actionable hint. Use passed, failed
and not_checked. Stop at the first failure and return nonzero. Bound and
sanitize output, keep source bodies and raw exceptions private. CLI usage
errors retain argparse behavior. Init reports source and the next check.
Check legacy commands, strict metadata, custom identities, link and clobber
refusal, altered artifact and inconsistent reports, timeout and cleanup,
offline import boundaries and real third-party Skill and Prompt use on POSIX.
Use explicit local probes alongside existing tests. No automatic test route
changes. Reversion removes the two commands and their isolated components.
