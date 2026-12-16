import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { DesktopApp } from "@jarvis/shared-types";
import { Play, Trash2 } from "lucide-react";
import { useMemo, useState } from "react";
import { api, ApiRequestError } from "../../lib/api-client";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";

export function FolderRoots() {
  const qc = useQueryClient();
  const [draft, setDraft] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const roots = useQuery({
    queryKey: keys.roots,
    queryFn: () => api<{ roots: string[] }>("/security/fs-roots"),
  });
  const save = useMutation({
    mutationFn: (next: string[]) =>
      api<{ roots: string[] }>("/security/fs-roots", { method: "PUT", json: { roots: next } }),
    onSuccess: () => {
      setDraft("");
      setErr(null);
      void qc.invalidateQueries({ queryKey: keys.roots });
    },
    onError: (e) => setErr(e instanceof ApiRequestError ? e.message : String(e)),
  });
  return (
    <Card>
      <CardHeader>
        <CardTitle>Approved folders</CardTitle>
        <span className="text-xs text-muted">
          File tools can only touch paths inside these (symlinks resolved, secrets excluded).
        </span>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <QueryState query={roots}>
          {(d) => (
            <ul className="flex flex-col gap-1">
              {d.roots.length === 0 ? (
                <li className="text-sm text-muted">No folders approved — file tools are blocked.</li>
              ) : null}
              {d.roots.map((r) => (
                <li key={r} className="flex items-center gap-2 rounded-lg border border-line px-3 py-1.5">
                  <span className="flex-1 font-mono text-xs">{r}</span>
                  <Button
                    size="icon"
                    variant="ghost"
                    aria-label={`Remove ${r}`}
                    onClick={() => save.mutate(d.roots.filter((x) => x !== r))}
                  >
                    <Trash2 />
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </QueryState>
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (draft.trim()) save.mutate([...(roots.data?.roots ?? []), draft.trim()]);
          }}
        >
          <Input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="/home/you/Projects"
            aria-label="Folder path"
          />
          <Button type="submit" variant="primary" disabled={save.isPending}>
            Add
          </Button>
        </form>
        {err ? (
          <p role="alert" className="text-xs text-danger">
            {err}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}

function AppAllowlist() {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const apps = useQuery({ queryKey: keys.apps, queryFn: () => api<{ apps: DesktopApp[] }>("/desktop/apps") });
  const toggle = useMutation({
    mutationFn: ({ id, allowed }: { id: string; allowed: boolean }) =>
      api(`/desktop/apps/${encodeURIComponent(id)}`, { method: "PATCH", json: { is_allowed: allowed } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.apps }),
  });
  const launch = useMutation({
    mutationFn: (id: string) =>
      api("/tools/execute", {
        method: "POST",
        json: { tool: "desktop.launch_app", args: { desktop_id: id } },
      }),
    onSuccess: (_d, id) => setMsg(`Launched ${id}`),
    onError: (e) => setMsg(e instanceof ApiRequestError ? `${e.code}: ${e.message}` : String(e)),
  });
  const filtered = useMemo(
    () => (apps.data?.apps ?? []).filter((a) => !q || a.name.toLowerCase().includes(q.toLowerCase())),
    [apps.data, q],
  );
  return (
    <Card>
      <CardHeader>
        <CardTitle>Application allowlist</CardTitle>
        <Input
          className="w-56"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Filter apps"
          aria-label="Filter apps"
        />
      </CardHeader>
      {msg ? <p className="px-4 pt-3 font-mono text-xs text-muted">{msg}</p> : null}
      <QueryState query={apps} rows={6}>
        {() => (
          <ul className="max-h-[480px] divide-y divide-line/50 overflow-y-auto">
            {filtered.map((a) => (
              <li key={a.desktop_id} className="flex items-center gap-3 px-4 py-2">
                <span className="flex-1 text-sm">
                  {a.name}
                  <span className="ml-2 font-mono text-[10px] text-muted">{a.desktop_id}</span>
                </span>
                {a.allowed ? <Badge tone="ok">allowed</Badge> : <Badge>blocked</Badge>}
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => toggle.mutate({ id: a.desktop_id, allowed: !a.allowed })}
                >
                  {a.allowed ? "Block" : "Allow"}
                </Button>
                <Button
                  size="icon"
                  variant="ghost"
                  aria-label={`Launch ${a.name}`}
                  disabled={!a.allowed || launch.isPending}
                  onClick={() => launch.mutate(a.desktop_id)}
                >
                  <Play />
                </Button>
              </li>
            ))}
          </ul>
        )}
      </QueryState>
    </Card>
  );
}

export default function SandboxPage() {
  return (
    <Page
      title="Apps & folders"
      subtitle="SCR-080 · sandbox boundaries; every change here is audit-logged as a critical policy change"
    >
      <FolderRoots />
      <AppAllowlist />
    </Page>
  );
}
