import { Badge, Button, ConfirmDialog } from "@jarvis/ui";
import type { Approval } from "@jarvis/shared-types";
import { useMutation, useQuery } from "@tanstack/react-query";
import { CircleCheck, CircleX, Clock } from "lucide-react";
import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { api } from "../../lib/api-client";
import { formatDateTime } from "../../lib/format";
import { keys } from "../../lib/query";
import { ActionFeedback, UntrustedText } from "../developer/shared";
import { ApprovalCard } from "../security/ApprovalsPage";
import { useRefresh, useWorkflows, type Dag, type Step } from "./model";
import { link, Panel, row, selectClass } from "./shared";

const active = ["queued", "running", "awaiting_approval"];
const states = [...active, "completed", "failed", "cancelled", "emergency_stopped"];
interface Execution {
  id: string;
  status: string;
  error_message: string | null;
  started_at: string;
  duration_ms: number | null;
  input: unknown;
}
interface Run extends Execution {
  workflow_name: string;
  workflow_id: string;
  version_number: number;
  idempotency_key: string | null;
  trigger_source: string;
}
interface Trace extends Run {
  steps: (Execution & { step_id: string; attempt: number; output: unknown })[];
}
function Status({ status }: { status: string }) {
  const done = status === "completed",
    failed = status === "failed" || status === "emergency_stopped";
  const Icon = done ? CircleCheck : failed ? CircleX : Clock;
  return (
    <Badge tone={done ? "ok" : failed ? "danger" : "neutral"}>
      <Icon size={12} />
      {status.replaceAll("_", " ")}
    </Badge>
  );
}

function Pending({ run }: { run: Trace }) {
  const approvals = useQuery({
    queryKey: keys.approvals("pending"),
    queryFn: () => api<{ approvals: Approval[] }>("/approvals?status=pending"),
    staleTime: 0,
    refetchInterval: 3000,
  });
  return (
    <QueryState query={approvals}>
      {({ approvals }) => {
        const matches = approvals.filter(
          (a) =>
            a.correlation_id === run.id &&
            run.steps.some(
              (s) =>
                s.status === "awaiting_approval" &&
                !!s.output &&
                typeof s.output === "object" &&
                "approval_id" in s.output &&
                s.output.approval_id === a.id,
            ),
        );
        return matches.length ? (
          matches.map((a) => <ApprovalCard key={a.id} a={a} />)
        ) : (
          <Link className={link} to="/security/approvals">
            Review pending approvals
          </Link>
        );
      }}
    </QueryState>
  );
}

function RetrySettings({ run }: { run: Trace }) {
  const version = useQuery({
    queryKey: ["automation", "version", run.workflow_id, run.version_number],
    queryFn: () => api<{ dag: Dag }>(`/workflows/${run.workflow_id}/versions/${run.version_number}`),
  });
  return (
    <QueryState query={version}>
      {({ dag }) => {
        const nodes = dag.nodes.flatMap<Step>((n) => (n.type === "parallel" ? [n, ...n.steps] : [n]));
        const failed = run.steps.filter((s) => s.status === "failed" || s.attempt > 1);
        return (
          <Panel>
            <h3 className="font-semibold">
              Checkpoint · {run.steps.filter((s) => s.status === "completed").length} completed steps
            </h3>
            <p className="text-xs break-all text-muted">Idempotency key · {run.idempotency_key ?? "none"}</p>
            {!failed.length && <p>No failed steps in this run</p>}
            {failed.map((s) => {
              const step = nodes.find((n) => n.id === s.step_id);
              return (
                <p key={s.id}>
                  {s.step_id} · attempt {s.attempt}
                  {step && "retry_policy" in step && (
                    <>
                      {" "}
                      of {step.retry_policy.max_attempts} · exponential backoff from{" "}
                      {step.retry_policy.backoff_base_sec}s, capped at {step.retry_policy.max_backoff_sec}s
                    </>
                  )}
                  {step && "timeout_seconds" in step && <> · timeout {step.timeout_seconds}s</>}
                </p>
              );
            })}
          </Panel>
        );
      }}
    </QueryState>
  );
}

export function RunDetail({ id, recovery = false }: { id: string; recovery?: boolean }) {
  const refresh = useRefresh(),
    [confirm, setConfirm] = useState(false);
  const path = `/workflows/runs/${encodeURIComponent(id)}`;
  const trace = useQuery({
    queryKey: ["automation", "run", id],
    queryFn: () => api<Trace>(path),
    staleTime: 0,
    refetchInterval: (q) => (active.includes(q.state.data?.status ?? "") ? 1500 : false),
  });
  const change = useMutation({
    mutationFn: (action: "cancel" | "resume") => api(path + "/" + action, { method: "POST" }),
    onSuccess: refresh,
    onSettled: () => setConfirm(false),
  });
  return (
    <QueryState query={trace}>
      {(r) => (
        <div className="flex min-w-0 flex-col gap-3">
          <Panel>
            <div className={row}>
              <h2 className="font-semibold">
                {r.workflow_name} · v{r.version_number}
              </h2>
              <Status status={r.status} />
              {active.includes(r.status) && (
                <Button
                  size="sm"
                  variant="danger"
                  disabled={change.isPending}
                  onClick={() => change.mutate("cancel")}
                >
                  Cancel run
                </Button>
              )}
              {!recovery && (
                <Link className={link} to={`/automation/recovery/${r.id}`}>
                  Inspect retries & recovery
                </Link>
              )}
              {recovery && r.status === "failed" && (
                <Button size="sm" disabled={change.isPending} onClick={() => setConfirm(true)}>
                  Resume from checkpoint…
                </Button>
              )}
            </div>
            <p className="text-xs text-muted">
              {r.trigger_source} · {formatDateTime(r.started_at)}{" "}
              {r.duration_ms !== null && ` · ${r.duration_ms} ms`}
            </p>
            {r.error_message && (
              <p role="alert" className="break-all text-danger">
                {r.error_message}
              </p>
            )}
            <ActionFeedback error={change.error} />
            {r.status === "awaiting_approval" && <Pending run={r} />}
            <details>
              <summary>Run input</summary>
              <UntrustedText label="Run input" text={JSON.stringify(r.input, null, 2)} />
            </details>
            {confirm && r.status === "failed" && (
              <ConfirmDialog
                title="Resume this failed run?"
                confirmLabel="Resume run"
                pending={change.isPending}
                onClose={() => setConfirm(false)}
                onConfirm={() => change.mutate("resume")}
              >
                Completed steps are retained. Unfinished steps may repeat external effects if they failed
                after making changes. Check their outputs first.
              </ConfirmDialog>
            )}
          </Panel>
          {recovery && <RetrySettings run={r} />}
          <ol className="space-y-2">
            {r.steps.map((s) => (
              <li key={s.id}>
                <Panel>
                  <div className={row}>
                    <strong>{s.step_id}</strong>
                    <Status status={s.status} />
                    Attempt {s.attempt} {s.duration_ms !== null && ` · ${s.duration_ms} ms`}
                  </div>
                  {!!r.duration_ms && s.duration_ms !== null && (
                    <div className="h-1 overflow-hidden rounded-full bg-line">
                      <div
                        className="h-full min-w-px bg-cyan"
                        style={{
                          marginLeft: `${(100 * (Date.parse(s.started_at) - Date.parse(r.started_at))) / r.duration_ms}%`,
                          width: `${(100 * s.duration_ms) / r.duration_ms}%`,
                        }}
                      />
                    </div>
                  )}
                  {s.error_message && <p className="break-all text-danger">{s.error_message}</p>}
                  <details>
                    <summary>Inputs and outputs</summary>
                    <UntrustedText
                      label={s.step_id + " trace"}
                      text={JSON.stringify({ input: s.input, output: s.output }, null, 2)}
                    />
                  </details>
                </Panel>
              </li>
            ))}
          </ol>
        </div>
      )}
    </QueryState>
  );
}

export default function RunsPage() {
  const [params, set] = useSearchParams();
  const status = params.get("status") ?? "",
    wid = params.get("workflow_id") ?? "",
    rid = params.get("run");
  const workflows = useWorkflows();
  const filters = new URLSearchParams();
  if (status) filters.set("status", status);
  if (wid) filters.set("workflow_id", wid);
  const query = filters.size ? "?" + filters.toString() : "";
  const runs = useQuery({
    queryKey: ["automation", "runs", query],
    queryFn: () => api<{ runs: Run[] }>("/workflows/runs" + query),
    refetchInterval: 5000,
  });
  function update(key: string, value: string) {
    const next = new URLSearchParams(filters);
    if (value) next.set(key, value);
    else next.delete(key);
    set(next);
  }
  return (
    <Page title="Run history" subtitle="SCR-041 · Most recent 50 runs for the selected filters">
      <div className={row}>
        <select
          className={selectClass}
          aria-label="Status"
          value={status}
          onChange={(e) => update("status", e.target.value)}
        >
          <option value="">All statuses</option>
          {states.map((s) => (
            <option key={s} value={s}>
              {s.replaceAll("_", " ")}
            </option>
          ))}
        </select>
        <select
          className={selectClass}
          aria-label="Workflow"
          value={wid}
          onChange={(e) => update("workflow_id", e.target.value)}
        >
          <option value="">All workflows</option>
          {workflows.data?.workflows.map((w) => (
            <option key={w.id} value={w.id}>
              {w.name}
            </option>
          ))}
        </select>
        <ActionFeedback error={workflows.error} />
      </div>
      <div className="grid gap-4 lg:grid-cols-[17rem_minmax(0,1fr)]">
        <QueryState query={runs}>
          {({ runs }) => (
            <div className="max-h-[65vh] space-y-2 overflow-y-auto">
              {!runs.length && <p>No workflow executions yet</p>}
              {runs.map((r) => (
                <button
                  type="button"
                  className="flex w-full flex-col items-start gap-1 rounded-lg border border-line p-3 text-left text-sm hover:bg-elevated aria-pressed:border-cyan"
                  aria-pressed={rid === r.id}
                  key={r.id}
                  onClick={() => update("run", r.id)}
                >
                  <strong>{r.workflow_name}</strong>
                  <span className="text-xs text-muted">{formatDateTime(r.started_at)}</span>
                  <Status status={r.status} />
                </button>
              ))}
            </div>
          )}
        </QueryState>
        {rid ? (
          <RunDetail key={rid} id={rid} />
        ) : (
          <p className="text-sm text-muted">Choose a run to inspect its steps.</p>
        )}
      </div>
    </Page>
  );
}
