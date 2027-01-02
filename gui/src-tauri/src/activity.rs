//! Main-window pairing only. No command is forwarded to the Host or browser.
use serde::Deserialize;
use serde_json::{json, Value};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

#[derive(Deserialize)]
#[serde(tag = "action", rename_all = "camelCase", deny_unknown_fields)]
pub(crate) enum Action {
    Watch,
    Share {
        code: String,
        #[serde(rename = "viewId")]
        view_id: String,
        workspace: String,
        epoch: String,
    },
    ServiceWatch,
    ServiceShare {
        code: String,
        #[serde(rename = "viewId")]
        view_id: String,
        workspace: String,
        epoch: String,
    },
    Confirm,
    Status,
    Stop,
}

struct Display {
    last_seen: Instant,
    value: Value,
    stopped: bool,
    confirmed: bool,
}
impl Display {
    fn active(&self) -> bool {
        !self.stopped && self.last_seen.elapsed() < Duration::from_secs(6)
    }
    fn stop(&mut self) {
        self.stopped = true;
        self.value = Value::Null;
    }
}

type Shared = Arc<Mutex<Display>>;
struct Worker {
    id: String,
    service: bool,
    receiver: bool,
    display: Shared,
    handle: std::thread::JoinHandle<()>,
}

#[derive(Default)]
pub(crate) struct Activity(Mutex<Vec<Worker>>);

impl Activity {
    pub(crate) fn stop(&self) {
        if let Ok(slot) = self.0.lock() {
            for worker in slot.iter() {
                if let Ok(mut view) = worker.display.lock() {
                    view.stop();
                }
            }
        }
    }
}

fn publish(state: &Shared, value: Value) {
    if let Ok(mut view) = state.lock() {
        if view.active() {
            view.value = value;
        }
    }
}

fn confirm(state: &Shared, pid: i32, until: Instant) -> bool {
    publish(state, json!({"phase":"confirm","pid":pid}));
    while Instant::now() < until {
        {
            let Ok(view) = state.lock() else { return false };
            if !view.active() {
                return false;
            }
            if view.confirmed {
                return true;
            }
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    false
}

fn run(app: tauri::AppHandle, action: Action, state: &Shared) -> std::io::Result<()> {
    let alive = || state.lock().is_ok_and(|s| s.active());
    match action {
        Action::Watch => loushang_app_client::observation::pairing::watch(
            alive,
            |code| publish(state, json!({"phase":"waiting","code":code})),
            |data| {
                publish(
                    state,
                    json!({"phase":"watching","cursors":data.iter().map(u64::to_string).collect::<Vec<_>>()}),
                )
            },
        ),
        Action::Share {
            code,
            view_id,
            workspace,
            epoch,
        } => {
            let denied = || std::io::Error::from(std::io::ErrorKind::PermissionDenied);
            let root = crate::client_settings::application_root(&app).map_err(|_| denied())?;
            crate::client_settings::backend(&root).share_activity(
                &view_id,
                &workspace,
                &epoch,
                &code,
                alive,
                |send| {
                    let mut view = state.lock().map_err(|_| denied())?;
                    if !view.active() {
                        return Err(denied());
                    }
                    send()?;
                    view.value = json!({"phase":"sharing"});
                    Ok(())
                },
            )
        }
        Action::ServiceWatch => loushang_app_client::observation::service::watch(
            alive,
            |code| publish(state, json!({"phase":"waiting","code":code})),
            |pid, until| confirm(state, pid, until),
            |data| {
                publish(
                    state,
                    json!({"phase":"watching","cursors":data.iter().map(u64::to_string).collect::<Vec<_>>()}),
                )
            },
        ),
        Action::ServiceShare {
            view_id,
            workspace,
            epoch,
            code,
        } => {
            let root = crate::client_settings::application_root(&app)
                .map_err(|_| std::io::ErrorKind::PermissionDenied)?;
            crate::client_settings::backend(&root).share_service_activity(
                loushang_app_client::frontend::activity::ServiceShare {
                    view_id: &view_id,
                    workspace: &workspace,
                    epoch: &epoch,
                    code: &code,
                },
                alive,
                |pid, until| confirm(state, pid, until),
                |pid| publish(state, json!({"phase":"sharing","pid":pid})),
            )
        }
        _ => unreachable!(),
    }
}

#[tauri::command]
pub(crate) fn pair_activity(
    app: tauri::AppHandle,
    window: tauri::WebviewWindow,
    state: tauri::State<'_, Activity>,
    id: String,
    request: Action,
) -> Result<Value, ()> {
    if window.label() != crate::windows::MAIN || id.len() != 36 {
        return Err(());
    }
    let mut slot = state.0.lock().map_err(|_| ())?;
    if matches!(request, Action::Status | Action::Stop | Action::Confirm) {
        let worker = slot.iter().find(|w| w.id == id).ok_or(())?;
        let mut view = worker.display.lock().map_err(|_| ())?;
        if matches!(request, Action::Stop) {
            if view.value["phase"] != "stopped" && view.value["phase"] != "disconnected" {
                view.stop();
                if worker.service {
                    view.value = json!({"phase":"stopping"});
                }
            }
        } else if matches!(request, Action::Confirm) {
            if !view.active() || view.value["phase"] != "confirm" {
                return Err(());
            }
            view.confirmed = true;
            view.value = json!({"phase":"connecting"});
        } else if !view.stopped && !view.active() {
            view.stop();
        }
        if !view.stopped {
            view.last_seen = Instant::now();
        }
        return Ok(view.value.clone());
    }
    slot.retain(|w| !w.handle.is_finished());
    let service = matches!(request, Action::ServiceWatch | Action::ServiceShare { .. });
    let receiver = matches!(request, Action::ServiceWatch | Action::Watch);
    if slot.len() >= 8
        || slot.iter().any(|w| {
            w.id == id
                || !service
                || !w.service
                || (receiver && w.receiver)
                || !w.display.lock().is_ok_and(|d| {
                    d.active() && matches!(d.value["phase"].as_str(), Some("sharing" | "watching"))
                })
        })
    {
        return Err(());
    }
    let display = Arc::new(Mutex::new(Display {
        last_seen: Instant::now(),
        value: json!({"phase":"connecting"}),
        stopped: false,
        confirmed: false,
    }));
    let copy = display.clone();
    let handle = std::thread::Builder::new()
        .name("activity-pair".into())
        .spawn(move || {
            let result = run(app, request, &copy);
            if let Ok(mut value) = copy.lock() {
                let stopped = value.stopped;
                value.stop();
                if service {
                    value.value = if stopped && result.is_ok() {
                        json!({"phase":"stopped"})
                    } else {
                        json!({"phase":"disconnected"})
                    };
                }
            }
        })
        .map_err(|_| ())?;
    slot.push(Worker {
        id,
        display,
        handle,
        service,
        receiver,
    });
    Ok(json!({"phase":"connecting"}))
}
