"""SystemMonitor (SYSTEM-MONITORING.md, SYSTEM-001..).

Samples psutil every ``interval`` seconds, publishes ``system.metrics.updated``,
persists one snapshot every ``persist_every`` samples, and raises
``system.alert.triggered`` when a threshold is exceeded for 3 consecutive samples.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from typing import Any

import psutil

from jarvis.db.database import Database
from jarvis.events.bus import EventBus
from jarvis.util import new_id, now_iso

log = logging.getLogger(__name__)

THRESHOLDS = {  # metric -> (warning, critical)
    "cpu_percent": (85.0, 95.0),
    "ram_percent": (85.0, 95.0),
    "swap_percent": (80.0, 95.0),
    "disk_used_percent": (90.0, 97.0),
}
SUSTAIN = 3


class SystemMonitor:
    def __init__(self, db: Database, bus: EventBus, interval: float = 2.0, persist_every: int = 15) -> None:
        self.db = db
        self.bus = bus
        self.interval = interval
        self.persist_every = persist_every
        self.latest: dict[str, Any] | None = None
        self._task: asyncio.Task[None] | None = None
        self._net_prev: tuple[float, int, int] | None = None
        self._breach: dict[str, int] = {}
        self._alerted: dict[str, str] = {}
        psutil.cpu_percent(None)  # prime the counter

    def sample(self) -> dict[str, Any]:
        vm = psutil.virtual_memory()
        sw = psutil.swap_memory()
        disk = psutil.disk_usage("/")
        net = psutil.net_io_counters()
        now = time.monotonic()
        rx_kbps = tx_kbps = 0.0
        if self._net_prev:
            dt = max(now - self._net_prev[0], 1e-3)
            rx_kbps = (net.bytes_recv - self._net_prev[1]) / 1024 / dt
            tx_kbps = (net.bytes_sent - self._net_prev[2]) / 1024 / dt
        self._net_prev = (now, net.bytes_recv, net.bytes_sent)
        cpu_temp = None
        with contextlib.suppress(AttributeError, OSError):
            temps = psutil.sensors_temperatures()
            for key in ("k10temp", "coretemp", "zenpower", "acpitz"):
                if temps.get(key):
                    cpu_temp = temps[key][0].current
                    break
        battery = None
        with contextlib.suppress(AttributeError, OSError):
            b = psutil.sensors_battery()
            battery = round(b.percent, 1) if b else None
        return {
            "cpu_percent": psutil.cpu_percent(None),
            "cpu_count": psutil.cpu_count(),
            "load_avg": [round(x, 2) for x in psutil.getloadavg()],
            "ram_used_mb": round((vm.total - vm.available) / 1048576, 1),
            "ram_total_mb": round(vm.total / 1048576, 1),
            "ram_percent": vm.percent,
            "swap_used_mb": round(sw.used / 1048576, 1),
            "swap_percent": sw.percent,
            "disk_used_percent": disk.percent,
            "net_rx_kbps": round(rx_kbps, 1),
            "net_tx_kbps": round(tx_kbps, 1),
            "cpu_temp_c": cpu_temp,
            "gpu_percent": None,
            "gpu_temp_c": None,
            "battery_percent": battery,
            "recorded_at": now_iso(),
        }

    async def start(self) -> None:
        self._task = asyncio.create_task(self._loop(), name="system-monitor")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task

    async def _loop(self) -> None:
        n = 0
        while True:
            try:
                snap = await asyncio.to_thread(self.sample)
                self.latest = snap
                self.bus.publish("system.metrics.updated", snap)
                await self._check_alerts(snap)
                if n % self.persist_every == 0:
                    await self._persist(snap)
                n += 1
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("metrics sample failed")
            await asyncio.sleep(self.interval)

    async def _persist(self, s: dict[str, Any]) -> None:
        await self.db.execute(
            "INSERT INTO system_metrics_snapshots(cpu_percent, ram_used_mb, ram_total_mb, swap_used_mb, gpu_percent,"
            " gpu_temp_c, cpu_temp_c, disk_used_percent, net_rx_kbps, net_tx_kbps, battery_percent, recorded_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                s["cpu_percent"],
                s["ram_used_mb"],
                s["ram_total_mb"],
                s["swap_used_mb"],
                s["gpu_percent"],
                s["gpu_temp_c"],
                s["cpu_temp_c"],
                s["disk_used_percent"],
                s["net_rx_kbps"],
                s["net_tx_kbps"],
                s["battery_percent"],
                s["recorded_at"],
            ),
        )

    async def _check_alerts(self, s: dict[str, Any]) -> None:
        for metric, (warn, crit) in THRESHOLDS.items():
            value = float(s[metric])
            severity = "critical" if value >= crit else "warning" if value >= warn else None
            if severity is None:
                self._breach[metric] = 0
                self._alerted.pop(metric, None)
                continue
            self._breach[metric] = self._breach.get(metric, 0) + 1
            if self._breach[metric] >= SUSTAIN and self._alerted.get(metric) != severity:
                self._alerted[metric] = severity
                alert = {
                    "id": new_id(),
                    "metric_name": metric,
                    "severity": severity,
                    "threshold_value": crit if severity == "critical" else warn,
                    "observed_value": value,
                    "message": f"{metric.replace('_', ' ')} at {value:.0f}% for {SUSTAIN} consecutive samples",
                    "created_at": now_iso(),
                }
                await self.db.execute(
                    "INSERT INTO system_alerts(id, metric_name, severity, threshold_value, observed_value, message,"
                    " created_at) VALUES (?,?,?,?,?,?,?)",
                    (
                        alert["id"],
                        metric,
                        severity,
                        alert["threshold_value"],
                        value,
                        alert["message"],
                        alert["created_at"],
                    ),
                )
                self.bus.publish("system.alert.triggered", alert)

    def top_processes(self, limit: int = 15, sort_by: str = "memory") -> list[dict[str, Any]]:
        procs = []
        for p in psutil.process_iter(["pid", "name", "username", "cpu_percent", "memory_info", "status"]):
            info = p.info
            mem = info.get("memory_info")
            procs.append(
                {
                    "pid": info["pid"],
                    "name": info.get("name") or "?",
                    "user": info.get("username"),
                    "cpu_percent": info.get("cpu_percent") or 0.0,
                    "rss_mb": round(mem.rss / 1048576, 1) if mem else 0.0,
                    "status": info.get("status"),
                }
            )
        key = "rss_mb" if sort_by == "memory" else "cpu_percent"
        return sorted(procs, key=lambda x: x[key], reverse=True)[:limit]
