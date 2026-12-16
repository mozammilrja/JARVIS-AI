import { useEffect, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import { listen } from "@tauri-apps/api/event";
export function Orb() {
  const [active, set] = useState<boolean>();
  useEffect(() => {
    document.documentElement.style.background = "transparent";
    document.body.style.background = "transparent";
    const off = listen<boolean>("shell://mic", (e) => set(e.payload));
    void off.then(() => invoke<boolean>("mic_active")).then(set);
    return () => {
      void off.then((fn) => fn());
    };
  }, []);
  return (
    <div
      data-tauri-drag-region
      className="grid size-full place-items-center rounded-full border-2 border-cyan bg-surface"
    >
      <button
        aria-label="Return to JARVIS"
        onClick={() => void invoke("show_orb")}
        className={active ? "text-danger" : "text-cyan"}
      >
        {active === undefined ? "…" : active ? "● Mic on" : "Mic off"}
      </button>
    </div>
  );
}
