# Team distribution architecture, components and detail

- Authority: 6A under [ARD-032](../../decisions/accepted/ARD-032-plugin-distribution.md)
- Design status: accepted
- Implementation status: implemented
- Owner: Harness CLI with the existing Coding binding

## Boundary

A team needs to share exact tested releases without a shared consumer
filesystem. 5D understands directories and Product accepts local captured
files. Extend explicit POSIX /plugins requests on that same default local
binding. Keep custom handlers, Session startup and lifecycle replay offline.
Host the static directory with the team's existing HTTPS service. Publishing
requires filesystem access to its release root or a separate deployment of
the whole snapshot. No upload API, background traffic or SDK dependency.

    publish -> bounded copy -> InspectWheel -> index last
    remote -> named endpoint -> HTTPS index -> 5D comparison
    remote-apply -> endpoint and index pin -> selected bytes -> InspectWheel
                 -> PinnedChange -> existing Product source and Desired owners

In cli/_discovery put this under team. Catalog owns the strict wire profile
and publication, transport owns user settings and bounded GET, the request
handler owns choice and temporary custody. Consume existing callable ports
for inspection, one management snapshot, scope guard and pinned change.
Extract common rendering from query. Lazy imports only on explicit action.
No new Product installation or workspace source format. Separate user
endpoints prevent a checked-out workspace from directing authenticated
traffic. Existing check-updates remains local only.

## Producer and wire

/plugins publish NEW_DIR WHEEL... takes 1 to 32 explicit local paths
using 5D path rules. Operator controls the target parent. Require exclusive
directory creation. Copy regular no-follow bounded inputs once (2 MiB each)
under their original safe canonical filenames. Inspect each private copy
once via Coding's inert profile and use its facts. Reject invalid bodies,
duplicate filenames or digests. Publish index.json exclusively last after
scope recheck via complete temporary file and atomic no-replace link.
Partial directory is unpublished. On error remove only owned temporary
files and retry with a new destination. Keep snapshots immutable and
deploy whole, or switch server routing after completion.

Index is strict duplicate-free UTF-8 JSON up to 256 KiB with exactly
integer schemaVersion 1 and releases array of 1 to 32 objects. Each has
exactly pluginId, version, sha256 and resources (1 to 8 ordered unique
[kind, contributionId, name] arrays). Limit identifiers to safe ASCII
tokens bounded to 128 characters with the existing Product terminal
constraints, plugin ID lowercase alphanumeric starting with letter,
numeric release with up to three fields, lowercase hex digest length 64,
kinds skill and prompt. Derive canonical filename from SDK helper only.
Reject unsupported, extra, ambiguous and duplicate rows as a whole.
No catalog supplied paths or URLs. The catalog is advisory. Reconstruct
WheelCandidate and require exact equality with the downloaded file facts.

## Reader and transport

Configure explicitly outside the workspace in ~/.loushang-plugin-repositories.json
as a strict UTF-8 JSON map of up to eight 5D names to objects with url
and optional token. Bound to 32 KiB. Require a regular no-follow single-link
file owned by effective uid with private permissions. Trust user home,
OS, environment and operator configured endpoints. No credential on command
line, source URL, console, child process arguments, diagnostics or disk
outside this user-supplied file. No auto credential lookup or fallback.
Only send optional bounded bearer text to that exact configured base.
Require lower-case ASCII HTTPS DNS name with optional valid port and
simple slash-separated ASCII segments. Reject IP literals, userinfo,
escapes, dot segments, query, fragment, controls and ambiguous separators.
Only append fixed index.json or derived filename. No cross-origin access,
redirects, cookies, proxy environment or custom trust bypass. Use installed
httpx AsyncClient in the existing worker with default certificate and
hostname checks, trust_env false, no redirects, fresh client per GET.
Bound asynchronous I/O by 15 seconds per GET and 5 seconds inactivity.
Use raw streaming, identity encoding, require 200 and one valid bounded
Content-Length and exact byte count. Reject transfer encoding, truncation,
excess observed bytes and compression. Distinguish denied, transport
failure, invalid catalog, changed selection and Product uncertainty with
fixed messages. Never interpolate exceptions. TLS identifies the configured
service. Until 6B no publisher authentication, freshness or rollback defense
against an authorized server. Say so on remote reports and successful apply.

## Choice and failure handling

/plugins remotes lists names only. /plugins remote NAME fetches one index
and no Wheels, shows URL without credentials, candidate comparisons and an
explicit command pattern. Pin SHA256 over base URL and exact index bytes
with unambiguous framing. /plugins remote-apply install|update NAME PIN SHA256
recaptures user settings and one catalog, verifies pin before fetching
exactly one artifact by row digest. Recheck digest and metadata. Scope
checks before network requests, staging and submission. A change after
capture cannot affect those bytes. No automatic action on new releases.

Use a private 0700 directory under user home reserved for staging, check
owner and no symlink. Serialize staging via directory flock. Derive a
stable subdirectory from base URL and artifact digest and use the canonical
filename so replay retains original_source even if the index evolves.
Exclusive regular file, cleanup after routing on success and failure.
A crash leftover can be reused only after verifying private regular
single-link custody and exact downloaded bytes. Refuse unsafe leftovers.
Advise explicit cleanup when idle. No persistent cache reads in discovery.
Product recaptures with 5D digest pin before mutation and retains normal
same-name source restrictions. Repair and rollback use local custody.
Late failure means inspect current state before retry. Removing endpoint
configuration does not revoke installations. Revert removes only commands.

## Verification

Use controlled local HTTPS service with test-only CA and DNS mapping.
Verify independent author and consumer, compound upgrade, pinned rollback,
anonymous and bearer reads, access denial, offline, stalled or cut body,
limits, substitutions, malformed indexes, redirects and no credential leaks.
Count calls and deny implicit requests. Keep Linux probes opt-in and run
existing non-live checks. No real publication or gate change.
