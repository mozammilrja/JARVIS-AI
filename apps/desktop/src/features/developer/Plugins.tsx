import { Badge, Button, Card, CardContent, ConfirmButton, ConfirmDialog, Input, riskTone } from "@jarvis/ui";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { QueryState } from "../../app/shell/QueryState";
import { api } from "../../lib/api-client";
import { keys } from "../../lib/query";
import { ActionFeedback } from "./shared";

const scopes = {
  network: "Network access, including local services",
  "fs.read": "Read files in all approved folders",
};
type Permission = keyof typeof scopes;
type Tool = { name: string; risk_tier: "medium" | "high" };
interface Plugin {
  id: string;
  name: string;
  version: string;
  publisher: string;
  publisher_fingerprint: string;
  key: string;
  description: string;
  declared_tools: Tool[];
  requested_permissions: Permission[];
  granted_permissions: Permission[];
  running: boolean;
  is_enabled: boolean;
  tools: string[];
}
interface Inspection {
  ok: boolean;
  key: string | null;
  name: string | null;
  version: string | null;
  publisher: string | null;
  description: string | null;
  publisher_fingerprint: string;
  manifest_sha256: string;
  runtime: string | null;
  permissions: Permission[];
  signature_valid: boolean;
  files_ok: boolean;
  trusted_publisher: boolean;
  compatible: boolean;
  errors: string[];
  tools: Tool[];
}
interface Registry {
  plugins: Plugin[];
  trusted_publishers: string[];
}
const stack = "flex flex-col gap-3 text-sm";
const line = "flex flex-wrap items-center gap-2";
function useRegistryRefresh() {
  const client = useQueryClient();
  return async () => {
    await Promise.all([
      client.invalidateQueries({ queryKey: ["plugins"] }),
      client.invalidateQueries({ queryKey: keys.tools }),
    ]);
  };
}
function Review({ tools, permissions }: { tools: Tool[]; permissions: Permission[] }) {
  return (
    <>
      <ul aria-label="Tool risks" className={line}>
        {tools.map((t) => (
          <li key={t.name}>
            <Badge tone={riskTone(t.risk_tier)} className="normal-case">
              {t.name} · {t.risk_tier}
            </Badge>
          </li>
        ))}
      </ul>
      <p className="text-sm">
        Access · {permissions.map((p) => scopes[p]).join(", ") || "No network or approved folders"}
      </p>
    </>
  );
}
function Discover({ registry }: { registry: Registry }) {
  const refresh = useRegistryRefresh();
  const [confirm, setConfirm] = useState(false);
  const { register, control, handleSubmit, reset } = useForm({ defaultValues: { path: "" } });
  const path = useWatch({ control, name: "path" }).trim();
  const inspect = useMutation({
    mutationFn: (path: string) => api<Inspection>("/plugins/inspect", { method: "POST", json: { path } }),
  });
  const install = useMutation({
    mutationFn: (sha: string) =>
      api<Plugin>("/plugins/install", {
        method: "POST",
        json: { path, manifest_sha256: sha, confirm: true },
      }),
    onSuccess: async () => {
      inspect.reset();
      reset();
      await refresh();
    },
    onSettled: () => setConfirm(false),
  });
  const v = inspect.variables === path ? inspect.data : undefined;
  const previous = registry.plugins.find((p) => p.key === v?.key);
  const eligible =
    v?.ok &&
    v.signature_valid &&
    v.files_ok &&
    v.compatible &&
    v.trusted_publisher &&
    registry.trusted_publishers.includes(v.publisher_fingerprint);
  return (
    <Card>
      <CardContent className={stack}>
        <h2 className="font-semibold">Install or update a signed plugin</h2>
        <form
          className={line}
          onSubmit={handleSubmit((v) => {
            setConfirm(false);
            install.reset();
            inspect.mutate(v.path.trim());
          })}
        >
          <Input
            aria-label="Plugin directory"
            className="flex-1"
            placeholder="Plugin directory inside an approved folder"
            required
            maxLength={4096}
            disabled={inspect.isPending || install.isPending || confirm}
            {...register("path")}
          />
          <Button type="submit" disabled={!path || inspect.isPending || install.isPending || confirm}>
            Inspect
          </Button>
        </form>
        <ActionFeedback error={inspect.error ?? install.error} />
        {install.data && (
          <p role="status">{install.data.name} installed disabled. Review its grants before enabling.</p>
        )}
        {v && (
          <>
            <h3 className="font-medium">
              {v.name} {v.version} · {v.key} · {v.runtime}
            </h3>
            <p className="break-all">{v.description}</p>
            <p className="break-all">
              Publisher · {v.publisher} <code>{v.publisher_fingerprint}</code>
            </p>
            <p className="break-all">
              Manifest SHA-256 · <code>{v.manifest_sha256}</code>
            </p>
            <div className={line}>
              {[
                ["Signature", v.signature_valid],
                ["File hashes", v.files_ok],
                ["Compatibility", v.compatible],
                ["Publisher trust", v.trusted_publisher],
              ].map(([label, ok]) => (
                <Badge key={String(label)} tone={ok ? "ok" : "danger"}>
                  {label} · {ok ? "pass" : "fail"}
                </Badge>
              ))}
            </div>
            {v.errors.length > 0 && (
              <p role="alert" className="break-all text-danger">
                {v.errors.join(" · ")}
              </p>
            )}
            <Review tools={v.tools} permissions={v.permissions} />
            {!eligible && (
              <p className="text-warn">
                Resolve any verification errors and inspect again after trust changes.
              </p>
            )}
            <Button
              className="self-start"
              variant="primary"
              disabled={!eligible || install.isPending}
              onClick={() => setConfirm(true)}
            >
              {previous ? "Review update…" : "Review installation…"}
            </Button>
            {confirm && eligible && (
              <ConfirmDialog
                title={`Install ${v.name} ${v.version}?`}
                confirmLabel="Approve & install"
                pending={install.isPending}
                onClose={() => setConfirm(false)}
                onConfirm={() => install.mutate(v.manifest_sha256)}
              >
                {previous && (
                  <p className="text-warn">
                    This replaces {previous.key} {previous.version}, published by {previous.publisher} (
                    {previous.publisher_fingerprint}), and resets its permissions.
                  </p>
                )}
                <p>
                  Publisher · {v.publisher} ({v.publisher_fingerprint})
                </p>
                <div className="max-h-48 overflow-auto">
                  <Review tools={v.tools} permissions={v.permissions} />
                </div>
                <p className="break-all">SHA-256 · {v.manifest_sha256}</p>
                <p>
                  Grants the listed permissions. The plugin stays disabled until you enable it separately.
                </p>
              </ConfirmDialog>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}

function Publishers({ trusted }: { trusted: string[] }) {
  const refresh = useRegistryRefresh();
  const { register, handleSubmit, reset } = useForm({ defaultValues: { key: "" } });
  const [adding, setAdding] = useState("");
  const save = useMutation({
    mutationFn: (fingerprints: string[]) =>
      api("/plugins/publishers", { method: "PUT", json: { fingerprints } }),
    onSuccess: async () => {
      reset();
      await refresh();
    },
    onSettled: () => setAdding(""),
  });
  return (
    <Card>
      <CardContent className={stack}>
        <h2 className="font-semibold">Trusted publishers</h2>
        <p className="text-xs text-muted">
          Verify the signing key fingerprint with the publisher through an independent channel. Removing trust
          blocks future starts. Disable running plugins separately.
        </p>
        {trusted.map((key) => (
          <div key={key} className={line}>
            <code>{key}</code>
            <ConfirmButton
              label={`Remove trust for ${key}`}
              icon={<Trash2 />}
              confirmLabel="Remove trust"
              disabled={save.isPending}
              onConfirm={() => save.mutate(trusted.filter((k) => k !== key))}
            />
          </div>
        ))}
        <form className={line} onSubmit={handleSubmit(({ key }) => setAdding(key))}>
          <Input
            className="flex-1 font-mono"
            aria-label="Publisher fingerprint"
            placeholder="32 lowercase hex characters"
            required
            pattern="[0-9a-f]{32}"
            maxLength={32}
            {...register("key")}
          />
          <Button type="submit" disabled={save.isPending || trusted.length >= 50}>
            Review trust…
          </Button>
        </form>
        {adding && (
          <ConfirmDialog
            title="Trust this publisher key?"
            confirmLabel="Trust publisher"
            pending={save.isPending}
            onClose={() => setAdding("")}
            onConfirm={() => save.mutate([...trusted, adding])}
          >
            <code>{adding}</code>
            <p>
              This trust applies to every plugin signed with this key. Each installation still requires your
              approval.
            </p>
          </ConfirmDialog>
        )}
        <ActionFeedback error={save.error} />
      </CardContent>
    </Card>
  );
}

function Installed({ plugin: p, trusted }: { plugin: Plugin; trusted: boolean }) {
  const refresh = useRegistryRefresh();
  const [enable, setEnable] = useState(false);
  const path = "/plugins/" + p.id;
  const running = p.running || p.is_enabled;
  const action = useMutation({
    mutationFn: (choice: "enable" | "disable" | "remove" | Permission[]) => {
      if (Array.isArray(choice))
        return api(path + "/permissions", { method: "PUT", json: { granted_permissions: choice } });
      if (choice === "remove") return api(path, { method: "DELETE" });
      return api(
        path + "/" + choice,
        choice === "enable" ? { method: "POST", json: { confirm: true } } : { method: "POST" },
      );
    },
    onSettled: async () => {
      setEnable(false);
      await refresh();
    },
  });
  return (
    <Card>
      <CardContent className={stack}>
        <div className={line}>
          <h3 className="font-semibold">
            {p.name} {p.version}
          </h3>
          <Badge tone={p.running ? "ok" : "neutral"}>
            {p.running ? "Running" : p.is_enabled ? "Stopped" : "Disabled"}
          </Badge>
          {!trusted && <Badge tone="danger">Untrusted publisher</Badge>}
          <Button
            size="sm"
            disabled={action.isPending || (!running && !trusted)}
            onClick={() => (running ? action.mutate("disable") : setEnable(true))}
          >
            {running ? "Disable" : "Enable…"}
          </Button>
          <ConfirmButton
            label={"Uninstall " + p.name}
            icon={<Trash2 />}
            disabled={action.isPending}
            confirmLabel="Uninstall"
            onConfirm={() => action.mutate("remove")}
          />
        </div>
        <p className="break-all">
          {p.key} · {p.publisher} · <code>{p.publisher_fingerprint}</code>
        </p>
        <Review tools={p.declared_tools} permissions={p.granted_permissions} />
        {!!p.tools.length && <p>Registered tools · {p.tools.join(", ")}</p>}
        {running && !!p.requested_permissions.length && (
          <p className="text-xs text-muted">Disable this plugin before changing its permissions.</p>
        )}
        {p.requested_permissions.map((scope) => {
          const granted = p.granted_permissions.includes(scope);
          return (
            <label key={scope} className={line}>
              <input
                type="checkbox"
                checked={granted}
                disabled={running || action.isPending}
                onChange={() =>
                  action.mutate(
                    granted
                      ? p.granted_permissions.filter((s) => s !== scope)
                      : [...p.granted_permissions, scope],
                  )
                }
              />
              {scopes[scope]}
            </label>
          );
        })}
        <ActionFeedback error={action.error} />
        {enable && trusted && (
          <ConfirmDialog
            title={`Enable ${p.name} ${p.version}?`}
            confirmLabel="Launch & enable"
            pending={action.isPending}
            onClose={() => setEnable(false)}
            onConfirm={() => action.mutate("enable")}
          >
            <p>
              This starts a sandboxed process and registers its tools. It starts with JARVIS until disabled.
            </p>
            <p>
              {p.publisher} · {p.publisher_fingerprint}
            </p>
            <div className="max-h-48 overflow-auto">
              <Review tools={p.declared_tools} permissions={p.granted_permissions} />
            </div>
          </ConfirmDialog>
        )}
      </CardContent>
    </Card>
  );
}

export function Plugins() {
  const registry = useQuery({
    queryKey: ["plugins"],
    queryFn: () => api<Registry>("/plugins"),
    staleTime: 0,
  });
  return (
    <QueryState query={registry}>
      {(r) => (
        <>
          {!r.plugins.length && <p className="text-sm text-muted">No plugins installed</p>}
          {r.plugins.map((p) => (
            <Installed
              key={p.id}
              plugin={p}
              trusted={r.trusted_publishers.includes(p.publisher_fingerprint)}
            />
          ))}
          <Discover registry={r} />
          <Publishers trusted={r.trusted_publishers} />
        </>
      )}
    </QueryState>
  );
}
