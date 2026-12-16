import { Badge, cn } from "@jarvis/ui";
import type { IntelItem } from "@jarvis/shared-types";
import { useState } from "react";
import { Page } from "../../app/shell/Page";
import { EmptyFeed, FilteredItems, SyncButton, useIntelItems } from "./items";

const SEVERITIES = ["critical", "high", "medium", "low"] as const;
type Severity = (typeof SEVERITIES)[number];

export function severityOf(i: IntelItem): Severity | "unknown" {
  return SEVERITIES.find((s) => i.topics.includes(s)) ?? "unknown";
}

const TONE: Record<Severity | "unknown", "danger" | "warn" | "cyan" | "neutral"> = {
  critical: "danger",
  high: "danger",
  medium: "warn",
  low: "cyan",
  unknown: "neutral",
};

export default function SecurityPage() {
  const items = useIntelItems({ source_type: "cve_nvd" });
  const [sev, setSev] = useState<Set<Severity>>(new Set());
  const toggle = (s: Severity) =>
    setSev((cur) => {
      const next = new Set(cur);
      if (next.has(s)) next.delete(s);
      else next.add(s);
      return next;
    });
  return (
    <Page
      title="Security advisories"
      subtitle="SCR-067 · CVEs from NVD; critical advisories raise a desktop alert"
      actions={<SyncButton />}
    >
      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter by severity">
        {SEVERITIES.map((s) => (
          <button
            key={s}
            type="button"
            aria-pressed={sev.has(s)}
            onClick={() => toggle(s)}
            className={cn(
              "rounded-full border px-3 py-1 text-xs capitalize focus-visible:outline-2 focus-visible:outline-cyan",
              sev.has(s) ? "border-cyan bg-cyan/10 text-cyan" : "border-line text-muted hover:text-fg",
            )}
          >
            {s}
          </button>
        ))}
      </div>
      <FilteredItems
        query={items}
        filter={sev.size ? (i) => sev.has(severityOf(i) as Severity) : undefined}
        extra={(i) => {
          const s = severityOf(i);
          return <Badge tone={TONE[s]}>severity: {s}</Badge>;
        }}
        empty={<EmptyFeed title="No matching CVE advisories" description="Enable the NVD source and sync." />}
      />
    </Page>
  );
}
