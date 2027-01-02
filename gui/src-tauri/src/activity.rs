//! Only the main window owns desktop activity operations.
use loushang_app_client::frontend::activity::operations::Action;
pub(crate) use loushang_app_client::frontend::activity::operations::Activity;

#[tauri::command]
pub(crate) fn pair_activity(
    app: tauri::AppHandle,
    window: tauri::WebviewWindow,
    state: tauri::State<'_, Activity>,
    id: String,
    request: Action,
) -> Result<serde_json::Value, ()> {
    if window.label() != crate::windows::MAIN {
        return Err(());
    }
    let root = crate::client_settings::application_root(&app).map_err(|_| ())?;
    state.request(crate::client_settings::backend(&root).clone(), id, request)
}
