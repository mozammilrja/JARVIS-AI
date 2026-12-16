import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Textarea } from "@jarvis/ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import type { Approval, Conversation, ReadyStatus } from "@jarvis/shared-types";
import { ArrowRight, Send } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { api } from "../../lib/api-client";
import { formatMb, formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { useLive } from "../../stores/live";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { Meter, Sparkline } from "../system/Sparkline";
import { useMetrics } from "../system/TelemetryPage";

function Health() {
  const ready = useQuery({
    queryKey: keys.ready,
    queryFn: () => api<ReadyStatus>("/ready"),
    refetchInterval: 15_000,
  });
  return (
    <Card>
      <CardHeader>
        <CardTitle>Systems</CardTitle>
      </CardHeader>
      <CardContent>
        <QueryState query={ready}>
          {(r) => {
            const rows: [string, string, "ok" | "warn" | "danger"][] = [
              ["Backend", `v${r.version}`, "ok"],
              [
                "Local AI (Ollama)",
                r.ai.online ? `online · v${r.ai.version ?? "?"}` : "offline",
                r.ai.online ? "ok" : "danger",
              ],
              ["Loaded model", r.ai.loaded_models?.[0]?.name ?? "none (loads on demand)", "ok"],
              ["Desktop session", `${r.platform.session_type ?? "?"} · ${r.platform.desktop ?? ""}`, "ok"],
              [
                "Vector search",
                r.database.vector_search ? "sqlite-vec" : "NumPy fallback",
                r.database.vector_search ? "ok" : "warn",
              ],
              [
                "Keyring",
                r.keyring_available ? "unlocked" : "unavailable",
                r.keyring_available ? "ok" : "warn",
              ],
              ["Tools registered", String(r.tools_registered), "ok"],
            ];
            return (
              <ul className="flex flex-col gap-2 text-sm">
                {rows.map(([k, v, t]) => (
                  <li key={k} className="flex items-center justify-between gap-2">
                    <span className="text-muted">{k}</span>
                    <Badge tone={t}>{v}</Badge>
                  </li>
                ))}
              </ul>
            );
          }}
        </QueryState>
      </CardContent>
    </Card>
  );
}

function QuickAsk() {
  const [text, setText] = useState("");
  const navigate = useNavigate();
  const ask = useMutation({
    mutationFn: async (content: string) => {
      const c = await api<Conversation>("/conversations", { method: "POST", json: {} });
      await api(`/conversations/${c.id}/messages`, { method: "POST", json: { content } });
      return c;
    },
    onSuccess: (c) => navigate(`/chat/${c.id}`),
  });
  return (
    <Card className="border-cyan/30">
      <CardContent className="flex gap-2">
        <Textarea
          rows={2}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && text.trim()) {
              e.preventDefault();
              ask.mutate(text.trim());
            }
          }}
          placeholder="What can I do for you?"
          aria-label="Ask JARVIS"
        />
        <Button
          variant="primary"
          size="icon"
          aria-label="Ask"
          disabled={!text.trim() || ask.isPending}
          onClick={() => ask.mutate(text.trim())}
        >
          <Send />
        </Button>
      </CardContent>
    </Card>
  );
}

export default function CommandCenter() {
  const m = useMetrics();
  const history = useLive((s) => s.metricsHistory);
  const convs = useQuery({
    queryKey: keys.conversations(),
    queryFn: () => api<{ conversations: Conversation[] }>("/conversations"),
  });
  const pending = useQuery({
    queryKey: keys.approvals("pending"),
    queryFn: () => api<{ approvals: Approval[] }>("/approvals?status=pending"),
  });
  return (
    <Page title="Command Center" subtitle="SCR-007">
      <QuickAsk />
      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Live resources</CardTitle>
            <Link to="/system" className="text-xs text-cyan">
              Details →
            </Link>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-6">
            <div className="flex flex-col gap-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted">CPU</span>
                <span className="font-mono">{m ? `${m.cpu_percent.toFixed(0)}%` : "—"}</span>
              </div>
              <Meter value={m?.cpu_percent ?? 0} />
              <Sparkline className="h-14 w-full" values={history.map((h) => h.cpu)} label="CPU" />
            </div>
            <div className="flex flex-col gap-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted">Memory</span>
                <span className="font-mono">
                  {m ? `${formatMb(m.ram_used_mb)} / ${formatMb(m.ram_total_mb)}` : "—"}
                </span>
              </div>
              <Meter value={m?.ram_percent ?? 0} />
              <Sparkline className="h-14 w-full" values={history.map((h) => h.ram)} label="Memory" />
            </div>
          </CardContent>
        </Card>
        <Health />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recent conversations</CardTitle>
            <Link to="/chat" className="text-xs text-cyan">
              All →
            </Link>
          </CardHeader>
          <CardContent>
            <QueryState query={convs}>
              {(d) =>
                d.conversations.length === 0 ? (
                  <p className="text-sm text-muted">No conversations yet.</p>
                ) : (
                  <ul className="flex flex-col gap-1">
                    {d.conversations.slice(0, 6).map((c) => (
                      <li key={c.id}>
                        <Link
                          to={`/chat/${c.id}`}
                          className="flex items-center justify-between gap-2 rounded-lg px-2 py-1.5 text-sm hover:bg-elevated"
                        >
                          <span className="truncate">{c.title}</span>
                          <span className="shrink-0 font-mono text-[10px] text-muted">
                            {formatRelative(c.updated_at)}
                          </span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                )
              }
            </QueryState>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Waiting for you</CardTitle>
          </CardHeader>
          <CardContent>
            <QueryState query={pending}>
              {(d) =>
                d.approvals.length === 0 ? (
                  <p className="text-sm text-muted">No pending approvals.</p>
                ) : (
                  <Link
                    to="/security/approvals"
                    className="flex items-center justify-between rounded-lg border border-warn/40 p-3 text-sm"
                  >
                    <span>{d.approvals.length} action(s) need approval</span>
                    <ArrowRight className="size-4" />
                  </Link>
                )
              }
            </QueryState>
          </CardContent>
        </Card>
      </div>
    </Page>
  );
}
