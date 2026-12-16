import { cn } from "@jarvis/ui";
import type { ToolExecution } from "@jarvis/shared-types";
import { useMutation, type UseMutationResult } from "@tanstack/react-query";
import { Hourglass } from "lucide-react";
import { Link } from "react-router";
import { api } from "../../lib/api-client";
import { approvalIdOf, errorText } from "../../lib/errors";

/** Run a registered tool through the same policy/approval pipeline the agent uses. */
export async function executeTool<T>(tool: string, args: Record<string, unknown>): Promise<T> {
  const r = await api<ToolExecution<T>>("/tools/execute", { method: "POST", json: { tool, args } });
  return r.result;
}

export function useTool<T, V = void>(
  tool: string,
  toArgs: (v: V) => Record<string, unknown>,
  onSuccess?: (data: T, v: V) => void,
): UseMutationResult<T, Error, V> {
  return useMutation<T, Error, V>({
    mutationFn: (v) => executeTool<T>(tool, toArgs(v)),
    onSuccess,
  });
}

const OPEN = "<untrusted_content>\n";
const CLOSE = "\n</untrusted_content>";

/** Drop the tool layer's <untrusted_content> envelope for display (the text stays untrusted). */
export function unwrapUntrusted(text: string): string {
  let t = text;
  if (t.startsWith(OPEN)) t = t.slice(OPEN.length);
  if (t.endsWith(CLOSE)) t = t.slice(0, -CLOSE.length);
  return t;
}

/**
 * Repository files, git output, logs, HTTP bodies and MCP output are untrusted:
 * shown verbatim as plain text in a focusable, scrollable block — never parsed as HTML/Markdown.
 */
export function UntrustedText({
  text,
  label,
  className,
}: {
  text: string;
  label: string;
  className?: string;
}) {
  return (
    <pre
      tabIndex={0}
      aria-label={label}
      data-untrusted
      className={cn(
        "max-h-[480px] overflow-auto rounded-lg border border-line bg-canvas p-3 font-mono text-xs leading-relaxed whitespace-pre-wrap break-all text-fg focus-visible:outline-2 focus-visible:outline-cyan",
        className,
      )}
    >
      {unwrapUntrusted(text)}
    </pre>
  );
}

/** Error / approval-required feedback for an action. Never auto-approves. */
export function ActionFeedback({ error }: { error: unknown }) {
  if (!error) return null;
  const approvalId = approvalIdOf(error);
  if (approvalId !== null)
    return (
      <div
        role="status"
        className="flex items-start gap-2 rounded-lg border border-warn/50 bg-warn/10 p-3 text-sm"
      >
        <Hourglass className="mt-0.5 size-4 shrink-0 text-warn" aria-hidden />
        <div>
          <p className="font-medium text-warn">Waiting for your approval</p>
          <p className="text-xs text-muted">
            This is a high-risk action, so it has not run. Review the exact arguments and approve or reject it
            in{" "}
            <Link to="/security/approvals" className="text-cyan underline">
              Security → Approvals
            </Link>
            ; it runs once if approved.
            {approvalId ? <span className="ml-1 font-mono">({approvalId})</span> : null}
          </p>
        </div>
      </div>
    );
  return (
    <p role="alert" className="text-xs break-words text-danger">
      {errorText(error)}
    </p>
  );
}

export function isLocalUrl(raw: string): boolean {
  try {
    const u = new URL(raw);
    return (
      (u.protocol === "http:" || u.protocol === "https:") &&
      ["127.0.0.1", "localhost", "[::1]"].includes(u.hostname)
    );
  } catch {
    return false;
  }
}
