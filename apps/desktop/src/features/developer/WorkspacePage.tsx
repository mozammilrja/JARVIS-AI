import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Spinner,
  StatePanel,
  Tabs,
} from "@jarvis/ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import type {
  DevWorkspace,
  FileRead,
  RepoScan,
  SecretScanResult,
  VulnerabilityReport,
} from "@jarvis/shared-types";
import { FileCode, FolderGit2, RefreshCw, ShieldCheck, ShieldX } from "lucide-react";
import { useId, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { api } from "../../lib/api-client";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { ActionFeedback, UntrustedText, useTool } from "./shared";
import { GitTab, HttpTab, RunTab, SqliteTab } from "./WorkspaceTools";

const TABS = [
  { id: "overview", label: "Overview" },
  { id: "files", label: "Files" },
  { id: "git", label: "Git" },
  { id: "tests", label: "Tests & build" },
  { id: "deps", label: "Dependencies" },
  { id: "secrets", label: "Secret scan" },
  { id: "database", label: "SQLite" },
  { id: "http", label: "HTTP tester" },
] as const;
type TabId = (typeof TABS)[number]["id"];

function useScan(wid: string) {
  return useQuery({
    queryKey: keys.devScan(wid),
    queryFn: () => api<RepoScan>(`/developer/workspaces/${wid}/scan`),
    staleTime: 5 * 60_000,
  });
}

function OverviewTab({ wid }: { wid: string }) {
  const scan = useScan(wid);
  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-2">
        <Button size="sm" onClick={() => void scan.refetch()} disabled={scan.isFetching}>
          {scan.isFetching ? <Spinner /> : <RefreshCw />} Rescan
        </Button>
        {scan.data?.truncated ? <Badge tone="warn">large repo · scan truncated</Badge> : null}
      </div>
      <QueryState query={scan} rows={4}>
        {(s) => (
          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Languages</CardTitle>
                <span className="text-xs text-muted">{s.file_count} files</span>
              </CardHeader>
              <CardContent className="flex flex-col gap-2">
                {s.languages.length === 0 ? (
                  <p className="text-sm text-muted">No source files recognised.</p>
                ) : null}
                {s.languages.map((l) => (
                  <div key={l.language} className="flex items-center gap-2 text-sm">
                    <span className="w-28 shrink-0">{l.language}</span>
                    <div
                      className="h-2 flex-1 overflow-hidden rounded-full bg-elevated"
                      role="meter"
                      aria-label={`${l.language} share`}
                      aria-valuemin={0}
                      aria-valuemax={100}
                      aria-valuenow={l.percent}
                    >
                      <div className="h-full bg-cyan" style={{ width: `${l.percent}%` }} />
                    </div>
                    <span className="w-14 text-right font-mono text-xs text-muted">{l.percent}%</span>
                  </div>
                ))}
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Symbols</CardTitle>
                <span className="text-xs text-muted">{Object.keys(s.symbols).length} files with exports</span>
              </CardHeader>
              <CardContent>
                <ul className="max-h-72 overflow-y-auto font-mono text-xs">
                  {Object.entries(s.symbols).map(([file, syms]) => (
                    <li key={file} className="mb-2">
                      <p className="text-muted">{file}</p>
                      <p className="break-words">{syms.join(" · ")}</p>
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          </div>
        )}
      </QueryState>
    </div>
  );
}

function FilesTab({ wid }: { wid: string }) {
  const id = useId();
  const scan = useScan(wid);
  const [path, setPath] = useState("");
  const [filter, setFilter] = useState("");
  const read = useTool<FileRead, string>("dev.read_file", (p) => ({ workspace_id: wid, path: p }));
  const open = (p: string) => {
    setPath(p);
    read.mutate(p);
  };
  const files = (scan.data?.tree_sample ?? []).filter(
    (f) => !filter || f.toLowerCase().includes(filter.toLowerCase()),
  );
  return (
    <div className="grid gap-4 lg:grid-cols-[280px_1fr]">
      <Card className="flex max-h-[600px] flex-col">
        <div className="border-b border-line p-2">
          <Input
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Filter files"
            aria-label="Filter files"
          />
        </div>
        <QueryState query={scan} rows={6}>
          {() => (
            <ul className="flex-1 overflow-y-auto p-1 font-mono text-xs" aria-label="Files">
              {files.map((f) => (
                <li key={f}>
                  <button
                    type="button"
                    onClick={() => open(f)}
                    aria-current={f === path ? "true" : undefined}
                    className={
                      f === path
                        ? "w-full truncate rounded px-2 py-1 text-left text-cyan"
                        : "w-full truncate rounded px-2 py-1 text-left text-muted hover:bg-elevated hover:text-fg"
                    }
                  >
                    {f}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </QueryState>
      </Card>
      <div className="flex min-w-0 flex-col gap-3">
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (path.trim()) read.mutate(path.trim());
          }}
        >
          <label htmlFor={`${id}-p`} className="sr-only">
            Relative file path
          </label>
          <Input
            id={`${id}-p`}
            value={path}
            onChange={(e) => setPath(e.target.value)}
            placeholder="src/main.ts"
            className="font-mono text-xs"
          />
          <Button type="submit" disabled={!path.trim() || read.isPending}>
            <FileCode /> Open
          </Button>
        </form>
        <ActionFeedback error={read.error} />
        {read.isPending ? <Spinner /> : null}
        {read.data ? (
          <>
            <p className="flex items-center gap-2 font-mono text-xs text-muted">
              {read.data.path} {read.data.truncated ? <Badge tone="warn">truncated</Badge> : null}
              <Badge>read-only</Badge>
            </p>
            <UntrustedText
              text={read.data.content}
              label={`Contents of ${read.data.path}`}
              className="max-h-[560px]"
            />
          </>
        ) : !read.error ? (
          <StatePanel icon={<FileCode />} title="Pick a file to view it read-only" />
        ) : null}
      </div>
    </div>
  );
}

function DepsTab({ wid }: { wid: string }) {
  const scan = useScan(wid);
  const vulns = useMutation({
    mutationFn: () =>
      api<VulnerabilityReport>(`/developer/workspaces/${wid}/vulnerabilities`, { method: "POST" }),
  });
  return (
    <div className="flex flex-col gap-4">
      <Card>
        <CardContent className="flex flex-col gap-2">
          <div className="flex flex-wrap items-center gap-3">
            <Button onClick={() => vulns.mutate()} disabled={vulns.isPending}>
              {vulns.isPending ? <Spinner /> : <ShieldCheck />} Check for known vulnerabilities
            </Button>
            <p className="text-xs text-muted">
              Online check: sends only package names and pinned versions to OSV.dev (osv.dev, run by Google).
              No code or file paths leave your machine.
            </p>
          </div>
          <ActionFeedback error={vulns.error} />
          {vulns.data ? (
            vulns.data.vulnerable.length === 0 ? (
              <p role="status" className="text-sm text-ok">
                No known advisories for {vulns.data.checked} pinned packages.
              </p>
            ) : (
              <ul className="flex flex-col gap-1" aria-label="Vulnerable packages">
                {vulns.data.vulnerable.map((v) => (
                  <li key={`${v.name}@${v.version}`} className="flex flex-wrap items-center gap-2 text-sm">
                    <ShieldX className="size-4 text-danger" aria-hidden />
                    <span className="font-mono">
                      {v.name}@{v.version}
                    </span>
                    {v.advisories.map((a) => (
                      <a
                        key={a}
                        href={`https://osv.dev/vulnerability/${encodeURIComponent(a)}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="font-mono text-xs text-cyan underline"
                      >
                        {a}
                      </a>
                    ))}
                  </li>
                ))}
              </ul>
            )
          ) : null}
        </CardContent>
      </Card>
      <QueryState query={scan} rows={4}>
        {(s) =>
          s.dependencies.length === 0 ? (
            <StatePanel
              title="No dependency manifests found"
              description="package.json, pyproject.toml, requirements.txt and Cargo.toml are read."
            />
          ) : (
            <Card className="overflow-hidden">
              <table className="w-full text-sm">
                <thead className="text-left text-xs text-muted">
                  <tr className="border-b border-line">
                    <th className="px-4 py-2 font-medium">Package</th>
                    <th className="px-4 py-2 font-medium">Ecosystem</th>
                    <th className="px-4 py-2 font-medium">Version spec</th>
                  </tr>
                </thead>
                <tbody>
                  {s.dependencies.map((d, i) => (
                    <tr
                      key={`${d.ecosystem}:${d.name}:${i}`}
                      className="border-b border-line/50 last:border-0"
                    >
                      <td className="px-4 py-1.5 font-mono text-xs">
                        {d.name} {d.dev ? <Badge>dev</Badge> : null}
                      </td>
                      <td className="px-4 py-1.5 text-xs">{d.ecosystem}</td>
                      <td className="px-4 py-1.5 font-mono text-xs text-muted">{d.spec}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          )
        }
      </QueryState>
    </div>
  );
}

function SecretsTab({ wid }: { wid: string }) {
  const scan = useTool<SecretScanResult>("dev.secret_scan", () => ({ workspace_id: wid }));
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-3">
        <Button onClick={() => scan.mutate()} disabled={scan.isPending}>
          {scan.isPending ? <Spinner /> : <ShieldCheck />} Scan for committed secrets
        </Button>
        <p className="text-xs text-muted">
          Reports file and line only — secret values are never shown or stored.
        </p>
      </div>
      <ActionFeedback error={scan.error} />
      {scan.data ? (
        scan.data.count === 0 ? (
          <StatePanel icon={<ShieldCheck />} title="No secrets detected" />
        ) : (
          <Card className="overflow-hidden">
            <table className="w-full text-sm" aria-label="Secret findings">
              <thead className="text-left text-xs text-muted">
                <tr className="border-b border-line">
                  <th className="px-4 py-2 font-medium">Location</th>
                  <th className="px-4 py-2 font-medium">Kind</th>
                </tr>
              </thead>
              <tbody>
                {scan.data.findings.map((f) => (
                  <tr key={`${f.path}:${f.line}`} className="border-b border-line/50 last:border-0">
                    <td className="px-4 py-1.5 font-mono text-xs">
                      {f.path}:{f.line}
                    </td>
                    <td className="px-4 py-1.5">
                      {f.kinds.map((k) => (
                        <Badge key={k} tone="danger" className="mr-1">
                          {k}
                        </Badge>
                      ))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        )
      ) : null}
    </div>
  );
}

function WorkspaceBody({ w, tab }: { w: DevWorkspace; tab: TabId }) {
  switch (tab) {
    case "overview":
      return <OverviewTab wid={w.id} />;
    case "files":
      return <FilesTab wid={w.id} />;
    case "git":
      return <GitTab wid={w.id} />;
    case "tests":
      return <RunTab wid={w.id} />;
    case "deps":
      return <DepsTab wid={w.id} />;
    case "secrets":
      return <SecretsTab wid={w.id} />;
    case "database":
      return <SqliteTab wid={w.id} />;
    case "http":
      return <HttpTab />;
  }
}

export default function WorkspacePage() {
  const { workspaceId = "", tab: rawTab } = useParams();
  const navigate = useNavigate();
  const panelId = useId();
  const tab: TabId = TABS.some((t) => t.id === rawTab) ? (rawTab as TabId) : "overview";
  const list = useQuery({
    queryKey: keys.devWorkspaces,
    queryFn: () => api<{ workspaces: DevWorkspace[] }>("/developer/workspaces"),
  });
  const w = list.data?.workspaces.find((x) => x.id === workspaceId);
  return (
    <Page
      title={w?.name ?? "Workspace"}
      subtitle={
        w
          ? `${w.root_path}${w.last_scanned_at ? ` · scanned ${formatRelative(w.last_scanned_at)}` : ""}`
          : undefined
      }
      actions={
        <Button asChild variant="outline" size="sm">
          <Link to="/developer">All workspaces</Link>
        </Button>
      }
    >
      <QueryState query={list} rows={2}>
        {() =>
          !w ? (
            <StatePanel
              tone="warn"
              icon={<FolderGit2 />}
              title="Workspace not found"
              description="It may have been removed."
              action={
                <Button asChild size="sm">
                  <Link to="/developer">Back to workspaces</Link>
                </Button>
              }
            />
          ) : (
            <>
              <p className="rounded-lg border border-line px-3 py-2 text-xs text-muted">
                Root jail: every action is confined to{" "}
                <span className="font-mono text-fg">{w.root_path}</span>. Repository content is shown as
                untrusted plain text.
              </p>
              <Tabs<TabId>
                label="Workspace tools"
                controls={panelId}
                value={tab}
                onChange={(t) => navigate(`/developer/workspaces/${w.id}/${t}`, { replace: true })}
                tabs={TABS.map((t) => ({ id: t.id, label: t.label }))}
              />
              <div id={panelId} role="tabpanel">
                <WorkspaceBody key={`${w.id}:${tab}`} w={w} tab={tab} />
              </div>
            </>
          )
        }
      </QueryState>
    </Page>
  );
}
