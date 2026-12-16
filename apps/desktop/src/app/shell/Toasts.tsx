import { cn } from "@jarvis/ui";
import { X } from "lucide-react";
import { useEffect } from "react";
import { useLive } from "../../stores/live";

export function Toasts() {
  const toasts = useLive((s) => s.toasts);
  const dismiss = useLive((s) => s.dismissToast);

  useEffect(() => {
    if (!toasts.length) return;
    const timers = toasts.map((t) => setTimeout(() => dismiss(t.id), t.tone === "danger" ? 12000 : 7000));
    return () => timers.forEach(clearTimeout);
  }, [toasts, dismiss]);

  return (
    <div
      aria-live="polite"
      className="pointer-events-none fixed right-4 bottom-4 z-50 flex w-80 flex-col gap-2"
    >
      {toasts.slice(-4).map((t) => (
        <div
          key={t.id}
          className={cn(
            "pointer-events-auto rounded-lg border bg-elevated p-3 shadow-lg",
            t.tone === "danger" ? "border-danger/50" : t.tone === "warn" ? "border-warn/50" : "border-line",
          )}
        >
          <div className="flex items-start justify-between gap-2">
            <p className="text-sm font-medium">{t.title}</p>
            <button aria-label="Dismiss" onClick={() => dismiss(t.id)} className="text-muted hover:text-fg">
              <X className="size-4" />
            </button>
          </div>
          {t.body ? <p className="mt-1 line-clamp-3 font-mono text-xs text-muted">{t.body}</p> : null}
        </div>
      ))}
    </div>
  );
}
