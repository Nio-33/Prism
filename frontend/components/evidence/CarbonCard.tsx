import { EvidenceCard, Field } from "./EvidenceCard";

interface CarbonData {
  html_bytes?: number;
  co2_grams_per_load?: number;
  kwh_per_load?: number;
  method?: string;
  error?: string;
}

export function CarbonCard({ data }: { data?: CarbonData | null }) {
  if (!data || data.error) {
    return (
      <EvidenceCard
        title="Carbon Footprint"
        category="hygiene"
        empty
        emptyHint={data?.error ?? "not measured"}
      />
    );
  }

  const co2 = data.co2_grams_per_load ?? 0;
  const bytesKB = ((data.html_bytes ?? 0) / 1024).toFixed(1);
  const tone =
    co2 < 0.5
      ? "text-grade-a"
      : co2 < 1.0
      ? "text-grade-b"
      : co2 < 2.0
      ? "text-grade-c"
      : "text-grade-f";

  return (
    <EvidenceCard title="Carbon Footprint" category="hygiene">
      <div className="px-4 py-3 border-b border-white/5">
        <div className={`tabular text-2xl font-semibold ${tone}`}>
          {co2.toFixed(2)}g CO2
        </div>
        <div className="text-xs text-white/40 mt-0.5">per page visit</div>
      </div>
      <Field label="HTML size" value={`${bytesKB} KB`} />
      <Field
        label="Energy / visit"
        value={`${(data.kwh_per_load ?? 0).toFixed(6)} kWh`}
      />
      <div className="px-4 py-2 text-xs text-white/30">
        v1: HTML body only. Full asset transfer in v1.5.
      </div>
    </EvidenceCard>
  );
}
