# ARD-031 — Verify an authored data Plugin against a disposable Product

- Authority: cross-scope decision for Phase 5C
- Design status: accepted
- Implementation status: implemented
- Owners: Plugin authoring and Coding author smoke, with Harness evidence

A Skill or Prompt author needs a repeatable answer about the precise Wheel
built from a project. Today the scaffold prints parameters once, build
validates the artifact and a separate Product command captures the supplied
path. A later file at that path could have different contents. Bind the
observations to the same archive digest and release the tested bytes only
on explicit request after success.

Add init and check to the Plugin CLI. Keep the dependency directions of
[ARD-023](../accepted/ARD-023-plugin-sdk-independence.md). Authoring owns
editable identity and build orchestration. Plugin artifacts owns inert
inspection. Only an explicit check starts a separate installed Coding
smoke process. The process invokes and observes existing owners. Coding
Package Product decides admission, Resource Catalog selects, and Coding
Session persists prepared model input. Harness manages disposable workspace
lifetime and evidence. Authoring consumes that evidence only. No host
imports, plugin code execution, command discovery from projects, persistent
registration, remote calls or new startup work. Keep CLI and authoring
separate from SDK and artifacts. The process call is a new CLI integration,
not a Python package dependency. The existing package diagrams stand.

Inferring identity from directories loses custom IDs and versions. Importing
the host in Plugin couples the SDK to Product state. Replaying shell fragments
from reports or projects gives editable input too much authority. Instead
store only bounded data, use fixed profiles and launch a fixed host entry.
Accept one extra process for isolation on explicit verification. Keep legacy
scaffold, validation, smoke and build interfaces intact. No Theme, Worker,
marketplace, user workspace install or PR gate expansion. Revert these
additive commands without changing installed state. Old commands can still
build the Markdown. See the [component design](../../harness/plugin/developer-check-design.md).
