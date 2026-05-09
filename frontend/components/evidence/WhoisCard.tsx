import { EvidenceCard, Field } from "./EvidenceCard";

interface WhoisData {
  registrar?: string | null;
  registrar_iana_id?: string | null;
  creation_date?: string | null;
  expiration_date?: string | null;
  updated_date?: string | null;
  name_servers?: string[];
  registrant_country?: string | null;
  status?: string[];
  error?: string;
}

export function WhoisCard({ data }: { data?: WhoisData | null }) {
  if (!data || data.error) {
    return (
      <EvidenceCard
        title="WHOIS / Registration"
        category="infrastructure"
        empty
        emptyHint={data?.error ?? "not measured"}
      />
    );
  }

  const ns = data.name_servers ?? [];
  return (
    <EvidenceCard title="WHOIS / Registration" category="infrastructure">
      <Field label="Registrar" value={data.registrar ?? "—"} mono={false} />
      <Field
        label="Registered"
        value={data.creation_date ? formatDate(data.creation_date) : "—"}
      />
      <Field
        label="Expires"
        value={data.expiration_date ? formatDate(data.expiration_date) : "—"}
      />
      <Field
        label="Updated"
        value={data.updated_date ? formatDate(data.updated_date) : "—"}
      />
      <Field
        label="Name servers"
        value={
          ns.length === 0
            ? "—"
            : ns.length <= 2
            ? ns.join(", ")
            : `${ns.slice(0, 2).join(", ")} +${ns.length - 2}`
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
