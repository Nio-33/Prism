import { EvidenceCard, Field } from "./EvidenceCard";

interface CertData {
  subject_cn?: string;
  issuer_cn?: string;
  issuer_org?: string;
  not_before?: string;
  not_after?: string;
  san?: string[];
  error?: string;
}

export function SSLCertCard({ data }: { data?: CertData | null }) {
  if (!data || data.error) {
    return (
      <EvidenceCard
        title="SSL Certificate"
        category="security"
        empty
        emptyHint={data?.error ?? "not measured"}
      />
    );
  }

  const sanList = data.san ?? [];
  return (
    <EvidenceCard title="SSL Certificate" category="security">
      <Field label="Subject" value={data.subject_cn ?? "—"} />
      <Field
        label="Issuer"
        value={data.issuer_org ?? data.issuer_cn ?? "—"}
        mono={false}
      />
      <Field
        label="Valid from"
        value={data.not_before ? formatDate(data.not_before) : "—"}
      />
      <Field
        label="Expires"
        value={data.not_after ? formatDate(data.not_after) : "—"}
      />
      <Field
        label="SANs"
        value={
          sanList.length === 0
            ? "—"
            : sanList.length <= 3
            ? sanList.join(", ")
            : `${sanList.slice(0, 3).join(", ")} +${sanList.length - 3}`
        }
      />
    </EvidenceCard>
  );
}

function formatDate(iso: string): string {
  try {
    return new Date(iso).toLocaleDateString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  } catch {
    return iso;
  }
}
