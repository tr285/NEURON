use std::fs::{self, OpenOptions};
use std::io::{Read, Write};
use std::net::TcpStream;
#[cfg(unix)]
use std::os::unix::process::CommandExt;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::time::{Duration, Instant};

use tauri::menu::{MenuBuilder, MenuItemBuilder, PredefinedMenuItem, SubmenuBuilder};
use tauri::{AppHandle, Manager, PhysicalPosition, PhysicalSize, RunEvent, State, WindowEvent};
use tauri_plugin_global_shortcut::{GlobalShortcutExt, Shortcut, ShortcutState};

struct ShortcutStateStore {
    current: Mutex<String>,
}

struct BackendProcessState {
    child: Mutex<Option<Child>>,
    managed_by_app: Mutex<bool>,
}

fn is_backend_healthy() -> bool {
    if let Ok(mut stream) = TcpStream::connect_timeout(
        &"127.0.0.1:8765".parse().unwrap(),
        Duration::from_millis(500),
    ) {
        let _ = stream.set_read_timeout(Some(Duration::from_millis(800)));
        let _ = stream.write_all(b"GET /api/v1/health HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n");
        let mut buf = [0u8; 128];
        if let Ok(n) = stream.read(&mut buf) {
            let head = String::from_utf8_lossy(&buf[..n]);
            return head.contains("200 OK");
        }
    }
    false
}

fn resolve_sidecar_path() -> Option<PathBuf> {
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            // Bundled NEURON.app/Contents/MacOS/neuron-backend
            let bundled = dir.join("neuron-backend");
            if bundled.is_file() {
                return Some(bundled);
            }
            let arch_bundled = dir.join("neuron-backend-aarch64-apple-darwin");
            if arch_bundled.is_file() {
                return Some(arch_bundled);
            }
        }
    }
    // Dev fallback relative to Cargo manifest
    let dev_bin = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("binaries")
        .join("neuron-backend-aarch64-apple-darwin");
    if dev_bin.is_file() {
        return Some(dev_bin);
    }
    None
}

fn spawn_backend_if_needed(app: &AppHandle) -> Result<bool, String> {
    if is_backend_healthy() {
        return Ok(false); // Reuse existing healthy backend
    }

    let sidecar = resolve_sidecar_path()
        .ok_or_else(|| "NEURON backend sidecar binary not found.".to_string())?;

    let app_data_dir = app
        .path()
        .app_data_dir()
        .unwrap_or_else(|_| PathBuf::from("/tmp/neuron-data"));
    let logs_dir = app_data_dir.join("logs");
    let _ = fs::create_dir_all(&logs_dir);

    let log_file = OpenOptions::new()
        .create(true)
        .append(true)
        .open(logs_dir.join("backend.log"))
        .map_err(|e| format!("Failed to open backend log: {}", e))?;
    let err_file = log_file
        .try_clone()
        .map_err(|e| format!("Failed to clone log handle: {}", e))?;

    let mut cmd = Command::new(&sidecar);
    cmd.env("NEURON_DATA_DIR", &app_data_dir)
        .env("NEURON_DB_PATH", app_data_dir.join("neuron.db"))
        .env("NEURON_HOST", "127.0.0.1")
        .env("NEURON_PORT", "8765")
        .env("NEURON_PARENT_PID", std::process::id().to_string())
        .stdout(Stdio::from(log_file))
        .stderr(Stdio::from(err_file));

    #[cfg(unix)]
    cmd.process_group(0);

    let child = cmd
        .spawn()
        .map_err(|e| format!("Failed to launch backend sidecar: {}", e))?;

    let state = app.state::<BackendProcessState>();
    if let Ok(mut guard) = state.child.lock() {
        *guard = Some(child);
    }
    if let Ok(mut mgr) = state.managed_by_app.lock() {
        *mgr = true;
    }

    // Wait for FastAPI health (up to 25s - backend has async startup tasks with 10s+15s timeouts)
    for attempt in 1..=100 {
        if is_backend_healthy() {
            eprintln!("[NEURON] Backend sidecar healthy after {} attempts", attempt);
            return Ok(true);
        }
        if attempt % 20 == 0 {
            eprintln!("[NEURON] Waiting for backend startup... ({}/100)", attempt);
        }
        std::thread::sleep(Duration::from_millis(250));
    }
    Err("Backend sidecar failed to become healthy within 25 seconds".to_string())
}

fn stop_owned_backend(app: &AppHandle) {
    if let Some(state) = app.try_state::<BackendProcessState>() {
        let is_managed = state.managed_by_app.lock().map(|g| *g).unwrap_or(false);
        if !is_managed {
            eprintln!("[NEURON] Backend not managed by app, skipping stop");
            return;
        }
        if let Ok(mut guard) = state.child.lock() {
            if let Some(mut child) = guard.take() {
                let pid = child.id();
                #[cfg(unix)]
                {
                    let pgid_arg = format!("-{}", pid);
                    // Send graceful SIGTERM to the entire sidecar process group
                    let _ = Command::new("/bin/kill").args(["-TERM", &pgid_arg]).output();

                    let deadline = Instant::now() + Duration::from_secs(5);
                    let mut exited = false;
                    while Instant::now() < deadline {
                        if let Ok(Some(_)) = child.try_wait() {
                            // Also verify no process remains in the process group
                            let alive = Command::new("/bin/kill")
                                .args(["-0", &pgid_arg])
                                .output()
                                .map(|o| o.status.success())
                                .unwrap_or(false);
                            if !alive {
                                exited = true;
                                break;
                            }
                        }
                        std::thread::sleep(Duration::from_millis(100));
                    }

                    if !exited {
                        eprintln!("[NEURON] Backend did not exit gracefully, sending SIGKILL");
                        let _ = Command::new("/bin/kill").args(["-KILL", &pgid_arg]).output();
                        let _ = child.kill();
                        let _ = child.wait();
                    } else {
                        eprintln!("[NEURON] Backend sidecar stopped gracefully");
                    }
                }
                #[cfg(not(unix))]
                {
                    let _ = child.kill();
                    let _ = child.wait();
                }
            }
        }
        if let Ok(mut mgr) = state.managed_by_app.lock() {
            *mgr = false;
        }
    }
}

fn window_state_path(app: &AppHandle) -> Option<PathBuf> {
    app.path()
        .app_data_dir()
        .ok()
        .map(|d| d.join("window-state.json"))
}

fn restore_window_state(app: &AppHandle) {
    if let (Some(win), Some(path)) = (app.get_webview_window("main"), window_state_path(app)) {
        if let Ok(raw) = fs::read_to_string(path) {
            if let Ok(val) = serde_json::from_str::<serde_json::Value>(&raw) {
                if let (Some(w), Some(h)) = (val["width"].as_u64(), val["height"].as_u64()) {
                    if w >= 960 && h >= 640 {
                        let _ = win.set_size(PhysicalSize::new(w as u32, h as u32));
                    }
                }
                if let (Some(x), Some(y)) = (val["x"].as_i64(), val["y"].as_i64()) {
                    let _ = win.set_position(PhysicalPosition::new(x as i32, y as i32));
                }
            }
        }
    }
}

fn save_window_state(app: &AppHandle) {
    if let (Some(win), Some(path)) = (app.get_webview_window("main"), window_state_path(app)) {
        if let (Ok(size), Ok(pos)) = (win.outer_size(), win.outer_position()) {
            if let Some(parent) = Path::new(&path).parent() {
                let _ = fs::create_dir_all(parent);
            }
            let data = serde_json::json!({
                "width": size.width,
                "height": size.height,
                "x": pos.x,
                "y": pos.y
            });
            let _ = fs::write(path, data.to_string());
        }
    }
}

fn show_or_focus_floating(app: &AppHandle) {
    if let Some(win) = app.get_webview_window("floating") {
        let is_vis = win.is_visible().unwrap_or(false);
        if !is_vis {
            let _ = win.show();
        }
        let _ = win.set_focus();
    }
}

#[tauri::command]
fn get_app_info(app: AppHandle) -> serde_json::Value {
    let data_dir = app
        .path()
        .app_data_dir()
        .map(|p| p.to_string_lossy().to_string())
        .unwrap_or_default();
    serde_json::json!({
        "name": "NEURON",
        "version": env!("CARGO_PKG_VERSION"),
        "platform": std::env::consts::OS,
        "arch": std::env::consts::ARCH,
        "app_data_dir": data_dir,
        "backend_healthy": is_backend_healthy()
    })
}

#[tauri::command]
fn restart_backend(app: AppHandle) -> Result<bool, String> {
    stop_owned_backend(&app);
    spawn_backend_if_needed(&app)
}

#[tauri::command]
fn toggle_floating_window(app: AppHandle) -> Result<bool, String> {
    let win = app
        .get_webview_window("floating")
        .ok_or_else(|| "Floating window not found".to_string())?;
    let visible = win.is_visible().map_err(|e| e.to_string())?;
    if visible {
        win.hide().map_err(|e| e.to_string())?;
        Ok(false)
    } else {
        win.show().map_err(|e| e.to_string())?;
        win.set_focus().map_err(|e| e.to_string())?;
        Ok(true)
    }
}

#[tauri::command]
fn set_floating_always_on_top(app: AppHandle, always_on_top: bool) -> Result<(), String> {
    let win = app
        .get_webview_window("floating")
        .ok_or_else(|| "Floating window not found".to_string())?;
    win.set_always_on_top(always_on_top)
        .map_err(|e| e.to_string())
}

#[tauri::command]
fn show_main_window(app: AppHandle) -> Result<(), String> {
    let win = app
        .get_webview_window("main")
        .ok_or_else(|| "Main window not found".to_string())?;
    win.show().map_err(|e| e.to_string())?;
    win.set_focus().map_err(|e| e.to_string())
}

#[tauri::command]
fn update_global_shortcut(
    app: AppHandle,
    store: State<'_, ShortcutStateStore>,
    shortcut: String,
) -> Result<String, String> {
    let parsed: Shortcut = shortcut
        .parse()
        .map_err(|e| format!("Invalid shortcut '{}': {}", shortcut, e))?;

    let mut guard = store.current.lock().map_err(|e| e.to_string())?;
    let previous = guard.clone();

    if let Ok(prev_sc) = previous.parse::<Shortcut>() {
        let _ = app.global_shortcut().unregister(prev_sc);
    }

    if let Err(err) = app.global_shortcut().register(parsed) {
        if let Ok(prev_sc) = previous.parse::<Shortcut>() {
            let _ = app.global_shortcut().register(prev_sc);
        }
        return Err(format!("Shortcut conflict or registration error: {}", err));
    }

    *guard = shortcut.clone();
    Ok(shortcut)
}

#[tauri::command]
fn pick_folder() -> Result<Option<String>, String> {
    let out = Command::new("osascript")
        .args(["-e", "POSIX path of (choose folder with prompt \"Select Project Folder for NEURON\")"])
        .output()
        .map_err(|e| e.to_string())?;
    if !out.status.success() {
        return Ok(None);
    }
    let path = String::from_utf8_lossy(&out.stdout).trim().to_string();
    Ok(if path.is_empty() { None } else { Some(path) })
}

#[tauri::command]
fn send_native_notification(title: String, body: String) -> Result<(), String> {
    let safe_title = title.replace('"', "'");
    let safe_body = body.replace('"', "'");
    let script = format!("display notification \"{}\" with title \"{}\"", safe_body, safe_title);
    Command::new("osascript")
        .args(["-e", &script])
        .output()
        .map_err(|e| e.to_string())?;
    Ok(())
}

#[tauri::command]
fn read_clipboard() -> Result<String, String> {
    let out = Command::new("pbpaste").output().map_err(|e| e.to_string())?;
    Ok(String::from_utf8_lossy(&out.stdout).to_string())
}

#[tauri::command]
fn write_clipboard(text: String) -> Result<(), String> {
    let mut child = Command::new("pbcopy")
        .stdin(Stdio::piped())
        .spawn()
        .map_err(|e| e.to_string())?;
    if let Some(stdin) = child.stdin.as_mut() {
        stdin.write_all(text.as_bytes()).map_err(|e| e.to_string())?;
    }
    let _ = child.wait();
    Ok(())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .manage(ShortcutStateStore {
            current: Mutex::new("Alt+Space".to_string()),
        })
        .manage(BackendProcessState {
            child: Mutex::new(None),
            managed_by_app: Mutex::new(false),
        })
        .plugin(
            tauri_plugin_global_shortcut::Builder::new()
                .with_handler(|app, _shortcut, event| {
                    if event.state() == ShortcutState::Pressed {
                        show_or_focus_floating(app);
                    }
                })
                .build(),
        )
        .setup(|app| {
            let handle = app.handle().clone();

            // Native macOS Menu Bar
            let toggle_quick = MenuItemBuilder::with_id("toggle_quick", "Toggle Quick Brain")
                .accelerator("Alt+Space")
                .build(app)?;
            let app_menu = SubmenuBuilder::new(app, "NEURON")
                .item(&PredefinedMenuItem::about(app, Some("About NEURON"), None)?)
                .separator()
                .item(&PredefinedMenuItem::quit(app, Some("Quit NEURON"))?)
                .build()?;
            let edit_menu = SubmenuBuilder::new(app, "Edit")
                .item(&PredefinedMenuItem::undo(app, None)?)
                .item(&PredefinedMenuItem::redo(app, None)?)
                .separator()
                .item(&PredefinedMenuItem::cut(app, None)?)
                .item(&PredefinedMenuItem::copy(app, None)?)
                .item(&PredefinedMenuItem::paste(app, None)?)
                .item(&PredefinedMenuItem::select_all(app, None)?)
                .build()?;
            let view_menu = SubmenuBuilder::new(app, "View")
                .item(&toggle_quick)
                .build()?;
            let window_menu = SubmenuBuilder::new(app, "Window")
                .item(&PredefinedMenuItem::minimize(app, None)?)
                .item(&PredefinedMenuItem::close_window(app, None)?)
                .build()?;

            let menu = MenuBuilder::new(app)
                .items(&[&app_menu, &edit_menu, &view_menu, &window_menu])
                .build()?;
            app.set_menu(menu)?;

            app.on_menu_event(|app_handle, event| {
                if event.id() == "toggle_quick" {
                    show_or_focus_floating(app_handle);
                }
            });

            if let Ok(default_sc) = "Alt+Space".parse::<Shortcut>() {
                let _ = app.global_shortcut().register(default_sc);
            }

            restore_window_state(&handle);

            // Start embedded FastAPI backend sidecar if not already running
            let _ = spawn_backend_if_needed(&handle);

            Ok(())
        })
        .on_window_event(|window, event| {
            if window.label() == "main" {
                if matches!(event, WindowEvent::CloseRequested { .. } | WindowEvent::Resized(_) | WindowEvent::Moved(_)) {
                    save_window_state(window.app_handle());
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            get_app_info,
            restart_backend,
            toggle_floating_window,
            set_floating_always_on_top,
            show_main_window,
            update_global_shortcut,
            pick_folder,
            send_native_notification,
            read_clipboard,
            write_clipboard
        ])
        .build(tauri::generate_context!())
        .expect("error while building tauri application");

    app.run(|app_handle, event| {
        if matches!(event, RunEvent::Exit | RunEvent::ExitRequested { .. }) {
            save_window_state(app_handle);
            stop_owned_backend(app_handle);
        }
    });
}
