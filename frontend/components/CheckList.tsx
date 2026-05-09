"use client";

import { useState } from "react";
import { CheckCard } from "./CheckCard";
import type { CheckEvent, Severity } from "@/lib/types";

const SEVERITY_RANK: Record<Severity, number> = {
  critical: 0,
  high: 1,
  medium: 2,
  low: 3,
  info: 4,
};

function sortChecks(a: CheckEvent, b: CheckEvent) {
  // Failures first, then by severity, then alphabetical.
  const aFailed = a.status === "fail" || a.status === "error" ? 0 : 1;
  const bFailed = b.status === "fail" || b.status === "error" ? 0 : 1;
  if (aFailed !== bFailed) return aFailed - bFailed;
  const aSev = SEVERITY_RANK[a.severity] ?? 99;
  const bSev = SEVERITY_RANK[b.severity] ?? 99;
  if (aSev !== bSev) return aSev - bSev;
  return a.check_id.localeCompare(b.check_id);
}

/**
 * Owns the accordion expansion state — only one CheckCard can be expanded
 * at a time. Clicking the open one closes it; clicking another swaps which
 * one is open.
 */
export function CheckList({
  checks,
  techStack,
}: {
  checks: CheckEvent[];
  techStack?: string;
}) {
  const [expandedId, setExpandedId] = useState<string | null>(null);

  if (checks.length === 0) {
    return (
      <div className="text-center text-white/30 py-12">Waiting for results…</div>
    );
  }

  const sorted = [...checks].sort(sortChecks);

  return (
    <div>
      {sorted.map((c) => (
        <CheckCard
          key={c.check_id}
          check={c}
          techStack={techStack}
          expanded={expandedId === c.check_id}
          onToggle={() =>
            setExpandedId((prev) => (prev === c.check_id ? null : c.check_id))
          }
        />
      ))}
    </div>
  );
}
