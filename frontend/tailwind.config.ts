import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Dark mission-control palette
        ink: {
          DEFAULT: "#0A0A0F",
          deeper: "#06060A",
          light: "#15151D",
        },
        // Primary accent — electric lime
        accent: {
          DEFAULT: "#E8FF52",
          dim: "#B8CC42",
        },
        // Category-coded spectrum bands
        spectrum: {
          security: "#FF6B3D",
          performance: "#E8FF52",
          infrastructure: "#3DD68C",
          hygiene: "#7AA8FF",
        },
        // Grade colors
        grade: {
          a: "#00C896",
          b: "#A4DE02",
          c: "#FFB04C",
          d: "#FF6B3D",
          f: "#E84855",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
