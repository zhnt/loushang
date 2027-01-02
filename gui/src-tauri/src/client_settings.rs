//! Desktop connection selection and transport. AppHost owns management and sessions.
use crate::connection_directory::Directory;
use loushang_app_client::frontend::Backend;
use serde::Deserialize;
use serde_json::{json, Value};
use std::num::NonZeroU16;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;
use tauri::{AppHandle, Manager};

const SETTINGS_ERROR: &str = "settings_unavailable";
type Result<T> = std::result::Result<T, &'static str>;

#[derive(Deserialize)]
#[serde(tag = "operation", deny_unknown_fields)]
pub(crate) enum Request {
    #[serde(rename = "connections/list")]
    List,
    #[serde(rename = "connections/select")]
    Select {
        #[serde(rename = "connectionId")]
        id: String,
    },
    #[serde(rename = "host/request")]
    ToHost {
        #[serde(rename = "connectionId")]
        id: String,
        request: Value,
    },
    #[serde(rename = "remote-call")]
    ToSelected { request: Value },
    #[serde(rename = "environment")]
    Environment,
}

enum Routed {
    Settings(Value),
    AppServer {
        root: PathBuf,
        id: String,
        tunnel: Option<NonZeroU16>,
        body: Value,
        environment: bool,
    },
}

fn route(root: &Path, request: Request) -> Result<Routed> {
    match request {
        Request::List => {
            Directory::read(root).map(|directory| Routed::Settings(directory.listing()))
        }
        Request::Select { id } => Directory::select(root, &id).map(Routed::Settings),
        Request::ToHost { id, request } => Directory::read(root)
            .and_then(|directory| forward(root, &directory, &id, request, false)),
        Request::ToSelected { request } => {
            let directory = Directory::read(root)?;
            forward(root, &directory, directory.selected(), request, false)
        }
        Request::Environment => {
            let directory = Directory::read(root)?;
            forward(
                root,
                &directory,
                directory.selected(),
                json!({ "operation": "environment" }),
                true,
            )
        }
    }
}

fn forward(
    root: &Path,
    directory: &Directory,
    id: &str,
    body: Value,
    environment: bool,
) -> Result<Routed> {
    Ok(Routed::AppServer {
        root: root.to_path_buf(),
        id: id.to_owned(),
        tunnel: directory.tunnel_port(id)?,
        body,
        environment,
    })
}

pub(crate) fn application_root(app: &AppHandle) -> Result<PathBuf> {
    let home = || app.path().home_dir().map_err(|_| SETTINGS_ERROR);
    let Some(path) = std::env::var_os("LOUSHANG_HOME").filter(|value| !value.is_empty()) else {
        return Ok(home()?.join(".loushang"));
    };
    let path = PathBuf::from(path);
    if let Ok(suffix) = path.strip_prefix("~") {
        return Ok(home()?.join(suffix));
    }
    std::path::absolute(path).map_err(|_| SETTINGS_ERROR)
}

fn workspace_error(creating: bool, code: &str) -> &'static str {
    if !creating {
        return "connection_failed";
    }
    match code {
        "invalid_request" => "invalid_request",
        "not_found" => "not_found",
        "already_exists" => "already_exists",
        "permission_denied" => "permission_denied",
        "workspace_registration_failed" => "workspace_registration_failed",
        "operation_unavailable" => "operation_unavailable",
        "cleanup_incomplete" => "cleanup_incomplete",
        _ => "connection_failed",
    }
}

pub(crate) fn backend(root: &Path) -> &'static Backend {
    static BACKEND: OnceLock<Backend> = OnceLock::new();
    BACKEND.get_or_init(|| {
        let backend = Backend::new(root.to_owned()).with_service_management();
        #[cfg(target_os = "linux")]
        if std::env::var("LOUSHANG_SERVICE_ACTIVITY").as_deref() == Ok("1") {
            return backend.with_service_activity();
        }
        backend
    })
}

fn web_executable() -> Result<PathBuf> {
    let name = if cfg!(windows) {
        "loushang-web.exe"
    } else {
        "loushang-web"
    };
    if let Some(binary) = std::env::var_os("LOUSHANG_GUI_WEB").filter(|path| !path.is_empty()) {
        return Ok(binary.into());
    }
    if tauri::is_dev() {
        return Ok(Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../web/target/debug")
            .join(name));
    }
    Ok(std::env::current_exe()
        .map_err(|_| SETTINGS_ERROR)?
        .with_file_name(name))
}

fn frontend_service_lease(root: &Path) -> Result<rusqlite::Connection> {
    let state = root.join("state");
    let mut directory = std::fs::DirBuilder::new();
    directory.recursive(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::DirBuilderExt;
        directory.mode(0o700);
    }
    directory.create(&state).map_err(|_| SETTINGS_ERROR)?;
    let lease = rusqlite::Connection::open(state.join("frontend-service.sqlite3"))
        .map_err(|_| SETTINGS_ERROR)?;
    lease
        .busy_timeout(std::time::Duration::from_secs(1))
        .map_err(|_| SETTINGS_ERROR)?;
    lease
        .execute_batch("BEGIN IMMEDIATE")
        .map_err(|_| "service_busy")?;
    Ok(lease)
}

pub(crate) fn web_command(root: &Path) -> Result<std::process::Command> {
    let mut command = std::process::Command::new(web_executable()?);
    command
        .env("LOUSHANG_HOME", root)
        .stdin(std::process::Stdio::null());
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        command.creation_flags(0x08000000);
    }
    Ok(command)
}

#[tauri::command]
pub(crate) async fn web_settings(app: AppHandle, settings: Option<Value>) -> Result<Value> {
    let root = application_root(&app)?;
    tauri::async_runtime::spawn_blocking(move || {
        let mut command = web_command(&root)?;
        let _lease;
        if let Some(settings) = settings {
            _lease = frontend_service_lease(&root)?;
            let running = backend(&root)
                .call(json!({"operation":"manage","action":"status"}))
                .is_ok_and(|result| result["state"] == "running");
            command.arg(if running {
                "--managed-apply-running"
            } else {
                "--managed-apply"
            });
            command.arg(settings.to_string());
        } else {
            command.arg("--settings");
        }
        let result = command.output().map_err(|_| "web_settings_unavailable")?;
        if !result.status.success() {
            return Err("web_settings_failed");
        }
        serde_json::from_slice(&result.stdout).map_err(|_| SETTINGS_ERROR)
    })
    .await
    .map_err(|_| SETTINGS_ERROR)?
}

#[tauri::command]
pub(crate) async fn pick_client_directory(
    app: AppHandle,
    window: tauri::WebviewWindow,
    connection_id: String,
    title: String,
    accept: String,
    cancel: String,
) -> Result<Option<Value>> {
    let root = application_root(&app)?;
    let port = Directory::read(&root)?.tunnel_port(&connection_id)?;
    let selected = crate::project_folder::pick_project_folder(window, title, accept, cancel)
        .await
        .map_err(|_| "operation_unavailable")?;
    let Some(selected) = selected else {
        return Ok(None);
    };
    tauri::async_runtime::spawn_blocking(move || {
        let chosen = std::fs::canonicalize(selected).map_err(|_| "resource_unavailable")?;
        let private = std::fs::canonicalize(&root).map_err(|_| SETTINGS_ERROR)?;
        if private.starts_with(&chosen) || chosen.starts_with(&private) {
            return Err("permission_denied");
        }
        let backend = backend(&root);
        let backend = match port {
            Some(port) => {
                backend.through_tunnel(root.join("app-tunnels").join(&connection_id), port)
            }
            None => backend.clone(),
        };
        backend
            .grant_client_directory(chosen)
            .map(Some)
            .map_err(|_| "resource_unavailable")
    })
    .await
    .map_err(|_| SETTINGS_ERROR)?
}

#[derive(Default)]
pub(crate) struct AttachmentFiles(std::sync::Mutex<Option<tempfile::TempDir>>);

#[tauri::command]
pub(crate) async fn open_text_attachment(app: AppHandle, name: String, text: String) -> Result<()> {
    use std::io::Write;
    if text.len() > 1024 * 1024 || text.contains('\0') {
        return Err("open_failed");
    }
    tauri::async_runtime::spawn_blocking(move || {
        let state = app.state::<AttachmentFiles>();
        let path = {
            let mut current = state.0.lock().map_err(|_| "open_failed")?;
            if current.is_none() {
                *current = Some(tempfile::tempdir().map_err(|_| "open_failed")?);
            }
            let directory = current.as_ref().ok_or("open_failed")?;
            let name: String = name
                .chars()
                .take(48)
                .map(|c| {
                    if c.is_alphanumeric() || matches!(c, '.' | '-' | '_') {
                        c
                    } else {
                        '_'
                    }
                })
                .collect();
            // Treat source attachments as text even when their original name is executable.
            let mut file = tempfile::Builder::new()
                .prefix("loushang-")
                .suffix(&format!("-{name}.txt"))
                .tempfile_in(directory)
                .map_err(|_| "open_failed")?;
            file.write_all(text.as_bytes()).map_err(|_| "open_failed")?;
            let (file, path) = file.keep().map_err(|_| "open_failed")?;
            drop(file);
            path
        };
        let result = open_as_text(&path);
        if result.is_err() {
            let _ = std::fs::remove_file(path);
        }
        result
    })
    .await
    .map_err(|_| "open_failed")?
}

#[cfg(target_os = "linux")]
fn open_as_text(path: &Path) -> Result<()> {
    use gtk::gio::{self, prelude::AppInfoExt};

    let editor = gio::AppInfo::default_for_type("text/plain", false).ok_or("open_failed")?;
    editor
        .launch(&[gio::File::for_path(path)], None::<&gio::AppLaunchContext>)
        .map_err(|_| "open_failed")
}

#[cfg(not(target_os = "linux"))]
fn open_as_text(path: &Path) -> Result<()> {
    open_in_desktop(path)
}

async fn dispatch(routed: Routed) -> Result<Value> {
    match routed {
        Routed::Settings(value) => Ok(value),
        Routed::AppServer {
            root,
            id,
            tunnel,
            body,
            environment,
        } => {
            let backend = backend(&root);
            let backend = if let Some(port) = tunnel {
                backend.through_tunnel(root.join("app-tunnels").join(&id), port)
            } else {
                backend.clone()
            };
            let editing_workspace = body["operation"] == "workspace"
                && matches!(
                    body["action"].as_str(),
                    Some(
                        "create"
                            | "create-workspace"
                            | "rename-workspace"
                            | "delete-workspace"
                            | "delete-workspace-with-history"
                            | "add-path"
                            | "remove-path"
                            | "update-path"
                            | "set-default-path"
                    )
                );
            let inspecting_workspace =
                body["operation"] == "workspace" && body["action"] == "inspect";
            let previewing_workspace =
                body["operation"] == "workspace" && body["action"] == "preview";
            if body["operation"] == "open-project-path" {
                if tunnel.is_some() || id != "local" {
                    return Err("operation_unavailable");
                }
                return tauri::async_runtime::spawn_blocking(move || {
                    open_project_path(&backend, &body)
                })
                .await
                .map_err(|_| SETTINGS_ERROR)?;
            }
            let mut value = tauri::async_runtime::spawn_blocking(move || backend.call(body))
                .await
                .map_err(|_| SETTINGS_ERROR)?
                .map_err(|code| {
                    if inspecting_workspace && code == "workspace_inspection_unavailable" {
                        "workspace_inspection_unavailable"
                    } else if previewing_workspace {
                        match code.as_str() {
                            "not_found" => "not_found",
                            "permission_denied" => "permission_denied",
                            "invalid_request" => "invalid_request",
                            "instance_changed" => "instance_changed",
                            "workspace_preview_binary" => "workspace_preview_binary",
                            "workspace_preview_too_large" => "workspace_preview_too_large",
                            _ => "workspace_preview_unavailable",
                        }
                    } else {
                        workspace_error(editing_workspace, &code)
                    }
                })?;
            if environment {
                value
                    .as_object_mut()
                    .ok_or(SETTINGS_ERROR)?
                    .insert("connectionId".into(), json!(id));
            }
            Ok(value)
        }
    }
}

fn open_project_path(backend: &Backend, body: &Value) -> Result<Value> {
    let workspace = body["workspace"].as_str().ok_or("invalid_request")?;
    let fingerprint = body["fingerprint"].as_str().ok_or("invalid_request")?;
    let logical = workspace.len() == 32
        && workspace
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte));
    let request = if workspace != "@temporary" {
        json!({"operation":"workspace","action":"inspect","path": workspace,"fingerprint": fingerprint})
    } else {
        json!({"operation":"workspace","action":"list"})
    };
    let workspaces = backend.call(request).map_err(|_| "workspace_unavailable")?;
    let mut admitted = workspaces["workspaces"]
        .as_array()
        .into_iter()
        .flatten()
        .filter(|row| {
            (logical || workspace == "@temporary" || row["path"] == workspace)
                && row["scope"] == "cwd"
                && row["scopeFingerprint"] == fingerprint
        });
    let root = admitted
        .next()
        .and_then(|row| row["path"].as_str())
        .ok_or("workspace_unavailable")?;
    if admitted.next().is_some() {
        return Err("workspace_unavailable");
    }
    let relative = match body.get("file") {
        Some(Value::String(file)) => Some(file.as_str()),
        None | Some(Value::Null) => None,
        _ => return Err("invalid_request"),
    };
    let (path, missing) = resolve_project_path(Path::new(root), relative)?;
    if path.is_dir() {
        open_in_desktop(&path)?;
    } else {
        reveal_file(&path).or_else(|_| open_in_desktop(path.parent().ok_or("open_failed")?))?;
    }
    Ok(json!({ "fileMissing": missing }))
}

fn resolve_project_path(workspace: &Path, relative: Option<&str>) -> Result<(PathBuf, bool)> {
    use std::io::ErrorKind;
    use std::path::Component;

    if !workspace.is_absolute() {
        return Err("invalid_request");
    }
    let root = workspace.canonicalize().map_err(|_| "not_found")?;
    if !root.is_dir() {
        return Err("not_found");
    }
    let Some(relative) = relative else {
        return Ok((root, false));
    };
    if relative.is_empty()
        || relative.len() > 4096
        || relative.chars().any(|c| c.is_control() || c == ':')
    {
        return Err("invalid_request");
    }
    let portable = relative.replace('\\', "/");
    let relative = Path::new(&portable);
    if !relative
        .components()
        .all(|part| matches!(part, Component::Normal(_) | Component::CurDir))
    {
        return Err("invalid_request");
    }
    let requested = root.join(relative);
    for (index, candidate) in requested.ancestors().enumerate() {
        if !candidate.starts_with(&root) {
            break;
        }
        match candidate.canonicalize() {
            Ok(path)
                if path.starts_with(&root) && (path.is_dir() || (index == 0 && path.is_file())) =>
            {
                return Ok((path, index > 0));
            }
            Ok(_) => return Err("operation_unavailable"),
            Err(error) if error.kind() == ErrorKind::NotFound => continue,
            Err(_) => return Err("operation_unavailable"),
        }
    }
    Err("not_found")
}

#[cfg(target_os = "linux")]
fn reveal_file(path: &Path) -> Result<()> {
    use gtk::gio::{self, prelude::FileExt};
    use gtk::glib::variant::ToVariant;

    let uri = gio::File::for_path(path).uri().to_string();
    if let Ok(bus) = gio::bus_get_sync(gio::BusType::Session, None::<&gio::Cancellable>) {
        let parameters = (vec![uri], "").to_variant();
        if bus
            .call_sync(
                Some("org.freedesktop.FileManager1"),
                "/org/freedesktop/FileManager1",
                "org.freedesktop.FileManager1",
                "ShowItems",
                Some(&parameters),
                None,
                gio::DBusCallFlags::NONE,
                2000,
                None::<&gio::Cancellable>,
            )
            .is_ok()
        {
            return Ok(());
        }
    }
    Err("open_failed")
}

#[cfg(target_os = "macos")]
fn reveal_file(path: &Path) -> Result<()> {
    std::process::Command::new("open")
        .arg("-R")
        .arg(path)
        .status()
        .ok()
        .filter(|status| status.success())
        .map(|_| ())
        .ok_or("open_failed")
}

#[cfg(target_os = "windows")]
fn reveal_file(path: &Path) -> Result<()> {
    use std::os::windows::process::CommandExt;
    let mut argument = std::ffi::OsString::from("/select,\"");
    argument.push(shell_path(path));
    argument.push("\"");
    let system_root = std::env::var_os("SystemRoot").ok_or("open_failed")?;
    std::process::Command::new(Path::new(&system_root).join("explorer.exe"))
        .raw_arg(argument)
        .spawn()
        .map(|_| ())
        .map_err(|_| "open_failed")
}

#[cfg(not(any(target_os = "linux", target_os = "macos", target_os = "windows")))]
fn reveal_file(_path: &Path) -> Result<()> {
    Err("open_failed")
}

#[cfg(target_os = "windows")]
fn shell_path(path: &Path) -> std::ffi::OsString {
    use std::os::windows::ffi::{OsStrExt, OsStringExt};
    let path: Vec<u16> = path.as_os_str().encode_wide().collect();
    let verbatim_prefix = [b'\\' as u16, b'\\' as u16, b'?' as u16, b'\\' as u16];
    if path.starts_with(&verbatim_prefix) && path.get(5) == Some(&(b':' as u16)) {
        std::ffi::OsString::from_wide(&path[verbatim_prefix.len()..])
    } else {
        std::ffi::OsString::from_wide(&path)
    }
}

#[cfg(target_os = "windows")]
pub(crate) fn open_in_desktop(path: &Path) -> Result<()> {
    use std::os::windows::ffi::OsStrExt;
    use windows::core::{w, PCWSTR};
    use windows::Win32::UI::Shell::ShellExecuteW;

    // ShellExecute expects the usual drive-path spelling for shell associations.
    let mut path: Vec<u16> = shell_path(path).encode_wide().collect();
    path.push(0);
    let result = unsafe {
        ShellExecuteW(
            None,
            w!("open"),
            PCWSTR(path.as_ptr()),
            PCWSTR::null(),
            PCWSTR::null(),
            windows::Win32::UI::WindowsAndMessaging::SW_SHOWNORMAL,
        )
    };
    if result.0 as isize <= 32 {
        Err("open_failed")
    } else {
        Ok(())
    }
}

#[cfg(target_os = "linux")]
fn open_in_desktop(path: &Path) -> Result<()> {
    use gtk::gio::{self, prelude::FileExt};

    let uri = gio::File::for_path(path).uri();
    gio::AppInfo::launch_default_for_uri(&uri, None::<&gio::AppLaunchContext>)
        .map_err(|_| "open_failed")
}

#[cfg(not(any(target_os = "linux", target_os = "windows")))]
fn open_in_desktop(path: &Path) -> Result<()> {
    let status = std::process::Command::new("open").arg(path).status();
    if status.is_ok_and(|status| status.success()) {
        Ok(())
    } else {
        Err("open_failed")
    }
}

#[tauri::command]
pub(crate) async fn client_settings(app: AppHandle, request: Request) -> Result<Value> {
    let root = application_root(&app)?;
    let routed = tauri::async_runtime::spawn_blocking(move || route(&root, request))
        .await
        .map_err(|_| SETTINGS_ERROR)??;
    dispatch(routed).await
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn project_file_reveal_resolves_the_file_or_nearest_workspace_folder() {
        let root = tempfile::tempdir().unwrap();
        let project = root.path().join("workspace");
        std::fs::create_dir(&project).unwrap();
        let reports = project.join("reports");
        std::fs::create_dir(&reports).unwrap();
        let doc = reports.join("index.html");
        std::fs::write(&doc, "<h1>Dashboard</h1>").unwrap();
        let outside = root.path().join("external.html");
        std::fs::write(&outside, "<h1>Outside</h1>").unwrap();

        assert_eq!(
            resolve_project_path(&project, Some(r"./reports\index.html")).unwrap(),
            (doc.canonicalize().unwrap(), false)
        );
        assert_eq!(
            resolve_project_path(&project, Some("reports/")).unwrap(),
            (reports.canonicalize().unwrap(), false)
        );
        assert_eq!(
            resolve_project_path(&project, Some("../external.html")),
            Err("invalid_request")
        );
        assert_eq!(
            resolve_project_path(&project, Some("reports/missing/deeper.html")).unwrap(),
            (reports.canonicalize().unwrap(), true)
        );
        assert_eq!(
            resolve_project_path(&project, Some("index.html")).unwrap(),
            (project.canonicalize().unwrap(), true)
        );
        #[cfg(unix)]
        {
            std::os::unix::fs::symlink(outside, project.join("link.html")).unwrap();
            assert_eq!(
                resolve_project_path(&project, Some("link.html")),
                Err("operation_unavailable")
            );
            std::os::unix::fs::symlink(root.path(), project.join("outside")).unwrap();
            assert_eq!(
                resolve_project_path(&project, Some("outside/missing.html")),
                Err("operation_unavailable")
            );
        }
    }

    #[test]
    fn local_environment_does_not_start_a_web_listener() {
        let home = tempfile::tempdir().unwrap();
        let routed = route(home.path(), Request::Environment).unwrap();
        let result = tauri::async_runtime::block_on(dispatch(routed)).unwrap();
        assert_eq!(result["connectionId"], "local");
        assert_eq!(result["manageable"], false);
        assert!(!home.path().join("state/web").exists());
    }

    #[test]
    fn selected_tunnel_has_separate_preferences_and_no_web_dependency() {
        let home = tempfile::tempdir().unwrap();
        let root = home.path();
        let config = json!({ "version": 1, "defaultConnection": "office",
            "servers": [{ "id": "office", "tunnelPort": 24420 }] });
        std::fs::write(root.join("connections.json"), config.to_string()).unwrap();

        let routed = route(
            root,
            Request::ToSelected {
                request: json!({"operation":"remember-workspace", "workspace":"/remote"}),
            },
        )
        .unwrap();
        tauri::async_runtime::block_on(dispatch(routed)).unwrap();
        let routed = route(root, Request::Environment).unwrap();
        let result = tauri::async_runtime::block_on(dispatch(routed)).unwrap();
        assert_eq!(
            result,
            json!({"workspace":"/remote", "connectionId":"office",
                                  "supported":true, "manageable":false})
        );
        let routed = route(
            root,
            Request::ToSelected {
                request: json!({"operation":"manage", "action":"connect"}),
            },
        )
        .unwrap();
        let result = tauri::async_runtime::block_on(dispatch(routed)).unwrap();
        assert_eq!(
            result,
            json!({"state":"unknown", "errorCode":"record_invalid",
                                  "manageable":false})
        );
        assert!(!root.join("state/web").exists());
    }

    #[test]
    fn http_only_entries_do_not_supply_an_appserver_target() {
        let home = tempfile::tempdir().unwrap();
        let config = json!({ "version": 1, "defaultConnection": "office",
            "servers": [{ "id": "office", "webUrl": "http://127.0.0.1:1234" }] });
        std::fs::write(home.path().join("connections.json"), config.to_string()).unwrap();
        assert!(route(home.path(), Request::Environment).is_err());
    }
}
