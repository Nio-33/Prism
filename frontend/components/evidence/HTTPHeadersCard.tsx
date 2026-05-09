"use client";

import { useState } from "react";
import { EvidenceCard } from "./EvidenceCard";

interface HeadersData {
  status_code?: number;
  headers?: Record<string, string>;
  set_cookie_count?: number;
  error?: string;
}

const PRIORITY_ORDER = [
  "server",
  "x-powered-by",
  "content-type",
  "content-length",
  "content-encoding",
  "cache-control",
  "expires",
  "date",
  "etag",
  "last-modified",
  "vary",
];

export function HTTPHeadersCard({ data }: { data?: HeadersData | null }) {
  const [expanded, setExpanded] = useState(false);

  if (!data || data.error) {
    return (
      <EvidenceCard
        title="HTTP Headers"
        category="infrastructure"
        empty
        emptyHint={data?.error ?? "not measured"}
      />
    );
  }

  const headers = data.headers ?? {};
  const entries = sortHeaders(Object.entries(headers));
  const visible = expanded ? entries : entries.slice(0, 6);
  const hidden = entries.length - visible.length;

  return (
    <EvidenceCard title="HTTP Headers" category="infrastructure">
      <div className="px-4 py-2 text-xs text-white/40 border-b border-white/5">
        status {data.status_code ?? "?"} · {entries.length} headers
      </div>
      {visible.map(([name, value]) => (
        <div key={name} className="px-4 py-1.5">
          <div className="flex items-baseline justify-between gap-2 text-xs">
            <span className="font-mono text-white/40 truncate flex-shrink-0 max-w-[40%]">
              {name}
            </span>
            <span
              className="font-mono text-white/85 truncate text-right min-w-0"
              title={value}
            >
              {value}
            </span>
          </div>
        </div>
      ))}
      {hidden > 0 && (
        <button
          type="button"
          onClick={() => setExpanded(true)}
          className="px-4 py-2 text-xs text-accent hover:underline w-full text-left"
        >
          show {hidden} more →
        </button>
      )}
    </EvidenceCard>
  );
}

function sortHeaders(entries: [string, string][]): [string, string][] {
  return [...entries].sort((a, b) => {
    const ai = PRIORITY_ORDER.indexOf(a[0].toLowerCase());
    const bi = PRIORITY_ORDER.indexOf(b[0].toLowerCase());
    if (ai >= 0 && bi >= 0) return ai - bi;
    if (ai >= 0) return -1;
    if (bi >= 0) return 1;
    return a[0].localeCompare(b[0]);
  });
}
