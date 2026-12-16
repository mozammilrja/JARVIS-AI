import {
  Badge,
  Button,
  Card,
  CardContent,
  cn,
  ConfirmButton,
  Input,
  StatePanel,
  Tabs,
  Textarea,
} from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { Task, TaskCreate, TaskPatch, TaskStatus } from "@jarvis/shared-types";
import { AlarmClock, ListTodo, Play, Plus, Trash2 } from "lucide-react";
import { useId, useState } from "react";
import { api } from "../../lib/api-client";
import { errorText } from "../../lib/errors";
import { formatDateTime, fromLocalInput } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";

type Filter = TaskStatus | "all";

export const PRIORITIES: { value: number; label: string; tone: "danger" | "warn" | "cyan" | "neutral" }[] = [
  { value: 1, label: "P1 · urgent", tone: "danger" },
  { value: 2, label: "P2 · high", tone: "warn" },
  { value: 3, label: "P3 · normal", tone: "cyan" },
  { value: 4, label: "P4 · low", tone: "neutral" },
];

const STATUS_LABEL: Record<TaskStatus, string> = {
  todo: "To do",
  in_progress: "In progress",
  snoozed: "Snoozed",
  done: "Done",
};

const selectClass = "h-9 rounded-lg border border-line bg-canvas px-2 text-sm";

function snoozeUntil(choice: string): string {
  const d = new Date();
  if (choice === "1h") d.setHours(d.getHours() + 1);
  else if (choice === "3h") d.setHours(d.getHours() + 3);
  else {
    d.setDate(d.getDate() + 1);
    d.setHours(9, 0, 0, 0);
  }
  return d.toISOString();
}

function QuickAdd() {
  const qc = useQueryClient();
  const id = useId();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState(2);
  const [due, setDue] = useState("");
  const [remind, setRemind] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const create = useMutation({
    mutationFn: (body: TaskCreate) => api<Task>("/productivity/tasks", { method: "POST", json: body }),
    onSuccess: () => {
      setTitle("");
      setDescription("");
      setDue("");
      setRemind("");
      setErr(null);
      void qc.invalidateQueries({ queryKey: ["tasks"] });
    },
    onError: (e) => setErr(errorText(e)),
  });
  return (
    <Card>
      <CardContent>
        <form
          aria-label="Add task"
          className="flex flex-col gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            if (!title.trim()) return setErr("Give the task a title.");
            const body: TaskCreate = { title: title.trim(), priority };
            if (description.trim()) body.description = description.trim();
            const dueIso = fromLocalInput(due);
            const remindIso = fromLocalInput(remind);
            if (dueIso) body.due_at = dueIso;
            if (remindIso) body.remind_at = remindIso;
            create.mutate(body);
          }}
        >
          <div className="flex flex-wrap items-end gap-2">
            <label className="flex min-w-64 flex-1 flex-col gap-1 text-sm" htmlFor={`${id}-title`}>
              New task
              <Input
                id={`${id}-title`}
                value={title}
                maxLength={300}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="What needs doing?"
              />
            </label>
            <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-prio`}>
              Priority
              <select
                id={`${id}-prio`}
                className={selectClass}
                value={priority}
                onChange={(e) => setPriority(Number(e.target.value))}
              >
                {PRIORITIES.map((p) => (
                  <option key={p.value} value={p.value}>
                    {p.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-due`}>
              Due
              <Input
                id={`${id}-due`}
                type="datetime-local"
                className="w-52"
                value={due}
                onChange={(e) => setDue(e.target.value)}
              />
            </label>
            <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-remind`}>
              Remind me
              <Input
                id={`${id}-remind`}
                type="datetime-local"
                className="w-52"
                value={remind}
                onChange={(e) => setRemind(e.target.value)}
              />
            </label>
            <Button type="submit" variant="primary" disabled={create.isPending}>
              <Plus /> Add task
            </Button>
          </div>
          <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-desc`}>
            Notes (optional)
            <Textarea
              id={`${id}-desc`}
              rows={2}
              maxLength={4000}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </label>
          {err ? (
            <p role="alert" className="text-xs text-danger">
              {err}
            </p>
          ) : null}
        </form>
      </CardContent>
    </Card>
  );
}

function TaskRow({ t }: { t: Task }) {
  const qc = useQueryClient();
  const [err, setErr] = useState<string | null>(null);
  const [renderedAt] = useState(Date.now);
  const done = t.status === "done";
  const overdue = !done && t.due_at !== null && new Date(t.due_at).getTime() < renderedAt;
  const prio = PRIORITIES.find((p) => p.value === t.priority);
  const invalidate = () => qc.invalidateQueries({ queryKey: ["tasks"] });
  const patch = useMutation({
    mutationFn: (p: TaskPatch) => api<Task>(`/productivity/tasks/${t.id}`, { method: "PATCH", json: p }),
    onSuccess: () => void invalidate(),
    onError: (e) => setErr(errorText(e)),
  });
  const remove = useMutation({
    mutationFn: () => api(`/productivity/tasks/${t.id}`, { method: "DELETE" }),
    onSuccess: () => void invalidate(),
    onError: (e) => setErr(errorText(e)),
  });
  const busy = patch.isPending || remove.isPending;
  return (
    <li className="flex items-start gap-3 px-4 py-3">
      <input
        type="checkbox"
        className="mt-1 size-4 accent-cyan"
        checked={done}
        disabled={busy}
        aria-label={`Mark “${t.title}” ${done ? "not done" : "complete"}`}
        onChange={(e) => patch.mutate({ status: e.target.checked ? "done" : "todo" })}
      />
      <div className="min-w-0 flex-1">
        <p className={cn("text-sm", done && "text-muted line-through")}>{t.title}</p>
        {t.description ? (
          <p className="mt-0.5 text-xs whitespace-pre-wrap text-muted">{t.description}</p>
        ) : null}
        <div className="mt-1 flex flex-wrap items-center gap-1.5">
          {prio ? <Badge tone={prio.tone}>{prio.label}</Badge> : null}
          {t.status !== "todo" && !done ? <Badge tone="cyan">{STATUS_LABEL[t.status]}</Badge> : null}
          {overdue ? <Badge tone="danger">overdue</Badge> : null}
          {t.due_at ? <span className="text-xs text-muted">due {formatDateTime(t.due_at)}</span> : null}
          {t.remind_at && !t.reminded_at ? (
            <span className="inline-flex items-center gap-1 text-xs text-muted">
              <AlarmClock className="size-3" /> {formatDateTime(t.remind_at)}
            </span>
          ) : null}
        </div>
        {err ? (
          <p role="alert" className="mt-1 text-xs text-danger">
            {err}
          </p>
        ) : null}
      </div>
      {!done ? (
        <div className="flex items-center gap-1">
          {t.status !== "in_progress" ? (
            <Button
              size="sm"
              variant="ghost"
              disabled={busy}
              onClick={() => patch.mutate({ status: "in_progress" })}
            >
              <Play /> Start
            </Button>
          ) : null}
          <select
            aria-label={`Snooze “${t.title}”`}
            className="h-8 rounded-lg border border-line bg-canvas px-2 text-xs"
            value=""
            disabled={busy}
            onChange={(e) => {
              if (e.target.value) patch.mutate({ status: "snoozed", remind_at: snoozeUntil(e.target.value) });
            }}
          >
            <option value="">Snooze…</option>
            <option value="1h">1 hour</option>
            <option value="3h">3 hours</option>
            <option value="tomorrow">Tomorrow 09:00</option>
          </select>
        </div>
      ) : null}
      <ConfirmButton
        label={`Delete “${t.title}”`}
        icon={<Trash2 />}
        disabled={busy}
        onConfirm={() => remove.mutate()}
      />
    </li>
  );
}

export default function TasksPage() {
  const [filter, setFilter] = useState<Filter>("all");
  const panelId = useId();
  const tasks = useQuery({
    queryKey: keys.tasks(filter),
    queryFn: () =>
      api<{ tasks: Task[] }>(`/productivity/tasks${filter === "all" ? "" : `?status=${filter}`}`),
  });
  return (
    <Page title="Tasks & reminders" subtitle="SCR-072 · local tasks with desktop reminders">
      <QuickAdd />
      <Tabs<Filter>
        label="Task status"
        controls={panelId}
        value={filter}
        onChange={setFilter}
        tabs={[
          { id: "all", label: "All" },
          ...(Object.keys(STATUS_LABEL) as TaskStatus[]).map((s) => ({ id: s, label: STATUS_LABEL[s] })),
        ]}
      />
      <div id={panelId} role="tabpanel">
        <QueryState query={tasks} rows={4}>
          {(d) =>
            d.tasks.length === 0 ? (
              <StatePanel
                icon={<ListTodo />}
                title={
                  filter === "all"
                    ? "No tasks — create one above"
                    : `No ${STATUS_LABEL[filter].toLowerCase()} tasks`
                }
              />
            ) : (
              <Card>
                <ul className="divide-y divide-line/50" aria-label="Tasks">
                  {d.tasks.map((t) => (
                    <TaskRow key={t.id} t={t} />
                  ))}
                </ul>
              </Card>
            )
          }
        </QueryState>
      </div>
    </Page>
  );
}
