import { EvidenceCard } from "./EvidenceCard";

interface CookieAnalysis {
  name: string;
  secure: boolean;
  http_only: boolean;
  samesite: string | null;
  issues: string[];
}

interface CookiesData {
  cookies?: CookieAnalysis[];
  cookie_count?: number;
}

export function CookiesCard({ data }: { data?: CookiesData | null }) {
  if (!data) return <EvidenceCard title="Cookies" category="security" empty />;

  const cookies = data.cookies ?? [];
  if (cookies.length === 0) {
    return (
      <EvidenceCard
        title="Cookies"
        category="security"
        empty
        emptyHint="no cookies set"
      />
    );
  }

  return (
    <EvidenceCard title="Cookies" category="security">
      <div className="divide-y divide-white/5">
        {cookies.map((c) => (
          <div key={c.name} className="px-4 py-2">
            <div className="flex items-baseline justify-between gap-2 text-sm">
              <span className="font-mono text-xs text-white/85 truncate flex-1">
                {c.name}
              </span>
              <span className="flex gap-1">
                <Flag on={c.secure} label="Secure" />
                <Flag on={c.http_only} label="HttpOnly" />
                <Flag on={!!c.samesite} label={c.samesite ? `SameSite=${c.samesite}` : "SameSite"} />
              </span>
            </div>
            {c.issues.length > 0 && (
              <div className="mt-1 text-xs text-grade-c">
                {c.issues.join(" · ")}
              </div>
            )}
          </div>
        ))}
      </div>
    </EvidenceCard>
  );
}

function Flag({ on, label }: { on: boolean; label: string }) {
  return (
    <span
      className={`tabular text-[10px] font-semibold px-1.5 py-0.5 rounded ${
        on ? "bg-grade-a/15 text-grade-a" : "bg-grade-f/15 text-grade-f"
      }`}
    >
      {label}
    </span>
  );
}
