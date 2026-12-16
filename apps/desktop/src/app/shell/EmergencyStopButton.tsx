import { control } from "../../features/voice/control";
import { Button } from "@jarvis/ui";
import type { EmergencyStopStatus } from "@jarvis/shared-types";
import { OctagonX } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api } from "../../lib/api-client";
import { eventSocket } from "../../lib/ws-client";
import { useLive } from "../../stores/live";

/** Non-dismissible Emergency Stop (UI-011, SEC-010). Uses WS for lowest latency, REST as fallback. */
export function EmergencyStopButton() {
  const estop = useLive((s) => s.estop);
  const setEstop = useLive((s) => s.setEstop);
  const [busy, setBusy] = useState(false);

  const engage=useCallback(async () => {
    setBusy(true);
    try {
      if (!eventSocket.send({ type: "security.emergency_stop" })) {
        setEstop(
          await api<EmergencyStopStatus>("/security/emergency-stop", {
            method: "POST",
            json: { action: "engage" },
          }),
        );
      }
    } finally {
      setBusy(false);
    }
  }, [setEstop]);

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.shiftKey && e.key === "Escape" && !e.repeat) {
        e.preventDefault();
        void engage();
      }
    };
    window.addEventListener("keydown", down);
    const off =
      "__TAURI_INTERNALS__" in window
        ? import("@tauri-apps/api/event").then(({ listen }) =>
            Promise.all([
              listen("shell://stop", () => void engage()),
              listen("shell://mute", () => void control("mute")),
            ]),
          )
        : undefined;
    return () => {
      window.removeEventListener("keydown", down);
      void off?.then((list) => list.forEach((fn) => fn()));
    };
  }, [engage]);

  if (estop?.engaged) {
    return (
      <span className="inline-flex h-9 items-center gap-2 rounded-lg border border-danger/50 bg-danger/15 px-3 text-sm font-semibold text-danger">
        <OctagonX className="size-4" /> STOPPED
      </span>
    );
  }
  return (
    <Button
      variant="danger"
      onClick={() => void engage()}
      disabled={busy}
      aria-keyshortcuts="Control+Shift+Escape"
    >
      <OctagonX /> Emergency Stop
    </Button>
  );
}
