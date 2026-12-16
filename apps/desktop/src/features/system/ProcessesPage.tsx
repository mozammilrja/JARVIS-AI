import { Button, Card } from "@jarvis/ui";
import { useQuery } from "@tanstack/react-query";
import type { ProcessInfo } from "@jarvis/shared-types";
import { useState } from "react";
import { api } from "../../lib/api-client";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";

export default function ProcessesPage() {
  const [sort, setSort] = useState<"memory" | "cpu">("memory");
  const q = useQuery({
    queryKey: keys.processes(sort),
    queryFn: () => api<{ processes: ProcessInfo[] }>(`/system/processes?sort_by=${sort}&limit=40`),
    refetchInterval: 5000,
  });
  return (
    <Page
      title="Processes"
      subtitle="SCR-054 · top processes, refreshed every 5 s (read-only)"
      actions={
        <div className="flex gap-2">
          <Button
            size="sm"
            variant={sort === "memory" ? "primary" : "secondary"}
            onClick={() => setSort("memory")}
          >
            Memory
          </Button>
          <Button size="sm" variant={sort === "cpu" ? "primary" : "secondary"} onClick={() => setSort("cpu")}>
            CPU
          </Button>
        </div>
      }
    >
      <QueryState query={q} rows={8}>
        {(d) => (
          <Card className="overflow-hidden">
            <table className="w-full text-sm">
              <thead className="border-b border-line text-left font-mono text-[11px] tracking-wider text-muted uppercase">
                <tr>
                  <th className="px-4 py-2">PID</th>
                  <th className="px-4 py-2">Name</th>
                  <th className="px-4 py-2">User</th>
                  <th className="px-4 py-2 text-right">CPU %</th>
                  <th className="px-4 py-2 text-right">RSS</th>
                  <th className="px-4 py-2">Status</th>
                </tr>
              </thead>
              <tbody>
                {d.processes.map((p) => (
                  <tr key={p.pid} className="border-b border-line/50 last:border-0 hover:bg-elevated/50">
                    <td className="px-4 py-1.5 font-mono text-xs text-muted">{p.pid}</td>
                    <td className="px-4 py-1.5">{p.name}</td>
                    <td className="px-4 py-1.5 text-muted">{p.user ?? "—"}</td>
                    <td className="px-4 py-1.5 text-right font-mono">{p.cpu_percent.toFixed(1)}</td>
                    <td className="px-4 py-1.5 text-right font-mono">{p.rss_mb.toFixed(0)} MB</td>
                    <td className="px-4 py-1.5 text-muted">{p.status}</td>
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
