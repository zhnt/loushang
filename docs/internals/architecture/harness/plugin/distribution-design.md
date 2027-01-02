# Local distribution components and detailed design

- Authority: 5D Target under ARD-032
- Design status: accepted revision 2
- Implementation status: implemented
- Owners: Harness CLI and Coding local binding

## Invocation and source lifetime

Add optional local capability via Coding ui/product_binding on the same
default binding as inspect. Harness cli/_plugin_center delegates to a
private discovery subpackage for grammar, registry, query and reporting.
Reuse InspectWheel, WheelCandidate and a single full management read callback.
Add only a pinned change callable taking the existing change arguments and
expected digest. Keep Plugin SDK, public author reports and old commands
unchanged. Reuse reserved dispatch, conflicts, stale Session and workspace
identity checks before worker work, before writes, before Product routing
and after waiting. Late failure means uncertain outcome, check state before
retry. No prompt fallback or default authority for custom handlers.

1. /plugins browse DIR reads just that directory. Quote spaces and apply
   install path restrictions except suffix. Relative to captured workspace.
2. /plugins sources lists names and bounded printable absolute paths without
   probing targets. /plugins source-add NAME DIR and source-remove NAME
   explicitly manage up to eight entries. /plugins browse-source NAME reads
   just that entry. Allow local mounted paths under the same rules. Names
   match [a-z][a-z0-9_-]{0,31}. Reject duplicates and missing removals.
3. /plugins check-updates reads all configured entries once. Never auto-select.
   /plugins apply install|update PATH.whl SHA256 takes an explicit file
   and 64 lowercase hex digits from a report. No implicit latest or rescan.
   This is a byte pin, not proof of listing, freshness or source trust.
   Explicit choices remain possible after conflict or incomplete observation.

Use a separate workspace .loushang/plugin-sources.json with strict integer
schemaVersion 1 and sources mapping names to absolute directory strings.
Bound to 32 KiB, reject duplicate fields, malformed values, nonregular files,
links at state directory and file, and unknown schema without rewriting.
Missing means empty. POSIX first, serialize edits with advisory lock on
the state directory, reread under lock and atomically replace via private
same-directory temporary file. Cleanup on handled failure, ignore stranded
temps. No power-loss durability promise. Removal works offline and never
deletes packages. Older clients ignore this file. Treat configuration as
untrusted input. No credentials, URI, shell, expansion or automatic execution.
Explicit directory ancestors and workspace are locally controlled, as for
inspect. Reject linked source directory leaf and Wheel leaf. No protection
against hostile parent swaps or blocking mounts. Limit support to trusted
local workspace and explicitly requested local or mounted directories.

## Snapshot and failures

Bound each shallow scan to 512 directory entries and the request to 64 Wheel
paths. No recursion. Mark truncation, unreadable or changing directories,
invalid Wheels, unknown comparison and missing sources explicitly incomplete.
Compare visible directory identity and revision before and after. No atomic
filesystem snapshot claim. Deduplicate equivalent directory identities within
the request while retaining aliases. Inspect each distinct observed path once
via the existing bounded 5B profile. No install or extraction. Build indexes
once by ID and numeric version (one to three decimal components padded with
zeros, retain original labels). Group distinct archive digests at equal
versions as conflicts across or within sources. Report alternatives across
sources even for different versions. Identical mirrors are not conflicts.
Keep all valid candidates visible within scan bounds. Show origin (directory
or alias with directory), validated filename, ID, version, SHA-256, kind,
contribution and resource name. No raw errors or unsafe terminal text.

Read projection v1 once when there are candidates. Validate unique matching
identities and selected revision shapes. Show Desired state and version,
new, removed, older, newer, equal or unknown. At equal versions separately
show observed digest equality or difference against packageContentDigest.
Only the fenced local Wheel path projects archive SHA-256 via committed
root artifact_digest (plugin_management/package_product). Label this
comparison conditional on that route. For unproven provenance keep content
identity unknown and flag possible same-version replacement. Never infer
Session use, compatibility, or absence of updates from missing evidence.
Reject malformed management reads. Expected linear work in scanned entries,
bounded validation bytes, returned observations and management rows plus
bounded display ordering. No per-candidate management queries.

## Submission and verification

Coding passes the expected digest to the existing single-file
FencedPackageCliRoutes.change_terminal. Keep its platform, fence and scope
guards. Carry an optional expected SHA-256 only on this explicit data request
through _change and the POSIX source capture boundary. Preserve existing
call signatures for unpinned consumers via defaults. Never silently omit a
requested pin. Use Product's existing _read_source regular-file, size,
descriptor and visible identity checks, filename policy and SHA-256 on the
actual bytes in _WheelSourceCatalog._capture_validated. Reject mismatch
before source record lookup, publication, journal append or routing.
No new scratch or alternate source identity. The same body goes through
existing validation and controlled publication. A later external replacement
cannot change that selection. Existing epoch setup and locks are unchanged.
Return recheck guidance for pinned pre-routing refusals without claiming
every refusal is a mismatch. Preserve operation evidence after routing.
Keep original_source stable for exact replay and retain existing refusal of
same filename with different path or content. Preserve operation repair
guidance, enablement and new Session rules of ARD-027. Old install/update
remain direct unpinned operations.

Opt-in Linux probes cover real 5C Skill and Prompt discovery, installation,
Session use and update, invalid entries, aliases, conflicts, partial reads,
registry refusal and offline removal, source replacement before and after
capture, original path replay, call counts and access scope. Check old routes and zero automatic
discovery. No change to required checks. Revert by removing the new commands
and binding. Existing workspaces need no conversion.
