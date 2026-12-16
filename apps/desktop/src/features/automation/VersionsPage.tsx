import { Button, ConfirmDialog } from "@jarvis/ui";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams } from "react-router";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { api } from "../../lib/api-client";
import { formatDateTime } from "../../lib/format";
import { ActionFeedback, UntrustedText } from "../developer/shared";
import { useRefresh, type Dag, type Trigger, type Workflow } from "./model";
import { link, Panel, row, selectClass } from "./shared";

type Version = { version: number; created_at: string; trigger: Trigger; dag: Dag };
interface Diff {
  nodes_added: string[];
  nodes_removed: string[];
  nodes_changed: { id: string }[];
  edges_added: string[];
  edges_removed: string[];
  trigger_changed: boolean;
}
function Compare({ versions, id }: { versions: Version[]; id: string }) {
  const [from, setFrom] = useState(versions[1] ?? versions[0]!);
  const [to, setTo] = useState(versions[0]!);
  const [confirm, setConfirm] = useState(false);
  const refresh = useRefresh();
  const path = `/workflows/${id}`;
  const diff = useQuery({
    queryKey: ["automation", "diff", id, from.version, to.version],
    queryFn: () => api<Diff>(`${path}/diff?from=${from.version}&to=${to.version}`),
  });
  const restore = useMutation({
    mutationFn: () => api<Workflow>(path + "/rollback", { method: "POST", json: { version: from.version } }),
    onSuccess: async (w) => {
      setTo(w);
      await refresh();
    },
    onSettled: () => setConfirm(false),
  });
  const select = (label: string, value: Version, set: (v: Version) => void) => (
    <label>
      {label}{" "}
      <select
        className={selectClass}
        value={value.version}
        onChange={(e) => set(versions.find((v) => v.version === Number(e.target.value))!)}
      >
        {versions.map((v) => (
          <option key={v.version} value={v.version}>
            v{v.version} · {formatDateTime(v.created_at)}
          </option>
        ))}
      </select>
    </label>
  );
  return (
    <>
      <div className={row}>
        {select("From", from, setFrom)}
        {select("To", to, setTo)}
        <Button
          disabled={from.version === versions[0]?.version || restore.isPending}
          onClick={() => setConfirm(true)}
        >
          Restore v{from.version}…
        </Button>
      </div>
      <ActionFeedback error={restore.error} />
      {restore.data && <p role="status">Saved v{restore.data.version}</p>}
      <QueryState query={diff}>
        {(d) => (
          <Panel>
            <p>
              + Steps {d.nodes_added.join(", ") || "none"} · − Steps {d.nodes_removed.join(", ") || "none"}
            </p>
            <p>
              Changed steps {d.nodes_changed.map((n) => n.id).join(", ") || "none"} · Trigger{" "}
              {d.trigger_changed ? "changed" : "unchanged"}
            </p>
            <p>
              + Connections {d.edges_added.join(", ") || "none"} · − Connections{" "}
              {d.edges_removed.join(", ") || "none"}
            </p>
          </Panel>
        )}
      </QueryState>
      <div className="grid gap-2 lg:grid-cols-2">
        {[from, to].map((v, i) => (
          <Panel key={i}>
            <h2>v{v.version}</h2>
            <UntrustedText
              text={JSON.stringify({ trigger: v.trigger, dag: v.dag }, null, 2)}
              label={i ? "After" : "Before"}
            />
          </Panel>
        ))}
      </div>
      {confirm && (
        <ConfirmDialog
          title={`Restore v${from.version}?`}
          confirmLabel="Restore as new version"
          pending={restore.isPending}
          onClose={() => setConfirm(false)}
          onConfirm={() => restore.mutate()}
        >
          The selected steps and trigger become the latest version. Enabled workflows immediately use the
          restored trigger.
        </ConfirmDialog>
      )}
    </>
  );
}
export default function VersionsPage() {
  const id = encodeURIComponent(useParams().workflowId ?? "");
  const versions = useQuery({
    queryKey: ["automation", "versions", id],
    queryFn: () => api<{ versions: Version[] }>(`/workflows/${id}/versions`),
  });
  return (
    <Page
      title="Workflow versions"
      subtitle="SCR-043 · Compare and restore immutable definitions"
      actions={
        <Link className={link} to={`/automation/builder/${id}`}>
          Edit workflow
        </Link>
      }
    >
      <QueryState query={versions}>
        {({ versions }) =>
          versions.length < 2 ? <p>Only v1 exists</p> : <Compare key={id} versions={versions} id={id} />
        }
      </QueryState>
    </Page>
  );
}
