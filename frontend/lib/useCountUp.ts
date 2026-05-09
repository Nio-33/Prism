"use client";

import { useEffect, useRef, useState } from "react";

/**
 * Animate a number from 0 → target over `durationMs` with ease-out.
 * Returns the current animated value, which the consumer renders.
 *
 * Uses requestAnimationFrame instead of setInterval so it stays smooth at
 * 60fps and doesn't tick when the tab is hidden. No external dependency.
 */
export function useCountUp(target: number | null, durationMs = 1200): number {
  const [value, setValue] = useState(target ?? 0);
  const startRef = useRef<number | null>(null);
  const fromRef = useRef<number>(0);

  useEffect(() => {
    if (target === null) {
      setValue(0);
      return;
    }
    fromRef.current = value;
    startRef.current = null;
    const delta = target - fromRef.current;
    if (delta === 0) return;

    let raf = 0;
    const tick = (t: number) => {
      if (startRef.current === null) startRef.current = t;
      const progress = Math.min(1, (t - startRef.current) / durationMs);
      // ease-out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      setValue(Math.round(fromRef.current + delta * eased));
      if (progress < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [target, durationMs]);

  return value;
}
