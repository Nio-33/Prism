"use client";

import type { ComponentProps, ReactNode } from "react";
import { useRef, useState } from "react";

/**
 * Drop-in replacement for `<pre>` in remediation markdown. Renders the same
 * preformatted block but adds a copy-to-clipboard button in the top-right
 * corner. Reads the rendered text via `innerText` to avoid having to traverse
 * react-markdown's nested children tree.
 */
export function CodeBlock({ children, className, ...props }: ComponentProps<"pre">) {
  const ref = useRef<HTMLPreElement>(null);
  const [copied, setCopied] = useState(false);

  async function copy() {
    if (!ref.current) return;
    const text = ref.current.innerText;
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      // Old browser or denied permission — fall back silently. The text
      // is still selectable manually.
    }
  }

  // Visual styling for the <pre> itself comes from globals.css
  // (.markdown-body pre). This wrapper just provides the absolute-positioning
  // context for the copy button without duplicating the appearance.
  return (
    <div className="relative">
      <pre ref={ref} className={className} {...props}>
        {children as ReactNode}
      </pre>
      <button
        type="button"
        onClick={copy}
        aria-label="copy code to clipboard"
        className={`absolute top-2 right-2 text-[11px] tabular px-2 py-0.5 rounded transition-colors ${
          copied
            ? "bg-grade-a/20 text-grade-a"
            : "bg-white/5 hover:bg-white/15 text-white/40 hover:text-white/85"
        }`}
      >
        {copied ? "copied" : "copy"}
      </button>
    </div>
  );
}
