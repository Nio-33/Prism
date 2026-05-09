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

export function CategoryBreakdown({
  scores,
}: {
  scores: Partial<Record<Category, number>>;
}) {
  const cats: Category[] = ["security", "performance", "infrastructure", "hygiene"];
  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 w-full">
      {cats.map((cat) => {
        const score = scores[cat];
        return (
          <div key={cat} className="bg-ink-light border border-white/5 rounded-md p-4">
            <div className={`text-xs uppercase tracking-wider ${CAT_TEXT[cat]}`}>
              {cat}
            </div>
            <div className="tabular text-3xl font-semibold mt-2">
              {score !== undefined ? score : "—"}
            </div>
            <div className="mt-3 h-1 bg-white/10 rounded overflow-hidden">
              {score !== undefined && (
                <div
                  className={`h-full ${CAT_COLOR[cat]} transition-all duration-700`}
                  style={{ width: `${score}%` }}
                />
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
