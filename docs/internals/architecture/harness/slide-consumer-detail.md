# 7C — Local slide consumer of workspace capabilities

- Authority: normative validation detail under [ARD-036](../decisions/accepted/ARD-036-programming-selection.md)
- Design status: accepted
- Implementation status: local fixture verified, see [evidence](slide-consumer-review.md)
- Owner: Harness capability verification

## Scope and flow

A local test Product called slides edits a tiny generated Python program and
checks one SVG slide. It imports no Coding Product, Arch or LSP implementation.
Run manually in a fresh interpreter through the managed test wrapper. Start
with no programming namespace available. No installed Product, command,
Plugin, external asset, gate or general code execution interface is added.

    slides fixture -> workspace capability graph -> lease-backed edit operations
                   -> process facet -> scoped launcher -> ProcessHost
                   -> bounded output -> SVG assertions

The fixture owns a temporary directory, a fixed source and expected outputs.
Use existing workspace binding, planner, binder and separate tool and process
captures. Consume only edit operations and the authorized launcher. Apply
existing exact edits and check source before writing. Exercise edit without
launch and check without editing as well as the combined journey.

## Authority and evidence

Only run fixture-owned constant source, verified at use and passed by value
to isolated Python with site disabled. Pin executable, arguments, environment
and working directory. No shell or external input. This fixture exercises
local authorization and supervision and makes no OS isolation claim.
Use the existing scope gateway, observe explicit denial before launch and
verify a stale process lease fails. Check exit status and parsed SVG content.
Bound time and output. Close handles, dispose graph and close host even on
failure. Record committed edit separately from check status. Verify a failed
or cancelled check leaves the edit visible and retry rereads source.
No stored state outside the fixture or migration. Remove the manual probe
to roll back. Existing workspace capability tests remain unchanged.
