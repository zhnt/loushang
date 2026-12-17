//! Desktop lifecycle preference for the locally managed AppHost.
use crate::client_settings::{application_root, backend};
use crate::connection_directory::{create_private_dirs, read_optional, write_document};
use serde_json::{json, Map, Value};
use std::path::{Path, PathBuf};
use std::sync::Mutex;
use tauri::AppHandle;

const SETTING: &str = "appHostFollowsDesktop";
const SETTINGS_ERROR: &str = "settings_unavailable";
static CONFIG: Mutex<()> = Mutex::new(());

fn preference(root: &Path, follow_desktop: Option<bool>) -> Result<bool, &'static str> {
    let _guard = CONFIG.lock().map_err(|_| SETTINGS_ERROR)?;
    let path = root.join("gui.json");
    let mut document = read_optional::<Map<String, Value>>(path.clone())?.unwrap_or_default();
    if let Some(enabled) = follow_desktop {
        document.insert(SETTING.into(), json!(enabled));
        create_private_dirs(root).map_err(|_| SETTINGS_ERROR)?;
        write_document(&path, &Value::Object(document)).map_err(|_| SETTINGS_ERROR)?;
        return Ok(enabled);
    }
    match document.get(SETTING) {
        None => Ok(false),
        Some(value) => value.as_bool().ok_or(SETTINGS_ERROR),
    }
}

#[tauri::command]
pub(crate) async fn local_apphost_settings(
    app: AppHandle,
    follow_desktop: Option<bool>,
) -> Result<bool, &'static str> {
    let root = application_root(&app)?;
    tauri::async_runtime::spawn_blocking(move || preference(&root, follow_desktop))
        .await
        .map_err(|_| SETTINGS_ERROR)?
}

pub(crate) fn enabled_root(app: &AppHandle) -> Option<PathBuf> {
    match application_root(app)
        .and_then(|root| preference(&root, None).map(|enabled| enabled.then_some(root)))
    {
        Ok(root) => root,
        Err(error) => {
            eprintln!("Unable to read local AppHost lifecycle preference: {error}");
            None
        }
    }
}

pub(crate) fn set_running(root: &Path, running: bool) -> bool {
    match backend(root).set_local_service_running(running) {
        Ok(()) => true,
        Err(error) => {
            let action = if running { "start" } else { "stop" };
            // 增强错误诊断：包含 Host 当前状态和错误详情
            let status_info = backend(root)
                .call(json!({"operation": "manage", "action": "status"}))
                .ok()
                .map(|status| format!(", current_state={}", status["state"]))
                .unwrap_or_else(|_| String::new());
            eprintln!(
                "Unable to {action} the local AppHost: {error}{}. Root: {:?}",
                status_info, root
            );
            false
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn defaults_to_off_and_persists_changes_without_replacing_other_preferences() {
        let home = tempfile::tempdir().unwrap();
        let root = home.path().join(".loushang");
        let path = root.join("gui.json");
        assert_eq!(preference(&root, None), Ok(false));
        assert!(!root.exists());

        assert_eq!(preference(&root, Some(true)), Ok(true));
        assert_eq!(preference(&root, None), Ok(true));
        write_document(&path, &json!({ SETTING: true, "anotherSetting": 42 })).unwrap();
        assert_eq!(preference(&root, Some(false)), Ok(false));
        assert_eq!(preference(&root, None), Ok(false));
        assert_eq!(
            read_optional::<Value>(path).unwrap(),
            Some(json!({ SETTING: false, "anotherSetting": 42 }))
        );
    }
}
