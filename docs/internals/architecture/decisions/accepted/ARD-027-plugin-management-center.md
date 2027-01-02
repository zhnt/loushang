# ARD-027 — Plugin management in the local Coding terminal

- Authority: cross-scope decision for Phase 4A
- Design status: accepted
- Implementation status: implemented
- Owners: Coding UI, HarnessTUI and Harness CLI, Plugin management and Package Product

## Decision

A local operator should be able to identify the selected version, see
which versions still have instances, install or update a local data Wheel
and follow its operation without leaving the conversation. Existing
/plugins list, status, explain, desired commands and Package repair remain
authoritative. Extend that reserved command, keeping the existing preview
and adding local help. All operations require explicit local input and
remain outside prompts, agent tools and RPC. No new GUI or hosted transport.

Coding declares the reserved name. HarnessTUI recognizes that name at
a whitespace boundary in the local controller, including running inputs
and inactive history. Only a normal active command can reach management.
Reject malformed separators, steer, follow-up and resume preparation for
the reserved command locally. Never pass the operand to Session input,
including its queues. This adds no Product vocabulary to shared UI code.

Use one filtered workspace management projection for each detail or
version query. Label Desired, observed instances and unknown evidence
separately. A stored selection never establishes tool use by this Session.
Do not infer a release catalog or downgrade authority from retained versions.

Coding binds the existing fenced package route to the terminal.
Share the single Product transaction path used for project data Wheels,
with distinct terminal operation identity and typed evidence delivery.
Only on a platform served by that POSIX owner and in an already fenced
workspace. Retain the existing local data profile, source validation,
immutable capture, epoch and publication guards and handoff. Never
implicitly convert an existing workspace or activate the new version in
the running Session. Keep install and enable separate. Update requires an
explicit local artifact. Its verified identity determines the target.
No registry resolution by name, shell evaluation, source discovery,
Worker registration, deletion or automatic repair.

Pin each new request to its originating Session and workspace. Refuse
changed scope before work and before transaction admission. Once started,
the owner settles its original operation even if observation ends.
Do not publish success into a replacement Session. Failure after a write
can leave a durable source or a committed Desired change. Preserve the
operation reference when available, report uncertainty and direct the
operator to existing inspection and recovery. Do not claim rollback or
retry automatically. Never disclose raw paths or exception strings.

## Alternatives, costs and reversal

Launching a second CLI from the terminal would reselect the workspace
and require parsing display text. A parallel registry would introduce a
second authority and invalidation path. A live reload would conflict with
pinned leases. Reuse the existing command owner and its locks instead.
No startup processing, new scans in tool or close paths, cache, schema,
dependency on a concrete UI engine, or change to a PR gate. Existing
queries may process full inventories. Package writes retain their full
verification and settlement costs. Revert the terminal binding to remove
the feature. Durable state remains usable with the previous CLI.

This adds an adapter under the [existing Plugin contract](../../harness/plugin/architecture.md).
Existing owner diagrams, ARD-008, ARD-023, ARD-025 and ARD-026 remain in
force. The [support matrix](../../harness/plugin/plugin-support-matrix.md)
continues to define supported artifact profiles.
