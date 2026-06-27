/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Chakra Petch"', "ui-sans-serif", "system-ui"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      colors: {
        ink: "#070b16",
        panel: "#0d1426",
        cyber: { 400: "#38e1ff", 500: "#22d3ee", 600: "#0891b2" },
        signal: { real: "#22c55e", fake: "#ef4444", warn: "#f59e0b" },
      },
      boxShadow: { glow: "0 0 40px -8px rgba(34,211,238,0.45)" },
    },
  },
  plugins: [],
};
