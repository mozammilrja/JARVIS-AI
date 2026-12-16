import { cn } from "@jarvis/ui";
import { Search } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { NAV } from "./nav";

/** SCR-088 Command Palette: Ctrl+K (in-app). See GAP-ANALYSIS: Ctrl+Space is reserved for push-to-talk/IME. */
export function CommandPalette() {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [idx, setIdx] = useState(0);
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((o) => !o);
        setQ("");
        setIdx(0);
      } else if (e.key === "Escape") {
        setOpen(false);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  const results = useMemo(() => {
    const s = q.trim().toLowerCase();
    return NAV.filter((n) => !s || n.label.toLowerCase().includes(s) || n.section.toLowerCase().includes(s));
  }, [q]);

  if (!open) return null;

  function go(i: number) {
    const item = results[i];
    if (!item) return;
    navigate(item.to);
    setOpen(false);
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-canvas/70 pt-[15vh]"
      onClick={() => setOpen(false)}
    >
      <div
        role="dialog"
        aria-label="Command palette"
        className="w-[560px] overflow-hidden rounded-xl border border-line bg-elevated shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 border-b border-line px-3">
          <Search className="size-4 text-muted" />
          <input
            ref={inputRef}
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              setIdx(0);
            }}
            onKeyDown={(e) => {
              if (e.key === "ArrowDown") setIdx((i) => Math.min(i + 1, results.length - 1));
              if (e.key === "ArrowUp") setIdx((i) => Math.max(i - 1, 0));
              if (e.key === "Enter") go(idx);
            }}
            placeholder="Go to…"
            className="h-12 flex-1 bg-transparent text-sm outline-none placeholder:text-muted"
          />
          <kbd className="font-mono text-[10px] text-muted">ESC</kbd>
        </div>
        <ul role="listbox" className="max-h-80 overflow-y-auto p-1">
          {results.map((r, i) => (
            <li
              key={r.to}
              role="option"
              aria-selected={i === idx}
              onMouseEnter={() => setIdx(i)}
              onClick={() => go(i)}
              className={cn(
                "flex cursor-pointer items-center gap-3 rounded-lg px-3 py-2 text-sm",
                i === idx ? "bg-cyan/10 text-fg" : "text-muted",
              )}
            >
              <r.icon className="size-4" />
              <span className="flex-1">{r.label}</span>
              <span className="font-mono text-[10px] text-muted">{r.section}</span>
            </li>
          ))}
          {results.length === 0 ? (
            <li className="px-3 py-6 text-center text-sm text-muted">No matches</li>
          ) : null}
        </ul>
      </div>
    </div>
  );
}
