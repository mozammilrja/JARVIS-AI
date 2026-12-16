//! Backend sidecar supervision (P01-T014, SEC-008).
//!
//! * Generates a per-boot 256-bit session token and hands it to the backend over
//!   stdin only (never argv/env, so it is invisible in `ps` and `/proc/*/environ`).
//! * Reads the `{"port": N}` handshake line from the backend's stdout.
//! * Polls `/api/v1/ready` with the bearer token before declaring the session ready.
//! * Restarts a crashed backend with exponential backoff (bounded), and shuts it down
//!   gracefully (SIGTERM, then SIGKILL after a grace period) when the shell exits.
//! * The backend also watches its parent PID (`--watch-parent`), so it exits if the
//!   shell dies without running the shutdown path.

use std::fmt;
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{Ipv4Addr, SocketAddr, TcpStream};
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::{mpsc, Arc, Condvar, Mutex, MutexGuard};
use std::thread;
use std::time::{Duration, Instant};

use base64::engine::general_purpose::URL_SAFE_NO_PAD;
use base64::Engine as _;
use serde::Serialize;

use crate::error::ShellError;

pub const EVENT_RESTARTED: &str = "backend://restarted";
pub const EVENT_FAILED: &str = "backend://failed";

const HANDSHAKE_TIMEOUT: Duration = Duration::from_secs(20);
const READY_TIMEOUT: Duration = Duration::from_secs(30);
const SHUTDOWN_GRACE: Duration = Duration::from_secs(5);
const MAX_CONSECUTIVE_FAILURES: u32 = 3;
const HEALTHY_RUN: Duration = Duration::from_secs(60);

/// Session credentials delivered to the frontend in memory via IPC only.
#[derive(Clone, Serialize, PartialEq, Eq)]
pub struct BackendSession {
    pub port: u16,
    pub token: String,
}

impl fmt::Debug for BackendSession {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("BackendSession")
            .field("port", &self.port)
            .field("token", &"[REDACTED]")
            .finish()
    }
}

/// How to launch the backend process.
#[derive(Debug, Clone)]
pub struct BackendCommand {
    pub program: PathBuf,
    pub args: Vec<String>,
    pub dev: bool,
}

/// 32 bytes from the OS CSPRNG, base64url without padding (43 chars).
pub fn generate_token() -> Result<String, ShellError> {
    let mut buf = [0u8; 32];
    getrandom::fill(&mut buf).map_err(|e| ShellError::Entropy(e.to_string()))?;
    Ok(URL_SAFE_NO_PAD.encode(buf))
}

/// Resolution order:
/// 1. `JARVIS_BACKEND_PYTHON` — a Python interpreter with `jarvis-backend` installed.
/// 2. Debug builds: the monorepo virtualenv at `<repo>/.venv/bin/python`.
/// 3. The onedir bundle below the same prefix as the installed desktop,
///    including when mounted or extracted from an AppImage.
/// 4. A standalone `jarvis-backend` executable next to the shell binary.
pub fn resolve_backend() -> Result<BackendCommand, ShellError> {
    let module_args = || vec!["-m".to_owned(), "jarvis.main".to_owned()];
    if let Some(py) = std::env::var_os("JARVIS_BACKEND_PYTHON") {
        let program = PathBuf::from(py);
        if !program.is_file() {
            return Err(ShellError::BackendNotFound(program.display().to_string()));
        }
        return Ok(BackendCommand {
            program,
            args: module_args(),
            dev: cfg!(debug_assertions),
        });
    }
    if cfg!(debug_assertions) {
        let venv = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../../.venv/bin/python");
        if venv.is_file() {
            return Ok(BackendCommand {
                program: venv,
                args: module_args(),
                dev: true,
            });
        }
    }
    let exe = std::env::current_exe().map_err(|e| ShellError::BackendNotFound(e.to_string()))?;
    let bin = exe
        .parent()
        .ok_or_else(|| ShellError::BackendNotFound("no executable directory".to_owned()))?;
    for program in [
        bin.join("../lib/jarvis-ai/sidecar/jarvis-backend"),
        bin.join("jarvis-backend"),
    ] {
        if program.is_file() {
            return Ok(BackendCommand {
                program,
                args: Vec::new(),
                dev: false,
            });
        }
    }
    Err(ShellError::BackendNotFound(
        "set JARVIS_BACKEND_PYTHON or install the jarvis-backend sidecar".to_owned(),
    ))
}

/// Parses the backend's `{"port": N}` handshake line.
pub fn parse_handshake(line: &str) -> Result<u16, ShellError> {
    let v: serde_json::Value = serde_json::from_str(line.trim())
        .map_err(|e| ShellError::HandshakeInvalid(e.to_string()))?;
    let port = v
        .get("port")
        .and_then(serde_json::Value::as_u64)
        .ok_or_else(|| ShellError::HandshakeInvalid("missing numeric \"port\"".to_owned()))?;
    u16::try_from(port)
        .ok()
        .filter(|p| *p != 0)
        .ok_or_else(|| ShellError::HandshakeInvalid(format!("port out of range: {port}")))
}

/// Minimal HTTP/1.1 GET against the loopback backend; returns the status code.
pub fn http_status(port: u16, path: &str, token: &str, timeout: Duration) -> Option<u16> {
    let addr = SocketAddr::from((Ipv4Addr::LOCALHOST, port));
    let mut stream = TcpStream::connect_timeout(&addr, timeout).ok()?;
    stream.set_read_timeout(Some(timeout)).ok()?;
    stream.set_write_timeout(Some(timeout)).ok()?;
    let req = format!(
        "GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nAuthorization: Bearer {token}\r\nConnection: close\r\n\r\n"
    );
    stream.write_all(req.as_bytes()).ok()?;
    let mut head = [0u8; 64];
    let n = stream.read(&mut head).ok()?;
    let line = std::str::from_utf8(&head[..n]).ok()?;
    line.split_whitespace().nth(1)?.parse().ok()
}

fn kill_quietly(child: &mut Child) {
    let _ = child.kill();
    let _ = child.wait();
}

/// Spawns the backend once and waits for handshake + readiness.
pub fn start_once(cmd: &BackendCommand, token: &str) -> Result<(Child, u16), ShellError> {
    let mut command = Command::new(&cmd.program);
    command
        .args(&cmd.args)
        .args(["--port", "0", "--token-stdin", "--watch-parent"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::inherit());
    command
        .env_remove("NOTIFY_SOCKET")
        .env_remove("WATCHDOG_USEC")
        .env_remove("WATCHDOG_PID");
    if cmd.dev {
        command.env("JARVIS_DEV", "1");
    } else {
        command.env_remove("JARVIS_DEV");
    }
    let mut child = command
        .spawn()
        .map_err(|e| ShellError::SpawnFailed(e.to_string()))?;

    let write_result = match child.stdin.take() {
        Some(mut stdin) => stdin.write_all(format!("{token}\n").as_bytes()),
        None => Err(std::io::Error::other("stdin not captured")),
    };
    if let Err(e) = write_result {
        kill_quietly(&mut child);
        return Err(ShellError::SpawnFailed(format!(
            "token handoff failed: {e}"
        )));
    }

    let Some(stdout) = child.stdout.take() else {
        kill_quietly(&mut child);
        return Err(ShellError::SpawnFailed("stdout not captured".to_owned()));
    };
    // The reader thread reports the first handshake line, then keeps draining stdout
    // so the backend can never block on a full pipe.
    let (tx, rx) = mpsc::channel::<Result<u16, ShellError>>();
    thread::spawn(move || {
        let mut sent = false;
        for line in BufReader::new(stdout).lines() {
            let Ok(line) = line else { break };
            if !sent && line.trim_start().starts_with('{') {
                let _ = tx.send(parse_handshake(&line));
                sent = true;
            }
        }
    });
    let port = match rx.recv_timeout(HANDSHAKE_TIMEOUT) {
        Ok(Ok(port)) => port,
        Ok(Err(e)) => {
            kill_quietly(&mut child);
            return Err(e);
        }
        Err(mpsc::RecvTimeoutError::Timeout) => {
            kill_quietly(&mut child);
            return Err(ShellError::HandshakeTimeout);
        }
        Err(mpsc::RecvTimeoutError::Disconnected) => {
            let status = child
                .wait()
                .map(|s| s.to_string())
                .unwrap_or_else(|e| e.to_string());
            return Err(ShellError::BackendExited(status));
        }
    };

    let deadline = Instant::now() + READY_TIMEOUT;
    loop {
        if let Ok(Some(status)) = child.try_wait() {
            return Err(ShellError::BackendExited(status.to_string()));
        }
        if http_status(port, "/api/v1/ready", token, Duration::from_secs(2)) == Some(200) {
            return Ok((child, port));
        }
        if Instant::now() >= deadline {
            kill_quietly(&mut child);
            return Err(ShellError::ReadyTimeout);
        }
        thread::sleep(Duration::from_millis(100));
    }
}

#[derive(Debug, Clone)]
enum Phase {
    Starting,
    Ready(BackendSession),
    Failed(ShellError),
    Stopped,
}

#[derive(Debug)]
struct Inner {
    phase: Phase,
    pid: Option<u32>,
    shutting_down: bool,
}

/// Owns the backend lifecycle; shared between the supervision thread, IPC
/// commands and the exit handler.
#[derive(Debug)]
pub struct Supervisor {
    inner: Mutex<Inner>,
    cv: Condvar,
}

impl Default for Supervisor {
    fn default() -> Self {
        Self {
            inner: Mutex::new(Inner {
                phase: Phase::Starting,
                pid: None,
                shutting_down: false,
            }),
            cv: Condvar::new(),
        }
    }
}

impl Supervisor {
    fn lock(&self) -> MutexGuard<'_, Inner> {
        // A poisoned lock only means another thread panicked mid-update; the state
        // itself is still a valid enum, so recover rather than propagate the panic.
        self.inner
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
    }

    fn set_phase(&self, phase: Phase) {
        self.lock().phase = phase;
        self.cv.notify_all();
    }

    pub fn fail(&self, err: ShellError) {
        self.set_phase(Phase::Failed(err));
    }

    /// Starts the supervision thread. `notify` receives lifecycle event names.
    pub fn start<F>(self: &Arc<Self>, cmd: BackendCommand, notify: F)
    where
        F: Fn(&'static str) + Send + 'static,
    {
        #[cfg(target_os = "linux")]
        if let Some(path) = std::env::var_os("NOTIFY_SOCKET") {
            let sup = Arc::clone(self);
            thread::spawn(move || sup.notify_systemd(&path));
        }
        let sup = Arc::clone(self);
        thread::spawn(move || sup.supervise(&cmd, &notify));
    }

    /// Only report health while the supervised backend answers authenticated requests.
    #[cfg(target_os = "linux")]
    fn notify_systemd(&self, path: &std::ffi::OsStr) {
        use std::os::linux::net::SocketAddrExt;
        use std::os::unix::{
            ffi::OsStrExt,
            net::{SocketAddr, UnixDatagram},
        };

        let address = match path.as_bytes().strip_prefix(b"@") {
            Some(name) => SocketAddr::from_abstract_name(name),
            None => SocketAddr::from_pathname(path),
        };
        let (Ok(socket), Ok(address)) = (UnixDatagram::unbound(), address) else {
            return;
        };
        let mut ready = false;
        loop {
            let session = match self.wait_session(Duration::from_secs(5)) {
                Ok(session) => session,
                Err(ShellError::ReadyTimeout) if !self.lock().shutting_down => continue,
                Err(_) => return,
            };
            if http_status(
                session.port,
                "/api/v1/ready",
                &session.token,
                Duration::from_secs(2),
            ) == Some(200)
            {
                let message = if ready { "WATCHDOG=1" } else { "READY=1" };
                if socket.send_to_addr(message.as_bytes(), &address).is_ok() {
                    ready = true;
                }
            }
            let (guard, _) = self
                .cv
                .wait_timeout_while(self.lock(), Duration::from_secs(20), |g| {
                    matches!(g.phase, Phase::Ready(_)) && !g.shutting_down
                })
                .unwrap_or_else(std::sync::PoisonError::into_inner);
            if guard.shutting_down {
                let _ = socket.send_to_addr(b"STOPPING=1", &address);
                return;
            }
        }
    }

    fn supervise(&self, cmd: &BackendCommand, notify: &dyn Fn(&'static str)) {
        let mut failures: u32 = 0;
        let mut started_before = false;
        loop {
            if self.lock().shutting_down {
                self.set_phase(Phase::Stopped);
                return;
            }
            let t0 = Instant::now();
            let attempt = generate_token()
                .and_then(|token| start_once(cmd, &token).map(|(c, p)| (c, p, token)));
            let last_err = match attempt {
                Ok((mut child, port, token)) => {
                    {
                        let mut g = self.lock();
                        g.pid = Some(child.id());
                        g.phase = Phase::Ready(BackendSession { port, token });
                    }
                    self.cv.notify_all();
                    // Port only — the token is never logged.
                    eprintln!(
                        "{{\"shell\": \"backend_ready\", \"port\": {port}, \"ms\": {}}}",
                        t0.elapsed().as_millis()
                    );
                    if started_before {
                        notify(EVENT_RESTARTED);
                    }
                    started_before = true;
                    let since = Instant::now();
                    let status = child
                        .wait()
                        .map(|s| s.to_string())
                        .unwrap_or_else(|e| e.to_string());
                    let shutting_down = {
                        let mut g = self.lock();
                        g.pid = None;
                        g.shutting_down
                    };
                    self.cv.notify_all();
                    if shutting_down {
                        self.set_phase(Phase::Stopped);
                        return;
                    }
                    if since.elapsed() >= HEALTHY_RUN {
                        failures = 0;
                    }
                    ShellError::BackendExited(status)
                }
                Err(e) => e,
            };
            failures += 1;
            if failures > MAX_CONSECUTIVE_FAILURES || matches!(last_err, ShellError::Entropy(_)) {
                self.set_phase(Phase::Failed(last_err));
                notify(EVENT_FAILED);
                return;
            }
            self.set_phase(Phase::Starting);
            thread::sleep(Duration::from_millis(500 * (1 << failures)));
        }
    }

    /// Blocks until the backend is ready (or failed), up to `timeout`.
    pub fn wait_session(&self, timeout: Duration) -> Result<BackendSession, ShellError> {
        let guard = self.lock();
        let (guard, _) = self
            .cv
            .wait_timeout_while(guard, timeout, |g| matches!(g.phase, Phase::Starting))
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        match &guard.phase {
            Phase::Ready(s) => Ok(s.clone()),
            Phase::Failed(e) => Err(e.clone()),
            Phase::Starting => Err(ShellError::ReadyTimeout),
            Phase::Stopped => Err(ShellError::BackendExited(
                "shell is shutting down".to_owned(),
            )),
        }
    }

    /// Graceful stop: SIGTERM, wait for the supervision thread to observe the exit,
    /// SIGKILL after the grace period.
    pub fn shutdown(&self) {
        let pid = {
            let mut g = self.lock();
            g.shutting_down = true;
            g.pid
        };
        let Some(pid) = pid.and_then(|p| libc::pid_t::try_from(p).ok()) else {
            return;
        };
        signal(pid, libc::SIGTERM);
        let guard = self.lock();
        let (guard, res) = self
            .cv
            .wait_timeout_while(guard, SHUTDOWN_GRACE, |g| g.pid.is_some())
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        drop(guard);
        if res.timed_out() {
            signal(pid, libc::SIGKILL);
        }
    }
}

fn signal(pid: libc::pid_t, sig: libc::c_int) {
    // SAFETY: kill(2) has no memory-safety preconditions; `pid` is our own child.
    unsafe {
        libc::kill(pid, sig);
    }
}

pub fn running_as_root() -> bool {
    // SAFETY: geteuid(2) is always successful and has no preconditions.
    unsafe { libc::geteuid() == 0 }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A stand-in backend implementing the same contract as `jarvis.main`: reads the
    /// token from stdin, binds an ephemeral loopback port, prints the handshake, and
    /// answers `/api/v1/ready` with 200 only for the correct bearer token.
    const FAKE_BACKEND: &str = r#"
import http.server, json, os, socket, sys
token = sys.stdin.readline().strip()
mode = os.environ.get("FAKE_MODE", "ok")
if mode == "crash":
    sys.exit(3)
if mode == "garbage":
    print('{"nope": 1}', flush=True)
    sys.exit(0)
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        ok = self.headers.get("Authorization") == "Bearer " + token and self.path == "/api/v1/ready"
        self.send_response(200 if ok else 401)
        self.end_headers()
    def log_message(self, *a):
        pass
srv = http.server.HTTPServer(("127.0.0.1", 0), H)
print("starting", flush=True)
print(json.dumps({"port": srv.server_address[1]}), flush=True)
srv.serve_forever()
"#;

    fn fake(mode: &str) -> BackendCommand {
        std::env::set_var("FAKE_MODE", mode);
        BackendCommand {
            program: PathBuf::from("python3"),
            args: vec!["-c".to_owned(), FAKE_BACKEND.to_owned()],
            dev: false,
        }
    }

    #[test]
    fn token_is_256_bit_base64url_and_unique() {
        let a = generate_token().unwrap_or_default();
        let b = generate_token().unwrap_or_default();
        assert_eq!(a.len(), 43);
        assert!(a
            .chars()
            .all(|c| c.is_ascii_alphanumeric() || c == '-' || c == '_'));
        assert_ne!(a, b);
    }

    #[test]
    fn handshake_parsing() {
        assert_eq!(parse_handshake(r#"{"port": 8765}"#), Ok(8765));
        assert!(parse_handshake(r#"{"port": 0}"#).is_err());
        assert!(parse_handshake(r#"{"port": 70000}"#).is_err());
        assert!(parse_handshake(r#"{"port": "1"}"#).is_err());
        assert!(parse_handshake("not json").is_err());
    }

    #[test]
    fn session_debug_redacts_token() {
        let s = BackendSession {
            port: 1,
            token: "secret-token-value".to_owned(),
        };
        assert!(!format!("{s:?}").contains("secret-token-value"));
    }

    // The fake-backend tests mutate a process env var, so run them in one test.
    #[test]
    fn sidecar_lifecycle_against_fake_backend() {
        let token = generate_token().unwrap_or_default();

        let (mut child, port) = match start_once(&fake("ok"), &token) {
            Ok(v) => v,
            Err(e) => panic!("start_once failed: {e}"),
        };
        assert_eq!(
            http_status(port, "/api/v1/ready", &token, Duration::from_secs(2)),
            Some(200)
        );
        assert_eq!(
            http_status(port, "/api/v1/ready", "wrong", Duration::from_secs(2)),
            Some(401)
        );
        kill_quietly(&mut child);

        assert!(matches!(
            start_once(&fake("crash"), &token),
            Err(ShellError::BackendExited(_))
        ));
        assert!(matches!(
            start_once(&fake("garbage"), &token),
            Err(ShellError::HandshakeInvalid(_))
        ));

        // Supervisor: ready session, then graceful shutdown.
        let sup = Arc::new(Supervisor::default());
        let events = Arc::new(Mutex::new(Vec::<&'static str>::new()));
        let ev = Arc::clone(&events);
        sup.start(fake("ok"), move |e| {
            ev.lock()
                .unwrap_or_else(std::sync::PoisonError::into_inner)
                .push(e)
        });
        let session = match sup.wait_session(Duration::from_secs(20)) {
            Ok(s) => s,
            Err(e) => panic!("no session: {e}"),
        };
        assert_eq!(session.token.len(), 43);
        #[cfg(target_os = "linux")]
        {
            use std::os::linux::net::SocketAddrExt;
            use std::os::unix::net::{SocketAddr, UnixDatagram};

            let name = format!("jarvis-test-{}", std::process::id());
            let address =
                SocketAddr::from_abstract_name(name.as_bytes()).unwrap_or_else(|e| panic!("{e}"));
            let socket = UnixDatagram::bind_addr(&address).unwrap_or_else(|e| panic!("{e}"));
            assert!(socket
                .set_read_timeout(Some(Duration::from_secs(5)))
                .is_ok());
            let watcher = Arc::clone(&sup);
            thread::spawn(move || {
                watcher.notify_systemd(std::ffi::OsStr::new(&format!("@{name}")))
            });
            let mut buf = [0u8; 64];
            let n = socket.recv(&mut buf).unwrap_or_default();
            assert_eq!(&buf[..n], b"READY=1");
        }
        assert_eq!(
            http_status(
                session.port,
                "/api/v1/ready",
                &session.token,
                Duration::from_secs(2)
            ),
            Some(200)
        );
        sup.shutdown();
        assert!(sup.lock().pid.is_none());
        assert_eq!(
            http_status(
                session.port,
                "/api/v1/ready",
                &session.token,
                Duration::from_millis(500)
            ),
            None
        );
        assert!(events
            .lock()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
            .is_empty());
    }
}
