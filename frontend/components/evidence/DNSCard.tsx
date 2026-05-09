import { EvidenceCard, PillRow } from "./EvidenceCard";

interface DNSData {
  spf?: { pass: boolean; records?: string[]; error?: string };
  dmarc?: { pass: boolean; records?: string[]; error?: string };
  dnssec?: { pass: boolean; key_count?: number; error?: string };
  caa?: { pass: boolean; records?: string[]; error?: string };
}

export function DNSCard({ data }: { data?: DNSData | null }) {
  if (!data) {
    return <EvidenceCard title="DNS Security" category="security" empty />;
  }

  const pills = [
    { key: "SPF", state: data.spf?.pass },
    { key: "DMARC", state: data.dmarc?.pass },
    { key: "DNSSEC", state: data.dnssec?.pass },
    { key: "CAA", state: data.caa?.pass },
  ].map((p) => ({
    label: p.key,
    tone: (p.state ? "good" : "bad") as "good" | "bad",
  }));

  return (
    <EvidenceCard title="DNS Security" category="security">
      <PillRow pills={pills} />
      {data.spf?.records?.[0] && (
        <Detail label="SPF record" value={data.spf.records[0]} />
      )}
      {data.dmarc?.records?.[0] && (
        <Detail label="DMARC record" value={data.dmarc.records[0]} />
      )}
      {data.caa?.records && data.caa.records.length > 0 && (
        <Detail label="CAA records" value={data.caa.records.join("; ")} />
      )}
    </EvidenceCard>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div className="px-4 py-2">
      <div className="text-xs uppercase tracking-wider text-white/40">
        {label}
      </div>
      <div className="mt-1 font-mono text-xs text-white/80 break-all">
        {value}
      </div>
    </div>
  );
}
