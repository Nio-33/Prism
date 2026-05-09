import { EvidenceCard, Field } from "./EvidenceCard";

interface TLSData {
  tls_1_2?: boolean;
  tls_1_3?: boolean;
}

export function TLSCard({ data }: { data?: TLSData | null }) {
  if (!data) return <EvidenceCard title="TLS Connection" category="security" empty />;

  const protocols: string[] = [];
  if (data.tls_1_3) protocols.push("TLS 1.3");
  if (data.tls_1_2) protocols.push("TLS 1.2");

  return (
    <EvidenceCard title="TLS Connection" category="security">
      <Field
        label="TLS 1.3"
        value={
          data.tls_1_3 ? (
            <span className="text-grade-a">supported</span>
          ) : (
            <span className="text-grade-f">not negotiated</span>
          )
        }
      />
      <Field
        label="TLS 1.2"
        value={
          data.tls_1_2 ? (
            <span className="text-grade-a">supported</span>
          ) : (
            <span className="text-grade-f">not negotiated</span>
          )
        }
      />
      <Field
        label="Active"
        value={protocols[0] ?? "—"}
      />
    </EvidenceCard>
  );
}
