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
} from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { IndexJob, KnowledgeDocument, KnowledgeSearchResult } from "@jarvis/shared-types";
import { FileText, FolderLock, FolderSearch, Search, Trash2 } from "lucide-react";
import { useEffect, useId, useState } from "react";
import { Link } from "react-router";
import { api } from "../../lib/api-client";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { errorText, MatchBadges } from "./shared";

const FINISHED: IndexJob["status"][] = ["completed", "failed", "cancelled"];

function JobProgress({ jobId }: { jobId: string }) {
  // WS knowledge.index.* events write into this cache entry; polling is the fallback.
  const job = useQuery({
    queryKey: keys.knowledgeJob(jobId),
    queryFn: () => api<IndexJob>(`/knowledge/jobs/${jobId}`),
    refetchInterval: (q) => (q.state.data && FINISHED.includes(q.state.data.status) ? false : 1000),
  });
  const qc = useQueryClient();
  const finished = job.data ? FINISHED.includes(job.data.status) : false;
  useEffect(() => {
    if (finished) void qc.invalidateQueries({ queryKey: keys.knowledgeDocs });
  }, [finished, qc]);
  return (
    <QueryState query={job} rows={1}>
      {(j) => {
        const done = FINISHED.includes(j.status);
        const tone =
          j.status === "completed" ? "ok" : j.status === "failed" ? "danger" : done ? "neutral" : "cyan";
        return (
          <div className="flex flex-col gap-2" aria-live="polite">
            <div className="flex items-center gap-2 text-sm">
              <Badge tone={tone}>{j.status}</Badge>
              <span className="truncate font-mono text-xs">{j.root}</span>
              {!done ? <Spinner /> : null}
            </div>
            <div
              role="progressbar"
              aria-label="Indexing progress"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={done ? 100 : undefined}
              aria-valuetext={done ? j.status : `${j.scanned} files scanned`}
              className="h-1.5 overflow-hidden rounded-full bg-elevated"
            >
              <div
                className={
                  done
                    ? j.status === "completed"
                      ? "h-full w-full bg-ok"
                      : "h-full w-full bg-danger"
                    : "h-full w-1/3 animate-pulse bg-cyan"
                }
              />
            </div>
            <dl className="grid grid-cols-5 gap-2 text-center font-mono text-xs">
              {(
                [
                  ["scanned", j.scanned],
                  ["indexed", j.indexed],
                  ["unchanged", j.skipped],
                  ["removed", j.removed],
                  ["failed", j.failed],
                ] as const
              ).map(([label, n]) => (
                <div key={label} className="rounded-lg border border-line px-2 py-1">
                  <dt className="text-muted">{label}</dt>
                  <dd className={label === "failed" && n > 0 ? "text-danger" : undefined}>{n}</dd>
                </div>
              ))}
            </dl>
            {j.errors.length ? (
              <ul className="max-h-32 overflow-y-auto rounded-lg border border-danger/40 p-2 font-mono text-xs text-danger">
                {j.errors.map((e, i) => (
                  <li key={i} className="break-all">
                    {e}
                  </li>
                ))}
              </ul>
            ) : null}
          </div>
        );
      }}
    </QueryState>
  );
}

function IndexFolder() {
  const qc = useQueryClient();
  const id = useId();
  const [root, setRoot] = useState("");
  const [jobId, setJobId] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const roots = useQuery({
    queryKey: keys.roots,
    queryFn: () => api<{ roots: string[] }>("/security/fs-roots"),
  });
  const start = useMutation({
    mutationFn: (r: string) => api<IndexJob>("/knowledge/index", { method: "POST", json: { root: r } }),
    onSuccess: (job) => {
      setErr(null);
      qc.setQueryData(keys.knowledgeJob(job.id), job);
      setJobId(job.id);
    },
    onError: (e) => setErr(errorText(e)),
  });
  return (
    <Card>
      <CardHeader>
        <CardTitle>Index a folder</CardTitle>
        <span className="text-xs text-muted">Markdown, text, code and PDF · unchanged files are skipped</span>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <QueryState query={roots} rows={1}>
          {(d) =>
            d.roots.length === 0 ? (
              <StatePanel
                tone="warn"
                icon={<FolderLock />}
                title="No approved folders"
                description="JARVIS can only index folders you have approved (SEC-004)."
                action={
                  <Button asChild size="sm">
                    <Link to="/security/sandbox">Approve a folder</Link>
                  </Button>
                }
              />
            ) : (
              <form
                className="flex flex-wrap items-end gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  const chosen = root || d.roots[0];
                  if (chosen) start.mutate(chosen);
                }}
              >
                <label className="flex min-w-64 flex-1 flex-col gap-1 text-sm" htmlFor={`${id}-root`}>
                  Approved folder
                  <select
                    id={`${id}-root`}
                    className="h-9 rounded-lg border border-line bg-canvas px-2 font-mono text-xs"
                    value={root || d.roots[0]}
                    onChange={(e) => setRoot(e.target.value)}
                  >
                    {d.roots.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </label>
                <Button type="submit" variant="primary" disabled={start.isPending}>
                  <FolderSearch /> Index folder
                </Button>
              </form>
            )
          }
        </QueryState>
        {err ? (
          <p role="alert" className="text-xs text-danger">
            {err}
          </p>
        ) : null}
        {jobId ? <JobProgress jobId={jobId} /> : null}
      </CardContent>
    </Card>
  );
}

function DocumentRow({ d }: { d: KnowledgeDocument }) {
  const qc = useQueryClient();
  const [confirm, setConfirm] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const remove = useMutation({
    mutationFn: () => api(`/knowledge/documents/${d.id}`, { method: "DELETE" }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["knowledge"] }),
    onError: (e) => setErr(errorText(e)),
  });
  return (
    <tr className="border-b border-line/50 last:border-0">
      <td className="px-4 py-2">
        <p className="text-sm">{d.title}</p>
        <p className="font-mono text-[10px] break-all text-muted">{d.source_path}</p>
        {err ? (
          <p role="alert" className="text-xs text-danger">
            {err}
          </p>
        ) : null}
      </td>
      <td className="px-4 py-2">
        <Badge>{d.doc_type}</Badge>
      </td>
      <td className="px-4 py-2 text-right font-mono text-xs">{d.chunk_count}</td>
      <td className="px-4 py-2 text-right text-xs text-muted">{formatRelative(d.last_indexed_at)}</td>
      <td className="px-4 py-2 text-right whitespace-nowrap">
        {confirm ? (
          <span className="inline-flex gap-1">
            <Button size="sm" variant="danger" disabled={remove.isPending} onClick={() => remove.mutate()}>
              Remove
            </Button>
            <Button size="sm" variant="outline" onClick={() => setConfirm(false)}>
              Cancel
            </Button>
          </span>
        ) : (
          <Button
            size="icon"
            variant="ghost"
            aria-label={`Remove ${d.title} from index`}
            onClick={() => setConfirm(true)}
          >
            <Trash2 />
          </Button>
        )}
      </td>
    </tr>
  );
}

function Documents() {
  const docs = useQuery({
    queryKey: keys.knowledgeDocs,
    queryFn: () => api<{ documents: KnowledgeDocument[] }>("/knowledge/documents"),
  });
  return (
    <Card className="overflow-hidden">
      <CardHeader>
        <CardTitle>Indexed documents</CardTitle>
        {docs.data ? (
          <span className="text-xs text-muted">{docs.data.documents.length} documents</span>
        ) : null}
      </CardHeader>
      <QueryState query={docs} rows={4}>
        {(d) =>
          d.documents.length === 0 ? (
            <StatePanel className="m-4" icon={<FileText />} title="No documents indexed yet" />
          ) : (
            <div className="max-h-[480px] overflow-y-auto">
              <table className="w-full text-sm">
                <thead className="text-left text-xs text-muted">
                  <tr className="border-b border-line">
                    <th className="px-4 py-2 font-medium">Document</th>
                    <th className="px-4 py-2 font-medium">Type</th>
                    <th className="px-4 py-2 text-right font-medium">Chunks</th>
                    <th className="px-4 py-2 text-right font-medium">Indexed</th>
                    <th className="px-4 py-2">
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {d.documents.map((doc) => (
                    <DocumentRow key={doc.id} d={doc} />
                  ))}
                </tbody>
              </table>
            </div>
          )
        }
      </QueryState>
    </Card>
  );
}

export function KnowledgeResults({ results }: { results: KnowledgeSearchResult[] }) {
  if (results.length === 0) return <StatePanel icon={<Search />} title="No matching document chunks" />;
  return (
    <ol className="flex flex-col gap-2" aria-label="Knowledge search results">
      {results.map((r) => (
        <li key={r.chunk_id} className="rounded-xl border border-line bg-surface p-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm font-medium">{r.title}</span>
            <Badge>{r.doc_type}</Badge>
            <span className="ml-auto">
              <MatchBadges matchedBy={r.matched_by} score={r.score} />
            </span>
          </div>
          {/* Indexed content is untrusted: plain text only, never parsed as HTML/Markdown (SEC-007). */}
          <pre className="mt-2 max-h-48 overflow-y-auto rounded-lg border border-line bg-canvas p-2 font-mono text-xs whitespace-pre-wrap">
            {r.content}
          </pre>
          <cite className="mt-1 block font-mono text-[11px] break-all text-muted not-italic">
            Source: {r.citation}
          </cite>
        </li>
      ))}
    </ol>
  );
}

function KnowledgeSearch() {
  const [query, setQuery] = useState("");
  const search = useMutation({
    mutationFn: (q: string) =>
      api<{ results: KnowledgeSearchResult[] }>("/knowledge/search", {
        method: "POST",
        json: { query: q, k: 8 },
      }),
  });
  return (
    <Card>
      <CardHeader>
        <CardTitle>Search knowledge</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <form
          role="search"
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (query.trim()) search.mutate(query.trim());
          }}
        >
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask your documents…"
            aria-label="Search knowledge"
            maxLength={1000}
          />
          <Button type="submit" variant="primary" disabled={!query.trim() || search.isPending}>
            {search.isPending ? <Spinner /> : <Search />} Search
          </Button>
        </form>
        {search.isError ? (
          <StatePanel tone="danger" title="Search failed" description={errorText(search.error)} />
        ) : null}
        {search.data ? <KnowledgeResults results={search.data.results} /> : null}
      </CardContent>
    </Card>
  );
}

export default function KnowledgePage() {
  return (
    <Page
      title="Knowledge base"
      subtitle="SCR-061 · index approved folders locally and retrieve cited passages"
      actions={
        <Button asChild variant="outline" size="sm">
          <Link to="/memory">Memories</Link>
        </Button>
      }
    >
      <IndexFolder />
      <KnowledgeSearch />
      <Documents />
    </Page>
  );
}
