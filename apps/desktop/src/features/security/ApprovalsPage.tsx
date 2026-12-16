import { Badge, Button, Card, CardContent, riskTone, StatePanel } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { Approval } from "@jarvis/shared-types";
import { CheckCircle2 } from "lucide-react";
import { useState } from "react";
import { api, ApiRequestError } from "../../lib/api-client";
import { formatRelative, formatTime } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";

interface DecisionResult {
  approval: Approval;
  execution: { outcome?: string; result?: unknown; error?: { code: string; message: string } } | null;
}

export function ApprovalCard({ a }: { a: Approval }) {
  const qc = useQueryClient();
  const [result, setResult] = useState<DecisionResult | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const decide = useMutation({
    mutationFn: (approve: boolean) =>
      api<DecisionResult>(`/approvals/${a.id}/decision`, { method: "POST", json: { approve } }),
    onSuccess: (r) => {
      setResult(r);
      void qc.invalidateQueries({ queryKey: ["approvals"] });
    },
    onError: (e) => setErr(e instanceof ApiRequestError ? e.message : String(e)),
  });
  const critical = a.risk_tier === "critical";
  return (
    <Card className={critical ? "border-danger/50" : "border-warn/40"}>
      <CardContent className="flex flex-col gap-3">
        <div className="flex items-center gap-2">
          <Badge tone={riskTone(a.risk_tier)}>{a.risk_tier}</Badge>
          <span className="font-mono text-sm">{a.tool_name}</span>
          <span className="ml-auto text-xs text-muted">expires {formatTime(a.expires_at)}</span>
        </div>
        <p className="text-sm">{a.action_summary}</p>
        <pre className="max-h-40 overflow-auto rounded-lg border border-line bg-canvas p-3 font-mono text-xs text-muted">
          {JSON.stringify(a.args, null, 2)}
        </pre>
        <p className="text-xs text-muted">
          Approving runs exactly these arguments once. Any change requires a new approval.
        </p>
        {err ? (
          <p role="alert" className="text-xs text-danger">
            {err}
          </p>
        ) : null}
        {result?.execution ? (
          <pre className="max-h-40 overflow-auto rounded-lg border border-ok/40 bg-canvas p-3 font-mono text-xs">
            {JSON.stringify(result.execution, null, 2)}
          </pre>
        ) : (
          <div className="flex gap-2">
            <Button
              variant={critical ? "danger" : "primary"}
              onClick={() => decide.mutate(true)}
              disabled={decide.isPending}
            >
              Approve & run
            </Button>
            <Button variant="outline" onClick={() => decide.mutate(false)} disabled={decide.isPending}>
              Reject
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export default function ApprovalsPage() {
  const pending = useQuery({
    queryKey: keys.approvals("pending"),
    queryFn: () => api<{ approvals: Approval[] }>("/approvals?status=pending"),
  });
  const recent = useQuery({
    queryKey: keys.approvals(),
    queryFn: () => api<{ approvals: Approval[] }>("/approvals"),
  });
  return (
    <Page
      title="Pending approvals"
      subtitle="SCR-078 · high and critical actions wait here; approvals expire after 5 minutes"
    >
      <QueryState query={pending}>
        {(d) =>
          d.approvals.length === 0 ? (
            <StatePanel icon={<CheckCircle2 />} title="Nothing waiting for approval" />
          ) : (
            <div className="grid gap-4">
              {d.approvals.map((a) => (
                <ApprovalCard key={a.id} a={a} />
              ))}
            </div>
          )
        }
      </QueryState>
      <h2 className="mt-2 text-sm font-semibold">Recent decisions</h2>
      <QueryState query={recent}>
        {(d) => (
          <Card className="overflow-hidden">
            <table className="w-full text-sm">
              <tbody>
                {d.approvals
                  .filter((a) => a.status !== "pending")
                  .slice(0, 25)
                  .map((a) => (
                    <tr key={a.id} className="border-b border-line/50 last:border-0">
                      <td className="px-4 py-2 font-mono text-xs">{a.tool_name}</td>
                      <td className="px-4 py-2">
                        <Badge tone={riskTone(a.risk_tier)}>{a.risk_tier}</Badge>
                      </td>
                      <td className="px-4 py-2">
                        <Badge tone={a.status === "approved" ? "ok" : "neutral"}>{a.status}</Badge>
                      </td>
                      <td className="px-4 py-2 text-right text-xs text-muted">
                        {formatRelative(a.requested_at)}
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </Card>
        )}
      </QueryState>
    </Page>
  );
}
