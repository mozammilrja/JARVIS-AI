//! Optional desktop controls. Never expose credentials to the orb.
use std::sync::atomic::{AtomicBool, Ordering};
use tauri::{
    menu::{Menu, MenuItem},
    tray::TrayIconBuilder,
    AppHandle, Emitter, Manager, WebviewUrl, WebviewWindow, WebviewWindowBuilder,
};

#[derive(Default)]
pub struct Mic(AtomicBool);

fn show(app: &AppHandle) {
    if let Some(main) = app.get_webview_window("main") {
        let _ = main.show();
        let _ = main.unminimize();
        let _ = main.set_focus();
    }
}

pub fn tray(app: &AppHandle) -> tauri::Result<()> {
    let toggle = MenuItem::with_id(app, "toggle", "Show / hide JARVIS", true, None::<&str>)?;
    let mic = MenuItem::with_id(app, "mute", "Mute microphone", true, None::<&str>)?;
    let stop = MenuItem::with_id(app, "stop", "Emergency Stop", true, None::<&str>)?;
    let quit = MenuItem::with_id(app, "quit", "Quit JARVIS", true, None::<&str>)?;
    let menu = Menu::with_items(app, &[&toggle, &mic, &stop, &quit])?;
    let mut builder = TrayIconBuilder::with_id("status").menu(&menu);
    if let Some(icon) = app.default_window_icon() {
        builder = builder.icon(icon.clone());
    }
    builder
        .on_menu_event(|app, event| match event.id().as_ref() {
            "toggle" => {
                if let Some(main) = app.get_webview_window("main") {
                    if main.is_visible().unwrap_or(false) {
                        let _ = main.emit("shell://mute", ());
                        let _ = main.hide();
                    } else {
                        show(app);
                    }
                }
            }
            "mute" => {
                let _ = app.emit_to("main", "shell://mute", ());
            }
            "stop" => {
                let _ = app.emit_to("main", "shell://stop", ());
                show(app);
            }
            "quit" => app.exit(0),
            _ => {}
        })
        .build(app)?;
    Ok(())
}

#[tauri::command]
pub fn microphone_indicator(window: WebviewWindow, active: bool) -> bool {
    if window.label() != "main" {
        return false;
    }
    let app = window.app_handle();
    app.state::<Mic>().0.store(active, Ordering::SeqCst);
    if let Some(tray) = app.tray_by_id("status") {
        let _ = tray.set_title(Some(if active { "● MIC" } else { "" }));
    }
    let _ = window.set_title(if active {
        "JARVIS • Microphone active"
    } else {
        "JARVIS"
    });
    let _ = app.emit_to("orb", "shell://mic", active);
    true
}

#[tauri::command]
pub fn mic_active(state: tauri::State<'_, Mic>) -> bool {
    state.0.load(Ordering::SeqCst)
}

#[tauri::command]
pub async fn show_orb(window: WebviewWindow) -> Result<(), String> {
    let app = window.app_handle();
    if window.label() == "orb" {
        show(app);
        return window.close().map_err(|e| e.to_string());
    }
    if let Some(orb) = app.get_webview_window("orb") {
        return orb.show().map_err(|e| e.to_string());
    }
    WebviewWindowBuilder::new(app, "orb", WebviewUrl::App("index.html#/orb".into()))
        .title("JARVIS Voice")
        .inner_size(132., 132.)
        .resizable(false)
        .decorations(false)
        .always_on_top(true)
        .transparent(true)
        .skip_taskbar(true)
        .build()
        .map_err(|e| e.to_string())?;
    Ok(())
}

fn probe() -> bool {
    use base64::{engine::general_purpose::STANDARD, Engine};
    let mut bytes = [0u8; 32];
    if getrandom::fill(&mut bytes).is_err() {
        return false;
    }
    let Ok(entry) = keyring::Entry::new("ai.jarvis.desktop.probe", &STANDARD.encode(&bytes[..16]))
    else {
        return false;
    };
    let value = STANDARD.encode(&bytes[16..]);
    if entry.set_password(&value).is_err() {
        return false;
    }
    let matched = entry.get_password().is_ok_and(|s| s == value);
    entry.delete_credential().is_ok() && matched
}

#[tauri::command]
pub async fn keyring_probe(window: WebviewWindow) -> bool {
    window.label() == "main"
        && tauri::async_runtime::spawn_blocking(probe)
            .await
            .unwrap_or(false)
}

#[cfg(test)]
mod tests {
    #[test]
    fn keyring_round_trip_when_requested() {
        if std::env::var_os("JARVIS_TEST_SECRET_SERVICE").is_some() {
            assert!(super::probe());
        }
    }
}
