//! Blocking, read-only AppHost adapter. The desktop owns its worker and stop.
mod attachment;
mod connection_epoch;
#[cfg(not(target_os = "linux"))]
mod record_native;
#[cfg(target_os = "linux")]
#[path = "record_linux.rs"]
mod record_native;
mod request_deadline;
mod transport_auth;
mod workspace;
pub use attachment::{
    definitive_create_rejection, ControlAuthority, ControlResult, CreateSessionResult,
    InteractionOutcome, MemberEvents, ModelControlResult,
};
pub use workspace::{WorkspaceInfo, WorkspaceRequest, WorkspaceResult, WorkspaceScope};

use request_deadline::RequestDeadline;
use serde::{Deserialize, Serialize};
use std::cell::Cell;
use std::io::{self, Read, Write};
use std::net::{Ipv4Addr, Shutdown, SocketAddr, TcpStream};
use std::num::NonZeroU16;
use std::path::Path;
use std::sync::mpsc::{self, Receiver, Sender, SyncSender, TryRecvError};
use std::thread::{self, JoinHandle};
use std::time::Duration;
use transport_auth::record_value::Record;

#[derive(Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct LiveInitialSnapshot {
    pub connection_epoch: String,
    pub service_instance_id: String,
    pub mux_space: serde_json::Value,
    pub sessions: Vec<serde_json::Value>,
}

#[derive(Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct LiveEventRound {
    pub connection_epoch: String,
    pub sequence: String,
    pub service_instance_id: String,
    pub mux_space_id: serde_json::Value,
    pub members: Vec<attachment::MemberEvents>,
    pub sessions: Vec<serde_json::Value>,
}

#[derive(Clone, Copy, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum InteractiveGoalAction {
    Run,
    Step,
    Pause,
    Resume,
    Cancel,
}

#[derive(Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct InteractiveGoalCommand {
    pub goal_id: String,
    pub command_id: String,
    pub action: InteractiveGoalAction,
}

#[derive(Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct InteractiveGoalReviewSubmission {
    pub goal_id: String,
    pub review_token: String,
    pub command_id: String,
    pub decision: InteractiveGoalReviewDecision,
    pub reason: Option<String>,
}

#[derive(Clone, Copy, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum InteractiveGoalReviewDecision {
    Accept,
    Reject,
}

/// GUI operations backed by the existing Hosted Session Command and Execution APIs.
#[derive(Deserialize)]
#[serde(
    tag = "action",
    rename_all = "camelCase",
    rename_all_fields = "camelCase",
    deny_unknown_fields
)]
pub enum SessionOperation {
    Steer {
        text: String,
        observed_cursor: String,
    },
    FollowUp {
        text: String,
    },
    Queue {
        page: u32,
    },
    TakeQueue {
        version: String,
        nonce: String,
    },
    QueueReceipt {
        version: String,
        nonce: String,
    },
    Jobs,
    JobOutput {
        id: String,
    },
    StopJob {
        id: String,
    },
    Permissions {
        command: String,
    },
    Catalog {
        prefix: String,
    },
    Command {
        name: String,
        args: String,
        submission_id: Option<String>,
    },
    Info,
    Tools,
    Lsp,
    StopLsp {
        submission_id: String,
        args: String,
    },
    Rename {
        submission_id: String,
        name: String,
    },
    SetTool {
        submission_id: String,
        name: String,
        active: bool,
    },
    ResetTools {
        submission_id: String,
    },
    Compact {
        submission_id: String,
        #[serde(default)]
        instructions: String,
    },
    Lookup {
        submission_id: String,
    },
    Interrupt {
        execution_id: String,
    },
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct SessionOperationInput {
    pub session_id: String,
    pub service_instance_id: String,
    pub connection_epoch: String,
    pub operation: SessionOperation,
}

pub enum ControlCommand {
    SessionOperation {
        session_id: String,
        operation: SessionOperation,
        reply: SyncSender<Result<serde_json::Value, ()>>,
    },
    CreateSession {
        workspace_scope: Option<(WorkspaceScope, String)>,
        source_session_id: Option<String>,
        resume_session_id: Option<String>,
        composition_set: Option<String>,
        continuity_id: String,
        title: String,
        reply: SyncSender<Result<CreateSessionResult, ()>>,
    },
    CloseSession {
        mux_space_id: String,
        session_id: String,
        reply: SyncSender<Result<bool, ()>>,
    },
    Submit {
        session_id: String,
        submission_id: String,
        text: String,
        resource_refs: Vec<serde_json::Value>,
        reply: SyncSender<Result<ControlResult, ()>>,
    },
    Resource {
        session_id: String,
        query: serde_json::Value,
        reply: SyncSender<Result<serde_json::Value, ()>>,
    },
    StartGoal {
        session_id: String,
        submission_id: String,
        reply: SyncSender<Result<ControlResult, ()>>,
    },
    FindSubmission {
        session_id: String,
        submission_id: String,
        reply: SyncSender<Result<ControlResult, ()>>,
    },
    Interrupt {
        session_id: String,
        execution_id: String,
        reply: SyncSender<Result<ControlResult, ()>>,
    },
    CreateInteractiveGoal {
        session_id: String,
        target: String,
        reply: SyncSender<Result<Option<serde_json::Value>, ()>>,
    },
    ReadInteractiveGoalStatus {
        session_id: String,
        reply: SyncSender<Result<Option<serde_json::Value>, ()>>,
    },
    ControlInteractiveGoal {
        session_id: String,
        command: InteractiveGoalCommand,
        reply: SyncSender<Result<Option<serde_json::Value>, ()>>,
    },
    ReadInteractiveGoalRecovery {
        session_id: String,
        reply: SyncSender<Result<Option<serde_json::Value>, ()>>,
    },
    ReadInteractiveGoalReview {
        session_id: String,
        goal_id: String,
        reply: SyncSender<Result<Option<serde_json::Value>, ()>>,
    },
    SubmitInteractiveGoalReview {
        session_id: String,
        review: InteractiveGoalReviewSubmission,
        reply: SyncSender<Result<Option<serde_json::Value>, ()>>,
    },
    ObserveGoalProgress {
        session_id: String,
        execution_id: String,
        reply: SyncSender<Result<Option<serde_json::Value>, ()>>,
    },
    RespondInteraction {
        session_id: String,
        interaction_id: String,
        outcome: InteractionOutcome,
        reply: SyncSender<Result<ControlResult, ()>>,
    },
    ListModels {
        session_id: String,
        reply: SyncSender<Result<ModelControlResult, ()>>,
    },
    SelectModel {
        session_id: String,
        model_id: String,
        thinking_level: Option<String>,
        reply: SyncSender<Result<ModelControlResult, ()>>,
    },
}

impl ControlCommand {
    pub fn interactive_goal(
        session_id: String,
        target: Option<String>,
        reply: SyncSender<Result<Option<serde_json::Value>, ()>>,
    ) -> Self {
        match target {
            Some(target) => Self::CreateInteractiveGoal {
                session_id,
                target,
                reply,
            },
            None => Self::ReadInteractiveGoalStatus { session_id, reply },
        }
    }
}

struct DeadlineStream {
    stream: TcpStream,
    deadline: RequestDeadline,
}
impl Read for DeadlineStream {
    fn read(&mut self, buffer: &mut [u8]) -> io::Result<usize> {
        self.stream
            .set_read_timeout(Some(self.deadline.remaining()?))?;
        self.stream.read(buffer)
    }
}
impl Write for DeadlineStream {
    fn write(&mut self, buffer: &[u8]) -> io::Result<usize> {
        self.stream
            .set_write_timeout(Some(self.deadline.remaining()?))?;
        self.stream.write(buffer)
    }
    fn flush(&mut self) -> io::Result<()> {
        self.stream.flush()
    }
}

fn validate_hello(bytes: &[u8], profile: &str) -> Result<Hello, ()> {
    let hello: Hello = serde_json::from_slice(bytes).map_err(|_| ())?;
    let instance = &hello.service_instance_id;
    if hello.profile != profile
        || hello.protocol_version != "loushang.app/v1"
        || hello.execution_version != "loushang.execution/v1"
        || hello.restart_recovery
        || hello.submission_retention != "service_instance_lifetime"
        || instance.is_empty()
        || instance.len() > 128
        || !instance.as_bytes()[0].is_ascii_alphanumeric()
        || !instance
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || b"._~-".contains(&byte))
    {
        return Err(());
    }
    let canonical =
        serde_json::to_vec(&serde_json::to_value(&hello).map_err(|_| ())?).map_err(|_| ())?;
    if bytes != canonical {
        return Err(());
    }
    Ok(hello)
}

struct CancelOwner {
    finish: Option<Sender<()>>,
    worker: Option<JoinHandle<()>>,
}
impl Drop for CancelOwner {
    fn drop(&mut self) {
        if let Some(finish) = self.finish.take() {
            let _ = finish.send(());
        }
        if let Some(worker) = self.worker.take() {
            let _ = worker.join();
        }
    }
}

#[derive(Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Hello {
    profile: String,
    protocol_version: String,
    execution_version: String,
    service_instance_id: String,
    submission_retention: String,
    restart_recovery: bool,
}

/// A tunnel is a loopback TCP port forwarded by an external protected transport.
#[derive(Clone, Copy)]
pub enum AppTarget<'a> {
    Local(&'a Path),
    Tunnel {
        credential_root: &'a Path,
        forwarded_port: NonZeroU16,
    },
}

/// `publish` must only perform a bounded local handoff. It runs after the full
/// snapshot membership barrier and before ongoing reads become observable.
#[derive(Clone)]
pub struct ConnectionOptions<'a> {
    pub target: AppTarget<'a>,
    pub timeout: Duration,
    pub cancel: Option<Duration>,
    pub attach: bool,
    pub prepare_default_session: bool,
    pub workspace_scope: Option<&'a WorkspaceInfo>,
    pub mux_name: &'a str,
    pub stop: Option<super::read_stop::ReadStop>,
    pub control_commands: Option<&'a Receiver<ControlCommand>>,
}

type OpenChannel = (
    TcpStream,
    CancelOwner,
    transport_auth::Channel<DeadlineStream, DeadlineStream>,
    Hello,
);

#[allow(clippy::too_many_arguments)]
fn open_channel(
    client: &AppClient,
    record: &Record,
    profile: &str,
    address: SocketAddr,
    deadline: &RequestDeadline,
    cancel: Option<Duration>,
    stop: Option<&super::read_stop::ReadStop>,
    attempt: &connection_epoch::Attempt,
    request_thinking: bool,
    request_goal_recovery: bool,
) -> Result<OpenChannel, ()> {
    client.1.set("connection_failed");
    let stream = TcpStream::connect_timeout(&address, deadline.remaining().map_err(|_| ())?)
        .map_err(|_| ())?;
    // Frame length and payload are separate writes. Waiting for a delayed ACK
    // between them stalls each request while draining the attachment mailbox.
    stream.set_nodelay(true).map_err(|_| ())?;
    let (finish, receiver) = mpsc::channel();
    let worker = if let Some(delay) = cancel {
        let socket = stream.try_clone().map_err(|_| ())?;
        let fence = attempt.cancellation();
        let stop = stop.cloned();
        Some(thread::spawn(move || {
            if receiver.recv_timeout(delay).is_err() {
                if let Some(stop) = stop {
                    stop.request();
                } else {
                    fence.invalidate();
                    let _ = socket.shutdown(Shutdown::Both);
                }
            }
        }))
    } else {
        None
    };
    let cancel_owner = CancelOwner {
        finish: Some(finish),
        worker,
    };
    let reader = DeadlineStream {
        stream: stream.try_clone().map_err(|_| ())?,
        deadline: deadline.clone(),
    };
    let writer = DeadlineStream {
        stream: stream.try_clone().map_err(|_| ())?,
        deadline: deadline.clone(),
    };
    client.1.set("authentication_failed");
    let mut channel =
        transport_auth::Channel::authenticate(transport_auth::Frames::new(reader, writer), record)?;
    let send_deadline = deadline.clone();
    channel.before_send(move || send_deadline.before_send());
    client.1.set("connection_failed");
    #[cfg(all(target_os = "linux", feature = "frontend"))]
    let sharing = client.2.as_ref().and_then(|source| source.1.as_ref());
    #[cfg(all(target_os = "linux", feature = "frontend"))]
    let service = sharing.is_some();
    #[cfg(not(all(target_os = "linux", feature = "frontend")))]
    let service = false;
    if service {
        #[cfg(all(target_os = "linux", feature = "frontend"))]
        {
            let slot = sharing.ok_or(())?;
            *slot.lock().map_err(|_| ())? = Default::default();
            channel.send(&[&b"app/activity/1"[..], &std::process::id().to_be_bytes()].concat())?;
            let bytes = channel.receive()?;
            if bytes.len() != 53 || bytes[0] != b'A' {
                return Err(());
            }
            slot.lock().map_err(|_| ())?.introduction =
                Some(bytes[1..].try_into().map_err(|_| ())?);
        }
    } else {
        channel.send(b"app")?;
    }
    let bytes = channel.receive()?;
    client.1.set("protocol_incompatible");
    let hello = validate_hello(&bytes, profile)?;
    if request_thinking {
        let mut capabilities = serde_json::to_value(&hello).map_err(|_| ())?;
        capabilities["sessionThinking"] = serde_json::Value::Bool(true);
        if request_goal_recovery {
            capabilities["interactiveGoalRecovery"] = serde_json::Value::Bool(true);
        }
        let echo = serde_json::to_vec(&capabilities).map_err(|_| ())?;
        channel.send(&echo)?;
        if request_goal_recovery {
            client.1.set("goal_recovery_negotiation");
        }
        if channel.receive()? != echo {
            return Err(());
        }
    } else {
        channel.send(&bytes)?;
    }
    Ok((stream, cancel_owner, channel, hello))
}

fn run_attempt(
    client: &AppClient,
    options: ConnectionOptions<'_>,
    connection_epoch: u64,
    publish_initial: &mut dyn FnMut(LiveInitialSnapshot) -> Result<(), ()>,
    publish_round: &mut dyn FnMut(LiveEventRound) -> Result<(), ()>,
    publish_control: &mut dyn FnMut(Option<attachment::ControlAuthority>) -> Result<(), ()>,
    continue_reading: &mut dyn FnMut() -> Result<bool, ()>,
) -> Result<String, ()> {
    let owner = &client.0;
    client.1.set("record_invalid");
    let ConnectionOptions {
        target,
        timeout,
        cancel,
        attach,
        prepare_default_session,
        workspace_scope,
        mux_name,
        stop,
        control_commands,
    } = options;
    let deadline = RequestDeadline::new(timeout)?;
    let attempt = owner.begin()?;
    let (record, profile, address) = client.load_record(target)?;
    if cancel == Some(Duration::ZERO) {
        return Err(());
    }
    let interactive = control_commands.is_some();
    let open = |recovery| {
        open_channel(
            client,
            &record,
            &profile,
            address,
            &deadline,
            cancel,
            stop.as_ref(),
            &attempt,
            interactive,
            recovery,
        )
    };
    #[cfg(all(target_os = "linux", feature = "frontend"))]
    let receipt = client.2.as_ref().and_then(|s| s.2.as_ref());
    #[cfg(all(target_os = "linux", feature = "frontend"))]
    let taking = receipt.is_some();
    #[cfg(not(all(target_os = "linux", feature = "frontend")))]
    let taking = false;
    let (stream, _cancel_owner, mut channel, hello) = open(interactive).or_else(|()| {
        if !taking && interactive && client.1.get() == "goal_recovery_negotiation" {
            // Old Hosts close on an unrecognized echo. Try their original shape
            // on a fresh authenticated channel with the same startup deadline.
            open(false)
        } else {
            Err(())
        }
    })?;
    let instance = &hello.service_instance_id;
    if attach {
        client.1.set("attachment_unavailable");
        #[cfg(all(target_os = "linux", feature = "frontend"))]
        let selected = if let Some(receipt) = receipt {
            let slot = client.2.as_ref().and_then(|s| s.1.as_ref()).ok_or(())?;
            let intro = slot.lock().map_err(|_| ())?.introduction.ok_or(())?;
            deadline.enter_session()?;
            Some(crate::observation::handoff::receive(receipt, intro).map_err(|_| ())?)
        } else {
            None
        };
        #[cfg(all(target_os = "linux", feature = "frontend"))]
        let mux_name = selected.as_deref().unwrap_or(mux_name);
        let mut session = attachment::ReadSession::attach(
            &mut channel,
            instance,
            mux_name,
            &attempt,
            &record,
            workspace_scope,
        )?;
        let outcome = (|| {
            if prepare_default_session {
                session.ensure_default(&mut channel, &attempt)?;
            }
            let initial = session.initialize(&mut channel, &attempt)?;
            let authority = session.control_authority()?;
            #[cfg(all(target_os = "linux", feature = "frontend"))]
            if let Some(slot) = client.2.as_ref().and_then(|s| s.1.as_ref()) {
                slot.lock().map_err(|_| ())?.attachment = Some(authority.activity_binding()?);
            }
            let control_authority = authority.clone();
            let mux_space_id = initial.mux_space["muxSpaceId"].clone();
            attempt.apply(|| publish_control(Some(authority)))?;
            if let Some(commands) = control_commands {
                process_controls(&mut session, &control_authority, &mut channel, commands)?;
            }
            attempt.apply(|| {
                publish_initial(LiveInitialSnapshot {
                    connection_epoch: connection_epoch.to_string(),
                    service_instance_id: hello.service_instance_id.clone(),
                    mux_space: initial.mux_space,
                    sessions: initial.sessions,
                })
            })?;
            client.1.set("client_disconnected");
            if !taking {
                deadline.enter_session()?;
            }
            let mut sequence = 0_u64;
            if let Some(stop) = stop.as_ref() {
                while !stop.requested()? && continue_reading()? {
                    if let Some(commands) = control_commands {
                        process_controls(&mut session, &control_authority, &mut channel, commands)?;
                    }
                    let round = session.poll(&mut channel, &attempt, Some(stop))?;
                    #[cfg(all(target_os = "linux", feature = "frontend"))]
                    if let Some(source) = &client.2 {
                        if !stop.requested()? && continue_reading()? {
                            session.confirm_activity(source);
                        }
                    }
                    let Some(round) = round else {
                        if stop.requested()? {
                            break;
                        }
                        if stop.wait(Duration::from_millis(100))? {
                            break;
                        }
                        continue;
                    };
                    sequence = sequence.checked_add(1).ok_or(())?;
                    attempt.apply(|| {
                        publish_round(LiveEventRound {
                            connection_epoch: connection_epoch.to_string(),
                            sequence: sequence.to_string(),
                            service_instance_id: hello.service_instance_id.clone(),
                            mux_space_id: mux_space_id.clone(),
                            members: round.members,
                            sessions: round.sessions,
                        })
                    })?;
                    if !continue_reading()? {
                        break;
                    }
                    if stop.wait(Duration::from_millis(100))? {
                        break;
                    }
                }
            } else {
                for _ in 0..2 {
                    let _ = session.poll(&mut channel, &attempt, None)?;
                }
            }
            Ok(())
        })();
        #[cfg(all(target_os = "linux", feature = "frontend"))]
        if let Some(source) = &client.2 {
            source.close();
        }
        let detached = session.detach(&mut channel, &attempt);
        let control_released = publish_control(None);
        outcome?;
        detached?;
        control_released?;
    }
    stream.shutdown(Shutdown::Both).map_err(|_| ())?;
    attempt.apply(|| Ok(hello.service_instance_id))
}

#[derive(Default)]
pub struct AppClient(
    connection_epoch::ConnectionOwner,
    Cell<&'static str>,
    #[cfg(all(target_os = "linux", feature = "frontend"))]
    pub(crate)  Option<crate::observation::ActivitySource>,
);

impl AppClient {
    pub fn failure_code(&self) -> &'static str {
        self.1.get()
    }

    #[cfg(feature = "frontend")]
    pub(crate) fn target_binding(target: AppTarget<'_>) -> Result<[u8; 32], ()> {
        use sha2::{Digest, Sha256};
        let (root, endpoint) = match target {
            AppTarget::Local(root) => (root, "workspace"),
            AppTarget::Tunnel {
                credential_root, ..
            } => (credential_root, "app-tunnel"),
        };
        let raw = record_native::read(root, &Record::filename(endpoint)?)?;
        let record = Record::decode(&raw)?;
        record.selected(endpoint, &record.semantic_profile()?)?;
        Ok(Sha256::digest(raw).into())
    }

    fn load_record(&self, target: AppTarget<'_>) -> Result<(Record, String, SocketAddr), ()> {
        let (root, endpoint, forwarded_port) = match target {
            AppTarget::Local(root) => (root, "workspace", None),
            AppTarget::Tunnel {
                credential_root,
                forwarded_port,
            } => (credential_root, "app-tunnel", Some(forwarded_port)),
        };
        self.1.set("record_invalid");
        let name = Record::filename(endpoint)?;
        let record = Record::decode(&record_native::read(root, &name)?)?;
        self.1.set("protocol_incompatible");
        let profile = record.semantic_profile()?;
        record.selected(endpoint, &profile)?;
        if !record.supports_execution() {
            return Err(());
        }
        let port = forwarded_port.map_or_else(|| record.port(), NonZeroU16::get);
        Ok((
            record,
            profile,
            SocketAddr::from((Ipv4Addr::LOCALHOST, port)),
        ))
    }

    /// Issue one Workspace request without acquiring a Mux attachment.
    pub fn workspace(
        &self,
        target: AppTarget<'_>,
        timeout: Duration,
        request: WorkspaceRequest<'_>,
    ) -> Result<WorkspaceResult, ()> {
        self.request_once(target, timeout, false, |channel, hello| {
            if let WorkspaceRequest::Preview { instance, .. }
            | WorkspaceRequest::LogicalPreview { instance, .. } = &request
            {
                if *instance != hello.service_instance_id {
                    return Ok(WorkspaceResult::Rejected("instance_changed".into()));
                }
            }
            workspace::workspace_request(channel, request)
        })
    }

    /// Read a Workspace's model choices without opening it or acquiring an attachment.
    pub fn workspace_models(
        &self,
        target: AppTarget<'_>,
        timeout: Duration,
        path: Option<&str>,
        workspace_id: Option<&str>,
        model_id: Option<&str>,
    ) -> Result<ModelControlResult, ()> {
        // A draft's model-specific preview needs the same reasoning
        // negotiation as an attached session. The plain catalog stays legacy-compatible.
        self.request_once(target, timeout, model_id.is_some(), |channel, _| {
            let mut payload = serde_json::json!({"path": path});
            if let Some(id) = workspace_id {
                payload["workspaceId"] = serde_json::json!(id);
            }
            if let Some(id) = model_id {
                payload["modelId"] = serde_json::json!(id);
            }
            let response = attachment::request(channel, "workspace/models", "1", payload)?;
            attachment::decode_model_result(&response.result_type, &response.result)
        })
    }

    pub fn instance(&self, target: AppTarget<'_>, timeout: Duration) -> Result<String, ()> {
        self.request_once(target, timeout, false, |_, hello| {
            Ok(hello.service_instance_id.clone())
        })
    }

    /// Match one bounded directory page without attaching or changing the active Mux.
    #[cfg(feature = "frontend")]
    pub fn search_sessions(
        &self,
        target: AppTarget<'_>,
        timeout: Duration,
        query: &str,
        ids: &[serde_json::Value],
    ) -> Result<serde_json::Value, ()> {
        if !(1..=8).contains(&ids.len()) || query.chars().count() > 128 || query.trim().is_empty() {
            return Err(());
        }
        self.request_once(target, timeout, false, |channel, _| {
            let page = serde_json::json!({"query": query, "sessionIds": ids});
            let response = attachment::request(channel, "mux/list", "1", page)?;
            if response.result_type != "muxList" {
                return Err(());
            }
            let result: serde_json::Value =
                serde_json::from_str(response.result.get()).map_err(|_| ())?;
            let hits = result["matches"].as_array().ok_or(())?;
            if !result["complete"].is_boolean()
                || hits.iter().any(|id| !id.is_string() || !ids.contains(id))
            {
                return Err(());
            }
            Ok(result)
        })
    }

    pub fn muxes(
        &self,
        target: AppTarget<'_>,
        timeout: Duration,
    ) -> Result<Vec<serde_json::Value>, ()> {
        self.request_once(target, timeout, false, |channel, _| {
            let response = attachment::request(channel, "mux/list", "1", serde_json::json!({}))?;
            if response.result_type != "muxList" {
                return Err(());
            }
            #[derive(Deserialize)]
            #[serde(rename_all = "camelCase", deny_unknown_fields)]
            struct Directory {
                mux_spaces: Vec<serde_json::Value>,
            }
            let directory: Directory =
                serde_json::from_str(response.result.get()).map_err(|_| ())?;
            Ok(directory.mux_spaces)
        })
    }

    fn request_once<T>(
        &self,
        target: AppTarget<'_>,
        timeout: Duration,
        request_thinking: bool,
        operation: impl FnOnce(
            &mut transport_auth::Channel<DeadlineStream, DeadlineStream>,
            &Hello,
        ) -> Result<T, ()>,
    ) -> Result<T, ()> {
        let deadline = RequestDeadline::new(timeout)?;
        let attempt = self.0.begin()?;
        let (record, profile, address) = self.load_record(target)?;
        let (stream, _cancel, mut channel, hello) = open_channel(
            self,
            &record,
            &profile,
            address,
            &deadline,
            None,
            None,
            &attempt,
            request_thinking,
            false,
        )?;
        let result = operation(&mut channel, &hello);
        let _ = stream.shutdown(Shutdown::Both);
        attempt.apply(|| result)
    }

    #[allow(dead_code)] // One-shot contract probes do not use reconnect streaming.
    pub fn run(
        &self,
        options: ConnectionOptions<'_>,
        publish: &mut dyn FnMut(LiveInitialSnapshot) -> Result<(), ()>,
    ) -> Result<String, ()> {
        run_attempt(
            self,
            options,
            1,
            publish,
            &mut |_| unreachable!(),
            &mut |_| Ok(()),
            &mut || Ok(true),
        )
    }

    #[allow(dead_code)] // One-shot contract probes do not use reconnect streaming.
    pub fn run_stream(
        &self,
        options: ConnectionOptions<'_>,
        connection_epoch: u64,
        publish_initial: &mut dyn FnMut(LiveInitialSnapshot) -> Result<(), ()>,
        publish_round: &mut dyn FnMut(LiveEventRound) -> Result<(), ()>,
        publish_control: &mut dyn FnMut(Option<attachment::ControlAuthority>) -> Result<(), ()>,
        continue_reading: &mut dyn FnMut() -> Result<bool, ()>,
    ) -> Result<String, ()> {
        run_attempt(
            self,
            options,
            connection_epoch,
            publish_initial,
            publish_round,
            publish_control,
            continue_reading,
        )
    }
}

fn process_controls<R: Read, W: Write>(
    session: &mut attachment::ReadSession,
    authority: &ControlAuthority,
    channel: &mut transport_auth::Channel<R, W>,
    commands: &Receiver<ControlCommand>,
) -> Result<(), ()> {
    loop {
        let command = match commands.try_recv() {
            Ok(command) => command,
            Err(TryRecvError::Empty) => return Ok(()),
            Err(TryRecvError::Disconnected) => return Err(()),
        };
        let request_id = session.next_control_request_id()?;
        let failed = match command {
            ControlCommand::CreateSession {
                workspace_scope,
                source_session_id,
                resume_session_id,
                composition_set,
                continuity_id,
                title,
                reply,
            } => {
                let result = authority.create_session(
                    channel,
                    source_session_id.as_deref(),
                    workspace_scope.as_ref(),
                    (
                        &continuity_id,
                        resume_session_id.as_deref(),
                        composition_set.as_deref(),
                    ),
                    &title,
                    &request_id,
                );
                let reconnect = matches!(result, Ok(CreateSessionResult::Accepted(_)) | Err(()));
                let _ = reply.send(result);
                reconnect
            }
            ControlCommand::CloseSession {
                mux_space_id,
                session_id,
                reply,
            } => {
                let result =
                    authority.close_session(channel, &mux_space_id, &session_id, &request_id);
                let reconnect = !matches!(result, Ok(false));
                let _ = reply.send(result);
                reconnect
            }
            ControlCommand::Submit {
                session_id,
                submission_id,
                text,
                resource_refs,
                reply,
            } => {
                let result = authority.submit(
                    channel,
                    &session_id,
                    &submission_id,
                    (&text, resource_refs),
                    &request_id,
                );
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::SessionOperation {
                session_id,
                operation,
                reply,
            } => {
                let reconcile = matches!(&operation, SessionOperation::Permissions { command } if command.is_empty());
                let result = authority.session_operation(
                    channel,
                    &session_id,
                    operation,
                    &request_id,
                    || session.next_control_request_id(),
                );
                if let (true, Ok(value)) = (reconcile, &result) {
                    if let Some(pending) = value["data"]["permissions"]["pending"].as_array() {
                        session.reconcile_approvals(channel, authority, &session_id, pending)?;
                    }
                }
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::Resource {
                session_id,
                query,
                reply,
            } => {
                let result = authority.resource(channel, &session_id, query, &request_id);
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::StartGoal {
                session_id,
                submission_id,
                reply,
            } => {
                let result =
                    authority.start_goal(channel, &session_id, &submission_id, &request_id);
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::FindSubmission {
                session_id,
                submission_id,
                reply,
            } => {
                let result =
                    authority.find_submission(channel, &session_id, &submission_id, &request_id);
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::Interrupt {
                session_id,
                execution_id,
                reply,
            } => {
                let result = authority.interrupt(channel, &session_id, &execution_id, &request_id);
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::CreateInteractiveGoal {
                session_id,
                target,
                reply,
            } => {
                let result =
                    authority.interactive_goal(channel, &session_id, Some(&target), &request_id);
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::ReadInteractiveGoalStatus { session_id, reply } => {
                let result = authority.interactive_goal(channel, &session_id, None, &request_id);
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::ControlInteractiveGoal {
                session_id,
                command,
                reply,
            } => {
                let result =
                    authority.control_interactive_goal(channel, &session_id, command, &request_id);
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::ReadInteractiveGoalRecovery { session_id, reply } => {
                let result = authority.interactive_goal_recovery(channel, &session_id, &request_id);
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::ReadInteractiveGoalReview {
                session_id,
                goal_id,
                reply,
            } => {
                let result =
                    authority.interactive_goal_review(channel, &session_id, &goal_id, &request_id);
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::SubmitInteractiveGoalReview {
                session_id,
                review,
                reply,
            } => {
                let result = authority.submit_interactive_goal_review(
                    channel,
                    &session_id,
                    review,
                    &request_id,
                );
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::ObserveGoalProgress {
                session_id,
                execution_id,
                reply,
            } => {
                let result =
                    authority.goal_progress(channel, &session_id, &execution_id, &request_id);
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::RespondInteraction {
                session_id,
                interaction_id,
                outcome,
                reply,
            } => {
                let result = if session.has_approval(&session_id, &interaction_id) {
                    authority.respond_interaction(
                        channel,
                        &session_id,
                        &interaction_id,
                        outcome,
                        &request_id,
                    )
                } else {
                    Ok(ControlResult::Rejected("operation_unavailable".to_owned()))
                };
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::ListModels { session_id, reply } => {
                let result = authority.models(channel, &session_id, &request_id);
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
            ControlCommand::SelectModel {
                session_id,
                model_id,
                thinking_level,
                reply,
            } => {
                let result = authority.select_model(
                    channel,
                    &session_id,
                    &model_id,
                    thinking_level.as_deref(),
                    &request_id,
                );
                let failed = result.is_err();
                let _ = reply.send(result);
                failed
            }
        };
        if failed {
            return Err(());
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn execution_hello_requires_exact_profile_version_and_lifetime() {
        let profile = "local-detachable-discovery-execution-managed/v2";
        let value = serde_json::json!({"profile":profile,"protocolVersion":"loushang.app/v1",
            "executionVersion":"loushang.execution/v1","serviceInstanceId":"host-1",
            "restartRecovery":false,"submissionRetention":"service_instance_lifetime"});
        assert!(validate_hello(&serde_json::to_vec(&value).unwrap(), profile).is_ok());
        for (field, bad) in [
            (
                "profile",
                serde_json::json!("local-detachable-execution/v1"),
            ),
            ("protocolVersion", serde_json::json!("loushang.app/v2")),
            (
                "executionVersion",
                serde_json::json!("loushang.execution/v2"),
            ),
            ("restartRecovery", serde_json::json!(true)),
            ("serviceInstanceId", serde_json::json!("")),
            ("submissionRetention", serde_json::json!("persistent")),
        ] {
            let mut changed = value.clone();
            changed[field] = bad;
            assert!(validate_hello(&serde_json::to_vec(&changed).unwrap(), profile).is_err());
        }
        let mut bytes = serde_json::to_vec(&value).unwrap();
        bytes.push(b' ');
        assert!(validate_hello(&bytes, profile).is_err());
    }

    #[test]
    fn initial_snapshot_never_serializes_attachment_authority() {
        let value = serde_json::to_value(LiveInitialSnapshot {
            connection_epoch: "1".into(),
            service_instance_id: "service-1".into(),
            mux_space: serde_json::json!({"muxSpaceId":"mux-1","members":[]}),
            sessions: vec![],
        })
        .unwrap();
        let text = value.to_string();
        assert!(!text.contains("attachmentId"));
        assert!(!text.contains("controllerGeneration"));
    }
}
#[cfg(feature = "frontend")]
pub(crate) mod client_directory;
