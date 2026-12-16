import { Badge, Button, Card, CardContent, Input, Spinner } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { BriefingRecord, IntelSource, TechBriefing } from "@jarvis/shared-types";
import { Newspaper, Search } from "lucide-react";
import { useId, useMemo, useState } from "react";
import { Link } from "react-router";
import { api } from "../../lib/api-client";
import { errorText } from "../../lib/errors";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { Markdown } from "../chat/Markdown";
import { EmptyFeed, FilteredItems, SyncButton, useIntelItems } from "./items";

function TechBriefingCard() {
  const qc = useQueryClient();
  const history = useQuery({
    queryKey: keys.briefings,
    queryFn: () => api<{ briefings: BriefingRecord[] }>("/intel/briefings"),
  });
  const generate = useMutation({
    mutationFn: () => api<TechBriefing>("/intel/briefing?hours=24", { method: "POST" }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: keys.briefings }),
  });
  const latest = history.data?.briefings.find((b) => b.briefing_type === "tech_daily");
  const markdown = generate.data?.markdown ?? latest?.markdown_content;
  return (
    <Card>
      <CardContent className="flex flex-col gap-2">
        <details open={Boolean(generate.data)}>
          <summary className="flex cursor-pointer items-center gap-2 text-sm font-semibold">
            <Newspaper className="size-4" /> Daily tech briefing
            {latest && !generate.data ? <Badge>{formatRelative(latest.created_at)}</Badge> : null}
          </summary>
          <div className="mt-3">
            {markdown ? (
              <Markdown text={markdown} />
            ) : (
              <p className="text-sm text-muted">No tech briefing yet — sync sources, then generate one.</p>
            )}
          </div>
        </details>
        <div className="flex items-center gap-2">
          <Button size="sm" onClick={() => generate.mutate()} disabled={generate.isPending}>
            {generate.isPending ? <Spinner /> : <Newspaper />} Generate from last 24h
          </Button>
          {generate.isError ? (
            <span role="alert" className="text-xs text-danger">
              {errorText(generate.error)}
            </span>
          ) : null}
        </div>
      </CardContent>
    </Card>
  );
}

export default function FeedPage() {
  const id = useId();
  const [draft, setDraft] = useState("");
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [unread, setUnread] = useState(false);
  const sources = useQuery({
    queryKey: keys.intelSources,
    queryFn: () => api<{ sources: IntelSource[] }>("/intel/sources"),
  });
  const categories = useMemo(
    () => [...new Set((sources.data?.sources ?? []).map((s) => s.category))].sort(),
    [sources.data],
  );
  const items = useIntelItems({ q, category: category || undefined, unread });
  const noSources = sources.data?.sources.length === 0;
  return (
    <Page
      title="Tech intelligence"
      subtitle="SCR-065 · your feeds ranked by relevance to your stack; every summary links its source"
      actions={<SyncButton />}
    >
      <TechBriefingCard />
      <form
        role="search"
        className="flex flex-wrap items-end gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          setQ(draft);
        }}
      >
        <label htmlFor={`${id}-q`} className="sr-only">
          Search the feed
        </label>
        <Input
          id={`${id}-q`}
          className="min-w-64 flex-1"
          value={draft}
          maxLength={200}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Search titles and summaries"
        />
        <label htmlFor={`${id}-cat`} className="sr-only">
          Category
        </label>
        <select
          id={`${id}-cat`}
          className="h-9 rounded-lg border border-line bg-canvas px-2 text-sm"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
        >
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <label className="flex h-9 items-center gap-2 text-sm">
          <input type="checkbox" checked={unread} onChange={(e) => setUnread(e.target.checked)} />
          Unread only
        </label>
        <Button type="submit">
          <Search /> Search
        </Button>
      </form>
      <FilteredItems
        query={items}
        empty={
          <EmptyFeed
            title={
              q || category || unread
                ? "No items match these filters"
                : "Sync sources to load technology intelligence"
            }
            description={
              noSources ? (
                <>
                  No sources yet —{" "}
                  <Link className="text-cyan underline" to="/intelligence/sources">
                    add recommended sources
                  </Link>
                  .
                </>
              ) : undefined
            }
          />
        }
      />
    </Page>
  );
}
