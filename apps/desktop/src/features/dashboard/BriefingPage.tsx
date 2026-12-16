import { Badge, Button, Card, CardContent, Spinner, StatePanel } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { BriefingRecord, PersonalBriefing } from "@jarvis/shared-types";
import { RefreshCw, Sun } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { api } from "../../lib/api-client";
import { errorText } from "../../lib/errors";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { Markdown } from "../chat/Markdown";

function Stat({ label, value, tone }: { label: string; value: number; tone?: "danger" | "warn" }) {
  return (
    <div className="rounded-lg border border-line px-3 py-2">
      <p className="text-xs text-muted">{label}</p>
      <p className={tone === "danger" ? "text-lg font-semibold text-danger" : "text-lg font-semibold"}>
        {value}
      </p>
    </div>
  );
}

export default function BriefingPage() {
  const qc = useQueryClient();
  const [fresh, setFresh] = useState<PersonalBriefing | null>(null);
  const history = useQuery({
    queryKey: keys.briefings,
    queryFn: () => api<{ briefings: BriefingRecord[] }>("/intel/briefings"),
  });
  const generate = useMutation({
    mutationFn: () => api<PersonalBriefing>("/productivity/briefing", { method: "POST" }),
    onSuccess: (b) => {
      setFresh(b);
      void qc.invalidateQueries({ queryKey: keys.briefings });
    },
  });
  const hasBriefing =
    fresh !== null || (history.data?.briefings.some((b) => b.briefing_type === "personal_daily") ?? false);
  const action = (
    <Button variant="primary" size="sm" onClick={() => generate.mutate()} disabled={generate.isPending}>
      {generate.isPending ? <Spinner /> : <RefreshCw />} {hasBriefing ? "Regenerate" : "Generate now"}
    </Button>
  );
  return (
    <Page
      title="Daily briefing"
      subtitle="SCR-008 · agenda, tasks, system health and tech news — compiled locally"
      actions={action}
    >
      {generate.isError ? (
        <p role="alert" className="text-xs text-danger">
          {errorText(generate.error)}
        </p>
      ) : null}
      {fresh ? (
        <div className="grid gap-4 lg:grid-cols-[1fr_220px]">
          <Card>
            <CardContent>
              <Markdown text={fresh.markdown} />
            </CardContent>
          </Card>
          <aside className="flex flex-col gap-2" aria-label="At a glance">
            <Stat label="Events today" value={fresh.events.length} />
            <Stat label="Open tasks" value={fresh.tasks.length} />
            <Stat
              label="Overdue"
              value={fresh.overdue_count}
              tone={fresh.overdue_count ? "danger" : undefined}
            />
            <Stat label="Active alerts" value={fresh.alerts.length} />
            <Button asChild variant="outline" size="sm">
              <Link to="/productivity/tasks">Open tasks</Link>
            </Button>
            <Button asChild variant="outline" size="sm">
              <Link to="/intelligence">Tech feed</Link>
            </Button>
          </aside>
        </div>
      ) : (
        <QueryState query={history} rows={6}>
          {(d) => {
            const last = d.briefings.find((b) => b.briefing_type === "personal_daily");
            return last ? (
              <Card>
                <CardContent className="flex flex-col gap-2">
                  <Badge className="self-start">compiled {formatRelative(last.created_at)}</Badge>
                  <Markdown text={last.markdown_content} />
                </CardContent>
              </Card>
            ) : (
              <StatePanel icon={<Sun />} title="No briefing compiled yet — Generate now" action={action} />
            );
          }}
        </QueryState>
      )}
    </Page>
  );
}
