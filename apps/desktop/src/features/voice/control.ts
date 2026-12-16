import type { components } from "@jarvis/shared-types";
import { create } from "zustand";
import { api } from "../../lib/api-client";
import { eventSocket } from "../../lib/ws-client";

export type Config = Required<components["schemas"]["VoiceConfig"]>;
export type Profile = components["schemas"]["VoiceProfile"];
export type Status = {
  state: string;
  mic_active: boolean;
  continuous: boolean;
  session_id: string | null;
  error: string | null;
  config: Config;
};
export type Details = Status & {
  devices: { id: string; name: string; kind: "input" | "output" }[];
  models: Record<"whisper" | "wake" | "piper", string[]>;
};
export const useVoice = create<{ status?: Status; level: number; transcript: string; error: string }>()(
  () => ({ level: 0, transcript: "", error: "" }),
);
type Action = "ptt_start" | "ptt_end" | "stop" | "enable" | "mute" | "unmute" | "configure" | "barge_in";
let pending = Promise.resolve();
let holding = false;
export function control(action: Action, config?: Config) {
  // Serialize press/release so a fast tap can never leave a late start running.
  pending = pending
    .then(async () => {
      if (
        (action === "ptt_start" || action === "enable") &&
        (eventSocket.status !== "open" || document.hidden)
      )
        throw new Error("Voice requires a visible, connected window.");
      const status = await api<Status>("/voice/control", { method: "POST", json: { action, config } });
      useVoice.setState({ status, error: "", level: 0 });
    })
    .catch((e: unknown) => {
      if (["ptt_end", "stop", "mute"].includes(action)) eventSocket.send({ type: "voice.stop" });
      useVoice.setState({ error: e instanceof Error ? e.message : "Voice command failed." });
    });
  return pending;
}
export function press() {
  if (holding || useVoice.getState().status?.continuous) return;
  holding = true;
  void control("ptt_start");
}
export function release() {
  if (!holding) return;
  holding = false;
  void control("ptt_end");
}
