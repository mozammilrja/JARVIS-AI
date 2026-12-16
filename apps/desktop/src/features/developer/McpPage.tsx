import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  ConfirmButton,
  ConfirmDialog,
  Input,
  StatePanel,
  Textarea,
  Tabs,
} from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { McpServer } from "@jarvis/shared-types";
import { Blocks, Plug, PlugZap, Plus, Trash2 } from "lucide-react";
import { useId, useState } from "react";
import { api } from "../../lib/api-client";
import { keys } from "../../lib/query";
import { Page } from "../../app/shell/Page";
import { QueryState } from "../../app/shell/QueryState";
import { Plugins } from "./Plugins";
import { ActionFeedback } from "./shared";

const NAME_RE = /^[A-Za-z][A-Za-z0-9 _.-]{0,47}$/;

/** Shell-free display of the exact argv the backend will exec (no shell interpretation). */
export function commandLine(s: Pick<McpServer, "command_or_url" | "args">): string {
  const q = (a: string) => (/^[A-Za-z0-9_@%+=:,./-]+$/.test(a) ? a : `'${a.replace(/'/g, `'\\''`)}'`);
  return [s.command_or_url, ...s.args].map(q).join(" ");
}

export function AddServerForm() {
  const qc = useQueryClient();
  const id = useId();
  const [name, setName] = useState("");
  const [command, setCommand] = useState("");
  const [args, setArgs] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const add = useMutation({
    mutationFn: (b: { name: string; command: string; args: string[] }) =>
      api<McpServer>("/mcp/servers", { method: "POST", json: b }),
    onSuccess: () => {
      setName("");
      setCommand("");
      setArgs("");
      void qc.invalidateQueries({ queryKey: keys.mcpServers });
    },
  });
  return (
    <form
      aria-label="Add MCP server"
      className="flex flex-col gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        const list = args
          .split("\n")
          .map((a) => a.trim())
          .filter(Boolean);
        if (!NAME_RE.test(name.trim()))
          return setErr("Name must start with a letter (letters, digits, space, _ . -; max 48).");
        if (!command.trim())
          return setErr("Enter the executable to launch, e.g. npx or /usr/local/bin/my-mcp.");
        if (/\s/.test(command.trim()))
          return setErr("Put only the executable in Command; add each argument on its own line.");
        if (list.length > 40) return setErr("At most 40 arguments.");
        setErr(null);
        add.mutate({ name: name.trim(), command: command.trim(), args: list });
      }}
    >
      <div className="grid gap-3 md:grid-cols-2">
        <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-name`}>
          Name
          <Input
            id={`${id}-name`}
            value={name}
            maxLength={48}
            onChange={(e) => setName(e.target.value)}
            placeholder="filesystem"
          />
        </label>
        <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-cmd`}>
          Command (stdio)
          <Input
            id={`${id}-cmd`}
            value={command}
            maxLength={1000}
            onChange={(e) => setCommand(e.target.value)}
            className="font-mono text-xs"
            placeholder="npx"
          />
        </label>
      </div>
      <label className="flex flex-col gap-1 text-sm" htmlFor={`${id}-args`}>
        Arguments (one per line, passed verbatim — no shell)
        <Textarea
          id={`${id}-args`}
          rows={3}
          value={args}
          onChange={(e) => setArgs(e.target.value)}
          className="font-mono text-xs"
          placeholder={"-y\n@modelcontextprotocol/server-filesystem\n/home/you/projects"}
        />
      </label>
      {err ? (
        <p role="alert" className="text-xs text-danger">
          {err}
        </p>
      ) : null}
      <ActionFeedback error={add.error} />
      <Button type="submit" variant="primary" className="self-start" disabled={add.isPending}>
        <Plus /> Add server
      </Button>
      <p className="text-xs text-muted">
        Adding does not start anything — you review and enable the server separately.
      </p>
    </form>
  );
}

function ServerCard({ s }: { s: McpServer }) {
  const qc = useQueryClient();
  const [confirmEnable, setConfirmEnable] = useState(false);
  const refresh = () => void qc.invalidateQueries({ queryKey: keys.mcpServers });
  const enable = useMutation({
    mutationFn: () =>
      api<McpServer>(`/mcp/servers/${s.id}/enable`, { method: "POST", json: { confirm: true } }),
    onSuccess: refresh,
    onSettled: () => setConfirmEnable(false),
  });
  const disable = useMutation({
    mutationFn: () => api<McpServer>(`/mcp/servers/${s.id}/disable`, { method: "POST" }),
    onSuccess: refresh,
  });
  const trust = useMutation({
    mutationFn: (trusted: boolean) =>
      api<McpServer>(`/mcp/servers/${s.id}/trust`, { method: "PUT", json: { trusted } }),
    onSuccess: refresh,
  });
  const remove = useMutation({
    mutationFn: () => api(`/mcp/servers/${s.id}`, { method: "DELETE" }),
    onSuccess: refresh,
  });
  const cmd = commandLine(s);
  return (
    <Card className={s.connected ? "border-ok/40" : undefined}>
      <CardContent className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm font-semibold">{s.name}</span>
          <Badge>{s.transport}</Badge>
          <Badge tone={s.connected ? "ok" : s.last_status === "error" ? "danger" : "neutral"}>
            {s.connected ? "connected" : s.last_status}
          </Badge>
          <Badge tone={s.trusted ? "warn" : "danger"}>
            {s.trusted ? "trusted · medium risk" : "untrusted · high risk"}
          </Badge>
          <span className="ml-auto flex items-center gap-1">
            {s.connected || s.is_enabled ? (
              <Button
                size="sm"
                variant="outline"
                disabled={disable.isPending}
                onClick={() => disable.mutate()}
              >
                <Plug /> Disable
              </Button>
            ) : (
              <Button
                size="sm"
                variant="primary"
                disabled={enable.isPending}
                onClick={() => setConfirmEnable(true)}
              >
                <PlugZap /> Enable…
              </Button>
            )}
            <ConfirmButton
              label={`Remove MCP server ${s.name}`}
              confirmLabel="Remove"
              icon={<Trash2 />}
              disabled={remove.isPending}
              onConfirm={() => remove.mutate()}
            />
          </span>
        </div>
        <code className="block rounded-lg border border-line bg-canvas p-2 font-mono text-xs break-all">
          {cmd}
        </code>
        <label className="flex items-start gap-2 text-sm">
          <input
            type="checkbox"
            role="switch"
            aria-checked={s.trusted}
            checked={s.trusted}
            disabled={trust.isPending}
            onChange={(e) => trust.mutate(e.target.checked)}
            className="mt-1"
          />
          <span>
            Trust this server
            <span className="block text-xs text-muted">
              Untrusted servers' tools are HIGH risk: every call waits for your approval. Trusted servers run
              at MEDIUM risk — calls proceed without asking and are audit-logged. Output is always treated as
              untrusted.
            </span>
          </span>
        </label>
        {s.tools.length ? (
          <div>
            <p className="mb-1 text-xs text-muted">{s.tools.length} tools registered</p>
            <ul className="flex flex-wrap gap-1" aria-label={`Tools from ${s.name}`}>
              {s.tools.map((t) => (
                <li key={t}>
                  <Badge className="normal-case">{t}</Badge>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
        <ActionFeedback error={enable.error ?? disable.error ?? trust.error ?? remove.error} />
      </CardContent>
      {confirmEnable ? (
        <ConfirmDialog
          title={`Enable MCP server “${s.name}”?`}
          confirmLabel="Launch & enable"
          pending={enable.isPending}
          onClose={() => setConfirmEnable(false)}
          onConfirm={() => enable.mutate()}
        >
          <p>This launches a local process with your user account's permissions:</p>
          <code className="block rounded-lg border border-line bg-canvas p-2 font-mono text-xs break-all text-fg">
            {cmd}
          </code>
          <p>
            Only enable servers you trust the source of. Their tools become available to JARVIS at{" "}
            {s.trusted ? "MEDIUM" : "HIGH"} risk; anything they return is treated as untrusted. It restarts
            with JARVIS until you disable it.
          </p>
        </ConfirmDialog>
      ) : null}
    </Card>
  );
}

export default function McpPage() {
  const [tab, setTab] = useState<"mcp" | "plugins">("mcp");
  return (
    <Page title="Plugins & MCP servers" subtitle="SCR-084 · Review permissions before enabling local tools">
      <Tabs
        label="Integrations"
        tabs={[
          { id: "mcp", label: "MCP servers" },
          { id: "plugins", label: "Plugins" },
        ]}
        value={tab}
        onChange={setTab}
        controls="integrations"
      />
      <div role="tabpanel" id="integrations" className="flex flex-col gap-4">
        {tab === "plugins" ? <Plugins /> : <Servers />}
      </div>
    </Page>
  );
}

function Servers() {
  const servers = useQuery({
    queryKey: keys.mcpServers,
    queryFn: () => api<{ servers: McpServer[] }>("/mcp/servers"),
  });
  return (
    <>
      <QueryState query={servers} rows={3}>
        {(d) =>
          d.servers.length === 0 ? (
            <StatePanel icon={<Blocks />} title="No MCP servers configured" />
          ) : (
            <div className="flex flex-col gap-3">
              {d.servers.map((s) => (
                <ServerCard key={s.id} s={s} />
              ))}
            </div>
          )
        }
      </QueryState>
      <Card>
        <CardHeader>
          <CardTitle>Add a server</CardTitle>
        </CardHeader>
        <CardContent>
          <AddServerForm />
        </CardContent>
      </Card>
    </>
  );
}
