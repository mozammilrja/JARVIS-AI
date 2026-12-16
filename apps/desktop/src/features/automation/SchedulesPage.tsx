import { Badge, Button, ConfirmDialog, Input } from "@jarvis/ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { Link } from "react-router";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { api } from "../../lib/api-client";
import { formatDateTime, formatDuration } from "../../lib/format";
import { ActionFeedback } from "../developer/shared";
import { scheduleText, triggerText, useRefresh, useWorkflows } from "./model";
import { link, Panel, row, WorkflowSwitch } from "./shared";

interface Job {
  id: string;
  workflow_id: string | null;
  job_type: string;
  cron_expression: string;
  timezone: string;
  is_enabled: boolean;
  last_run_at: string | null;
  next_run_at: string | null;
}
function Timing({ job, now }: { job: Job; now: number }) {
  return (
    <p className="text-xs text-muted">
      {job.is_enabled && job.next_run_at && (
        <>
          Next {formatDateTime(job.next_run_at)} (in{" "}
          {formatDuration((Date.parse(job.next_run_at) - now) / 1000)}) ·{" "}
        </>
      )}
      Last run {job.last_run_at ? formatDateTime(job.last_run_at) : "never"}
    </p>
  );
}
function SystemJob({ job: j, now }: { job: Job; now: number }) {
  const refresh = useRefresh();
  const [confirm, setConfirm] = useState(false);
  const { register, control, handleSubmit } = useForm({
    defaultValues: { cron_expression: j.cron_expression, timezone: j.timezone },
  });
  const expression = useWatch({ control, name: "cron_expression" });
  const path = `/automation/jobs/${j.id}`;
  const update = useMutation({
    mutationFn: (patch: Partial<Job>) => api<Job>(path, { method: "PATCH", json: patch }),
    onSuccess: refresh,
  });
  const run = useMutation({
    mutationFn: async () => {
      const result = await api<{ error?: { message: string }; skipped?: string }>(path + "/run", {
        method: "POST",
      });
      if (result.error || result.skipped) throw new Error(result.error?.message ?? result.skipped);
    },
    onSettled: () => {
      setConfirm(false);
      void refresh();
    },
  });
  return (
    <Panel>
      <div className={row}>
        <h3 className="font-semibold capitalize">{j.job_type.replaceAll("_", " ")}</h3>
        <Badge tone={j.is_enabled ? "ok" : "neutral"}>{j.is_enabled ? "Scheduled" : "Paused"}</Badge>
        <Button
          size="sm"
          disabled={update.isPending}
          onClick={() => update.mutate({ is_enabled: !j.is_enabled })}
        >
          {j.is_enabled ? "Pause" : "Resume"}
        </Button>
        <Button size="sm" disabled={run.isPending} onClick={() => setConfirm(true)}>
          Run now…
        </Button>
      </div>
      <Timing job={j} now={now} />
      <form className={row} onSubmit={handleSubmit((v) => update.mutate(v))}>
        <label>
          Schedule
          <Input {...register("cron_expression")} required maxLength={100} />
        </label>
        <label>
          Time zone
          <Input {...register("timezone")} required maxLength={64} />
        </label>
        <Button size="sm" type="submit" disabled={update.isPending}>
          Save schedule
        </Button>
        <p className="text-xs text-muted">{scheduleText(expression)}</p>
      </form>
      <ActionFeedback error={update.error ?? run.error} />
      {run.isSuccess && <p role="status">Job completed</p>}
      {confirm && (
        <ConfirmDialog
          title={`Run ${j.job_type.replaceAll("_", " ")} now?`}
          confirmLabel="Run job"
          pending={run.isPending}
          onClose={() => setConfirm(false)}
          onConfirm={() => run.mutate()}
        >
          This runs the system job once, even if its schedule is paused.{" "}
          {j.job_type === "retention_cleanup" && "Expired records may be permanently deleted."}
        </ConfirmDialog>
      )}
    </Panel>
  );
}

export default function SchedulesPage() {
  const workflows = useWorkflows();
  const jobs = useQuery({
    queryKey: ["automation", "jobs"],
    queryFn: () => api<{ jobs: Job[] }>("/automation/jobs"),
    refetchInterval: 30000,
  });
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  return (
    <Page title="Triggers & schedules" subtitle="SCR-040 · Automatic workflows and system jobs">
      <h2 className="font-semibold">Workflow triggers</h2>
      <QueryState query={workflows}>
        {({ workflows }) => {
          const auto = workflows.filter((w) => w.trigger.type !== "manual");
          if (!auto.length) return <p className="text-muted">No scheduled triggers configured</p>;
          return auto.map((w) => {
            const j = jobs.data?.jobs.find((j) => j.workflow_id === w.id);
            return (
              <Panel key={w.id}>
                <div className={row}>
                  <h3 className="font-semibold">{w.name}</h3>
                  <Badge>{w.is_enabled ? "Enabled" : "Disabled"}</Badge>
                  <Link className={link} to={`/automation/builder/${w.id}`}>
                    Edit trigger
                  </Link>
                  <Link className={link} to={`/automation/runs?workflow_id=${w.id}`}>
                    Run history
                  </Link>
                </div>
                <p>{triggerText(w.trigger)}</p>
                {j && <Timing job={j} now={now} />}
                <WorkflowSwitch workflow={w} />
              </Panel>
            );
          });
        }}
      </QueryState>
      <h2 className="font-semibold">System jobs</h2>
      <QueryState query={jobs}>
        {({ jobs }) =>
          jobs
            .filter((j) => !j.workflow_id)
            .map((j) => <SystemJob key={j.id + j.cron_expression + j.timezone} job={j} now={now} />)
        }
      </QueryState>
    </Page>
  );
}
