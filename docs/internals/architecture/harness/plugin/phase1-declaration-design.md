# Phase 1C — Author intents and host sealing

[Internal organization](protocol-d.md) replaces declaration and layout placement only.

[Stage A](protocol-a.md) refines matching and explicit validation. Other clauses survive.

- Authority: detailed design under [ARD-023](../../decisions/accepted/ARD-023-plugin-sdk-independence.md)
- Design status: accepted ([review record](phase1-progress.md#1c-review-and-acceptance))
- Implementation status: implemented locally
- Baseline: `8fc07f0e2`, [runtime integration](phase1-runtime-design.md)

## Tasks and boundaries

Authors need immutable provider, requirement, resource and managed-action
specifications without the host. A Definition reads the effective configuration
of a reservation, submits an intent and finishes. Only the evaluator can
accept the result of its own builder. The offline package compiler consumes
the same intents without executing the Definition. Package writing, wheel
validation and trusted execution retain their owners. This cut leaves the
compiler and CLI for 1D and preserves checked-in Definition bytes through
1C to avoid silently changing installed revision identities.

| Function | Owner and placement | Decision |
| --- | --- | --- |
| Describe a provider or requirement | plugin.sdk.providers | Keep normalization and provider intent together. Use the 1B nominal requirement. |
| Describe a resource and managed action | plugin.sdk.resources | Separate the resource factory, ResourceItemSpec and author helpers from provider rules. Retain resource locator kind values. |
| Check path and symbol syntax | plugin.protocol.locators | Move the one pure implementation. Keep old imports as aliases. No filesystem reads. |
| Validate action values | plugin.protocol.skill_actions | Move immutable effect, declaration, error and document types and canonical codec together. Move the existing strict JSON primitive to plugin.protocol.strict_json and re-export it from Harness. Preserve exact keys, versions, size limits and diagnostics. |
| Type sealed results | plugin.protocol.contribution_types and plugin.protocol.declarations | Advance the inert schema tables, canonical IR, value validation, fingerprints and document codec from 1D so type annotations resolve offline. Harness keeps selection and admission. |
| Author a Definition | plugin.sdk.declaration | Narrow public facade and decorator. Keep the nominal host port distinct from author-visible operations. |
| Translate intent into payload | Harness Authoring builder and its adapter | Reuse the existing payload constructors, reservation validation and canonical IR. |
| Approve, capture, activate | Product issuers, resource owners and Component Host | No catalog selection, seals, captured files, execution, trust or approval in the new leaves. |

Separate checked data from authority. Keep the existing host catalog classes,
source capture, fingerprint projection and authority verification in
harness.resources.skill_actions. They import value types and canonical JSON.
Expose any shared digest syntax check as a pure named function. Keep one
copy of the strict JSON decoder with its duplicate-key and depth checks.
Relocate existing source inventories with that decoder. A second SDK
parser or an SDK-owned copy of the sealed IR would permit drift.

## Imports and API

The diagram records the extraction stage. See the [component model](component-model.md) for effective placement.

```
Root author exports → sdk.declaration → sdk.providers → runtime.requirements
                                    → sdk.resources → protocol.skill_actions
sdk.providers → protocol.locators ← protocol.skill_actions → protocol.strict_json
Harness Authoring builder → SDK port and intents
                         → host payload adapter → existing host validators
Harness resource compatibility paths → protocol leaves
Offline package compiler → SDK intents (remaining host imports until 1D)
```

The declaration module imports the concrete PluginDeclaration from
plugin.protocol.declarations at runtime. That module imports only the
standard library, protocol.contribution_types, protocol.strict_json and
protocol.locators. Move the entire pure value dependency closure together.
Keep admits_single_data_resource with host selection policy. Preserve old
import paths with explicit aliases, including existing internal helper
consumers. Give shared value helpers named protocol exports and alias them
under the prior private names on the host. Relocate source checks with
the same implementation. No host admission or activation decision moves.
The 1D compiler will consume these exact same values.

SDK and protocol leaves import neither the root facade nor Harness.
Keep root names, signatures, ordered exports, exception precedence and
decorator wrapping. The private _authoring path forwards existing names
for prior references. Internal consumers import the owning SDK leaves.
Keep the new builder port out of root exports. The Definition prefix allows
direct leaf imports. No secret, capability or mutable authority may be
obtained by constructing or subclassing any SDK value.

- A read-only ProviderMetadata Protocol exposes capability_id, provider_id,
  implementation_version, compatible_contract, facets, requirements and
  required_authorities. Copy only these values. The builder supplies the
  actual source and selection rule. Public add_reserved_provider validates
  the effective configuration before calling describe. Keep the original
  private spelling as an alias for frozen Definitions. Keep both built-in
  callers byte-identical per [1F](phase1-integration-design.md) for rollback.
- A nominal abstract DeclarationPort[T] in the SDK defines
  effective_configuration(*, contribution_id) returning a mapping,
  submit(intent) returning None and build() returning tuple[T, ...].
  Define PluginDeclarationBuilder as a type alias for
  DeclarationPort[PluginDeclaration] in sdk.declaration. The host concrete
  PluginDeclarationBuilder inherits DeclarationPort[PluginDeclaration].
  The decorator checks isinstance(builder, DeclarationPort) on the
  unsubscripted base. Its return annotation remains
  Callable[[PluginDeclarationBuilder], tuple[PluginDeclaration, ...]].
  The facade stores the specialized alias and returns the exact tuple.
  Use covariance for the read-only result. Structural matching alone cannot
  pass the decorator. Keep the PluginDefinitionBuilder constructor parameter
  and public decorator signature spelling. The typed port does not establish
  trust. The evaluator chooses the instance and checks its exact sealed
  tuple. The facade exposes only configuration and submission to the author.
- Host submit dispatches the two accepted spec types explicitly. For a
  provider construct the existing bundle metadata with the builder plugin ID,
  fixed selection rule, typed requirements, validated factory and optional
  disposer references, and effective binding inputs. For a resource copy
  only the current locator, kind, owner, media and schema fields. The package
  configuration carries only the action marker. The offline compiler
  writes the actions.json document. Call
  the corresponding add method. The SDK cannot supply the reservation
  fingerprint or create an authoritative declaration.

## Interaction and rejection

1. A document goes through inert parsing. A Definition requires Product
   approval verified by the host. The evaluator creates the same builder
   for the selected source group and calls the decorated entrypoint.
2. The facade rejects unsupported types and duplicates before submission.
   Record the ID only after successful submission. The host rejects unknown
   reservations, mismatched types and provenance. Keep the existing
   diagnostic order. An exception aborts evaluation with no published IR.
3. Only a None return from the author permits build. Host verifies complete
   coverage and freezes once. Return its tuple without copying. Reject
   equal foreign tuples, omissions, repeated submission and writes after
   freeze. Existing evaluator and import-realm failure handling remains in
   force. Separate Product activation approval may still be denied.
4. No ABI, Worker or wire schema changes. Revert the host adapter, facade
   and leaf moves together on any discrepancy. No persisted migration.

Verify fresh imports with Harness blocked, host-first imports, old path
identity and the V2 snapshot (including signatures, artifacts and errors).
Resolve typing.get_type_hints(plugin_definition) under the same import
blocker and verify its input alias and result element. Statically assert
that calling a decorated Definition with the concrete host builder infers
tuple[PluginDeclaration, ...]. Verify host and SDK canonical class identity,
original tuple acceptance and rejection of equal copies. Exercise builder, evaluator, reserved built-ins, skill action and strict
JSON fixtures, malformed and oversized inputs, and declaration versus
activation rejection. Keep existing checks in scope. The aggregate pure
SDK check remains incomplete until the offline tools migrate.
