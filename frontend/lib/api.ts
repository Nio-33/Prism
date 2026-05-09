import type { ScanResponse } from "./types";

export async function getScan(scanId: string): Promise<ScanResponse> {
  const res = await fetch(`/api/scans/${scanId}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`scan ${scanId} not found`);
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
  const res = await fetch(`/api/domains/${encodeURIComponent(domain)}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`domain ${domain} not found`);
  return res.json();
}

export async function getDomainScans(
  domain: string,
  limit = 30,
): Promise<ScanHistoryEntry[]> {
  const res = await fetch(
    `/api/domains/${encodeURIComponent(domain)}/scans?limit=${limit}`,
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
  const res = await fetch(
    `/api/remediations/${encodeURIComponent(checkId)}?stack=${encodeURIComponent(stack)}`,
    { cache: "force-cache" },
  );
  if (!res.ok) throw new Error(`no remediation for ${checkId}`);
  return res.json();
}
