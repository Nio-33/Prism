"use client";

import { useState } from "react";
import { RemediationViewer } from "./RemediationViewer";
import type { CheckEvent, Status } from "@/lib/types";

const STATUS_LABEL: Record<Status, string> = {
  pass: "PASS",
  warn: "WARN",
  fail: "FAIL",
  error: "ERR",
};

const STATUS_BG: Record<Status, string> = {
  pass: "bg-grade-a/20 text-grade-a",
  warn: "bg-grade-c/20 text-grade-c",
  fail: "bg-grade-f/20 text-grade-f",
  error: "bg-white/10 text-white/40",
};

export function CheckCard({
  check,
  techStack,
}: {
  check: CheckEvent;
  techStack?: string;
}) {
  const [expanded, setExpanded] = useState(false);
  const expandable =
    check.status === "fail" || check.status === "warn" || check.status === "error";

  return (
    <div className="border-b border-white/5 last:border-b-0">
      <button
        type="button"
        onClick={() => expandable && setExpanded((v) => !v)}
        disabled={!expandable}
        aria-expanded={expanded}
        className={`w-full py-3 flex items-center justify-between gap-4 text-left ${
          expandable ? "cursor-pointer hover:bg-white/2" : "cursor-default"
        }`}
      >
        <div className="flex items-center gap-3 min-w-0">
          <span
            className={`tabular text-xs font-bold px-2 py-1 rounded ${STATUS_BG[check.status]}`}
          >
            {STATUS_LABEL[check.status]}
          </span>
          <span className="text-sm text-white/80 truncate">{check.check_id}</span>
        </div>
        <div className="flex items-center gap-3 flex-shrink-0">
          <span className="text-sm text-white/40 truncate max-w-md hidden sm:inline">
            {check.observed_value}
          </span>
          <span className="tabular text-sm font-semibold text-white/70 w-10 text-right">
            {check.score}
          </span>
          {expandable && (
            <span
              className={`text-white/40 transition-transform ${expanded ? "rotate-90" : ""}`}
            >
              ›
            </span>
          )}
        </div>
      </button>

      {expanded && expandable && (
        <div className="px-4 pb-4 pt-2 bg-ink/40">
          <RemediationViewer checkId={check.check_id} initialStack={techStack ?? "generic"} />
        </div>
      )}
    </div>
  );
}
