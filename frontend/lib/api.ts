import type { CheckResultDetail, ScanResponse } from "./types";

/**
 * Resolve the API base URL for the current execution context.
 *
 * - Browser (`window` exists): use a relative URL so Next.js's proxy rewrite
 *   in next.config.js forwards it to the backend.
 * - Server (SSR / route handlers): use an absolute URL because the server
 *   has no host context to resolve a relative `/api/...` against.
 *
 * `PRISM_API_INTERNAL_URL` is the server-only variable; without it we fall
 * back to the same value the browser would hit through the proxy.
 */
function apiBase(): string {
  if (typeof window !== "undefined") return "";
  return (
    process.env.PRISM_API_INTERNAL_URL ||
    process.env.NEXT_PUBLIC_API_BASE_URL ||
    "http://127.0.0.1:8000"
  );
}

export async function getScan(scanId: string): Promise<ScanResponse> {
  const res = await fetch(`${apiBase()}/api/scans/${scanId}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`scan ${scanId} not found`);
  return res.json();
}

export async function getScanChecks(scanId: string): Promise<CheckResultDetail[]> {
  const res = await fetch(`${apiBase()}/api/scans/${scanId}/checks`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`checks for scan ${scanId} unavailable`);
  return res.json();
}

export interface DomainSummary {
  domain: string;
  first_scanned_at: string | null;
  last_scanned_at: string | null;
  latest_score: number | null;
  latest_grade: string | null;
  latest_category_scores: Record<string, number> | null;
}

export interface ScanHistoryEntry {
  scan_id: string;
  triggered_at: string;
  completed_at: string | null;
  status: string;
  trigger_source: string;
  overall_score: number | null;
  grade: string | null;
}

export async function getDomain(domain: string): Promise<DomainSummary> {
  const res = await fetch(
    `${apiBase()}/api/domains/${encodeURIComponent(domain)}`,
    { cache: "no-store" },
  );
  if (!res.ok) throw new Error(`domain ${domain} not found`);
  return res.json();
}

export async function getDomainScans(
  domain: string,
  limit = 30,
): Promise<ScanHistoryEntry[]> {
  const res = await fetch(
    `${apiBase()}/api/domains/${encodeURIComponent(domain)}/scans?limit=${limit}`,
    { cache: "no-store" },
  );
  if (!res.ok) throw new Error(`scan history for ${domain} unavailable`);
  return res.json();
}

export interface RemediationCard {
  check_id: string;
  stack: string;
  severity: string | null;
  last_reviewed: string | null;
  body_markdown: string;
}

export async function getRemediation(
  checkId: string,
  stack: string = "generic",
): Promise<RemediationCard> {
  // Always called from a "use client" component → relative URL is fine.
  const res = await fetch(
    `/api/remediations/${encodeURIComponent(checkId)}?stack=${encodeURIComponent(stack)}`,
    { cache: "force-cache" },
  );
  if (!res.ok) throw new Error(`no remediation for ${checkId}`);
  return res.json();
}
