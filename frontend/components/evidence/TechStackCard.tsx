import { EvidenceCard } from "./EvidenceCard";

interface TechStackData {
  detected?: string[];
  evidence?: { label: string; via: string; header?: string; value?: string; pattern?: string }[];
}

interface CDNData {
  cdn?: string | null;
  matched_header?: string;
  value?: string;
}

export function TechStackCard({
  techStack,
  cdn,
}: {
  techStack?: TechStackData | null;
  cdn?: CDNData | null;
}) {
  const detected = techStack?.detected ?? [];
  const cdnName = cdn?.cdn;

  if (detected.length === 0 && !cdnName) {
    return (
      <EvidenceCard
        title="Tech Stack"
        category="infrastructure"
        empty
        emptyHint="nothing fingerprinted (we use a small ruleset; v1.1 will load the full Wappalyzer set)"
      />
    );
  }

  return (
    <EvidenceCard title="Tech Stack" category="infrastructure">
      <div className="px-4 py-3 flex flex-wrap gap-2">
        {cdnName && (
          <span className="tabular text-xs font-semibold px-2 py-0.5 rounded bg-spectrum-infrastructure/15 text-spectrum-infrastructure">
            CDN: {cdnName}
          </span>
        )}
        {detected.map((label) => (
          <span
            key={label}
            className="tabular text-xs font-semibold px-2 py-0.5 rounded bg-white/10 text-white/70"
          >
            {label}
          </span>
        ))}
      </div>
    </EvidenceCard>
  );
}
