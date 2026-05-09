import type { ScanHistoryEntry } from "@/lib/api";

interface Props {
  scans: ScanHistoryEntry[];
  width?: number;
  height?: number;
}

const GRADE_COLOR = (score: number | null) => {
  if (score === null) return "#444";
  if (score >= 90) return "#00C896";
  if (score >= 80) return "#A4DE02";
  if (score >= 70) return "#FFB04C";
  if (score >= 60) return "#FF6B3D";
  return "#E84855";
};

export function HistoryGraph({ scans, width = 720, height = 200 }: Props) {
  const completed = scans
    .filter((s) => s.overall_score !== null)
    .slice()
    .reverse(); // chronological

  if (completed.length === 0) {
    return (
      <div className="text-center text-white/40 py-12">
        No completed scans yet.
      </div>
    );
  }

  const padX = 24;
  const padY = 16;
  const innerW = width - padX * 2;
  const innerH = height - padY * 2;

  const xs = completed.map((_, i) =>
    completed.length === 1 ? padX + innerW / 2 : padX + (i / (completed.length - 1)) * innerW,
  );
  const ys = completed.map((s) => {
    const score = s.overall_score ?? 0;
    return padY + innerH - (score / 100) * innerH;
  });

  const pathD = xs.map((x, i) => `${i === 0 ? "M" : "L"}${x},${ys[i]}`).join(" ");

  return (
    <div className="bg-ink-light border border-white/5 rounded-md p-4">
      <svg width="100%" viewBox={`0 0 ${width} ${height}`}>
        {/* Score reference lines at 60/80/100 */}
        {[60, 80, 100].map((mark) => {
          const y = padY + innerH - (mark / 100) * innerH;
          return (
            <g key={mark}>
              <line
                x1={padX}
                y1={y}
                x2={width - padX}
                y2={y}
                stroke="rgba(255,255,255,0.06)"
                strokeDasharray="2,3"
              />
              <text x={4} y={y + 3} fill="rgba(255,255,255,0.3)" fontSize="9">
                {mark}
              </text>
            </g>
          );
        })}
        <path d={pathD} fill="none" stroke="#E8FF52" strokeWidth="1.5" />
        {xs.map((x, i) => (
          <circle
            key={i}
            cx={x}
            cy={ys[i]}
            r={3}
            fill={GRADE_COLOR(completed[i].overall_score)}
          />
        ))}
      </svg>
      <div className="mt-2 text-xs text-white/40 tabular flex justify-between">
        <span>{completed.length} scan(s)</span>
        <span>
          earliest: {new Date(completed[0].triggered_at).toLocaleDateString()} ·
          latest: {new Date(completed[completed.length - 1].triggered_at).toLocaleDateString()}
        </span>
      </div>
    </div>
  );
}
