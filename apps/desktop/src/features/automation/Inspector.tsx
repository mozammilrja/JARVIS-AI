import type { ToolDescriptor } from "@jarvis/shared-types";
import { Button, Input, Textarea } from "@jarvis/ui";
import { useQuery } from "@tanstack/react-query";
import { z } from "zod";
import { api } from "../../lib/api-client";
import { keys } from "../../lib/query";
import { ActionFeedback, UntrustedText } from "../developer/shared";
import { newStep, scheduleText, type Step, type ToolStep, type Trigger } from "./model";
import { Risk, row, selectClass } from "./shared";

export function TriggerEditor({ value: t, update }: { value: Trigger; update: (t: Trigger) => void }) {
  const defaults: Record<Trigger["type"], Trigger> = {
    manual: { type: "manual" },
    cron: { type: "cron", expression: "0 8 * * 1-5", timezone: "local" },
    interval: { type: "interval", seconds: 600 },
    event_bus: { type: "event_bus", topic: "", min_interval_sec: 60 },
    file_watch: {
      type: "file_watch",
      workspace_id: "",
      glob: "**/*",
      debounce_ms: 1000,
      min_interval_sec: 60,
    },
  };
  return (
    <div className={row}>
      <label>
        Trigger{" "}
        <select
          className={selectClass}
          value={t.type}
          onChange={(e) => update(defaults[e.target.value as Trigger["type"]])}
        >
          {Object.keys(defaults).map((k) => (
            <option key={k} value={k}>
              {k.replace("_", " ")}
            </option>
          ))}
        </select>
      </label>
      {t.type === "cron" && (
        <>
          <label>
            Cron
            <Input value={t.expression} onChange={(e) => update({ ...t, expression: e.target.value })} />
          </label>
          <label>
            Time zone
            <Input value={t.timezone} onChange={(e) => update({ ...t, timezone: e.target.value })} />
          </label>
          <p className="text-xs text-muted">{scheduleText(t.expression)}</p>
        </>
      )}
      {t.type === "interval" && (
        <NumberField
          title="Interval (s)"
          n={t.seconds}
          min={60}
          max={604800}
          set={(seconds) => update({ ...t, seconds })}
        />
      )}
      {t.type === "event_bus" && (
        <>
          <label>
            Event topic
            <Input
              placeholder="intel.cve.critical"
              value={t.topic}
              onChange={(e) => update({ ...t, topic: e.target.value })}
            />
          </label>
          <label>
            Filter (optional)
            <Input
              value={t.filter ?? ""}
              onChange={(e) => update({ ...t, filter: e.target.value || null })}
            />
          </label>
        </>
      )}
      {t.type === "file_watch" && (
        <>
          <label>
            Workspace ID
            <Input value={t.workspace_id} onChange={(e) => update({ ...t, workspace_id: e.target.value })} />
          </label>
          <label>
            Path pattern
            <Input value={t.glob} onChange={(e) => update({ ...t, glob: e.target.value })} />
          </label>
          <NumberField
            title="Debounce (ms)"
            n={t.debounce_ms}
            min={500}
            max={60000}
            set={(debounce_ms) => update({ ...t, debounce_ms })}
          />
        </>
      )}
      {(t.type === "file_watch" || t.type === "event_bus") && (
        <NumberField
          title="Cooldown (s)"
          n={t.min_interval_sec}
          min={30}
          max={86400}
          set={(min_interval_sec) => update({ ...t, min_interval_sec })}
        />
      )}
    </div>
  );
}

function NumberField({
  title,
  n,
  set,
  min = 1,
  max,
}: {
  title: string;
  n: number;
  set: (n: number) => void;
  min?: number;
  max: number;
}) {
  return (
    <label className="text-xs text-muted">
      {title}
      <Input
        className="w-28"
        type="number"
        min={min}
        max={max}
        value={Number.isFinite(n) ? n : ""}
        onChange={(e) => set(e.target.valueAsNumber)}
      />
    </label>
  );
}
const argsSchema = z.record(z.string(), z.unknown());
interface InspectorProps {
  node: Step;
  update: (n: Step) => void;
  raw: Map<string, string>;
  setRaw: (id: string, text?: string) => void;
}

export function Inspector({ node: n, update, raw, setRaw }: InspectorProps) {
  const tools = useQuery({
    queryKey: keys.tools,
    queryFn: () => api<{ tools: ToolDescriptor[] }>("/tools"),
    enabled: n.type === "tool_call",
  });
  const spec = n.type === "tool_call" ? tools.data?.tools.find((t) => t.name === n.tool_name) : undefined;
  return (
    <div className="flex min-w-0 flex-col gap-3 text-sm">
      <label>
        Label · {n.id}
        <Input maxLength={80} value={n.label} onChange={(e) => update({ ...n, label: e.target.value })} />
      </label>
      {n.type === "tool_call" && (
        <>
          <label>
            Tool{" "}
            <select
              className={selectClass + " w-full"}
              value={n.tool_name}
              onChange={(e) => {
                setRaw(n.id);
                update({ ...n, tool_name: e.target.value, args: {} });
              }}
            >
              <option value="">Choose a tool</option>
              {n.tool_name && !spec && <option value={n.tool_name}>{n.tool_name} · unavailable</option>}
              {tools.data?.tools
                .filter((t) => !["workflow.trigger_run", "workflow.save_draft"].includes(t.name))
                .map((t) => (
                  <option key={t.name} value={t.name} disabled={!t.available || t.override === "disabled"}>
                    {t.name} · {t.risk_tier}
                  </option>
                ))}
            </select>
          </label>
          <ActionFeedback error={tools.error} />
          {spec && (
            <>
              <p>
                <Risk tier={spec.risk_tier} /> {spec.description}
              </p>
              {(["high", "critical"].includes(spec.risk_tier) || spec.override === "force_approval") && (
                <p className="text-warn">Requires approval at runtime.</p>
              )}
              <details>
                <summary>Argument schema</summary>
                <UntrustedText label="Argument schema" text={JSON.stringify(spec.input_schema, null, 2)} />
              </details>
            </>
          )}
          <label>
            Arguments (JSON)
            <Textarea
              className="font-mono"
              rows={5}
              value={raw.get(n.id) ?? JSON.stringify(n.args, null, 2)}
              onChange={(e) => {
                const text = e.target.value;
                setRaw(n.id, text);
                try {
                  update({ ...n, args: argsSchema.parse(JSON.parse(text)) });
                } catch {
                  /* Preserve partial JSON until the next keystroke. */
                }
              }}
            />
          </label>
        </>
      )}
      {n.type === "agent_task" && (
        <>
          <label>
            Agent prompt
            <Textarea rows={4} value={n.prompt} onChange={(e) => update({ ...n, prompt: e.target.value })} />
          </label>
          <NumberField
            title="Max tokens"
            n={n.max_tokens}
            min={16}
            max={2048}
            set={(max_tokens) => update({ ...n, max_tokens })}
          />
        </>
      )}
      {n.type === "approval" && (
        <label>
          Approval request
          <Textarea
            maxLength={300}
            value={n.summary}
            onChange={(e) => update({ ...n, summary: e.target.value })}
          />
        </label>
      )}
      {n.type === "delay" && (
        <NumberField
          title="Delay (s)"
          n={n.seconds}
          max={86400}
          set={(seconds) => update({ ...n, seconds })}
        />
      )}
      {n.type === "condition" && (
        <label>
          Expression
          <Input
            placeholder="input.count > 0"
            value={n.expression}
            onChange={(e) => update({ ...n, expression: e.target.value })}
          />
        </label>
      )}
      {"timeout_seconds" in n && (
        <NumberField
          title="Timeout (s)"
          n={n.timeout_seconds}
          min={n.type === "approval" ? 30 : 1}
          max={n.type === "approval" ? 86400 : n.type === "agent_task" ? 600 : 3600}
          set={(timeout_seconds) => update({ ...n, timeout_seconds })}
        />
      )}
      {"retry_policy" in n && (
        <div className={row}>
          <NumberField
            title="Max attempts"
            n={n.retry_policy.max_attempts}
            max={5}
            set={(max_attempts) => update({ ...n, retry_policy: { ...n.retry_policy, max_attempts } })}
          />
          <NumberField
            title="Backoff (s)"
            n={n.retry_policy.backoff_base_sec}
            min={0}
            max={60}
            set={(backoff_base_sec) =>
              update({ ...n, retry_policy: { ...n.retry_policy, backoff_base_sec } })
            }
          />
          <NumberField
            title="Max backoff (s)"
            n={n.retry_policy.max_backoff_sec}
            min={0}
            max={300}
            set={(max_backoff_sec) => update({ ...n, retry_policy: { ...n.retry_policy, max_backoff_sec } })}
          />
        </div>
      )}
      {"on_error" in n && (
        <label>
          On failure{" "}
          <select
            className={selectClass}
            value={n.on_error}
            onChange={(e) => update({ ...n, on_error: e.target.value === "fail" ? "fail" : "continue" })}
          >
            <option value="fail">Stop</option>
            <option value="continue">Continue</option>
          </select>
        </label>
      )}
      {n.type === "parallel" && (
        <>
          {n.steps.map((step, i) => (
            <details key={step.id}>
              <summary>
                Branch {i + 1} · {step.tool_name || "Choose a tool"}
              </summary>
              <Inspector
                node={step}
                raw={raw}
                setRaw={setRaw}
                update={(child) =>
                  update({ ...n, steps: n.steps.map((s) => (s.id === step.id ? (child as ToolStep) : s)) })
                }
              />
              <Button
                size="sm"
                disabled={n.steps.length === 1}
                onClick={() => update({ ...n, steps: n.steps.filter((s) => s.id !== step.id) })}
              >
                Remove branch
              </Button>
            </details>
          ))}
          <Button
            disabled={n.steps.length >= 3}
            onClick={() => {
              const id = "branch_" + crypto.randomUUID().slice(0, 8);
              update({ ...n, steps: [...n.steps, newStep("tool_call", id) as ToolStep] });
            }}
          >
            Add branch
          </Button>
        </>
      )}
    </div>
  );
}

// Always validate the exact text currently visible, including hidden parallel branches.
export function malformedArgs(nodes: Step[], raw: Map<string, string>) {
  return nodes
    .flatMap((n) => (n.type === "parallel" ? n.steps : [n]))
    .filter((n) => {
      const text = raw.get(n.id);
      if (n.type !== "tool_call" || text === undefined) return false;
      try {
        return !argsSchema.safeParse(JSON.parse(text)).success;
      } catch {
        return true;
      }
    })
    .map((n) => n.id);
}
