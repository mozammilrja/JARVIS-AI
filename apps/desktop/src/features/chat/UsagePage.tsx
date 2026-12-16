import { Badge, Button, Card, CardContent, CardHeader, CardTitle, StatePanel } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { ModelInfo, ModelRecommendation, ReadyStatus, UsageRow } from "@jarvis/shared-types";
import { api } from "../../lib/api-client";
import { formatMb } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";

export default function UsagePage() {
  const qc = useQueryClient();
  const usage = useQuery({
    queryKey: keys.usage,
    queryFn: () => api<{ by_model: UsageRow[] }>("/ai/usage?days=30"),
  });
  const models = useQuery({
    queryKey: keys.models,
    queryFn: () => api<{ models: ModelInfo[]; recommendation: ModelRecommendation }>("/ai/models"),
  });
  const ready = useQuery({
    queryKey: keys.ready,
    queryFn: () => api<ReadyStatus>("/ready"),
    refetchInterval: 10_000,
  });
  const unload = useMutation({
    mutationFn: (name: string) => api(`/ai/models/${encodeURIComponent(name)}/unload`, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.ready }),
  });
  const loaded = ready.data?.ai.loaded_models ?? [];
  return (
    <Page
      title="AI usage & models"
      subtitle="SCR-017 · token, latency and cost tracking (local inference is free)"
    >
      <Card>
        <CardHeader>
          <CardTitle>Last 30 days</CardTitle>
        </CardHeader>
        <QueryState query={usage}>
          {(d) =>
            d.by_model.length === 0 ? (
              <CardContent>
                <StatePanel title="No AI usage recorded yet" />
              </CardContent>
            ) : (
              <table className="w-full text-sm">
                <thead className="border-b border-line text-left font-mono text-[11px] tracking-wider text-muted uppercase">
                  <tr>
                    <th className="px-4 py-2">Model</th>
                    <th className="px-4 py-2 text-right">Requests</th>
                    <th className="px-4 py-2 text-right">Prompt tok</th>
                    <th className="px-4 py-2 text-right">Output tok</th>
                    <th className="px-4 py-2 text-right">Avg latency</th>
                    <th className="px-4 py-2 text-right">Cost</th>
                  </tr>
                </thead>
                <tbody>
                  {d.by_model.map((u) => (
                    <tr key={u.model_name} className="border-b border-line/50 last:border-0">
                      <td className="px-4 py-2 font-mono text-xs">
                        {u.model_name}{" "}
                        {u.is_local ? <Badge tone="ok">local</Badge> : <Badge tone="warn">cloud</Badge>}
                      </td>
                      <td className="px-4 py-2 text-right font-mono">{u.requests}</td>
                      <td className="px-4 py-2 text-right font-mono">{u.prompt_tokens}</td>
                      <td className="px-4 py-2 text-right font-mono">{u.completion_tokens}</td>
                      <td className="px-4 py-2 text-right font-mono">
                        {(u.avg_latency_ms / 1000).toFixed(1)} s
                      </td>
                      <td className="px-4 py-2 text-right font-mono">${u.cost_usd.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )
          }
        </QueryState>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Installed models</CardTitle>
        </CardHeader>
        <QueryState query={models}>
          {(m) => (
            <ul className="divide-y divide-line/50">
              {m.models.map((x) => {
                const live = loaded.find((l) => l.name === x.name);
                return (
                  <li key={x.name} className="flex items-center gap-3 px-4 py-2.5">
                    <span className="flex-1 font-mono text-sm">{x.name}</span>
                    <span className="text-xs text-muted">
                      {x.parameter_size} · {x.size_bytes ? formatMb(x.size_bytes / 1048576) : ""}
                    </span>
                    {x.name === m.recommendation.chat_model ? <Badge tone="cyan">recommended</Badge> : null}
                    {live ? (
                      <>
                        <Badge tone="ok">loaded · {live.vram_mb} MB VRAM</Badge>
                        <Button size="sm" variant="outline" onClick={() => unload.mutate(x.name)}>
                          Unload
                        </Button>
                      </>
                    ) : null}
                  </li>
                );
              })}
            </ul>
          )}
        </QueryState>
      </Card>
    </Page>
  );
}
