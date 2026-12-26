# Phase 4A local terminal components

- Authority: component design for ARD-027
- Design status: accepted
- Implementation status: implemented
- Owners: Harness CLI, HarnessTUI and Coding UI

## Dispatch and read path

Coding ui/product_binding supplies a lazy workspace change capability to
Harness cli/plugin_management. Reuse the current local controller and
its reserved-command, attachment and conflict checks. Show a help hint on
the bound preview. Add /plugins help and preserve previous exact usage
for unbound clients. All new invalid forms stay local. In a private CLI
module group the terminal grammar, evidence formatting and request port,
apart from Product capture and management. Keep root Plugin SDK unchanged.

HarnessTUI carries the configured workspace command from the controller
factory into its local dispatcher and text action guard. Match the first
token after leading whitespace, using any whitespace boundary, with no
prefix match for longer names. Reject control separators before dispatch.
Both plain and Screen controllers refuse reserved steer and follow-up
(including explicit follow-up) before invoking any Session operation.
Local editor display is not a Session queue. Share the same configured
predicate with inactive history before preparing its first prompt.
Keep neutral defaults for unconfigured Products. Test normal, malformed,
running and inactive paths for zero prompt, enqueue and package writes
on refusal.

For info ID and versions ID call the original management_snapshot once
with plugin_ids=(ID,) and the captured settings. Keep injected inventory
authority when provided, filtering its result locally. Fail closed on
unsupported projection, duplicate matches and mismatched package IDs.
Handle a missing ID without inventing a state. Show Desired revision,
selection version and content digest, convergence and unknowns. Versions
also displays instance versions, states and lease counts from the same
projection, bounded with an explicit omitted count. Include actionable
next commands. Validate rendered IDs, text and counts. Never print source
locations or claim a complete list of stored artifacts.

## Mutations and lifetime

For install PATH and update PATH parse one local .whl operand including
quoted paths with spaces. Reject flags, controls, URI forms, traversal,
extra arguments and malformed quotes. Accept absolute paths or paths
relative to the captured Session workspace without following a leaf link
before Product validation. Do not expand variables or consult process cwd.
Require the explicit Coding workspace binding for writes. A custom command
handler must not silently fall through to a default write authority.
No operations on help. Dispatch blocking work off the event loop.

Capture Session, absolute workspace and directory identity before thread
handoff. Recheck all three in the worker, before durable capture, before
entering route_project_package, and after waiting. Resolve the layout for
that workspace only. Reject absent fence or unsupported platform before
opening the source. Pass the scope check to management binding. Never
redirect a request on Session switch. Late scope loss returns a generic
uncertain result without publishing prior details. Cancellation of the
wait does not cancel durable work or trigger another attempt.

Use a narrow callable for terminal changes. Adapt the existing
FencedPackageCliRoutes.change and run_fenced_package_changes in
cli/package_lifecycle with a structural output Protocol (unstarted,
package_success, package_failure), preserving CLI arguments, batch
semantics, output and defaults. Require a single artifact for terminal
writes. Use the existing data catalog capture, installed application
and local Wheel runtime contexts. Mark the route with the existing
session entrypoint and distinct TUI operation and runtime prefixes.
Recheck the captured scope immediately before routing. Retain the same
operation ID through owner failure observation. Preserve that ID even
when observation or owner cleanup fails. The terminal adapter returns
one sanitized result only after the owner contexts have closed. On success
show the admitted ID and version, operation ID, enable guidance for
installation, and new Session requirement. For incomplete changes show
the known stage and explain operation guidance. Route inspection and
repair through their existing commands. No extra read after success.

## Checks

Check legacy refusal without creating a fence, invalid input and hostile
output, injected handlers, stale Session before and during writes, cleanup,
failure after Desired commit, full fenced install, explicit enable,
versioned update, visibility in a new Session and continued use of a
pinned version. Cover existing one-shot CLI and terminal routes. A local
manual probe outside CI can exercise these paths. No new PR obligations.
