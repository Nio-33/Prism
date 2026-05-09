import { EvidenceCard } from "./EvidenceCard";

interface TrackersData {
  trackers?: string[];
  evidence?: { label: string; sample_url: string }[];
}

export function TrackersCard({ data }: { data?: TrackersData | null }) {
  if (!data) return <EvidenceCard title="Third-party Trackers" category="hygiene" empty />;

  const trackers = data.trackers ?? [];
  if (trackers.length === 0) {
    return (
      <EvidenceCard
        title="Third-party Trackers"
        category="hygiene"
        empty
        emptyHint="no analytics, ad, or tag-manager scripts detected"
      />
    );
  }

  return (
    <EvidenceCard title="Third-party Trackers" category="hygiene">
      <div className="px-4 py-3 flex flex-wrap gap-2">
        {trackers.map((t) => (
          <span
            key={t}
            className="tabular text-xs font-semibold px-2 py-0.5 rounded bg-white/10 text-white/70"
          >
            {t}
          </span>
        ))}
      </div>
      <div className="px-4 py-2 text-xs text-white/40 border-t border-white/5">
        {trackers.length} third-party tracker(s) loaded
      </div>
    </EvidenceCard>
  );
}
