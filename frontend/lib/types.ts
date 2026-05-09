export type Severity = "critical" | "high" | "medium" | "low" | "info";
export type Status = "pass" | "warn" | "fail" | "error";
export type Category = "security" | "performance" | "infrastructure" | "hygiene";

export interface CheckEvent {
  check_id: string;
  status: Status;
  score: number;
  severity: Severity;
  observed_value: string | null;
  expected_value: string | null;
  remediation_id: string | null;
  completed_at: string;
}

/** Returned by GET /api/scans/{id}/checks. Includes raw_data for the
 * Evidence Grid; SSE events omit raw_data to keep messages light. */
export interface CheckResultDetail extends CheckEvent {
  raw_data: Record<string, unknown> | null;
}

export interface ScanCompleteEvent {
  status: string;
  overall_score: number;
  grade: string;
  category_scores: Partial<Record<Category, number>>;
  completed_at: string;
}

export interface ScanResponse {
  scan_id: string;
  domain: string;
  status: string;
  triggered_at: string;
  completed_at: string | null;
  overall_score: number | null;
  grade: string | null;
  trigger_source: string;
}
