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
  Textarea,
} from "@jarvis/ui";
import { useQuery } from "@tanstack/react-query";
import type {
  DevBuildTarget,
  DevRunner,
  GitCommitResult,
  GitRead,
  GitReadOperation,
  HttpTestResult,
  RunResult,
  SqliteExplore,
} from "@jarvis/shared-types";
import { Database, GitBranch, GitCommitHorizontal, Hammer, Play, Send } from "lucide-react";
import { useId, useState } from "react";
import { api } from "../../lib/api-client";
import { keys } from "../../lib/query";
import { QueryState } from "../../app/shell/QueryState";
import { ActionFeedback, isLocalUrl, UntrustedText, useTool } from "./shared";

const BRANCH_RE = /^(?!-)(?!.*\.\.)[A-Za-z0-9._/-]{1,100}$/;
const selectClass = "h-9 rounded-lg border border-line bg-canvas px-2 text-sm";

// ---------------------------------------------------------------- git

const GIT_OPS: { id: GitReadOperation; label: string }[] = [
  { id: "status", label: "Status" },
  { id: "diff", label: "Working diff" },
  { id: "diff_staged", label: "Staged diff" },
  { id: "log", label: "Log" },
  { id: "branches", label: "Branches" },
];

export function GitTab({ wid }: { wid: string }) {
  const id = useId();
  const read = useTool<GitRead, GitReadOperation>("dev.git_read", (operation) => ({
    workspace_id: wid,
    operation,
  }));
  const [branch, setBranch] = useState("");
  const [branchErr, setBranchErr] = useState<string | null>(null);
  const createBranch = useTool<{ branch: string; created: boolean }, string>("dev.git_branch", (name) => ({
    workspace_id: wid,
    name,
    create: true,
  }));
  const [paths, setPaths] = useState("");
  const [message, setMessage] = useState("");
  const [push, setPush] = useState(false);
  const [commitErr, setCommitErr] = useState<string | null>(null);
  const commit = useTool<GitCommitResult, { message: string; paths: string[]; push: boolean }>(
    "dev.git_commit_push",
    (v) => ({ workspace_id: wid, ...v }),
  );
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap gap-2" role="group" aria-label="Git views">
        {GIT_OPS.map((o) => (
          <Button
            key={o.id}
            size="sm"
            variant={read.variables === o.id ? "primary" : "secondary"}
            disabled={read.isPending}
            onClick={() => read.mutate(o.id)}
          >
            {o.label}
          </Button>
        ))}
      </div>
      <ActionFeedback error={read.error} />
      {read.isPending ? <Spinner /> : null}
      {read.data ? (
        read.data.output.replace(/<\/?untrusted_content>/g, "").trim() === "" ? (
          <StatePanel title={read.data.operation.startsWith("diff") ? "Working tree clean" : "No output"} />
        ) : (
          <UntrustedText text={read.data.output} label={`git ${read.data.operation} output`} />
        )
      ) : null}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Create branch</CardTitle>
          </CardHeader>
          <CardContent>
            <form
              className="flex flex-col gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                const name = branch.trim();
                if (!BRANCH_RE.test(name) || name.endsWith(".lock"))
                  return setBranchErr(
                    "Use letters, digits, '.', '_', '-' or '/', without '..' or a leading '-'.",
                  );
                setBranchErr(null);
                createBranch.mutate(name);
              }}
            >
              <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-branch`}>
                Branch name
                <Input
                  id={`${id}-branch`}
                  value={branch}
                  maxLength={100}
                  onChange={(e) => setBranch(e.target.value)}
                  placeholder="feature/my-change"
                  className="font-mono text-xs"
                />
              </label>
              {branchErr ? (
                <p role="alert" className="text-xs text-danger">
                  {branchErr}
                </p>
              ) : null}
              <ActionFeedback error={createBranch.error} />
              {createBranch.data ? (
                <p role="status" className="text-xs text-ok">
                  Switched to new branch {createBranch.data.branch}.
                </p>
              ) : null}
              <Button type="submit" className="self-start" disabled={createBranch.isPending}>
                <GitBranch /> Create & switch
              </Button>
            </form>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Commit</CardTitle>
            <Badge tone="danger">high risk · needs approval</Badge>
          </CardHeader>
          <CardContent>
            <form
              className="flex flex-col gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                const list = paths
                  .split("\n")
                  .map((p) => p.trim())
                  .filter(Boolean);
                if (list.length === 0) return setCommitErr("List the exact files to commit, one per line.");
                if (list.some((p) => p.startsWith("/") || p.split("/").includes("..")))
                  return setCommitErr("Paths must be relative to the workspace and may not contain '..'.");
                if (message.trim().length < 3)
                  return setCommitErr("Write a commit message (at least 3 characters).");
                setCommitErr(null);
                commit.mutate({ message: message.trim(), paths: list, push });
              }}
            >
              <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-paths`}>
                Files to commit (one per line)
                <Textarea
                  id={`${id}-paths`}
                  rows={3}
                  value={paths}
                  onChange={(e) => setPaths(e.target.value)}
                  className="font-mono text-xs"
                  placeholder={"src/app.ts\nREADME.md"}
                />
              </label>
              <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-msg`}>
                Message
                <Textarea
                  id={`${id}-msg`}
                  rows={2}
                  maxLength={2000}
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                />
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={push} onChange={(e) => setPush(e.target.checked)} />
                Push after committing
              </label>
              {commitErr ? (
                <p role="alert" className="text-xs text-danger">
                  {commitErr}
                </p>
              ) : null}
              <ActionFeedback error={commit.error} />
              {commit.data ? <UntrustedText text={commit.data.output} label="git commit output" /> : null}
              <Button type="submit" className="self-start" disabled={commit.isPending}>
                <GitCommitHorizontal /> Request commit
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------- tests & builds

const EXTRA_RUNNERS: DevRunner[] = ["ruff", "eslint"];
const BUILDS: { id: DevBuildTarget; label: string }[] = [
  { id: "npm_build", label: "npm run build" },
  { id: "cargo_build", label: "cargo build" },
];

export function RunResultView({ r }: { r: RunResult }) {
  return (
    <div className="flex flex-col gap-3" aria-live="polite">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={r.ok ? "ok" : "danger"}>
          {r.ok ? "passed" : "failed"} · exit {r.exit_code}
        </Badge>
        <span className="font-mono text-xs">{r.template}</span>
        {Object.entries(r.summary).map(([k, n]) => (
          <Badge
            key={k}
            tone={
              k === "failed" || k === "error" ? (n ? "danger" : "neutral") : k === "passed" ? "ok" : "neutral"
            }
          >
            {n} {k}
          </Badge>
        ))}
        <span className="ml-auto text-xs text-muted">{(r.duration_ms / 1000).toFixed(1)} s</span>
      </div>
      {r.errors.length ? (
        <div>
          <h3 className="mb-1 text-xs font-semibold text-danger">Errors ({r.errors.length})</h3>
          <ul
            className="flex flex-col gap-0.5 rounded-lg border border-danger/40 p-2 font-mono text-xs"
            aria-label="Errors"
          >
            {r.errors.map((e, i) => (
              <li key={i} className="break-all">
                {e}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      <details>
        <summary className="cursor-pointer text-xs text-muted">Output (last lines)</summary>
        <UntrustedText text={r.output_tail} label="Run output" className="mt-2" />
      </details>
    </div>
  );
}

export function RunTab({ wid }: { wid: string }) {
  const id = useId();
  const runners = useQuery({
    queryKey: keys.devRunners(wid),
    queryFn: () => api<{ runners: DevRunner[] }>(`/developer/workspaces/${wid}/runners`),
  });
  const [runner, setRunner] = useState<DevRunner | "">("");
  const test = useTool<RunResult, DevRunner>("dev.run_tests", (r) => ({ workspace_id: wid, runner: r }));
  const build = useTool<RunResult, DevBuildTarget>("dev.run_build", (target) => ({
    workspace_id: wid,
    target,
  }));
  const busy = test.isPending || build.isPending;
  const last = build.submittedAt > test.submittedAt ? build : test;
  return (
    <div className="flex flex-col gap-4">
      <QueryState query={runners} rows={1}>
        {(d) => {
          const options = [...d.runners, ...EXTRA_RUNNERS.filter((r) => !d.runners.includes(r))];
          const chosen = runner || d.runners[0] || options[0] || "";
          return (
            <div className="flex flex-wrap items-end gap-3">
              <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-runner`}>
                Test runner / linter
                <select
                  id={`${id}-runner`}
                  className={selectClass}
                  value={chosen}
                  onChange={(e) => setRunner(e.target.value as DevRunner)}
                >
                  {options.map((r) => (
                    <option key={r} value={r}>
                      {r}
                      {d.runners.includes(r) ? " (detected)" : ""}
                    </option>
                  ))}
                </select>
              </label>
              <Button
                variant="primary"
                disabled={busy || !chosen}
                onClick={() => chosen && test.mutate(chosen)}
              >
                {test.isPending ? <Spinner /> : <Play />} Run
              </Button>
              <span className="mx-2 h-6 w-px bg-line" aria-hidden />
              {BUILDS.map((b) => (
                <Button key={b.id} disabled={busy} onClick={() => build.mutate(b.id)}>
                  {build.isPending && build.variables === b.id ? <Spinner /> : <Hammer />} {b.label}
                </Button>
              ))}
            </div>
          );
        }}
      </QueryState>
      <p className="text-xs text-muted">
        Fixed command templates only, with a 5-minute limit. Output is untrusted.
      </p>
      {busy ? (
        <p role="status" className="flex items-center gap-2 text-sm text-muted">
          <Spinner /> Running…
        </p>
      ) : null}
      <ActionFeedback error={last.error} />
      {last.data && !busy ? (
        <Card>
          <CardContent>
            <RunResultView r={last.data} />
          </CardContent>
        </Card>
      ) : !busy && !last.error ? (
        <StatePanel icon={<Play />} title="No test runs in this session" />
      ) : null}
    </div>
  );
}

// ---------------------------------------------------------------- sqlite

function cell(v: unknown): string {
  if (v === null || v === undefined) return "NULL";
  if (typeof v === "object") return JSON.stringify(v);
  return String(v);
}

export function SqliteTab({ wid }: { wid: string }) {
  const id = useId();
  const [path, setPath] = useState("");
  const [query, setQuery] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const explore = useTool<SqliteExplore, { path: string; query: string | null }>(
    "dev.inspect_sqlite_readonly",
    (v) => ({
      workspace_id: wid,
      path: v.path,
      ...(v.query ? { query: v.query } : {}),
    }),
  );
  const run = (q: string | null) => {
    if (!path.trim()) return setErr("Enter the database file path relative to the workspace.");
    if (q && !/^\s*(select|with|pragma\s+table_info)\b/i.test(q))
      return setErr("Only a single read-only SELECT (or WITH / PRAGMA table_info) is allowed.");
    setErr(null);
    explore.mutate({ path: path.trim(), query: q });
  };
  return (
    <div className="flex flex-col gap-3">
      <form
        className="flex flex-wrap items-end gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          run(null);
        }}
      >
        <label className="flex min-w-72 flex-1 flex-col gap-1 text-sm" htmlFor={`${id}-db`}>
          SQLite file
          <Input
            id={`${id}-db`}
            value={path}
            onChange={(e) => setPath(e.target.value)}
            placeholder="data/app.db"
            className="font-mono text-xs"
          />
        </label>
        <Button type="submit" disabled={explore.isPending}>
          <Database /> Load schema
        </Button>
      </form>
      {explore.data ? (
        <ul className="flex flex-wrap gap-1.5" aria-label="Tables and views">
          {explore.data.objects.map((o) => (
            <li key={o.name}>
              <button
                type="button"
                title={o.sql ?? undefined}
                onClick={() => setQuery(`SELECT * FROM "${o.name.replace(/"/g, '""')}" LIMIT 50`)}
                className="rounded-md border border-line px-2 py-0.5 font-mono text-xs hover:border-cyan focus-visible:outline-2 focus-visible:outline-cyan"
              >
                {o.name} <span className="text-muted">{o.type}</span>
              </button>
            </li>
          ))}
        </ul>
      ) : null}
      <form
        className="flex flex-col gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          run(query.trim() || null);
        }}
      >
        <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-sql`}>
          Read-only query
          <Textarea
            id={`${id}-sql`}
            rows={3}
            maxLength={2000}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="font-mono text-xs"
            placeholder="SELECT * FROM users LIMIT 20"
          />
        </label>
        <Button
          type="submit"
          variant="primary"
          className="self-start"
          disabled={!query.trim() || explore.isPending}
        >
          {explore.isPending ? <Spinner /> : <Play />} Run query
        </Button>
      </form>
      {err ? (
        <p role="alert" className="text-xs text-danger">
          {err}
        </p>
      ) : null}
      <ActionFeedback error={explore.error} />
      {explore.data?.columns ? (
        explore.data.rows && explore.data.rows.length ? (
          <Card className="overflow-auto">
            <table className="w-full font-mono text-xs" aria-label="Query results">
              <thead className="text-left text-muted">
                <tr className="border-b border-line">
                  {explore.data.columns.map((c) => (
                    <th key={c} className="px-3 py-1.5 font-medium">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {explore.data.rows.map((row, i) => (
                  <tr key={i} className="border-b border-line/50 last:border-0">
                    {row.map((v, j) => (
                      <td key={j} className="max-w-xs truncate px-3 py-1" title={cell(v)}>
                        {cell(v)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            {explore.data.rows.length >= 200 ? (
              <p className="p-2 text-xs text-muted">Showing the first 200 rows.</p>
            ) : null}
          </Card>
        ) : (
          <p className="text-sm text-muted">Query returned no rows.</p>
        )
      ) : !explore.data ? (
        <StatePanel icon={<Database />} title="Select a workspace SQLite file" />
      ) : null}
    </div>
  );
}

// ---------------------------------------------------------------- local http

const METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"] as const;

function parseHeaders(raw: string): Record<string, string> | null {
  const out: Record<string, string> = {};
  for (const line of raw
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean)) {
    const i = line.indexOf(":");
    if (i <= 0) return null;
    out[line.slice(0, i).trim()] = line.slice(i + 1).trim();
  }
  return out;
}

export function HttpTab() {
  const id = useId();
  const [method, setMethod] = useState<(typeof METHODS)[number]>("GET");
  const [url, setUrl] = useState("http://127.0.0.1:8000/");
  const [headers, setHeaders] = useState("");
  const [body, setBody] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const send = useTool<
    HttpTestResult,
    { method: string; url: string; headers: Record<string, string>; body?: string }
  >("dev.http_test_local", (v) => ({ ...v }));
  return (
    <div className="flex flex-col gap-3">
      <form
        aria-label="HTTP request"
        className="flex flex-col gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (!isLocalUrl(url.trim()))
            return setErr("Only localhost URLs (127.0.0.1, localhost, [::1]) can be tested.");
          const h = parseHeaders(headers);
          if (!h) return setErr("Headers must be one 'Name: value' per line.");
          setErr(null);
          send.mutate({
            method,
            url: url.trim(),
            headers: h,
            ...(body && method !== "GET" && method !== "HEAD" ? { body } : {}),
          });
        }}
      >
        <div className="flex gap-2">
          <label htmlFor={`${id}-m`} className="sr-only">
            Method
          </label>
          <select
            id={`${id}-m`}
            className={selectClass}
            value={method}
            onChange={(e) => setMethod(e.target.value as (typeof METHODS)[number])}
          >
            {METHODS.map((m) => (
              <option key={m}>{m}</option>
            ))}
          </select>
          <label htmlFor={`${id}-u`} className="sr-only">
            URL
          </label>
          <Input
            id={`${id}-u`}
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            className="font-mono text-xs"
          />
          <Button type="submit" variant="primary" disabled={send.isPending}>
            {send.isPending ? <Spinner /> : <Send />} Send
          </Button>
        </div>
        <div className="grid gap-2 md:grid-cols-2">
          <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-h`}>
            Headers
            <Textarea
              id={`${id}-h`}
              rows={3}
              value={headers}
              onChange={(e) => setHeaders(e.target.value)}
              className="font-mono text-xs"
              placeholder="Accept: application/json"
            />
          </label>
          <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-b`}>
            Body
            <Textarea
              id={`${id}-b`}
              rows={3}
              value={body}
              maxLength={100_000}
              disabled={method === "GET" || method === "HEAD"}
              onChange={(e) => setBody(e.target.value)}
              className="font-mono text-xs"
            />
          </label>
        </div>
        <p className="text-xs text-muted">
          Requests can only reach services on this machine (DEV-008). Redirects are not followed.
        </p>
      </form>
      {err ? (
        <p role="alert" className="text-xs text-danger">
          {err}
        </p>
      ) : null}
      <ActionFeedback error={send.error} />
      {send.data ? (
        <Card>
          <CardContent className="flex flex-col gap-2" aria-live="polite">
            <p className="flex items-center gap-2 text-sm">
              <Badge tone={send.data.status < 400 ? "ok" : "danger"}>HTTP {send.data.status}</Badge>
              <span className="text-xs text-muted">{send.data.elapsed_ms} ms</span>
            </p>
            <details>
              <summary className="cursor-pointer text-xs text-muted">
                Response headers ({Object.keys(send.data.headers).length})
              </summary>
              <UntrustedText
                className="mt-2"
                label="Response headers"
                text={Object.entries(send.data.headers)
                  .map(([k, v]) => `${k}: ${v}`)
                  .join("\n")}
              />
            </details>
            <UntrustedText text={send.data.body} label="Response body" />
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
