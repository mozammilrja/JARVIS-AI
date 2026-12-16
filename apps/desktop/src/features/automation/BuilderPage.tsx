import { Button, Input, Textarea } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, X } from "lucide-react";
import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { Link, useNavigate, useParams, useSearchParams } from "react-router";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { api } from "../../lib/api-client";
import { ActionFeedback } from "../developer/shared";
import { Graph, layout } from "./Graph";
import { Inspector, malformedArgs, TriggerEditor } from "./Inspector";
import {
  definitionSchema,
  kinds,
  newStep,
  useRefresh,
  type Definition,
  type Edge,
  type Step,
  type Validation,
  type Workflow,
} from "./model";
import { link, Panel, row, selectClass, ValidationResult } from "./shared";

const blank = definitionSchema.parse({ name: "", trigger: { type: "manual" }, dag: { nodes: [] } });

function Editor({ initial, workflow }: { initial: Definition; workflow?: Workflow }) {
  const [selected, select] = useState(initial.dag.nodes[0]?.id);
  const [raw, setRaw] = useState(() => new Map<string, string>());
  const [target, setTarget] = useState("");
  const [warning, setWarning] = useState("");
  const { register, control, setValue, getValues } = useForm<Definition>({ defaultValues: initial });
  const dag = useWatch({ control, name: "dag" }),
    trigger = useWatch({ control, name: "trigger" });
  const { nodes, edges } = dag;
  const node = nodes.find((n) => n.id === selected);
  const invalid = malformedArgs(nodes, raw);
  const navigate = useNavigate(),
    refresh = useRefresh();
  const validate = useMutation({
    mutationFn: (d: Definition) =>
      api<Validation>("/workflows/validate", { method: "POST", json: { dag: d.dag, trigger: d.trigger } }),
  });
  const save = useMutation({
    mutationFn: (d: Definition) =>
      workflow
        ? api<Workflow>(`/workflows/${workflow.id}`, { method: "PUT", json: d })
        : api<Workflow>("/workflows", { method: "POST", json: { ...d, is_enabled: false } }),
    onSuccess: () => {
      void refresh();
      void navigate("/automation");
    },
  });
  // A successful validation is usable only for the identical definition.
  const current = JSON.stringify(definitionSchema.safeParse(useWatch({ control })).data);
  const checked =
    current === JSON.stringify(validate.variables) && !invalid.length ? validate.data : undefined;
  function submit() {
    const parsed = definitionSchema.safeParse(getValues());
    if (!parsed.success) {
      setWarning(parsed.error.issues.map((e) => e.path.join(".") + " · " + e.message).join(" "));
      return;
    }
    const d = parsed.data;
    if (!d.name.trim()) {
      setWarning("Enter a workflow name.");
      return;
    }
    setWarning("");
    if (checked?.valid) save.mutate(d);
    else validate.mutate(d);
  }
  function choose(id: string | undefined) {
    select(id);
    setTarget("");
    setWarning("");
  }
  function add(type: Step["type"]) {
    const all = nodes.flatMap((n) => (n.type === "parallel" ? [n.id, ...n.steps.map((s) => s.id)] : [n.id]));
    let i = nodes.length + 1;
    while (
      all.includes(`step${i}`) ||
      all.includes(`step${i}_a`) ||
      raw.has(`step${i}`) ||
      raw.has(`step${i}_a`)
    )
      i++;
    const next = newStep(type, `step${i}`);
    setValue("dag.nodes", [...nodes, next]);
    choose(next.id);
  }
  function connect() {
    if (!node || !target) return;
    const updated = [...edges, { from: node.id, to: target }];
    if (!layout({ ...dag, edges: updated })) {
      setWarning("This connection would create a cycle.");
      return;
    }
    setValue("dag.edges", updated);
    setTarget("");
    setWarning("");
  }
  function updateEdge(edge: Edge, condition?: string) {
    setValue(
      "dag.edges",
      condition === undefined
        ? edges.filter((e) => e !== edge)
        : edges.map((e) => (e === edge ? { ...e, condition: condition || null } : e)),
    );
  }
  return (
    <fieldset disabled={save.isPending || validate.isPending} className="flex min-w-0 flex-col gap-4">
      <Panel>
        <label>
          Workflow name
          <Input maxLength={120} {...register("name")} />
        </label>
        <label>
          Description
          <Textarea rows={2} maxLength={1000} {...register("description")} />
        </label>
        <TriggerEditor value={trigger} update={(t) => setValue("trigger", t)} />
      </Panel>
      <div className={row} role="group" aria-label="Add a step">
        {Object.entries(kinds).map(([type, label]) => (
          <Button
            key={type}
            size="sm"
            disabled={nodes.length >= 50}
            onClick={() => add(type as Step["type"])}
          >
            <Plus />
            {label}
          </Button>
        ))}
      </div>
      <Graph dag={dag} selected={selected} onSelect={choose} />
      <div className="grid min-w-0 gap-3 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <Panel>
          <h2 className="font-semibold">Steps and connections</h2>
          <ol className="space-y-2">
            {nodes.map((n) => (
              <li key={n.id}>
                <Button
                  variant={n.id === selected ? "primary" : "outline"}
                  size="sm"
                  onClick={() => choose(n.id)}
                  aria-pressed={n.id === selected}
                >
                  {n.id} · {kinds[n.type]}
                </Button>
                {edges
                  .filter((e) => e.from === n.id)
                  .map((e) => (
                    <div key={e.to} className="mt-1 flex items-center gap-1">
                      <span className="shrink-0">→ {e.to}</span>
                      <Input
                        aria-label={`Condition ${e.from} to ${e.to}`}
                        placeholder={n.type === "condition" ? "output.result" : "Always"}
                        value={e.condition ?? ""}
                        onChange={(ev) => updateEdge(e, ev.target.value)}
                      />
                      <Button
                        size="icon"
                        variant="ghost"
                        aria-label={`Disconnect ${e.from} from ${e.to}`}
                        onClick={() => updateEdge(e)}
                      >
                        <X />
                      </Button>
                    </div>
                  ))}
              </li>
            ))}
          </ol>
          <p className="text-xs text-muted">
            Steps without incoming connections start independently. Use <code>not output.result</code> for a
            false branch.
          </p>
        </Panel>
        {node && (
          <Panel>
            <div className={row}>
              <label>
                {node.id} →{" "}
                <select
                  className={selectClass}
                  aria-label="Connect to"
                  value={target}
                  onChange={(e) => setTarget(e.target.value)}
                >
                  <option value="">Select step</option>
                  {nodes
                    .filter(
                      (n) => n.id !== node.id && !edges.some((e) => e.from === node.id && e.to === n.id),
                    )
                    .map((n) => (
                      <option key={n.id}>{n.id}</option>
                    ))}
                </select>
              </label>
              <Button size="sm" disabled={!target || edges.length >= 200} onClick={connect}>
                Connect
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => {
                  const rest = nodes.filter((n) => n.id !== node.id);
                  setValue("dag", {
                    ...dag,
                    nodes: rest,
                    edges: edges.filter((e) => e.from !== node.id && e.to !== node.id),
                  });
                  choose(rest[0]?.id);
                }}
              >
                Remove step
              </Button>
            </div>
            <Inspector
              node={node}
              update={(next) =>
                setValue(
                  "dag.nodes",
                  nodes.map((n) => (n.id === node.id ? next : n)),
                )
              }
              raw={raw}
              setRaw={(id, text) =>
                setRaw((r) => {
                  const next = new Map(r);
                  if (text === undefined) next.delete(id);
                  else next.set(id, text);
                  return next;
                })
              }
            />
            <p className="text-xs text-muted">
              Use <code>{"${steps.step1.output.text}"}</code> to reference an earlier result. Keep credentials
              out of workflow definitions.
            </p>
          </Panel>
        )}
      </div>
      {invalid.length > 0 && (
        <p role="alert" className="text-danger">
          Enter a JSON object for {invalid.join(", ")}.
        </p>
      )}
      {warning && (
        <p role="alert" className="text-danger">
          {warning}
        </p>
      )}
      <ActionFeedback error={validate.error ?? save.error} />
      {checked && <ValidationResult result={checked} />}
      <div className={row}>
        <Button variant="primary" disabled={!nodes.length || !!invalid.length} onClick={submit}>
          {validate.isPending
            ? "Validating…"
            : save.isPending
              ? "Saving…"
              : checked?.valid
                ? workflow
                  ? "Save new version"
                  : "Save disabled"
                : "Validate workflow"}
        </Button>
        <p className="text-xs text-muted">
          {workflow?.is_enabled
            ? "This workflow is enabled. Saving updates live triggers immediately."
            : "Enable from the library after reviewing."}
        </p>
      </div>
    </fieldset>
  );
}

export default function BuilderPage() {
  const { workflowId } = useParams(),
    [params] = useSearchParams();
  const token = params.get("draft");
  const draft = useQueryClient().getQueryData<Definition>(["draft", token]);
  const wf = useQuery({
    queryKey: ["automation", "workflow", workflowId],
    queryFn: () => api<Workflow>(`/workflows/${encodeURIComponent(workflowId ?? "")}`),
    enabled: !!workflowId,
  });
  return (
    <Page
      title="Workflow builder"
      subtitle="SCR-038 · Add steps, connect branches and validate with the tool registry"
      actions={
        <Link to="/automation" className={link}>
          Library
        </Link>
      }
    >
      {workflowId ? (
        <QueryState query={wf}>
          {(w) => <Editor key={w.id} initial={definitionSchema.parse(w)} workflow={w} />}
        </QueryState>
      ) : token && !draft ? (
        <p role="alert">
          Draft expired.{" "}
          <Link to="/automation/create-nl" className={link}>
            Generate again
          </Link>
        </p>
      ) : (
        <Editor key={token} initial={draft ?? blank} />
      )}
    </Page>
  );
}
