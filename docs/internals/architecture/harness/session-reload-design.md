# Explicit local Session reload components

- Authority: component design for ARD-028
- Design status: accepted
- Implementation status: implemented
- Owners: Coding local UI, HarnessTUI conversation, Harness Session and runtime

## Request and result

Coding enables the local variant in its terminal binding only. HarnessTUI
recognizes the two tokens before ordinary Session dispatch and blocks
malformed variants, attachments, inactive history, steer, follow-up and
explicit follow-up before model or Session queues. Require a unique builtin
reload in the active catalog. No fallback to an extension, resource reload
or prompt on refusal. Leave unrelated names and bare reload unchanged.
Use a narrow async callable taking the captured current Session. Never
accept an operator-supplied target or launch a process.

The runtime reports refusal or confirmed replacement. Only before the first
release hook can a veto or refusal safely continue on the old Session.
From entry to that hook, including before slot invalidation, on failure,
cancellation or stale delivery, end the affected terminal with nonzero
status and sanitized saved-conversation recovery guidance. Do not report
success on an ambiguous activation. Normal terminal cleanup remains owner
of the active or pending Session. No automatic second attempt.

## Ownership and sequencing

1. An Agent Product runtime adapter in Harness Session admits its owned
   persistent local transcript and original authority only. Capture the
   Session object, manager, absolute non-symlink regular file, directory
   and file identity and version (device, inode, size, change and modification
   times), conversation ID, leaf and workspace directory identity. Reject
   unmaterialized, foreign, redirected or unavailable inputs. Require idle
   streaming, retry, compaction and shell state and empty input and shell
   queues. Only a local UI waiting for completion may issue it.
2. SessionLifecycleRuntime uses the current reentrant transition lock from
   original owner check to rebind. Refuse a competing start. Run the
   ordinary resume switch veto before retirement. Consult execution
   admission for preparation, reservations, queued work and backend
   activity as well as the Session flags. Mark the request irrevocable
   before entering before_release, which can already dispose children
   and close execution admission. Never infer this state from slot identity.
   Check identity and
   idleness after awaits, including after release hooks and invalidation
   observers immediately before clearing the slot. Host owns disposal,
   pending retirements and notification. No second writer while closing.
3. Recheck path identity after release. Use the existing transcript
   store restore with an optional validation callback after open before
   Session construction. Match the captured file, conversation, leaf
   and workspace. Refuse conflicts or missing files without discovery,
   fallback cwd, import or migration. Standard restore admission remains
   authoritative. Reuse lifecycle coordination including prepared
   approvals, graph preparation, rollback of unpublished candidates,
   activation, rebind and after-commit. Verify slot and target at
   publication. Never treat a late failure as restoration of the old
   Session. Preserve normal child and Plugin teardown.
4. Screen uses its existing transition callbacks for events, history,
   settings, approvals and display. Report sanitized binding failures
   during reload and treat a failed rebind as a post-release failure.
   Plain presentation retains fixed references, so signal a successful
   reload to that local loop, close its listeners and rebuild them on the
   new Session before consuming another line from the same stream. Avoid
   process-wide flags or magic exit codes. Keep existing hosts opt-in.

## Evidence and limits

Probe a real persisted Session with a data Wheel update, pinned old content,
the same conversation and branch, v2 Skill use and a subsequent append.
Check busy, stale, veto, invalid files, second-writer conflict, rollback,
veto before retirement, failure and cancellation from release hooks
and observers while the old slot is still selected, closure failure,
post-release cancellation, UI routing, plain continuation
and Screen rebind. Verify ordinary reload and resume independently. The
manual probe remains outside CI selection. Runtime-only preferences may
reset as on Resume. Requests are explicit and may be expensive on long
histories. Unsupported configurations retain manual exit and resume.
