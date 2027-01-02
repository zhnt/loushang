# HarnessGUI

This directory contains the Product-neutral native HarnessGUI shell accepted by
[GUI-B0 issue #582](https://github.com/zhnt/loushang/issues/582). React and
TypeScript own presentation and UI-local state; Tauri/Rust owns desktop
integration and adapts the accepted App Contract slice. The GUI does not
own Product, Harness, AppService, or AppHost runtimes.

Both browser and desktop launches use real AppHost data. A disconnected Host
shows a disconnected shell and Host settings; there is no Mock fallback or
product fixture mode. Deterministic clients live under `tests/support/` only.
The browser adapter reuses authenticated AppClient/ExecutionClient contracts;
React uses the same validated snapshot projection as the native bridge.

The native AppServer client is the standalone Rust crate `gui/app-client`.
Tauri's native bridge and the protocol integration probes link the same crate.
It uses the existing authenticated AppServer TCP frames and local connection
records. Run its unit tests with
`cargo test --locked --manifest-path gui/app-client/Cargo.toml`. To verify it
against a real local AppHost with a deterministic model, run
`uv run python scripts/gui/check_apphost_integration.py` from the repository root.
Tauri handles local requests in process. The browser sends the same requests
to the standalone Rust Web server, which calls the shared AppServer client.
Both connect to an independently started AppHost.

For shared desktop and Web visual conventions, see the [GUI style guide](../docs/internals/architecture/gui-ui-guidelines.md).

## Connect to a local AppHost

The installed desktop can start, stop, and restart its local AppHost from the
main window, Host settings, and tray. The desktop and the loopback Web server
delegate to `loushang-mux service`. Closing the frontend leaves AppHost running.
Open the Projects context menu and choose **Create workspace** to start with
no folders. **Add project** starts with a linked folder. **Manage workspace** shows the folder aliases,
individual availability, and the default folder. Folder paths are interpreted
on the connected AppHost. Workspace and Mux identities survive a folder change,
and Session history stays in the existing AppHost-owned transcript store.
Ordinary chats use the default Workspace without any user folder.

**Delete workspace** asks for confirmation before permanently removing a
workspace and its conversations, including previously closed conversations.
Linked folders and their files stay on disk. A missing folder does not block
workspace deletion.

File and command operations go through the existing authorization flow and are
limited to the admitted folder identities. A relative path uses the default
folder. An absolute path or an explicit command working directory can target
another linked folder. Commands require the Host's supported filesystem sandbox.
Removing or replacing a linked folder immediately revokes that folder for
new tool actions. Clearing or changing the default stops relative access
through the previous default. Restart AppHost to activate a newly linked
folder or a new default in already loaded Sessions.

In the composer, select a model to see the reasoning efforts reported by
AppHost for that model. This also works before the first message of a new
Session. The first message is sent only after the chosen model and any explicit
effort are confirmed. Reopened Sessions restore their saved effort when it is
still available.

For Windows source development, install uv and run the desktop:

```powershell
npm.cmd --prefix gui ci
npm.cmd --prefix gui run dev
```

On first launch from a checkout, the launcher runs `uv sync --locked` if
`.venv/Scripts/loushang-mux.exe` is missing. It honors `UV_PROJECT_ENVIRONMENT`
and reports any setup failure in the terminal. Set `LOUSHANG_MUX` to an
absolute path to use a different management command.

Development automatically connects to a running local AppHost. If AppHost is
stopped, choose **Start and connect** in the desktop window.

For browser development, use `npm.cmd --prefix gui run dev:web`. Enable Web
service controls by setting `web.manageLocal` in the BFF configuration below.
Windows management runs without a console window.

Linux installed packages configure the bundled management command. For Linux
desktop development, run these commands from the checkout root:

```sh
uv sync --locked
npm --prefix gui ci
npm --prefix gui run dev
```

The dev launcher discovers the checkout's `.venv/bin/loushang-mux` and uses
its managed backend. Choose **Start and connect** from the desktop. A
`LOUSHANG_MUX` override selects a different management command. AppHost also
supports independent administration through `loushang-mux service`.

For a frontend-only deployment with a prestarted AppHost, set
`LOUSHANG_APP_RECORD_ROOT` to its absolute connection record directory, or set
`appServer.recordRoot` in `$LOUSHANG_HOME/host.json`:

```json
{"appServer":{"recordRoot":"/absolute/path/to/connection"}}
```

Both development surfaces use the same frontend. Vite proxies browser requests
to the Rust Web listener on loopback. The Tauri development hook builds the
listener and browser assets for both `npm run dev` and `npm run tauri -- dev`.
The tray's Open Web action starts the listener on demand.
AppHost continues running by default when either frontend exits. Under
**Settings → Host**, enable **Start and stop AppHost with the desktop app** to
start the managed local service on desktop launch and stop it on quit.
Closing a window to the tray keeps the app and service running.

Storage below `LOUSHANG_HOME` (default `~/.loushang`) follows existing ownership:

| Path | Owner and meaning |
| --- | --- |
| `models/*.json` | Existing user model registry; unchanged |
| `auth/<provider>-auth.json` | Existing model OAuth credentials; unchanged |
| `coding/settings.json` | Existing Coding settings; unchanged |
| `connections.json` | Saved desktop connection targets |
| `gui.json` | Desktop preferences, including `appHostFollowsDesktop` (defaults to `false`) |
| `host.json` | Local AppServer and standalone Web listener configuration |
| `state/web/` | Shared adapter discovery, ownership locks and logs |
| `data/client-preferences.sqlite3` | Shared frontend pins and last Workspace |
| `data/`, `state/`, `lmux/` | Existing business, internal and managed-service storage |

Language, appearance and Markdown theme remain independent localStorage
preferences. Navigation changes use atomic operations so concurrent windows do
not overwrite each other's pins. Other windows observe changes on the next
one-second refresh; each open window keeps its own current selection and drafts.
Account authentication is not implemented yet. A future Host-managed login can
serve GUI, TUI and browser sessions without exposing credential files to JavaScript.

### Local Web access

Build the Web assets, then run the server without a desktop:

```sh
npm --prefix gui run build:web
cargo run --locked --manifest-path gui/web/Cargo.toml -- --dist gui/dist
```

The default listener is `127.0.0.1:1422`, accessible only from this machine.
Set `web.bind` in `host.json` or use **Settings → Web** to listen on a local
interface IP or on all IPv4 interfaces with `0.0.0.0`. Apply restarts a managed
listener. After editing the file directly, restart Web to load the new value.
For a wildcard listener, the desktop opens a loopback URL and other devices
use the server's interface IP and Web port.

Anyone who can reach the listener can use its workspaces and sessions without
signing in. Use non-loopback bindings only on trusted networks. The browser reads and writes
shared configuration through the Host API. Files are stored in the Host machine's
`~/.loushang`. Provider
credentials and private AppHost records never enter the browser. Closing the
server releases its connections without stopping managed Hosts.

When the local management command is available, Web discovers and connects to
the running default AppHost. In a source checkout, set `LOUSHANG_MUX` to the
absolute path of the installed management command. Start, stop and restart
require a local connection and opting in with `web.manageLocal` for a
standalone listener.

Optional `host.json`:

```json
{"web":{"bind":"127.0.0.1","port":1422,"dist":"/absolute/path/to/gui/dist","manageLocal":true}}
```

Account login and authenticated remote deployment are deferred. See the
[open design questions](../docs/internals/architecture/gui-web-config-open-questions.md).

## Application branding

Change two fields in [Tauri configuration](src-tauri/tauri.conf.json) to build
a renamed GUI. Both default to `loushang-gui`.

- `productName` sets the desktop window title, tray labels, React shell text,
  and browser tab title. It can contain spaces.
- `mainBinaryName` sets the release executable name. Use a portable filename
  such as `my-studio`, without an extension. Tauri adds `.exe` on Windows.

Run `npm --prefix gui run build` for the desktop and `npm --prefix gui run
build:web` for a separate Web distribution. Development builds run the Cargo
target `harness-gui`. Cargo, npm and the application identifier are defined
independently of branding. Installing distinct branded editions side by side
requires separate application identities and data paths.

The built-in Loushang artwork replaces the Tauri starter icons for native
packaging and window defaults. Browser previews use the same artwork as a
favicon. Source assets, regeneration instructions and the future user override
boundary are documented in [branding assets](assets/branding/README.md).
On Linux Wayland, the window uses the stable desktop ID `ai.loushang`. The
Debian package installs `ai.loushang.desktop` and its icon so the desktop can
resolve the Dock icon for both installed and development windows.
System tray and notification behavior are not implemented by this asset change.

## Toolchain

- Node.js 24.x
- npm 11.x
- Rust 1.98.1 with rustfmt and Clippy
- Tauri 2 and React 19, resolved by the committed lock files

Platform system dependencies still follow the Tauri prerequisites. On Windows,
use the MSVC Rust host together with Visual Studio 2022 C++ Build Tools and a
Windows SDK.

## Commands

Node.js includes npm. If the bundled npm is outside the supported major version,
run `npm install --global npm@11`. Run all commands from the repository root:

```text
npm --prefix gui run doctor
npm --prefix gui run bootstrap
npm --prefix gui run dev:web
npm --prefix gui run dev
npm --prefix gui run test
npm --prefix gui run check
npm --prefix gui run build
```

`dev:web` starts the browser shell and real Host adapter. `dev` starts the native Tauri window.
The native desktop tray groups the user name, Show window / Open Web, current
Host connection status, Host management, and Quit. Show window restores and
focuses the existing window. Closing the window hides it to the tray;
minimizing retains normal OS behavior. Quit (including File > Quit / Ctrl+Q)
uses the normal connection cleanup path. On Linux, use the tray menu (the
desktop must provide an AppIndicator-compatible host). If tray initialization
fails, normal window closing remains available. The browser has no system tray.
Host connection colors and service lifecycle are separate: green means
connected, yellow connecting, red disconnected, and grey unknown. A checkmark
identifies the selected Host. For the local Host, Open Web starts or reuses the
loopback listener and opens the actual address after it is ready. This explicit
action works independently of the AppHost auto-start preference. For a remote
Host, Open Web requires a configured URL. Neither action appends credentials.
Menu text follows the interface language.
Manage Hosts opens the saved Host list. Each Host opens a submenu with its
service status and controls. A separator precedes Quit.
Connected Hosts show their name and green dot without redundant status text;
connecting and disconnected states retain their explanatory labels.
See [tray acceptance](tests/playback/tray-acceptance.md) for validation scope.
`test` runs reducer and React playback checks. During rapid B1 development,
`check` runs only TypeScript type checking and these offline tests, without
requiring Rust or building assets. Use `check:full` for Rust/native/toolchain
changes; it retains the toolchain doctor, web build, tests and Rust checks.
Layout playback and native packaging remain on-demand acceptance commands.
`build` creates the native executable with the frontend embedded. On Linux,
run the standalone program using the default Cargo output path:

```sh
npm --prefix gui run build
gui/src-tauri/target/release/loushang-gui
```

Use `build:web` for a separate `gui/dist` to serve in browsers. The Rust
fixture-bridge feature is retained only for protocol tests.

## Controlled live launch

The AppHost/desktop launcher may start the built executable with both native
arguments below. Omitting both opens local Host management in the native app
(browser development uses the real Host adapter). Partial, duplicate or
unknown arguments disable live availability rather than falling back with
ambiguous authority.

```text
gui/src-tauri/target/release/loushang-gui.exe --loushang-app-record-root C:\path\to\admitted\connection --loushang-mux-name GUI-work
```

Linux also supports the same explicit connection arguments:

```sh
gui/src-tauri/target/debug/harness-gui \
  --loushang-app-record-root /absolute/path/to/admitted/connection \
  --loushang-mux-name main
```

When running a debug executable directly, start `npm run dev:desktop` in `gui/`
first. Its configured WebView URL is `http://localhost:1420`. A standalone
packaged build uses the
embedded frontend. With explicit connection arguments, the Host and Mux must
already exist through the managed management entry. Reconnect attaches the
original Mux and reads its existing members.

Without explicit connection arguments, the native window reads `connections.json`
and opens even when the selected endpoint is unavailable. The desktop uses the
shared Rust AppClient for both local and tunneled AppServer connections.
Use `lmux` to start or stop a local managed Host separately. Closing the GUI
releases its client connection and leaves the Host running.

Launching the desktop app again or choosing **Show window** in the tray brings
an existing window forward. **File → New window** opens another window in the same desktop
instance. The main window hides on close when the tray is available. Additional
windows close independently. An explicit Mux launch uses its controller in the
main window. New windows open the regular workspace interface.

### Connect Windows or Linux desktop to a Linux AppHost

Use OpenSSH port forwarding to protect traffic between machines. AppHost opens
its optional app-only listener on `127.0.0.1`. The desktop connects to the
forwarded loopback port and authenticates with a separately issued application
credential. The credential allows Workspace, Session and Execution operations.
Service lifecycle remains under the local `lmux` commands.

On the Linux Host, initialize its Loushang home and provision the credential
while the Host is stopped. The provision command prints the credential path.
The staged Host package provides the same command as
`loushang-host provision-tunnel --port 24419`.

```sh
uv run lmux server provision-tunnel --port 24419
uv run lmux server start
```

Transfer the issued file over a trusted channel to
`$LOUSHANG_HOME/app-tunnels/office/` on the client, keeping the original filename.
On Linux, grant the client user exclusive access with directory mode 0700 and
file mode 0600. On Windows, apply protected owner and LocalSystem full access to
both the directory and the file. For newly created entries, run PowerShell as
the same account that will launch the GUI:

```powershell
$sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$sddl = "O:${sid}D:P(A;;FA;;;${sid})(A;;FA;;;SY)"
$homeDir = if ($env:LOUSHANG_HOME) { $env:LOUSHANG_HOME } else { Join-Path $HOME ".loushang" }
$credentialDir = Join-Path $homeDir "app-tunnels/office"
foreach ($path in @($credentialDir) + @(Get-ChildItem $credentialDir -File | ForEach-Object FullName)) {
    $acl = Get-Acl -LiteralPath $path
    $acl.SetSecurityDescriptorSddlForm($sddl)
    Set-Acl -LiteralPath $path -AclObject $acl
}
```

Save this configuration as `connections.json` in the client's Loushang home.
`webUrl` is optional and controls the tray's Open Web action.

```json
{"version":1,"defaultConnection":"office","servers":[{"id":"office","tunnelPort":24420}]}
```

Keep the forward open while using the GUI. Select the saved connection and use
Workspace paths on the Linux Host.

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:24420:127.0.0.1:24419 linux-user@linux-host
```

To revoke or rotate the credential, stop the Host, remove the provisioned
`app-tunnel` directory, then start the Host with a newly provisioned credential
or with the app-only listener disabled.

Linux record admission uses no-follow directory/file descriptors, current-user
ownership, private 0700/0600 modes, single-link regular files, bounded reads and
identity/version revalidation. Windows retains its existing handle/DACL checks.
The connection selects the validated record's semantic Execution profile,
including `local-detachable-discovery-execution-managed/v2`; capability order,
managed closure prerequisites, authentication digest and exact hello are checked.
The live GUI requires the Execution capability.
Unknown submit receipts are queried without replay only on the same service
instance; a replacement Host is reported as an unknown outcome.

Linux evidence and the remaining graphical acceptance limits are recorded in
[stage 1D delivery](../docs/internals/architecture/appservice/execution-service-delivery.md#managed-gui-adaptation--stage-1d).

The record root and Mux selection are parsed and retained by Rust; the WebView
cannot provide or read them. Native admission still validates the private record
directory and file before authentication. The published payload contains no
attachment ID, controller generation or authentication key. The window opens
on the new conversation page, including when the Mux is empty. Opening that page from the sidebar or from a project keeps the draft
in the GUI. Sending the first message creates the Session. The sidebar shows
it when AppHost accepts the message. In direct native mode, creation without
a source Session uses the authenticated record's admitted `cwd` scope or its
home scope. Existing Mux members remain available in the sidebar.

Live snapshots are
visibly labelled as AppHost-controlled. Send and Interrupt use controller facts
kept only in Rust; fixture playback, Workspace, ChangeSet, Tasks and Subagents
remain unavailable until their own accepted live contracts are implemented. Closing the window cooperatively detaches and joins
the reader without stopping the shared AppHost. Each connection attempt has a
new epoch. A failed transport or invalid round marks live facts
disconnected/resync-required; the native adapter rereads the private record,
authenticates and attaches again, and the WebView resumes only after a complete
fresh snapshot and membership barrier. A submit with an uncertain response is
looked up by its stable submission ID after reconnect and is never replayed
automatically. The draft is cleared only after acceptance is known; commands are
blocked until the resulting authoritative event or snapshot advances the Session.

Windows and POSIX desktops share the native connection, authentication, Session
and reconnect implementation. Only private-file admission is platform-specific,
behind one native record port; POSIX uses rustix and the existing AppServer
owner-only/no-follow rules. Linux has local integration evidence; macOS and
Windows still require native verification of this revision. See
[cross-platform bridge evidence](tests/playback/cross-platform-bridge.md).

For an opt-in desktop acceptance run, first build the release executable and
then launch an isolated real AppHost plus two real mux/session projections:

```text
npm --prefix gui run build
npm --prefix gui run accept:live-native
```

The second command opens a visible HarnessGUI window and keeps the shared
AppHost alive until that window is closed. It also rotates the real local
listener and connection record, and waits for the GUI to reconnect and accept a
fresh authoritative snapshot. Inspect the final connected labels, real Session
projection, Send/Interrupt behavior and normal/maximized layout,
then close the window. The launcher verifies the reconnect, that the GUI
released its mux controller, that the AppHost is still accepting, and that an
independent peer Session is still snapshot-readable. Non-secret lifecycle evidence is written under
`gui/test-results/live-apphost-desktop/`; this opt-in helper is not part of the
rapid GUI gate and does not invoke a model.

To exercise the same isolated AppHost with the saved Coding default model and
its existing credential, run the explicit provider acceptance instead:

```text
npm --prefix gui run accept:live-provider
```

This command resolves the model through the normal layered AI ModelRegistry and
Coding settings; the GUI does not parse `models.json` or receive credentials.
It currently uses no tools, sends one short acceptance prompt, may incur provider
usage, and then leaves the window open for manual conversation. Non-secret
evidence is written under `gui/test-results/live-provider-desktop/`. It is never
part of `check`, CI or another default gate.

The first observed live desktop run is recorded in
[Windows live AppHost acceptance](tests/playback/windows-live-apphost-acceptance.md).
It records the initial projection, ongoing event integration,
disconnect/resynchronization and cooperative desktop-exit lifecycle. The
automated integration check additionally submits through the production desktop
control bridge. Windows display scaling remains outside this slice.

For a standalone desktop executable, use `npm --prefix gui run build`
from the repository root. Do not substitute a plain `cargo build`: that bypasses
the Tauri frontend build and production protocol configuration and can produce a
window that expects a running localhost development server.

## Full product installers

See [Full build and installation instructions](../scripts/build/README.md) for native
build commands, supported targets and the manual Actions workflow.
`scripts/gui/check_deb_package.py` checks a Debian installer. The opt-in
`scripts/gui/check_portable_package.py` still exercises the extracted or installed
Linux payload's Web and AppHost lifecycle.

## Browser layout playback

For the optional Python → Rust → TypeScript C1 execution contract slices,
see [contract probe](contracts/README.md) and run `npm --prefix gui run check:contract`.
It is separate from default checks and does not connect the GUI to AppHost.

From the repository root:

```text
npm --prefix gui run test:layout:install
npm --prefix gui run test:layout
npm --prefix gui exec -- playwright show-report gui/playwright-report
```

The layout suite starts its own loopback-only Vite server on port 1421 and
refuses to reuse an existing server. It runs headless Chromium against offline
fixtures, with remote requests blocked. Nine scenarios cover 700–1730 CSS-pixel
widths, a dragged 420 px sidebar, a hidden sidebar, and device pixel ratios 1.25
and 1.5. Every scenario exercises environment, closed, work-panel and restored
environment states. Assertions use real element bounds and action hit-testing;
screenshots are evidence, not a pixel-difference baseline.

The HTML report is in `gui/playwright-report/index.html`; screenshots, measured
bounds and failure traces are in `gui/test-results/layout`. Generated evidence is
ignored by Git; keep or share them when doing layout acceptance. Run this
suite separately from `check` (which does not install a browser). Pixel density
is not Windows OS scaling; native titlebar/drag/resize acceptance remains manual.

## B1 acceptance status

Environment summaries reserve a 330 px right column; work panels reserve 380 px.
Closing both returns the reading column to the full Session area. The transcript,
playback controls and composer share measured gutters, including the native
scrollbar width. If the remaining width after the sidebar cannot provide a 360 px
conversation beside the right column, the right content moves below the
conversation instead of overlaying it. This responsive policy is a HarnessGUI
decision, not a claim about Codex's internal layout implementation.

The desktop frame uses one custom title/menu row with native minimize,
maximize/restore and close commands, plus a Tauri drag region. Native decorations
are disabled. Web access omits the entire desktop title/menu row and uses the
full viewport height. The sidebar toggle lives in the sidebar brand row; when
collapsed, a 48 px rail keeps the reopen button at the top and the fixture user
avatar at the bottom. Ctrl+B
also toggles it. Back/forward in the desktop row navigate this instance's
Session selection history, retaining per-Session drafts and view state. A new
selection after going back drops the forward history; missing Sessions are
skipped and changing the client/service context resets the history.

Desktop File/Edit/View/Help menus provide new windows, capability-gated new Sessions,
composer focus, window close, copy selection/select all, sidebar/environment
visibility, keyboard help and an About dialog. Clipboard failures are reported
without changing the selected text. Menu buttons support keyboard navigation,
Escape and outside-click dismissal. File/Edit/View/Help entries are grouped
with separators, shortcut hints and aligned checkmarks. Unimplemented actions
(including project/folder opening, settings, edit history,
terminal, tabs, zoom and external help) stay visibly disabled. Existing new
Session, close/quit, work-panel toggle and history actions also support their
advertised desktop shortcuts; shortcuts are not installed in the web shell.
Native dragging, maximize and close use
the existing Tauri window permissions. Web users keep browser-provided editing
and window controls and the in-page Session/sidebar/panel controls.
The sidebar separator supports pointer dragging,
Left/Right arrow adjustment (200–420 px) and double-click reset to 280 px.
Collapsed sidebars retain their width within the current GUI instance.
The environment summary is a separate floating surface with links to Changes
and Subagents. The Session header spans both the conversation and right-panel
columns, so opening a panel or collapsing the sidebar does not pull its controls
away from the window's right edge. Only the body reserves right-panel width;
narrow layouts stack that panel below the conversation. The right panel hosts
Tasks/Subagents/Review. When the Session supports interactive Goals, the
composer's Goal button opens the Goal controls in Tasks. The bottom-panel button
is disabled. Native drag, resize, maximize/restore, keyboard focus and scaled
layout still require Windows acceptance.

This slice is not yet fully accepted. Automated coverage includes Workspace and
draft isolation, Task/Activity progression, Task/AgentRun navigation, Quick Look
and Review, and prompt submission, streaming, interruption and a subsequent Run.
Disconnected or resync-required projections reject incremental events until a
fresh snapshot is installed; Send, Interrupt and fixture playback are disabled
while drafts remain editable. A `Resynchronize fixture` control appears on
disconnect, an event gap or snapshot failure, including initial-load failure.
The same fail-closed reducer behavior is now connected to the live adapter. The
fixture keeps an explicit manual recovery control; the native live path requests
a new connection epoch and authoritative snapshot automatically.

Accepted live snapshots now project transcript records, bounded assistant draft,
Session running/failed/interrupted status and the current execution identity,
revision, source observation, interrupt flag and truncation state. Execution
details are expandable in the central transcript. A final authoritative snapshot
replaces the draft rather than appending a duplicate message. Snapshot advances
for an inactive Session set its unread marker; selecting that Session clears it.
Disconnected and resync-required Sessions retain the last evidence but display it
as stale and stop the running animation. `ExecutionProjection` is deliberately
separate from `RunProjection`: the current execution contract does not contain
Task, Activity or AgentRun facts, so their live capabilities remain unavailable
instead of being inferred from transcript text.

Dock tab, open/closed state, Task selection, AgentRun selection and transcript
scroll offset are retained
per Session context during navigation and same-context snapshot replacement.
Selecting a Session created from a draft keeps the Work Dock closed so the new
conversation is not narrowed by the panel the user did not open. Changing
application identity resets these view preferences. Incoming Task
progress no longer replaces the Task the user is inspecting. Workspace, Task,
AgentRun and ChangeSet views downgrade when their fixture capability is missing,
unavailable or uses an unsupported version, including after snapshot replacement.
These exact fixture versions are not a production capability negotiation scheme.

Mock AppClient snapshots now contain the latest replayed cursor, messages and Run
projections, including when no UI is subscribed. Snapshot and event consumers
receive isolated copies. Tests cover recovery after a deliberately missed event,
then continued playback without a cursor gap. The scroll tests verify DOM offset
restoration, not native layout, text-anchor stability after resizing, or automatic
follow-to-bottom behavior.

During initial loading and recovery, incoming events are buffered (up to 2048).
After snapshot installation, the cursor checks discard covered events and apply
new contiguous events; remaining gaps keep the UI frozen. A buffer overflow or
snapshot failure requires retry. Duplicate refresh requests are suppressed and
late snapshots from a replaced/unmounted client are ignored. Playback tests
cover snapshots both including and preceding buffered events, failed-load retry,
recovery with draft preservation and late results from an old client.

Remaining acceptance work:

- Verify the native layout at normal/maximized sizes and Windows 125%/150%
  scaling, including composer visibility with the Work Dock open.
- Run the lightweight GUI workflow remotely after opening a PR.

`gui/**` and `scripts/gui/**` now select the dedicated `gui` check, alongside
documentation checks. Ordinary README changes remain documentation-only. The
local gate and the Ubuntu GUI workflow invoke `npm --prefix gui run check` only.
They do not install browsers, run Rust checks or build a native executable.
GUI-only workflow edits select GUI plus CI routing/syntax checks, not TUI or
Harness checks. Changes to shared gate infrastructure still intentionally
select all checks; adding GUI files to a mixed change never suppresses checks
for its other owners.

Do not treat passing DOM playback tests as native visual acceptance or as C1/B2
real-service validation.

## Interface languages

The GUI ships `en-US` and `zh-CN` resources locally. Open the account menu at the
bottom of the sidebar and choose **Settings → General → Interface language**.
The desktop File menu and Ctrl+, also open Settings. The selector supports
Follow system, 简体中文 and English. `loushang.gui.language` stores only
that device-local preference; existing workspaces, session content and settings
are not migrated. Native startup reads the OS locale through the official Tauri
OS plugin with only `os:allow-locale`; web preview uses `navigator.languages`.
System preference is resolved at startup and when selected, not continuously.
Explicit English variants map to en-US; simplified Chinese variants map to
zh-CN; explicit Traditional Chinese is not silently mapped to Simplified.
Unknown locales fall back to English. UI language does not set AI reply language.

Use `useTranslation` with semantic string keys. JSON files under `src/i18n/locales`
are the source of truth, organized into shell/session/workspace/panels/common.
Use complete messages and named interpolation values; plural messages use
`count`. Do not translate user content, model output, paths, identifiers or raw
diagnostic details. Keep product error headings and instructions translatable.
Save UI notice keys and necessary parameters, not already translated strings.
Do not add translation dependencies to connection or submission effects.

```text
npm run i18n:extract
npm run i18n:types
npm run i18n:status
npm run check:i18n
npm run test:coverage
```

Review extraction changes before accepting them. `i18n:types` uses the official
CLI to generate literal resource types; `src/i18n/types.d.ts` adds strict key
checking. String-key API is the project convention. Type tests prove invalid
keys and incorrect interpolation names fail. With the installed versions,
omitting the options argument entirely is not reliably rejected by TypeScript;
the CLI call-site checker also has a custom-namespace limitation. The small
`check-resources.mjs` supplement checks literal calls with omitted options,
including plural bases, and rejects blank/missing translations and missing
locale-specific plural forms. Official CLI lint checks placeholder consistency.
It is not a general dynamic-expression analyzer; use explicit typed mappings.

Do not consider English fallback proof of translation completeness. Review
source wording changes and corresponding translations together in Git Diff.
Brand names, language autonyms and fixture account names have narrowly scoped
lint exceptions. New required PR checks are not added by these local commands.
`check:i18n` remains an explicit local validation command.

Terminology: Session = 会话; Workspace = 工作区; Task = 任务;
Run = 运行; Agent = 智能体; Subagent = 子智能体; Review = 审阅.
The current File/Edit/View/Help row is React-rendered, not a Rust native menu.
The native tray receives a presentation projection using the same translation
resources. Rust uses temporary bilingual startup labels until that projection
arrives; it does not maintain a duplicate translation dictionary.

See [i18n delivery evidence](tests/playback/i18n-acceptance.md) for the observed
validation scope and native limitations.

### Rust Web listener development

`gui/web` is a headless GUI Rust crate, independent of the Tauri window loop.
`loushang-web --ensure` starts or reuses the loopback Web listener.
`LOUSHANG_GUI_WEB` can select a binary for browser development. The default
listener is port 1422. Set the AppServer record directory as shown above.

Run `cargo test --locked --manifest-path gui/web/Cargo.toml` for listener tests.
The standalone GUI package includes `bin/loushang-web` and `web/` assets. Invoke
`loushang-gui web` to run them. The Host is packaged separately. After staging
both programs, verify their independent startup and connection with
`uv run python scripts/gui/check_split_linux_programs.py /path/to/host /path/to/gui`.

### macOS installed acceptance

See [macOS installed acceptance](../scripts/gui/macos-package.md) for the packaged
command entry points and the opt-in native acceptance script.

## Pair desktop and terminal activity on Linux

In the main desktop window choose **Settings → Host → Pair activity**.
The panel stays open when you return to your conversation.

- To watch a terminal, select **Watch another client** and enter
  `/activity share CODE` in the running lmux.
- To share the current local workspace, use `/activity watch` in lmux or
  run `lmux observe` separately. Paste the displayed code into the desktop
  panel and choose **Share this workspace**.

Use only trusted windows in the same local account. Copy the code directly
within two minutes. It names a temporary endpoint and is not a password.
Only session order and activity changes are visible. A change is no proof
of success or failure. All actions and approvals stay in the original client.
Stop or close the panel to end pairing. Reconnects require a new pairing.
Tunnels, browser clients and special direct-launch mode are outside this scope.

### Use service activity

Start the controller with `lmux new -s dev --service-activity` or
`lmux attach -t dev --service-activity`. To share from the desktop set
`LOUSHANG_SERVICE_ACTIVITY=1` for that desktop process at launch.
An existing controller can still receive or use direct pairing.

1. Choose **Watch service activity**, enter `/activity service watch` or run
   `lmux observe --service-activity` in a separate terminal.
2. Within two minutes paste the full `S1-` code into the sharing desktop
   or enter `/activity service share CODE` in the controlling terminal.
3. Check the other process ID and scope. Confirm as the receiver first,
   then as the sender, within 55 seconds. In a terminal use
   `/activity confirm` when prompted.

Only service-side session counts and changes are visible, for up to 30 minutes.
Each client can run up to eight operations, including at most one receiver.
Use `/activity` to find IDs, `/activity stop 2` to stop one or `/activity stop`
to stop all. Desktop links have individual stop buttons. A disconnect leaves
the stop unconfirmed until the service cleans up the grant.

Run the panel checks explicitly with
`npm exec -- vitest run --config vitest.observation.config.ts`.
For the Linux interoperability probes, build the actual desktop client
library from this directory and link the standalone programs against it.

```sh
cargo build --locked --manifest-path app-client/Cargo.toml --features frontend
lib=${CARGO_TARGET_DIR:-app-client/target}/debug
for name in observation_pipe observation_view; do
  rustc --edition 2021 tests/$name.rs -L dependency="$lib/deps" \
    --extern loushang_app_client="$lib/libloushang_app_client.rlib" -o "$lib/$name"
done
```

Set `LOUSHANG_OBSERVER_PROBE` and `LOUSHANG_VIEW_PROBE` to the absolute
program paths, respectively, when running the opt-in Python probes in
`tests/coding/probe_gui_observation.py` and `tests/coding/probe_activity_view.py`.

## Foreground Web activity on Linux

Run `loushang-web --service-activity` from a private interactive terminal
on the same machine as the trusted desktop or terminal client. During
development add `--dist /absolute/path/to/gui/dist` for a trusted local build.
Open the displayed loopback URL and enter the one-use code within two minutes.
The original Web listener and its settings are independent of this session.

Choose **Settings → Host → Pair activity** to watch without a workspace.
To share, open an existing conversation first. Use the service activity steps
above. The Web process selects the service profile automatically. Check the
other process ID in both windows before confirming. The service controls the
read-only grant and the original client retains all decisions.

Each foreground process admits one document. Opening another authenticated tab
requires another launch. Close the tab or select **Sign out of this tab** to
finish. Refreshing ends the session. A closed page may lose its final message.
Activity heartbeat expires in six seconds, the local control view in eight,
and the listener closes after five minutes without admitted requests or
eight hours total. Do not expose this loopback listener through a proxy.

For explicit local testing only, build `web/Cargo.toml` and the frontend,
set `LOUSHANG_WEB_BIN` to that binary, then run
`node tests/web_activity.probe.mjs` with Playwright Chromium installed.
The standalone probe uses a fresh foreground process. Its watch and share
modes are driven by the managed terminal interoperability probe.

### Transfer an existing local session

Enable the local service profile on both sides. Use the foreground Web process
above or launch the Linux desktop with `LOUSHANG_SERVICE_ACTIVITY=1`. Select
**Settings → Host → Pair activity → Give control** and copy the two-minute
transfer code to the receiving panel. The recipient chooses **Receive control**.
Check the Mux name and both process IDs, then accept on the recipient and
confirm on the sender within 55 seconds. See the
[terminal procedure](../docs/en/user-guide/lmux.md) for command-line peers.

After confirmation the original view stops accepting input and approvals.
Only existing sessions are available on the new temporary view. The view
expires when unused and is never persisted as a workspace. Check the receiving
client before any recovery. A missing confirmation does not imply that
a transfer failed. Restart and explicitly reconnect or accept a new transfer.
Normal Web, tunnels and read-only observers cannot perform the transfer.
