import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  ConfirmButton,
  Input,
  StatePanel,
} from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { DevWorkspace } from "@jarvis/shared-types";
import { FolderGit2, FolderPlus, Trash2 } from "lucide-react";
import { useId, useState } from "react";
import { Link, useNavigate } from "react-router";
import { api } from "../../lib/api-client";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { ActionFeedback } from "./shared";

/** Client-side checks mirroring the backend jail rules; the backend re-validates (SEC-004). */
export function validateWorkspacePath(raw: string): string | null {
  const p = raw.trim();
  if (!p) return "Enter the folder path of a local project.";
  if (!p.startsWith("/")) return "Use an absolute path, e.g. /home/you/projects/app.";
  if (p.split("/").includes("..")) return "The path may not contain '..'.";
  if (p === "/" || /^\/home\/[^/]+\/?$/.test(p) || p === "~")
    return "Choose a project folder, not the filesystem root or your whole home folder.";
  if (/^\/(etc|proc|sys|dev)(\/|$)/.test(p)) return "System folders cannot be workspaces.";
  return null;
}

export function RegisterWorkspaceForm() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const id = useId();
  const [path, setPath] = useState("");
  const [name, setName] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const register = useMutation({
    mutationFn: (b: { root_path: string; name?: string }) =>
      api<DevWorkspace>("/developer/workspaces", { method: "POST", json: b }),
    onSuccess: (ws) => {
      void qc.invalidateQueries({ queryKey: keys.devWorkspaces });
      navigate(`/developer/workspaces/${ws.id}`);
    },
  });
  return (
    <form
      aria-label="Register workspace"
      className="flex flex-col gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        const problem = validateWorkspacePath(path);
        setErr(problem);
        if (problem) return;
        register.mutate({
          root_path: path.trim().replace(/\/+$/, ""),
          ...(name.trim() ? { name: name.trim() } : {}),
        });
      }}
    >
      <div className="flex flex-wrap items-end gap-2">
        <label className="flex min-w-72 flex-1 flex-col gap-1 text-sm" htmlFor={`${id}-path`}>
          Project folder
          <Input
            id={`${id}-path`}
            value={path}
            maxLength={4096}
            onChange={(e) => setPath(e.target.value)}
            placeholder="/home/you/projects/my-app"
            aria-invalid={err ? true : undefined}
            aria-describedby={`${id}-help`}
            className="font-mono text-xs"
          />
        </label>
        <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-name`}>
          Display name (optional)
          <Input id={`${id}-name`} value={name} maxLength={120} onChange={(e) => setName(e.target.value)} />
        </label>
        <Button type="submit" variant="primary" disabled={register.isPending}>
          <FolderPlus /> Register
        </Button>
      </div>
      <p id={`${id}-help`} className="text-xs text-muted">
        JARVIS only reads and runs fixed commands inside registered workspaces. Secret files (.env, keys) are
        always excluded.
      </p>
      {err ? (
        <p role="alert" className="text-xs text-danger">
          {err}
        </p>
      ) : null}
      <ActionFeedback error={register.error} />
    </form>
  );
}

function WorkspaceRow({ w }: { w: DevWorkspace }) {
  const qc = useQueryClient();
  const remove = useMutation({
    mutationFn: () => api(`/developer/workspaces/${w.id}`, { method: "DELETE" }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: keys.devWorkspaces }),
  });
  return (
    <li className="flex items-center gap-3 px-4 py-3">
      <FolderGit2 className="size-4 shrink-0 text-muted" />
      <div className="min-w-0 flex-1">
        <Link
          to={`/developer/workspaces/${w.id}`}
          className="text-sm font-medium hover:text-cyan hover:underline"
        >
          {w.name}
        </Link>
        <p className="truncate font-mono text-[11px] text-muted">{w.root_path}</p>
        <ActionFeedback error={remove.error} />
      </div>
      {w.primary_language ? <Badge tone="cyan">{w.primary_language}</Badge> : null}
      {w.git_remote_url ? <Badge>git</Badge> : null}
      <span className="w-24 text-right text-xs text-muted">
        {w.last_scanned_at ? `scanned ${formatRelative(w.last_scanned_at)}` : "not scanned"}
      </span>
      <ConfirmButton
        label={`Remove workspace ${w.name}`}
        confirmLabel="Remove"
        prompt="Unregister? Files are not touched."
        icon={<Trash2 />}
        disabled={remove.isPending}
        onConfirm={() => remove.mutate()}
      />
    </li>
  );
}

export default function WorkspacesPage() {
  const list = useQuery({
    queryKey: keys.devWorkspaces,
    queryFn: () => api<{ workspaces: DevWorkspace[] }>("/developer/workspaces"),
  });
  return (
    <Page title="Developer workspaces" subtitle="SCR-044 · approved local repositories JARVIS may inspect">
      <Card>
        <CardHeader>
          <CardTitle>Add a repository</CardTitle>
        </CardHeader>
        <CardContent>
          <RegisterWorkspaceForm />
        </CardContent>
      </Card>
      <QueryState query={list} rows={3}>
        {(d) =>
          d.workspaces.length === 0 ? (
            <StatePanel icon={<FolderGit2 />} title="Add a local project repository" />
          ) : (
            <Card>
              <ul className="divide-y divide-line/50" aria-label="Workspaces">
                {d.workspaces.map((w) => (
                  <WorkspaceRow key={w.id} w={w} />
                ))}
              </ul>
            </Card>
          )
        }
      </QueryState>
    </Page>
  );
}
