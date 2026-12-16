import { zodResolver } from "@hookform/resolvers/zod";
import { Button, Card, CardContent, Input } from "@jarvis/ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { NavLink, useParams } from "react-router";
import { z } from "zod";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { api } from "../../lib/api-client";
import { control, press, release, useVoice, type Config, type Details, type Profile } from "./control";
import { useLive } from "../../stores/live";

const tabs = {
  "": "Studio",
  "wake-word": "Wake word",
  profiles: "Voices",
  devices: "Devices",
  privacy: "Privacy",
  languages: "Languages",
};
const field = "rounded-lg border border-line bg-canvas p-2";
const profile = z.object({
  id: z.string().optional(),
  name: z.string().trim().min(1).max(80),
  voice_model_id: z.string().min(1),
  language_code: z.enum(["en", "hi", "hinglish"]),
  speech_speed: z.number().min(0.75).max(2),
  is_default: z.boolean(),
});
function Profiles({ voices }: { voices: string[] }) {
  const list = useQuery({
    queryKey: ["voice-profiles"],
    queryFn: () => api<{ profiles: Profile[] }>("/voice/profiles"),
  });
  const form = useForm<z.infer<typeof profile>>({
    resolver: zodResolver(profile),
    defaultValues: { speech_speed: 1, language_code: "en", is_default: false },
  });
  const save = useMutation({
    mutationFn: (json: Profile) => api("/voice/profiles", { method: "POST", json }),
    onSuccess: () => {
      void list.refetch();
      form.reset();
    },
  });
  return (
    <>
      <QueryState query={list}>
        {(d) => (
          <div className="flex flex-wrap gap-2">
            {d.profiles.map((p) => (
              <Button key={p.id} onClick={() => form.reset(p)}>
                {p.name} · {p.language_code} · {p.speech_speed}× {p.is_default ? "★" : ""}
              </Button>
            ))}
          </div>
        )}
      </QueryState>
      {voices.length ? (
        <form className="grid gap-4" onSubmit={form.handleSubmit((v) => save.mutate(v))}>
          <label>
            Profile name
            <Input required maxLength={80} {...form.register("name")} />
          </label>
          <label>
            Local Piper voice{" "}
            <select className={field} {...form.register("voice_model_id")}>
              {voices.map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <label>
            Language{" "}
            <select className={field} {...form.register("language_code")}>
              <option value="en">English</option>
              <option value="hi">Hindi</option>
              <option value="hinglish">Hinglish</option>
            </select>
          </label>
          <label>
            Playback speed{" "}
            <input
              className={field}
              type="number"
              step=".05"
              min=".75"
              max="2"
              {...form.register("speech_speed", { valueAsNumber: true })}
            />{" "}
            ×
          </label>
          <label>
            <input type="checkbox" {...form.register("is_default")} /> Default for this language
          </label>
          <Button type="submit" disabled={save.isPending}>
            Save profile
          </Button>
          {save.error ? <p role="alert">{save.error.message}</p> : null}
        </form>
      ) : (
        <p>No Piper voices installed. Add a local ONNX voice and its matching configuration.</p>
      )}
    </>
  );
}
export function Studio() {
  const { status, transcript, level } = useVoice();
  const connected = useLive((s) => s.wsStatus === "open");
  return (
    <div className="grid justify-items-center gap-5">
      <div
        className="grid size-40 place-items-center rounded-full border-2 border-cyan bg-cyan/5 font-mono text-cyan"
        style={{ boxShadow: "0 0 " + (10 + level * 54) + "px #22d3ee55" }}
      >
        {status?.state ?? "offline"}
      </div>
      <meter aria-label="Microphone level" value={level} className="w-52" />
      <div className="flex flex-wrap gap-2">
        <Button
          variant="primary"
          disabled={!connected || status?.continuous || status?.state === "muted"}
          onPointerDown={(e) => {
            if (e.button === 0) {
              e.currentTarget.setPointerCapture(e.pointerId);
              press();
            }
          }}
          onLostPointerCapture={release}
          onPointerUp={release}
          onPointerCancel={release}
          onKeyDown={(e) => {
            if (e.key === " " || e.key === "Enter") press();
          }}
          onKeyUp={release}
          onBlur={release}
        >
          Hold to talk · Ctrl+Space
        </Button>
        <Button onClick={() => void control(status?.state === "muted" ? "unmute" : "mute")}>
          {status?.state === "muted" ? "Unmute" : "Mute"}
        </Button>
        {status?.state === "speaking" || status?.state === "thinking" ? (
          <Button onClick={() => void control("barge_in")}>Interrupt</Button>
        ) : null}
        {"__TAURI_INTERNALS__" in window ? (
          <Button
            onClick={() => void import("@tauri-apps/api/core").then(({ invoke }) => invoke("show_orb"))}
          >
            Show orb
          </Button>
        ) : null}
      </div>
      <p aria-live="polite" className="max-w-xl break-words text-muted">
        {transcript || "Your local transcript will appear here."}
      </p>
    </div>
  );
}
function ConfigPanel({ d, tab }: { d: Details; tab: string }) {
  const status = useVoice((s) => s.status) ?? d;
  const cfg = status.config;
  const change = (patch: Partial<Config>) => void control("configure", { ...cfg, ...patch });
  switch (tab) {
    case "profiles":
      return <Profiles voices={d.models.piper} />;
    case "privacy":
      return (
        <>
          <p>
            Continuous listening keeps your microphone open for the wake word while this window is visible.
            Audio stays on this device. Closing or hiding the window ends capture.
          </p>
          <Button
            variant={status.continuous ? "danger" : "primary"}
            onClick={() => void control(status.continuous ? "stop" : "enable")}
          >
            {status.continuous ? "Stop listening" : "Enable for this session"}
          </Button>
        </>
      );
    case "devices":
      return (
        <>
          {(["input", "output"] as const).map((kind) => (
            <label key={kind}>
              Audio {kind}{" "}
              <select
                className={field}
                value={cfg[kind] ?? ""}
                onChange={(e) => change({ [kind]: e.target.value || null })}
              >
                <option value="">System default</option>
                {d.devices
                  .filter((x) => x.kind === kind)
                  .map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.name}
                    </option>
                  ))}
              </select>
            </label>
          ))}
          <label>
            <input
              type="checkbox"
              checked={cfg.noise_suppression}
              onChange={(e) => change({ noise_suppression: e.target.checked })}
            />{" "}
            Reduce background noise
          </label>
        </>
      );
    case "wake-word":
      return (
        <>
          <label>
            Wake model{" "}
            <select
              className={field}
              value={cfg.wake_model}
              onChange={(e) => change({ wake_model: e.target.value })}
            >
              {[...new Set([cfg.wake_model, ...d.models.wake])].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <label>
            Detection threshold · {cfg.threshold}{" "}
            <input
              type="range"
              min=".3"
              max=".8"
              step=".05"
              key={cfg.threshold}
              defaultValue={cfg.threshold}
              onBlur={(e) => change({ threshold: e.target.valueAsNumber })}
              onPointerUp={(e) => {
                e.currentTarget.blur();
              }}
            />
          </label>
          <p>Higher thresholds reduce false activations.</p>
        </>
      );
    case "languages":
      return (
        <>
          <label>
            Transcription{" "}
            <select
              className={field}
              value={cfg.language}
              onChange={(e) => change({ language: e.target.value as Config["language"] })}
            >
              {["auto", "en", "hi", "hinglish"].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </label>
          <label>
            Whisper model{" "}
            <select
              className={field}
              value={cfg.whisper_model}
              onChange={(e) => change({ whisper_model: e.target.value })}
            >
              {[...new Set([cfg.whisper_model, ...d.models.whisper])].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
        </>
      );
    default:
      return <Studio />;
  }
}
export default function VoicePage() {
  const { tab = "" } = useParams();
  const d = useQuery({
    queryKey: ["voice-status"],
    queryFn: () => api<Details>("/voice/status"),
    refetchInterval: 15000,
  });
  const error = useVoice((s) => s.error || s.status?.error);
  return (
    <Page
      title="Voice studio"
      subtitle="On-device speech · PipeWire"
      actions={<Button onClick={() => void d.refetch()}>Refresh devices</Button>}
    >
      <nav className="flex flex-wrap gap-5">
        {Object.entries(tabs).map(([key, label]) => (
          <NavLink
            end
            key={key}
            to={key ? "/voice/" + key : "/voice"}
            className={({ isActive }) => (isActive ? "text-cyan" : "text-muted")}
          >
            {label}
          </NavLink>
        ))}
      </nav>
      <Card>
        <CardContent className="grid gap-5 p-6">
          <QueryState query={d}>
            {(data) => (
              <>
                {!data.models.whisper.includes(data.config.whisper_model) ? (
                  <p className="text-sm text-warn">
                    Whisper {data.config.whisper_model} is unavailable. Install it locally or select an
                    installed model in Languages.
                  </p>
                ) : null}
                <ConfigPanel d={data} tab={tab} />
              </>
            )}
          </QueryState>
          {error ? (
            <p role="alert" className="text-danger">
              {error}
            </p>
          ) : null}
        </CardContent>
      </Card>
    </Page>
  );
}
