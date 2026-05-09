import { EvidenceCard, Field } from "./EvidenceCard";

interface ServerData {
  ip?: string;
  country?: string;
  country_code?: string;
  city?: string;
  org?: string;
  asn?: string;
  error?: string;
}

export function ServerInfoCard({ data }: { data?: ServerData | null }) {
  if (!data || data.error) {
    return (
      <EvidenceCard
        title="Server / Origin"
        category="infrastructure"
        empty
        emptyHint={data?.error ?? "not measured"}
      />
    );
  }

  const location = [data.city, data.country].filter(Boolean).join(", ");
  return (
    <EvidenceCard title="Server / Origin" category="infrastructure">
      <Field label="IP" value={data.ip ?? "—"} />
      <Field label="Location" value={location || "—"} mono={false} />
      <Field label="Org" value={data.org ?? "—"} mono={false} />
      <Field label="ASN" value={data.asn ?? "—"} />
    </EvidenceCard>
  );
}
