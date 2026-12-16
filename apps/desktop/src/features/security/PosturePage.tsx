import { Badge, Card, CardContent, CardHeader, CardTitle, cn, riskTone } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { ReadyStatus, ToolDescriptor } from "@jarvis/shared-types";
import { api } from "../../lib/api-client";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";

const MODES = ["default", "force_approval", "disabled"] as const;

export default function PosturePage() {
  const qc = useQueryClient();
  const ready = useQuery({ queryKey: keys.ready, queryFn: () => api<ReadyStatus>("/ready") });
  const tools = useQuery({ queryKey: keys.tools, queryFn: () => api<{ tools: ToolDescriptor[] }>("/tools") });
  const override = useMutation({
    mutationFn: ({ name, mode }: { name: string; mode: string }) =>
      api(`/tools/${name}/override`, { method: "PUT", json: { mode } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.tools }),
  });
  return (
    <Page
      title="Security posture"
      subtitle="SCR-077 · every action goes registry → schema → policy → approval → executor → audit"
    >
      <QueryState query={ready}>
        {(r) => (
          <div className="grid gap-4 md:grid-cols-4">
            {[
              ["Backend bind", "127.0.0.1 only", "ok"],
              ["Session auth", "per-boot bearer token", "ok"],
              [
                "OS keyring",
                r.keyring_available ? "available" : "unavailable",
                r.keyring_available ? "ok" : "warn",
              ],
              [
                "Emergency stop",
                r.emergency_stop.engaged ? "ENGAGED" : "armed",
                r.emergency_stop.engaged ? "danger" : "ok",
              ],
            ].map(([k, v, t]) => (
              <Card key={k}>
                <CardContent>
                  <p className="font-mono text-[11px] tracking-widest text-muted uppercase">{k}</p>
                  <p
                    className={cn(
                      "mt-1 text-sm font-medium",
                      t === "warn" && "text-warn",
                      t === "danger" && "text-danger",
                    )}
                  >
                    {v}
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </QueryState>
      <Card>
        <CardHeader>
          <CardTitle>Tool registry & policy matrix</CardTitle>
          <span className="text-xs text-muted">You can tighten policies, never loosen them.</span>
        </CardHeader>
        <QueryState query={tools} rows={6}>
          {(d) => (
            <table className="w-full text-sm">
              <thead className="border-b border-line text-left font-mono text-[11px] tracking-wider text-muted uppercase">
                <tr>
                  <th className="px-4 py-2">Tool</th>
                  <th className="px-4 py-2">Risk</th>
                  <th className="px-4 py-2">Policy</th>
                  <th className="px-4 py-2">Available</th>
                  <th className="px-4 py-2">Override</th>
                </tr>
              </thead>
              <tbody>
                {d.tools.map((t) => (
                  <tr key={t.name} className="border-b border-line/50 last:border-0" title={t.description}>
                    <td className="px-4 py-2 font-mono text-xs">{t.name}</td>
                    <td className="px-4 py-2">
                      <Badge tone={riskTone(t.risk_tier)}>{t.risk_tier}</Badge>
                    </td>
                    <td className="px-4 py-2 font-mono text-xs text-muted">
                      {t.policy_id} · {t.default_policy}
                    </td>
                    <td className="px-4 py-2">
                      {t.available ? <Badge tone="ok">yes</Badge> : <Badge>unsupported</Badge>}
                    </td>
                    <td className="px-4 py-2">
                      <select
                        aria-label={`Policy override for ${t.name}`}
                        value={t.override ?? "default"}
                        onChange={(e) => override.mutate({ name: t.name, mode: e.target.value })}
                        className="rounded-md border border-line bg-canvas px-2 py-1 text-xs"
                      >
                        {MODES.map((m) => (
                          <option key={m} value={m}>
                            {m}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </QueryState>
      </Card>
    </Page>
  );
}
