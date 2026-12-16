import type { ClientFrame, EventFrame, ServerFrame } from "@jarvis/shared-types";
import { getSession } from "./session";

type Listener = (event: EventFrame) => void;
export type WsStatus = "connecting" | "open" | "closed";

const TOPICS = [
  "chat.*",
  "approval.*",
  "system.*",
  "security.*",
  "tool.*",
  "voice.*",
  "memory.*",
  "knowledge.*",
  "productivity.*",
  "mcp.*",
  "intel.*",
  "workflow.*",
  "plugin.*",
];

/** Reconnecting multiplexed event socket (WEBSOCKET-SPECIFICATION.md §3: 250 ms → 5 s backoff). */
class EventSocket {
  private ws: WebSocket | null = null;
  private listeners = new Set<Listener>();
  private statusListeners = new Set<(s: WsStatus) => void>();
  private backoff = 250;
  private stopped = false;
  private generation = 0;
  status: WsStatus = "closed";

  async connect(): Promise<void> {
    this.stopped = false;
    const generation = ++this.generation;
    this.setStatus("connecting");
    let session;
    try {
      session = await getSession();
    } catch {
      this.setStatus("closed");
      return;
    }
    if (generation !== this.generation) return;
    const ws = new WebSocket(`${session.wsUrl}/ws/v1/events`);
    this.ws = ws;
    ws.onopen = () => {
      this.send({ type: "auth", token: session.token, client_window: "main" });
    };
    ws.onmessage = (msg: MessageEvent<string>) => {
      const frame = JSON.parse(msg.data) as ServerFrame;
      if (frame.type === "auth.ok") {
        this.backoff = 250;
        this.setStatus("open");
        this.send({ type: "subscribe", topics: TOPICS });
      } else if (frame.type === "ping") {
        this.send({ type: "pong" });
      } else if (frame.type === "event") {
        this.listeners.forEach((l) => l(frame));
      }
    };
    ws.onclose = () => {
      if (generation !== this.generation) return;
      this.ws = null;
      this.setStatus("closed");
      if (!this.stopped) {
        setTimeout(() => {
          if (generation === this.generation) void this.connect();
        }, this.backoff);
        this.backoff = Math.min(this.backoff * 2, 5000);
      }
    };
  }

  disconnect(): void {
    this.stopped = true;
    this.generation++;
    this.setStatus("closed");
    this.ws?.close();
  }

  send(frame: ClientFrame): boolean {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(frame));
      return true;
    }
    return false;
  }

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  onStatus(listener: (s: WsStatus) => void): () => void {
    this.statusListeners.add(listener);
    return () => this.statusListeners.delete(listener);
  }

  private setStatus(s: WsStatus): void {
    this.status = s;
    this.statusListeners.forEach((l) => l(s));
  }
}

export const eventSocket = new EventSocket();
