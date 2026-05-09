import { EvidenceCard, PillRow } from "./EvidenceCard";

/**
 * Composite security-headers panel — pulls signals from each header check's
 * raw_data into a single at-a-glance grid, similar to Web Check's "HTTP
 * Security" panel.
 */
interface HeaderSignals {
  hsts?: { header?: string; max_age?: number; include_subdomains?: boolean; preload?: boolean };
  csp?: { header?: string; unsafe_inline?: boolean; unsafe_eval?: boolean };
  frame_options?: { x_frame_options?: string | null; csp_has_frame_ancestors?: boolean };
  content_type_options?: { header?: string | null };
  referrer_policy?: { header?: string; effective_policy?: string };
  permissions_policy?: { header?: string; feature_policy?: string };
  cors?: { acao?: string | null; acac?: string | null };
}

export function HeadersCard({ s }: { s: HeaderSignals }) {
  const pills = [
    {
      label: "HSTS",
      tone: pillTone(
        Boolean(s.hsts?.header) &&
          Boolean(s.hsts?.include_subdomains) &&
          (s.hsts?.max_age ?? 0) >= 15_552_000,
        Boolean(s.hsts?.header),
      ),
    },
    {
      label: "CSP",
      tone: pillTone(
        Boolean(s.csp?.header) && !s.csp?.unsafe_inline && !s.csp?.unsafe_eval,
        Boolean(s.csp?.header),
      ),
    },
    {
      label: "X-Frame-Options",
      tone: pillTone(
        Boolean(s.frame_options?.x_frame_options) ||
          Boolean(s.frame_options?.csp_has_frame_ancestors),
        false,
      ),
    },
    {
      label: "X-Content-Type-Options",
      tone: pillTone(
        s.content_type_options?.header?.toLowerCase() === "nosniff",
        false,
      ),
    },
    {
      label: "Referrer-Policy",
      tone: pillTone(Boolean(s.referrer_policy?.header), false),
    },
    {
      label: "Permissions-Policy",
      tone: pillTone(
        Boolean(s.permissions_policy?.header),
        Boolean(s.permissions_policy?.feature_policy),
      ),
    },
    {
      label:
        s.cors?.acao === "*" && s.cors?.acac?.toLowerCase() === "true"
          ? "CORS (UNSAFE)"
          : "CORS",
      tone:
        s.cors?.acao === "*" && s.cors?.acac?.toLowerCase() === "true"
          ? ("bad" as const)
          : s.cors?.acao
          ? ("warn" as const)
          : ("good" as const),
    },
  ];

  return (
    <EvidenceCard title="HTTP Security Headers" category="security">
      <PillRow pills={pills} />
    </EvidenceCard>
  );
}

function pillTone(good: boolean, partial: boolean): "good" | "warn" | "bad" {
  if (good) return "good";
  if (partial) return "warn";
  return "bad";
}
