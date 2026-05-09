"use client";

import { useEffect, useState } from "react";
import { useCountUp } from "@/lib/useCountUp";
import type { Category } from "@/lib/types";

const CAT_COLOR: Record<Category, string> = {
  security: "bg-spectrum-security",
  performance: "bg-spectrum-performance",
  infrastructure: "bg-spectrum-infrastructure",
  hygiene: "bg-spectrum-hygiene",
};

const CAT_TEXT: Record<Category, string> = {
  security: "text-spectrum-security",
  performance: "text-spectrum-performance",
  infrastructure: "text-spectrum-infrastructure",
  hygiene: "text-spectrum-hygiene",
};

const STAGGER_MS = 180;
const CATS: Category[] = ["security", "performance", "infrastructure", "hygiene"];

export function CategoryBreakdown({
  scores,
}: {
  scores: Partial<Record<Category, number>>;
}) {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 w-full">
      {CATS.map((cat, idx) => (
        <CategoryTile
          key={cat}
          category={cat}
          score={scores[cat]}
          delayMs={idx * STAGGER_MS}
        />
      ))}
    </div>
  );
}

function CategoryTile({
  category,
  score,
  delayMs,
}: {
  category: Category;
  score: number | undefined;
  delayMs: number;
}) {
  // Hold off the bar fill until our staggered slot. Bar widths animate via
  // CSS transition so we just delay flipping the boolean.
  const [revealed, setRevealed] = useState(false);
  useEffect(() => {
    if (score === undefined) {
      setRevealed(false);
      return;
    }
    const t = window.setTimeout(() => setRevealed(true), delayMs);
    return () => window.clearTimeout(t);
  }, [score, delayMs]);

  const animatedScore = useCountUp(revealed && score !== undefined ? score : null, 800);

  return (
    <div className="bg-ink-light border border-white/5 rounded-md p-4">
      <div className={`text-xs uppercase tracking-wider ${CAT_TEXT[category]}`}>
        {category}
      </div>
      <div className="tabular text-3xl font-semibold mt-2">
        {score === undefined ? "—" : animatedScore}
      </div>
      <div className="mt-3 h-1 bg-white/10 rounded overflow-hidden">
        <div
          className={`h-full ${CAT_COLOR[category]} transition-all duration-700 ease-out`}
          style={{ width: revealed && score !== undefined ? `${score}%` : "0%" }}
        />
      </div>
    </div>
  );
}
