import { Badge, Button, ConfirmButton, ConfirmDialog, Input, Textarea } from "@jarvis/ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Copy, Play, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { z } from "zod";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { api } from "../../lib/api-client";
import { formatDateTime } from "../../lib/format";
import { ActionFeedback } from "../developer/shared";
import { triggerText, useRefresh, useWorkflows, type Definition, type Workflow } from "./model";
import { link, Panel, Risk, row, WorkflowSwitch } from "./shared";

function WorkflowCard({ workflow: w }: { workflow: Workflow }) {
  const refresh = useRefresh();
  const navigate = useNavigate();
  const [key, setKey] = useState("");
  const [input, setInput] = useState("{}");
  const remove = useMutation({
    mutationFn: () => api(`/workflows/${w.id}`, { method: "DELETE" }),
    onSuccess: refresh,
  });
  const run = useMutation({
    mutationFn: async () => {
      let data: unknown;
      try {
        data = JSON.parse(input);
      } catch {
        throw new Error("Enter a valid JSON object.");
      }
      if (!z.record(z.string(), z.unknown()).safeParse(data).success)
        throw new Error("Run input must be an object.");
      return api<{ id: string }>(`/workflows/${w.id}/runs`, {
        method: "POST",
        json: { input: data, idempotency_key: key },
      });
    },
    onSuccess: ({ id }) => {
      void refresh();
      void navigate(`/automation/runs?run=${id}`);
    },
  });
  return (
    <Panel>
      <div className={row}>
        <h2 className="font-semibold break-all">
          {w.name} · v{w.version}
        </h2>
        <Risk tier={w.max_risk_tier} />
        <Badge tone={w.is_enabled ? "ok" : "neutral"}>{w.is_enabled ? "Enabled" : "Disabled"}</Badge>
      </div>
      <p>{w.description}</p>
      <p className="text-muted">
        {triggerText(w.trigger)} · {w.dag.nodes.length} steps
      </p>
      {w.last_run_at && (
        <Link className={link} to={`/automation/runs?workflow_id=${w.id}`}>
          Last run · {w.last_run_status} · {formatDateTime(w.last_run_at)}
        </Link>
      )}
      <WorkflowSwitch workflow={w} />
      <div className={row}>
        <Button
          size="sm"
          variant="primary"
          disabled={!w.is_enabled || run.isPending}
          onClick={() => {
            run.reset();
            setKey(crypto.randomUUID());
          }}
        >
          <Play /> Run now…
        </Button>
        <Link className={link} to={`/automation/builder/${w.id}`}>
          Edit
        </Link>
        <Link className={link} to={`/automation/versions/${w.id}`}>
          Versions
        </Link>
        <ConfirmButton
          label={`Delete ${w.name}`}
          icon={<Trash2 />}
          prompt="Delete workflow and run history?"
          disabled={remove.isPending}
          onConfirm={() => remove.mutate()}
        />
      </div>
      <ActionFeedback error={remove.error} />
      {key && (
        <ConfirmDialog
          title={`Run “${w.name}”?`}
          confirmLabel="Start run"
          pending={run.isPending}
          onClose={() => setKey("")}
          onConfirm={() => run.mutate()}
        >
          <p>
            {w.dag.nodes.length} steps · {w.max_risk_tier ?? "Unknown"} risk
          </p>
          <label>
            Run input (JSON, stored in history)
            <Textarea
              rows={4}
              value={input}
              disabled={run.isPending}
              onChange={(e) => {
                setInput(e.target.value);
                setKey(crypto.randomUUID());
              }}
            />
          </label>
          <ActionFeedback error={run.error} />
        </ConfirmDialog>
      )}
    </Panel>
  );
}

type Template = Definition & { key: string };
export default function AutomationPage() {
  const workflows = useWorkflows();
  const templates = useQuery({
    queryKey: ["automation", "templates"],
    queryFn: () => api<{ templates: Template[] }>("/workflows/templates"),
  });
  const [q, setQ] = useState("");
  const refresh = useRefresh(),
    navigate = useNavigate();
  const matches = (w: Definition) =>
    [w.name, w.description, w.trigger.type].join(" ").toLowerCase().includes(q.toLowerCase());
  const clone = useMutation({
    mutationFn: (key: string) =>
      api<Workflow>(`/workflows/templates/${key}/instantiate`, { method: "POST", json: {} }),
    onSuccess: (w) => {
      void refresh();
      void navigate(`/automation/builder/${w.id}`);
    },
  });
  return (
    <Page
      title="Workflow library"
      subtitle="SCR-037 · Create, review and run automations"
      actions={
        <div className={row}>
          <Link className={link} to="/automation/create-nl">
            Generate from prompt
          </Link>
          <Button asChild variant="primary">
            <Link to="/automation/builder">New workflow</Link>
          </Button>
        </div>
      }
    >
      <Input
        type="search"
        aria-label="Filter workflows and templates"
        placeholder="Search by name, description or trigger"
        value={q}
        onChange={(e) => setQ(e.target.value)}
      />
      <QueryState query={workflows}>
        {({ workflows }) =>
          workflows.some(matches) ? (
            <div className="grid gap-3 xl:grid-cols-2">
              {workflows.filter(matches).map((w) => (
                <WorkflowCard key={w.id} workflow={w} />
              ))}
            </div>
          ) : (
            <p className="text-muted">
              {q ? "No matching workflows" : "Create your first workflow or clone a template"}
            </p>
          )
        }
      </QueryState>
      <h2 className="font-semibold">Starter templates</h2>
      <ActionFeedback error={clone.error} />
      <QueryState query={templates}>
        {({ templates }) => (
          <div className="grid gap-3 xl:grid-cols-3">
            {templates.filter(matches).map((t) => (
              <Panel key={t.key}>
                <h3 className="font-semibold">{t.name}</h3>
                <p className="text-muted">{t.description}</p>
                <Button size="sm" disabled={clone.isPending} onClick={() => clone.mutate(t.key)}>
                  <Copy /> Clone disabled
                </Button>
              </Panel>
            ))}
          </div>
        )}
      </QueryState>
    </Page>
  );
}
