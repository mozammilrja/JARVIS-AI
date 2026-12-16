import { Button, StatePanel } from "@jarvis/ui";
import { AlertTriangle, Compass } from "lucide-react";
import { Link, useRouteError } from "react-router";

export function RouteError({ notFound = false }: { notFound?: boolean }) {
  const err = useRouteError() as Error | undefined;
  return (
    <div className="flex h-full items-center justify-center p-8">
      <StatePanel
        tone={notFound ? "neutral" : "danger"}
        icon={notFound ? <Compass /> : <AlertTriangle />}
        title={notFound ? "Page not found" : "This view crashed"}
        description={notFound ? undefined : <span className="font-mono text-xs">{err?.message}</span>}
        action={
          <Button asChild size="sm">
            <Link to="/">Back to Command Center</Link>
          </Button>
        }
      />
    </div>
  );
}
