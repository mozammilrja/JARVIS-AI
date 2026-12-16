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
import type { IntelSource, IntelSourceCreate, IntelSourceType, IntelSyncReport } from "@jarvis/shared-types";
import { Plus, Rss, Sparkles, Trash2 } from "lucide-react";
import { useId, useState } from "react";
import { api } from "../../lib/api-client";
import { errorText } from "../../lib/errors";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { SyncButton } from "./items";

const TYPES: { id: IntelSourceType; label: string }[] = [
  { id: "rss", label: "RSS" },
  { id: "atom", label: "Atom" },
  { id: "github_api", label: "GitHub API" },
  { id: "cve_nvd", label: "NVD CVE API" },
];
const INTERVALS = [15, 30, 60, 180, 360, 720, 1440];
const selectClass = "h-9 rounded-lg border border-line bg-canvas px-2 text-sm";

function intervalLabel(m: number): string {
  return m < 60 ? `${m} min` : m === 1440 ? "daily" : `${m / 60} h`;
}

function statusTone(status: string): "ok" | "warn" | "danger" | "neutral" {
  if (status === "ok") return "ok";
  if (status === "error") return "danger";
  if (status.startsWith("rate_limited") || status === "deferred") return "warn";
  return "neutral";
}

function AddSourceForm() {
  const qc = useQueryClient();
  const id = useId();
  const [name, setName] = useState("");
  const [category, setCategory] = useState("");
  const [type, setType] = useState<IntelSourceType>("rss");
  const [url, setUrl] = useState("");
  const [interval, setPollInterval] = useState(60);
  const [err, setErr] = useState<string | null>(null);
  const add = useMutation({
    mutationFn: (b: IntelSourceCreate) => api<IntelSource>("/intel/sources", { method: "POST", json: b }),
    onSuccess: () => {
      setName("");
      setCategory("");
      setUrl("");
      setErr(null);
      void qc.invalidateQueries({ queryKey: keys.intelSources });
    },
    onError: (e) => setErr(errorText(e)),
  });
  return (
    <form
      aria-label="Add source"
      className="grid gap-3 sm:grid-cols-2"
      onSubmit={(e) => {
        e.preventDefault();
        let parsed: URL | null;
        try {
          parsed = new URL(url.trim());
        } catch {
          parsed = null;
        }
        if (!name.trim() || !category.trim()) return setErr("Name and category are required.");
        if (!parsed || parsed.protocol !== "https:") return setErr("Feed URLs must start with https://");
        add.mutate({
          name: name.trim(),
          category: category.trim().toLowerCase(),
          source_type: type,
          url: parsed.href,
          poll_interval_minutes: interval,
        });
      }}
    >
      <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-name`}>
        Name
        <Input id={`${id}-name`} value={name} maxLength={120} onChange={(e) => setName(e.target.value)} />
      </label>
      <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-cat`}>
        Category
        <Input
          id={`${id}-cat`}
          value={category}
          maxLength={40}
          placeholder="e.g. ai, rust, devops"
          onChange={(e) => setCategory(e.target.value)}
        />
      </label>
      <label className="flex flex-col gap-1 text-sm sm:col-span-2" htmlFor={`${id}-url`}>
        Feed URL (https only)
        <Input
          id={`${id}-url`}
          type="url"
          inputMode="url"
          value={url}
          maxLength={2000}
          placeholder="https://example.com/feed.xml"
          onChange={(e) => setUrl(e.target.value)}
        />
      </label>
      <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-type`}>
        Type
        <select
          id={`${id}-type`}
          className={selectClass}
          value={type}
          onChange={(e) => setType(e.target.value as IntelSourceType)}
        >
          {TYPES.map((t) => (
            <option key={t.id} value={t.id}>
              {t.label}
            </option>
          ))}
        </select>
      </label>
      <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-int`}>
        Check every
        <select
          id={`${id}-int`}
          className={selectClass}
          value={interval}
          onChange={(e) => setPollInterval(Number(e.target.value))}
        >
          {INTERVALS.map((m) => (
            <option key={m} value={m}>
              {intervalLabel(m)}
            </option>
          ))}
        </select>
      </label>
      {err ? (
        <p role="alert" className="text-xs text-danger sm:col-span-2">
          {err}
        </p>
      ) : null}
      <div className="sm:col-span-2">
        <Button type="submit" variant="primary" disabled={add.isPending}>
          <Plus /> Add source
        </Button>
      </div>
    </form>
  );
}

function SourceRow({ s, report }: { s: IntelSource; report?: IntelSyncReport["sources"][string] }) {
  const qc = useQueryClient();
  const [err, setErr] = useState<string | null>(null);
  const invalidate = () => qc.invalidateQueries({ queryKey: keys.intelSources });
  const patch = useMutation({
    mutationFn: (p: { is_enabled?: boolean; poll_interval_minutes?: number }) =>
      api<IntelSource>(`/intel/sources/${s.id}`, { method: "PATCH", json: p }),
    onSuccess: () => void invalidate(),
    onError: (e) => setErr(errorText(e)),
  });
  const remove = useMutation({
    mutationFn: () => api(`/intel/sources/${s.id}`, { method: "DELETE" }),
    onSuccess: () => void invalidate(),
    onError: (e) => setErr(errorText(e)),
  });
  return (
    <tr className="border-b border-line/50 last:border-0">
      <td className="px-4 py-2">
        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            role="switch"
            aria-checked={s.is_enabled}
            checked={s.is_enabled}
            disabled={patch.isPending}
            onChange={(e) => patch.mutate({ is_enabled: e.target.checked })}
            aria-label={`Enable ${s.name}`}
          />
          <span className="text-sm">{s.name}</span>
        </label>
        <p className="truncate font-mono text-[10px] text-muted" title={s.url}>
          {s.url}
        </p>
        {err ? (
          <p role="alert" className="text-xs text-danger">
            {err}
          </p>
        ) : null}
      </td>
      <td className="px-4 py-2">
        <Badge>{s.category}</Badge>
      </td>
      <td className="px-4 py-2 font-mono text-xs">{TYPES.find((t) => t.id === s.source_type)?.label}</td>
      <td className="px-4 py-2">
        <select
          aria-label={`Poll interval for ${s.name}`}
          className="h-8 rounded-lg border border-line bg-canvas px-2 text-xs"
          value={s.poll_interval_minutes}
          disabled={patch.isPending}
          onChange={(e) => patch.mutate({ poll_interval_minutes: Number(e.target.value) })}
        >
          {[...new Set([...INTERVALS, s.poll_interval_minutes])]
            .sort((a, b) => a - b)
            .map((m) => (
              <option key={m} value={m}>
                {intervalLabel(m)}
              </option>
            ))}
        </select>
      </td>
      <td className="px-4 py-2 text-xs text-muted">
        {s.last_fetched_at ? formatRelative(s.last_fetched_at) : "never"}
        {s.etag || s.last_modified ? <span className="ml-1 font-mono text-[10px]">· cached</span> : null}
      </td>
      <td className="px-4 py-2">
        {report ? (
          <Badge tone={statusTone(report.status)} title={report.error}>
            {report.status}
            {report.new !== undefined ? ` · ${report.new} new` : ""}
          </Badge>
        ) : null}
      </td>
      <td className="px-4 py-2 text-right">
        <ConfirmButton
          label={`Remove ${s.name}`}
          confirmLabel="Remove"
          icon={<Trash2 />}
          disabled={remove.isPending}
          onConfirm={() => remove.mutate()}
        />
      </td>
    </tr>
  );
}

export default function SourcesPage() {
  const qc = useQueryClient();
  const [report, setReport] = useState<IntelSyncReport | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const sources = useQuery({
    queryKey: keys.intelSources,
    queryFn: () => api<{ sources: IntelSource[] }>("/intel/sources"),
  });
  const defaults = useMutation({
    mutationFn: () => api<{ sources: IntelSource[] }>("/intel/sources/defaults", { method: "POST" }),
    onSuccess: (d) => {
      setErr(null);
      qc.setQueryData(keys.intelSources, d);
      void qc.invalidateQueries({ queryKey: keys.intelSources });
    },
    onError: (e) => setErr(errorText(e)),
  });
  const addDefaults = (
    <Button size="sm" onClick={() => defaults.mutate()} disabled={defaults.isPending}>
      <Sparkles /> Add recommended sources
    </Button>
  );
  return (
    <Page
      title="Sources"
      subtitle="SCR-068 · feeds JARVIS polls (conditional requests, polite rate limits, https only)"
      actions={
        <div className="flex items-center gap-2">
          {addDefaults}
          <SyncButton onReport={setReport} />
        </div>
      }
    >
      {err ? (
        <p role="alert" className="text-xs text-danger">
          {err}
        </p>
      ) : null}
      <Card className="overflow-hidden">
        <QueryState query={sources} rows={5}>
          {(d) =>
            d.sources.length === 0 ? (
              <StatePanel
                className="m-4"
                icon={<Rss />}
                title="Add your first RSS feed"
                description="Or start with a curated set of official AI, language, DevOps and security sources."
                action={addDefaults}
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="text-left text-xs text-muted">
                    <tr className="border-b border-line">
                      <th className="px-4 py-2 font-medium">Source</th>
                      <th className="px-4 py-2 font-medium">Category</th>
                      <th className="px-4 py-2 font-medium">Type</th>
                      <th className="px-4 py-2 font-medium">Interval</th>
                      <th className="px-4 py-2 font-medium">Last fetched</th>
                      <th className="px-4 py-2 font-medium">Last sync</th>
                      <th className="px-4 py-2">
                        <span className="sr-only">Actions</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {d.sources.map((s) => (
                      <SourceRow key={s.id} s={s} report={report?.sources[s.id]} />
                    ))}
                  </tbody>
                </table>
              </div>
            )
          }
        </QueryState>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Add a source</CardTitle>
        </CardHeader>
        <CardContent>
          <AddSourceForm />
        </CardContent>
      </Card>
    </Page>
  );
}
