import { useEffect } from "react";
import { Link } from "react-router";
import { eventSocket } from "../../lib/ws-client";
import { api } from "../../lib/api-client";
import { control, press, release, useVoice, type Status } from "./control";

export function Indicator() {
  const status = useVoice((s) => s.status);
  const session = status?.session_id;
  const active = Boolean(session || status?.mic_active);
  useEffect(() => {
    const sync = () => {
      const previous = useVoice.getState().status;
      void api<Status>("/voice/status")
        .then((status) => {
          if (previous === useVoice.getState().status) useVoice.setState({ status });
        })
        .catch(() => undefined);
    };
    const watch = eventSocket.onStatus((s) => {
      if (s === "open") sync();
    });
    if (eventSocket.status === "open") sync();
    const off = eventSocket.subscribe(({ topic, payload }) => {
      if (topic === "voice.state.changed")
        useVoice.setState({ status: payload as unknown as Status, level: 0 });
      if (topic === "voice.audio.level")
        useVoice.setState({ level: Math.max(0, Math.min(1, 1 + Number(payload.rms_db) / 60)) });
      if (topic.startsWith("voice.transcript.") && typeof payload.text === "string")
        useVoice.setState({ transcript: payload.text });
    });
    const down = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.code === "Space" && !e.isComposing) {
        e.preventDefault();
        if (!e.repeat) press();
      }
    };
    const up = (e: KeyboardEvent) => {
      if (e.code === "Space" || e.key === "Control") release();
    };
    const hide = () => {
      if (document.hidden) {
        release();
        if (useVoice.getState().status?.session_id) void control("stop");
      }
    };
    window.addEventListener("keydown", down);
    window.addEventListener("keyup", up);
    window.addEventListener("blur", release);
    document.addEventListener("visibilitychange", hide);
    return () => {
      watch();
      off();
      release();
      window.removeEventListener("keydown", down);
      window.removeEventListener("keyup", up);
      window.removeEventListener("blur", release);
      document.removeEventListener("visibilitychange", hide);
    };
  }, []);
  useEffect(() => {
    if ("__TAURI_INTERNALS__" in window)
      void import("@tauri-apps/api/core").then(({ invoke }) => invoke("microphone_indicator", { active }));
    if (!session) return;
    const beat = () => {
      if (!document.hidden) eventSocket.send({ type: "voice.indicator", session_id: session });
    };
    const first = requestAnimationFrame(beat);
    const timer = setInterval(beat, 1000);
    return () => {
      cancelAnimationFrame(first);
      clearInterval(timer);
    };
  }, [active, session]);
  return active ? (
    <button
      className="rounded-full border border-danger px-3 py-1 text-sm text-danger"
      onClick={() => void control("stop")}
    >
      ● Mic on · Stop
    </button>
  ) : (
    <Link className="text-xs text-muted" to="/voice">
      {status ? "Mic off" : "Voice offline"}
    </Link>
  );
}
