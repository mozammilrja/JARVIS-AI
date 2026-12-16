import { Badge, Button, Card, CardContent, cn, Spinner, StatePanel } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { IntelItem, IntelSyncReport } from "@jarvis/shared-types";
import {
  Bookmark,
  BookmarkCheck,
  BookOpenCheck,
  Eye,
  EyeOff,
  ExternalLink,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { useState, type ReactNode } from "react";
import { api } from "../../lib/api-client";
import { errorText } from "../../lib/errors";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { useLive } from "../../stores/live";
import { QueryState } from "../../app/shell/QueryState";

export interface ItemFilters {
  q?: string;
  category?: string;
  source_type?: IntelItem["source_type"];
  bookmarked?: boolean;
  unread?: boolean;
  limit?: number;
}

export function itemsPath(f: ItemFilters): string {
  const p = new URLSearchParams();
  if (f.q?.trim()) p.set("q", f.q.trim());
  if (f.category) p.set("category", f.category);
  if (f.source_type) p.set("source_type", f.source_type);
  if (f.bookmarked !== undefined) p.set("bookmarked", String(f.bookmarked));
  if (f.unread) p.set("unread", "true");
  p.set("limit", String(f.limit ?? 100));
  return `/intel/items?${p.toString()}`;
}

export function useIntelItems(f: ItemFilters) {
  const path = itemsPath(f);
  return useQuery({ queryKey: keys.intelItems(path), queryFn: () => api<{ items: IntelItem[] }>(path) });
}

/** Only http(s) URLs become links; anything else from a feed is shown as inert text. */
export function safeHref(url: string): string | null {
  try {
    const u = new URL(url);
    return u.protocol === "https:" || u.protocol === "http:" ? u.href : null;
  } catch {
    return null;
  }
}

export function ExternalTitle({ item, onOpen }: { item: IntelItem; onOpen?: () => void }) {
  const href = safeHref(item.canonical_url);
  if (!href) return <span className="text-sm font-medium">{item.title}</span>;
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      onClick={onOpen}
      className="inline-flex items-start gap-1 text-sm font-medium hover:text-cyan hover:underline"
    >
      {item.title}
      <ExternalLink className="mt-0.5 size-3 shrink-0" aria-hidden />
      <span className="sr-only">(opens in your browser)</span>
    </a>
  );
}

/**
 * One feed entry. All fetched text (title, summaries, author) is untrusted third-party
 * content: rendered as plain React text only — never HTML or Markdown (SEC-007).
 */
export function IntelItemCard({ item, extra }: { item: IntelItem; extra?: ReactNode }) {
  const qc = useQueryClient();
  const toast = useLive((s) => s.pushToast);
  const [err, setErr] = useState<string | null>(null);
  const invalidate = () => qc.invalidateQueries({ queryKey: ["intel", "items"] });
  const mark = useMutation({
    mutationFn: (p: { is_read?: boolean; is_bookmarked?: boolean }) =>
      api<IntelItem>(`/intel/items/${item.id}`, { method: "PATCH", json: p }),
    onSuccess: () => void invalidate(),
    onError: (e) => setErr(errorText(e)),
  });
  const summarize = useMutation({
    mutationFn: () => api<IntelItem>(`/intel/items/${item.id}/summarize`, { method: "POST" }),
    onSuccess: () => {
      setErr(null);
      void invalidate();
    },
    onError: (e) => setErr(errorText(e)),
  });
  const save = useMutation({
    mutationFn: () => api<{ document_id: string }>(`/intel/items/${item.id}/save`, { method: "POST" }),
    onSuccess: () => {
      setErr(null);
      void invalidate();
      void qc.invalidateQueries({ queryKey: keys.knowledgeDocs });
      toast({ title: "Saved to knowledge base", body: item.title, tone: "info" });
    },
    onError: (e) => setErr(errorText(e)),
  });
  return (
    <Card className={cn(item.is_read && "opacity-75")}>
      <CardContent className="flex flex-col gap-2">
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
          <span className="font-medium text-fg">{item.source_name}</span>
          <Badge>{item.category}</Badge>
          {extra}
          {!item.is_read ? <Badge tone="cyan">new</Badge> : null}
          <span className="ml-auto">{formatRelative(item.published_at ?? item.fetched_at)}</span>
        </div>
        <ExternalTitle item={item} onOpen={() => !item.is_read && mark.mutate({ is_read: true })} />
        {item.author ? <p className="text-xs text-muted">by {item.author}</p> : null}
        {item.ai_summary ? (
          <div className="rounded-lg border border-cyan/30 bg-cyan/5 p-2">
            <p className="mb-1 flex items-center gap-1 text-[11px] font-medium text-cyan">
              <Sparkles className="size-3" /> AI summary · source: {item.source_name}
            </p>
            <p className="text-sm whitespace-pre-wrap" data-testid="ai-summary">
              {item.ai_summary}
            </p>
          </div>
        ) : item.summary_raw ? (
          <p className="line-clamp-4 text-sm whitespace-pre-wrap text-muted">{item.summary_raw}</p>
        ) : null}
        {item.topics.length ? (
          <div className="flex flex-wrap gap-1" aria-label="Topics">
            {item.topics.map((t) => (
              <Badge key={t} tone="neutral">
                {t}
              </Badge>
            ))}
          </div>
        ) : null}
        {err ? (
          <p role="alert" className="text-xs text-danger">
            {err}
          </p>
        ) : null}
        <div className="flex flex-wrap gap-1">
          <Button
            size="sm"
            variant="ghost"
            aria-pressed={item.is_bookmarked}
            disabled={mark.isPending}
            onClick={() => mark.mutate({ is_bookmarked: !item.is_bookmarked })}
          >
            {item.is_bookmarked ? <BookmarkCheck className="text-cyan" /> : <Bookmark />}
            {item.is_bookmarked ? "Bookmarked" : "Bookmark"}
          </Button>
          <Button
            size="sm"
            variant="ghost"
            disabled={mark.isPending}
            onClick={() => mark.mutate({ is_read: !item.is_read })}
          >
            {item.is_read ? <EyeOff /> : <Eye />} {item.is_read ? "Mark unread" : "Mark read"}
          </Button>
          <Button size="sm" variant="ghost" disabled={summarize.isPending} onClick={() => summarize.mutate()}>
            {summarize.isPending ? <Spinner /> : <Sparkles />}{" "}
            {item.ai_summary ? "Re-summarize" : "AI summary"}
          </Button>
          <Button size="sm" variant="ghost" disabled={save.isPending} onClick={() => save.mutate()}>
            <BookOpenCheck /> Save to knowledge
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

export function ItemList({
  items,
  empty,
  extra,
}: {
  items: IntelItem[];
  empty: ReactNode;
  extra?: (i: IntelItem) => ReactNode;
}) {
  if (items.length === 0) return <>{empty}</>;
  return (
    <ul className="flex flex-col gap-3" aria-label="Items">
      {items.map((i) => (
        <li key={i.id}>
          <IntelItemCard item={i} extra={extra?.(i)} />
        </li>
      ))}
    </ul>
  );
}

export function FilteredItems({
  query,
  empty,
  filter,
  extra,
}: {
  query: ReturnType<typeof useIntelItems>;
  empty: ReactNode;
  filter?: (i: IntelItem) => boolean;
  extra?: (i: IntelItem) => ReactNode;
}) {
  return (
    <QueryState query={query} rows={4}>
      {(d) => <ItemList items={filter ? d.items.filter(filter) : d.items} empty={empty} extra={extra} />}
    </QueryState>
  );
}

export function summarizeSync(r: IntelSyncReport): string {
  const all = Object.values(r.sources);
  if (all.length === 0) return "No enabled sources to sync.";
  const fresh = all.reduce((n, s) => n + (s.new ?? 0), 0);
  const failed = all.filter((s) => s.status === "error").length;
  const limited = all.filter((s) => String(s.status).startsWith("rate_limited")).length;
  const parts = [`${all.length} sources checked`, `${fresh} new items`];
  if (limited) parts.push(`${limited} rate-limited (will retry later)`);
  if (failed) parts.push(`${failed} failed`);
  return parts.join(" · ");
}

export function SyncButton({
  sourceIds,
  onReport,
}: {
  sourceIds?: string[];
  onReport?: (r: IntelSyncReport) => void;
}) {
  const qc = useQueryClient();
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const sync = useMutation({
    mutationFn: () =>
      api<IntelSyncReport>("/intel/sync", {
        method: "POST",
        json: sourceIds ? { source_ids: sourceIds, force: true } : { force: true },
      }),
    onSuccess: (r) => {
      setErr(null);
      setMsg(summarizeSync(r));
      onReport?.(r);
      void qc.invalidateQueries({ queryKey: ["intel"] });
    },
    onError: (e) => {
      setMsg(null);
      setErr(errorText(e));
    },
  });
  return (
    <div className="flex items-center gap-2">
      {msg ? (
        <span role="status" className="text-xs text-muted">
          {msg}
        </span>
      ) : null}
      {err ? (
        <span role="alert" className="text-xs text-danger">
          {err}
        </span>
      ) : null}
      <Button size="sm" variant="primary" onClick={() => sync.mutate()} disabled={sync.isPending}>
        {sync.isPending ? <Spinner /> : <RefreshCw />} Sync now
      </Button>
    </div>
  );
}

export function EmptyFeed({ title, description }: { title: string; description?: ReactNode }) {
  return <StatePanel icon={<RefreshCw />} title={title} description={description} />;
}
