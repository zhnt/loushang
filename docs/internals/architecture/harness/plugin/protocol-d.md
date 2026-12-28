# D · Declaration internals and layout

Detail under [PA1](protocol-artifacts.md) and [A](protocol-a.md). Refines
[declaration placement](phase1-declaration-design.md) and
[Wheel placement](phase1-wheel-design.md). [Review](protocol-evidence.md).
The package-level diagram survives. The following replaces the single
declarations implementation node internally.

## Ownership and permitted imports

Keep protocol.declarations as a compatibility module with explicit imports
and existing exports. Define each type once in protocol.declaration leaves
with an inert initializer. Import concrete classes directly for re-export.
Old module lookups (including old serialized global names) find the same
objects as new imports. Python introspection of implementation modules can
change. No persisted format uses the new module names. Keep all supported
entry points and type, alias and exception identity. No runtime registration.

* values owns identifiers, strict JSON normalization helpers, typed field
  checks, canonical bytes, digest domains and codec errors. Depends on
  strict_json. resource_item imports only the needed primitives.
* sources owns source descriptors and Worker configuration, using values,
  locators and contribution_types. reservations owns indexed items and
  canonical sets, using sources, values and the version registry.
* envelopes owns the single declaration, its IR checks and field conversion.
  It needs source types, values and version rules. matching uses envelopes
  and reservations to implement A without file or document dependencies.
* documents owns sorted unique sets and document-to-IR invariants. Its
  boolean method uses matching. codec owns bounded canonical document
  bytes and error translation. Keep each value's exact field conversion
  with its constructor invariants. No leaf imports the compatibility module.

Keep version families in contribution_types. Use existing schema tuples for
index to IR and document relationships. Share manifest engine production
between Worker and compiler through protocol.engine. Retain producer-specific
serialization, ordering, constants, feature calculation and document bytes.

## Layout and compatibility

Move the internal ResourceItemPayload.require_data_wheel_body operation
to a function in artifacts.wheels.resources taking the same payload,
root, members and rejection callback. Migrate all static and Harness
callers including Product runtime. Keep the same payload class, generic
locator restrictions, exact member comparison, media rules and error
order. The helper method was outside the SDK exports and documented
entry points. Internal extensions using that method directly must use
the new function. A reverse import or duplicate rule would defeat this
boundary. No change to Plugin author commands or package compatibility.

Keep ZIP verification together. The ordered checks and stream lifetime
change together. Repoint existing source assertions to the corresponding
leaves preserving coverage and conditions. No additional PR checks.
Verify class identity, imports, stable bytes, rejection and host behavior,
compare all-import graph with baseline including node degrees, lines and
cycles. Exercise retained workspaces and sessions, install, update,
recovery, rollback and trust refusal offline. Document platform limits.
Rollback in reverse order restores previous physical locations. No state
conversion or session regeneration.
