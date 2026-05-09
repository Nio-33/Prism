"use client";

import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { CodeBlock } from "./CodeBlock";
import { getRemediation, type RemediationCard } from "@/lib/api";

interface Props {
  checkId: string;
  initialStack?: string;
}

const STACKS = [
  "generic",
  "vercel",
  "netlify",
  "cloudflare",
  "nginx",
  "apache",
  "caddy",
  "aws-cloudfront",
  "nextjs",
  "express",
];

export function RemediationViewer({ checkId, initialStack = "generic" }: Props) {
  const [stack, setStack] = useState(initialStack);
  const [card, setCard] = useState<RemediationCard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    getRemediation(checkId, stack)
      .then((c) => {
        if (!cancelled) setCard(c);
      })
      .catch((e) => {
        if (!cancelled) setError(e instanceof Error ? e.message : "fetch failed");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [checkId, stack]);

  if (loading) {
    return <div className="text-sm text-white/40 py-4">Loading remediation…</div>;
  }
  if (error || !card) {
    return (
      <div className="text-sm text-white/40 py-4">
        No remediation card for <code className="text-white/60">{checkId}</code> on{" "}
        <code className="text-white/60">{stack}</code> yet —{" "}
        <a
          href="https://github.com/Nio-33/Prism/blob/main/docs/REMEDIATION_AUTHORING.md"
          target="_blank"
          rel="noreferrer"
          className="text-accent hover:underline"
        >
          contribute one
        </a>
        .
        <div className="mt-3">
          <StackPicker value={stack} onChange={setStack} />
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4 text-xs text-white/40 flex-wrap gap-2">
        <div className="flex items-center gap-3">
          <span className="px-2 py-0.5 rounded bg-white/5 uppercase tracking-wider">
            {card.stack}
          </span>
          {card.severity && (
            <span className="uppercase tracking-wider">severity: {card.severity}</span>
          )}
          {card.last_reviewed && (
            <span className="uppercase tracking-wider">
              reviewed {card.last_reviewed}
            </span>
          )}
        </div>
        <StackPicker value={stack} onChange={setStack} />
      </div>
      <div className="markdown-body text-sm text-white/80 leading-relaxed">
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          components={{
            // Wrap every <pre> block (the markdown code-fence output) with
            // our CodeBlock component, which adds a copy-to-clipboard button.
            // Inline `<code>` is left alone — it's just for short tokens.
            pre: (props) => <CodeBlock {...props} />,
          }}
        >
          {card.body_markdown}
        </ReactMarkdown>
      </div>
    </div>
  );
}

function StackPicker({
  value,
  onChange,
}: {
  value: string;
  onChange: (s: string) => void;
}) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="bg-ink-light border border-white/10 rounded px-2 py-1 text-xs text-white/80"
    >
      {STACKS.map((s) => (
        <option key={s} value={s}>
          {s}
        </option>
      ))}
    </select>
  );
}
