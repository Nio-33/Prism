import { EvidenceCard } from "./EvidenceCard";

interface MXRecord {
  priority: number;
  exchange: string;
}

interface SOARecord {
  mname: string;
  rname: string;
  serial: number;
}

interface DNSRecordsData {
  a?: string[];
  aaaa?: string[];
  mx?: MXRecord[];
  ns?: string[];
  soa?: SOARecord[];
  txt?: string[];
}

export function DNSRecordsCard({ data }: { data?: DNSRecordsData | null }) {
  if (!data) {
    return <EvidenceCard title="DNS Records" category="infrastructure" empty />;
  }

  const sections: { title: string; items: string[] }[] = [
    { title: "A", items: data.a ?? [] },
    { title: "AAAA", items: data.aaaa ?? [] },
    {
      title: "MX",
      items: (data.mx ?? []).map((m) => `${m.priority} · ${m.exchange}`),
    },
    { title: "NS", items: data.ns ?? [] },
    { title: "TXT", items: (data.txt ?? []).slice(0, 3) },
  ];

  const nonEmpty = sections.filter((s) => s.items.length > 0);
  if (nonEmpty.length === 0) {
    return (
      <EvidenceCard
        title="DNS Records"
        category="infrastructure"
        empty
        emptyHint="no records returned"
      />
    );
  }

  return (
    <EvidenceCard title="DNS Records" category="infrastructure">
      {nonEmpty.map((s) => (
        <div key={s.title} className="px-4 py-2">
          <div className="text-xs uppercase tracking-wider text-white/40 mb-1">
            {s.title}
            {s.title === "TXT" && (data.txt?.length ?? 0) > 3 && (
              <span className="ml-2 text-white/30 normal-case">
                ({data.txt!.length} total, showing 3)
              </span>
            )}
          </div>
          <div className="space-y-0.5">
            {s.items.map((item, i) => (
              <div
                key={i}
                className="font-mono text-xs text-white/85 truncate"
                title={item}
              >
                {item}
              </div>
            ))}
          </div>
        </div>
      ))}
    </EvidenceCard>
  );
}
