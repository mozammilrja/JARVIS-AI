import { Badge, cn } from "@jarvis/ui";
import type { Message } from "@jarvis/shared-types";
import { Wrench } from "lucide-react";
import { Markdown } from "./Markdown";

function ToolResult({ m }: { m: Message }) {
  let parsed: { ok?: boolean; status?: string; error?: string; message?: string } = {};
  try {
    parsed = JSON.parse(m.content) as typeof parsed;
  } catch {
    /* non-JSON tool output is shown raw */
  }
  const tone = parsed.ok ? "ok" : parsed.status === "approval_required" ? "warn" : "danger";
  const label = parsed.ok ? "ok" : (parsed.status ?? parsed.error ?? "error");
  return (
    <details className="rounded-lg border border-line bg-canvas/60 px-3 py-2 text-xs">
      <summary className="flex cursor-pointer items-center gap-2 text-muted">
        <Wrench className="size-3.5" />
        <span className="font-mono">{m.tool_call_id}</span>
        <Badge tone={tone}>{label}</Badge>
        {parsed.status === "approval_required" ? (
          <span className="text-warn">waiting in Approvals</span>
        ) : null}
      </summary>
      <pre className="mt-2 max-h-64 overflow-auto font-mono whitespace-pre-wrap text-muted">{m.content}</pre>
    </details>
  );
}

export function MessageView({ m }: { m: Message }) {
  if (m.role === "tool") return <ToolResult m={m} />;
  if (m.role === "assistant" && !m.content && m.tool_calls?.length) {
    return (
      <p className="font-mono text-xs text-muted">
        → calling {m.tool_calls.map((t) => t.function.name).join(", ")}
      </p>
    );
  }
  const user = m.role === "user";
  return (
    <div className={cn("flex", user ? "justify-end" : "justify-start")}>
      <div
        className={cn(
          "max-w-[78%] rounded-xl px-4 py-2.5",
          user ? "bg-cyan/12 border border-cyan/25" : "border border-line bg-surface",
          m.status === "error" && "border-danger/50",
        )}
      >
        {user ? <p className="text-sm whitespace-pre-wrap">{m.content}</p> : <Markdown text={m.content} />}
        {!user && (m.status !== "completed" || m.model_used) ? (
          <p className="mt-1.5 flex gap-2 font-mono text-[10px] text-muted">
            {m.model_used ? <span>{m.model_used}</span> : null}
            {m.completion_tokens ? <span>{m.completion_tokens} tok</span> : null}
            {m.status !== "completed" ? (
              <span className={m.status === "error" ? "text-danger" : "text-warn"}>{m.status}</span>
            ) : null}
          </p>
        ) : null}
      </div>
    </div>
  );
}
