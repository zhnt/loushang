# Team Plugin management center

- Authority: detailed 6E design under [ARD-033](../../decisions/accepted/ARD-033-plugin-team-adoption.md)
- Design status: accepted
- Implementation status: implemented on the 6E candidate, see [delivery](adoption-evidence.md#6e)
- Owners: Harness CLI observation and rendering, Coding interaction and binding

## User paths

Keep /plugins manage as the existing selection browser. Add draft actions
at the end of its lists for the team overview, project plan, local sources,
remote repositories, update check, detailed team evidence and rollback
options. Preserve existing command order, navigation, back, close, search
and editable draft semantics. A menu selection only fills the composer.
Keep the current surface, workspace, Session and empty composer checks.
Text operators use the same commands directly. No automatic changes.
Preserve old list, status, info, diagnostics, remote, SDK and RPC paths.

- /plugins manage overview is an explicit offline overview. Show local
  and remote names with commands to explore each, project requirements,
  local Desired version, digest, enablement and trust evidence, Session
  selection and available declarations, unfulfilled intent and next steps.
  Show explicit empty, absent, unknown and unavailable sections, limit
  overview to eight rows with omission count. Include project-only entries,
  installations outside the project and observed held-only entries.
- /plugins manage detail ID scopes one row and can inspect the exact
  controlled selected data Wheel. Show declared project contributions,
  observed Wheel resources and held declarations separately. Keep project
  metadata visibly untrusted. Include publisher and signature policy,
  old versus selected version and digest when observed. Unknown execution
  remains unknown. Indicate why an operator might need a new Session,
  enablement, publisher configuration, re-planning or diagnosis. Unknown
  dimensions, conflicts, cleanup and pending operations stay with doctor,
  status and explain, reachable via explicit guidance.
- Show actions as commands. Existing browse-source NAME and remote NAME
  remain responsible for explicit listing and release details. Only the
  latter and existing explicit remote operations including project plan
  and sync can contact selected endpoints. Keep project confirmation,
  enable, disable, repair, explicit update and retained rollback under
  their existing authority. Describe replacement effects, retained-root
  eligibility and Session pinning without promising availability or
  performing a rollback query. Show where to request exact choices.

## Components, evidence and lifetimes

1. Keep dispatch in _plugin_center with existing attachment and local
   command conflict controls. Only expose the new reads on the local
   binding. Snapshot diagnostic pins once on the Session thread, then
   perform bounded synchronous work on the existing worker with workspace
   and scope checks. Discard stale output. No view state cache. The
   different owners' observations are provisional, never a transaction
   snapshot or a reusable approval.
2. Add one presentation module under CLI discovery. It composes existing
   alias readers, 6C documents and pure comparison, the existing Session
   comparison and diagnostic helpers. Keep local paths, endpoint tokens,
   raw errors and proof material out of the display. Show aliases as
   configured choices. Never infer an alias or original publisher from a
   path, or trust a project claim as installed evidence. An empty source
   list differs from invalid configuration. No source enumeration or
   index request on overview or detail. One read per registry and at most
   one decode of the pair per request. Preserve other sections when
   project, alias, Session or owner evidence is unavailable. Without a
   fenced Product report local state as unavailable and retain ordinary
   legacy commands. A missing project pair is a normal state.
3. Reuse the 6C fenced observation through a narrow read contract. Use
   the same read-only Product binding and existing policy. Permit all
   observed IDs for overview or restrict detail to one. Use one Desired
   snapshot and index, one data catalog and binding index, one current
   policy observation. Avoid a second CLI management projection and
   re-decoding owner references. Use exact installation and binding
   identity and the existing full revision comparison against held pins.
   Index pinned revisions and group diagnostic hints once. Distinguish
   missing from incomplete selection evidence and refused proof from
   unknown trust. Expose no submission, writable runtime or recovery to
   the renderer. Existing status and sync keep their read scope.
4. For detail only, within the read-only fence the Product adapter may
   inspect a single trusted, bound, selected Skill or Prompt data Wheel
   (including mixed groups). Use the existing inert inspector on the
   controlled root and validated binding filename only, after exact
   source, plugin, version, digest and trust checks. Never dereference
   paths from free text, the project, Session or a supplied revision.
   Match inspection facts against the binding and recheck fence and
   scope. On missing, changed or unsupported bytes report unavailable
   and withhold contributions. Never infer runtime use or repair a
   missing package. No other Wheel reads, publication, network, startup
   or background activity.
5. Keep Coding interaction responsible for command drafts only. The
   existing command dispatcher checks present authority on submission.
   Keep browser actions out of approval and policy decisions. No new
   Product operation, registry, persistent format or PR gate.

## Evidence and rollback

Exercise empty, legacy, invalid input, current and held-only rows, refused
trust and unavailable evidence. Count source access, indexes, documents,
selected-member inspection and pin calls. Test stale surfaces and unchanged
draft actions. On Linux use the installed author tools, isolated settings
and a loopback HTTPS repository to verify Skill, Prompt and mixed releases
from project sync through actual Session use, upgrade, held pins, rollback
and a fresh Session. No external deployment. Remove the added views and
drafts to reverse. Project files and Product state require no migration.
