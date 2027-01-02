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
    Status,
    Stop,
}

struct Display {
    last_seen: Instant,
    value: Value,
    stopped: bool,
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
    display: Shared,
    handle: std::thread::JoinHandle<()>,
}

#[derive(Default)]
pub(crate) struct Activity(Mutex<Option<Worker>>);

impl Activity {
    pub(crate) fn stop(&self) {
        if let Ok(slot) = self.0.lock() {
            if let Some(worker) = slot.as_ref() {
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
    if slot
        .as_ref()
        .is_some_and(|worker| worker.handle.is_finished())
    {
        let _ = slot.take().unwrap().handle.join();
    }
    if matches!(request, Action::Status | Action::Stop) {
        let worker = slot.as_ref().filter(|w| w.id == id).ok_or(())?;
        let mut view = worker.display.lock().map_err(|_| ())?;
        if matches!(request, Action::Stop) || !view.active() {
            view.stop();
            return Ok(Value::Null);
        }
        view.last_seen = Instant::now();
        return Ok(view.value.clone());
    }
    if slot.is_some() {
        return Err(());
    }
    let display = Arc::new(Mutex::new(Display {
        last_seen: Instant::now(),
        value: json!({"phase":"connecting"}),
        stopped: false,
    }));
    let copy = display.clone();
    let handle = std::thread::Builder::new()
        .name("activity-pair".into())
        .spawn(move || {
            let _ = run(app, request, &copy);
            if let Ok(mut value) = copy.lock() {
                value.stop();
            }
        })
        .map_err(|_| ())?;
    *slot = Some(Worker {
        id,
        display,
        handle,
    });
    Ok(json!({"phase":"connecting"}))
}
