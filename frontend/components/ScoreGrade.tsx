"use client";

import { scoreToGrade } from "@/lib/grade";
import { useCountUp } from "@/lib/useCountUp";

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

/**
 * Animated grade reveal:
 *  - Score number counts up from 0 → final over ~1.2s with ease-out
 *  - The letter morphs as the count crosses thresholds (F → D → C- → C → C+ → B-, etc.)
 *  - Color of the letter tracks the current animated grade, not the final one,
 *    so the reveal goes red → orange → yellow → green as it climbs
 */
export function ScoreGrade({
  grade,
  score,
}: {
  grade: string | null;
  score: number | null;
}) {
  const animated = useCountUp(score, 1200);
  const displayLetter = score === null ? "—" : scoreToGrade(animated);
  const colorClass =
    score === null ? "text-white/30" : (GRADE_COLOR[displayLetter] ?? "text-white");

  return (
    <div className="flex flex-col items-center">
      <div
        className={`tabular text-9xl font-bold leading-none transition-colors duration-300 ${colorClass}`}
        aria-live="polite"
        aria-label={grade ? `Grade ${grade}, score ${score} out of 100` : "scoring"}
      >
        {displayLetter}
      </div>
      <div className="mt-3 tabular text-sm text-white/40">
        {score !== null ? `${animated} / 100` : "scoring…"}
      </div>
    </div>
  );
}
