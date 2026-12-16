import { useQuery, useQueryClient } from "@tanstack/react-query";
import { z } from "zod";
import { api } from "../../lib/api-client";

const tool = z.object({
  tool_name: z.string(),
  args: z.record(z.string(), z.unknown()).default({}),
  timeout_seconds: z.number().default(120),
  on_error: z.enum(["fail", "continue"]).default("fail"),
  retry_policy: z
    .object({
      max_attempts: z.number().default(1),
      backoff_base_sec: z.number().default(2),
      max_backoff_sec: z.number().default(30),
    })
    .prefault({}),
});
const base = z.object({ id: z.string(), label: z.string().default("") });
const call = base.extend(tool.shape).extend({ type: z.literal("tool_call") });
const nodeSchema = z.discriminatedUnion("type", [
  call,
  base.extend({
    type: z.literal("agent_task"),
    prompt: z.string(),
    max_tokens: z.number().default(512),
    timeout_seconds: z.number().default(180),
    on_error: tool.shape.on_error,
    retry_policy: tool.shape.retry_policy,
  }),
  base.extend({ type: z.literal("condition"), expression: z.string() }),
  base.extend({
    type: z.literal("approval"),
    summary: z.string(),
    timeout_seconds: z.number().default(3600),
  }),
  base.extend({ type: z.literal("parallel"), steps: z.array(call), on_error: tool.shape.on_error }),
  base.extend({ type: z.literal("delay"), seconds: z.number() }),
]);
const cooldown = z.number().default(60);
const triggerSchema = z.discriminatedUnion("type", [
  z.object({ type: z.literal("manual") }),
  z.object({ type: z.literal("cron"), expression: z.string(), timezone: z.string().default("local") }),
  z.object({ type: z.literal("interval"), seconds: z.number() }),
  z.object({
    type: z.literal("event_bus"),
    topic: z.string(),
    filter: z.string().nullish(),
    min_interval_sec: cooldown,
  }),
  z.object({
    type: z.literal("file_watch"),
    workspace_id: z.string(),
    glob: z.string().default("**/*"),
    debounce_ms: z.number().default(1000),
    min_interval_sec: cooldown,
  }),
]);
export const definitionSchema = z.object({
  name: z.string(),
  description: z.string().default(""),
  trigger: triggerSchema,
  dag: z.object({
    schema_version: z.literal("1.0").default("1.0"),
    nodes: z.array(nodeSchema).max(50),
    edges: z
      .array(z.object({ from: z.string(), to: z.string(), condition: z.string().nullish() }))
      .max(200)
      .default([]),
  }),
});
export type Definition = z.output<typeof definitionSchema>;
export type Trigger = Definition["trigger"];
export type Dag = Definition["dag"];
export type Step = Dag["nodes"][number];
export type Edge = Dag["edges"][number];
export type ToolStep = Extract<Step, { type: "tool_call" }>;
export const kinds = {
  tool_call: "Tool",
  agent_task: "AI task",
  condition: "Condition",
  parallel: "Parallel",
  approval: "Approval",
  delay: "Delay",
};
export function newStep(type: Step["type"], id: string): Step {
  const defaults = {
    tool_call: { tool_name: "" },
    agent_task: { prompt: "" },
    condition: { expression: "" },
    parallel: { steps: [{ id: id + "_a", type: "tool_call", tool_name: "" }] },
    approval: { summary: "" },
    delay: { seconds: 60 },
  };
  return nodeSchema.parse({ id, type, ...defaults[type] });
}

export interface Workflow extends Definition {
  id: string;
  created_at: string;
  version: number;
  max_risk_tier: string | null;
  is_enabled: boolean;
  max_concurrency: number;
  last_run_at?: string | null;
  last_run_status?: string | null;
}
export type Validation = {
  valid: boolean;
  errors: (string | { msg: string; loc: string[] })[];
  max_risk_tier: string | null;
};
export function useWorkflows() {
  return useQuery({
    queryKey: ["automation", "workflows"],
    queryFn: () => api<{ workflows: Workflow[] }>("/workflows"),
  });
}
export function useRefresh() {
  const client = useQueryClient();
  return () => client.invalidateQueries({ queryKey: ["automation"] });
}

export function scheduleText(expression: string) {
  const [minute, hour, day, month, weekday] = expression.trim().split(/\s+/);
  if (minute === "@every") return `Every ${hour} seconds`;
  if (minute?.startsWith("@")) return minute.slice(1);
  if (!weekday) return "Enter minute, hour, day, month and weekday";
  if (
    day === "*" &&
    month === "*" &&
    /^\d+$/.test(minute ?? "") &&
    /^\d+$/.test(hour ?? "") &&
    (weekday === "*" || weekday === "1-5")
  ) {
    return `${weekday === "*" ? "Daily" : "Weekdays"} at ${hour?.padStart(2, "0")}:${minute?.padStart(2, "0")}`;
  }
  const label = (v: string | undefined) => (v === "*" ? "every" : v);
  return `Minute ${label(minute)}, hour ${label(hour)}, day ${label(day)}, month ${label(month)}, weekday ${label(weekday)} (Sunday = 0)`;
}
export function triggerText(t: Trigger) {
  switch (t.type) {
    case "manual":
      return "Manual";
    case "interval":
      return `Every ${t.seconds} seconds`;
    case "cron":
      return scheduleText(t.expression) + " · " + t.timezone;
    case "event_bus":
      return "Event · " + t.topic;
    case "file_watch":
      return "File changes · " + t.glob;
  }
}
