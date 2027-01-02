//! Native presentation only. Host actions are routed to the existing GUI owner.
use crate::client_settings::{application_root, web_command};
use crate::web_link::{launch_web_url, parse_web_url};
use crate::windows::{activate, show_main_window, MAIN};
use serde::{Deserialize, Serialize};
use std::{collections::HashMap, sync::Mutex};
use tauri::{
    menu::{IsMenuItem, Menu, MenuItem, MenuItemKind, PredefinedMenuItem, Submenu},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
    App, AppHandle, Emitter, Manager,
};

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct TrayHost {
    id: String,
    label: String,
    service_label: String,
    enable: bool,
    reconnect: bool,
    start: bool,
    start_label: String,
    stop: bool,
    restart: bool,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct TrayProjection {
    revision: u32,
    user_name: String,
    current_label: String,
    show_label: String,
    web_label: String,
    manage_label: String,
    quit_label: String,
    enable_label: String,
    info_label: String,
    reconnect_label: String,
    stop_label: String,
    restart_label: String,
    web_url: Option<String>,
    web_local: bool,
    hosts: Vec<TrayHost>,
}

#[derive(Clone, Serialize)]
#[serde(rename_all = "camelCase")]
struct HostAction {
    revision: u32,
    host_id: String,
    action: String,
}

struct TrayState {
    root: Menu<tauri::Wry>,
    user: MenuItem<tauri::Wry>,
    current: MenuItem<tauri::Wry>,
    show: MenuItem<tauri::Wry>,
    web: MenuItem<tauri::Wry>,
    quit: MenuItem<tauri::Wry>,
    host_section: Mutex<Vec<MenuItemKind<tauri::Wry>>>,
    actions: Mutex<HashMap<String, HostAction>>,
    web_target: Mutex<Option<WebTarget>>,
}

#[derive(Clone)]
enum WebTarget {
    Local,
    Remote(tauri::Url),
}

fn local_web_url(app: &AppHandle) -> Option<tauri::Url> {
    let root = application_root(app).ok()?;
    let result = web_command(&root)
        .ok()?
        .arg("--managed-open")
        .output()
        .ok()?;
    if !result.status.success() {
        return None;
    }
    let state: serde_json::Value = serde_json::from_slice(&result.stdout).ok()?;
    parse_web_url(state["url"].as_str()?)
}

fn open_web(app: &AppHandle) {
    let target = app.state::<TrayState>().web_target.lock().unwrap().clone();
    let Some(target) = target else {
        return;
    };
    let app = app.clone();
    tauri::async_runtime::spawn_blocking(move || {
        let url = match target {
            WebTarget::Local => local_web_url(&app).ok_or("start_web_failed"),
            WebTarget::Remote(url) => Ok(url),
        };
        if let Err(error) = url.and_then(|url| launch_web_url(&url).map_err(|_| "open_web_failed"))
        {
            show_main_window(&app);
            let _ = app.emit_to(MAIN, "gui://tray-error", error);
        }
    });
}

fn apply(app: &AppHandle, projection: TrayProjection) -> tauri::Result<()> {
    let state = app.state::<TrayState>();
    state.user.set_text(projection.user_name)?;
    state.current.set_text(projection.current_label)?;
    state.show.set_text(projection.show_label)?;
    state.web.set_text(projection.web_label)?;
    state
        .quit
        .set_text(projection.quit_label.replace('&', "&&"))?;
    let web_target = if projection.web_local {
        Some(WebTarget::Local)
    } else {
        projection
            .web_url
            .as_deref()
            .and_then(parse_web_url)
            .map(WebTarget::Remote)
    };
    state.web.set_enabled(web_target.is_some())?;
    *state.web_target.lock().unwrap() = web_target;
    let hosts = Submenu::new(app, projection.manage_label, !projection.hosts.is_empty())?;
    let mut actions = HashMap::new();
    for (index, host) in projection.hosts.iter().enumerate() {
        let submenu = Submenu::new(app, &host.label, true)?;
        submenu.append(&MenuItem::new(
            app,
            &host.service_label,
            false,
            None::<&str>,
        )?)?;
        for (action, label, enabled) in [
            ("enable", &projection.enable_label, host.enable),
            ("info", &projection.info_label, true),
            ("reconnect", &projection.reconnect_label, host.reconnect),
            ("start", &host.start_label, host.start),
            ("stop", &projection.stop_label, host.stop),
            ("restart", &projection.restart_label, host.restart),
        ] {
            if action == "restart" && !host.restart {
                continue;
            }
            // Show only the applicable start/stop action, or both disabled if unknown.
            if (action == "start" && host.stop) || (action == "stop" && host.start) {
                continue;
            }
            let id = format!("tray-host-{}-{index}-{action}", projection.revision);
            submenu.append(&MenuItem::with_id(app, &id, label, enabled, None::<&str>)?)?;
            if enabled {
                actions.insert(
                    id,
                    HostAction {
                        revision: projection.revision,
                        host_id: host.id.clone(),
                        action: action.into(),
                    },
                );
            }
        }
        hosts.append(&submenu)?;
    }
    let section = vec![
        hosts.kind(),
        PredefinedMenuItem::separator(app)?.kind(),
        state.quit.kind(),
    ];
    let mut previous = state.host_section.lock().unwrap();
    for item in previous.iter() {
        state.root.remove(item)?;
    }
    for item in &section {
        state.root.append(item)?;
    }
    *previous = section;
    *state.actions.lock().unwrap() = actions;
    Ok(())
}

pub async fn sync_tray(app: AppHandle, projection: TrayProjection) -> Result<(), String> {
    if projection.hosts.len() > 128 {
        return Err("too_many_hosts".into());
    }
    if app.try_state::<TrayState>().is_none() {
        return Ok(());
    }
    let (sender, receiver) = std::sync::mpsc::channel();
    let handle = app.clone();
    app.run_on_main_thread(move || {
        let _ = sender.send(apply(&handle, projection).map_err(|error| error.to_string()));
    })
    .map_err(|error| error.to_string())?;
    tauri::async_runtime::spawn_blocking(move || {
        receiver.recv().map_err(|error| error.to_string())?
    })
    .await
    .map_err(|error| error.to_string())?
}

pub fn setup(app: &App) -> tauri::Result<()> {
    let product_name = &app.package_info().name;
    let menu_name = product_name.replace('&', "&&");
    let user = MenuItem::new(app, &menu_name, false, None::<&str>)?;
    let current = MenuItem::new(app, "未选择 Host / No Host selected", false, None::<&str>)?;
    let show = MenuItem::with_id(
        app,
        "tray-show",
        "显示窗口 / Show window",
        true,
        None::<&str>,
    )?;
    let web = MenuItem::with_id(app, "tray-web", "打开 Web / Open Web", false, None::<&str>)?;
    let quit = MenuItem::with_id(
        app,
        "tray-quit",
        format!("退出 / Quit {menu_name}"),
        true,
        None::<&str>,
    )?;
    let hosts = Submenu::new(app, "管理 Host / Manage Hosts", false)?;
    let quit_separator = PredefinedMenuItem::separator(app)?;
    let menu = Menu::with_items(
        app,
        &[
            &user,
            &PredefinedMenuItem::separator(app)?,
            &show,
            &web,
            &PredefinedMenuItem::separator(app)?,
            &current,
            &hosts,
            &quit_separator,
            &quit,
        ],
    )?;
    let mut builder = TrayIconBuilder::with_id("main-tray")
        .tooltip(product_name)
        .menu(&menu)
        .show_menu_on_left_click(false)
        .on_menu_event(|app, event| match event.id.as_ref() {
            "tray-show" => activate(app),
            "tray-web" => open_web(app),
            "tray-quit" => app.exit(0),
            id => {
                let action = app
                    .state::<TrayState>()
                    .actions
                    .lock()
                    .unwrap()
                    .get(id)
                    .cloned();
                if let Some(action) = action {
                    if matches!(action.action.as_str(), "info" | "stop" | "restart") {
                        show_main_window(app);
                    }
                    let _ = app.emit_to(MAIN, "gui://tray-host-action", action);
                }
            }
        })
        .on_tray_icon_event(|tray, event| {
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = event
            {
                activate(tray.app_handle());
            }
        });
    if let Some(icon) = app.default_window_icon() {
        builder = builder.icon(icon.clone());
    }
    builder.build(app)?;
    app.manage(TrayState {
        root: menu,
        user,
        current,
        show,
        web,
        quit: quit.clone(),
        host_section: Mutex::new(vec![hosts.kind(), quit_separator.kind(), quit.kind()]),
        actions: Mutex::default(),
        web_target: Mutex::default(),
    });
    if let Some(window) = app.get_webview_window(MAIN) {
        let handle = window.clone();
        window.on_window_event(move |event| {
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                // If hiding fails, retain the normal close path rather than trap the user.
                if handle.hide().is_ok() {
                    api.prevent_close();
                }
            }
        });
    }
    Ok(())
}
