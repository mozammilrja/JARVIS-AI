import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  ConfirmButton,
  Input,
  StatePanel,
  Tabs,
  Textarea,
} from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { CalendarEvent, CalendarEventCreate, IcsImportResult } from "@jarvis/shared-types";
import { CalendarDays, ChevronLeft, ChevronRight, MapPin, Pencil, Plus, Trash2, Upload } from "lucide-react";
import { useId, useRef, useState } from "react";
import { api } from "../../lib/api-client";
import { errorText } from "../../lib/errors";
import { fromLocalInput, toLocalInput } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";

type View = "day" | "week";

const MAX_ICS_BYTES = 1_500_000;

function startOfDay(d: Date): Date {
  const x = new Date(d);
  x.setHours(0, 0, 0, 0);
  return x;
}

function addDays(d: Date, n: number): Date {
  const x = new Date(d);
  x.setDate(x.getDate() + n);
  return x;
}

/** Monday-based week start. */
function startOfWeek(d: Date): Date {
  const x = startOfDay(d);
  return addDays(x, -((x.getDay() + 6) % 7));
}

function dayKey(d: Date): string {
  return `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`;
}

function timeLabel(e: CalendarEvent): string {
  if (e.all_day) return "All day";
  const fmt = (iso: string) => new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  return e.ends_at ? `${fmt(e.starts_at)} – ${fmt(e.ends_at)}` : fmt(e.starts_at);
}

function EventForm({
  initial,
  onSaved,
  onCancel,
}: {
  initial?: CalendarEvent;
  onSaved: () => void;
  onCancel?: () => void;
}) {
  const qc = useQueryClient();
  const id = useId();
  const [title, setTitle] = useState(initial?.title ?? "");
  const [allDay, setAllDay] = useState(initial?.all_day ?? false);
  const [starts, setStarts] = useState(initial ? toLocalInput(initial.starts_at) : "");
  const [ends, setEnds] = useState(initial ? toLocalInput(initial.ends_at) : "");
  const [location, setLocation] = useState(initial?.location ?? "");
  const [description, setDescription] = useState(initial?.description ?? "");
  const [err, setErr] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: (body: CalendarEventCreate) =>
      initial
        ? api<CalendarEvent>(`/productivity/calendar/${initial.id}`, { method: "PATCH", json: body })
        : api<CalendarEvent>("/productivity/calendar", { method: "POST", json: body }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["calendar"] });
      if (!initial) {
        setTitle("");
        setStarts("");
        setEnds("");
        setLocation("");
        setDescription("");
      }
      setErr(null);
      onSaved();
    },
    onError: (e) => setErr(errorText(e)),
  });
  return (
    <form
      aria-label={initial ? "Edit event" : "Add event"}
      className="flex flex-col gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        if (!title.trim()) return setErr("Give the event a title.");
        let startIso = fromLocalInput(starts);
        if (allDay && starts) startIso = fromLocalInput(`${starts.slice(0, 10)}T00:00`);
        if (!startIso) return setErr("Choose when the event starts.");
        const endIso = allDay ? null : fromLocalInput(ends);
        if (endIso && endIso < startIso) return setErr("The event cannot end before it starts.");
        save.mutate({
          title: title.trim(),
          starts_at: startIso,
          ends_at: endIso,
          all_day: allDay,
          location: location.trim() || null,
          description: description.trim(),
        });
      }}
    >
      <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-title`}>
        Title
        <Input id={`${id}-title`} value={title} maxLength={300} onChange={(e) => setTitle(e.target.value)} />
      </label>
      <div className="flex flex-wrap items-end gap-3">
        <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-start`}>
          Starts
          <Input
            id={`${id}-start`}
            type="datetime-local"
            className="w-52"
            value={starts}
            onChange={(e) => setStarts(e.target.value)}
          />
        </label>
        <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-end`}>
          Ends
          <Input
            id={`${id}-end`}
            type="datetime-local"
            className="w-52"
            value={ends}
            disabled={allDay}
            onChange={(e) => setEnds(e.target.value)}
          />
        </label>
        <label className="flex h-9 items-center gap-2 text-sm">
          <input type="checkbox" checked={allDay} onChange={(e) => setAllDay(e.target.checked)} />
          All day
        </label>
      </div>
      <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-loc`}>
        Location (optional)
        <Input
          id={`${id}-loc`}
          value={location}
          maxLength={300}
          onChange={(e) => setLocation(e.target.value)}
        />
      </label>
      <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-desc`}>
        Description (optional)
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
      <div className="flex gap-2">
        <Button type="submit" variant="primary" disabled={save.isPending}>
          {initial ? "Save event" : "Add event"}
        </Button>
        {onCancel ? (
          <Button type="button" variant="outline" onClick={onCancel}>
            Cancel
          </Button>
        ) : null}
      </div>
    </form>
  );
}

export function IcsImport() {
  const qc = useQueryClient();
  const id = useId();
  const fileRef = useRef<HTMLInputElement>(null);
  const [result, setResult] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const importIcs = useMutation({
    mutationFn: (ics: string) =>
      api<IcsImportResult>("/productivity/calendar/import", { method: "POST", json: { ics } }),
    onSuccess: (r) => {
      setErr(null);
      setResult(`Read ${r.parsed} events · ${r.inserted} added · ${r.updated} updated.`);
      void qc.invalidateQueries({ queryKey: ["calendar"] });
    },
    onError: (e) => setErr(errorText(e)),
  });
  async function onFile(file: File | undefined) {
    setResult(null);
    setErr(null);
    if (!file) return;
    if (file.size > MAX_ICS_BYTES) return setErr("That calendar file is too large (max 1.5 MB).");
    const text = await file.text();
    if (!text.includes("BEGIN:VCALENDAR")) return setErr("That file is not an iCalendar (.ics) file.");
    importIcs.mutate(text);
    if (fileRef.current) fileRef.current.value = "";
  }
  return (
    <div className="flex flex-col gap-2">
      <label htmlFor={`${id}-ics`} className="text-sm">
        Import an .ics calendar file
      </label>
      <input
        id={`${id}-ics`}
        ref={fileRef}
        type="file"
        accept=".ics,text/calendar"
        className="text-xs file:mr-3 file:rounded-lg file:border file:border-line file:bg-elevated file:px-3 file:py-1.5 file:text-fg"
        disabled={importIcs.isPending}
        onChange={(e) => void onFile(e.target.files?.[0])}
      />
      <p className="text-xs text-muted">
        <Upload className="mr-1 inline size-3" />
        Parsed locally by JARVIS; re-importing the same file updates existing events.
      </p>
      {result ? (
        <p role="status" className="text-xs text-ok">
          {result}
        </p>
      ) : null}
      {err ? (
        <p role="alert" className="text-xs text-danger">
          {err}
        </p>
      ) : null}
    </div>
  );
}

function EventItem({ e }: { e: CalendarEvent }) {
  const qc = useQueryClient();
  const [editing, setEditing] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const remove = useMutation({
    mutationFn: () => api(`/productivity/calendar/${e.id}`, { method: "DELETE" }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["calendar"] }),
    onError: (x) => setErr(errorText(x)),
  });
  if (editing)
    return (
      <li className="rounded-lg border border-cyan/40 p-3">
        <EventForm initial={e} onSaved={() => setEditing(false)} onCancel={() => setEditing(false)} />
      </li>
    );
  return (
    <li className="flex items-start gap-3 rounded-lg border border-line px-3 py-2">
      <span className="w-28 shrink-0 font-mono text-xs text-muted">{timeLabel(e)}</span>
      <div className="min-w-0 flex-1">
        <p className="text-sm">{e.title}</p>
        {e.location ? (
          <p className="flex items-center gap-1 text-xs text-muted">
            <MapPin className="size-3" /> {e.location}
          </p>
        ) : null}
        {e.description ? (
          <p className="mt-1 text-xs whitespace-pre-wrap text-muted">{e.description}</p>
        ) : null}
        {err ? (
          <p role="alert" className="text-xs text-danger">
            {err}
          </p>
        ) : null}
      </div>
      {e.source === "ics" ? <Badge>ics</Badge> : null}
      <Button size="icon" variant="ghost" aria-label={`Edit “${e.title}”`} onClick={() => setEditing(true)}>
        <Pencil />
      </Button>
      <ConfirmButton
        label={`Delete “${e.title}”`}
        icon={<Trash2 />}
        disabled={remove.isPending}
        onConfirm={() => remove.mutate()}
      />
    </li>
  );
}

export default function CalendarPage() {
  const [view, setView] = useState<View>("day");
  const [anchor, setAnchor] = useState(() => startOfDay(new Date()));
  const [showForm, setShowForm] = useState(false);
  const panelId = useId();
  const start = view === "day" ? anchor : startOfWeek(anchor);
  const days = view === "day" ? [start] : Array.from({ length: 7 }, (_, i) => addDays(start, i));
  const end = addDays(start, days.length);
  const startIso = start.toISOString();
  const endIso = end.toISOString();
  const events = useQuery({
    queryKey: keys.calendar(startIso, endIso),
    queryFn: () =>
      api<{ events: CalendarEvent[] }>(
        `/productivity/calendar?start=${encodeURIComponent(startIso)}&end=${encodeURIComponent(endIso)}`,
      ),
  });
  // An event spanning several days is listed on each visible day it touches.
  const byDay = new Map<string, CalendarEvent[]>();
  for (const e of events.data?.events ?? []) {
    const first = startOfDay(new Date(e.starts_at));
    const last = startOfDay(new Date(e.ends_at ?? e.starts_at));
    for (let d = first < start ? start : first; d <= last && d < end; d = addDays(d, 1)) {
      byDay.set(dayKey(d), [...(byDay.get(dayKey(d)) ?? []), e]);
    }
  }
  const step = view === "day" ? 1 : 7;
  const rangeLabel =
    view === "day"
      ? start.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long", year: "numeric" })
      : `${start.toLocaleDateString([], { day: "numeric", month: "short" })} – ${addDays(end, -1).toLocaleDateString([], { day: "numeric", month: "short", year: "numeric" })}`;

  return (
    <Page
      title="Calendar"
      subtitle="SCR-071 · local agenda; ICS import is optional and offline"
      actions={
        <Button variant="primary" size="sm" onClick={() => setShowForm((s) => !s)} aria-expanded={showForm}>
          <Plus /> New event
        </Button>
      }
    >
      {showForm ? (
        <Card>
          <CardHeader>
            <CardTitle>New event</CardTitle>
          </CardHeader>
          <CardContent>
            <EventForm onSaved={() => setShowForm(false)} onCancel={() => setShowForm(false)} />
          </CardContent>
        </Card>
      ) : null}
      <div className="flex flex-wrap items-center gap-3">
        <Tabs<View>
          label="Agenda range"
          controls={panelId}
          value={view}
          onChange={setView}
          tabs={[
            { id: "day", label: "Day" },
            { id: "week", label: "Week" },
          ]}
        />
        <div className="flex items-center gap-1">
          <Button
            size="icon"
            variant="ghost"
            aria-label="Previous"
            onClick={() => setAnchor(addDays(anchor, -step))}
          >
            <ChevronLeft />
          </Button>
          <Button size="sm" variant="outline" onClick={() => setAnchor(startOfDay(new Date()))}>
            Today
          </Button>
          <Button
            size="icon"
            variant="ghost"
            aria-label="Next"
            onClick={() => setAnchor(addDays(anchor, step))}
          >
            <ChevronRight />
          </Button>
        </div>
        <h2 className="text-sm font-semibold" aria-live="polite">
          {rangeLabel}
        </h2>
      </div>
      <div id={panelId} role="tabpanel">
        <QueryState query={events} rows={3}>
          {(d) =>
            d.events.length === 0 ? (
              <StatePanel
                icon={<CalendarDays />}
                title={view === "day" ? "No meetings scheduled today" : "Nothing scheduled this week"}
              />
            ) : (
              <div className="flex flex-col gap-4">
                {days.map((day) => {
                  const list = byDay.get(dayKey(day)) ?? [];
                  if (view === "week" && list.length === 0) return null;
                  return (
                    <section key={dayKey(day)} aria-label={day.toDateString()}>
                      {view === "week" ? (
                        <h3 className="mb-2 text-xs font-semibold tracking-wide text-muted uppercase">
                          {day.toLocaleDateString([], { weekday: "long", day: "numeric", month: "short" })}
                        </h3>
                      ) : null}
                      <ul className="flex flex-col gap-2">
                        {list.map((e) => (
                          <EventItem key={e.id} e={e} />
                        ))}
                      </ul>
                    </section>
                  );
                })}
              </div>
            )
          }
        </QueryState>
      </div>
      <Card>
        <CardContent>
          <IcsImport />
        </CardContent>
      </Card>
    </Page>
  );
}
