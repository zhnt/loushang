//! Tauri handoff for reconnecting snapshots, validated event rounds and bounded control.
use crate::connection_lifecycle::{ConnectionLifecycle, ExitAction};
use loushang_app_client::{
    definitive_create_rejection, AppClient, ConnectionOptions, ControlCommand, ControlResult,
    CreateSessionResult, InteractionOutcome, InteractiveGoalAction, InteractiveGoalCommand,
    InteractiveGoalReviewDecision, InteractiveGoalReviewSubmission, LiveEventRound,
    LiveInitialSnapshot, ModelControlResult, SessionOperationInput,
};
use serde::{Deserialize, Serialize};
use std::ffi::OsString;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{mpsc, Arc, RwLock};
use std::time::Duration;
use tauri::{Emitter, Manager};

const INITIAL_EVENT: &str = "gui://live-initial-snapshot";
const ROUND_EVENT: &str = "gui://live-event-round";
const STATE_EVENT: &str = "gui://live-connection-state";
const FAILURE_EVENT: &str = "gui://live-connection-failed";

#[derive(Clone)]
struct LiveLaunch {
    record_root: PathBuf,
    mux_name: String,
}

pub(crate) struct LiveLaunchState {
    launch: Result<Option<LiveLaunch>, ()>,
    resync: Arc<AtomicU64>,
    control: Arc<RwLock<Option<LiveControl>>>,
}

#[derive(Clone)]
struct LiveControl {
    service_instance_id: String,
    connection_epoch: u64,
    sender: mpsc::Sender<ControlCommand>,
}

impl LiveLaunchState {
    pub(crate) fn from_process() -> Self {
        Self {
            launch: parse_launch(std::env::args_os().skip(1)),
            resync: Arc::new(AtomicU64::new(0)),
            control: Arc::new(RwLock::new(None)),
        }
    }
}

#[derive(Clone, Serialize)]
#[serde(rename_all = "camelCase")]
struct ConnectionState {
    state: &'static str,
    connection_epoch: String,
    reason: Option<&'static str>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveSubmitInput {
    session_id: String,
    submission_id: String,
    text: String,
    #[serde(default)]
    resource_refs: Vec<serde_json::Value>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveGoalStartInput {
    session_id: String,
    submission_id: String,
    service_instance_id: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveInterruptInput {
    session_id: String,
    execution_id: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveGoalProgressInput {
    session_id: String,
    execution_id: String,
    service_instance_id: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveInteractiveGoalInput {
    session_id: String,
    service_instance_id: String,
    connection_epoch: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveCreateInteractiveGoalInput {
    session_id: String,
    service_instance_id: String,
    connection_epoch: String,
    goal_target: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveControlInteractiveGoalInput {
    session_id: String,
    service_instance_id: String,
    connection_epoch: String,
    goal_id: String,
    command_id: String,
    action: InteractiveGoalAction,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveInteractiveGoalReviewInput {
    session_id: String,
    service_instance_id: String,
    connection_epoch: String,
    goal_id: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveInteractiveGoalReviewSubmissionInput {
    session_id: String,
    service_instance_id: String,
    connection_epoch: String,
    goal_id: String,
    review_token: String,
    command_id: String,
    decision: InteractiveGoalReviewDecision,
    reason: Option<String>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveModelsInput {
    session_id: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveSelectModelInput {
    session_id: String,
    model_id: String,
    thinking_level: Option<String>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveCreateSessionInput {
    continuity_id: Option<String>,
    source_session_id: Option<String>,
    title: String,
}

#[derive(Serialize)]
#[serde(untagged, rename_all_fields = "camelCase")]
pub(crate) enum LiveCreateSessionReceipt {
    Created { session_id: String },
    Rejected { rejected: bool },
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub(crate) struct LiveControlReceipt {
    accepted: bool,
    reason: Option<String>,
    execution_id: Option<String>,
}

enum Publication {
    Initial(LiveInitialSnapshot),
    Round(LiveEventRound),
    State(ConnectionState),
}

#[tauri::command]
pub(crate) fn live_connection_available(window: tauri::WebviewWindow) -> bool {
    // The explicit Mux launch owns a single controller. Other windows use the
    // normal workspace gateway instead of attaching the same Mux again.
    window.label() == crate::windows::MAIN
        && matches!(&window.state::<LiveLaunchState>().launch, Ok(Some(_)))
}

fn parse_launch(arguments: impl IntoIterator<Item = OsString>) -> Result<Option<LiveLaunch>, ()> {
    let mut arguments = arguments.into_iter();
    let mut record_root = None;
    let mut mux_name = None;
    while let Some(flag) = arguments.next() {
        let value = arguments.next().ok_or(())?;
        match flag.to_str().ok_or(())? {
            "--loushang-app-record-root" if record_root.is_none() => {
                record_root = Some(PathBuf::from(value));
            }
            "--loushang-mux-name" if mux_name.is_none() => {
                let value = value.into_string().map_err(|_| ())?;
                if value.trim().is_empty() || value.chars().count() > 256 {
                    return Err(());
                }
                mux_name = Some(value);
            }
            _ => return Err(()),
        }
    }
    match (record_root, mux_name) {
        (None, None) => Ok(None),
        (Some(record_root), Some(mux_name)) => Ok(Some(LiveLaunch {
            record_root,
            mux_name,
        })),
        _ => Err(()),
    }
}

#[tauri::command]
pub(crate) fn start_live_connection(app: tauri::AppHandle) -> Result<(), String> {
    let state = app.state::<LiveLaunchState>();
    let Ok(Some(launch)) = state.launch.clone() else {
        return Err("live AppHost launch configuration is unavailable".to_owned());
    };
    let resync = state.resync.clone();
    let control = state.control.clone();
    let owner = app.state::<Arc<ConnectionLifecycle>>().inner().clone();
    let (publish, receive) = mpsc::channel::<Publication>();
    owner
        .start(move |stop| {
            let client = AppClient::default();
            let mut epoch = 0_u64;
            let mut backoff = Duration::from_millis(250);
            while !stop.requested()? {
                epoch = epoch.checked_add(1).ok_or(())?;
                let token = resync.load(Ordering::Acquire);
                let (control_sender, control_receiver) = mpsc::channel();
                *control.write().map_err(|_| ())? = None;
                publish
                    .send(Publication::State(ConnectionState {
                        state: "connecting",
                        reason: None,
                        connection_epoch: epoch.to_string(),
                    }))
                    .map_err(|_| ())?;
                let mut installed = false;
                let outcome = client.run_stream(
                    ConnectionOptions {
                        prepare_default_session: false,
                        workspace_scope: None,
                        target: loushang_app_client::AppTarget::Local(&launch.record_root),
                        timeout: Duration::from_secs(5),
                        cancel: None,
                        attach: true,
                        mux_name: &launch.mux_name,
                        stop: Some(stop.clone()),
                        control_commands: Some(&control_receiver),
                    },
                    epoch,
                    &mut |snapshot| {
                        installed = true;
                        publish.send(Publication::Initial(snapshot)).map_err(|_| ())
                    },
                    &mut |round| publish.send(Publication::Round(round)).map_err(|_| ()),
                    &mut |authority| {
                        *control.write().map_err(|_| ())? =
                            authority.map(|authority| LiveControl {
                                service_instance_id: authority.service_instance_id().to_owned(),
                                connection_epoch: epoch,
                                sender: control_sender.clone(),
                            });
                        Ok(())
                    },
                    &mut || Ok(resync.load(Ordering::Acquire) == token),
                );
                *control.write().map_err(|_| ())? = None;
                if stop.requested()? {
                    break;
                }
                publish
                    .send(Publication::State(ConnectionState {
                        state: "disconnected",
                        reason: outcome.as_ref().err().map(|_| client.failure_code()),
                        connection_epoch: epoch.to_string(),
                    }))
                    .map_err(|_| ())?;
                if outcome.is_ok() || installed || resync.load(Ordering::Acquire) != token {
                    backoff = Duration::from_millis(250);
                } else {
                    backoff = (backoff * 2).min(Duration::from_secs(2));
                }
                if stop.wait(backoff)? {
                    break;
                }
            }
            Ok(())
        })
        .map_err(|_| "live connection is already running or closing".to_owned())?;

    tauri::async_runtime::spawn_blocking(move || {
        while let Ok(publication) = receive.recv() {
            let emitted = match publication {
                Publication::Initial(snapshot) => app.emit(INITIAL_EVENT, snapshot),
                Publication::Round(round) => app.emit(ROUND_EVENT, round),
                Publication::State(state) => app.emit(STATE_EVENT, state),
            };
            if emitted.is_err() {
                let _ = app.emit(FAILURE_EVENT, ());
                break;
            }
        }
    });
    Ok(())
}

#[tauri::command]
pub(crate) async fn live_submit_text(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveSubmitInput,
) -> Result<LiveControlReceipt, String> {
    let control = current_control(&state)?;
    let controls = state.control.clone();
    tauri::async_runtime::spawn_blocking(move || {
        let recovery_session_id = input.session_id.clone();
        let recovery_submission_id = input.submission_id.clone();
        let (reply, receive) = mpsc::sync_channel(1);
        control
            .sender
            .send(ControlCommand::Submit {
                session_id: input.session_id,
                submission_id: input.submission_id,
                text: input.text,
                resource_refs: input.resource_refs,
                reply,
            })
            .map_err(|_| "live control connection changed".to_owned())?;
        let result = receive
            .recv_timeout(Duration::from_secs(6))
            .unwrap_or(Err(()));
        match result {
            Ok(result) => control_receipt(Ok(result), true),
            Err(()) => {
                let recovered = wait_for_reconnected_control(
                    &controls,
                    control.connection_epoch,
                    &control.service_instance_id,
                )?;
                control_receipt(
                    find_live_submission(&recovered, &recovery_session_id, &recovery_submission_id),
                    true,
                )
            }
        }
    })
    .await
    .map_err(|_| "live submit worker failed".to_owned())?
}

#[tauri::command]
pub(crate) async fn live_session_operation(
    state: tauri::State<'_, LiveLaunchState>,
    input: SessionOperationInput,
) -> Result<serde_json::Value, String> {
    let control = current_control(&state)?;
    if control.service_instance_id != input.service_instance_id
        || input.connection_epoch != control.connection_epoch.to_string()
    {
        return Err("instance_changed".into());
    }
    tauri::async_runtime::spawn_blocking(move || {
        let (reply, receive) = mpsc::sync_channel(1);
        control
            .sender
            .send(ControlCommand::SessionOperation {
                session_id: input.session_id,
                operation: input.operation,
                reply,
            })
            .map_err(|_| "Session connection changed".to_owned())?;
        receive
            .recv_timeout(Duration::from_secs(6))
            .map_err(|_| "Session operation timed out".to_owned())?
            .map_err(|_| "Session operation failed".to_owned())
    })
    .await
    .map_err(|_| "Session operation worker failed".to_owned())?
}

#[tauri::command]
pub(crate) async fn live_session_resource(
    state: tauri::State<'_, LiveLaunchState>,
    session_id: String,
    query: serde_json::Value,
) -> Result<serde_json::Value, String> {
    let control = current_control(&state)?;
    tauri::async_runtime::spawn_blocking(move || {
        let (reply, receive) = mpsc::sync_channel(1);
        control
            .sender
            .send(ControlCommand::Resource {
                session_id,
                query,
                reply,
            })
            .map_err(|_| ())?;
        receive
            .recv_timeout(Duration::from_secs(6))
            .map_err(|_| ())?
    })
    .await
    .map_err(|_| "resource worker failed".to_owned())?
    .map_err(|_| "resource request failed".to_owned())
}

#[tauri::command]
pub(crate) async fn live_find_submission(
    state: tauri::State<'_, LiveLaunchState>,
    session_id: String,
    submission_id: String,
    service_instance_id: String,
) -> Result<LiveControlReceipt, String> {
    let control = current_control(&state)?;
    if control.service_instance_id != service_instance_id {
        return control_receipt(Ok(ControlResult::Missing), true);
    }
    tauri::async_runtime::spawn_blocking(move || {
        control_receipt(
            find_live_submission(&control, &session_id, &submission_id),
            true,
        )
    })
    .await
    .map_err(|_| "submission lookup worker failed".to_owned())?
}

#[tauri::command]
pub(crate) async fn live_goal_start(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveGoalStartInput,
) -> Result<serde_json::Value, String> {
    let control = current_control(&state)?;
    if control.service_instance_id != input.service_instance_id {
        return Err("live Host instance changed".to_owned());
    }
    let controls = state.control.clone();
    tauri::async_runtime::spawn_blocking(move || {
        let (reply, receive) = mpsc::sync_channel(1);
        let result = control
            .sender
            .send(ControlCommand::StartGoal {
                session_id: input.session_id.clone(),
                submission_id: input.submission_id.clone(),
                reply,
            })
            .map_err(|_| ())
            .and_then(|()| {
                receive
                    .recv_timeout(Duration::from_secs(6))
                    .unwrap_or(Err(()))
            });
        let result =
            result.unwrap_or_else(|()| recover_goal_submission(&controls, &control, &input));
        let mut receipt = serde_json::to_value(control_receipt(Ok(result), true)?)
            .map_err(|_| "invalid Goal submission receipt".to_owned())?;
        receipt["submissionId"] = serde_json::Value::String(input.submission_id);
        Ok(receipt)
    })
    .await
    .map_err(|_| "live Goal start worker failed".to_owned())?
}

fn find_live_submission(
    control: &LiveControl,
    session_id: &str,
    submission_id: &str,
) -> Result<ControlResult, ()> {
    let (reply, receive) = mpsc::sync_channel(1);
    control
        .sender
        .send(ControlCommand::FindSubmission {
            session_id: session_id.to_owned(),
            submission_id: submission_id.to_owned(),
            reply,
        })
        .map_err(|_| ())?;
    receive
        .recv_timeout(Duration::from_secs(6))
        .map_err(|_| ())?
}

fn recover_goal_submission(
    controls: &Arc<RwLock<Option<LiveControl>>>,
    original: &LiveControl,
    input: &LiveGoalStartInput,
) -> ControlResult {
    let find = |control: &LiveControl| {
        find_live_submission(control, &input.session_id, &input.submission_id)
    };
    let found = find(original).or_else(|()| {
        let reconnected = wait_for_reconnected_control(
            controls,
            original.connection_epoch,
            &input.service_instance_id,
        )
        .map_err(|_| ())?;
        find(&reconnected)
    });
    match found {
        Ok(receipt @ ControlResult::Submitted(_)) => receipt,
        _ => ControlResult::Missing,
    }
}

#[tauri::command]
pub(crate) async fn live_interrupt(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveInterruptInput,
) -> Result<LiveControlReceipt, String> {
    let control = current_control(&state)?;
    tauri::async_runtime::spawn_blocking(move || {
        let (reply, receive) = mpsc::sync_channel(1);
        control
            .sender
            .send(ControlCommand::Interrupt {
                session_id: input.session_id,
                execution_id: input.execution_id,
                reply,
            })
            .map_err(|_| "live control connection changed".to_owned())?;
        let result = receive
            .recv_timeout(Duration::from_secs(6))
            .map_err(|_| "live interrupt response timed out".to_owned())?;
        control_receipt(result, false)
    })
    .await
    .map_err(|_| "live interrupt worker failed".to_owned())?
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveInteractionInput {
    connection_epoch: String,
    session_id: String,
    interaction_id: String,
    outcome: InteractionOutcome,
}

#[tauri::command]
pub(crate) async fn live_respond_interaction(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveInteractionInput,
) -> Result<LiveControlReceipt, String> {
    let control = current_control(&state)?;
    if input.connection_epoch != control.connection_epoch.to_string() {
        return Ok(LiveControlReceipt {
            accepted: false,
            reason: Some("stale_attachment".into()),
            execution_id: None,
        });
    }
    tauri::async_runtime::spawn_blocking(move || {
        let (reply, receive) = mpsc::sync_channel(1);
        control
            .sender
            .send(ControlCommand::RespondInteraction {
                session_id: input.session_id,
                interaction_id: input.interaction_id,
                outcome: input.outcome,
                reply,
            })
            .map_err(|_| "live control connection changed".to_owned())?;
        let result = receive
            .recv_timeout(Duration::from_secs(6))
            .map_err(|_| "live approval response timed out".to_owned())?;
        control_receipt(result, false)
    })
    .await
    .map_err(|_| "live approval worker failed".to_owned())?
}

#[tauri::command]
pub(crate) async fn live_create_session(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveCreateSessionInput,
) -> Result<LiveCreateSessionReceipt, String> {
    create_session(state, input, None).await
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct LiveComposedSessionInput {
    continuity_id: Option<String>,
    source_session_id: Option<String>,
    title: String,
    composition_set: String,
}

#[tauri::command]
pub(crate) async fn live_create_composed_session(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveComposedSessionInput,
) -> Result<LiveCreateSessionReceipt, String> {
    create_session(
        state,
        LiveCreateSessionInput {
            continuity_id: input.continuity_id,
            source_session_id: input.source_session_id,
            title: input.title,
        },
        Some(input.composition_set),
    )
    .await
}

async fn create_session(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveCreateSessionInput,
    composition_set: Option<String>,
) -> Result<LiveCreateSessionReceipt, String> {
    let control = current_control(&state)?;
    let continuity_id = match input.continuity_id {
        Some(id) => id,
        None => format!("gui-new-{}", random_id()?),
    };
    tauri::async_runtime::spawn_blocking(move || {
        let (reply, receive) = mpsc::sync_channel(1);
        control
            .sender
            .send(ControlCommand::CreateSession {
                workspace_scope: None,
                resume_session_id: None,
                composition_set,
                source_session_id: input.source_session_id,
                continuity_id,
                title: input.title,
                reply,
            })
            .map_err(|_| "live control connection changed".to_owned())?;
        match receive
            .recv_timeout(Duration::from_secs(15))
            .map_err(|_| "session creation timed out".to_owned())?
            .map_err(|_| "session creation connection failed".to_owned())?
        {
            CreateSessionResult::Accepted(session_id) => {
                Ok(LiveCreateSessionReceipt::Created { session_id })
            }
            CreateSessionResult::Rejected(code) if definitive_create_rejection(&code) => {
                Ok(LiveCreateSessionReceipt::Rejected { rejected: true })
            }
            CreateSessionResult::Rejected(code) => {
                Err(format!("session creation outcome unknown: {code}"))
            }
        }
    })
    .await
    .map_err(|_| "session creation worker failed".to_owned())?
}

fn random_id() -> Result<String, String> {
    let mut bytes = [0_u8; 16];
    getrandom::getrandom(&mut bytes)
        .map_err(|_| "secure session identity unavailable".to_owned())?;
    Ok(bytes.iter().map(|byte| format!("{byte:02x}")).collect())
}

#[tauri::command]
pub(crate) async fn live_goal_progress(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveGoalProgressInput,
) -> Result<Option<serde_json::Value>, String> {
    let control = current_control(&state)?;
    if control.service_instance_id != input.service_instance_id {
        return Ok(None);
    }
    tauri::async_runtime::spawn_blocking(move || {
        let (reply, receive) = mpsc::sync_channel(1);
        control
            .sender
            .send(ControlCommand::ObserveGoalProgress {
                session_id: input.session_id,
                execution_id: input.execution_id,
                reply,
            })
            .map_err(|_| "live control connection changed".to_owned())?;
        receive
            .recv_timeout(Duration::from_secs(6))
            .map_err(|_| "Goal observation timed out".to_owned())?
            .map_err(|_| "Goal observation connection failed".to_owned())
    })
    .await
    .map_err(|_| "Goal observation worker failed".to_owned())?
}

#[tauri::command]
pub(crate) async fn live_interactive_goal_create(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveCreateInteractiveGoalInput,
) -> Result<Option<serde_json::Value>, String> {
    interactive_goal(
        &state,
        LiveInteractiveGoalInput {
            session_id: input.session_id,
            service_instance_id: input.service_instance_id,
            connection_epoch: input.connection_epoch,
        },
        Some(input.goal_target),
    )
    .await
}

#[tauri::command]
pub(crate) async fn live_interactive_goal_status(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveInteractiveGoalInput,
) -> Result<Option<serde_json::Value>, String> {
    interactive_goal(&state, input, None).await
}

#[tauri::command]
pub(crate) async fn live_interactive_goal_command(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveControlInteractiveGoalInput,
) -> Result<Option<serde_json::Value>, String> {
    let command = InteractiveGoalCommand {
        goal_id: input.goal_id,
        command_id: input.command_id,
        action: input.action,
    };
    send_interactive_goal(
        &state,
        LiveInteractiveGoalInput {
            session_id: input.session_id,
            service_instance_id: input.service_instance_id,
            connection_epoch: input.connection_epoch,
        },
        |session_id, reply| ControlCommand::ControlInteractiveGoal {
            session_id,
            command,
            reply,
        },
    )
    .await
}

#[tauri::command]
pub(crate) async fn live_interactive_goal_recovery(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveInteractiveGoalInput,
) -> Result<Option<serde_json::Value>, String> {
    send_interactive_goal(&state, input, |session_id, reply| {
        ControlCommand::ReadInteractiveGoalRecovery { session_id, reply }
    })
    .await
}

#[tauri::command]
pub(crate) async fn live_interactive_goal_review(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveInteractiveGoalReviewInput,
) -> Result<Option<serde_json::Value>, String> {
    send_interactive_goal(
        &state,
        LiveInteractiveGoalInput {
            session_id: input.session_id,
            service_instance_id: input.service_instance_id,
            connection_epoch: input.connection_epoch,
        },
        |session_id, reply| ControlCommand::ReadInteractiveGoalReview {
            session_id,
            goal_id: input.goal_id,
            reply,
        },
    )
    .await
}

#[tauri::command]
pub(crate) async fn live_interactive_goal_review_submit(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveInteractiveGoalReviewSubmissionInput,
) -> Result<Option<serde_json::Value>, String> {
    let review = InteractiveGoalReviewSubmission {
        goal_id: input.goal_id,
        review_token: input.review_token,
        command_id: input.command_id,
        decision: input.decision,
        reason: input.reason,
    };
    send_interactive_goal(
        &state,
        LiveInteractiveGoalInput {
            session_id: input.session_id,
            service_instance_id: input.service_instance_id,
            connection_epoch: input.connection_epoch,
        },
        |session_id, reply| ControlCommand::SubmitInteractiveGoalReview {
            session_id,
            review,
            reply,
        },
    )
    .await
}

async fn interactive_goal(
    state: &LiveLaunchState,
    input: LiveInteractiveGoalInput,
    target: Option<String>,
) -> Result<Option<serde_json::Value>, String> {
    send_interactive_goal(state, input, |session_id, reply| {
        ControlCommand::interactive_goal(session_id, target, reply)
    })
    .await
}

type GoalReply = mpsc::SyncSender<Result<Option<serde_json::Value>, ()>>;

async fn send_interactive_goal(
    state: &LiveLaunchState,
    input: LiveInteractiveGoalInput,
    command: impl FnOnce(String, GoalReply) -> ControlCommand + Send + 'static,
) -> Result<Option<serde_json::Value>, String> {
    let control = current_control(state)?;
    if control.service_instance_id != input.service_instance_id
        || input.connection_epoch != control.connection_epoch.to_string()
    {
        return Ok(None);
    }
    tauri::async_runtime::spawn_blocking(move || {
        let (reply, receive) = mpsc::sync_channel(1);
        control
            .sender
            .send(command(input.session_id, reply))
            .map_err(|_| "live control connection changed".to_owned())?;
        receive
            .recv_timeout(Duration::from_secs(6))
            .map_err(|_| "Interactive Goal request timed out".to_owned())?
            .map_err(|_| "Interactive Goal connection failed".to_owned())
    })
    .await
    .map_err(|_| "Interactive Goal worker failed".to_owned())?
}

#[tauri::command]
pub(crate) async fn live_session_models(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveModelsInput,
) -> Result<serde_json::Value, String> {
    let control = current_control(&state)?;
    tauri::async_runtime::spawn_blocking(move || {
        let (reply, receive) = mpsc::sync_channel(1);
        control
            .sender
            .send(ControlCommand::ListModels {
                session_id: input.session_id,
                reply,
            })
            .map_err(|_| "live control connection changed".to_owned())?;
        match receive
            .recv_timeout(Duration::from_secs(6))
            .map_err(|_| "model listing timed out".to_owned())?
            .map_err(|_| "model listing connection failed".to_owned())?
        {
            ModelControlResult::Accepted(value) => Ok(value),
            ModelControlResult::Rejected(code) => Err(format!("model listing rejected: {code}")),
        }
    })
    .await
    .map_err(|_| "model listing worker failed".to_owned())?
}

#[tauri::command]
pub(crate) async fn live_select_model(
    state: tauri::State<'_, LiveLaunchState>,
    input: LiveSelectModelInput,
) -> Result<serde_json::Value, String> {
    let control = current_control(&state)?;
    tauri::async_runtime::spawn_blocking(move || {
        let (reply, receive) = mpsc::sync_channel(1);
        control
            .sender
            .send(ControlCommand::SelectModel {
                session_id: input.session_id,
                model_id: input.model_id,
                thinking_level: input.thinking_level,
                reply,
            })
            .map_err(|_| "live control connection changed".to_owned())?;
        match receive
            .recv_timeout(Duration::from_secs(6))
            .map_err(|_| "model selection timed out".to_owned())?
            .map_err(|_| "model selection connection failed".to_owned())?
        {
            ModelControlResult::Accepted(value) => Ok(value),
            ModelControlResult::Rejected(code) => Err(format!("model selection rejected: {code}")),
        }
    })
    .await
    .map_err(|_| "model selection worker failed".to_owned())?
}

fn current_control(state: &LiveLaunchState) -> Result<LiveControl, String> {
    let control = state
        .control
        .read()
        .map_err(|_| "live control state is unavailable".to_owned())?
        .clone()
        .ok_or_else(|| "live control is not attached".to_owned())?;
    let _epoch = control.connection_epoch;
    Ok(control)
}

fn wait_for_reconnected_control(
    controls: &Arc<RwLock<Option<LiveControl>>>,
    previous_epoch: u64,
    expected_instance: &str,
) -> Result<LiveControl, String> {
    let deadline = std::time::Instant::now()
        .checked_add(Duration::from_secs(6))
        .ok_or_else(|| "live recovery deadline is unavailable".to_owned())?;
    loop {
        let current = controls
            .read()
            .map_err(|_| "live control state is unavailable".to_owned())?
            .clone();
        if let Some(control) = current {
            if control.connection_epoch > previous_epoch {
                if control.service_instance_id != expected_instance {
                    return Err("submission outcome unknown: Host instance changed".to_owned());
                }
                return Ok(control);
            }
        }
        if std::time::Instant::now() >= deadline {
            return Err("live control did not reconnect for submission recovery".to_owned());
        }
        std::thread::sleep(Duration::from_millis(50));
    }
}

fn control_receipt(
    result: Result<ControlResult, ()>,
    submit: bool,
) -> Result<LiveControlReceipt, String> {
    match result {
        Ok(ControlResult::Accepted) => Ok(LiveControlReceipt {
            accepted: true,
            reason: None,
            execution_id: None,
        }),
        Ok(ControlResult::Submitted(execution_id)) => Ok(LiveControlReceipt {
            accepted: true,
            reason: None,
            execution_id: Some(execution_id),
        }),
        Ok(ControlResult::Rejected(reason)) => Ok(LiveControlReceipt {
            accepted: false,
            reason: Some(reason),
            execution_id: None,
        }),
        Ok(ControlResult::Missing) if submit => Ok(LiveControlReceipt {
            accepted: false,
            reason: Some("submission_outcome_unknown".to_owned()),
            execution_id: None,
        }),
        Ok(ControlResult::Missing) => Err("interrupt result is missing".to_owned()),
        Err(()) => Err("live control request failed".to_owned()),
    }
}

#[tauri::command]
pub(crate) fn resync_live_connection(app: tauri::AppHandle) -> Result<(), String> {
    app.state::<LiveLaunchState>()
        .resync
        .try_update(Ordering::AcqRel, Ordering::Acquire, |value| {
            value.checked_add(1)
        })
        .map(|_| ())
        .map_err(|_| "live resynchronization counter exhausted".to_owned())
}

#[tauri::command]
pub(crate) fn stop_live_connection(app: tauri::AppHandle) {
    if let Ok(mut control) = app.state::<LiveLaunchState>().control.write() {
        *control = None;
    }
    let owner = app.state::<Arc<ConnectionLifecycle>>().inner().clone();
    if let ExitAction::Join(worker) = owner.begin_exit() {
        tauri::async_runtime::spawn_blocking(move || owner.finish_exit(worker.wait()));
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn submission_recovery_rejects_a_replacement_host() {
        let (sender, _) = mpsc::channel();
        let controls = Arc::new(RwLock::new(Some(LiveControl {
            service_instance_id: "replacement".into(),
            connection_epoch: 2,
            sender,
        })));
        assert!(wait_for_reconnected_control(&controls, 1, "original").is_err());
        assert!(wait_for_reconnected_control(&controls, 1, "replacement").is_ok());
    }

    #[test]
    fn launch_is_all_or_nothing_and_rejects_duplicates() {
        assert!(parse_launch(Vec::<OsString>::new()).unwrap().is_none());
        assert!(
            parse_launch(["--loushang-app-record-root", "C:\\records"].map(Into::into)).is_err()
        );
        assert!(parse_launch(
            [
                "--loushang-app-record-root",
                "C:\\records",
                "--loushang-mux-name",
                "gui"
            ]
            .map(Into::into)
        )
        .unwrap()
        .is_some());
        assert!(parse_launch(
            ["--loushang-mux-name", "a", "--loushang-mux-name", "b"].map(Into::into)
        )
        .is_err());
    }
}
