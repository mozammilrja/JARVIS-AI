import { Badge, Button, Card, Spinner } from "@jarvis/ui";
import { useQuery } from "@tanstack/react-query";
import type { DevAdapter } from "@jarvis/shared-types";
import { RefreshCw } from "lucide-react";
import { api } from "../../lib/api-client";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";

export default function AdaptersPage() {
  const adapters = useQuery({
    queryKey: keys.adapters,
    queryFn: () => api<{ adapters: DevAdapter[] }>("/developer/adapters"),
    staleTime: 5 * 60_000,
  });
  return (
    <Page
      title="Developer tool adapters"
      subtitle="SCR-052 · installed tools JARVIS can hand work to; missing tools fall back to built-in features"
      actions={
        <Button size="sm" onClick={() => void adapters.refetch()} disabled={adapters.isFetching}>
          {adapters.isFetching ? <Spinner /> : <RefreshCw />} Re-probe
        </Button>
      }
    >
      <QueryState query={adapters} rows={6}>
        {(d) => (
          <Card className="overflow-hidden">
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-muted">
                <tr className="border-b border-line">
                  <th className="px-4 py-2 font-medium">Tool</th>
                  <th className="px-4 py-2 font-medium">Status</th>
                  <th className="px-4 py-2 font-medium">Mode</th>
                  <th className="px-4 py-2 font-medium">Version</th>
                  <th className="px-4 py-2 font-medium">Executable</th>
                </tr>
              </thead>
              <tbody>
                {d.adapters.map((a) => (
                  <tr key={a.adapter_key} className="border-b border-line/50 last:border-0">
                    <td className="px-4 py-2">{a.display_name}</td>
                    <td className="px-4 py-2">
                      <Badge tone={a.is_detected ? "ok" : "neutral"}>
                        {a.is_detected ? "detected" : "not found"}
                      </Badge>
                    </td>
                    <td className="px-4 py-2 text-xs">
                      {a.integration_mode === "cli" ? "CLI" : "fallback only"}
                      {a.capabilities.open_path ? <Badge className="ml-1">opens files</Badge> : null}
                    </td>
                    <td className="px-4 py-2 font-mono text-xs text-muted">
                      {a.capabilities.version ?? "—"}
                    </td>
                    <td className="px-4 py-2 font-mono text-xs text-muted">{a.executable_path ?? "—"}</td>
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
