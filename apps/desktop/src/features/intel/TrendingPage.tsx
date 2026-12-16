import { cn } from "@jarvis/ui";
import { useMemo, useState } from "react";
import { Page } from "../../app/shell/Page";
import { EmptyFeed, FilteredItems, SyncButton, useIntelItems } from "./items";

export default function TrendingPage() {
  const items = useIntelItems({ source_type: "github_api" });
  const [lang, setLang] = useState<string | null>(null);
  // Language/topic pills come from the repos themselves (first topic is the primary language).
  const pills = useMemo(() => {
    const counts = new Map<string, number>();
    for (const i of items.data?.items ?? [])
      for (const t of i.topics) counts.set(t, (counts.get(t) ?? 0) + 1);
    return [...counts.entries()]
      .sort((a, b) => b[1] - a[1])
      .slice(0, 16)
      .map(([t]) => t);
  }, [items.data]);
  return (
    <Page
      title="GitHub trending"
      subtitle="SCR-066 · new and rising open-source repositories from your GitHub sources"
      actions={<SyncButton />}
    >
      {pills.length ? (
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter by language or topic">
          {[null, ...pills].map((p) => (
            <button
              key={p ?? "all"}
              type="button"
              aria-pressed={lang === p}
              onClick={() => setLang(p)}
              className={cn(
                "rounded-full border px-3 py-1 text-xs focus-visible:outline-2 focus-visible:outline-cyan",
                lang === p ? "border-cyan bg-cyan/10 text-cyan" : "border-line text-muted hover:text-fg",
              )}
            >
              {p ?? "All"}
            </button>
          ))}
        </div>
      ) : null}
      <FilteredItems
        query={items}
        filter={lang ? (i) => i.topics.includes(lang) : undefined}
        empty={
          <EmptyFeed
            title="No trending repos cached for filter"
            description="Enable a GitHub source and sync."
          />
        }
      />
    </Page>
  );
}
