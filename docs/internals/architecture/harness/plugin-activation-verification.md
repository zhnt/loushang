# Session plugin activation verification

[Decision and components](../decisions/accepted/ARD-041-session-plugin-activation.md) ·
[Independent review](plugin-activation-review.md)

Linux local verification on top of 33543211e. The Session and command changes
are add25e2a5, terminal interaction 6cb036eee and GUI ee2b694d0. No gate,
workspace migration, new wire schema, permission or release change.

## Operator paths

- Explicit local probes in `tests/coding/probe_session_activation.py` cover both
  groups, additive selection, repeated requests, busy and disabled cases,
  local controller and picker, live Hosted catalog, denied read, guarded submit,
  receipt replay and the first synthetic turn. A stale target fails before
  applying the group. A failed refresh reports failure even when selection
  already changed. No activation is a model input.
- The original Hosted observation probe covers compatibility, bounded status,
  cold and warm visibility, command collisions and detached history exclusion.
  Run these probes explicitly through the managed test runner with non-live
  and host-runtime exclusions. They do not change default test collection.
- 100 focused cases passed across the activation probe, UI controller and
  management, Arch activation, Hosted terminal input and details, and G11.
  The initial read and activation probes also passed all 10 cases. A further
  48 passed with four deselected for targeted coverage of Session activation,
  deferred LSP reopen and revocation, additive requests and UI completion.
  Runs overlap. Ruff, mypy on 13 changed source files, package dependency
  rendering and documentation checks passed.
- A non-editable wheel in an isolated environment exercised both terminal
  entrypoints in private workspaces. In an architecture Session, open
  `/plugins`, move down to LSP, inspect with Enter and press Space. Verify
  LSP active with Arch still available, then Escape and detach. An initial
  concurrent run reported local_operation_failed during lmux creation and
  submitted Embedded input while Enter was disabled. The isolated run waited
  for idle and passed both. A second wheel run passed both again and verified
  the short lmux result and status hint. The first lmux failure was not
  conclusively attributed.
- GUI session controls, history and a local keyboard replay passed 18 cases
  on one worker at the original timeout. The replay checked initial focus,
  exclusion, navigation, details, confirmation, the exact command and receipt
  state. A prior timeout under load cleared in isolation. TypeScript and
  translation checks passed with existing concatenation warnings. No native
  desktop or live model claim.

## Work avoided

A fresh Hosted process used standard composition with an Arch always preference
and LSP on demand. Python profiling counted function calls on main and worker
threads. Audit hooks counted directory enumeration and process creation in that
process. No Arch implementation import was attempted. Ten catalog and status
pairs before activation and ten after the first synthetic turn produced no
contribution index decodes, manifest parses, directory enumeration or process
starts. In-memory command and front matter parsing remains. The repeat request
returned already active with none of those costs. Opening verified and indexed
one package snapshot. Activation did not repeat that operation.

The first LSP request publishes the ordinary cold Session runtime. Compare
against a second isolated run with the same fixture requesting both LSP tool
names via the existing set_active_tools. The numbers are observed counts in
this sample, not performance limits.

| Cold path | Snapshot reindex | Contribution index decodes | Manifest parses | Resource catalog compositions | scandir | listdir | Child starts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Existing tool selection | 0 | 10 | 10 | 2 | 84 | 4 | 0 |
| Explicit Session activation | 0 | 10 | 10 | 2 | 84 | 4 | 0 |
| Already active | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
