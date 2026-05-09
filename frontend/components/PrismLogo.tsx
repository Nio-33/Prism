export function PrismLogo({ size = 28 }: { size?: number }) {
  // Triangular prism refracting a single beam into a five-color spectrum.
  // Beam color = electric lime accent; spectrum bands are category-coded.
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      {/* Incoming beam */}
      <line x1="2" y1="16" x2="11" y2="16" stroke="#E8FF52" strokeWidth="2" />
      {/* Triangle */}
      <path
        d="M11 6 L24 16 L11 26 Z"
        stroke="white"
        strokeWidth="1.5"
        strokeLinejoin="round"
        fill="none"
      />
      {/* Refracted spectrum */}
      <line x1="24" y1="16" x2="30" y2="9" stroke="#FF6B3D" strokeWidth="1.4" />
      <line x1="24" y1="16" x2="30" y2="13" stroke="#E8FF52" strokeWidth="1.4" />
      <line x1="24" y1="16" x2="30" y2="17" stroke="#3DD68C" strokeWidth="1.4" />
      <line x1="24" y1="16" x2="30" y2="21" stroke="#7AA8FF" strokeWidth="1.4" />
      <line x1="24" y1="16" x2="30" y2="25" stroke="#B388FF" strokeWidth="1.4" />
    </svg>
  );
}
