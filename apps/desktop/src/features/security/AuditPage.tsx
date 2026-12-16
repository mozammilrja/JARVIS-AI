import { Badge, Button, Card, riskTone } from "@jarvis/ui";
import { useQuery } from "@tanstack/react-query";
import type { AuditEntry } from "@jarvis/shared-types";
import { ShieldAlert, ShieldCheck } from "lucide-react";
import { api } from "../../lib/api-client";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";

const outcomeTone = {
  allowed: "ok",
  approved: "cyan",
  denied: "warn",
  failed: "danger",
  emergency_stopped: "danger",
} as const;

export default function AuditPage() {
  const q = useQuery({
    queryKey: keys.audit,
    queryFn: () => api<{ entries: AuditEntry[] }>("/audit?limit=200"),
  });
  const verify = useQuery({
    queryKey: keys.auditVerify,
    queryFn: () => api<{ valid: boolean; checked: number; broken_at_seq: number | null }>("/audit/verify"),
  });
  return (
    <Page
      title="Audit log"
      subtitle="SCR-079 · append-only, SHA-256 hash-chained record of every tool call and policy change"
      actions={
        <div className="flex items-center gap-2">
          {verify.data ? (
            verify.data.valid ? (
              <Badge tone="ok">
                <ShieldCheck className="size-3" /> chain intact · {verify.data.checked}
              </Badge>
            ) : (
              <Badge tone="danger">
                <ShieldAlert className="size-3" /> broken at #{verify.data.broken_at_seq}
              </Badge>
            )
          ) : null}
          <Button size="sm" onClick={() => void verify.refetch()}>
            Verify chain
          </Button>
        </div>
      }
    >
      <QueryState query={q} rows={10}>
        {(d) => (
          <Card className="overflow-hidden">
            <table className="w-full text-sm">
              <thead className="border-b border-line text-left font-mono text-[11px] tracking-wider text-muted uppercase">
                <tr>
                  <th className="px-3 py-2">#</th>
                  <th className="px-3 py-2">Event</th>
                  <th className="px-3 py-2">Target</th>
                  <th className="px-3 py-2">Actor</th>
                  <th className="px-3 py-2">Risk</th>
                  <th className="px-3 py-2">Outcome</th>
                  <th className="px-3 py-2 text-right">When</th>
                </tr>
              </thead>
              <tbody>
                {d.entries.map((e) => (
                  <tr
                    key={e.id}
                    className="border-b border-line/50 align-top last:border-0"
                    title={e.details_redacted_json}
                  >
                    <td className="px-3 py-1.5 font-mono text-xs text-muted">{e.seq}</td>
                    <td className="px-3 py-1.5 font-mono text-xs">{e.event_type}</td>
                    <td className="px-3 py-1.5 font-mono text-xs">{e.target_resource ?? "—"}</td>
                    <td className="px-3 py-1.5 text-xs text-muted">{e.actor}</td>
                    <td className="px-3 py-1.5">
                      <Badge tone={riskTone(e.risk_tier)}>{e.risk_tier}</Badge>
                    </td>
                    <td className="px-3 py-1.5">
                      <Badge tone={outcomeTone[e.outcome]}>{e.outcome}</Badge>
                    </td>
                    <td className="px-3 py-1.5 text-right text-xs text-muted">
                      {formatRelative(e.created_at)}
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
