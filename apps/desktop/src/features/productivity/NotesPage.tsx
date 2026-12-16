import { Badge, Button, Card, cn, ConfirmButton, Input, StatePanel, Textarea } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { Note, NoteCreate } from "@jarvis/shared-types";
import { NotebookPen, Pin, Plus, Search, Trash2 } from "lucide-react";
import { useId, useState } from "react";
import { api } from "../../lib/api-client";
import { errorText } from "../../lib/errors";
import { formatRelative } from "../../lib/format";
import { keys } from "../../lib/query";
import { QueryState } from "../../app/shell/QueryState";
import { Markdown } from "../chat/Markdown";

function parseTags(raw: string): string[] {
  return [
    ...new Set(
      raw
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean),
    ),
  ]
    .slice(0, 20)
    .map((t) => t.slice(0, 40));
}

function NoteEditor({ note, onDeleted }: { note: Note; onDeleted: () => void }) {
  const qc = useQueryClient();
  const id = useId();
  const [title, setTitle] = useState(note.title);
  const [body, setBody] = useState(note.markdown_body);
  const [tags, setTags] = useState(note.tags.join(", "));
  const [preview, setPreview] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const dirty = title !== note.title || body !== note.markdown_body || tags !== note.tags.join(", ");
  const invalidate = () => qc.invalidateQueries({ queryKey: ["notes"] });
  const save = useMutation({
    mutationFn: (p: Partial<NoteCreate>) =>
      api<Note>(`/productivity/notes/${note.id}`, { method: "PATCH", json: p }),
    onSuccess: () => {
      setErr(null);
      setMsg("Saved · re-indexed for search");
      void invalidate();
    },
    onError: (e) => {
      setMsg(null);
      setErr(errorText(e));
    },
  });
  const remove = useMutation({
    mutationFn: () => api(`/productivity/notes/${note.id}`, { method: "DELETE" }),
    onSuccess: () => {
      void invalidate();
      onDeleted();
    },
    onError: (e) => setErr(errorText(e)),
  });
  return (
    <form
      aria-label="Edit note"
      className="flex min-w-0 flex-1 flex-col gap-3 p-4"
      onSubmit={(e) => {
        e.preventDefault();
        if (!title.trim()) return setErr("A note needs a title.");
        save.mutate({ title: title.trim(), markdown_body: body, tags: parseTags(tags) });
      }}
    >
      <div className="flex items-center gap-2">
        <label htmlFor={`${id}-title`} className="sr-only">
          Title
        </label>
        <Input
          id={`${id}-title`}
          className="text-base font-semibold"
          value={title}
          maxLength={300}
          onChange={(e) => setTitle(e.target.value)}
        />
        <Button
          type="button"
          size="icon"
          variant="ghost"
          aria-label={note.is_pinned ? "Unpin note" : "Pin note"}
          aria-pressed={note.is_pinned}
          onClick={() => save.mutate({ is_pinned: !note.is_pinned })}
        >
          <Pin className={note.is_pinned ? "text-cyan" : undefined} />
        </Button>
        <ConfirmButton
          label="Delete note"
          icon={<Trash2 />}
          disabled={remove.isPending}
          onConfirm={() => remove.mutate()}
        />
      </div>
      <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-tags`}>
        Tags (comma separated)
        <Input id={`${id}-tags`} value={tags} onChange={(e) => setTags(e.target.value)} />
      </label>
      <div className="flex items-center gap-1" role="group" aria-label="Editor mode">
        <Button
          type="button"
          size="sm"
          variant={preview ? "ghost" : "secondary"}
          aria-pressed={!preview}
          onClick={() => setPreview(false)}
        >
          Write
        </Button>
        <Button
          type="button"
          size="sm"
          variant={preview ? "secondary" : "ghost"}
          aria-pressed={preview}
          onClick={() => setPreview(true)}
        >
          Preview
        </Button>
      </div>
      {preview ? (
        <div className="min-h-64 rounded-lg border border-line bg-canvas p-4">
          {body.trim() ? <Markdown text={body} /> : <p className="text-sm text-muted">Nothing to preview.</p>}
        </div>
      ) : (
        <>
          <label htmlFor={`${id}-body`} className="sr-only">
            Markdown body
          </label>
          <Textarea
            id={`${id}-body`}
            className="min-h-64 flex-1 font-mono text-[13px]"
            value={body}
            maxLength={200_000}
            onChange={(e) => setBody(e.target.value)}
            onKeyDown={(e) => {
              if ((e.ctrlKey || e.metaKey) && e.key === "s") {
                e.preventDefault();
                e.currentTarget.form?.requestSubmit();
              }
            }}
            placeholder="Write in Markdown… (Ctrl+S to save)"
          />
        </>
      )}
      {err ? (
        <p role="alert" className="text-xs text-danger">
          {err}
        </p>
      ) : null}
      <div className="flex items-center gap-3">
        <Button type="submit" variant="primary" disabled={save.isPending || !dirty}>
          Save
        </Button>
        <span role="status" className="text-xs text-muted">
          {dirty ? "Unsaved changes" : msg}
        </span>
      </div>
    </form>
  );
}

export default function NotesPage() {
  const qc = useQueryClient();
  const [q, setQ] = useState("");
  const [selected, setSelected] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const notes = useQuery({
    queryKey: keys.notes(q),
    queryFn: () =>
      api<{ notes: Note[] }>(`/productivity/notes${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ""}`),
  });
  const create = useMutation({
    mutationFn: () =>
      api<Note>("/productivity/notes", {
        method: "POST",
        json: { title: "Untitled note", markdown_body: "" },
      }),
    onSuccess: (n) => {
      setErr(null);
      setQ("");
      setSelected(n.id);
      void qc.invalidateQueries({ queryKey: ["notes"] });
    },
    onError: (e) => setErr(errorText(e)),
  });
  const list = notes.data?.notes ?? [];
  const current = list.find((n) => n.id === selected) ?? null;

  return (
    <div className="flex h-full">
      <aside className="flex w-72 shrink-0 flex-col border-r border-line bg-surface" aria-label="Notes">
        <div className="flex gap-2 p-3">
          <div className="relative flex-1">
            <Search className="absolute top-2.5 left-2.5 size-4 text-muted" />
            <Input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search notes"
              className="pl-8"
              aria-label="Search notes"
              maxLength={200}
            />
          </div>
          <Button
            size="icon"
            variant="primary"
            aria-label="New note"
            onClick={() => create.mutate()}
            disabled={create.isPending}
          >
            <Plus />
          </Button>
        </div>
        {err ? (
          <p role="alert" className="px-3 text-xs text-danger">
            {err}
          </p>
        ) : null}
        <div className="flex-1 overflow-y-auto px-2 pb-2">
          <QueryState query={notes} rows={5}>
            {(d) =>
              d.notes.length === 0 ? (
                <p className="p-4 text-center text-sm text-muted">
                  {q ? "No matching notes." : "No notes yet."}
                </p>
              ) : (
                <ul className="flex flex-col gap-0.5">
                  {d.notes.map((n) => (
                    <li key={n.id}>
                      <button
                        onClick={() => setSelected(n.id)}
                        aria-current={n.id === selected ? "true" : undefined}
                        className={cn(
                          "flex w-full flex-col gap-0.5 rounded-lg px-2.5 py-2 text-left",
                          n.id === selected
                            ? "bg-cyan/10 text-fg"
                            : "text-muted hover:bg-elevated hover:text-fg",
                        )}
                      >
                        <span className="flex items-center gap-1.5 text-sm">
                          {n.is_pinned ? <Pin className="size-3 shrink-0 text-cyan" /> : null}
                          <span className="flex-1 truncate">{n.title}</span>
                        </span>
                        <span className="flex items-center gap-1">
                          {n.tags.slice(0, 3).map((t) => (
                            <Badge key={t}>{t}</Badge>
                          ))}
                          <span className="ml-auto font-mono text-[10px]">
                            {formatRelative(n.updated_at)}
                          </span>
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              )
            }
          </QueryState>
        </div>
        <p className="border-t border-line p-3 text-xs text-muted">
          SCR-073 · notes are indexed into your local knowledge base automatically, so JARVIS can cite them.
        </p>
      </aside>
      {current ? (
        <Card className="m-4 flex min-w-0 flex-1 overflow-y-auto">
          <NoteEditor key={current.id} note={current} onDeleted={() => setSelected(null)} />
        </Card>
      ) : (
        <div className="flex flex-1 items-center justify-center p-8">
          <StatePanel
            icon={<NotebookPen />}
            title={list.length ? "Select a note" : "Create your first Markdown note"}
            action={
              <Button variant="primary" onClick={() => create.mutate()} disabled={create.isPending}>
                <Plus /> New note
              </Button>
            }
          />
        </div>
      )}
    </div>
  );
}
