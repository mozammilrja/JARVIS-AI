import { Badge, Button, Card, ConfirmDialog, Spinner, StatePanel } from "@jarvis/ui";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import type { DockerActionResult, DockerContainer, DockerLogs } from "@jarvis/shared-types";
import { Container, Play, RefreshCw, RotateCcw, ScrollText, Square, Trash2 } from "lucide-react";
import { useState } from "react";
import { api, ApiRequestError } from "../../lib/api-client";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { ActionFeedback, UntrustedText, useTool } from "./shared";

function stateTone(state: string): "ok" | "warn" | "neutral" | "danger" {
  if (state === "running") return "ok";
  if (state === "restarting" || state === "paused") return "warn";
  if (state === "dead") return "danger";
  return "neutral";
}

function LogsPanel({ container }: { container: string }) {
  const logs = useQuery({
    queryKey: keys.dockerLogs(container),
    queryFn: () =>
      api<DockerLogs>(`/developer/docker/containers/${encodeURIComponent(container)}/logs?tail=300`),
  });
  return (
    <div className="flex flex-col gap-2 border-t border-line p-3">
      <div className="flex items-center gap-2">
        <span className="text-xs text-muted">Last 300 lines · untrusted output</span>
        <Button
          size="sm"
          variant="ghost"
          className="ml-auto"
          onClick={() => void logs.refetch()}
          disabled={logs.isFetching}
        >
          {logs.isFetching ? <Spinner /> : <RefreshCw />} Refresh
        </Button>
      </div>
      <QueryState query={logs} rows={3}>
        {(d) =>
          d.logs.trim() ? (
            <UntrustedText text={d.logs} label={`Logs of ${container}`} />
          ) : (
            <p className="text-sm text-muted">No log output.</p>
          )
        }
      </QueryState>
    </div>
  );
}

function ContainerRow({ c }: { c: DockerContainer }) {
  const qc = useQueryClient();
  const [showLogs, setShowLogs] = useState(false);
  const name = c.Names.split(",")[0] ?? c.ID.slice(0, 12);
  const refresh = () => void qc.invalidateQueries({ queryKey: keys.dockerContainers });
  const start = useTool<DockerActionResult>("docker.start_container", () => ({ container: name }), refresh);
  const stop = useTool<DockerActionResult>("docker.stop_container", () => ({ container: name }), refresh);
  const restart = useTool<DockerActionResult>(
    "docker.restart_container",
    () => ({ container: name }),
    refresh,
  );
  const busy = start.isPending || stop.isPending || restart.isPending;
  const running = c.State === "running";
  const result = start.data ?? stop.data ?? restart.data;
  return (
    <li>
      <div className="flex flex-wrap items-center gap-3 px-4 py-3">
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium">{name}</p>
          <p className="truncate font-mono text-[11px] text-muted">
            {c.Image} {c.Ports ? `· ${c.Ports}` : ""}
          </p>
        </div>
        <Badge tone={stateTone(c.State)}>{c.State}</Badge>
        <span className="w-40 truncate text-xs text-muted">{c.Status}</span>
        <Button size="sm" variant="ghost" aria-expanded={showLogs} onClick={() => setShowLogs((s) => !s)}>
          <ScrollText /> Logs
        </Button>
        {running ? (
          <>
            <Button
              size="sm"
              variant="ghost"
              disabled={busy}
              onClick={() => restart.mutate()}
              title="Needs approval"
            >
              <RotateCcw /> Restart
            </Button>
            <Button
              size="sm"
              variant="ghost"
              disabled={busy}
              onClick={() => stop.mutate()}
              title="Needs approval"
            >
              <Square /> Stop
            </Button>
          </>
        ) : (
          <Button size="sm" variant="ghost" disabled={busy} onClick={() => start.mutate()}>
            <Play /> Start
          </Button>
        )}
      </div>
      <div className="px-4 pb-2">
        <ActionFeedback error={start.error ?? stop.error ?? restart.error} />
        {result && !result.ok ? <UntrustedText text={result.output} label="Docker error output" /> : null}
      </div>
      {showLogs ? <LogsPanel container={name} /> : null}
    </li>
  );
}

export default function DockerPage() {
  const qc = useQueryClient();
  const [confirmPrune, setConfirmPrune] = useState(false);
  const containers = useQuery({
    queryKey: keys.dockerContainers,
    queryFn: () => api<{ containers: DockerContainer[] }>("/developer/docker/containers"),
    refetchInterval: 15_000,
    retry: false,
  });
  const prune = useTool<DockerActionResult>(
    "docker.prune",
    () => ({}),
    () => {
      void qc.invalidateQueries({ queryKey: keys.dockerContainers });
    },
  );
  // CapabilityUnsupported (501): daemon down, docker missing, or user lacks socket access.
  const unreachable =
    containers.error instanceof ApiRequestError && containers.error.code === "ERR_OS_CAPABILITY_UNSUPPORTED";
  return (
    <Page
      title="Docker"
      subtitle="SCR-049 · local containers; stop, restart and prune require your approval"
      actions={
        <Button size="sm" variant="danger" onClick={() => setConfirmPrune(true)} disabled={prune.isPending}>
          <Trash2 /> Prune unused data
        </Button>
      }
    >
      <ActionFeedback error={prune.error} />
      {prune.data ? (
        <UntrustedText text={prune.data.output || "Nothing to prune."} label="Prune output" />
      ) : null}
      {unreachable ? (
        <StatePanel
          tone="warn"
          icon={<Container />}
          title="Docker is not reachable"
          description="Start the Docker daemon, or add your user to the docker group (sudo usermod -aG docker $USER) and log in again. JARVIS never runs Docker as root."
          action={
            <Button size="sm" onClick={() => void containers.refetch()}>
              Retry
            </Button>
          }
        />
      ) : (
        <QueryState query={containers} rows={4}>
          {(d) =>
            d.containers.length === 0 ? (
              <StatePanel icon={<Container />} title="No Docker containers found" />
            ) : (
              <Card>
                <ul className="divide-y divide-line/50" aria-label="Containers">
                  {d.containers.map((c) => (
                    <ContainerRow key={c.ID} c={c} />
                  ))}
                </ul>
              </Card>
            )
          }
        </QueryState>
      )}
      {confirmPrune ? (
        <ConfirmDialog
          title="Prune unused Docker data?"
          confirmLabel="Request prune"
          tone="danger"
          onClose={() => setConfirmPrune(false)}
          onConfirm={() => {
            setConfirmPrune(false);
            prune.mutate();
          }}
        >
          <p>
            Runs <span className="font-mono">docker system prune --force</span>: removes stopped containers,
            unused networks, dangling images and build cache.
          </p>
          <p>
            This is a high-risk action — it will wait for your approval in Security → Approvals before it
            runs.
          </p>
        </ConfirmDialog>
      ) : null}
    </Page>
  );
}
