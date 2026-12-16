import { useId } from "react";
import { cn } from "@jarvis/ui";
import { kinds, type Dag } from "./model";

// Resolve each layer only once all of its predecessors have been placed.
export function layout({ nodes, edges }: Dag) {
  const positions = new Map<string, { x: number; y: number }>();
  let depth = 0,
    rows = 0;
  while (positions.size < nodes.length) {
    const next = nodes.filter(
      (n) => !positions.has(n.id) && edges.every((e) => e.to !== n.id || positions.has(e.from)),
    );
    if (!next.length) return null;
    next.forEach((n, i) => positions.set(n.id, { x: depth * 208 + 8, y: i * 96 + 8 }));
    rows = Math.max(rows, next.length);
    depth++;
  }
  return { positions, width: depth * 208, height: rows * 96 };
}

export function Graph({
  dag,
  selected,
  onSelect,
}: {
  dag: Dag;
  selected?: string;
  onSelect?: (id: string) => void;
}) {
  const marker = useId();
  const grid = layout(dag);
  if (!grid)
    return (
      <p role="alert" className="text-danger">
        Check for a cycle or an unknown step.
      </p>
    );
  if (!dag.nodes.length)
    return (
      <p className="p-4 text-sm text-muted">
        Choose a step to begin. Connect steps to define execution order.
      </p>
    );
  return (
    <div
      className="max-h-80 overflow-auto rounded-lg border border-line bg-canvas p-2"
      aria-label="Workflow graph"
      role="group"
    >
      <div className="relative" style={{ width: grid.width, height: grid.height }}>
        <svg className="absolute inset-0 text-cyan" width={grid.width} height={grid.height} aria-hidden>
          <defs>
            <marker id={marker} markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
              <path d="M0 0 L6 3 L0 6 Z" fill="currentColor" />
            </marker>
          </defs>
          {dag.edges.map((edge) => {
            const a = grid.positions.get(edge.from),
              b = grid.positions.get(edge.to);
            if (!a || !b) return null;
            const start = a.x + 156,
              end = b.x - 4,
              mid = (start + end) / 2;
            const path =
              b.x - a.x > 208
                ? `M${start} ${a.y + 32} Q${start + 20} ${a.y + 32} ${start + 20} ${a.y + 77} L${end - 20} ${a.y + 77} L${end - 20} ${b.y + 32} H${end}`
                : `M${start} ${a.y + 32} C${mid} ${a.y + 32} ${mid} ${b.y + 32} ${end} ${b.y + 32}`;
            return (
              <path
                key={edge.from + "-" + edge.to}
                d={path}
                stroke="currentColor"
                fill="none"
                strokeWidth="1.5"
                strokeDasharray={edge.condition ? "5 3" : undefined}
                markerEnd={`url(#${marker})`}
              >
                <title>
                  {edge.from} → {edge.to} {edge.condition}
                </title>
              </path>
            );
          })}
        </svg>
        {dag.nodes.map((node) => {
          const pos = grid.positions.get(node.id)!;
          const title = node.label || (node.type === "tool_call" ? node.tool_name : "") || kinds[node.type];
          return (
            <button
              type="button"
              key={node.id}
              aria-pressed={selected === node.id}
              disabled={!onSelect}
              onClick={() => onSelect?.(node.id)}
              style={{ left: pos.x, top: pos.y, width: 156 }}
              className={cn(
                "absolute h-16 rounded-lg border bg-elevated p-2 text-left text-sm enabled:hover:border-cyan focus-visible:outline-cyan",
                selected === node.id ? "border-cyan" : "border-line",
              )}
            >
              <span className="block truncate font-mono text-xs text-muted">{node.id}</span>
              <span className={cn("block truncate", node.type === "approval" && "text-warn")}>{title}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
