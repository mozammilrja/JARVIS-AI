import { Card, CardContent, CardHeader, CardTitle, Skeleton } from "@jarvis/ui";
import { useQuery } from "@tanstack/react-query";
import type { SystemMetrics } from "@jarvis/shared-types";
import { api } from "../../lib/api-client";
import { formatMb } from "../../lib/format";
import { keys } from "../../lib/query";
import { useLive } from "../../stores/live";
import { Page } from "../../app/shell/Page";
import { Meter, Sparkline } from "./Sparkline";

export function useMetrics(): SystemMetrics | null {
  const live = useLive((s) => s.metrics);
  const initial = useQuery({
    queryKey: keys.metrics(0),
    queryFn: () => api<{ current: SystemMetrics }>("/system/metrics"),
    enabled: live === null,
  });
  return live ?? initial.data?.current ?? null;
}

function Stat({
  label,
  value,
  sub,
  percent,
}: {
  label: string;
  value: string;
  sub?: string;
  percent?: number;
}) {
  return (
    <Card>
      <CardContent className="flex flex-col gap-2">
        <p className="font-mono text-[11px] tracking-widest text-muted uppercase">{label}</p>
        <p className="font-mono text-2xl font-semibold">{value}</p>
        {percent !== undefined ? <Meter value={percent} /> : null}
        {sub ? <p className="text-xs text-muted">{sub}</p> : null}
      </CardContent>
    </Card>
  );
}

export default function TelemetryPage() {
  const m = useMetrics();
  const history = useLive((s) => s.metricsHistory);
  return (
    <Page title="Real-time telemetry" subtitle="SCR-053 · sampled every 2 s by the local backend">
      {!m ? (
        <div className="grid grid-cols-4 gap-4">
          {Array.from({ length: 4 }, (_, i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <Stat
              label="CPU"
              value={`${m.cpu_percent.toFixed(0)}%`}
              percent={m.cpu_percent}
              sub={`${m.cpu_count} threads · load ${m.load_avg.join(" / ")}`}
            />
            <Stat
              label="Memory"
              value={`${m.ram_percent.toFixed(0)}%`}
              percent={m.ram_percent}
              sub={`${formatMb(m.ram_used_mb)} of ${formatMb(m.ram_total_mb)}`}
            />
            <Stat
              label="Swap"
              value={`${m.swap_percent.toFixed(0)}%`}
              percent={m.swap_percent}
              sub={formatMb(m.swap_used_mb)}
            />
            <Stat label="Disk /" value={`${m.disk_used_percent.toFixed(0)}%`} percent={m.disk_used_percent} />
            <Stat
              label="Network"
              value={`↓${m.net_rx_kbps.toFixed(0)} ↑${m.net_tx_kbps.toFixed(0)}`}
              sub="KB/s"
            />
            <Stat
              label="CPU temp"
              value={m.cpu_temp_c != null ? `${m.cpu_temp_c.toFixed(0)}°C` : "—"}
              sub={m.cpu_temp_c == null ? "No sensor exposed" : undefined}
            />
            <Stat
              label="Battery"
              value={m.battery_percent != null ? `${m.battery_percent.toFixed(0)}%` : "—"}
              sub={m.battery_percent == null ? "No battery detected" : undefined}
            />
            <Stat label="GPU" value="—" sub="GPU telemetry needs NVIDIA proprietary driver (not installed)" />
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>CPU · last {history.length * 2}s</CardTitle>
              </CardHeader>
              <CardContent>
                <Sparkline className="h-24 w-full" values={history.map((h) => h.cpu)} label="CPU history" />
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Memory · last {history.length * 2}s</CardTitle>
              </CardHeader>
              <CardContent>
                <Sparkline
                  className="h-24 w-full"
                  values={history.map((h) => h.ram)}
                  label="Memory history"
                />
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </Page>
  );
}
