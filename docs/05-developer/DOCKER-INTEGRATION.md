# Docker Integration — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the `docker` `DevToolAdapter` (`DEV-009`, `DEV-012`, `DEV-014`, `SYSTEM-004`, `SYSTEM-008`) for monitoring local Docker containers, images, resource usage, logs, and Compose stacks while enforcing strict risk-tiered approvals, secret-scrubbed logs, and non-root Ubuntu security boundaries.

## 2. Scope

- **In Scope:**
  - Detection of `docker` CLI, `docker compose` plugin, and accessible UNIX socket (`/var/run/docker.sock` or rootless `$XDG_RUNTIME_DIR/docker.sock`).
  - `GET /api/v1/developer/docker/containers` powering `SCR-049` (Docker Container & Compose Manager) and process/container metrics in `SYSTEM-004`.
  - Risk-tiered lifecycle controls (`start`, `stop`, `restart`, `rm`, `compose up/down`, `prune`) gated by `ApprovalEngine`.
- **Out of Scope:**
  - Running JARVIS as `root` (`SEC-001`) or invoking `sudo` to elevate Docker permissions.
  - Remote Docker Swarm/Kubernetes cluster orchestration over unauthenticated TCP sockets.

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| Developer Agent Spec | [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | `DevToolAdapter` contract & registry |
| Functional Requirements | [`FUNCTIONAL-REQUIREMENTS.md`](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `DEV-009`, `DEV-014`, `SYSTEM-004`, `SYSTEM-008` |
| Permission Matrix | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | `POL-02`, `POL-03`, `POL-07` |
| REST API Spec | [`REST-API-SPECIFICATION.md`](../07-api/REST-API-SPECIFICATION.md) | `GET /api/v1/developer/docker/containers` |
| Screen Inventory | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md) | `SCR-049`, `SCR-054`, `SCR-090` |

## 4. Component Responsibilities

### 4.1 Capability Detection (`detect_capabilities`)
1. Locate `/usr/bin/docker` (or user binary) and probe `docker version --format json` + `docker compose version` (`shell=False`, `2.0s` timeout).
2. Detect active socket mode: **Rootless Docker** (`$XDG_RUNTIME_DIR/docker.sock`) vs. **Standard Socket** (`/var/run/docker.sock`) and verify current unprivileged user read/write access.
3. Persist `integration_mode = 'cli'` (or `'api'` if local HTTP-over-UNIX-socket client is active) and record `"compose_available"`, `"socket_mode"`, and `"socket_accessible"` inside `dev_tool_adapters.capabilities_json`.
4. If the Docker daemon is stopped or socket permissions are denied, set `"socket_accessible": false` and surface non-fatal remediation guidance in `SCR-049` (`"Start Docker daemon or configure rootless Docker / docker group"` — never `sudo`).

### 4.2 Risk-Tiered Docker Operation Matrix

| Docker Operation | Risk Tier | Default Policy | Guardrails & Preview |
| :--- | :---: | :--- | :--- |
| `ps`, `images`, `inspect` (env scrubbed), `stats --no-stream`, `compose ps` | **Low** | `Allow within approved scope` | Container/image IDs validated against strict regex `^[A-Za-z0-9_.-]+$` |
| `logs --tail N` (default `200` lines, max `2000`) | **Low** | `Allow within approved scope` | Output passed through `SecretRedactor` before UI/LLM (`SEC-006`) |
| `compose config` (inside `dev_workspaces`) | **Medium** | `Allow within approved scope` | Validates `docker-compose.yml` via `PathGuard` (`SEC-004`) |
| `start`, `stop`, `restart`, `compose up -d`, `compose down` | **High** | `Require approval` (`SEC-005`) | Displays exact container/stack name, image, and Compose path in `SCR-090` |
| `rm`, `rmi`, `system prune`, `volume prune` | **High** | `Require approval` (`POL-07`) | Exact target count / reclaimable bytes / volume warning shown in `SCR-090` |
| `run --privileged`, host `/` or `~/.ssh` bind mounts | **Critical** | `Deny` (`POL-03`) | Hard-blocked by `PathGuard` & flag validator (`ERR_SEC_POLICY_DENIED`) |

### 4.3 Log Tail & Secret Redaction
- Live log streaming in `SCR-049` enforces bounded line/byte caps (`PERF-009`).
- Both `docker inspect` environment variables (`Config.Env`) and container `stdout`/`stderr` logs pass through `SecretRedactor` so API keys, DB passwords, and tokens inside container env blocks are masked (`***REDACTED***`) before reaching the UI or LLM context (`SEC-006`).

## 5. Data Flow

```mermaid
flowchart LR
    UI["SCR-049 Docker Manager"] --> API["GET /api/v1/developer/docker/containers"]
    Agent["DeveloperAgent / SystemMonitor"] --> Adapter["DockerAdapter (shell=False / UNIX socket)"]
    API --> Adapter

    Adapter --> Read["Read Ops (ps, stats, redacted logs) -> Low"]
    Adapter --> Mutate["Mutating Ops (stop, rm, prune, compose up/down)"]
    Mutate --> App["ApprovalEngine (High / POL-07 -> SCR-090)"]
    App -->|Approved| Exec["Execute Parameterized Docker Action"]
    Exec --> Audit["AuditLogger (audit_logs)"]
```

## 6. Error Handling

- **Docker Daemon Stopped / Socket Permission Denied (`EACCES` / `ENOENT`):** Returns structured status in `SCR-049` (`"Docker daemon unreachable or permission denied"`) with rootless Docker setup link rather than HTTP `500`.
- **Container / Compose File Not Found:** Maps to `ERR_RES_NOT_FOUND` (`404`).
- **Compose File Outside Approved `dev_workspaces`:** Blocked with `ERR_SEC_PATH_OUTSIDE_ROOT` (`403`).
- **Command Timeout (`docker compose up` build stall):** Terminated cleanly after configurable timeout (`ERR_RES_TIMEOUT`).

## 7. Security & Performance Considerations

- **Security:**
  - Container names/IDs are validated strictly (`^[A-Za-z0-9][A-Za-z0-9_.-]*$`) and passed as individual `argv` elements (`shell=False`, `SEC-003`).
  - `docker inspect` never exposes raw `Config.Env` values to LLM tools; only keys and redacted placeholders are returned.
  - Sensitive bind-mount paths (`~/.ssh`, `~/.gnupg`, `/etc`, `/root`, `/`) are inspected and blocked in Compose/run validation (`POL-03`).
- **Performance:**
  - `GET /api/v1/developer/docker/containers` uses a short cache (`2–3s` TTL) or single `docker ps --format json` call to meet `< 100 ms` local API responsiveness when Docker is responsive (`PERF-005`), and polls only while `SCR-049` or `SCR-054` is active (`PERF-003`).

## 8. Edge Cases

1. **Docker Not Installed (`is_detected = 0`):** `SCR-049` displays a clean empty/not-installed card without triggering background polling errors.
2. **Rootless Docker (`DOCKER_HOST=unix:///run/user/$UID/docker.sock`):** `DockerAdapter` probes `$XDG_RUNTIME_DIR/docker.sock` automatically even when `DOCKER_HOST` is omitted from minimal scrubbed env.
3. **High-Volume Log Flood Container:** `logs` enforces `--tail` and byte truncation (`64 KB` LLM limit) so noisy containers cannot freeze FastAPI or the WebSocket queue (`API-005`).

## 9. Acceptance & Testing References

- **Requirements:** `DEV-009`, `DEV-012`, `DEV-014`, `SYSTEM-004`, `SYSTEM-008`, `SEC-001`, `SEC-003`–`SEC-006`.
- **Tests:**
  - Unit tests (`TEST-001`): Mocked `docker ps --format json`, `docker inspect` secret-env redaction, rootless socket detection, and `POL-07` approval requirement for `stop`/`rm`/`prune`.
  - Integration tests (`TEST-002`): `GET /api/v1/developer/docker/containers` handling both daemon-up and daemon-unreachable states cleanly.
  - Security tests (`TEST-004`): Rejecting `--privileged` and forbidden host bind mounts (`/`, `~/.ssh`).

## 10. Related Documents

- [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | [`GIT-INTEGRATION.md`](GIT-INTEGRATION.md) | [`PROJECT-INTELLIGENCE.md`](PROJECT-INTELLIGENCE.md)
- [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | [`REST-API-SPECIFICATION.md`](../07-api/REST-API-SPECIFICATION.md) | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md)
