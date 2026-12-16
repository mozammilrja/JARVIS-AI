import { Button, Skeleton, StatePanel } from "@jarvis/ui";
import type { UseQueryResult } from "@tanstack/react-query";
import { AlertTriangle, Lock, WifiOff } from "lucide-react";
import type { ReactNode } from "react";
import { ApiRequestError } from "../../lib/api-client";

/** Renders Loading / Error / Permission states for a query; children render on success (UI-008). */
export function QueryState<T>({
  query,
  children,
  rows = 3,
}: {
  query: UseQueryResult<T>;
  children: (data: T) => ReactNode;
  rows?: number;
}) {
  if (query.isPending) {
    return (
      <div className="flex flex-col gap-2" aria-busy>
        {Array.from({ length: rows }, (_, i) => (
          <Skeleton key={i} className="h-10" />
        ))}
      </div>
    );
  }
  if (query.isError) {
    const err = query.error;
    const api = err instanceof ApiRequestError ? err : null;
    const offline = api?.code === "ERR_BACKEND_UNREACHABLE" || api?.code === "ERR_AI_PROVIDER_OFFLINE";
    const denied = api?.status === 403 || api?.status === 401;
    return (
      <StatePanel
        tone={denied ? "warn" : "danger"}
        icon={offline ? <WifiOff /> : denied ? <Lock /> : <AlertTriangle />}
        title={offline ? "Service unavailable" : denied ? "Not permitted" : "Something went wrong"}
        description={
          <span className="font-mono text-xs">{api ? `${api.code}: ${api.message}` : String(err)}</span>
        }
        action={
          <Button size="sm" onClick={() => void query.refetch()}>
            Retry
          </Button>
        }
      />
    );
  }
  return <>{children(query.data)}</>;
}
