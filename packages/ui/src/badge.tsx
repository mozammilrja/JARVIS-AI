import { cva, type VariantProps } from "class-variance-authority";
import type { HTMLAttributes } from "react";
import { cn } from "./cn";

export const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 font-mono text-[11px] uppercase tracking-wide",
  {
    variants: {
      tone: {
        neutral: "border-line text-muted",
        cyan: "border-cyan/40 bg-cyan/10 text-cyan",
        ok: "border-ok/40 bg-ok/10 text-ok",
        warn: "border-warn/40 bg-warn/10 text-warn",
        danger: "border-danger/40 bg-danger/10 text-danger",
      },
    },
    defaultVariants: { tone: "neutral" },
  },
);

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement>, VariantProps<typeof badgeVariants> {}

export function Badge({ className, tone, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ tone }), className)} {...props} />;
}

export function riskTone(tier: string): NonNullable<BadgeProps["tone"]> {
  return tier === "critical" || tier === "high" ? "danger" : tier === "medium" ? "warn" : "ok";
}
