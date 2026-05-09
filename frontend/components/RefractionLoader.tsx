"use client";

import { useEffect, useRef } from "react";
import gsap from "gsap";

const SPECTRUM = [
  { color: "#FF6B3D", y2: 30 },
  { color: "#E8FF52", y2: 55 },
  { color: "#3DD68C", y2: 80 },
  { color: "#7AA8FF", y2: 105 },
  { color: "#B388FF", y2: 130 },
];

/**
 * GSAP-driven refraction animation. Three independent layers run concurrently:
 *
 *   1. Incoming beam — dashed line that "scans" left → prism using
 *      stroke-dashoffset for a flowing-particles effect
 *   2. Prism — slow rotation around its centroid
 *   3. Spectrum beams — each color emerges from the prism with a staggered
 *      opacity + scaleX pulse; brightness scales with how many checks have
 *      completed so the loader visibly intensifies as the scan progresses
 */
export function RefractionLoader({ progress = 0 }: { progress?: number }) {
  const beamRef = useRef<SVGLineElement>(null);
  const prismRef = useRef<SVGPathElement>(null);
  const spectrumRefs = useRef<(SVGLineElement | null)[]>([]);

  useEffect(() => {
    if (beamRef.current) {
      gsap.set(beamRef.current, { strokeDasharray: "8 6", strokeDashoffset: 0 });
      gsap.to(beamRef.current, {
        strokeDashoffset: -56,
        duration: 1.2,
        ease: "none",
        repeat: -1,
      });
    }

    if (prismRef.current) {
      gsap.to(prismRef.current, {
        rotation: 360,
        duration: 24,
        ease: "none",
        repeat: -1,
        transformOrigin: "175px 80px",
      });
    }

    spectrumRefs.current.forEach((el, i) => {
      if (!el) return;
      gsap.set(el, { opacity: 0.25, transformOrigin: "175px 80px" });
      gsap.to(el, {
        opacity: 1,
        scaleX: 1.05,
        duration: 0.9,
        ease: "sine.inOut",
        repeat: -1,
        yoyo: true,
        delay: i * 0.18,
      });
    });

    return () => {
      gsap.killTweensOf(beamRef.current);
      gsap.killTweensOf(prismRef.current);
      spectrumRefs.current.forEach((el) => el && gsap.killTweensOf(el));
    };
  }, []);

  const brightness = Math.min(1, 0.4 + (progress / 25) * 0.6);

  return (
    <div className="flex flex-col items-center gap-4">
      <svg
        width="350"
        height="160"
        viewBox="0 0 350 160"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ filter: "drop-shadow(0 0 20px rgba(232,255,82,0.08))" }}
      >
        <line
          ref={beamRef}
          x1="0"
          y1="80"
          x2="125"
          y2="80"
          stroke="#E8FF52"
          strokeWidth="3"
          strokeLinecap="round"
        />
        <path
          ref={prismRef}
          d="M 125 35 L 225 80 L 125 125 Z"
          stroke="white"
          strokeWidth="1.5"
          strokeLinejoin="round"
          fill="none"
        />
        <g style={{ opacity: brightness, transition: "opacity 0.4s ease-out" }}>
          {SPECTRUM.map(({ color, y2 }, i) => (
            <line
              key={color}
              ref={(el) => {
                spectrumRefs.current[i] = el;
              }}
              x1="225"
              y1="80"
              x2="350"
              y2={y2}
              stroke={color}
              strokeWidth="2.2"
              strokeLinecap="round"
            />
          ))}
        </g>
      </svg>
      <div className="tabular text-xs text-white/50 uppercase tracking-wider">
        {progress > 0 ? `${progress} of 25 checks complete` : "scanning…"}
      </div>
    </div>
  );
}
