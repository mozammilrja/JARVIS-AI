import { Badge, Button, Card, CardContent, CardHeader, CardTitle, StatePanel } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { MetricsSnapshot, SystemAlert } from "@jarvis/shared-types";
import { BellOff } from "lucide-react";
import { api } from "../../lib/api-client";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { Sparkline } from "./Sparkline";

export default function HistoryPage() {
  const qc = useQueryClient();
  const hist = useQuery({
    queryKey: keys.metrics(240),
    queryFn: () => api<{ history: MetricsSnapshot[] }>("/system/metrics?history_minutes=240"),
    refetchInterval: 60_000,
  });
  const alerts = useQuery({
    queryKey: keys.alerts,
    queryFn: () => api<{ alerts: SystemAlert[] }>("/system/alerts"),
  });
  const ack = useMutation({
    mutationFn: (id: string) => api(`/system/alerts/${id}/acknowledge`, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.alerts }),
  });
  return (
    <Page
      title="History & alerts"
      subtitle="SCR-057 / SCR-058 · snapshots persisted every 30 s; alerts fire after 3 sustained breaches"
    >
      <Card>
        <CardHeader>
          <CardTitle>Last 4 hours</CardTitle>
        </CardHeader>
        <CardContent>
          <QueryState query={hist} rows={2}>
            {(d) =>
              d.history.length < 2 ? (
                <StatePanel
                  title="Not enough history yet"
                  description="Snapshots are stored every 30 seconds while JARVIS runs."
                />
              ) : (
                <div className="grid gap-4 md:grid-cols-2">
                  <div>
                    <p className="mb-1 text-xs text-muted">CPU %</p>
                    <Sparkline
                      className="h-24 w-full"
                      values={d.history.map((h) => h.cpu_percent)}
                      label="CPU history"
                    />
                  </div>
                  <div>
                    <p className="mb-1 text-xs text-muted">Memory used %</p>
                    <Sparkline
                      className="h-24 w-full"
                      values={d.history.map((h) => (h.ram_used_mb / h.ram_total_mb) * 100)}
                      label="Memory history"
                    />
                  </div>
                </div>
              )
            }
          </QueryState>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Active alerts</CardTitle>
        </CardHeader>
        <CardContent>
          <QueryState query={alerts}>
            {(d) =>
              d.alerts.length === 0 ? (
                <StatePanel icon={<BellOff />} title="No active alerts" />
              ) : (
                <ul className="flex flex-col gap-2">
                  {d.alerts.map((a) => (
                    <li key={a.id} className="flex items-center gap-3 rounded-lg border border-line p-3">
                      <Badge tone={a.severity === "critical" ? "danger" : "warn"}>{a.severity}</Badge>
                      <span className="flex-1 text-sm">{a.message}</span>
                      <span className="text-xs text-muted">{formatRelative(a.created_at)}</span>
                      <Button size="sm" onClick={() => ack.mutate(a.id)} disabled={ack.isPending}>
                        Acknowledge
                      </Button>
                    </li>
                  ))}
                </ul>
              )
            }
          </QueryState>
        </CardContent>
      </Card>
    </Page>
  );
}
