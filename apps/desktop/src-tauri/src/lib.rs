//! JARVIS desktop shell: window + backend sidecar supervision. All privileged work
//! lives in the backend behind the ToolRegistry; the shell exposes exactly one IPC
//! command (`backend_session`) and no shell/fs/process plugins.

mod error;
mod sidecar;

use std::sync::Arc;
use std::time::Duration;

use tauri::{Emitter, Manager, RunEvent};

pub use error::ShellError;
pub use sidecar::{BackendSession, Supervisor};

const SESSION_WAIT: Duration = Duration::from_secs(60);

/// Returns `{port, token}` once the backend is ready. Delivered in memory only.
#[tauri::command]
async fn backend_session(
    state: tauri::State<'_, Arc<Supervisor>>,
) -> Result<BackendSession, ShellError> {
    let sup = Arc::clone(state.inner());
    tauri::async_runtime::spawn_blocking(move || sup.wait_session(SESSION_WAIT))
        .await
        .map_err(|e| ShellError::SpawnFailed(e.to_string()))?
}

pub fn run() {
    if sidecar::running_as_root() {
        eprintln!("JARVIS must not run as root.");
        std::process::exit(1);
    }

    let supervisor = Arc::new(Supervisor::default());
    let sup_setup = Arc::clone(&supervisor);
    let sup_exit = Arc::clone(&supervisor);

    let app = tauri::Builder::default()
        .manage(Arc::clone(&supervisor))
        .invoke_handler(tauri::generate_handler![backend_session])
        .setup(move |app| {
            match sidecar::resolve_backend() {
                Ok(cmd) => {
                    let handle = app.handle().clone();
                    sup_setup.start(cmd, move |event| {
                        if let Err(e) = handle.emit(event, ()) {
                            eprintln!("failed to emit {event}: {e}");
                        }
                    });
                }
                Err(e) => {
                    eprintln!("{e}");
                    sup_setup.fail(e);
                }
            }
            if let Some(win) = app.get_webview_window("main") {
                let _ = win.set_title("JARVIS");
            }
            Ok(())
        })
        .build(tauri::generate_context!());

    let app = match app {
        Ok(app) => app,
        Err(e) => {
            eprintln!("failed to build Tauri application: {e}");
            std::process::exit(1);
        }
    };

    app.run(move |_handle, event| {
        if let RunEvent::Exit = event {
            sup_exit.shutdown();
        }
    });
}
