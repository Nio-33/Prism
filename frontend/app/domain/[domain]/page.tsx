import Link from "next/link";
import { notFound } from "next/navigation";
import { CategoryBreakdown } from "@/components/CategoryBreakdown";
import { HistoryGraph } from "@/components/HistoryGraph";
import { PrismLogo } from "@/components/PrismLogo";
import { ScoreGrade } from "@/components/ScoreGrade";
import { getDomain, getDomainScans, type DomainSummary, type ScanHistoryEntry } from "@/lib/api";
import type { Category } from "@/lib/types";

export default async function DomainPage({
  params,
}: {
  params: Promise<{ domain: string }>;
}) {
  const { domain } = await params;
  const decodedDomain = decodeURIComponent(domain);

  let summary: DomainSummary;
  let history: ScanHistoryEntry[];
  try {
    [summary, history] = await Promise.all([
      getDomain(decodedDomain),
      getDomainScans(decodedDomain, 30),
    ]);
  } catch {
    notFound();
  }

  return (
    <main className="relative z-10 min-h-screen">
      <header className="px-8 py-6 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-3">
          <PrismLogo size={28} />
          <span className="font-semibold tracking-tight">Prism</span>
        </Link>
        <Link
          href="/"
          className="px-4 py-2 bg-accent text-ink font-semibold rounded-md hover:bg-accent-dim transition-colors text-sm"
        >
          + New scan
        </Link>
      </header>

      <div className="px-8 py-8 max-w-5xl mx-auto">
        <div className="text-sm text-white/40">DOMAIN</div>
        <h1 className="mt-1 text-3xl font-semibold tracking-tight tabular">
          {summary.domain}
        </h1>

        <div className="mt-12 flex flex-col items-center gap-6">
          <ScoreGrade
            grade={summary.latest_grade}
            score={summary.latest_score}
          />
          {summary.last_scanned_at && (
            <div className="text-sm text-white/40 tabular">
              Last scanned{" "}
              {new Date(summary.last_scanned_at).toLocaleString()}
            </div>
          )}
        </div>

        <div className="mt-12">
          <CategoryBreakdown
            scores={
              (summary.latest_category_scores as Partial<Record<Category, number>>) ?? {}
            }
          />
        </div>

        <section className="mt-12">
          <h2 className="text-sm uppercase tracking-wider text-white/40 mb-4">
            Score history
          </h2>
          <HistoryGraph scans={history} />
        </section>

        <section className="mt-12">
          <h2 className="text-sm uppercase tracking-wider text-white/40 mb-4">
            Scans
          </h2>
          <div className="bg-ink-light border border-white/5 rounded-md divide-y divide-white/5">
            {history.map((s) => (
              <Link
                key={s.scan_id}
                href={`/scan/${s.scan_id}`}
                className="flex items-center justify-between px-4 py-3 hover:bg-white/2 transition-colors"
              >
                <div className="flex items-center gap-3">
                  <span className="text-xs px-2 py-0.5 rounded bg-white/5 text-white/60 uppercase tracking-wider">
                    {s.trigger_source ?? s.status}
                  </span>
                  <span className="text-sm text-white/80 tabular">
                    {new Date(s.triggered_at).toLocaleString()}
                  </span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="tabular text-sm text-white/60">
                    {s.overall_score ?? "—"}
                  </span>
                  <span className="tabular text-sm font-semibold text-white">
                    {s.grade ?? s.status}
                  </span>
                </div>
              </Link>
            ))}
            {history.length === 0 && (
              <div className="text-center text-white/40 py-12">No scans yet.</div>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}
