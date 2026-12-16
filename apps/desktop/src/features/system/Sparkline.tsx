/** Minimal SVG sparkline (no chart library to keep bundle/idle RAM low; PERF-002). */
export function Sparkline({
  values,
  max = 100,
  label,
  className,
}: {
  values: number[];
  max?: number;
  label: string;
  className?: string;
}) {
  const w = 240;
  const h = 48;
  if (values.length < 2)
    return <div className={className} style={{ height: h }} aria-label={`${label}: collecting`} />;
  const step = w / (values.length - 1);
  const pts = values.map(
    (v, i) => `${(i * step).toFixed(1)},${(h - (Math.min(v, max) / max) * (h - 4) - 2).toFixed(1)}`,
  );
  return (
    <svg
      viewBox={`0 0 ${w} ${h}`}
      preserveAspectRatio="none"
      className={className}
      role="img"
      aria-label={label}
    >
      <polyline points={`0,${h} ${pts.join(" ")} ${w},${h}`} className="fill-cyan/10 stroke-none" />
      <polyline
        points={pts.join(" ")}
        className="fill-none stroke-cyan"
        strokeWidth={1.5}
        vectorEffect="non-scaling-stroke"
      />
    </svg>
  );
}

export function Meter({ value, tone }: { value: number; tone?: "ok" | "warn" | "danger" }) {
  const t = tone ?? (value >= 90 ? "danger" : value >= 75 ? "warn" : "ok");
  const color = t === "danger" ? "bg-danger" : t === "warn" ? "bg-warn" : "bg-cyan";
  return (
    <div
      className="h-1.5 w-full overflow-hidden rounded-full bg-elevated"
      role="meter"
      aria-valuenow={Math.round(value)}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <div
        className={`h-full ${color} transition-[width] duration-200`}
        style={{ width: `${Math.min(value, 100)}%` }}
      />
    </div>
  );
}
