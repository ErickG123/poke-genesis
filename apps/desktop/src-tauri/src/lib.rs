mod backend;

use backend::BackendSupervisor;
use serde_json::{Value, json};
use tauri::{Manager, State};
#[tauri::command]
fn backend_health(state: State<'_, BackendSupervisor>) -> Result<Value, String> {
    state.rpc("system.heartbeat", json!({}))
}

#[tauri::command]
fn session_start(state: State<'_, BackendSupervisor>) -> Result<Value, String> {
    state.rpc("session.start", json!({}))
}

#[tauri::command]
fn session_action(
    button_mask: u16,
    hold_frames: u32,
    action_id: String,
    state: State<'_, BackendSupervisor>,
) -> Result<Value, String> {
    state.rpc(
        "session.action",
        json!({
            "button_mask": button_mask, "hold_frames": hold_frames, "action_id": action_id,
        }),
    )
}

#[tauri::command]
fn session_pause(state: State<'_, BackendSupervisor>) -> Result<Value, String> {
    state.rpc("session.pause", json!({}))
}

#[tauri::command]
fn session_resume(state: State<'_, BackendSupervisor>) -> Result<Value, String> {
    state.rpc("session.resume", json!({}))
}

#[tauri::command]
fn session_stop(state: State<'_, BackendSupervisor>) -> Result<Value, String> {
    state.rpc("session.stop", json!({}))
}

#[tauri::command]
fn backend_cancel(state: State<'_, BackendSupervisor>) -> Result<Value, String> {
    state.cancel()
}

pub fn run() {
    let app = tauri::Builder::default()
        .setup(|app| {
            app.manage(BackendSupervisor::new(app.handle().clone()));
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            backend_health,
            session_start,
            session_action,
            session_pause,
            session_resume,
            session_stop,
            backend_cancel,
        ])
        .build(tauri::generate_context!())
        .expect("error while building PokéGenesis desktop application");

    app.run(|handle, event| {
        if let tauri::RunEvent::Exit = event
            && let Some(supervisor) = handle.try_state::<BackendSupervisor>()
        {
            supervisor.shutdown();
        }
    });
}
