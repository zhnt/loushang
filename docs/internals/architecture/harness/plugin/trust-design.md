# Signed data releases and current trust

- Authority: 6B under [ARD-032](../../decisions/accepted/ARD-032-plugin-distribution.md)
- Design status: accepted revision 2
- Implementation status: implemented on the Plugin lane
- Owners: POSIX Coding Package Product, Harness CLI, management and Session

## Architecture and boundaries

6A proves bytes from an endpoint. Teams need a portable publisher binding
under their own keys even after removing the endpoint. Preserve unchanged
5C and 5F archive bytes, installed revisions and 5D selection pins.
Limit signing, publication and preflight to Skill and Prompt releases.
Apply Product enforcement uniformly to all ordinary fenced POSIX Coding
local-data records. This includes single Theme records sharing the class
and old records without kind. Preserve Theme under absent policy or explicit
unsignedLocal listing. Do not extend the signer or team profile to Theme.
Provision unsignedLocal before enabling policy for existing local IDs.
No Worker, dependency, extension, native, legacy conversion or SDK changes.

    Author host -> inspect once -> detached compact JWS
    Local sidecar or v2 team index -> Product source capture -> journal
    Product binding -> candidate, new management acceptance and recovery listing
    Enabled selection -> current offline trust -> existing Session composition

In Harness package_product add a small release_trust subpackage with a pure
statement and crypto codec and a user policy reader/evaluator. Depend on
installed locked joserfc 1.7.4 and cryptography (declare joserfc directly
for host installs), never import CLI or Coding there. No new SDK dependency.
Use the same decisions for preflight and Product. CLI owns publication,
choice and reports. Coding authoring owns the explicit private key tool.
Product retains signed evidence. Management retains sole Desired authority
and accepts an optional minimal admission callable for new operations.
Keep policy outside workspace and all publisher private material outside
Product state. No remote trust service or polling. Trust the OS, user home,
clock, operator policy provisioning and existing private Product custody.
No protection from a compromised account, host downgrade, deliberate policy
removal by the administrator or replay of a still valid signed release.
No claim of content safety or repository freshness.

## Profile and policy

Use JWS compact (RFC 7515) with fully specified Ed25519 (RFC 9864).
Allow exactly protected alg Ed25519, typ loushang-plugin+jws, kid as
lowercase hex SHA256 of 32 raw public bytes. No embedded keys, key URL,
critical headers or algorithm choice. Exact canonical JSON header and
payload (sorted keys, no whitespace, ASCII only), canonical unpadded
base64url segments, 64-byte signature. Enforce size (4096 bytes), exact
shape, lengths, no duplicate keys or unknown fields before library verify.
Payload has integer schemaVersion 1, publisher (5D name rules), pluginId,
version (exact authored filename rules), sha256 (lowercase 64 hex).
Compare exact canonical statement to verified identity. Use only policy
key selected by fingerprint and bound to publisher and plugin ID.
No arbitrary key import from the envelope.

User installs ~/.loushang-plugin-trust.json manually via atomic replacement.
Strict duplicate-free JSON up to 64 KiB, regular private single-link owner
file with no final symlink. Require integer schemaVersion 1, plugins map
(up to 128 plugin IDs to publisher names), unsignedLocal (up to 128
distinct plugin IDs, disjoint from plugins), keys array (up to 64 unique
public keys). Each entry has publisher, publicKey (64 lowercase hex raw),
notBefore and expires (nonnegative integer UTC epoch seconds, half-open,
positive window) and boolean revoked. Reject malformed policy completely.
Index by computed fingerprint once per observation. Rotation adds a
second key for that publisher. Revocation or removing a key blocks every
release using it. New signatures for new versions. No rewrite of historical
proofs. Expose bounded reason codes for bad format, identity, key, signature,
time, revocation, missing proof or policy. Never emit input exceptions.

A missing policy preserves existing local unsigned releases. With policy,
only explicitly listed unsignedLocal IDs may use that path. A present
proof always requires verification, even for an unsigned-allowed ID.
Missing policy never approves signed data. Within a Product source catalog
any signed history for an ID bars unsigned capture and use for that ID,
including rollback to unsigned. Provision trust before migrating and
retain signed recovery releases. With no policy, an unsigned copy from
outside existing custody has no authenticated provenance. Use strict
policy to prevent stripping on first use. 6A installations lacking proof
remain pre-upgrade local compatibility records. No new unsigned remote
installation, including from v1 catalogs.

## Signing, publishing and use

Provide explicit python -m loushang.coding.authoring.plugin_sign with
keygen PRIVATE_PATH (new private PKCS8 PEM file, mode 0600, exclusive,
print public key and fingerprint only) and sign PRIVATE_PATH PUBLISHER
WHEEL (read owner-private bounded Ed25519 PEM, inspect local data once,
write WHEEL.jws exclusively, no overwrite). Keep signing keys on the
author host. Add /plugins verify WHEEL for offline sidecar and current
user policy preflight, showing the bound ID, digest and publisher or
local compatibility and no Product grant. Use fixed trust diagnostics
on terminal pre-routing refusals. Preserve unsigned v1 report formats.

Publish reads one optional adjacent .jws per original source, refuses
bad proofs, requires all signed or all unsigned. Signed publication checks
policy and embeds compact proof in each release as proof, index schemaVersion
2. Unsigned v1 publication remains for old readers only. Preserve 6A index
limit. Query both versions, show publisher status per release with one
policy snapshot. V1 read-only on this host. Remote apply requires v2 and
current selected proof before Wheel GET. Bind proof by pinned index and
exact downloaded facts. Supply sidecar during stable 6A staging, private
exclusive or exact safe leftover, clean both. Require proof independently
for reserved remote stage inputs at Product capture. No alternate local
retry after trust refusal. All earlier network and scope constraints apply.

## Custody, activation and recovery

At _WheelSourceCatalog capture for data only, read the adjacent bounded
regular no-follow sidecar once. Under existing source lock after digest and
before controlled publication or existing reuse, check exact statement,
current trust and signed history. Require exact proof equality for reuse.
Extend only the data binding codec with optional releaseProof covered by
recordId, and project onto local policy binding and authority revision.
Unsigned records keep the old wire keys, hash and policy representation.
Signed proof cannot be absent or null in extended form. Reopen offline
without the original file or sidecar. The first signed source record establishes
the unsigned exclusion even if later Product admission fails. Desired can
still show a prior unsigned selection. Preserve held Sessions, show the
exclusion on rollback listing and recover via a valid signed new version.
Older hosts may reject new records.
Back up before migration, retain matching host and state together. Never
delete journal rows to downgrade.

Recheck Product candidate admission and fresh install, update and enable
management acceptance, including repair and rollback. Inject a Coding
catalog callback into fenced management via the existing application
factory. Use exact controlled source, digest, plugin and version from the
target revision under existing GC and management guards. Management
supplies the install mutation revision or staged update revision to the
callback. Enable commands omit a revision. For a new enable, management
must resolve the installed revision from Desired by exact installation
key at the expected inventory revision inside those guards. Never skip
the actual selected revision on account of the empty command field.
Stale commands follow existing inventory conflict handling. Commands for
installations without a package keep the existing management path. The
callback takes a revision and never calls back into management. Match only data
catalog records, leave other profiles alone. Read the scoped catalog once
at this authority boundary without acquiring another GC or management
guard. Disable, removal and cleanup stay possible. Admission linearizes
at new management acceptance, after existing-operation lookup. Accepted
durable intents finish under the original authorization on idempotent
replay, even after policy change. Never infer a new authorization from
that settlement. An unaccepted repair needs fresh approval and may stay
pending until policy is restored. No mutation of old history.

Use one current policy snapshot and signed ID index across a rollback
report. Mark refused versions unavailable with reason. Submission repeats
observation plus normal admission. At fresh enabled external ID enumeration
index policy bindings once. Omit an entire refused release before Session
composition. Keep Desired unchanged and other packages available. Recheck
exact fresh selected manifest before new use, fail closed if policy changed.
Respect held Session pins, no retroactive termination. Report installed
current trust status via /plugins rollbacks alongside historical reasons.
Do not treat enabled state as evidence of selection. No source or sidecar
lookup on startup, restore, tool call or close. Read only local policy
and captured bindings when needed. No global cache or extra state ledger.

## Acceptance

Opt-in isolated Linux verification covers real offline author projects,
local and team signatures, independent users, one build each, digest
and publisher mismatch, malformed and missing evidence, validity windows,
key rotation, revocation, old workspaces and unsigned behavior, direct and
pinned changes, interruption, offline rollback eligibility and fresh versus
held Session input. Check Theme compatibility, revoked re-enable, stale
enable, recovery around acceptance, failed signed migration and old replay.
Count policy and source reads per snapshot. Keep PR
gates unchanged and run applicable existing non-live regression.
