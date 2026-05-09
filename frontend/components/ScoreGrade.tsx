const GRADE_COLOR: Record<string, string> = {
  "A+": "text-grade-a",
  A: "text-grade-a",
  "A-": "text-grade-a",
  "B+": "text-grade-b",
  B: "text-grade-b",
  "B-": "text-grade-b",
  "C+": "text-grade-c",
  C: "text-grade-c",
  "C-": "text-grade-c",
  D: "text-grade-d",
  F: "text-grade-f",
};

export function ScoreGrade({
  grade,
  score,
}: {
  grade: string | null;
  score: number | null;
}) {
  const colorClass = grade ? GRADE_COLOR[grade] ?? "text-white" : "text-white/30";
  return (
    <div className="flex flex-col items-center">
      <div className={`tabular text-9xl font-bold leading-none ${colorClass}`}>
        {grade ?? "—"}
      </div>
      <div className="mt-3 tabular text-sm text-white/40">
        {score !== null ? `${score} / 100` : "scoring…"}
      </div>
    </div>
  );
}
