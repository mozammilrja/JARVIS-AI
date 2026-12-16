import { Button, Card, CardContent, Input } from "@jarvis/ui";
import type { DesktopApp, ModelInfo } from "@jarvis/shared-types";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { NavLink, useParams } from "react-router";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { api } from "../../lib/api-client";
import { keys } from "../../lib/query";

const tabs = {
  "": "Analysis",
  ocr: "Text",
  debugger: "Errors",
  compare: "Compare",
  history: "History",
  privacy: "Exclusions",
};
type Result = { id: string | null; preview: string; text: string; errors: string[]; summary: string };
type Saved = {
  id: string;
  preview: string | null;
  ocr_text: string;
  analysis_summary: string;
  expires_at: string;
};
const uri = (data: string) => "data:image/jpeg;base64," + data;
function History() {
  const history = useQuery({
    queryKey: ["vision-history"],
    queryFn: () => api<{ captures: Saved[] }>("/vision/captures"),
    staleTime: 0,
    gcTime: 0,
  });
  const remove = useMutation({
    mutationFn: (id: string) => api("/vision/captures" + (id ? "/" + id : ""), { method: "DELETE" }),
    onSuccess: () => history.refetch(),
  });
  return (
    <QueryState query={history}>
      {({ captures }) =>
        captures.length ? (
          <>
            <Button
              variant="danger"
              onClick={() => {
                if (window.confirm("Delete all saved images and analysis?")) remove.mutate("");
              }}
            >
              Clear history
            </Button>
            {captures.map((c) => (
              <div key={c.id} className="flex gap-4 rounded-lg border border-line p-3">
                {c.preview ? (
                  <img className="w-40 object-contain" src={uri(c.preview)} alt="Saved screen" />
                ) : null}
                <div className="min-w-0 flex-1">
                  <p className="text-xs text-muted">Expires {new Date(c.expires_at).toLocaleString()}</p>
                  <p>{c.analysis_summary}</p>
                  <pre className="max-h-52 overflow-auto whitespace-pre-wrap">{c.ocr_text}</pre>
                </div>
                <Button onClick={() => remove.mutate(c.id)}>Delete</Button>
              </div>
            ))}
            {remove.error ? <p role="alert">{remove.error.message}</p> : null}
          </>
        ) : (
          <p>Nothing saved. Retention is off by default.</p>
        )
      }
    </QueryState>
  );
}
function Privacy() {
  const [search, setSearch] = useState("");
  const apps = useQuery({ queryKey: keys.apps, queryFn: () => api<{ apps: DesktopApp[] }>("/desktop/apps") });
  const update = useMutation({
    mutationFn: (app: DesktopApp) =>
      api("/desktop/apps/" + encodeURIComponent(app.desktop_id), {
        method: "PATCH",
        json: { is_vision_excluded: !app.vision_excluded },
      }),
    onSuccess: () => apps.refetch(),
  });
  return (
    <>
      <p>
        Live capture is blocked because the selected window cannot be verified. Uploaded images are checked
        for sensitive text and excluded app names before inference. Review the image yourself before
        submitting it.
      </p>
      <Input
        aria-label="Filter apps"
        placeholder="Find an application"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />
      {update.error ? <p role="alert">{update.error.message}</p> : null}
      <QueryState query={apps}>
        {(d) => (
          <div className="grid max-h-96 gap-2 overflow-auto">
            {d.apps
              .filter((a) => a.name.toLowerCase().includes(search.toLowerCase()))
              .map((a) => (
                <label key={a.desktop_id}>
                  <input
                    type="checkbox"
                    disabled={update.isPending}
                    checked={a.vision_excluded}
                    onChange={() => update.mutate(a)}
                  />{" "}
                  Exclude {a.name}
                </label>
              ))}
          </div>
        )}
      </QueryState>
    </>
  );
}
async function encode(file: File) {
  if (file.size > 1400000) throw new Error("Choose a PNG or JPEG under 1.4 MB.");
  return new Promise<string>((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error("Cannot read this file."));
    reader.onload = () => resolve(String(reader.result).split(",")[1] ?? "");
    reader.readAsDataURL(file);
  });
}
function Workbench({ tab }: { tab: string }) {
  const [model, setModel] = useState("");
  const [days, setDays] = useState(0);
  const [point, setPoint] = useState<{ x: number; y: number } | null>(null);
  const [note, setNote] = useState("");
  const models = useQuery({
    queryKey: keys.models,
    queryFn: () => api<{ models: ModelInfo[] }>("/ai/models"),
    enabled: !tab,
    retry: false,
  });
  const analyze = useMutation({
    gcTime: 0,
    mutationFn: async (files: File[]) => {
      const results: Result[] = [];
      for (const file of files)
        results.push(
          await api<Result>("/vision/capture", {
            method: "POST",
            json: { capture_mode: "upload", image: await encode(file), retain_days: days, model },
          }),
        );
      return results;
    },
  });
  return (
    <>
      <form
        className="flex flex-wrap items-end gap-4"
        onSubmit={(e) => {
          e.preventDefault();
          const files = Array.from(new FormData(e.currentTarget).values()).filter(
            (v): v is File => v instanceof File,
          );
          setPoint(null);
          setNote("");
          analyze.mutate(files);
        }}
      >
        <label className="grid gap-2 text-sm">
          {tab === "compare" ? "Reference" : "PNG or JPEG · up to 1.4 MB"}
          <Input name="primary" type="file" accept="image/png,image/jpeg" required />
        </label>
        {tab === "compare" ? (
          <label className="grid gap-2 text-sm">
            Current design
            <Input name="secondary" type="file" accept="image/png,image/jpeg" required />
          </label>
        ) : null}
        {!tab ? (
          <label>
            Analysis{" "}
            <select
              className="rounded border border-line bg-canvas p-2"
              value={model}
              onChange={(e) => setModel(e.target.value)}
            >
              <option value="">Local text only</option>
              {models.data?.models
                .filter((m) => m.is_local && m.capabilities.includes("vision"))
                .map((m) => (
                  <option key={m.name}>{m.name}</option>
                ))}
            </select>
          </label>
        ) : null}
        <label>
          History{" "}
          <select
            className="rounded border border-line bg-canvas p-2"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
          >
            <option value={0}>Off</option>
            {[1, 7, 30].map((n) => (
              <option key={n} value={n}>
                {n} days
              </option>
            ))}
          </select>
        </label>
        <Button variant="primary" type="submit" disabled={analyze.isPending}>
          {analyze.isPending ? "Reading…" : "Analyze locally"}
        </Button>
      </form>
      <p className="text-sm text-muted">
        Tesseract runs on this computer. Live screen capture is unavailable. Only choose images you want
        analyzed.
      </p>
      {analyze.error ? <p role="alert">{analyze.error.message}</p> : null}
      {analyze.data ? (
        <>
          <div className={tab === "compare" ? "grid grid-cols-2 gap-3" : "grid gap-4"}>
            {analyze.data.map((r, i) => (
              <section key={i} className="min-w-0">
                <button
                  className="relative block w-full"
                  aria-label="Place a temporary marker"
                  onClick={(e) => {
                    if (i) return;
                    const b = e.currentTarget.getBoundingClientRect();
                    setPoint(
                      e.detail
                        ? { x: ((e.clientX - b.x) / b.width) * 100, y: ((e.clientY - b.y) / b.height) * 100 }
                        : { x: 50, y: 50 },
                    );
                  }}
                >
                  <img
                    src={uri(r.preview)}
                    alt={i ? "Current design" : "Analyzed image"}
                    className="w-full rounded-lg"
                  />
                  {!i && point ? (
                    <span
                      className="absolute rounded border-2 border-cyan bg-canvas/90 px-2"
                      style={{ top: point.y + "%", left: point.x + "%" }}
                    >
                      {note || "●"}
                    </span>
                  ) : null}
                </button>
                <p className="my-2">{r.summary}</p>
                <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded bg-canvas p-4">
                  {tab === "debugger"
                    ? r.errors.join("\n") || "No error lines recognized."
                    : r.text || "No text recognized."}
                </pre>
              </section>
            ))}
          </div>
          <label>
            Click the first image to place a temporary annotation
            <Input
              maxLength={72}
              placeholder="Callout"
              value={note}
              onChange={(e) => setNote(e.target.value)}
            />
          </label>
          <Button
            onClick={() => {
              analyze.reset();
              setPoint(null);
              setNote("");
            }}
          >
            Clear results
          </Button>
        </>
      ) : null}
    </>
  );
}
export default function VisionPage() {
  const { tab = "" } = useParams();
  return (
    <Page title="Vision" subtitle="Local image analysis">
      <nav className="flex gap-5">
        {Object.entries(tabs).map(([k, v]) => (
          <NavLink
            key={k}
            end
            to={k ? "/vision/" + k : "/vision"}
            className={({ isActive }) => (isActive ? "text-cyan" : "text-muted")}
          >
            {v}
          </NavLink>
        ))}
      </nav>
      <Card>
        <CardContent className="grid gap-5 p-5">
          {tab === "privacy" ? (
            <Privacy />
          ) : tab === "history" ? (
            <History />
          ) : (
            <Workbench key={tab} tab={tab} />
          )}
        </CardContent>
      </Card>
    </Page>
  );
}
