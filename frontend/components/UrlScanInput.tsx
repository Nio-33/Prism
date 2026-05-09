"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

export function UrlScanInput() {
  const router = useRouter();
  const [domain, setDomain] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await fetch("/api/scans", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ domain: normalize(domain) }),
      });
      if (res.status === 429) {
        const data = await res.json().catch(() => ({}));
        setError(
          `Rate limit reached (${data.limit_per_hour ?? "?"} scans/hour). Try again later or self-host.`,
        );
        return;
      }
      if (!res.ok) {
        setError(`API returned ${res.status}`);
        return;
      }
      const { scan_id } = await res.json();
      router.push(`/scan/${scan_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "request failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="w-full max-w-2xl">
      <div className="flex flex-col sm:flex-row gap-3">
        <input
          type="text"
          inputMode="url"
          placeholder="example.com"
          value={domain}
          onChange={(e) => setDomain(e.target.value)}
          required
          autoFocus
          className="flex-1 px-5 py-4 bg-ink-light border border-white/10 rounded-md text-white placeholder-white/30 focus:outline-none focus:border-accent transition-colors text-lg"
        />
        <button
          type="submit"
          disabled={submitting || !domain}
          className="px-8 py-4 bg-accent text-ink font-semibold rounded-md hover:bg-accent-dim disabled:opacity-50 disabled:cursor-not-allowed transition-colors text-lg"
        >
          {submitting ? "Scanning…" : "Scan"}
        </button>
      </div>
      {error && (
        <p className="mt-3 text-sm text-grade-d" role="alert">
          {error}
        </p>
      )}
      <p className="mt-3 text-sm text-white/40">
        No signup. No API key. Results in ~60 seconds.
      </p>
    </form>
  );
}

function normalize(input: string): string {
  let d = input.trim().toLowerCase();
  d = d.replace(/^https?:\/\//, "");
  d = d.replace(/\/.*$/, "");
  return d;
}
