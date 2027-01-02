# Linux lmux preview

English | [中文](../../zh-CN/user-guide/lmux.md)

`lmux` is a preview entrypoint for the limited Linux local managed profile
(M0--M4 completed formal acceptance on 2026-09-22 within that scope; see
[lmux M0 contract §97](../../internals/architecture/apphost/lmux-contract-m0.md)).
Check `lmux --help` against your installed version; older installations may not
provide the commands below. Automatic background services currently target
Linux only; native systemd/linger service control, direct GUI selection of arbitrary named Muxes, and
cross-machine access are not included. Performance gates check the accepted
25% stability / 30% regression thresholds and do not claim a performance
improvement; full Harnesstui parity and broader deployment profiles remain
future work.

## Create and reconnect

Run `lmux new -s dev` in your workspace. It starts or reuses the service and
opens an empty Mux. **Type `hi` and press Enter** to create the first standard
Session and send the message in the registered workspace. With `--workspace`,
that directory is used. This also works when bare `lmux` creates `main`.
Opening the terminal or reading help does not call a model.

You can start with `/new cwd Work` to choose a title, `/resume` to select a
saved Session, or `/help` for available operations. Use `lmux new -s dev --empty`
to require explicit Session creation. When reconnecting to an empty Mux, use
`/new cwd` or `/resume`. Reconnecting from another directory never implicitly
opens a Session there.

Wait for the first Tab. If the outcome is uncertain, use `/refresh` or reconnect
and check the Session history before resending. There is no automatic replay.

Use `/new-with cwd coding-architecture Work` to select a set for a new
Session. The scope can also be `user_home`. The original `/new` keeps its
title syntax and standard default. In the GUI choose **Product composition**
on the draft before sending the first message.

| Set | Requested contributions |
| --- | --- |
| `coding-minimal` | No Coding Base, LSP or Arch |
| `coding-standard` | Coding Base and optional LSP |
| `coding-architecture` | Standard plus optional Arch |

Selection does not install, enable or start a plugin. Workspace settings,
policy and approvals still control actual tools. To change a set, start a
new Session. If the recorded set is retired or its definition changes,
history remains available for viewing. Upgrade older services before using
explicit selection. After rollback, only view nonstandard histories because
old planners may continue them as standard. The Embedded CLI keeps
`--composition-set` and its existing settings inference.

`/detach` leaves the client without stopping the service. After reconnecting
over SSH to the same machine, run `lmux attach -t dev` from any directory.
Names are global within the machine/user namespace; no `server:mux` prefix
is needed. Multiple Muxes in one workspace share a service, and a Mux may
contain multiple Session Tabs. Another controller is not displaced; attach
may report busy until the previous connection releases its authority.

Select the original Session tab after attaching. If you join a running turn,
the snapshot may omit earlier streamed output. The notice clears when the
turn ends. When `snapshot_required` appears, Enter cannot send a new prompt.
Use F1 to copy any submission ID, then Esc to return to the editor.
Press **F5** to refresh while keeping the draft for the same window and Session.
You can also type `/refresh` in an empty editor. Neither action resends a prompt.
Check history and actual effects before deciding whether to send again.

If the terminal shows `/command-result <submission ID>`, copy it before
leaving. Run it in the same Session and service instance to check progress
and retrieve any available command result. For a prompt with a stable ID,
F1 also shows the ID until the next prompt, refresh or exit. Ordinary
prompts may have no ID. Check history and actual effects before retrying,
as a missing result does not rule out execution. With no ID, the command
only recalls the last tree navigation remembered in this terminal.
Explicit navigation recovery can open an existing copy.

Attach never restarts an offline service implicitly; use `lmux start -t dev`.
A new instance is allowed only after the previous instance is proven cleanly
stopped. Crashes or insufficient cleanup evidence are refused; start does not
bypass those checks.
Accepted work belongs to the background service rather than the SSH terminal.
This is not protection against reboot, crashes, or host policies that terminate
user processes. An admitted restart restores durable Mux/Session state, not running work or
requests whose replies were lost.

Bare `lmux` creates `main` in cwd when no Mux name reservation exists;
untargeted `lmux attach` reports not_found in that case. When the entire namespace
has exactly one Mux reservation, and it belongs to Coding and is recorded as
committed with neither a stop request nor a clean stop, both commands directly
attempt an authenticated connection. For multiple candidates, a bounded,
read-only probe authenticates each eligible service and reads exact Mux IDs;
it never attaches or requests control. A sole confirmed Mux is selected only
when no candidate is unknown and the candidate set remains unchanged.
Otherwise, the selector shows the frozen observations: `n` advances a page,
`r` returns to the first page, and `f` explicitly refreshes and probes again.
Paging performs no new probe. Probe connections close before final attachment,
which authenticates again against the selected instance and Mux ID.
Recorded state does not prove availability:
a failed connection does not restart the service or choose another target.
Pending reservations are not treated as an empty list.
Terminal commands require TTY stdin and stdout; piped prompts are
not supported.

### Recover an interrupted creation

Before reserving a name, the terminal displays a read-only status command
with the original `serviceId` and `operationId`. Use `lmux new -s dev --json`
or `lmux --json` for the original JSON plan. The default also prints
`planned_creation` on reportable creation failures. A plan does not prove
success. Check the original IDs against `creationOperationId` in `lmux ls`
since names can be reused.

```bash
lmux create-status --server SERVICE_ID --operation OPERATION_ID
lmux create --server SERVICE_ID --operation OPERATION_ID --continue --yes
```

Replace both IDs with the original values; service aliases are not accepted.
`create-status`, and `create` without `--continue`, only read recorded facts:
they do not connect, start, issue permission, or resend creation. `unknown`
(exit 1) does not mean the original request had no effect. `created` is a
historical receipt, not proof that the Mux is still open or online.

Explicit `--continue` confirms the original name/workspace/operation and may
start or reuse that same service, then sends at most one idempotent create RPC.
It does not allocate a replacement operation, delete a reservation, or attach
automatically. Non-TTY continuation requires `--yes`. A known receipt needs no
RPC; otherwise, after successful continuation use `lmux attach -t NAME`.
The existing clean-stop and recovery checks still apply. A prior-instance
permission without sufficient durable creation history is refused, not guessed
safe to replay. Closed/released operations cannot reclaim a reused name.
Repeating `new -s NAME` remains a conflict, not a recovery action.

## Tool progress, approvals and questions

The terminal shows brief notices when a tool request starts, returns a result,
reports an error or is superseded. After 16 notices in a turn, further notices
are omitted. They are not replayed on reconnect. Check files and command
results to verify the actual effects.

- **Approval.** Press `F2` or enter `/question`. Use `PageDown` to review the
  full request, press `Esc` and enter `/approve`. Use `/deny` to decline.
  Review queued requests individually in arrival order. If the request
  changes while you type, clear the command and check the current request.
- **User question.** Once idle, enter `/choice` or press `Ctrl+B` followed by
  `q`. Read the options and press `Esc`. Reply in your own words in the
  composer. Viewing options never sends a message or approves a tool.
- **Interrupt.** Use `/interrupt` or `Ctrl+C` and wait for the selected
  Session to report the outcome. If out of sync, use `F5` or `/refresh`
  and check history before resending.

## Work with a Goal in the current session

Select a session in managed Coding lmux, or use `/new cwd` in an empty window. Press Esc after reading each result.

```text
/goal status
/goal create Read pyproject.toml and summarize the command entry points
/goal step
/goal status
```

- Creation and execution are separate. An explicit create can prepare a cold session showing `not_ready`. Check the Goal ID if one already exists. Use `/goal run` for continuous work. The service decides when `/goal pause`, `/goal resume` and `/goal cancel` are available.
- Check progress on demand. A receipt can precede completion. Save the command ID and use `/goal status <command-id>` in the same session after reconnecting. Only the latest command can be matched. Avoid resending uncertain work. Creation has no command ID, so check the current Goal first. Use `/goal recovery` for read-only history where available.
- When review is available, read all pages of `/goal review`. Press Esc and use `/goal accept <code>` or `/goal reject <code> <reason>`. Read the review again after switching windows, reconnecting or another Goal action. A truncated file list blocks acceptance.
- This entry handles interactive Goals. Older services or product policies may leave it unavailable. Commands stay out of model prompts.

## Pair with the desktop

On Linux, use the same trusted local account. Open **Settings → Host →
Pair activity** in the main desktop window. The panel stays open while
you work. Pick one direction.

| Who controls the workspace | What to do |
| --- | --- |
| lmux | Choose **Watch another client** in the desktop. In the attached terminal enter `/activity share CODE`. |
| Desktop | In an attached terminal enter `/activity watch`, or run `lmux observe` in a separate terminal. Enter that code in the desktop panel and choose **Share this workspace**. |

Copy the whole code from the intended window within two minutes. Use only
a trusted local client. The code identifies a temporary endpoint and is not a
password. Never send it as a chat message. Each side can participate in one
pair at a time. In lmux, `/activity` shows the current status or waiting code.
Use `/activity stop`, Ctrl+C in standalone observe, or stop or close the panel
to end sharing. A controller refresh, membership change, workspace switch or
disconnect can also end it. To resume, generate a new code.

Only session positions and activity changes are shared. These do not indicate
success or failure. Text, workspace names, input and approvals stay with
the controller. Ordinary local desktop workspaces are supported. Browser,
tunnel and special direct-launch connections are outside this preview.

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

### Transfer control on one Linux host

A transfer gives the other process access to the current Mux, session contents, input and new approvals. Use read-only observation for activity alone. Both clients must independently connect to the same application instance.

1. Enable the service profile above. Open an existing session and use `/activity handoff` or **Give control** in the Host pairing panel. For Web use `loushang-web --service-activity` and enter the private terminal's one-use login code in one tab.
2. Find the exact 64-character service ID using `lmux status`. In a separate terminal run `lmux receive --server SERVICE_ID` and enter the `T1-` code when prompted. Alternatively, enter it in an opted-in desktop or foreground Web panel and choose **Receive control**. Copy the code from the trusted window within two minutes. Keep it out of chat, command arguments and logs.
3. Check the Mux and peer PID on both sides. The recipient confirms first with **Accept control** or `yes`. The sender then uses **Confirm transfer** or `/activity confirm`. Both decisions share 55 seconds. Cancel before final confirmation.
4. The old controller and its observers lose access. Undecided questions are denied. Pending or uncertain approvals block the transfer. Accepted work continues without replay. The terminal needs an existing session scope. No default member is created.

After an uncertain result, verify the receiving client and service state before reconnecting. Avoid resubmitting input or approvals. A failed switch can leave the Mux without a controller until cleanup. Reattach explicitly from a fresh authorized connection. Desktop and foreground Web retain up to 16 protected destinations per backend. At capacity a new transfer is refused. Restart and explicitly select a workspace or accept a fresh transfer to regain access.

## Start ahead of time and inspect

```bash
lmux server start --name build --workspace /absolute/path/to/project
lmux status
lmux status --server build
lmux logs --server build --limit 20
```

Replace the example path with an existing workspace. Server start is scriptable
and creates neither a Mux nor a Session. The optional alias is separate from
Mux names. Repeating the same alias/workspace reuses the service; a different
workspace or a second alias for the same service conflicts rather than rebinds.
Successful startup returns exact service and instance IDs.

For an explicit, time-limited diagnostic request, use
`lmux server start --trace-for 60` (1–3600 seconds). The duration starts when
the command is prepared, not when startup finishes. Only a newly started
instance can apply this request; reusing a service never renews or replaces its
trace. Trace contains bounded timing aggregates and fixed problem codes, not
prompts, replies, tool bodies, or credentials.

The JSON result separates `service_ready` from `trace.status`: `applied` records
historical configuration, not a guarantee of future writes; `expired` means
that configuration's deadline has passed; `not_applied_reused_instance` means
this request did not configure the reused instance; `not_confirmed` means no
matching fact was confirmed within the startup budget.
`observation_failed` reports a separate safe `errorCode` if observation fails;
the already authenticated service/instance result is preserved. `deadlineMs`
uses this machine's monotonic clock, not Unix time. With a trace request,
only `applied` returns exit code 0; other trace outcomes return 1 even if the
service is ready. Trace failure does not stop a ready service.

`lmux ls` lists Mux reservations. Untargeted `status` also includes services
without Muxes. Status is explicitly `recorded_only` / `not_probed`, not a live
health check. Logs are bounded lifecycle tails, not complete history or
conversation content. Diagnostics never start a service.

## Detach, close, or stop

- `/detach`: leave this client; retain the service and sessions.
- `lmux close -t dev`: confirm closure of one Mux and its active members;
  persistent Session history is retained.
- `lmux stop --server build`: confirm stopping the service and affecting all
  Muxes it hosts. Exact service IDs are also accepted.
- `lmux stop --all`: confirm a frozen target set in this namespace, not all
  Loushang processes on the machine.

Noninteractive close/stop requires `--yes`; it does not force-kill or bypass
cleanup. Stop without a target does not guess from cwd. Preserve the operation
ID and follow-up command printed for incomplete closes. Historical close
reconciliation still requires an exact service ID, not an alias.

## Storage and preview upgrades

Management state and bounded lifecycle logs default to
`~/.loushang/lmux/machines/<machine>/`, partitioned by service ID. Targeted
status reports paths. Credentials and runtime control use a separate private
platform runtime namespace; `LOUSHANG_RUNTIME_DIR` overrides that root.
Do not treat live runtime control as disposable cache.
Durable admission witnesses also live under `$LOUSHANG_HOME/state/managed-deployments/`
(defaulting beneath `~/.loushang/state/`); they retain deployment identity and initialization records
and are not disposable cache either.

Instance scratch defaults to the service's `tmp/<instance-id>` directory,
with an explicit `LOUSHANG_TMPDIR` taking precedence. This does not yet impose
a disk quota on all tool output. Sessions retain their existing policy,
defaulting to `$LOUSHANG_HOME/data/sessions`; cwd and user_home are discovery
scopes, not separate default write stores.

`LOUSHANG_HOME` defaults to `~/.loushang`. Reconnect using the same user,
machine, and root overrides. Switching roots is not a way to bypass cleanup
or restart an uncertain old instance.

The current development Registry format is **14**. Older preview formats
are rejected without automatic migration. Do not delete state, locks, or
runtime records, or edit version numbers to bypass this refusal. Retain the
old state, use a matching old version to manage its service, and wait for an
explicit upgrade procedure. The legacy `loushang-mux` explicit-argument entry
remains separate and is not automatically imported or adopted.

See the [lmux contract record](../../internals/architecture/apphost/lmux-contract-m0.md)
for development and acceptance status.

## Manage the default local AppHost

On Linux, the development checkout, portable bundle and DEB/RPM packages all
use the same managed AppHost. Run these commands as the user who owns the
workspace. In a development checkout, prefix the commands with `uv run`.

```sh
loushang-mux service start
loushang-mux service status --json
loushang-mux service logs
loushang-mux service restart --instance INSTANCE_ID
loushang-mux service stop
```

Start reuses a running instance. Status queries the target without starting
it. GUI, Web and Hosted TUI connect to that instance. Closing a client leaves it
running. Linux logs show the managed lifecycle event tail. The previous package
unit's automatic restart and journal stream are retired.

Before upgrading an older DEB/RPM package, each user running its default AppHost
should run `systemctl --user disable --now loushang-host.service` while the old
package is still installed. Confirm the unit is inactive before replacing the
package. After upgrading, reload the user manager with
`systemctl --user daemon-reload`, then use the commands above with the same
`LOUSHANG_HOME`. Keep all existing persistent Loushang directories. The package
manager refuses to replace or remove files while an installed program is running.

A user-operated external unit can still run the separate foreground `serve`
entry point. Connect to its explicit record directory. See the
[optional external unit example](systemd-host-unit.md).
