import { EvidenceCard, PillRow } from "./EvidenceCard";

interface OGData {
  og_present?: string[];
  og_missing?: string[];
  twitter_present?: string[];
  favicon?: boolean;
}

export function OGAssetsCard({ data }: { data?: OGData | null }) {
  if (!data) return <EvidenceCard title="Social / Open Graph" category="hygiene" empty />;

  const OG_TAGS = ["og:title", "og:description", "og:image", "og:url"];
  const present = new Set(data.og_present ?? []);

  const ogPills = OG_TAGS.map((t) => ({
    label: t,
    tone: (present.has(t) ? "good" : "bad") as "good" | "bad",
  }));

  const extraPills = [
    {
      label: "twitter:card",
      tone: ((data.twitter_present ?? []).includes("twitter:card")
        ? "good"
        : "bad") as "good" | "bad",
    },
    {
      label: "favicon",
      tone: (data.favicon ? "good" : "bad") as "good" | "bad",
    },
  ];

  return (
    <EvidenceCard title="Social / Open Graph" category="hygiene">
      <PillRow pills={[...ogPills, ...extraPills]} />
    </EvidenceCard>
  );
}
