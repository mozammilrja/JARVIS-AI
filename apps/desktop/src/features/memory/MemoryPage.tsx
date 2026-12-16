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
  Textarea,
} from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type {
  Memory,
  MemoryBackup,
  MemoryCreate,
  MemoryPatch,
  MemorySearchResult,
  MemoryType,
  MemoryStatus,
} from "@jarvis/shared-types";
import {
  Brain,
  Check,
  Download,
  HardDriveDownload,
  MessageSquare,
  Pencil,
  Pin,
  PinOff,
  Search,
  Trash2,
  X,
} from "lucide-react";
import { useId, useState, type ReactNode } from "react";
import { Link } from "react-router";
import { api, apiText } from "../../lib/api-client";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { downloadText, errorText, MatchBadges, MEMORY_TYPES, TypedConfirmDialog } from "./shared";

type TypeFilter = MemoryType | "all";

const selectClass = "h-9 rounded-lg border border-line bg-canvas px-2 text-sm";

function useInvalidateMemories() {
  const qc = useQueryClient();
  return () => qc.invalidateQueries({ queryKey: ["memories"] });
}

// ---------------------------------------------------------------- memory card

function MemoryEditor({ m, onDone }: { m: Memory; onDone: () => void }) {
  const invalidate = useInvalidateMemories();
  const [content, setContent] = useState(m.content);
  const [summary, setSummary] = useState(m.summary ?? "");
  const [type, setType] = useState<MemoryType>(m.memory_type);
  const [importance, setImportance] = useState(String(m.importance));
  const [err, setErr] = useState<string | null>(null);
  const id = useId();
  const save = useMutation({
    mutationFn: (patch: MemoryPatch) => api<Memory>(`/memories/${m.id}`, { method: "PATCH", json: patch }),
    onSuccess: () => {
      void invalidate();
      onDone();
    },
    onError: (e) => setErr(errorText(e)),
  });
  return (
    <form
      className="flex flex-col gap-3"
      aria-label="Edit memory"
      onSubmit={(e) => {
        e.preventDefault();
        const imp = Number.parseInt(importance, 10);
        if (!content.trim()) return setErr("Content cannot be empty.");
        if (!Number.isInteger(imp) || imp < 1 || imp > 10) return setErr("Importance must be 1–10.");
        const patch: MemoryPatch = {};
        if (content.trim() !== m.content) patch.content = content.trim();
        if (summary.trim() && summary.trim() !== (m.summary ?? "")) patch.summary = summary.trim();
        if (type !== m.memory_type) patch.memory_type = type;
        if (imp !== m.importance) patch.importance = imp;
        if (Object.keys(patch).length === 0) return onDone();
        save.mutate(patch);
      }}
    >
      <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-content`}>
        Content
        <Textarea
          id={`${id}-content`}
          rows={3}
          value={content}
          maxLength={4000}
          onChange={(e) => setContent(e.target.value)}
        />
      </label>
      <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-summary`}>
        Summary
        <Input
          id={`${id}-summary`}
          value={summary}
          maxLength={1000}
          onChange={(e) => setSummary(e.target.value)}
        />
      </label>
      <div className="flex flex-wrap gap-3">
        <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-type`}>
          Tier
          <select
            id={`${id}-type`}
            className={selectClass}
            value={type}
            onChange={(e) => setType(e.target.value as MemoryType)}
          >
            {MEMORY_TYPES.map((t) => (
              <option key={t.id} value={t.id}>
                {t.label}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-imp`}>
          Importance (1–10)
          <Input
            id={`${id}-imp`}
            className="w-24"
            type="number"
            min={1}
            max={10}
            value={importance}
            onChange={(e) => setImportance(e.target.value)}
          />
        </label>
      </div>
      {err ? (
        <p role="alert" className="text-xs text-danger">
          {err}
        </p>
      ) : null}
      <div className="flex gap-2">
        <Button type="submit" size="sm" variant="primary" disabled={save.isPending}>
          Save
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={onDone}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

export function MemoryCard({ m, extra }: { m: Memory; extra?: ReactNode }) {
  const invalidate = useInvalidateMemories();
  const [editing, setEditing] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const proposed = m.status === "proposed";

  const patch = useMutation({
    mutationFn: (p: MemoryPatch) => api<Memory>(`/memories/${m.id}`, { method: "PATCH", json: p }),
    onSuccess: () => void invalidate(),
    onError: (e) => setErr(errorText(e)),
  });
  const remove = useMutation({
    mutationFn: () => api(`/memories/${m.id}`, { method: "DELETE" }),
    onSuccess: () => void invalidate(),
    onError: (e) => setErr(errorText(e)),
  });
  const busy = patch.isPending || remove.isPending;

  return (
    <Card className={proposed ? "border-warn/40" : m.is_pinned ? "border-cyan/40" : undefined}>
      <CardContent className="flex flex-col gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="cyan">{m.memory_type}</Badge>
          {proposed ? <Badge tone="warn">proposed</Badge> : null}
          <Badge title="Importance">imp {m.importance}/10</Badge>
          {m.is_pinned ? <Badge tone="ok">pinned</Badge> : null}
          {extra}
          <span className="ml-auto text-xs text-muted">{formatRelative(m.updated_at)}</span>
        </div>
        {editing ? (
          <MemoryEditor m={m} onDone={() => setEditing(false)} />
        ) : (
          <>
            <p className="text-sm whitespace-pre-wrap">{m.content}</p>
            {m.summary ? <p className="text-xs text-muted">{m.summary}</p> : null}
            <div className="flex flex-wrap items-center gap-3 text-xs text-muted">
              <span>confidence {Math.round(m.confidence * 100)}%</span>
              {m.expires_at ? <span>expires {new Date(m.expires_at).toLocaleString()}</span> : null}
              {m.source_conversation_id ? (
                <Link
                  to={`/chat/${m.source_conversation_id}`}
                  className="inline-flex items-center gap-1 text-cyan hover:underline"
                >
                  <MessageSquare className="size-3" /> source chat
                </Link>
              ) : null}
            </div>
          </>
        )}
        {err ? (
          <p role="alert" className="text-xs text-danger">
            {err}
          </p>
        ) : null}
        {editing ? null : proposed ? (
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="primary"
              disabled={busy}
              onClick={() => patch.mutate({ status: "active" })}
            >
              <Check /> Accept
            </Button>
            <Button size="sm" variant="outline" disabled={busy} onClick={() => remove.mutate()}>
              <X /> Reject
            </Button>
            <Button size="sm" variant="ghost" disabled={busy} onClick={() => setEditing(true)}>
              <Pencil /> Edit
            </Button>
          </div>
        ) : confirmDelete ? (
          <div className="flex items-center gap-2" role="group" aria-label="Confirm delete">
            <span className="text-xs text-danger">Permanently delete this memory and its vector?</span>
            <Button size="sm" variant="danger" disabled={busy} onClick={() => remove.mutate()}>
              Delete
            </Button>
            <Button size="sm" variant="outline" onClick={() => setConfirmDelete(false)}>
              Cancel
            </Button>
          </div>
        ) : (
          <div className="flex gap-1">
            <Button size="sm" variant="ghost" disabled={busy} onClick={() => setEditing(true)}>
              <Pencil /> Edit
            </Button>
            <Button
              size="sm"
              variant="ghost"
              disabled={busy}
              aria-pressed={m.is_pinned}
              onClick={() => patch.mutate({ is_pinned: !m.is_pinned })}
            >
              {m.is_pinned ? <PinOff /> : <Pin />} {m.is_pinned ? "Unpin" : "Pin"}
            </Button>
            <Button size="sm" variant="ghost" disabled={busy} onClick={() => setConfirmDelete(true)}>
              <Trash2 /> Delete
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

// ---------------------------------------------------------------- create

function CreateMemoryForm() {
  const invalidate = useInvalidateMemories();
  const id = useId();
  const [content, setContent] = useState("");
  const [summary, setSummary] = useState("");
  const [type, setType] = useState<MemoryType>("semantic");
  const [importance, setImportance] = useState("5");
  const [pinned, setPinned] = useState(false);
  const [expires, setExpires] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const create = useMutation({
    mutationFn: (body: MemoryCreate) => api<Memory>("/memories", { method: "POST", json: body }),
    onSuccess: () => {
      setContent("");
      setSummary("");
      setPinned(false);
      setExpires("");
      setErr(null);
      setMsg("Memory saved.");
      void invalidate();
    },
    onError: (e) => {
      setMsg(null);
      setErr(errorText(e));
    },
  });
  return (
    <Card>
      <CardHeader>
        <CardTitle>Remember something</CardTitle>
      </CardHeader>
      <CardContent>
        <form
          className="flex flex-col gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            const imp = Number.parseInt(importance, 10);
            if (!content.trim()) return setErr("Write what JARVIS should remember.");
            if (!Number.isInteger(imp) || imp < 1 || imp > 10) return setErr("Importance must be 1–10.");
            const exp = expires ? new Date(expires) : null;
            if (exp && Number.isNaN(exp.getTime())) return setErr("Expiry is not a valid date.");
            create.mutate({
              content: content.trim(),
              memory_type: type,
              summary: summary.trim() || null,
              importance: imp,
              is_pinned: pinned,
              expires_at: exp ? exp.toISOString() : null,
            });
          }}
        >
          <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-content`}>
            Content
            <Textarea
              id={`${id}-content`}
              rows={3}
              maxLength={4000}
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="e.g. I prefer concise answers with code examples."
            />
          </label>
          <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-summary`}>
            Summary (optional)
            <Input
              id={`${id}-summary`}
              maxLength={1000}
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
            />
          </label>
          <div className="flex flex-wrap items-end gap-3">
            <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-type`}>
              Tier
              <select
                id={`${id}-type`}
                className={selectClass}
                value={type}
                onChange={(e) => setType(e.target.value as MemoryType)}
              >
                {MEMORY_TYPES.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-imp`}>
              Importance (1–10)
              <Input
                id={`${id}-imp`}
                className="w-24"
                type="number"
                min={1}
                max={10}
                value={importance}
                onChange={(e) => setImportance(e.target.value)}
              />
            </label>
            <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-exp`}>
              Expires (optional)
              <Input
                id={`${id}-exp`}
                type="datetime-local"
                className="w-56"
                value={expires}
                onChange={(e) => setExpires(e.target.value)}
              />
            </label>
            <label className="flex h-9 items-center gap-2 text-sm">
              <input type="checkbox" checked={pinned} onChange={(e) => setPinned(e.target.checked)} />
              Pin
            </label>
          </div>
          {err ? (
            <p
              role="alert"
              className="rounded-lg border border-danger/40 bg-danger/10 p-2 text-xs text-danger"
            >
              {err}
            </p>
          ) : null}
          <div className="flex items-center gap-3">
            <Button type="submit" variant="primary" disabled={create.isPending}>
              Save memory
            </Button>
            {msg ? (
              <span role="status" className="text-xs text-muted">
                {msg}
              </span>
            ) : null}
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

// ---------------------------------------------------------------- search

function MemorySearch() {
  const [query, setQuery] = useState("");
  const [includeProposed, setIncludeProposed] = useState(false);
  const [submitted, setSubmitted] = useState<{ query: string; include_proposed: boolean } | null>(null);
  // A query (not a mutation) under ["memories"] so memory.updated / edits refresh the hits.
  const search = useQuery({
    queryKey: ["memories", "search", submitted?.query ?? "", submitted?.include_proposed ?? false],
    queryFn: () =>
      api<{ results: MemorySearchResult[] }>("/memories/search", {
        method: "POST",
        json: { ...submitted, k: 10 },
      }),
    enabled: submitted !== null,
  });
  return (
    <Card>
      <CardHeader>
        <CardTitle>Search memories</CardTitle>
        <span className="text-xs text-muted">Hybrid keyword (FTS5) + semantic (vector) retrieval</span>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <form
          role="search"
          className="flex flex-wrap items-center gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (query.trim()) setSubmitted({ query: query.trim(), include_proposed: includeProposed });
          }}
        >
          <Input
            className="min-w-64 flex-1"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="What do you remember about…"
            aria-label="Search memories"
            maxLength={1000}
          />
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={includeProposed}
              onChange={(e) => setIncludeProposed(e.target.checked)}
            />
            Include proposals
          </label>
          <Button type="submit" variant="primary" disabled={!query.trim() || search.isFetching}>
            {search.isFetching ? <Spinner /> : <Search />} Search
          </Button>
          {submitted ? (
            <Button type="button" variant="ghost" onClick={() => setSubmitted(null)}>
              Clear
            </Button>
          ) : null}
        </form>
        {submitted ? (
          <QueryState query={search} rows={2}>
            {(d) =>
              d.results.length === 0 ? (
                <StatePanel icon={<Search />} title="No matching memories" />
              ) : (
                <ol className="flex flex-col gap-2" aria-label="Search results">
                  {d.results.map((r) => (
                    <li key={r.id}>
                      <MemoryCard m={r} extra={<MatchBadges matchedBy={r.matched_by} score={r.score} />} />
                    </li>
                  ))}
                </ol>
              )
            }
          </QueryState>
        ) : null}
      </CardContent>
    </Card>
  );
}

// ---------------------------------------------------------------- explorer

function MemoryExplorer() {
  const [status, setStatus] = useState<MemoryStatus>("active");
  const [type, setType] = useState<TypeFilter>("all");
  const panelId = useId();
  const list = useQuery({
    queryKey: keys.memories(type, status),
    queryFn: () => {
      const p = new URLSearchParams({ status, limit: "200" });
      if (type !== "all") p.set("memory_type", type);
      return api<{ memories: Memory[] }>(`/memories?${p.toString()}`);
    },
  });
  const tierHint = MEMORY_TYPES.find((t) => t.id === type)?.hint;
  return (
    <section className="flex flex-col gap-3" aria-label="Memory explorer">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Tabs
          label="Memory status"
          controls={panelId}
          value={status}
          onChange={setStatus}
          tabs={[
            { id: "active", label: "Active" },
            { id: "proposed", label: "Proposals" },
          ]}
        />
        <Tabs<TypeFilter>
          label="Memory tier"
          controls={panelId}
          value={type}
          onChange={setType}
          tabs={[
            { id: "all", label: "All tiers" },
            ...MEMORY_TYPES.map((t) => ({ id: t.id, label: t.label })),
          ]}
        />
      </div>
      {tierHint ? <p className="text-xs text-muted">{tierHint}</p> : null}
      <div id={panelId} role="tabpanel" className="flex flex-col gap-2">
        <QueryState query={list} rows={4}>
          {(d) =>
            d.memories.length === 0 ? (
              <StatePanel
                icon={<Brain />}
                title={
                  status === "proposed"
                    ? "No proposals waiting for review"
                    : type === "all"
                      ? "No memories stored yet"
                      : "No memories stored in this tier yet"
                }
                description={
                  status === "proposed"
                    ? "Use “Suggest memories” in a chat to have JARVIS propose facts worth keeping."
                    : undefined
                }
              />
            ) : (
              d.memories.map((m) => <MemoryCard key={m.id} m={m} />)
            )
          }
        </QueryState>
      </div>
    </section>
  );
}

// ---------------------------------------------------------------- data controls

function AutoExtractToggle() {
  const qc = useQueryClient();
  const settings = useQuery({
    queryKey: keys.settings,
    queryFn: () => api<Record<string, unknown>>("/settings"),
  });
  const [err, setErr] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: (on: boolean) =>
      api<Record<string, unknown>>("/settings", {
        method: "PATCH",
        json: { values: { "memory.auto_extract": on } },
      }),
    onSuccess: (d) => {
      setErr(null);
      qc.setQueryData(keys.settings, d);
    },
    onError: (e) => setErr(errorText(e)),
  });
  return (
    <QueryState query={settings} rows={1}>
      {(s) => {
        const on = s["memory.auto_extract"] === true;
        return (
          <div className="flex flex-col gap-1">
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                role="switch"
                aria-checked={on}
                checked={on}
                disabled={save.isPending}
                onChange={(e) => save.mutate(e.target.checked)}
              />
              Automatically propose memories after conversations
            </label>
            <span className="text-xs text-muted">Proposals are never active until you accept them.</span>
            {err ? (
              <p role="alert" className="text-xs text-danger">
                {err}
              </p>
            ) : null}
          </div>
        );
      }}
    </QueryState>
  );
}

function DataControls() {
  const invalidate = useInvalidateMemories();
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [purgeOpen, setPurgeOpen] = useState(false);
  const [purgeErr, setPurgeErr] = useState<string | null>(null);

  const exportMem = useMutation({
    mutationFn: (format: "json" | "markdown") => apiText(`/memories/export?format=${format}`),
    onSuccess: (text, format) => {
      const stamp = new Date().toISOString().slice(0, 10);
      if (format === "json") downloadText(`jarvis-memories-${stamp}.json`, text, "application/json");
      else downloadText(`jarvis-memories-${stamp}.md`, text, "text/markdown");
      setErr(null);
      setMsg(`Exported memories as ${format === "json" ? "JSON" : "Markdown"}.`);
    },
    onError: (e) => setErr(errorText(e)),
  });
  const backup = useMutation({
    mutationFn: () => api<MemoryBackup>("/memory/backup", { method: "POST" }),
    onSuccess: (b) => {
      setErr(null);
      setMsg(`Backup written to ${b.path} (sha256 ${b.sha256.slice(0, 16)}…).`);
    },
    onError: (e) => setErr(errorText(e)),
  });
  const purge = useMutation({
    mutationFn: () =>
      api<{ purged: number }>("/memories/purge", { method: "POST", json: { confirm: "PURGE" } }),
    onSuccess: (r) => {
      setPurgeOpen(false);
      setPurgeErr(null);
      setErr(null);
      setMsg(`Purged ${r.purged} memories.`);
      void invalidate();
    },
    onError: (e) => setPurgeErr(errorText(e)),
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle>Data & privacy</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <AutoExtractToggle />
        <div className="flex flex-wrap gap-2">
          <Button size="sm" disabled={exportMem.isPending} onClick={() => exportMem.mutate("json")}>
            <Download /> Export JSON
          </Button>
          <Button size="sm" disabled={exportMem.isPending} onClick={() => exportMem.mutate("markdown")}>
            <Download /> Export Markdown
          </Button>
          <Button size="sm" disabled={backup.isPending} onClick={() => backup.mutate()}>
            {backup.isPending ? <Spinner /> : <HardDriveDownload />} Back up database
          </Button>
          <Button
            size="sm"
            variant="danger"
            className="ml-auto"
            onClick={() => {
              setPurgeErr(null);
              setPurgeOpen(true);
            }}
          >
            <Trash2 /> Purge all memories
          </Button>
        </div>
        <p className="text-xs text-muted">
          Backups are checksummed SQLite snapshots. OS keyring secrets are never exported (SEC-006).
        </p>
        {msg ? (
          <p role="status" className="font-mono text-xs break-all text-muted">
            {msg}
          </p>
        ) : null}
        {err ? (
          <p role="alert" className="text-xs text-danger">
            {err}
          </p>
        ) : null}
      </CardContent>
      {purgeOpen ? (
        <TypedConfirmDialog
          title="Purge all memories?"
          description="Every memory in every tier — including pinned memories and pending proposals — and their vectors will be permanently deleted. This cannot be undone. Export or back up first if you may need them."
          word="PURGE"
          actionLabel="Purge everything"
          pending={purge.isPending}
          error={purgeErr}
          onConfirm={() => purge.mutate()}
          onClose={() => setPurgeOpen(false)}
        />
      ) : null}
    </Card>
  );
}

export default function MemoryPage() {
  return (
    <Page
      title="Memory"
      subtitle="SCR-059 · what JARVIS remembers about you, across four tiers — stored locally"
      actions={
        <Button asChild variant="outline" size="sm">
          <Link to="/memory/knowledge">Knowledge base</Link>
        </Button>
      }
    >
      <MemorySearch />
      <MemoryExplorer />
      <CreateMemoryForm />
      <DataControls />
    </Page>
  );
}
