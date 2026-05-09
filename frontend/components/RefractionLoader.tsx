/**
 * Static SVG of the prism refraction with subtle CSS-driven beam pulsing.
 * Polished GSAP-driven animation is a follow-up — this is the v0.1 placeholder
 * that still communicates "scan in progress" without dependencies.
 */
export function RefractionLoader({ progress }: { progress: number }) {
  return (
    <div className="flex flex-col items-center gap-4">
      <svg
        width="200"
        height="120"
        viewBox="0 0 200 120"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <line x1="0" y1="60" x2="70" y2="60" stroke="#E8FF52" strokeWidth="3">
          <animate
            attributeName="opacity"
            values="0.4;1;0.4"
            dur="1.4s"
            repeatCount="indefinite"
          />
        </line>
        <path
          d="M70 20 L150 60 L70 100 Z"
          stroke="white"
          strokeWidth="1.5"
          fill="none"
        />
        {[
          { color: "#FF6B3D", y2: 25, delay: "0s" },
          { color: "#E8FF52", y2: 45, delay: "0.1s" },
          { color: "#3DD68C", y2: 65, delay: "0.2s" },
          { color: "#7AA8FF", y2: 85, delay: "0.3s" },
          { color: "#B388FF", y2: 95, delay: "0.4s" },
        ].map(({ color, y2, delay }) => (
          <line
            key={color}
            x1="150"
            y1="60"
            x2="200"
            y2={y2}
            stroke={color}
            strokeWidth="2"
          >
            <animate
              attributeName="opacity"
              values="0.2;1;0.2"
              dur="1.4s"
              begin={delay}
              repeatCount="indefinite"
            />
          </line>
        ))}
      </svg>
      <div className="tabular text-xs text-white/40 uppercase tracking-wider">
        {progress > 0 ? `${progress} checks complete` : "scanning…"}
      </div>
    </div>
  );
}
