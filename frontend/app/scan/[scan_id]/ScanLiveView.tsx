"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { CategoryBreakdown } from "@/components/CategoryBreakdown";
import { CheckList } from "@/components/CheckList";
import { RefractionLoader } from "@/components/RefractionLoader";
import { ScoreGrade } from "@/components/ScoreGrade";
import type {
  CheckEvent,
  Category,
  ScanCompleteEvent,
  ScanResponse,
} from "@/lib/types";

interface Props {
  scanId: string;
  initial: ScanResponse;
}

const TERMINAL_STATUSES = new Set(["completed", "failed", "timeout"]);

export function ScanLiveView({ scanId, initial }: Props) {
  const [scan, setScan] = useState(initial);
  const [checks, setChecks] = useState<CheckEvent[]>([]);
  const [categoryScores, setCategoryScores] = useState<
    Partial<Record<Category, number>>
  >({});
  const seenSeqs = useRef(new Set<string>());

  useEffect(() => {
    if (TERMINAL_STATUSES.has(scan.status)) return;

    const es = new EventSource(`/api/scans/${scanId}/stream`);

    es.addEventListener("check_complete", (e) => {
      try {
        const data = JSON.parse((e as MessageEvent).data) as CheckEvent;
        const id = (e as MessageEvent).lastEventId;
        if (id && seenSeqs.current.has(id)) return;
        if (id) seenSeqs.current.add(id);
        setChecks((prev) => upsert(prev, data));
      } catch {
        // ignore malformed events
      }
    });

    es.addEventListener("scan_complete", (e) => {
      try {
        const data = JSON.parse((e as MessageEvent).data) as ScanCompleteEvent;
        setCategoryScores(data.category_scores);
        setScan((prev) => ({
          ...prev,
          status: "completed",
          overall_score: data.overall_score,
          grade: data.grade,
          completed_at: data.completed_at,
        }));
      } catch {
        // ignore
      } finally {
        es.close();
      }
    });

    es.onerror = () => {
      // EventSource auto-reconnects with Last-Event-ID; the server replays.
    };

    return () => es.close();
  }, [scanId, scan.status]);

  const inProgress = !TERMINAL_STATUSES.has(scan.status);

  return (
    <div className="px-8 py-8 max-w-5xl mx-auto">
      <div className="text-sm text-white/40">
        {inProgress ? "SCANNING" : "RESULT"}
      </div>
      <div className="mt-1 flex items-baseline gap-3">
        <h1 className="text-3xl font-semibold tracking-tight tabular">
          {scan.domain}
        </h1>
        {!inProgress && (
          <Link
            href={`/domain/${encodeURIComponent(scan.domain)}`}
            className="text-sm text-accent hover:underline"
          >
            view history →
          </Link>
        )}
      </div>

      <div className="mt-12 flex flex-col items-center gap-8">
        {inProgress && checks.length === 0 ? (
          <RefractionLoader progress={checks.length} />
        ) : (
          <ScoreGrade grade={scan.grade} score={scan.overall_score} />
        )}

        {inProgress && checks.length > 0 && (
          <div className="tabular text-xs text-white/40 uppercase tracking-wider">
            {checks.length} checks complete · scoring as we go
          </div>
        )}
      </div>

      <div className="mt-12">
        <CategoryBreakdown scores={categoryScores} />
      </div>

      <section className="mt-12">
        <h2 className="text-sm uppercase tracking-wider text-white/40 mb-4">
          Checks
        </h2>
        <div className="bg-ink-light border border-white/5 rounded-md px-4">
          <CheckList checks={checks} />
        </div>
      </section>
    </div>
  );
}

function upsert(prev: CheckEvent[], next: CheckEvent): CheckEvent[] {
  const idx = prev.findIndex((p) => p.check_id === next.check_id);
  if (idx === -1) return [...prev, next];
  const copy = [...prev];
  copy[idx] = next;
  return copy;
}
