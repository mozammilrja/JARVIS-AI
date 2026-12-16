import type { ReactNode } from "react";
import { cn } from "./cn";

/** Mandatory Loading / Empty / Error / Permission states (UI-008). */
export function Spinner({ className }: { className?: string }) {
  return (
    <span
      role="status"
      aria-label="Loading"
      className={cn(
        "inline-block size-4 animate-spin rounded-full border-2 border-cyan/30 border-t-cyan",
        className,
      )}
    />
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden className={cn("animate-pulse rounded-md bg-elevated", className)} />;
}

interface StateProps {
  icon?: ReactNode;
  title: string;
  description?: ReactNode;
  action?: ReactNode;
  tone?: "neutral" | "danger" | "warn";
  className?: string;
}

export function StatePanel({ icon, title, description, action, tone = "neutral", className }: StateProps) {
  return (
    <div
      role={tone === "danger" ? "alert" : undefined}
      className={cn(
        "flex flex-col items-center justify-center gap-2 rounded-xl border border-dashed px-6 py-10 text-center",
        tone === "danger" ? "border-danger/40" : tone === "warn" ? "border-warn/40" : "border-line",
        className,
      )}
    >
      {icon ? (
        <div className={cn("text-muted [&_svg]:size-6", tone === "danger" && "text-danger")}>{icon}</div>
      ) : null}
      <p className="text-sm font-medium text-fg">{title}</p>
      {description ? <div className="max-w-md text-sm text-muted">{description}</div> : null}
      {action ? <div className="mt-2">{action}</div> : null}
    </div>
  );
}
