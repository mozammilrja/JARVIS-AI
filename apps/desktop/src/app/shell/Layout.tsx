import { Indicator } from "../../features/voice/Indicator";
import { Badge, cn } from "@jarvis/ui";
import { useQuery } from "@tanstack/react-query";
import type { Approval } from "@jarvis/shared-types";
import { Command } from "lucide-react";
import { Suspense } from "react";
import { NavLink, Navigate, Outlet, useLocation } from "react-router";
import { api } from "../../lib/api-client";
import { keys } from "../../lib/query";
import { useLive } from "../../stores/live";
import { CommandPalette } from "./CommandPalette";
import { EmergencyStopButton } from "./EmergencyStopButton";
import { NAV } from "./nav";
import { Toasts } from "./Toasts";
import { RouteFallback } from "./RouteFallback";

function StatusPill() {
  const ws = useLive((s) => s.wsStatus);
  const tone = ws === "open" ? "ok" : ws === "connecting" ? "warn" : "danger";
  return <Badge tone={tone}>{ws === "open" ? "live" : ws}</Badge>;
}

export function Layout() {
  const location = useLocation();
  const settings = useQuery({
    queryKey: keys.settings,
    queryFn: () => api<Record<string, unknown>>("/settings"),
  });
  const sections = [...new Set(NAV.map((n) => n.section))];
  const pending = useQuery({
    queryKey: keys.approvals("pending"),
    queryFn: () => api<{ approvals: Approval[] }>("/approvals?status=pending"),
    refetchInterval: 30_000,
  });
  const pendingCount = pending.data?.approvals.length ?? 0;

  return (
    <div className="grid h-full grid-cols-[232px_1fr] grid-rows-[56px_1fr]">
      <header className="col-span-2 flex items-center justify-between border-b border-line bg-surface px-4">
        <div className="flex items-center gap-3">
          <div
            className="size-6 rounded-full border-2 border-cyan shadow-[0_0_12px] shadow-cyan/40"
            aria-hidden
          />
          <span className="font-mono text-sm font-semibold tracking-[0.3em]">JARVIS</span>
          <StatusPill />
          <Indicator />
        </div>
        <div className="flex items-center gap-3">
          <span className="hidden items-center gap-1 font-mono text-xs text-muted md:flex">
            <Command className="size-3" />K
          </span>
          <EmergencyStopButton />
        </div>
      </header>
      <nav aria-label="Main" className="overflow-y-auto border-r border-line bg-surface p-3">
        {sections.map((section) => (
          <div key={section} className="mb-4">
            <p className="mb-1 px-2 font-mono text-[10px] tracking-widest text-muted uppercase">{section}</p>
            {NAV.filter((n) => n.section === section).map((n) => (
              <NavLink
                key={n.to}
                to={n.to}
                end
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-2.5 rounded-lg px-2 py-1.5 text-sm transition-colors",
                    isActive ? "bg-cyan/10 text-cyan" : "text-muted hover:bg-elevated hover:text-fg",
                  )
                }
              >
                <n.icon className="size-4" />
                <span className="flex-1">{n.label}</span>
                {n.to === "/security/approvals" && pendingCount > 0 ? (
                  <Badge tone="warn">{pendingCount}</Badge>
                ) : null}
              </NavLink>
            ))}
          </div>
        ))}
      </nav>
      <main className="overflow-y-auto">
        <Suspense fallback={<RouteFallback />}>
          {location.pathname === "/" && settings.data && !settings.data["ui.onboarding_complete"] ? (
            <Navigate to="/onboarding/welcome" replace />
          ) : (
            <Outlet />
          )}
        </Suspense>
      </main>
      <CommandPalette />
      <Toasts />
    </div>
  );
}
