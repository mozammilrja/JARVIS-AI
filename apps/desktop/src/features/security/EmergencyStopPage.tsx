import { Button, Card, CardContent } from "@jarvis/ui";
import { useMutation } from "@tanstack/react-query";
import type { EmergencyStopStatus } from "@jarvis/shared-types";
import { OctagonX, ShieldCheck } from "lucide-react";
import { api } from "../../lib/api-client";
import { formatTime } from "../../lib/format";
import { useLive } from "../../stores/live";
import { Page } from "../../app/shell/Page";

export default function EmergencyStopPage() {
  const estop = useLive((s) => s.estop);
  const setEstop = useLive((s) => s.setEstop);
  const act = useMutation({
    mutationFn: (action: "engage" | "clear") =>
      api<EmergencyStopStatus>("/security/emergency-stop", { method: "POST", json: { action } }),
    onSuccess: setEstop,
  });
  const engaged = estop?.engaged ?? false;
  return (
    <Page
      title="Emergency stop"
      subtitle="SCR-081 · cancels all running AI generations and tool executions and rejects new ones"
    >
      <Card className={engaged ? "border-danger/60" : undefined}>
        <CardContent className="flex flex-col items-center gap-4 py-10 text-center">
          {engaged ? (
            <OctagonX className="size-12 text-danger" />
          ) : (
            <ShieldCheck className="size-12 text-ok" />
          )}
          <p className="text-lg font-semibold">{engaged ? "Lockdown active" : "Armed — nothing stopped"}</p>
          {engaged && estop?.engaged_at ? (
            <p className="text-sm text-muted">
              Engaged at {formatTime(estop.engaged_at)} ({estop.reason}). Pending approvals were cancelled.
            </p>
          ) : null}
          {engaged ? (
            <Button variant="primary" onClick={() => act.mutate("clear")} disabled={act.isPending}>
              Clear lockdown & resume
            </Button>
          ) : (
            <Button variant="danger" size="lg" onClick={() => act.mutate("engage")} disabled={act.isPending}>
              <OctagonX /> Engage emergency stop
            </Button>
          )}
        </CardContent>
      </Card>
    </Page>
  );
}
