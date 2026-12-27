# Plugin Authoring Guide

This guide starts with native resource files, then covers Plugin Wheels and
the stable PLC8 author SDK. A Plugin declares data and references; Loushang's
existing owners select, admit, bind, authorize, publish, and retire runtime
objects.

`loushang-plugin validate <package-tree>` checks the inert manifest and
declarations. Its JSON reports `productAdmission`, `productSelection`, and
`productUse` as `"not_checked"`, even when `valid` is true. The Coding wheel build
commands report the same three statuses alongside the artifact profile and
digest. The target Product must still admit the final wheel, and its actual
Session or Screen consumer must separately prove use.

The [support matrix](plugin-support-matrix.md) records the current route and
platform gates for each kind.

## Start With Native Resources

Use a native file when the resource belongs to one workspace and does not need
independent installation, enablement, version selection, or removal:

| Resource | File | Current consumer and limit |
| --- | --- | --- |
| Skill | `.loushang/skills/<name>/SKILL.md` | Coding discovers Skills with `loushang --list-skills`; a new Session can select one. Listing alone does not prove its text reached model input. |
| Prompt | `.loushang/prompts/<name>.md` | Coding's new Session command path exposes it as `/<name>` and expands the selected Prompt into model input. |
| Theme | `.loushang/themes/<name>.json` | Coding's native Theme Catalog can describe it. The current Screen applies only a Product-selected external Theme Wheel, so this native file does not change Screen colors. |
| Method | `methods/<name>/SKILL.md` | The Method loader exposes `--list-methods`, `--show-method`, and `--method` in non-interactive prompt/print/json runs. TUI and RPC Method execution are not supported. `METHOD.md` is not a Method entrypoint. |
| Extension | `.loushang/extensions/<name>.py` or `.loushang/extensions/<name>/extension.py` | Coding loads trusted Python in-process; `register(api)` can add tools, hooks, commands, flags, and dynamic resources. `/extensions` inspects loaded extensions. This has no Wheel Package lifecycle. |

`AGENTS.md` follows the separate instruction-file convention. It is not a
Plugin Resource declaration. Use a Wheel below when the resource needs a
separate Plugin lifecycle. The Wheel build and validation commands establish
artifact validity; the named Product consumer establishes actual use.
The first three paths are relative to the workspace root; user-wide Resource
files use the corresponding directories under the resolved Loushang platform
home. The Method loader uses the separate workspace `methods/` directory.
Wheel source trees below may also contain `skills/`, `prompts/`, or `themes/`,
but they are package inputs rather than auto-discovered workspace files.

For a small code extension, place a Python file in `.loushang/extensions/`
and define `register(api)`. `loushang-coding-extension init
.loushang/extensions/hello.py` creates a no-replace template and prints its
`smokeCommand`. The smoke copies that file into a disposable fenced Product
workspace, starts a real offline Coding Session, and calls its selected Tool.
The Extension still executes as trusted Python in the current process; the
disposable workspace is not a code sandbox. Neither command installs a Wheel
or admits executable Wheels. The
[runnable tool example](../../../../../examples/coding/extensions/03_custom_tool.py)
shows the `@tool`, `direct_tool(...)`, and `api.register_tool(...)` pattern. This is a trusted
same-process path. The old raw `--extension`/`-e` CLI arguments are removed;
use native discovery. A declared executable Extension in a Wheel does not
inherit this native route's Product admission.

## Publish a signed local release in one build

Install the current host package to pick up the updated
`loushang-plugin` console entry. Run `loushang-plugin --help` for the
offline and signed release tools. The SDK and `python -m loushang.plugin`
retain their original offline commands. The standalone signing module
below remains supported.

1. Generate the key once with
   `loushang-plugin keygen ~/.team-key.pem --json`. Keep the file private,
   outside the workspace and publication directory. Share only the public
   key and verify its ID independently. Configure publisher trust on the
   author machine as described below before releasing.
2. Create an editable project with
   `loushang-plugin init ./toolkit --template bundle --version 1.0`.
   Edit the Markdown. For individual resources choose skill or prompt.
3. Run the following commands with unused output directories.

```sh
loushang-plugin release ./toolkit ./snapshot --key-file ~/.team-key.pem --publisher team --json
loushang-plugin verify ./snapshot/toolkit-1.0-py3-none-any.whl --json
loushang-plugin publish ./combined ./snapshot/toolkit-1.0-py3-none-any.whl --json
```

Release builds once, checks actual use in a disposable offline Product,
then signs and verifies that exact Wheel during local publication.
Verify checks the artifact and signature. Publish accepts up to 32 signed
Wheels and their adjacent proofs, including output from release. To sign
an existing checked Wheel use
`loushang-plugin sign ~/.team-key.pem team FILE.whl --json`. Signing alone
does not establish trust. Every consumer selects its own publisher policy.
Deploy a complete directory separately. These commands never upload it.

The five additional verbs accept `--json`. Valid requests produce one
schemaVersion 1 report with command and status. A successful keygen gives
publicKey and kid. Artifact reports give evidence and an artifacts array
with pluginId, version and sha256. Exit 0 means success. Exit 1 gives a
failedStage and hint. Exit 2 indicates invalid syntax. After a failure,
inspect any partial destination. The publication point is index.json,
which may already be present after late cleanup errors. Do not deploy
partial results. Retry with a new directory.

## Sign a release and choose trusted publishers

Use the POSIX host installation with the locked dependencies. Keep the
author key on a protected author machine. Generate it once in a private
directory outside your workspace. The exclusive file is unencrypted
PKCS8 PEM with mode 0600. Back it up securely and keep it out of the
repository, snapshots, shell arguments that contain key text and logs.

```sh
python -m loushang.coding.authoring.plugin_sign keygen ~/.team-key.pem
loushang-plugin init ./toolkit --template bundle --version 1.0
# Edit the documents, then build once and keep the verified release.
loushang-plugin check ./toolkit --output-dir ./dist --json
python -m loushang.coding.authoring.plugin_sign sign ~/.team-key.pem team ./dist/toolkit-1.0-py3-none-any.whl
```

Distribute the public key through a separately authenticated channel.
Confirm the printed kid (SHA256 of the raw public key). Signing writes
a detached compact JWS at the Wheel path with `.jws` appended. Send
both files together for local use. The Wheel bytes stay unchanged.
Releases bind the publisher name, plugin ID, exact version and SHA256
using [JWS](https://www.rfc-editor.org/rfc/rfc7515) and
[Ed25519](https://www.rfc-editor.org/rfc/rfc9864).

On publishing and consuming accounts, atomically install a private
0600 regular file at `~/.loushang-plugin-trust.json`. Replace the example
publicKey with the 64 lowercase hexadecimal characters from keygen. Set
a real validity interval in UTC epoch seconds. This example permits
unsigned local releases for one pre-existing Theme.

```json
{
  "schemaVersion": 1,
  "plugins": {"toolkit": "team"},
  "unsignedLocal": ["oldtheme"],
  "keys": [{
    "publisher": "team",
    "publicKey": "REPLACE_WITH_PUBLIC_KEY",
    "notBefore": 1767225600,
    "expires": 1798761600,
    "revoked": false
  }]
}
```

Check the release from the terminal with
`/plugins verify ./dist/toolkit-1.0-py3-none-any.whl`. This checks local
bytes and user policy. Product checks workspace history separately on
submission. Use the normal browse, apply and enable commands. Inspect
`/plugins rollbacks toolkit` for current and historical eligibility.
A key must be valid at the time of each decision. To rotate, distribute
a second key for the same publisher before issuing a new version. Keep
the first key valid for planned rollbacks or revoke it immediately if
compromised. Set revoked to true on every account. Revocation, expiry
or removal blocks new use of every release signed with that key. Running
Sessions retain their pins. Close them to retire old content.

### Migration and recovery

- Back up host and state together before migration. Older hosts can
  reject signed source records. Keep both at compatible versions.
- Without policy, pre-existing local unsigned data and older captured
  6A records remain usable. Install policy before first use to prevent
  acceptance of unsigned copies. With policy, explicitly list allowed
  unsigned local IDs, including Themes. Missing proof for a managed ID
  gives signature_required. A supplied invalid proof always fails.
- A signed capture permanently closes unsigned admission for that ID
  in the Product catalog. Even if an update subsequently fails, an
  earlier unsigned version can remain Desired while absent from a fresh
  Session. Publish a new authorized signed version to recover. Preserve
  an eligible signed rollback target. Avoid editing the catalog.
- invalid_policy means check permissions, schema and key uniqueness.
  For release_identity_mismatch or invalid_signature, reacquire the
  complete release and verify the publisher. For untrusted_key,
  revoked_key or expired_key, check current provisioning and obtain
  another authorized release. A disabled plugin needs fresh permission
  to enable. Removal and cleanup remain available.
- An already accepted operation can finish after revocation. Check its
  operation ID before retrying. Fresh selection still uses current policy.
  Unaccepted repairs require authorization. Offline decisions rely on
  the local clock and operator-provisioned keys. No transparency log,
  freshness guarantee, content safety audit or remote revocation feed.

## Distribute through a team HTTPS repository

Use separate POSIX workspaces. In the author workspace, keep the signed
output and adjacent .jws file from the preceding steps. Configure the
trusted publisher on both accounts. Then create a new static snapshot.

```text
/plugins publish ./release-1 ./dist/toolkit-1.0-py3-none-any.whl
```

Supply up to 32 Wheel paths. Use a private staging parent you control.
Each copied Wheel passes inert inspection. The version 2 index embeds
each verified proof. Mixed signed and unsigned files are refused.
Unsigned snapshots are version 1 for legacy readers only. Current remote
commands can list them but refuse installation before downloading bytes. Only a complete directory
has `index.json`. Discard incomplete output and retry in a new directory.
Deploy the complete snapshot with your existing HTTPS hosting tools,
grant the service read access and switch the served route as a unit.
Serve exact files with Content-Length and no redirects or compression.

In each consumer account create `~/.loushang-plugin-repositories.json`
outside source control with owner-only permissions (0600). Configure
up to eight names. For example, a public read endpoint can use

```json
{"team":{"url":"https://plugins.example.org/releases"}}
```

Use a lowercase DNS hostname with no trailing slash on the base URL.
For restricted access add a `token` string to that endpoint object
in the private file. Use a scoped read-only bearer credential. Keep
secrets out of the URL, commands, logs and repository. Environment
proxies and redirects are disabled. Only configure servers you intend
to contact. The command uses the standard HTTPX certificate authorities.

```text
/plugins remotes
/plugins remote team
/plugins remote-apply install team PIN SHA256
/plugins enable toolkit
```

Copy the index pin and the chosen digest from the report. Use update
in place of install for an installed package. Requery if the index or
base URL changes. Each request permits 15 seconds with 5 seconds of
inactivity, 256 KiB for the index and 2 MiB for a Wheel. Only explicit
remote queries and submissions connect. Local check-updates stays offline.
TLS authenticates the server. Signed statements bind release identity
and bytes. The server can still withhold or replay valid releases.
Resource names in listings are claims until the Wheel is inspected.

If access fails, check endpoint settings and permissions. On interruption
check /plugins list and the operation before retrying from the same base.
A same-named file previously captured from another path may be refused
even with the same digest. Removing an endpoint leaves installed releases
and retained rollback intact. If interrupted staging blocks a retry, while
idle check the private `~/.loushang-plugin-stage` directory and move
aside only confirmed abandoned transfers. Product holds its own copies.

## Release several commands together

On POSIX, create the editable project and review its four Markdown files.

```text
loushang-plugin init ./toolkit --template bundle --version 1.0
loushang-plugin check ./toolkit --output-dir ./dist --json
```

In `loushang-plugin.json`, schemaVersion 2 accepts 2 to 8 resources.
Each entry has a kind (`skill` or `prompt`) and a unique name within
that kind (`resourceName`, lowercase ASCII kebab case up to 64 characters).
Keep each Skill at `skills/<name>/SKILL.md` and each Prompt at
`prompts/<name>.md`. Match frontmatter names to the project. Only declared
documents are packaged. The expanded tree must fit in 1 MiB. Check the
per-item results in `resources` and correct the first failure before export.
A failure withholds the entire Wheel. Leave single-resource projects on v1.

Use `/plugins browse ./dist`, apply the displayed file and digest, then
`/plugins enable toolkit`. Open a fresh Coding Session. Try both
`/skill:toolkit-review` and `/toolkit-review example`, then the corresponding
plan commands. If a command collides with another enabled package, disable
the conflicting package or rename the item and release a new version.
Recheck command availability alongside native resources. Changing version,
disabling and rolling back affect every command in the package together.
Running Sessions keep their selected release. Before returning to an older
host, switch to a compatible single-resource version while still on this host.

## Verify a single resource project

```sh
loushang-plugin init ./reviewpack --template skill --resource-name review
# Edit reviewpack/skills/review/SKILL.md
loushang-plugin check ./reviewpack --output-dir ./dist
loushang-plugin init ./rewritepack --template prompt --resource-name rewrite
# Edit rewritepack/prompts/rewrite.md
loushang-plugin check ./rewritepack --json
```

The optional `--plugin-id` defaults to the directory name, the resource name
defaults to that ID and `--version` defaults to 1. Use a fresh directory.
To opt an existing Skill scaffold into check, add `loushang-plugin.json`
with exactly these fields and adjust them to match your resource.

```json
{"schemaVersion":1,"pluginId":"reviewpack","version":"1","kind":"skill","resourceName":"review"}
```

Only the matching `skills/NAME/SKILL.md` or `prompts/NAME.md` is packaged.
Use regular UTF-8 files and real directories. Metadata is limited to 16 KiB.
The 1 MiB extracted tree budget includes generated files as well as Markdown.
The author owns the local source and destination directories. Avoid
concurrent edits. The command never runs a project-supplied executable.

Install Coding in the same Python environment. The disposable POSIX check
uses isolated Python with a 180-second smoke timeout and an offline model.
A passing result proves prepared input only in that workspace. Check the
target separately. By default temporary bytes are discarded. Explicit export
uses the exact verified bytes and refuses to overwrite. To keep a revised
build, increment the version in the metadata or choose a fresh output directory.

The version 1 JSON report contains `stages`, `artifactSha256`, `artifactPath`,
`failedStage`, `errorCode`, `hint` and `cleanupFailed`. Exit zero indicates
success. On failure start with the first reported stage. A verification failure
means Product evidence was unavailable or inconsistent. A verification pass
can accompany a Product refusal. Later stages stay `not_checked`. For a
selection failure inspect the resource name and frontmatter. For a use failure
check the document body and Prompt expansion. If cleanup failed, inspect
temporary storage before retrying. A failed export may leave a partial file.

## Share a verified Wheel with a workspace

Give the recipient the exported Wheel and its SHA-256 through a channel
they can verify independently. A digest copied from an untrusted directory
only detects subsequent changes. In a local Coding terminal on POSIX, use
a trusted directory or mounted share. Quote paths containing spaces.

```text
/plugins browse "/mnt/team releases"
/plugins source-add team "/mnt/team releases"
/plugins sources
/plugins browse-source team
/plugins check-updates
/plugins apply install "/mnt/team releases/reviewpack-1-py3-none-any.whl" SHA256
/plugins enable reviewpack
```

Replace SHA256 with the full lowercase digest. Open a new Session and try
`/skill:review` or `/review change` as appropriate. For an upgrade, check again
and use `apply update` with the new file and digest. Old Sessions retain
their selections. Check `/plugins info reviewpack` and the operation ID on
failure before retrying. Existing install and update commands still take
an unpinned path. Product writes require a fenced POSIX workspace.

Discovery inspects direct children only. It stops after 512 entries per
directory or 64 Wheels per request. An incomplete result can hide updates.
Narrow the directory or reconnect a missing share and recheck. Resolve
conflicting archives with the author before choosing. A changed file
requires a new check. Use `/plugins source-remove team` even when offline.
Removing the name leaves installed packages and shared files intact.
The optional workspace file `.loushang/plugin-sources.json` holds up to
eight named directories. Restore a damaged file from a known good copy.
Explicit browse and existing commands remain independent of this file.

## Return to a retained release

In a fenced POSIX workspace, run `/plugins rollbacks reviewpack`. Check
the current selection, the target version and its full archive digest.
Copy the printed `/plugins rollback reviewpack TOKEN` command for that
release. Use `/plugins versions reviewpack` for instance and lease evidence.
The original author directory can be offline.

A listing shows the latest 32 distinct historical choices. It can include
unavailable entries. The token binds the observed inventory revision and
a specific committed release. After any change, list again. Only retained,
self-contained data Wheels with current Product evidence qualify. The
operation rechecks the physical root and runs normal update admission.
Cleaned, reserved, unsupported or unverified versions cannot be restored
this way. Running Sessions keep their choices. Verify the effective enabled
version in a fresh Session and try the actual resource.

If an update stops, check `/plugins doctor reviewpack` and
`/plugins explain OPERATION_ID` in the original workspace. Follow the
reported repair action before another change. Check the selection again
after repair. A missing response alone does not establish whether the
operation committed. If the failure occurred before an operation started,
correct the source or selection and repeat the read before retrying.

## Short Skill/Prompt Author Journey

For a reusable document-only Resource, scaffold source, edit the Markdown,
build, and run a disposable Product smoke before installing in the target
workspace:

```text
loushang-plugin init-coding-skill ./reviewpack --resource-name review
# Edit ./reviewpack/skills/review/SKILL.md.
# Run buildCommand, then validationCommand from the JSON results.
# Run smokeCommand from the JSON result.
```

Use `init-coding-prompt` for a Prompt. Scaffold creation refuses to replace
an existing source directory. The JSON `buildCommand` makes a deterministic
Wheel and still reports Product admission/use as `not_checked`. The
`validationCommand` checks the built Skill/Prompt Wheel as bounded inert bytes.
It is distinct from `loushang-plugin validate <package-tree>`, which accepts
a directory containing `plugin.json`. Its result retains
`productAdmission: not_checked`; the build output also supplies an absolute
`targetInstallCommand` for the destination workspace. `smokeCommand` calls the
Coding-owned `loushang-coding-plugin-smoke` entrypoint
with that exact Wheel in a disposable, offline, fresh Coding Product workspace.
It installs and enables the Plugin, starts a new Session,
invokes the requested Resource, and checks the persisted prepared model input.
The result reports `productAdmission`, `productSelection`, and `productUse`
separately; a failed stage leaves later stages `not_checked`. It currently
requires the ordinary POSIX Product route and proves only that temporary
workspace. Install and enable the Wheel separately in the destination
workspace, then check its own Session. These Skill/Prompt commands do not open
the Theme or Worker candidate gates.

The build JSON now groups `sourcePath`, `artifactPath`, `artifactSha256`, the
Coding compatibility `profile`, `validationResult`, `validationDiagnostics`,
`disposableSmoke`, and the exact `targetInstallCommand`. A Skill or Prompt build
performs the inert Wheel validation immediately; running its printed
`validationCommand` checks the final bytes again. The validator prints the same
target install command only for a valid artifact. `disposableSmoke` stays
`not_checked` until the separate smoke command runs, and the smoke result
remains labelled `workspace: disposable`. Neither author report asserts target
workspace admission.

Use `loushang --discover-local-plugins` from a Coding workspace to inspect
local installed Plugins and native Resources without starting a Session. Add
`--discover-local-plugins-format json` for the version 1 JSON contract;
`--discover-local-query`, `--discover-local-kind`, `--discover-local-source`,
and `--discover-local-limit` filter bounded metadata. Each installed Plugin row
has an Installation identity and, when available, an opaque Package revision
fingerprint. Skill/Prompt kinds for a disabled data Wheel come from bounded
inert validation of its exact Product-bound artifact; they do not imply current
admission. Native Resource rows have a Resource identity and no Plugin ID.
`nativeCatalogSelection` describes a disposable native-only Catalog view;
`productSelection` is `not_checked` for those rows. The response reports
source completeness, diagnostics, and truncation. An unfenced workspace can
still return native rows with a partial result; a local listing never installs
or enables a Plugin.

For the existing Screen Theme candidate, run `loushang-plugin
init-coding-theme ./themepack --resource-name dusk`, edit
`./themepack/themes/dusk.json`, then run its returned `buildCommand` and
`smokeCommand`. The Theme smoke installs and enables the exact Wheel in a
disposable fenced Product workspace, selects `theme: plugin:dusk`, and checks
the Coding Screen Theme consumer against the authored style tokens. This is
candidate evidence for that Wheel, not general Theme rollout, Hosted Mux
support, or admission in the destination workspace.

## Capability Provider

```python
from loushang.plugin import (
    PluginDefinitionBuilder,
    capability_provider,
    plugin_definition,
)


@plugin_definition
def declare(plugin: PluginDefinitionBuilder) -> None:
    plugin.add(
        capability_provider(
            contribution_id="echo-provider",
            capability="example.echo",
            provider_id="org.example.echo/default",
            implementation_version=1,
            contract=1,
            facets=("echo",),
            factory="provider.py:create_provider",
            disposer="provider.py:dispose_provider",
        )
    )
```

The referenced `provider.py` uses only the exact public provider-runtime ABI:

```python
from loushang.plugin.provider_runtime import (
    CapabilityBundleValue,
    CapabilityFacetBinding,
    CapabilityProviderContext,
)


class EchoProvider:
    def __init__(self) -> None:
        self.closed = False

    def echo(self, value: str) -> str:
        return value

    async def close(self) -> None:
        self.closed = True


def create_provider(_context: CapabilityProviderContext) -> CapabilityBundleValue:
    return CapabilityBundleValue(
        facets=(CapabilityFacetBinding("echo", EchoProvider()),)
    )


async def dispose_provider(value: CapabilityBundleValue) -> None:
    provider = value.require("echo")
    if not isinstance(provider, EchoProvider):
        raise TypeError("echo facet has an unexpected value")
    await provider.close()
```

The Definition receives only the narrow builder. Provider source may directly
import Host API names only from the exact
`loushang.plugin.provider_runtime` module; broad author-SDK and Harness
Capability imports are rejected. This is a supported import/API boundary for
trusted host-equivalent Python, not an isolation boundary against reflection or
same-process introspection. The factory receives a
narrow `CapabilityProviderContext` and returns the exact declared facets in a
`CapabilityBundleValue`; the disposer receives that same bundle. Neither path
receives a Graph, Product registry, Approval store, Sandbox, secrets, or a
live owner/service locator.

## Coding Data Skill Wheel

For one independent, document-only Skill, the public author command creates
the exact wheel shape accepted by Coding's current external data Skill profile:
Run these commands from the author directory in an already fenced Coding
workspace; Product Source admission requires an absolute wheel path.

```text
loushang-plugin build-coding-skill skills/review/SKILL.md --plugin-id reviewpack --version 1 --output-dir dist
loushang-plugin validate-coding-wheel "$(pwd)/dist/reviewpack-1-py3-none-any.whl"
loushang --install-package "$(pwd)/dist/reviewpack-1-py3-none-any.whl" --package-scope project
loushang --enable-plugin reviewpack
```

The `SKILL.md` file stays in the author's source directory. The build command
generates the manifest, declaration document, wheel metadata, and RECORD. It
prints the artifact path and digest and refuses to overwrite an existing
wheel. Python authors may use `build_coding_data_skill_wheel()` for
deterministic bytes or `write_coding_data_skill_wheel()` for a new file.

This profile admits one Skill document, with no managed actions, executable
files, or dependencies. Coding Product still captures and revalidates the
final wheel during installation. Generic SDK package validity and Coding
Product compatibility are separate checks. Installation initially leaves the
Plugin disabled; enable it before expecting a new Session to select its Skill.

The [Coding data Skill example](../../../../../examples/plugins/coding_data_skill/README.md)
shows an explicit Product cutover, wheel build, install, new-Session Skill use,
update, disable, and uninstall. It distinguishes the CLI's installed/selected
facts from the separate persisted Model Input evidence.

## Coding Data Prompt Wheel

For one Markdown Prompt file, use the separately gated Coding profile on the
current POSIX fenced Product path:

```text
loushang-plugin build-coding-prompt prompts/review.md --plugin-id promptpack --version 1 --output-dir dist
loushang-plugin validate-coding-wheel "$(pwd)/dist/promptpack-1-py3-none-any.whl"
loushang --install-package "$(pwd)/dist/promptpack-1-py3-none-any.whl" --package-scope project
loushang --enable-plugin promptpack
```

The command creates a deterministic wheel containing `prompts/review.md`,
the manifest, declaration document, and wheel metadata. Python authors may
call `build_coding_data_prompt_wheel()` or `write_coding_data_prompt_wheel()`.
The data declaration helper is `resource.prompt(contribution_id="review-prompt",
locator="prompts/review.md")`. Coding Product admits one Prompt per wheel in
this profile; executable files, dependencies, and other Resource kinds remain
outside it. A selected Prompt becomes available to a new Coding Session as
`/review`. Product Session evidence, not wheel validation alone, proves the
expanded Prompt reached the model input. Method, Asset, and Source still
have no corresponding public Coding wheel profile.

The [Coding data Prompt example](../../../../../examples/plugins/coding_data_prompt/README.md)
contains a source file and the complete build/install/use sequence.

## Candidate Coding Screen Theme Wheel

The Theme profile is a candidate pending its separate Product owner rollout
decision. It accepts one `themes/dusk.json` style document such as:

```json
{"schemaVersion":1,"tokens":{"welcome.title":{"color":"red"},"transcript.error":{"color":"bright_yellow"}}}
```

```text
loushang-plugin build-coding-theme themes/dusk.json --plugin-id themepack --version 1 --output-dir dist
loushang --install-package "$(pwd)/dist/themepack-1-py3-none-any.whl" --package-scope project
loushang --enable-plugin themepack
```

Set the Coding project setting `theme` to `plugin:dusk` and start a new Coding
Screen Session. `resource.theme(contribution_id="dusk-theme",
locator="themes/dusk.json")` and the `build_coding_data_theme_wheel()` Python
recipe create the same declaration profile. The Product admits the verified
wheel and the Resource owner selects its exact Store revision before the Screen
reads the Catalog descriptor. The Screen changes its visible styles; Theme
never enters model input. Disabling the Plugin restores built-in styles after
starting a new Session and restarting its Screen. Duplicate names block
composition, and invalid JSON is refused.
Hosted Mux and live Theme refresh do not consume this candidate.

The [Coding Screen Theme example](../../../../../examples/plugins/coding_data_theme/README.md)
contains the source document and the explicit build, install, selection, and
fallback sequence for this candidate.

## Default-dark Coding Worker Candidate Wheel

The Worker author recipe packages one native executable as a bounded,
reproducible Wheel. It does not launch the executable or approve it for Product
use. On Linux x86-64, the input must be an accepted static ELF; on Windows
amd64, it must be an accepted PE executable. The current profile contains one
read-only `capability.query` Provider with no requested authorities. An
optional, repeatable `--dependency dependency==1` writes up to three distinct
exact pins into Wheel metadata in canonical order.
The [standalone query Worker example](../../../../../examples/plugins/coding_worker_query/README.md)
contains author-facing source plus Linux and Windows compile, Wheel build, and
disposable Product smoke commands. It uses no test fixture import.

```text
loushang-plugin build-coding-worker-candidate build/query-worker \
  --plugin-id reviewworker --version 1 \
  --contribution-id query-provider --owner-id coding \
  --native-platform linux-x86_64 --output-dir dist
```

The command defaults to the matching platform Wheel tag, refuses symlinks,
changed input bytes, oversized sources, invalid native format, and replacing
an existing output. Its JSON reports
`profile: "coding-local-worker-candidate-v1"`,
`productAdmission: "not_checked"`, and `productUse: "not_checked"`.
On Linux and Windows, authors can check Product admission and selection for the
matching native Wheel in a disposable offline workspace:

```text
loushang-coding-plugin-smoke dist/reviewworker-1-py3-none-manylinux_2_17_x86_64.whl \
  --kind worker --plugin-id reviewworker \
  --contribution-id query-provider --owner-id coding
```

A passing Worker smoke reports `productAdmission: "passed"` and
`productSelection: "passed"`. It leaves `nativeRelease` and `productUse` as
`not_checked`: it does not approve a native release, run the executable, or
authorize the caller's real workspace. A failed Product stage is reported
without claiming later stages.
On Windows, use the same smoke arguments with a `win_amd64` Worker Wheel. The
Windows smoke rereads the selected bytes through a Product Session and checks
the exact captured artifact and executable identity.
Python authors can use `build_coding_local_worker_candidate_wheel()` for bytes
or `write_coding_local_worker_candidate_wheel()` for a new file. The Coding
Product still requires its explicit Worker candidate policy, installation,
enabled selected revision, per-install opt-in, approved native closure, and
a Product-issued receipt before a Worker Session can use the package. Coding
Sessions select this candidate only when the caller explicitly supplies
`worker_candidate_plugin_id` on Linux. Dependency-bearing Worker
Wheels require a separately admitted Wheel for each dependency in the Product
Source. The current Package Product admission policy permits bounded
direct-dependency closures of up to four nodes, with pure-Python dependency
members only and no
transitive dependency edges. The real Product regression covers two dependency
Wheels and a non-pure dependency refusal. Product can capture and recheck the
selected dependency closure as bounded inert bytes under one GC read guard;
the earlier single-dependency reader still refuses larger closures. Product
refuses Worker opt-in and activation because no native dependency execution
profile has been approved. The author command does not install dependencies
or claim Product use.

This Worker Wheel recipe is currently a developer candidate, not a self-service
install flow. `loushang --install-package` admits the supported data Resource
Wheels; `loushang-worker-native install` installs an approved Hosting native
release, not the author's Worker Plugin. On Linux, a Product operator can
capture the exact inert Worker candidate through the fenced Product owner:

```text
loushang-worker-native --workspace PATH candidate-capture \
  --wheel dist/reviewworker-1-py3-none-manylinux_2_17_x86_64.whl \
  --contribution-id query-provider --owner-id coding \
  --native-platform linux-x86_64
```

The result identifies the captured digest and reports
`productAdmission: not_checked` and `productUse: not_checked`. On Linux the
operator can then install that exact candidate disabled, and enable the
installed revision using the returned inventory revision:

```text
loushang-worker-native --workspace PATH candidate-install \
  --plugin-id reviewworker --artifact-digest DIGEST \
  --operation-id install-reviewworker-1
loushang-worker-native --workspace PATH candidate-enable \
  --plugin-id reviewworker --artifact-digest DIGEST \
  --operation-id enable-reviewworker-1 \
  --expected-inventory-revision REVISION
```

The install result reports Product admission for that exact Wheel and returns
`alreadyInstalled: true` when a retry finds the same installed revision. The
enable result reports the Desired State operation. Neither proves Session use.

The Product operator must separately review and approve the trusted Loushang
native Hosting release Wheel. `RELEASE_WHEEL` below is that controlled runtime
artifact, **not** `reviewworker`'s candidate Wheel. Use the `reviewId` from
`nativeReleaseReview` and the current `generation` from `status`; a fresh
workspace begins at generation `0`:

```text
loushang-worker-native --workspace PATH status
loushang-worker-native --workspace PATH review --wheel RELEASE_WHEEL
loushang-worker-native --workspace PATH approve \
  --wheel RELEASE_WHEEL --review-id REVIEW_ID \
  --operation-id approve-native-release-1 --expected-generation 0
loushang-worker-native --workspace PATH install --wheel RELEASE_WHEEL
loushang-worker-native --workspace PATH status
```

`install` returns the installed `nativeClosure`; a review or approval alone
does not install the native profile. After the selected candidate and native
closure are current, the operator records the separate per-install decision
and checks its exact identity alignment:

The Linux query route uses the dedicated
`posix-static-query-contained-elf-v1` native profile. Its launcher requires
Landlock and descriptor closure support on the target host and refuses a
launch if either is unavailable. The native release and candidate approval
must be repeated after the launcher source or profile revision changes.

```text
loushang-worker-native --workspace PATH candidate-allow \
  --plugin-id reviewworker --operation-id allow-reviewworker-1 \
  --expected-generation 0
loushang-worker-native --workspace PATH candidate-status \
  --plugin-id reviewworker
```

Use the current opt-in generation if this Plugin has an earlier decision.
`identity_match_in_read` is only a read-only alignment observation; neither it
nor a successful build, capture, approval, or install proves Session use. An
actual query through the explicit Product Session path below supplies that
evidence for the selected Wheel.

For an installed Linux candidate, capture the new Wheel under its new versioned
filename, revoke the current per-install opt-in, then update the exact old
selection. Use the new digest from `candidate-capture` and the current inventory
revision from the Product operation:

```text
loushang-worker-native --workspace PATH candidate-revoke \
  --plugin-id reviewworker --operation-id revoke-before-update \
  --expected-generation GENERATION
loushang-worker-native --workspace PATH candidate-update \
  --plugin-id reviewworker --from-artifact-digest OLD_DIGEST \
  --artifact-digest NEW_DIGEST --operation-id update-reviewworker-2 \
  --expected-inventory-revision REVISION
loushang-worker-native --workspace PATH candidate-allow \
  --plugin-id reviewworker --operation-id allow-reviewworker-2 \
  --expected-generation NEXT_GENERATION
```

The update refuses an allowed opt-in, a changed old selection, or a stale
inventory revision. The CLI reports
`coding_worker_candidate_opt_in_revoke_required` when the allow decision still
exists, and `coding_worker_candidate_update_selection_stale` when the expected
selection or revision changed. It uses the Product lifecycle update transaction
and reports `productUse: not_checked`; the new revision needs a fresh allow
decision and an actual Session query for use evidence. Repeating the exact
successful operation ID, old and new digests, and expected inventory revision returns
`alreadyUpdated: true` while that committed selection is still current. A
different operation ID or later inventory change is refused; inspect
`candidate-status` before attempting another update. Old Session receipts are fenced
by the changed selected revision. The former Wheel remains subject to separate
retirement and Package GC checks.

To stop and remove a selected candidate, revoke its per-install opt-in, then
disable and remove the exact installed revision using the latest inventory
revision for each Desired State operation:

```text
loushang-worker-native --workspace PATH candidate-revoke \
  --plugin-id reviewworker --operation-id revoke-reviewworker-1 \
  --expected-generation GENERATION
loushang-worker-native --workspace PATH candidate-disable \
  --plugin-id reviewworker --artifact-digest DIGEST \
  --operation-id disable-reviewworker-1 \
  --expected-inventory-revision REVISION
loushang-worker-native --workspace PATH candidate-remove \
  --plugin-id reviewworker --artifact-digest DIGEST \
  --operation-id remove-reviewworker-1 \
  --expected-inventory-revision NEXT_REVISION
```

`candidate-remove` changes Desired State to absent after opt-in revocation.
If the allow decision remains, it reports
`coding_worker_candidate_opt_in_revoke_required` without removing the Plugin.
It reports `packageRetirement: not_checked`; physical Package GC and any
pinned Session retirement require separate Product evidence.
After every pinned Session has been disposed and the Worker attempt history is
settled, a Linux candidate operator can run the separate offline Package GC
command and delete each exact candidate returned for this Plugin:

```text
loushang-package-gc --workspace PATH --worker-candidates prepare
loushang-package-gc --workspace PATH --worker-candidates list
loushang-package-gc --workspace PATH --worker-candidates delete \
  --candidate-id CANDIDATE_ID --attempt-key retire-reviewworker-1
```

The update-to-remove operator regression deletes both the old and new Wheel
roots and checks their physical absence. `candidate-remove` itself never claims
that deletion. An unsettled attempt or retained reference keeps GC closed; the
operator must use the exact review and repair path for that debt.

The following Windows command blocks use Command Prompt's `^` line continuation.
On Windows AMD64, the Product operator can capture the independently built
Worker Wheel, install the captured digest disabled, and enable that exact
revision. Use `artifactDigest` from `workerCandidateBinding` in the capture
result and `candidateInstall.inventoryRevision` from the install result:

```text
loushang-worker-windows-candidate --workspace PATH candidate-capture ^
  --wheel dist/reviewworker-1-py3-none-win_amd64.whl ^
  --contribution-id query-provider --owner-id coding
loushang-worker-windows-candidate --workspace PATH candidate-install ^
  --plugin-id reviewworker --artifact-digest DIGEST ^
  --operation-id install-reviewworker-1
loushang-worker-windows-candidate --workspace PATH candidate-enable ^
  --plugin-id reviewworker --artifact-digest DIGEST ^
  --operation-id enable-reviewworker-1 ^
  --expected-inventory-revision REVISION
```

Capture reports `productAdmission: not_checked` and `productUse: not_checked`;
install and enable still do not prove Session use. The same candidate update,
disable, and remove arguments are available through this Windows command.
Its older `--windows-candidate` spelling remains accepted.
Revoke the per-install opt-in before update or removal,
pass the current inventory revision to each mutation, and use the new digest
returned by `candidate-capture` for an update. The command returns the Product
operation or exact update replay; `candidate-remove` still leaves Package
retirement and GC to their separate Product commands. This explicit route
admits self-contained read-only query Wheels; dependency execution, effectful
Tools, and default Worker routing remain closed.

Windows uses separate native-release subcommands. Review the trusted Loushang
runtime Wheel, rather than the author's Worker Wheel, and retain the returned
review ID and current approval generation:

```text
loushang-worker-windows-candidate --workspace PATH release-status
loushang-worker-windows-candidate --workspace PATH release-review --wheel RELEASE_WHEEL
loushang-worker-windows-candidate --workspace PATH release-approve ^
  --wheel RELEASE_WHEEL --review-id REVIEW_ID ^
  --operation-id approve-native-release-1 --expected-generation GENERATION
loushang-worker-windows-candidate --workspace PATH release-install ^
  --wheel RELEASE_WHEEL --review-id REVIEW_ID
loushang-worker-windows-candidate --workspace PATH candidate-allow ^
  --plugin-id reviewworker --operation-id allow-reviewworker-1 ^
  --expected-generation OPT_IN_GENERATION
```

Native approval and per-install opt-in have separate generations. Use
`release-status` for the former and `candidate-status --plugin-id reviewworker`
for the latter. Updating the Worker requires revoking its old per-install
decision and granting the selected new digest a fresh decision; native release
approval alone does not authorize that new Worker revision.

After Session disposal, Windows retains an attempt's private stage until an
offline operator verifies and retires it. All Product Sessions must be closed
before these operations:

```text
loushang-worker-windows-candidate --workspace PATH list-attempts
loushang-worker-windows-candidate --workspace PATH inspect --attempt-id ATTEMPT_ID
loushang-worker-windows-candidate --workspace PATH review-normal --attempt-id ATTEMPT_ID
loushang-worker-windows-candidate --workspace PATH retire-normal ^
  --attempt-id ATTEMPT_ID --review-id REVIEW_ID
```

The Windows command reports `windows_worker_candidate_opt_in_revoke_required`
when an update or removal still has an allow decision. Revoke that decision
using its current generation before retrying. An update with a changed selected
revision or inventory CAS reports
`windows_worker_candidate_update_selection_stale`; reread the Product inventory
and verify both old and new digests. Neither refusal commits an update. Other
unproved recovery conditions continue to report unavailable rather than claiming
successful cleanup.

A crashed attempt uses `recover-crash --attempt-id ATTEMPT_ID`; it must not be
treated as a normal exit. If recovery refuses or native termination is
unproved, retain the reported debt and keep Package GC closed. Once all retained
attempts are settled and retired, run the separate Windows offline GC steps:

```text
loushang-package-gc --workspace PATH --windows-candidate --worker-candidates prepare
loushang-package-gc --workspace PATH --windows-candidate --worker-candidates list
loushang-package-gc --workspace PATH --windows-candidate --worker-candidates delete ^
  --candidate-id CANDIDATE_ID --attempt-key retire-reviewworker-1
```

`--windows-candidate` is required by `loushang-package-gc` on Windows; if it is
missing, the command reports `package_gc_platform_unsupported`. A successful
disable or remove does not establish native process termination, stage
retirement, or Package deletion.

On Linux, a Product operator can inspect or change per-install Worker opt-in
with `loushang-worker-native --workspace PATH candidate-status`,
`candidate-allow`, and `candidate-revoke`, each with `--plugin-id PLUGIN`.
Allow and revoke also require an operation ID and expected generation; allow
can set `--require-worker`. The Product derives the selected candidate and
requires an approved installed native release. These commands do not change
default Coding Session routing. `candidate-status` reports
`ordinarySessionRouting: "python_sdk_explicit_linux"` and
`defaultSessionRouting: "closed"`. Its `candidateSelection` is a read-only,
partial observation of the selected Worker version and executable digest;
`productUse` remains `not_checked`, and a changed snapshot is reported as
`stale_evidence`. `candidateOptInAlignment: "identity_match_in_read"` means
the selected artifact, contribution, owner, and native platform match the
retained allow decision in this read. It is not a native release or Session-use
check.
That status field names the explicit Python SDK route; the separately approved
CLI route below is not encoded in its value. RPC and Screen do not offer a
Worker selection switch.

The P4 ordinary-turn route adds `--worker-query-plugin PLUGIN_ID` for a new,
persisted `coding-standard` print- or text-mode Session on Linux or Windows
x86-64. Its Linux opt-in scope was
approved after [PR #653](https://github.com/zhnt/loushang/pull/653) passed native,
ordinary-turn, lifecycle, and cross-platform checks and independent security,
platform, and lifecycle reviews. This approval is not general Worker admission;
each workspace still requires its exact native release and per-install opt-in.
The Windows route requires the `windows-lpac-contained-pe-v1` native profile;
its Product approval, release, and opt-in remain explicit. It does not expose
general Worker self-service or select a Worker by default.
It registers one Session-owned `worker_query_symbol` Tool backed by the same
read-only Product facet as the explicit SDK query. A model-visible Tool call
and its persisted result are required before claiming Product turn use:

On Linux:

```text
loushang --mode print --cwd PATH --composition-set coding-standard \
  --worker-query-plugin reviewworker \
  "Use worker_query_symbol to query the review symbol."
```

In Windows Command Prompt:

```text
loushang --mode print --cwd PATH --composition-set coding-standard ^
  --worker-query-plugin reviewworker ^
  "Use worker_query_symbol to query the review symbol."
```

The same explicit selection is available with `--mode text` for a new
persisted Session; Worker selection remains absent by default.

The four checks are separate: builder/validator proves inert Wheel bytes;
native `review`/`approve`/`install` proves the exact H6 release; Product
`candidate-status` after install, enable, and allow proves current candidate
alignment; the new Coding Session's startup receipt and Tool result prove its
actual selected revision and query. A passing earlier check never fills in a
later check. The candidate route refuses minimal/architecture sets, disabled
Base, nonpersistent Sessions, and unsupported platforms. Revocation, changed
selection, or an expired admission must refuse the next query through the
Product owner.

The Python SDK exposes the same selected read-only query through an ordinary
Coding Session. For a direct Session, first call
`manager = await SessionManager.new_with_composition(session_dir=..., cwd=...,
composition_set="coding-standard", defer_materialization=False)` so the
transcript owner pins the set before writing its Header. Pass that manager to
`create_agent_session(session_manager=manager,
worker_candidate_plugin_id="reviewworker")`.
The caller can query the selected Worker with
`await session.query_worker_symbol("review")` and must dispose the Session
when done. For a hosted first Session, use
`create_agent_session_runtime(..., persist=True,
worker_candidate_plugin_id="reviewworker")`, then
`await runtime.create_session(cwd=...)` and query the returned Session in the
same way. The hosted transcript owner materializes that new Session before
issuing its Product receipt. The Product still checks the selected installed
revision, native approval, current receipt, and per-install opt-in. On Windows,
passing `worker_candidate_plugin_id` explicitly selects the Windows Worker
candidate for that Session. The explicit Windows ordinary CLI route described
above uses the same Product admission and per-install authorization. Native
evidence must match the delivered revision; an earlier PR's reports do not
establish support for a later revision. Worker selection remains explicit.

For this ordinary Session path, the Product keeps the selected Transcript's
source, path, file identity, and startup locator fingerprint pinned. It
rechecks current Session discovery and compares the bounded on-disk Transcript
with its Session owner at each Worker policy witness. Appends committed by that
owner retain the attached locator revision; an external append, same-ID copy,
file replacement, or changed discovery source refuses the next query. A
detached query of an existing Session instead uses its exact discovery
snapshot.

For an already persisted Coding Session in that workspace, the explicit Linux
query Consumer can use the selected Worker after native release approval,
installation, and candidate opt-in:

```text
loushang-worker-native --workspace PATH query \
  --plugin-id reviewworker --session-file EXISTING_SESSION.jsonl --symbol review
```

The command returns JSON under `workerQuery.text`. It binds the existing
Session identity and current Product receipt, starts the installed Worker under
the native gate, and retires the Worker after the bounded query. It does not
create a Session, call a model, or route ordinary Coding turns. A Worker that
only implements this query contract does not provide Coding LSP tools or
diagnostics; those require their own Product and owner acceptance. This
explicit candidate has finite receipt and start-gate journals and is not a
general high-volume Worker route.
`loushang-worker-native --workspace PATH list-gated-attempts` lists retained
Product start-gate attempt IDs and phases for recovery triage; it does not
authorize a repair.

If the Linux Product process exits during an ordinary Worker turn, wait until
the exact native group is absent, then use the attempt ID from that list to
recheck each owner in order:

```text
loushang-worker-native --workspace PATH review-orphan-runtime --attempt-id ID
loushang-worker-native --workspace PATH repair-orphan-runtime \
  --attempt-id ID --review-id ORPHAN_REVIEW_ID
loushang-worker-native --workspace PATH review-gated-attempt --attempt-id ID
loushang-worker-native --workspace PATH settle-gated-attempt \
  --attempt-id ID --review-id GATED_REVIEW_ID --plan-id PLAN_ID
loushang-worker-native --workspace PATH repair-payload-debt \
  --attempt-id ID --plan-id PLAN_ID
loushang-worker-native --workspace PATH settle-crashed-c5 --attempt-id ID
```

Each command reopens Product evidence. A stale review, live group, unretired
orphan lease, unsettled Supervisor, or incomplete payload repair stops the
sequence. The final command settles the exact C5 activation attempt and then
Package GC can verify its retained history; it does not discard the journals.
If C5 settlement reports `coding_worker_crash_c5_runtime_active`, close the
other active Product Session normally before retrying the same attempt.

## Read-only Coding Preview

In a POSIX workspace that has completed the fenced Product cutover, inspect
the currently enabled data Resource composition without creating a Session:

```text
loushang --preview-current-plugins --preview-composition-set coding-standard
```

For a new ordinary Coding Session, `loushang --composition-set coding-minimal`
selects the same canonical Product request for startup. The preview-only flag
does not affect startup. If neither is given, preview and startup both infer
`coding-architecture` when a `coding.arch` settings key exists, even when its
mount mode is disabled; otherwise they use `coding-standard`. An explicit
`--composition-set` overrides that inference. Preview JSON separates
`requestedComposition` from the projected Product and Catalog outcome; the
request does not enable a disabled Plugin. Existing Sessions keep their pinned
composition choice. Create a new Session to switch sets.

The JSON reports Product admission, projected Skill/Prompt names, stable
blocking codes, and explicit evidence gaps. `compiledPluginIds` covers the
data Resource compilation path; it does not claim a Capability Provider was
activated or that a Resource reached model input. The result is
`partial_evidence` because Session invocation options and an actual Catalog
generation are not captured. Persisted global/project disabled-Skill settings
are applied and identified by `disabledSkillSettingsRevision`; session-local overrides
remain in the invocation gap. An unfenced workspace returns
`plugin_preview_product_not_fenced` without creating Plugin state.
Coding's JSONL RPC Host also accepts `preview_current_plugins` with explicit
`productId`, `scopeId`, and `compositionSetId`; obtain the opaque `scopeId`
from the CLI result. Its `data` field uses the same preview schema and describes
a prospective new Session, not a change to the active RPC Session.
The optional `plugin_management_snapshot_v1` RPC query accepts `productId`,
`scopeId`, and an optional sorted `pluginIds` list. It reads only a fenced
Product workspace and returns the management projection, including verified
`backupRetention` when available. It does not submit a command or authorize
private-data deletion.
In the Coding Screen or plain TUI, `/plugins` presents the same read-only,
partial `coding-standard` preview in the local UI. It shows compiled Plugin
IDs, projected Catalog resources, blockers, and evidence gaps. `/plugins list`
reads the management owner's Installation and Desired State projection,
including convergence, unknown dimensions, and pending operation IDs. In an
already fenced workspace, `/plugins enable ID`, `/plugins disable ID`, and
`/plugins remove ID` submit exact Desired State commands under the Coding TUI
actor. Each result shows its operation ID; `/plugins repair OPERATION_ID`
resumes only a pending operation from that same actor. A stale Desired State
revision is reported for a fresh user decision. Changes reach new Sessions;
the active Session keeps its selected generation. Package install/update and
A2 repair use separate owner paths. For a Package A2 operation, the local TUI
accepts `/plugins repair-package ACTION OPERATION_ID` and delegates to the
same exact Product repair SDK as the offline CLI. `inspect-staging` activates
Product recovery; a committed repair affects only new Sessions. Coding's
optional JSONL RPC uses `repair_plugin_package_v1` with `productId`, `scopeId`,
`action`, and `operationId` and validates the Product scope before execution.
`/plugins explain OPERATION_ID` reads the existing A2 Package, A1 Management,
and Product handoff evidence by Package operation ID. It reports the joined
status and missing owner evidence as a partial read; it does not repair A2 or
claim that a new Session selected the result.

### Inspect and change a local data Wheel

In an idle local Coding Session, enter `/plugins help` to see the commands.
Use `/plugins info ID` for the Desired selection, version and content digest.
Use `/plugins versions ID` for the same selection and up to eight observed
instances with their lease counts. Missing instance evidence appears as
unknown. The selected version can differ from what this Session is using.

Use `/plugins list` or `/plugins info ID` to compare the workspace package
with the current Session. The comparison includes content, dependency lock
and source identity. A rebuild with the same version can show
`Update pending`. `Still pinned` after disabling or removing a Plugin
records the Session's selection only. Execution remains subject to policy.
An incomplete legacy or deferred selection may show `Unknown`.
Use `/plugins manage` for a searchable full-screen list or a plain summary.
Choosing an action prepares an editable command. Review it before submitting.

Use `/plugins doctor [ID]` to check the first eight rows or focus on one ID.
Session declarations come from the held package, which may be older than
the workspace selection. A lease alone cannot provide a declaration list.
The report preserves this uncertainty and does not activate a deferred slot.

For a local Skill or Prompt, use `/plugins inspect PATH.whl` before changing
the workspace. The read-only author profile rejects extras and distribution
dependencies. Compare the archive digest with your build output. The package
content digest in info covers different data. The diff compares contribution
IDs, kinds and resource labels against the Session. An unchanged label can
hide a changed body. Potential name conflicts omit aliases, native resources
and unobserved packages. Product policy and actual use remain unchecked.
Other profiles, including Theme and Worker, are outside this inspection route.

In an already fenced POSIX workspace, use a validated local data Wheel.
Quote paths with spaces. Relative paths start at the Session workspace.
For example, with two builds of a Plugin named `reviewpack`, run these
commands individually, checking each result before continuing.

```text
/plugins install "my wheels/reviewpack-1-py3-none-any.whl"
/plugins info reviewpack
/plugins enable reviewpack
/plugins update "my wheels/reviewpack-2-py3-none-any.whl"
/plugins versions reviewpack
```

The Wheel identifies the Plugin. Update requires the file and never
searches a registry. The running Session stays pinned. In a saved local conversation,
use `/reload session` when idle to reopen the same history. Alternatively,
exit and use `loushang --resume <session-id-or-path>`
on a compatible saved conversation. This opens a new runtime under
current policy. Call the Skill again to use its newly selected content.
You can also start a fresh conversation.

If a command is interrupted or fails, inspect `/plugins list` and use
`/plugins explain OPERATION_ID` when available before retrying.
Source capture or a Desired
change may have persisted. These commands never migrate an old workspace.

## Local Management SDK

The local Coding management SDK is separate from the Plugin author SDK. It
works on an already fenced workspace without starting a Session. Read and
command clients use the same Product owner projection:

```python
from loushang.coding.plugin_management_read_sdk import (
    open_coding_plugin_management_read_client,
)
from loushang.coding.plugin_management_command_sdk import (
    open_coding_plugin_management_command_client,
)

workspace = "/absolute/path/to/workspace"
read = open_coding_plugin_management_read_client(workspace)
management = read.management_snapshot(correlation_id="author:inspect")
preview = read.preview_current(correlation_id="author:preview")

commands = open_coding_plugin_management_command_client(workspace)
snapshot = commands.snapshot(
    correlation_id="author:before", plugin_ids=("reviewpack",)
)
result = commands.submit_desired(
    plugin_id="reviewpack",
    action="enable",
    expected_inventory_revision=snapshot["ownerRevisions"]["desiredState"],
    operation_id="author:enable:reviewpack:1",
    correlation_id="author:enable",
)
```

Use a new operation ID for a new command; reuse the same ID only to retry that
exact command. A stale Desired State revision requires a new snapshot and a
new decision. `commands.operation(operation_id, correlation_id=...)` observes
the durable result, and `commands.repair_own_desired_operation(...)` resumes
only a pending command issued by that SDK actor. The read client also exposes
`explain_operation(...)`. Neither client installs a Wheel or proves a new
Session consumed its Resource. Package A2 repair uses the separate Product
repair SDK.

## Skill Resource And Managed Action

```python
from hashlib import sha256

from loushang.plugin import (
    package, resource, skill_action, skill_action_effect, write_package_tree,
)

script = b"print('review')\n"
review = resource.skill(
    contribution_id="review-skill",
    locator="skills/review",
    actions=(
        skill_action(
            id="review",
            script="scripts/review.py",
            script_digest=sha256(script).hexdigest(),
            runtime="python",
            argv=("--check",),
            effects=(
                skill_action_effect(
                    kind="filesystem.read",
                    target="workspace",
                ),
            ),
        ),
    ),
)
generated = package(
    id="org.example.review",
    version="1.0.0",
    contributions=(review,),
)

validation = write_package_tree(
    "my-plugin",
    generated,
    content_files={
        "skills/review/SKILL.md": b"# Review\n",
        "skills/review/scripts/review.py": script,
    },
)
assert validation.valid, validation.diagnostics
```

`write_package_tree` requires a new destination, rejects escaping paths and
file collisions before writing, and returns inert validation diagnostics. It
does not make the generic package Product-compatible; use the Coding data wheel
recipe for that narrower installed artifact route.

Resolve each declaration, Definition, Worker entry and Resource from the
directory containing `plugin.json`. A nested `packageRoot` does not move
these paths. Declare actions on the exact Skill that supplies
`actions.json`. A sibling Skill cannot supply that file on its behalf.
Composite data Wheels require both `manifestVersion` and `engine`.

`SKILL.md` remains the Resource identity; the generated `actions.json` is only
its managed-action sidecar. Environment literals have an author-enforced
non-secret precondition—validation does not classify arbitrary strings or
resolve secrets. Execution always requires Host Approval and required
containment. PLC8 managed execution is currently admitted only on Linux with
the Harness-owned Bubblewrap backend, immutable sealed-executable support, and
Bubblewrap's `--ro-bind-data` plus `--ro-bind-fd` features. A Linux host missing
those two managed-bind features may still use ordinary Sandbox execution, but
it cannot acquire managed-action start authority.
Managed actions are also available only from the exact graph-owned Resource
generation. That owner derives the immutable action facts and constructs the
canonical Skill consumer atomically; it accepts no caller-provided capture,
consumer, or transferable grant. Copying Catalog fields into another consumer
does not create action-owner authority, and no owner-construction capability is
part of the public author SDK.
Other hosts may compile, inspect, and validate the declaration, but execution
fails closed until they provide an equally strong owner-admitted mechanism.

## Validate Before Execution

```text
loushang-plugin validate ./my-plugin
```

Validation is safe for inspection: it does not import or execute Definition
code. To run developer conformance in the current same-trust process, use the
separate explicit command:

```text
loushang-plugin conformance ./my-plugin --approve-execution
```

The conformance command executes package Python. Use it only for code you
trust. It is not activation Approval, containment, or a substitute for the
runtime Plugin lifecycle.

## Reproduce a project environment

In a local Coding terminal, choose the exact release files for the team.
For a signed repository named team, run the following in a clean author
workspace with a configured publisher policy.

```text
/plugins project export remote team dist/notes-1-py3-none-any.whl dist/review-2-py3-none-any.whl
```

For a folder use `project export local team` followed by the Wheel paths.
Use the actual canonical filenames from the verification reports. Quote
paths containing spaces. Export defaults to enabled. Review the ID, source
alias and enabled flag in `.loushang/plugins.toml`, then review version,
SHA256, publisher and resource claims in `.loushang/plugins.lock`. A null
publisher identifies unsigned local input under existing user policy.
Project data cannot authorize a publisher or grant a permission.

Commit only these two files together. If the project ignores .loushang,
use `git add -f -- .loushang/plugins.toml .loushang/plugins.lock` after
review. Keep the local registry, endpoints, keys and trust policy private.
Export never overwrites. For a revision, export in a clean workspace and
replace both tracked files. Restore both after an interrupted export.

In a separate fenced POSIX consumer workspace, configure your own trust
policy and the named repository, or use `/plugins source-add team DIR`
for the local variant. Verify the directory mapping independently before
planning. For the signed repository review the endpoint with
`/plugins remotes`. The following commands run only when requested.

```text
/plugins project status
/plugins project plan
/plugins project sync SHA256
```

Status reads local project and Product state offline. Plan can contact
named remote repositories for pending releases. Read the full diff
and copy the exact sync command from the report. Sync checks the plan
again and verifies every pending artifact before the first change.
A stale confirmation requires a new plan. An already matching environment
needs no source access. Other installations remain untouched. To downgrade,
review `/plugins rollbacks ID` independently. A retained filename with a
different recorded source or proof may require a new release.

Each installation, update, enable and disable is a separate operation.
A failure can leave earlier steps committed. Even a signed capture before
installation can bar unsigned rollback. Check the listed operation with
`/plugins explain OPERATION_ID`, follow the indicated repair command when
applicable, inspect private staging if cleanup failed, then plan again.
A saved conversation retains its selection. Use `/reload session` when
idle or start a fresh Session and try the actual commands. Use
`/plugins doctor ID` to investigate unresolved conflicts.

## Explain differences in the management center

Run `/plugins manage` to open the local browser. Filter for **Team
overview** or open a plugin and select **Team details**. Enter prepares
an editable command. Review and submit it separately. The same commands
work directly in a local Coding terminal.

| Command | What to check |
| --- | --- |
| `/plugins manage overview` | Compare named sources, project claims, Desired selection and held versions offline. If the summary omits an ID, open its detail directly. |
| `/plugins manage detail toolkit` | Compare claimed, inspected and held contributions. Only this view inspects the selected trusted Wheel. A missing Wheel or rejected trust leaves its contents unverified. |
| `/plugins browse-source team` or `/plugins remote team` | Inspect local candidates or explicitly contact the named remote for releases and trust evidence. A source alias alone proves no origin. |
| `/plugins project plan` | Review intended changes. Use the exact sync command from a fresh plan. |
| `/plugins doctor toolkit` and `/plugins versions toolkit` | Check selection, unknown evidence, pending work and instances. Use explain with the operation ID before repair. |
| `/plugins rollbacks toolkit` | Review eligible earlier releases. Confirm with the displayed rollback command after checking retention and trust. A rollback may leave the project and local state different. |

A matching selection alone cannot prove a command ran. A disabled
installation needs explicit enablement before new selection. A rejected
publisher requires a policy or release decision, never a grant from
project data. An updated installation or rollback leaves a running
Session on the version it holds. In an idle saved conversation use
`/reload session` to re-evaluate, or open a new Session. Verify the actual
Skill or Prompt with its own command. On an older unfenced workspace
continue using existing commands when team evidence is unavailable.
