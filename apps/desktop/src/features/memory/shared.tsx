import { Badge, Button, Input } from "@jarvis/ui";
import type { MatchSource, MemoryType } from "@jarvis/shared-types";
import { AlertTriangle } from "lucide-react";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";

export const MEMORY_TYPES: { id: MemoryType; label: string; hint: string }[] = [
  { id: "working", label: "Working", hint: "short-lived context for the current task" },
  { id: "episodic", label: "Episodic", hint: "what happened — conversation summaries and events" },
  { id: "semantic", label: "Semantic", hint: "facts and preferences about you" },
  { id: "procedural", label: "Procedural", hint: "how you like things done" },
];

const MATCH_LABEL: Record<MatchSource, string> = {
  fts: "Keyword (FTS)",
  vector: "Semantic (vector)",
};

/** Which retrieval legs matched a hit — text labels, not colour alone (SCR-060 a11y). */
export function MatchBadges({ matchedBy, score }: { matchedBy: MatchSource[]; score: number }) {
  return (
    <span className="flex flex-wrap items-center gap-1">
      {matchedBy.map((m) => (
        <Badge key={m} tone={m === "vector" ? "cyan" : "ok"}>
          {MATCH_LABEL[m]}
        </Badge>
      ))}
      <span className="font-mono text-[11px] text-muted" title="Reciprocal-rank-fusion score">
        score {score.toFixed(4)}
      </span>
    </span>
  );
}

export { errorText } from "../../lib/errors";

export function downloadText(filename: string, text: string, mime: string) {
  const url = URL.createObjectURL(new Blob([text], { type: mime }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

/**
 * Critical action gate (POL-14): the confirm button stays disabled until the user
 * types the exact confirmation word.
 */
export function TypedConfirmDialog({
  title,
  description,
  word,
  actionLabel,
  pending,
  error,
  onConfirm,
  onClose,
}: {
  title: string;
  description: ReactNode;
  word: string;
  actionLabel: string;
  pending: boolean;
  error: string | null;
  onConfirm: () => void;
  onClose: () => void;
}) {
  const [typed, setTyped] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const titleId = useId();
  const descId = useId();
  const inputId = useId();
  const matches = typed === word;

  useEffect(() => {
    const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    inputRef.current?.focus();
    return () => previous?.focus();
  }, []);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-canvas/70 p-4"
      onClick={onClose}
      onKeyDown={(e) => {
        if (e.key === "Escape") onClose();
      }}
    >
      <div
        role="alertdialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={descId}
        className="w-[440px] rounded-xl border border-danger/50 bg-elevated p-5 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 text-danger">
          <AlertTriangle className="size-5" />
          <h2 id={titleId} className="text-base font-semibold">
            {title}
          </h2>
        </div>
        <div id={descId} className="mt-2 text-sm text-muted">
          {description}
        </div>
        <form
          className="mt-4 flex flex-col gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            if (matches && !pending) onConfirm();
          }}
        >
          <label htmlFor={inputId} className="text-sm">
            Type <span className="font-mono font-semibold text-fg">{word}</span> to confirm
          </label>
          <Input
            id={inputId}
            ref={inputRef}
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            autoComplete="off"
            spellCheck={false}
          />
          {error ? (
            <p role="alert" className="text-xs text-danger">
              {error}
            </p>
          ) : null}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" variant="danger" disabled={!matches || pending}>
              {actionLabel}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
