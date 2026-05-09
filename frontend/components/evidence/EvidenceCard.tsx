import type { ReactNode } from "react";

/**
 * Shared container for one evidence panel — title bar, optional accent stripe
 * down the left edge tinted by category, and a body that renders Field rows.
 *
 * Skip rendering entirely if the underlying check didn't run (no data) — this
 * keeps the grid from showing empty placeholders for every check that errored.
 */
export function EvidenceCard({
  title,
  category,
  children,
  empty = false,
  emptyHint,
}: {
  title: string;
  category?: "security" | "performance" | "infrastructure" | "hygiene";
  children: ReactNode;
  empty?: boolean;
  emptyHint?: string;
}) {
  if (empty) {
    return (
      <div className="bg-ink-light border border-white/5 rounded-md overflow-hidden">
        <Header title={title} category={category} />
        <div className="px-4 py-3 text-xs text-white/30">
          {emptyHint ?? "no data"}
        </div>
      </div>
    );
  }

  return (
    <div className="bg-ink-light border border-white/5 rounded-md overflow-hidden">
      <Header title={title} category={category} />
      <div className="divide-y divide-white/5">{children}</div>
    </div>
  );
}

function Header({
  title,
  category,
}: {
  title: string;
  category?: "security" | "performance" | "infrastructure" | "hygiene";
}) {
  const accent =
    category === "security"
      ? "border-l-spectrum-security"
      : category === "performance"
      ? "border-l-spectrum-performance"
      : category === "infrastructure"
      ? "border-l-spectrum-infrastructure"
      : category === "hygiene"
      ? "border-l-spectrum-hygiene"
      : "border-l-white/20";
  return (
    <div className={`border-l-2 ${accent} px-4 py-2 bg-white/[0.02]`}>
      <h3 className="text-xs uppercase tracking-wider text-white/60 font-medium">
        {title}
      </h3>
    </div>
  );
}

export function Field({
  label,
  value,
  mono = true,
}: {
  label: string;
  value: ReactNode;
  mono?: boolean;
}) {
  return (
    <div className="px-4 py-2 flex items-baseline justify-between gap-3 text-sm">
      <span className="text-white/40 text-xs uppercase tracking-wider flex-shrink-0">
        {label}
      </span>
      <span
        className={`text-right text-white/85 truncate min-w-0 ${
          mono ? "font-mono text-xs" : ""
        }`}
        title={typeof value === "string" ? value : undefined}
      >
        {value ?? <span className="text-white/30">—</span>}
      </span>
    </div>
  );
}

export function PillRow({
  pills,
}: {
  pills: { label: string; tone: "good" | "warn" | "bad" | "info" }[];
}) {
  const tones: Record<string, string> = {
    good: "bg-grade-a/15 text-grade-a",
    warn: "bg-grade-c/15 text-grade-c",
    bad: "bg-grade-f/15 text-grade-f",
    info: "bg-white/10 text-white/60",
  };
  return (
    <div className="px-4 py-3 flex flex-wrap gap-2">
      {pills.map((p, i) => (
        <span
          key={i}
          className={`tabular text-xs font-semibold px-2 py-0.5 rounded ${tones[p.tone]}`}
        >
          {p.label}
        </span>
      ))}
    </div>
  );
}
