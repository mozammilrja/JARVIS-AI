# System Monitoring — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Specify the low-overhead telemetry collector, GPU/thermal/battery sensor probes, downsampled history store, threshold alert engine, AI diagnostics, and approval-gated remediation for Ubuntu 24.04 LTS (`SYSTEM-001` to `SYSTEM-008`). The collector's own cost must stay inside the `< 2%` idle CPU budget (`PERF-003`, `AC-SYSTEM-01`).

---

## 2. Scope

### In Scope
- CPU, RAM, swap, disk usage and I/O, and network throughput via `psutil` (`SYSTEM-001`).
- GPU utilization, VRAM, and temperature via NVIDIA NVML, with AMD/Intel sysfs fallbacks (`SYSTEM-002`).
- Battery, AC state, charge/discharge rate, hardware temperatures, and uptime (`SYSTEM-003`).
- Top processes, `systemd` user/system unit states (read-only), and Docker container metrics (`SYSTEM-004`).
- Downsampled history in `system_metrics_snapshots` with retention (`SYSTEM-005`).
- Threshold alerts into `system_alerts`, the Event Bus, and notifications (`SYSTEM-006`).
- On-demand AI diagnostics (`SYSTEM-007`) and approval-gated remediation (`SYSTEM-008`).

### Out of Scope
- Root-only collectors: `intel_gpu_top`/perf counters (`CAP_PERFMON`), `powermetrics`-style kernel tracing, SMART data via `smartctl` (needs root), and `dmidecode` (`SEC-001`).
- Managing **system** `systemd` units (start/stop/restart via the system bus needs polkit admin rights). These are read-only.
- Remote or multi-host monitoring.

---

## 3. Dependencies

| Dependency | Purpose / Contract | Reference |
| :--- | :--- | :--- |
| **Requirements** | `SYSTEM-001`–`SYSTEM-008`, `PERF-003`, `PERF-009`, `DESKTOP-007` | [FUNCTIONAL-REQUIREMENTS.md](../01-product/FUNCTIONAL-REQUIREMENTS.md) |
| **Database** | `system_metrics_snapshots`, `system_alerts`, `app_settings`, `audit_logs` | [DATABASE-SCHEMA.md](../06-database/DATABASE-SCHEMA.md) |
| **API** | `GET /api/v1/system/metrics`, `GET /api/v1/system/alerts`, `PATCH /api/v1/settings` | [REST-API-SPECIFICATION.md](../07-api/REST-API-SPECIFICATION.md) |
| **Events** | `system.metrics.updated` (ephemeral, droppable), `system.alert.triggered` (reliable) | [EVENT-CATALOG.md](../07-api/EVENT-CATALOG.md) |
| **UI Screens** | `SCR-053`–`SCR-058`, `SCR-010` (Quick Diagnostics), `SCR-002` (hardware probe) | [SCREEN-INVENTORY.md](../08-ui-ux/SCREEN-INVENTORY.md) |
| **Agent** | `system_agent`: `system.get_metrics`, `system.list_processes`, `system.get_alerts`, `docker.*` | [AGENT-REGISTRY.md](../03-ai/AGENT-REGISTRY.md) |
| **D-Bus** | `org.freedesktop.UPower`, `org.freedesktop.systemd1` (session + system bus, read-only) | [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md) |
| **Docker** | Container stats via the Docker Engine socket adapter | [DOCKER-INTEGRATION.md](../05-developer/DOCKER-INTEGRATION.md) |

---

## 4. Component Responsibilities

### 4.1 `MetricsCollector` (`apps/backend/src/jarvis/system/collector.py`)

| Metric Group | Source (Ubuntu 24.04) | Notes |
| :--- | :--- | :--- |
| **CPU** | `psutil.cpu_percent(interval=None, percpu=True)`, `psutil.cpu_freq()`, `/proc/pressure/cpu` (PSI) | Non-blocking delta since the last call. Never `interval>0` on the event loop. |
| **Memory / Swap** | `psutil.virtual_memory()`, `psutil.swap_memory()`, `/proc/pressure/memory` | `available` (not `free`) drives alerts. zram is counted as swap. |
| **Disk usage** | `psutil.disk_partitions(all=False)` → `psutil.disk_usage()` | Excludes `squashfs` (Snap loop mounts are always 100%), `tmpfs`, `overlay`, `nsfs`, and `fuse.portal`. |
| **Disk I/O / Network** | `psutil.disk_io_counters(perdisk=True)`, `psutil.net_io_counters(pernic=True)` | Rates computed from monotonic-clock deltas. Virtual NICs (`docker0`, `veth*`, `lo`) are shown separately from physical ones. |
| **Temperatures** | `psutil.sensors_temperatures()` (`coretemp`, `k10temp`, `zenpower`, `nvme`, `amdgpu`, `acpitz`) | Uses the sensor's own `high`/`critical` values when present. |
| **Battery** | `psutil.sensors_battery()` plus UPower `EnergyRate`, `EnergyFull`, `EnergyFullDesign` | Charge/discharge watts and wear % (`SYSTEM-003`). `None` on desktops/VMs. |
| **Uptime** | `psutil.boot_time()` | — |
| **Processes** | `psutil.process_iter(["pid","name","username","cpu_percent","memory_info","create_time"])` | **Only** when `SCR-054` is open or a diagnosis runs. `AccessDenied` for other users' processes yields partial rows. |
| **systemd units** | `org.freedesktop.systemd1.Manager.ListUnits` on the session bus (user units) and system bus (read-only) | `ActiveState`, `SubState`, failed-unit count |

### 4.2 `GpuProbe` (`SYSTEM-002`)

| Vendor | Primary | Fallback | Unavailable Behavior |
| :--- | :--- | :--- | :--- |
| **NVIDIA** | NVML via `nvidia-ml-py` (`nvmlDeviceGetUtilizationRates`, `GetMemoryInfo`, `GetTemperature`) | Allowlisted `/usr/bin/nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu --format=csv,noheader,nounits` at ≤ 0.2 Hz | `gpu_percent = NULL`, banner "NVIDIA driver/NVML not available" |
| **AMD (amdgpu)** | sysfs `/sys/class/drm/card*/device/gpu_busy_percent`, `mem_info_vram_used`, `mem_info_vram_total`, hwmon `temp1_input` | — | `NULL` per missing file |
| **Intel (i915/xe)** | hwmon temp where exposed, `gt_cur_freq_mhz` | — | Utilization reported as `N/A` (needs perf counters/root). Not faked. |

**Hybrid laptops (PRIME):** Before polling a discrete GPU, the probe reads `/sys/bus/pci/devices/<bdf>/power/runtime_status`. When the value is `suspended`, it reports `"suspended"` and **does not** call NVML, because querying would wake the dGPU and drain the battery.

### 4.3 Sampling Cadence & History (`SYSTEM-005`)

| Tier | Interval | Active When | Output |
| :--- | :--- | :--- | :--- |
| **Live** | `2s` | At least 1 WS subscriber to `system.metrics.updated` (`SCR-053`–`SCR-056`, `SCR-010` open) | WS event only (droppable under backpressure, `API-005`) |
| **Background** | `30s` | Always (unless the user disables monitoring) | Feeds `AlertEvaluator` |
| **Persisted** | `60s` | Always | 1 row in `system_metrics_snapshots` (1-minute mean of background samples) |
| **Compaction** | Nightly (APScheduler) | Rows older than `24h` | Replaced by 15-minute averages. Rows older than the retention window (default `30d`, configurable `7`–`365d`) are deleted. |

At about 1,440 rows per day before compaction (~150 KB), 30 days of history stays under 5 MB.

### 4.4 `AlertEvaluator` (`SYSTEM-006`)

Each rule follows a state machine: `OK → PENDING (condition true) → FIRING (held ≥ sustain window) → RESOLVED (below clear level)`. Each metric has one active alert at a time, with a `15 min` re-notify cooldown. Thresholds are stored in `app_settings` (`system.alert_thresholds`) and edited in `SCR-058`.

| Metric | Warning | Critical | Sustain | Clear (hysteresis) |
| :--- | :--- | :--- | :---: | :--- |
| CPU total | `≥ 85%` | `≥ 95%` | `120s` / `300s` | `< 75%` |
| CPU pressure (PSI `some avg60`) | `≥ 25%` | `≥ 50%` | `60s` | `< 15%` |
| RAM available | `≤ 15%` | `≤ 5%` | `60s` | `> 20%` |
| Memory pressure (PSI `full avg10`) | `≥ 10%` | `≥ 30%` | `30s` | `< 5%` |
| Swap used (with RAM ≤ 20% available) | `≥ 50%` | `≥ 85%` | `120s` | `< 40%` |
| Disk free (`/`, `$HOME` mount) | `≤ 10%` | `≤ 5%` or `≤ 2 GB` | `0s` | `> 12%` |
| CPU package temp | `≥ 90°C` | `≥ sensor critical − 5°C` (default `100°C`) | `30s` | `< 85°C` |
| GPU temp | `≥ 85°C` | `≥ 95°C` | `30s` | `< 80°C` |
| VRAM used | `≥ 95%` | — | `60s` | `< 90%` |
| Battery (discharging) | `≤ 20%` | `≤ 10%` | `0s` | AC connected or `> 25%` |
| Thermal throttling | `thermal_throttle/*_throttle_count` increased | — | `0s` | No increase for `10 min` |
| Failed user units | `≥ 1` newly failed | — | `0s` | Unit active again |

When an alert fires, it inserts a `system_alerts` row (`severity`, `threshold_value`, `observed_value`, `message`). It emits `system.alert.triggered` and calls `desktop.notify`. Focus Mode (`PROD-007`) suppresses `warning` banners but never `critical` ones.

### 4.5 AI Diagnostics (`SYSTEM-007`)
- Runs only when the user requests it (`AiDiagnosisCard` in `SCR-058`). It never runs automatically on each alert, which would waste inference.
- `system_agent` receives a bounded bundle: the alert row, a ±10 min metric window, the top 15 processes by CPU/RSS, recently failed units, and overlapping `workflow_runs`.
- Process command lines pass through `SecretRedactor` (tokens in `--api-key=…` or `PASSWORD=…`). If the selected model is a cloud provider, the bundle requires `POL-11` approval (`SEC-005`).
- The result is stored in `system_alerts.ai_diagnosis`.

### 4.6 Remediation Actions (`SYSTEM-008`)

| Action | Mechanism | Risk / Policy |
| :--- | :--- | :--- |
| Restart a **user** systemd unit | `org.freedesktop.systemd1.Manager.RestartUnit(name, "replace")` on the session bus | High, `Require approval` |
| Restart a Docker container | Docker adapter (`docker.restart_container`) | High, `Require approval` |
| Terminate a user-owned process | `SIGTERM` after verifying `uids().real == os.getuid()`. `SIGKILL` needs a second approval. | High (`POL-07` semantics) |
| Any **system** unit / other users' processes | — | Not offered (`Deny`, `SEC-001`) |
| Protected processes (`gnome-shell`, `Xwayland`, `pipewire*`, `wireplumber`, `dbus-*`, `systemd`, `gnome-keyring-daemon`, `xdg-desktop-portal*`, JARVIS itself) | — | `ERR_SEC_POLICY_DENIED` |

---

## 5. Data Flow

```mermaid
flowchart LR
    Psutil["psutil + /proc PSI + sysfs"] --> Coll["MetricsCollector"]
    NVML["NVML / amdgpu sysfs"] --> Coll
    UPower["UPower D-Bus"] --> Coll
    Coll -->|"2s (subscribers only)"| WS["WS system.metrics.updated (droppable)"]
    Coll -->|"30s"| Eval["AlertEvaluator (sustain + hysteresis)"]
    Coll -->|"60s mean"| DB[("system_metrics_snapshots")]
    Eval -->|"FIRING"| Alerts[("system_alerts")]
    Eval --> Bus["EventBus system.alert.triggered"]
    Bus --> Notify["desktop.notify (Focus Mode aware)"]
    Alerts --> Diag["system_agent diagnosis (on demand)"]
    Diag -->|"remediation proposal"| Approval["ApprovalEngine (High)"]
```

---

## 6. Error Handling

| Condition | Error Code / Behavior |
| :--- | :--- |
| NVML/driver missing, VM without sensors or battery | Field `NULL` + capability flag. Never an exception to the UI (`SCR-055` "Thermal sensors unavailable on VM"). |
| `psutil.AccessDenied` on another user's process | Partial row (`name`, `pid` only). Not an error. |
| System D-Bus unavailable (container, SSH) | Units section reports `ERR_OS_CAPABILITY_UNSUPPORTED` (`501`) |
| `nvidia-smi` hangs (driver fault) | `5s` timeout → `ERR_RES_TIMEOUT`. Probe backs off to 5 min. |
| Remediation on protected/system target | `ERR_SEC_POLICY_DENIED` (`403`) + audit |
| History query exceeds range limits | `ERR_VAL_INVALID_INPUT` (`422`). Max 365 d window, server-side downsampling to ≤ 2,000 points. |

---

## 7. Security & Performance Considerations

### Security
- All collectors are unprivileged reads. JARVIS never installs `lm-sensors` modules or changes `/sys` values.
- Process listings and command lines are local data. They enter LLM context only on explicit diagnosis and are redacted first.
- Remediation is audited (`SEC-012`) with unit/container/PID, outcome, and approval ID.

### Performance
- **Budget:** The background collector targets `< 0.3%` CPU of one core. `process_iter` (the most expensive call) is excluded from background ticks.
- Collection runs in a single dedicated thread (`PERF-009`). Results are marshalled to the event loop. No per-tick subprocesses on the NVIDIA NVML path.
- WS live events are coalesced to the latest sample when a client is slow (`API-005`).

---

## 8. Edge Cases

1. **Suspend/resume:** Monotonic deltas spanning a suspend are discarded, so rates do not spike. The alert sustain timers reset.
2. **Ollama model load:** VRAM and RAM spike legitimately during `ollama run`. `AlertEvaluator` tags alerts with `ai_model_loaded=true` (from `ModelLifecycleManager`) so diagnostics attribute them correctly.
3. **Multiple batteries** (ThinkPad BAT0/BAT1): Aggregated via UPower `DisplayDevice`.
4. **Btrfs subvolumes / LVM:** Partitions are deduplicated by `st_dev` so the same pool is not alerted twice.
5. **Clock changes (NTP jumps):** `recorded_at` uses UTC wall clock. Rates use the monotonic clock.

---

## 9. Acceptance & Testing References

- **Acceptance:** `AC-SYSTEM-01` in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md).
- **E2E (`TEST-003`):** `TC-E2E-09` streams mocked `system.metrics.updated` payloads into `SCR-053` ([E2E-TEST-PLAN.md](../12-testing/E2E-TEST-PLAN.md)).
- **Unit (`TEST-001`):** `AlertEvaluator` state machine (sustain, hysteresis, cooldown), Snap `squashfs` exclusion, PRIME suspended-GPU skip, and protected-process denial, all with fake `psutil`/sysfs fixtures.
- **Performance (`TEST-007`):** Collector overhead measured against `PERF-003` in [PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md).

---

## 10. Related Documents

- [LINUX-INTEGRATION.md](LINUX-INTEGRATION.md) | [COMPUTER-CONTROL.md](COMPUTER-CONTROL.md) | [CROSS-PLATFORM-STRATEGY.md](CROSS-PLATFORM-STRATEGY.md)
- [DASHBOARD-SPECIFICATION.md](../08-ui-ux/DASHBOARD-SPECIFICATION.md) | [EVENT-CATALOG.md](../07-api/EVENT-CATALOG.md) | [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md) | [SYSTEMD-INTEGRATION.md](../13-deployment/SYSTEMD-INTEGRATION.md)
