import { Button, Card, CardContent } from "@jarvis/ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { api } from "../../lib/api-client";
import { keys, queryClient } from "../../lib/query";
import { FolderRoots } from "../security/SandboxPage";
import { Studio } from "../voice/VoicePage";
import { useVoice } from "../voice/control";

const steps = ["welcome", "hardware", "permissions", "ai", "voice", "privacy"];
const titles = [
  "Welcome to JARVIS",
  "System readiness",
  "Desktop permissions",
  "Local AI",
  "Try your microphone",
  "Choose your folders",
];
function Probe({ step }: { step: string }) {
  const metrics = useQuery({
    queryKey: keys.metrics(0),
    queryFn: () => api<{ current: { cpu_count: number; ram_total_mb: number } }>("/system/metrics"),
    enabled: step === "hardware",
  });
  const platform = useQuery({
    queryKey: ["platform"],
    queryFn: () =>
      api<{ session_type: string; capabilities: Record<string, boolean> }>("/desktop/capabilities"),
    enabled: step === "permissions",
  });
  const keyring = useMutation({
    mutationFn: async () => (await import("@tauri-apps/api/core")).invoke<boolean>("keyring_probe"),
  });
  const models = useQuery({
    queryKey: keys.models,
    queryFn: () =>
      api<{ models: { name: string; capabilities: string[] }[]; recommendation: { chat_model?: string } }>(
        "/ai/models",
      ),
    enabled: step === "ai",
  });
  const save = useMutation({
    mutationFn: (name: string) =>
      api("/settings", { method: "PATCH", json: { values: { "ai.default_chat_model": name || null } } }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: keys.settings });
    },
  });
  const voiceError = useVoice((s) => s.error || s.status?.error);
  switch (step) {
    case "hardware":
      return (
        <>
          <QueryState query={metrics}>
            {(m) => (
              <p>
                {m.current.cpu_count} logical CPUs · {(m.current.ram_total_mb / 1024).toFixed(1)} GiB memory
              </p>
            )}
          </QueryState>
          {"__TAURI_INTERNALS__" in window ? (
            <>
              <Button disabled={keyring.isPending} onClick={() => keyring.mutate()}>
                Test OS keyring
              </Button>
              {keyring.isSuccess || keyring.isError ? (
                <p role="status">
                  {keyring.data
                    ? "Disposable credential saved, read and removed."
                    : "Keyring unavailable. Local features still work."}
                </p>
              ) : null}
            </>
          ) : null}
        </>
      );
    case "permissions":
      return (
        <QueryState query={platform}>
          {(p) => (
            <>
              <p>
                {p.session_type} · Desktop portal client{" "}
                {p.capabilities["portal.dbus"] ? "available" : "unavailable"}
              </p>
              <p>
                Desktop permissions are requested when needed. You can review approved applications and
                folders under Security.
              </p>
            </>
          )}
        </QueryState>
      );
    case "ai":
      return (
        <QueryState query={models}>
          {(m) => (
            <>
              <p>Choose an installed Ollama model. You can finish setup while offline.</p>
              <Button onClick={() => save.mutate("")}>
                Automatic · {m.recommendation.chat_model || "none installed"}
              </Button>
              {m.models
                .filter((x) => !x.capabilities.includes("embedding"))
                .map((x) => (
                  <Button key={x.name} onClick={() => save.mutate(x.name)}>
                    {x.name}
                  </Button>
                ))}
              <p role="status">{save.error?.message ?? (save.isSuccess ? "Preference saved." : "")}</p>
            </>
          )}
        </QueryState>
      );
    case "voice":
      return (
        <>
          <p>
            Optional. Use a short phrase to check transcription. Continuous listening requires separate
            consent in Voice studio.
          </p>
          <Studio />
          {voiceError ? <p role="alert">{voiceError}</p> : null}
        </>
      );
    case "privacy":
      return (
        <>
          <p>Approve only the folders you want file tools to access. You can leave this empty.</p>
          <FolderRoots />
        </>
      );
    default:
      return (
        <p>
          JARVIS runs locally. Choose what it can access, check this computer and try the controls. Emergency
          Stop is always available with Ctrl+Shift+Escape in this window.
        </p>
      );
  }
}
export default function Setup() {
  const { step = "welcome" } = useParams();
  const n = Math.max(0, steps.indexOf(step));
  const navigate = useNavigate();
  const finish = useMutation({
    mutationFn: () =>
      api("/settings", { method: "PATCH", json: { values: { "ui.onboarding_complete": true } } }),
    onSuccess: (d) => {
      queryClient.setQueryData(keys.settings, d);
      void navigate("/", { replace: true });
    },
  });
  return (
    <Page title={titles[n] ?? "Setup"} subtitle={"Setup · " + (n + 1) + " of 6"}>
      <progress max={6} value={n + 1} className="w-full accent-cyan" />
      <Card>
        <CardContent className="grid gap-5 p-6">
          <Probe step={step} />
        </CardContent>
      </Card>
      <div className="flex gap-3">
        {n > 0 ? <Button onClick={() => void navigate("/onboarding/" + steps[n - 1])}>Back</Button> : null}
        {n < 5 ? (
          <Button variant="primary" onClick={() => void navigate("/onboarding/" + steps[n + 1])}>
            Continue
          </Button>
        ) : null}
        <Button disabled={finish.isPending} onClick={() => finish.mutate()}>
          {n === 5 ? "Finish setup" : "Skip remaining steps"}
        </Button>
      </div>
      {finish.error ? <p role="alert">{finish.error.message}</p> : null}
    </Page>
  );
}
