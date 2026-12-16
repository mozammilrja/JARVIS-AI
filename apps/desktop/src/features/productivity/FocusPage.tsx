import { Badge, Button, Card, CardContent, CardHeader, CardTitle, Input } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { FocusStatus } from "@jarvis/shared-types";
import { BellOff, Play, Square, Timer } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";
import { api } from "../../lib/api-client";
import { errorText } from "../../lib/errors";
import { formatDuration } from "../../lib/format";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";

const PRESETS = [
  { minutes: 25, label: "Pomodoro" },
  { minutes: 50, label: "Deep work" },
  { minutes: 90, label: "Flow block" },
];

/** Remaining seconds, ticking locally from the server's remaining_s at fetch time. */
function useCountdown(remainingAtFetch: number, fetchedAt: number): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  const elapsed = Math.max(0, now - fetchedAt) / 1000;
  return Math.max(0, Math.ceil(remainingAtFetch - elapsed));
}

export function ActiveFocus({
  status,
  fetchedAt,
  onStop,
  stopping,
  onElapsed,
}: {
  status: Extract<FocusStatus, { active: true }>;
  fetchedAt: number;
  onStop: () => void;
  stopping: boolean;
  onElapsed: () => void;
}) {
  const remaining = useCountdown(status.remaining_s, fetchedAt);
  const total = status.minutes * 60;
  const pct = total ? Math.round(((total - remaining) / total) * 100) : 100;
  const remainingMin = Math.ceil(remaining / 60);
  const fired = useRef(false);
  useEffect(() => {
    if (remaining === 0 && !fired.current) {
      fired.current = true;
      onElapsed();
    }
  }, [remaining, onElapsed]);
  // Polite milestone announcements: every 5 minutes and in the last minute — not every second.
  const milestone =
    remaining === 0
      ? "Focus session complete."
      : remaining <= 60
        ? "Less than a minute left."
        : `${Math.ceil(remainingMin / 5) * 5} minutes or less remaining.`;
  return (
    <Card className="border-cyan/40">
      <CardContent className="flex flex-col items-center gap-4 py-8">
        <p className="text-sm text-muted">{status.label}</p>
        <p
          role="timer"
          aria-label="Time remaining"
          className="font-mono text-6xl tracking-tight tabular-nums"
        >
          {formatDuration(remaining)}
        </p>
        <span className="sr-only" aria-live="polite">
          {milestone}
        </span>
        <div
          role="progressbar"
          aria-label="Focus session progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={pct}
          className="h-2 w-full max-w-md overflow-hidden rounded-full bg-elevated"
        >
          <div className="h-full bg-cyan transition-[width] duration-1000" style={{ width: `${pct}%` }} />
        </div>
        <div className="flex flex-wrap items-center justify-center gap-2">
          <Badge tone="cyan">{status.minutes} min</Badge>
          {status.mute_notifications ? (
            <Badge tone={status.system_dnd ? "ok" : "warn"}>
              <BellOff className="size-3" />
              {status.system_dnd ? "do not disturb on" : "reminders muted · system DND unavailable"}
            </Badge>
          ) : null}
        </div>
        <Button variant="outline" onClick={onStop} disabled={stopping}>
          <Square /> End session
        </Button>
        <p className="text-xs text-muted">Critical approvals and Emergency Stop always break through.</p>
      </CardContent>
    </Card>
  );
}

function StartFocus({
  onStart,
  pending,
}: {
  onStart: (minutes: number, label: string, mute: boolean) => void;
  pending: boolean;
}) {
  const id = useId();
  const [minutes, setMinutes] = useState("25");
  const [label, setLabel] = useState("Focus");
  const [mute, setMute] = useState(true);
  const [err, setErr] = useState<string | null>(null);
  function start(m: number, l: string) {
    if (!Number.isInteger(m) || m < 1 || m > 240) return setErr("Choose between 1 and 240 minutes.");
    setErr(null);
    onStart(m, l.trim() || "Focus", mute);
  }
  return (
    <Card>
      <CardHeader>
        <CardTitle>Start a focus block</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <div className="flex flex-wrap gap-2" role="group" aria-label="Focus presets">
          {PRESETS.map((p) => (
            <Button
              key={p.minutes}
              variant="secondary"
              disabled={pending}
              onClick={() => start(p.minutes, p.label)}
            >
              <Timer /> {p.label} · {p.minutes}m
            </Button>
          ))}
        </div>
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            start(Number.parseInt(minutes, 10), label);
          }}
        >
          <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-label`}>
            Label
            <Input
              id={`${id}-label`}
              value={label}
              maxLength={100}
              onChange={(e) => setLabel(e.target.value)}
            />
          </label>
          <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-min`}>
            Minutes
            <Input
              id={`${id}-min`}
              type="number"
              min={1}
              max={240}
              className="w-24"
              value={minutes}
              onChange={(e) => setMinutes(e.target.value)}
            />
          </label>
          <label className="flex h-9 items-center gap-2 text-sm">
            <input type="checkbox" checked={mute} onChange={(e) => setMute(e.target.checked)} />
            Mute notifications (GNOME do-not-disturb)
          </label>
          <Button type="submit" variant="primary" disabled={pending}>
            <Play /> Start
          </Button>
        </form>
        {err ? (
          <p role="alert" className="text-xs text-danger">
            {err}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}

export default function FocusPage() {
  const qc = useQueryClient();
  const [err, setErr] = useState<string | null>(null);
  const focus = useQuery({ queryKey: keys.focus, queryFn: () => api<FocusStatus>("/productivity/focus") });
  const onDone = {
    onSuccess: (s: FocusStatus) => {
      setErr(null);
      qc.setQueryData(keys.focus, s);
      void qc.invalidateQueries({ queryKey: keys.focus });
    },
    onError: (e: unknown) => setErr(errorText(e)),
  };
  const start = useMutation({
    mutationFn: (b: { minutes: number; label: string; mute_notifications: boolean }) =>
      api<FocusStatus>("/productivity/focus", { method: "POST", json: b }),
    ...onDone,
  });
  const stop = useMutation({
    mutationFn: () => api<FocusStatus>("/productivity/focus", { method: "DELETE" }),
    ...onDone,
  });
  const refetch = focus.refetch;
  return (
    <Page title="Focus mode" subtitle="SCR-076 · distraction-free timer with desktop do-not-disturb">
      {err ? (
        <p role="alert" className="text-xs text-danger">
          {err}
        </p>
      ) : null}
      <QueryState query={focus} rows={2}>
        {(s) =>
          s.active ? (
            <ActiveFocus
              key={s.started_at}
              status={s}
              fetchedAt={focus.dataUpdatedAt}
              stopping={stop.isPending}
              onStop={() => stop.mutate()}
              onElapsed={() => void refetch()}
            />
          ) : (
            <StartFocus
              pending={start.isPending}
              onStart={(minutes, label, mute) => start.mutate({ minutes, label, mute_notifications: mute })}
            />
          )
        }
      </QueryState>
    </Page>
  );
}
