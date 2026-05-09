"use client";

import { useEffect, useRef, useState } from "react";

/**
 * Ambient hero background — a 5-second loop of a glass prism refracting a
 * beam of light into a five-color spectrum. The video is muted + plays
 * inline + autoplays, with the still poster as a fallback for browsers that
 * block autoplay or refuse to load video on slow connections.
 *
 * A dark gradient overlay sits on top of the video so the headline text
 * stays readable regardless of which frame is showing.
 *
 * Respects `prefers-reduced-motion` — falls back to the static poster.
 */
export function HeroBackdrop() {
  const ref = useRef<HTMLVideoElement>(null);
  const [reducedMotion, setReducedMotion] = useState(false);

  useEffect(() => {
    const mql = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReducedMotion(mql.matches);
    const onChange = (e: MediaQueryListEvent) => setReducedMotion(e.matches);
    mql.addEventListener("change", onChange);
    return () => mql.removeEventListener("change", onChange);
  }, []);

  return (
    <div
      aria-hidden="true"
      className="absolute inset-0 overflow-hidden pointer-events-none"
    >
      {!reducedMotion && (
        <video
          ref={ref}
          src="/hero/prism-hero.mp4"
          poster="/hero/prism-hero.png"
          autoPlay
          loop
          muted
          playsInline
          preload="auto"
          className="absolute inset-0 w-full h-full object-cover"
        />
      )}
      {reducedMotion && (
        <img
          src="/hero/prism-hero.png"
          alt=""
          className="absolute inset-0 w-full h-full object-cover"
        />
      )}
      {/* Dark gradient + center vignette so the headline sits on a readable surface */}
      <div className="absolute inset-0 bg-gradient-to-b from-ink/40 via-ink/70 to-ink" />
      <div
        className="absolute inset-0"
        style={{
          background:
            "radial-gradient(ellipse at center, rgba(10,10,15,0) 0%, rgba(10,10,15,0.85) 70%, rgba(10,10,15,1) 100%)",
        }}
      />
    </div>
  );
}
