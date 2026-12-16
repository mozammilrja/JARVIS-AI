import { useState, type ReactNode } from "react";
import { Button } from "./button";

/**
 * Two-step destructive action: the first press reveals an explicit confirm/cancel pair,
 * so a stray click or Enter never deletes anything on its own.
 */
export function ConfirmButton({
  label,
  confirmLabel = "Delete",
  prompt,
  icon,
  disabled,
  onConfirm,
}: {
  /** Accessible name of the initial (usually icon-only) trigger. */
  label: string;
  confirmLabel?: string;
  prompt?: ReactNode;
  icon: ReactNode;
  disabled?: boolean;
  onConfirm: () => void;
}) {
  const [armed, setArmed] = useState(false);
  if (!armed)
    return (
      <Button
        size="icon"
        variant="ghost"
        aria-label={label}
        disabled={disabled}
        onClick={() => setArmed(true)}
      >
        {icon}
      </Button>
    );
  return (
    <span className="inline-flex items-center gap-1" role="group" aria-label={label}>
      {prompt ? <span className="text-xs text-danger">{prompt}</span> : null}
      <Button
        size="sm"
        variant="danger"
        disabled={disabled}
        onClick={() => {
          setArmed(false);
          onConfirm();
        }}
      >
        {confirmLabel}
      </Button>
      <Button size="sm" variant="outline" onClick={() => setArmed(false)}>
        Cancel
      </Button>
    </span>
  );
}
