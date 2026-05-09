import { EvidenceCard } from "./EvidenceCard";

interface RedirectsData {
  hops?: { url: string; status: number }[];
  has_downgrade?: boolean;
  looped?: boolean;
  final_status?: number | null;
  error?: string;
}

export function RedirectsCard({ data }: { data?: RedirectsData | null }) {
  if (!data || data.error) {
    return (
      <EvidenceCard
        title="Redirect Chain"
        category="infrastructure"
        empty
        emptyHint={data?.error ?? "not measured"}
      />
    );
  }

  const hops = data.hops ?? [];
  return (
    <EvidenceCard title="Redirect Chain" category="infrastructure">
      <div className="px-4 py-3 space-y-2">
        {hops.length === 0 && (
          <div className="text-xs text-white/40">no hops captured</div>
        )}
        {hops.map((hop, i) => (
          <div key={i} className="flex items-baseline gap-2 text-xs">
            <span className="text-white/30 w-4 text-right tabular">{i + 1}</span>
            <span className="font-mono text-white/85 truncate flex-1" title={hop.url}>
              {hop.url}
            </span>
            <span
              className={`tabular font-semibold ${
                hop.status >= 200 && hop.status < 300
                  ? "text-grade-a"
                  : hop.status >= 300 && hop.status < 400
                  ? "text-grade-c"
                  : "text-grade-f"
              }`}
            >
              {hop.status}
            </span>
          </div>
        ))}
        {data.has_downgrade && (
          <div className="text-xs text-grade-f">⚠ HTTPS → HTTP downgrade</div>
        )}
        {data.looped && (
          <div className="text-xs text-grade-f">⚠ redirect loop</div>
        )}
      </div>
    </EvidenceCard>
  );
}
