import type { CheckEvent, Severity } from "@/lib/types";
import { CheckCard } from "./CheckCard";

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

export function CheckList({
  checks,
  techStack,
}: {
  checks: CheckEvent[];
  techStack?: string;
}) {
  if (checks.length === 0) {
    return (
      <div className="text-center text-white/30 py-12">Waiting for results…</div>
    );
  }

  const sorted = [...checks].sort(sortChecks);

  return (
    <div>
      {sorted.map((c) => (
        <CheckCard key={c.check_id} check={c} techStack={techStack} />
      ))}
    </div>
  );
}
