# Phase 8 Product verification

[Design](design.md) · [Acceptance](review.md) · [8A boundaries](../harness/plugin/consumer-boundary-review.md)

## Linux manual evidence

The candidate extends b76697a01. All Product probes use the existing managed
non-live wrapper. The manual files are outside automatic discovery. Run each
file in a separate process. Run the missing-extra test independently without
the ppt extra. Use the worktree src first on PYTHONPATH. Load tests.conftest
for manual probes when using --skip-host-runtime. No live model was invoked.

| Probe in scripts/arch | Observed |
| --- | --- |
| ppt_document.py | Eight rendering and rejection checks plus a separate missing-extra check passed. Neither document nor rendering loaded Coding, Harness or AppHost. Independent ZIP and XML reads verified ordered editable text. |
| ppt_workspace.py | Nine selection, edit and settlement cases and three process fault cases passed. One graph per active scope. Each edit had one exact read and one write, each selected successful check had one launch. Zero directory enumeration, no import graph or programming adapter imports. Denied and retired launches performed no work. |
| ppt_delegation.py | Five fault checks passed, including scope drift, aggregate text overflow, unavailable confirmation, cancellation and failed detach. Interrupted once and closed through host exit. No Coding or AppHost import in this consumer. |
| ppt_hosted.py | Four real foreground AppHost runs passed with Coding catalog, factory, private storage, empty tools and synthetic transport. Normal completion rendered editable output, refusal dispatched zero prompts, length and error answers were rejected. |

The workspace settlement probes preserve mixed line endings and literal
matches, join a cancelled write, and compare partial, failed and committed
writes after rebinding. The process checks interrupt stdin or reject wrong
or excessive output. A new explicit check then succeeds with the same
one-process host. Each new request is separately authorized.

The real hosted resume lookup, real tool persistence/resume smoke and G12
create/turn/resume/close canary passed without the PPT extra. No cross-Product
Session file is shared. Resuming PPT work means re-reading the source under
a fresh lease. Delegation always needs a separate explicit request.

## Packaging and limits

The installed candidate Wheel generated the five-page library example.
An independent standard-library reader checked every XML part, package
relationship target, ZIP integrity and native text without the renderer.
The [generated dependency map](../generated/current-package-dependencies.md)
shows only Harness and AppServer dependencies from PPT inside Loushang.

The prototype does not provide a hosted PPT server or desktop editor.
Structural verification does not guarantee visual fidelity in every font
or presentation application. No live provider, remote CI or non-Linux
platform was exercised here. No new required check or platform route.

## Local measurements

A single Linux process using the installed candidate Wheel rendered and
reopened the five-page example six times. First call with lazy renderer
import took 337.2 ms. The next five took 106.7–115.1 ms, median 112.8 ms.
No Coding, AppHost, AppServer or Harness implementation was loaded on this
path. These timings describe this machine only and introduce no threshold.

## Related checks

The generated graph and architecture documentation suite passed ten cases.
The separate documentation checker passed nine. The selected AI check passed
949 tests with seven deselections and 90.50% coverage. Ruff passed on the
changed Python files. Mypy passed on the affected 8A sources and on PPT
and the example with the optional dependencies present. The lockfile
validated offline.

## Pre-PR Linux checks

The existing AppHost inventory initially rejected the two delegation
consumers. It now records the exact AppServer protocol values per file for
ports.py and outline.py under ARD-037. The six focused architecture cases
passed. The full AppHost rerun passed 3,268 cases with 23 skips, including
the G8–G10 evidence checks. The installed G10 canary also passed.

The change-aware plan also passed the local Agent, Coding, Harness,
HarnessTUI, Coding UI, TUI unit and playback, Hosting, AppService, CI,
Foundation and selected unit checks. GUI type checking passed. Two of 186
GUI tests timed out initially. Both affected files passed all eight tests
with one worker, shuffled test order (seed 42) and the original timeout.
Platform-specific results are tracked separately on the delivery PRs.
