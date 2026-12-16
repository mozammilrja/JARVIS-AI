import { Button, Card, CardContent, CardHeader, CardTitle, Input } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { ModelInfo, ModelRecommendation } from "@jarvis/shared-types";
import { useState } from "react";
import { api, ApiRequestError } from "../../lib/api-client";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";

type Settings = Record<string, unknown>;

export default function SettingsPage() {
  const qc = useQueryClient();
  const settings = useQuery({ queryKey: keys.settings, queryFn: () => api<Settings>("/settings") });
  const models = useQuery({
    queryKey: keys.models,
    queryFn: () => api<{ models: ModelInfo[]; recommendation: ModelRecommendation }>("/ai/models"),
  });
  const [msg, setMsg] = useState<string | null>(null);

  const save = useMutation({
    mutationFn: (values: Settings) => api<Settings>("/settings", { method: "PATCH", json: { values } }),
    onSuccess: (d) => {
      qc.setQueryData(keys.settings, d);
      void qc.invalidateQueries({ queryKey: keys.models });
      setMsg("Saved.");
    },
    onError: (e) => setMsg(e instanceof ApiRequestError ? e.message : String(e)),
  });

  return (
    <Page title="Settings" subtitle="SCR-082 · general, theme and AI model preferences">
      <QueryState query={settings}>
        {(s) => (
          <>
            <Card>
              <CardHeader>
                <CardTitle>Appearance</CardTitle>
              </CardHeader>
              <CardContent className="flex gap-2">
                {["dark", "light"].map((t) => (
                  <Button
                    key={t}
                    variant={(s["ui.theme"] ?? "dark") === t ? "primary" : "secondary"}
                    onClick={() => save.mutate({ "ui.theme": t })}
                  >
                    {t === "dark" ? "Dark" : "Light"}
                  </Button>
                ))}
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Local AI model</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col gap-4">
                <QueryState query={models}>
                  {(m) => (
                    <div className="flex flex-col gap-2">
                      <label className="text-sm" htmlFor="model">
                        Default chat model
                      </label>
                      <select
                        id="model"
                        className="h-9 rounded-lg border border-line bg-canvas px-2 text-sm"
                        value={String(s["ai.default_chat_model"] ?? "")}
                        onChange={(e) => save.mutate({ "ai.default_chat_model": e.target.value || null })}
                      >
                        <option value="">
                          Automatic (recommended: {m.recommendation.chat_model ?? "none installed"})
                        </option>
                        {m.models
                          .filter((x) => !x.capabilities.includes("embedding"))
                          .map((x) => (
                            <option key={x.name} value={x.name}>
                              {x.name} · {x.parameter_size}
                            </option>
                          ))}
                      </select>
                      <p className="text-xs text-muted">
                        Budget {m.recommendation.budget_mb} MB from{" "}
                        {m.recommendation.vram_mb ? `${m.recommendation.vram_mb} MB VRAM` : "available RAM"}.
                      </p>
                    </div>
                  )}
                </QueryState>
                <ModelPrefsForm
                  initialKeepAlive={String(s["ai.keep_alive"] ?? "5m")}
                  initialVram={s["hardware.vram_mb"] != null ? String(s["hardware.vram_mb"]) : ""}
                  pending={save.isPending}
                  msg={msg}
                  onError={setMsg}
                  onSave={(values) => save.mutate(values)}
                />
              </CardContent>
            </Card>
          </>
        )}
      </QueryState>
    </Page>
  );
}

interface PrefsProps {
  initialKeepAlive: string;
  initialVram: string;
  pending: boolean;
  msg: string | null;
  onError: (m: string) => void;
  onSave: (values: Settings) => void;
}

function ModelPrefsForm({ initialKeepAlive, initialVram, pending, msg, onError, onSave }: PrefsProps) {
  const [keepAlive, setKeepAlive] = useState(initialKeepAlive);
  const [vram, setVram] = useState(initialVram);
  return (
    <form
      className="grid grid-cols-2 gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        const v = vram.trim() ? Number.parseInt(vram, 10) : null;
        if (v !== null && (!Number.isFinite(v) || v < 0 || v > 262144)) {
          onError("VRAM must be a number of MB.");
          return;
        }
        if (!/^\d+[smh]$|^-1$|^0$/.test(keepAlive)) {
          onError("Keep-alive must look like 30s, 5m, 1h, 0 or -1.");
          return;
        }
        onSave({ "ai.keep_alive": keepAlive, "hardware.vram_mb": v });
      }}
    >
      <label className="flex flex-col gap-1 text-sm">
        Unload model after idle
        <Input value={keepAlive} onChange={(e) => setKeepAlive(e.target.value)} aria-describedby="ka-help" />
        <span id="ka-help" className="text-xs text-muted">
          Frees VRAM/RAM when idle (PERF-008).
        </span>
      </label>
      <label className="flex flex-col gap-1 text-sm">
        GPU VRAM (MB)
        <Input
          value={vram}
          onChange={(e) => setVram(e.target.value)}
          inputMode="numeric"
          placeholder="e.g. 4096"
        />
        <span className="text-xs text-muted">Used for hardware-aware model choice.</span>
      </label>
      <div className="col-span-2 flex items-center gap-3">
        <Button type="submit" variant="primary" disabled={pending}>
          Save
        </Button>
        {msg ? (
          <span className="text-xs text-muted" role="status">
            {msg}
          </span>
        ) : null}
      </div>
    </form>
  );
}
