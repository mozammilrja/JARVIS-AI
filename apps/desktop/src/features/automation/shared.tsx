import { Badge, Button, Card, CardContent, ConfirmDialog, riskTone } from "@jarvis/ui";
import { useMutation } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { api } from "../../lib/api-client";
import { ActionFeedback } from "../developer/shared";
import { triggerText, useRefresh, type Validation, type Workflow } from "./model";

export const selectClass = "h-9 max-w-full rounded-lg border border-line bg-canvas px-2 text-sm";
export const row = "flex flex-wrap items-center gap-2";
export const link = "text-sm text-cyan hover:underline";

export function Risk({ tier }: { tier: string | null }) {
  return <Badge tone={tier ? riskTone(tier) : "warn"}>{tier ?? "Unknown"} risk</Badge>;
}

export function ValidationResult({ result }: { result: Validation }) {
  if (result.valid)
    return (
      <div role="status" className={row}>
        Definition valid <Risk tier={result.max_risk_tier} />
      </div>
    );
  return (
    <div role="alert" className="text-sm text-danger">
      Review these workflow errors
      <ul className="list-inside list-disc">
        {result.errors.map((e, i) => (
          <li key={i}>{typeof e === "string" ? e : `${e.loc.join(".")} · ${e.msg}`}</li>
        ))}
      </ul>
    </div>
  );
}

export function Panel({ children }: { children: ReactNode }) {
  return (
    <Card className="min-w-0">
      <CardContent className="flex flex-col gap-3 text-sm">{children}</CardContent>
    </Card>
  );
}

export function WorkflowSwitch({ workflow: w }: { workflow: Workflow }) {
  const refresh = useRefresh();
  const [confirm, setConfirm] = useState(false);
  const update = useMutation({
    mutationFn: (patch: Partial<Pick<Workflow, "is_enabled" | "max_concurrency">>) =>
      api(`/workflows/${w.id}`, { method: "PATCH", json: patch }),
    onSuccess: refresh,
    onSettled: () => setConfirm(false),
  });
  return (
    <div className={row}>
      <Button
        variant="outline"
        size="sm"
        disabled={update.isPending}
        onClick={() => (w.is_enabled ? update.mutate({ is_enabled: false }) : setConfirm(true))}
      >
        {w.is_enabled ? "Disable" : "Enable…"}
      </Button>
      <label className="text-xs text-muted">
        Concurrent runs{" "}
        <select
          className={selectClass}
          value={w.max_concurrency}
          disabled={update.isPending}
          onChange={(e) => update.mutate({ max_concurrency: Number(e.target.value) })}
        >
          {[1, 2, 3, 4].map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
      </label>
      {confirm && (
        <ConfirmDialog
          title={`Enable “${w.name}”?`}
          confirmLabel="Enable"
          pending={update.isPending}
          onClose={() => setConfirm(false)}
          onConfirm={() => update.mutate({ is_enabled: true })}
        >
          <p>
            {triggerText(w.trigger)} · {w.dag.nodes.length} steps · {w.max_risk_tier ?? "Unknown"} risk
          </p>
          <p>
            Automatic triggers can start runs immediately. Review the steps in the builder before enabling.
          </p>
        </ConfirmDialog>
      )}
      <ActionFeedback error={update.error} />
    </div>
  );
}
