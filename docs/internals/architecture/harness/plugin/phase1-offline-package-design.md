# Phase 1D.1 — Offline package authoring and validation

[Directory reuse](protocol-b.md) refines only within-call handoff and document reuse.

[Stage A](protocol-a.md) refines matching and explicit validation. Other clauses survive.

[Protocol and artifact refinement](protocol-artifacts.md) retains the existing external boundaries.

- Authority: component design under [ARD-023](../../decisions/accepted/ARD-023-plugin-sdk-independence.md)
- Design status: accepted ([review record](phase1-progress.md#1d1-review-and-acceptance))

> **Partially superseded on 2026-12-25.** The [current component design](phase1-artifacts-authoring-design.md#allowed-dependencies-and-interfaces) replaces the module ownership and import graph below.
> The compiler and writer share `artifacts.packages.spec`. The writer has no compiler dependency.
> The original behavior and compatibility constraints remain in force.

- Scope: package, write, validate and explicit developer conformance.
  Wheel tools and CLI assembly have separate 1D.2 work. This builds on
  the [1C boundary](phase1-declaration-design.md).

## Tasks and component choices

An author compiles immutable data into reproducible bytes, writes a new
tree, checks a bounded local package and may explicitly approve execution
of a Definition. The host inspects metadata and separately establishes
source trust, selection and publication. Shared parsing must give both
callers identical schema decisions without transferring trust.

| Function | Owner and package | Boundary |
| --- | --- | --- |
| Produce artifacts | plugin.offline.package | Keep reservation generation, canonical bytes and managed actions together. No live registration. |
| Write a tree | plugin.offline.writer | Validate all relative names and collisions before creating a fresh tree. Preserve existing failure and no-overwrite behavior. |
| Check a package | plugin.offline.validation | Present engine diagnostics and verify actual file contents. Success makes no admission, selection or use claim. |
| Open a bounded file | plugin.offline.capture | Move the existing contained capture primitives unchanged. Preserve root identity, limits, binary mode, portable metadata and link checks. Harness callers retain aliases. |
| Inspect a manifest | plugin.offline.manifest | One PluginManifestParser with parse, parse_file_set and revalidate. Return inert descriptors, never a verified revision. |
| Describe metadata | plugin.protocol.manifest and plugin.protocol.engine | Own PluginSource, PluginManifest, ResolvedPluginPackage, pure manifest rules and engine negotiation. These are inert descriptions. Harness retains verified and published subclasses, trusted root choice and every verification handle. |
| Encode a resource | plugin.protocol.resource_item | Own the immutable payload fields, canonical locator, supported kinds, version, strict decoding, wheel body check and fingerprint. |
| Verify a resource | harness.plugin_authoring.resource_item | Keep reservation, candidate and published locator checks in the host. Do not inject a host resolver into the codec. |
| Execute a sample | plugin.offline.conformance | Preserve explicit approval, exact entrypoint checks and developer-only execution. No import of this operation by the inert path. |

Keep resource decoding separate from verified acquisition. Extract a frozen
slotted ResourceItemPayload base with from_dict returning Self via cls.
The host ResourceItemDeclarationPayload is a fieldless subclass with empty
slots. It keeps from_candidate and from_reserved_declaration. Host builders
continue requiring the concrete subclass. Offline code constructs only the
base and exchanges wire dictionaries with the host. Neither trusts an
offline object for provenance. Keep a single payload encoder and tests for
host class identity on decode, equality within each caller, fingerprint
parity and rejection of foreign payloads. Consolidate the locator kind
alias with the protocol. Keep schema constants and diagnostic codes fixed.

## Imports and interaction

Original extraction graph (historical)

```
public facade → offline.writer → offline.package → protocol resource and IR
                             → offline.validation → offline.manifest → offline.capture
offline.conformance → offline.validation and offline.manifest
offline.manifest → protocol.manifest, engine, declarations, locators, strict_json
Harness parser compatibility imports → offline.manifest
Harness verified descriptors → protocol.manifest
Harness resource adapter → protocol.resource_item
```

Use explicit imports at legacy host paths, forwarding private root modules
only for compatibility. Keep the root export order. Shared code never
imports Harness, Coding or a private host helper. The manifest parser
belongs with contained filesystem operations because its directory identity
and revalidation contract is inseparable from its path semantics. The
protocol leaves contain no ambient file access. protocol.manifest owns
PluginManifestError, package root alias conflicts, enabled flag, manifest
string checks, metadata freezing, contribution index decoding and the engine
diagnostic adapter. Both directory and file-set paths call the same named
rules in their existing order. offline.manifest retains capture, root and
member resolution, identity, link checks and fallback behavior.
protocol.engine alone computes required features from the index. The
compiler sorts required_plugin_engine_features(index) before serialization.
Verify mixed provider/resource and action-bearing Skill bytes against V2. Host and author use the
same parser class. Harness independently captures, verifies and binds
the actual source. No author-supplied path, captured bytes or descriptor
can stand in for a host trust decision.

1. Compile and write with the existing version profile. Preserve content,
   deterministic order, hashes and action enablement. Reject unsafe names
   and existing destinations before overwriting any file. Validation failures
   leave the generated tree available for inspection. I/O failures may
   leave a partial tree and never trigger deletion of user content.
2. Validation captures the manifest once under the current byte ceiling,
   reports malformed or unsupported input before processing contributions,
   and passes the original capture to the parser. Preserve diagnostic
   precedence, directory checks and the distinct fallback rules for legacy
   host inputs versus explicit public packages. Verify declarations against
   reservations and read referenced action files with existing bounds.
   Never import a Definition on this path.
3. Explicit conformance validates first, rejects missing approval and only
   then executes the exact approved Definition source files at module level.
   Look up each symbol and require it to be callable. Never invoke the
   Definition function, factory or disposer. Use separate top-level and
   function-body markers to verify denial runs neither and approval sets
   only the first. Preserve the existing
   developer command's trust assumptions, including its separate parse.
   It provides no execution isolation or Product approval.
4. The host independently resolves a fresh source or a verified file set.
   A change on revalidation invalidates that attempt. Keep policy, revision
   leases, executable symbol loading and lifecycle state in Harness.

## Evidence and rollback

Deny Harness imports for package, write, validation and conformance imports
in fresh interpreters. Compare 1A hashes, malformed input, CLI and exception
samples. Cross-read V2 and new artifacts, test engine and declaration
profiles, symlinks, file substitution, size limits, action digests, inert
execution sentinel and missing approval. Preserve old parser identity and
update source inventories to follow the same implementations including
file-capture tests that patch private implementation details. No additional
PR route. Revert compatibility imports and implementation moves together
on mismatch. No changed persistent state or wire schema.
