import { QueryClientProvider, useQuery } from "@tanstack/react-query";
import { useEffect, type ReactNode } from "react";
import { api } from "../lib/api-client";
import { keys, queryClient } from "../lib/query";
import { eventSocket } from "../lib/ws-client";
import { useLive } from "../stores/live";
import type { EmergencyStopStatus, IndexJob } from "@jarvis/shared-types";

/** Bridges WebSocket events into Zustand (streams/telemetry) and TanStack Query invalidation. */
function EventBridge() {
  const handle = useLive((s) => s.handle);
  const setWsStatus = useLive((s) => s.setWsStatus);
  const setEstop = useLive((s) => s.setEstop);

  useEffect(() => {
    const offStatus = eventSocket.onStatus((st) => {
      setWsStatus(st);
      if (st === "open")
        void api<EmergencyStopStatus>("/security/emergency-stop")
          .then(setEstop)
          .catch(() => undefined);
    });
    const off = eventSocket.subscribe((e) => {
      handle(e);
      const cid = (e.payload as { conversation_id?: string }).conversation_id;
      if (e.topic.startsWith("chat.stream.") && e.topic !== "chat.stream.delta" && cid) {
        void queryClient.invalidateQueries({ queryKey: keys.conversation(cid) });
        void queryClient.invalidateQueries({ queryKey: ["conversations"] });
      }
      if (e.topic.startsWith("chat.tool.") && cid) {
        void queryClient.invalidateQueries({ queryKey: keys.conversation(cid) });
      }
      if (e.topic.startsWith("approval.") || e.topic.startsWith("security.")) {
        void queryClient.invalidateQueries({ queryKey: ["approvals"] });
        void queryClient.invalidateQueries({ queryKey: keys.audit });
      }
      if (e.topic === "memory.updated") void queryClient.invalidateQueries({ queryKey: ["memories"] });
      if (e.topic.startsWith("knowledge.index.")) {
        const job = e.payload as unknown as IndexJob;
        if (job.id) queryClient.setQueryData(keys.knowledgeJob(job.id), job);
        if (e.topic === "knowledge.index.completed")
          void queryClient.invalidateQueries({ queryKey: keys.knowledgeDocs });
      }
      if (e.topic.startsWith("productivity.task.") || e.topic === "productivity.reminder.due")
        void queryClient.invalidateQueries({ queryKey: ["tasks"] });
      if (e.topic.startsWith("productivity.focus."))
        void queryClient.invalidateQueries({ queryKey: keys.focus });
      if (e.topic.startsWith("intel.")) void queryClient.invalidateQueries({ queryKey: ["intel"] });
      if (e.topic.startsWith("mcp.")) void queryClient.invalidateQueries({ queryKey: keys.mcpServers });
      if (e.topic === "system.alert.triggered") void queryClient.invalidateQueries({ queryKey: keys.alerts });
    });
    void eventSocket.connect();
    return () => {
      off();
      offStatus();
      eventSocket.disconnect();
    };
  }, [handle, setWsStatus, setEstop]);
  return null;
}

/**
 * Tauri only: the shell restarts a crashed backend on a new port with a new token
 * (or gives up after repeated failures). Reloading drops the cached session so the
 * UI re-resolves it over IPC and shows the shell error if the backend failed.
 */
function ShellBridge() {
  useEffect(() => {
    if (!("__TAURI_INTERNALS__" in window)) return;
    let disposed = false;
    const unlisteners: Array<() => void> = [];
    void import("@tauri-apps/api/event").then(async ({ listen }) => {
      for (const name of ["backend://restarted", "backend://failed"]) {
        const un = await listen(name, () => window.location.reload());
        if (disposed) un();
        else unlisteners.push(un);
      }
    });
    return () => {
      disposed = true;
      unlisteners.forEach((un) => un());
    };
  }, []);
  return null;
}

/** Applies the persisted theme to <html data-theme> (DOM sync only). */
function ThemeSync() {
  const settings = useQuery({
    queryKey: keys.settings,
    queryFn: () => api<Record<string, unknown>>("/settings"),
  });
  const theme = settings.data?.["ui.theme"] === "light" ? "light" : "dark";
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);
  return null;
}

export function Providers({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <ShellBridge />
      <EventBridge />
      <ThemeSync />
      {children}
    </QueryClientProvider>
  );
}
