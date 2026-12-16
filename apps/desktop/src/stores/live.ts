import type { EmergencyStopStatus, EventFrame, SystemMetrics } from "@jarvis/shared-types";
import { create } from "zustand";
import type { WsStatus } from "../lib/ws-client";

export interface StreamState {
  messageId: string;
  text: string;
  tools: { tool: string; outcome?: string }[];
}

interface LiveState {
  wsStatus: WsStatus;
  metrics: SystemMetrics | null;
  metricsHistory: { t: number; cpu: number; ram: number }[];
  estop: EmergencyStopStatus | null;
  streams: Record<string, StreamState>;
  toasts: { id: string; title: string; body?: string; tone: "info" | "warn" | "danger" }[];
  setWsStatus: (s: WsStatus) => void;
  setEstop: (s: EmergencyStopStatus) => void;
  handle: (e: EventFrame) => void;
  dismissToast: (id: string) => void;
  pushToast: (t: { title: string; body?: string; tone: "info" | "warn" | "danger" }) => void;
}

const HISTORY = 90;
let toastSeq = 0;

export const useLive = create<LiveState>((set) => ({
  wsStatus: "closed",
  metrics: null,
  metricsHistory: [],
  estop: null,
  streams: {},
  toasts: [],
  setWsStatus: (wsStatus) => set({ wsStatus }),
  setEstop: (estop) => set({ estop }),
  dismissToast: (id) => set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) })),
  pushToast: (t) => set((s) => ({ toasts: [...s.toasts, { ...t, id: `local-${++toastSeq}` }] })),
  handle: (e) =>
    set((s) => {
      const p = e.payload as Record<string, unknown>;
      const cid = p.conversation_id as string | undefined;
      switch (e.topic) {
        case "system.metrics.updated": {
          const m = p as unknown as SystemMetrics;
          const hist = [...s.metricsHistory, { t: Date.now(), cpu: m.cpu_percent, ram: m.ram_percent }];
          return { metrics: m, metricsHistory: hist.slice(-HISTORY) };
        }
        case "chat.stream.started":
          return cid
            ? { streams: { ...s.streams, [cid]: { messageId: p.message_id as string, text: "", tools: [] } } }
            : {};
        case "chat.stream.delta": {
          const cur = cid ? s.streams[cid] : undefined;
          if (!cid || !cur) return {};
          return { streams: { ...s.streams, [cid]: { ...cur, text: cur.text + (p.delta as string) } } };
        }
        case "chat.tool.started": {
          const cur = cid ? s.streams[cid] : undefined;
          if (!cid || !cur) return {};
          return {
            streams: { ...s.streams, [cid]: { ...cur, tools: [...cur.tools, { tool: p.tool as string }] } },
          };
        }
        case "chat.tool.finished": {
          const cur = cid ? s.streams[cid] : undefined;
          if (!cid || !cur) return {};
          const tools = cur.tools.map((t, i) =>
            i === cur.tools.length - 1 && t.tool === p.tool ? { ...t, outcome: p.outcome as string } : t,
          );
          return { streams: { ...s.streams, [cid]: { ...cur, tools } } };
        }
        case "chat.stream.completed":
        case "chat.stream.cancelled":
        case "chat.stream.error": {
          if (!cid) return {};
          const { [cid]: _done, ...rest } = s.streams;
          void _done;
          const err = p.error as { message?: string } | undefined;
          const toasts = err
            ? [
                ...s.toasts,
                { id: e.id, title: "Generation failed", body: err.message, tone: "danger" as const },
              ]
            : s.toasts;
          return { streams: rest, toasts };
        }
        case "approval.requested":
          return {
            toasts: [
              ...s.toasts,
              {
                id: e.id,
                title: "Approval required",
                body: p.action_summary as string,
                tone: "warn" as const,
              },
            ],
          };
        case "system.alert.triggered":
          return {
            toasts: [
              ...s.toasts,
              {
                id: e.id,
                title: `System ${p.severity as string}`,
                body: p.message as string,
                tone: p.severity === "critical" ? ("danger" as const) : ("warn" as const),
              },
            ],
          };
        case "productivity.reminder.due":
          return {
            toasts: [
              ...s.toasts,
              { id: e.id, title: "Reminder", body: p.title as string, tone: "info" as const },
            ],
          };
        case "intel.cve.critical":
          return {
            toasts: [
              ...s.toasts,
              { id: e.id, title: "Critical CVE published", body: p.title as string, tone: "danger" as const },
            ],
          };
        case "productivity.focus.ended":
          return p.completed
            ? {
                toasts: [
                  ...s.toasts,
                  {
                    id: e.id,
                    title: "Focus session complete",
                    body: p.label as string,
                    tone: "info" as const,
                  },
                ],
              }
            : {};
        case "security.emergency_stop":
        case "security.emergency_stop.cleared":
          return { estop: p as unknown as EmergencyStopStatus, streams: {} };
        default:
          return {};
      }
    }),
}));
