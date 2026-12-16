import { beforeEach, describe, expect, it } from "vitest";
import type { EventFrame } from "@jarvis/shared-types";
import { useLive } from "./live";

const ev = (topic: string, payload: Record<string, unknown>): EventFrame => ({
  type: "event",
  topic,
  id: Math.random().toString(36),
  ts: new Date().toISOString(),
  correlation_id: null,
  payload,
});

describe("live store", () => {
  beforeEach(() =>
    useLive.setState({ streams: {}, toasts: [], metricsHistory: [], metrics: null, estop: null }),
  );

  it("accumulates streamed deltas and clears on completion", () => {
    const { handle } = useLive.getState();
    handle(ev("chat.stream.started", { conversation_id: "c1", message_id: "m1" }));
    handle(ev("chat.stream.delta", { conversation_id: "c1", delta: "Hel" }));
    handle(ev("chat.stream.delta", { conversation_id: "c1", delta: "lo" }));
    expect(useLive.getState().streams.c1?.text).toBe("Hello");
    handle(ev("chat.tool.started", { conversation_id: "c1", tool: "system.get_metrics" }));
    handle(
      ev("chat.tool.finished", { conversation_id: "c1", tool: "system.get_metrics", outcome: "allowed" }),
    );
    expect(useLive.getState().streams.c1?.tools).toEqual([
      { tool: "system.get_metrics", outcome: "allowed" },
    ]);
    handle(ev("chat.stream.completed", { conversation_id: "c1" }));
    expect(useLive.getState().streams.c1).toBeUndefined();
  });

  it("caps metrics history", () => {
    const { handle } = useLive.getState();
    for (let i = 0; i < 200; i++) handle(ev("system.metrics.updated", { cpu_percent: i, ram_percent: 50 }));
    expect(useLive.getState().metricsHistory).toHaveLength(90);
  });

  it("raises toasts for approvals and surfaces generation errors", () => {
    const { handle } = useLive.getState();
    handle(ev("approval.requested", { action_summary: "desktop.power_action(action='reboot')" }));
    handle(ev("chat.stream.started", { conversation_id: "c2", message_id: "m" }));
    handle(ev("chat.stream.error", { conversation_id: "c2", error: { message: "Ollama offline" } }));
    const toasts = useLive.getState().toasts;
    expect(toasts.map((t) => t.tone)).toEqual(["warn", "danger"]);
  });

  it("emergency stop clears active streams", () => {
    const { handle } = useLive.getState();
    handle(ev("chat.stream.started", { conversation_id: "c3", message_id: "m" }));
    handle(
      ev("security.emergency_stop", { engaged: true, engaged_at: "x", reason: "user", inflight_tasks: 0 }),
    );
    expect(useLive.getState().estop?.engaged).toBe(true);
    expect(useLive.getState().streams).toEqual({});
  });

  it("toasts task reminders and critical CVEs", () => {
    const { handle } = useLive.getState();
    handle(ev("productivity.reminder.due", { task_id: "t1", title: "Renew passport" }));
    handle(ev("intel.cve.critical", { item_id: "i1", title: "CVE-2026-0001" }));
    handle(ev("productivity.focus.ended", { label: "Focus", completed: false }));
    const toasts = useLive.getState().toasts;
    expect(toasts.map((t) => [t.title, t.body, t.tone])).toEqual([
      ["Reminder", "Renew passport", "info"],
      ["Critical CVE published", "CVE-2026-0001", "danger"],
    ]);
  });
});
