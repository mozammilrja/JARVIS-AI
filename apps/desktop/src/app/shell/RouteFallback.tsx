import { Spinner } from "@jarvis/ui";

export function RouteFallback() {
  return (
    <div className="flex h-full items-center justify-center">
      <Spinner className="size-6" />
    </div>
  );
}
