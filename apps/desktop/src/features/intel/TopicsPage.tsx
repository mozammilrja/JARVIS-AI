import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { X } from "lucide-react";
import { useId, useState } from "react";
import { api } from "../../lib/api-client";
import { errorText } from "../../lib/errors";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { FilteredItems, useIntelItems } from "./items";

const SETTING = "intel.stack_keywords";
const SUGGESTED = [
  "ai",
  "agents",
  "llm",
  "react",
  "next.js",
  "typescript",
  "python",
  "rust",
  "go",
  "kubernetes",
  "docker",
  "devops",
  "security",
  "linux",
  "postgres",
  "sqlite",
  "tauri",
  "fastapi",
  "ui/ux",
];
const MAX_KEYWORDS = 50;

function KeywordEditor({ initial }: { initial: string[] }) {
  const qc = useQueryClient();
  const id = useId();
  const [words, setWords] = useState(initial);
  const [draft, setDraft] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const dirty = words.join("\n") !== initial.join("\n");
  const save = useMutation({
    mutationFn: (values: string[]) =>
      api<Record<string, unknown>>("/settings", { method: "PATCH", json: { values: { [SETTING]: values } } }),
    onSuccess: (d) => {
      setErr(null);
      setMsg("Saved — new items are scored against these keywords on the next sync.");
      qc.setQueryData(keys.settings, d);
    },
    onError: (e) => {
      setMsg(null);
      setErr(errorText(e));
    },
  });
  function add(raw: string) {
    const parts = raw
      .split(",")
      .map((w) => w.trim().toLowerCase())
      .filter((w) => w && w.length <= 40);
    setWords((cur) => [...new Set([...cur, ...parts])].slice(0, MAX_KEYWORDS));
    setDraft("");
  }
  const remove = (w: string) => setWords((cur) => cur.filter((x) => x !== w));
  return (
    <div className="flex flex-col gap-3">
      <ul className="flex flex-wrap gap-1.5" aria-label="Your stack keywords">
        {words.length === 0 ? (
          <li className="text-sm text-muted">No keywords yet — everything is ranked equally.</li>
        ) : null}
        {words.map((w) => (
          <li key={w}>
            <Badge tone="cyan" className="gap-1 py-1 normal-case">
              {w}
              <button
                type="button"
                aria-label={`Remove ${w}`}
                onClick={() => remove(w)}
                className="hover:text-fg"
              >
                <X className="size-3" />
              </button>
            </Badge>
          </li>
        ))}
      </ul>
      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          add(draft);
        }}
      >
        <label htmlFor={`${id}-kw`} className="sr-only">
          Add keywords
        </label>
        <Input
          id={`${id}-kw`}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Add keywords, comma separated"
        />
        <Button type="submit" disabled={!draft.trim()}>
          Add
        </Button>
      </form>
      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Suggested topics">
        {SUGGESTED.filter((s) => !words.includes(s)).map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => add(s)}
            className="rounded-full border border-line px-2.5 py-0.5 text-xs text-muted hover:border-cyan hover:text-fg focus-visible:outline-2 focus-visible:outline-cyan"
          >
            + {s}
          </button>
        ))}
      </div>
      {err ? (
        <p role="alert" className="text-xs text-danger">
          {err}
        </p>
      ) : null}
      <div className="flex items-center gap-2">
        <Button variant="primary" disabled={!dirty || save.isPending} onClick={() => save.mutate(words)}>
          Save
        </Button>
        <Button variant="outline" disabled={words.length === 0} onClick={() => setWords([])}>
          Reset
        </Button>
        <span role="status" className="text-xs text-muted">
          {dirty ? "Unsaved changes" : msg}
        </span>
      </div>
    </div>
  );
}

export default function TopicsPage() {
  const settings = useQuery({
    queryKey: keys.settings,
    queryFn: () => api<Record<string, unknown>>("/settings"),
  });
  const preview = useIntelItems({ limit: 8 });
  return (
    <Page
      title="Topics & stack"
      subtitle="SCR-069 · keywords that boost relevance — personalization stays on this device"
    >
      <Card>
        <CardHeader>
          <CardTitle>Your stack</CardTitle>
          <span className="text-xs text-muted">
            Languages from your dev workspaces are added automatically
          </span>
        </CardHeader>
        <CardContent>
          <QueryState query={settings} rows={2}>
            {(s) => {
              const raw = s[SETTING];
              const initial = Array.isArray(raw) ? raw.filter((x): x is string => typeof x === "string") : [];
              return <KeywordEditor initial={initial} />;
            }}
          </QueryState>
        </CardContent>
      </Card>
      <h2 className="text-sm font-semibold">Top recommendations right now</h2>
      <FilteredItems
        query={preview}
        empty={<p className="text-sm text-muted">Sync sources to see recommendations.</p>}
      />
    </Page>
  );
}
